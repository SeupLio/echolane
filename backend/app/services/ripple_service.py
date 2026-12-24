from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws_hub import ws_hub
from app.config import settings
from app.db.models import (
    Actor,
    ActorKnowledge,
    Fact,
    Memory,
    RippleLog,
    WorldState,
    jdump,
    utc_now_iso,
)
from app.db.seed_world import LOCATION_NAMES, LOCATIONS
from app.llm.client import llm_gateway
from app.llm.prompts import build_encounter_prompt
from app.schemas import EncounterOutcome
from app.services.graph_service import apply_edge_delta, get_or_create_edge


def _seat_for_location(loc_id: str, slot_idx: int) -> tuple[float, float]:
    loc = next((l for l in LOCATIONS if l["id"] == loc_id), LOCATIONS[0])
    seats = loc["seats"]
    seat = seats[slot_idx % len(seats)]
    return seat["x"], seat["y"]


async def trigger_npc_encounter(
    session: AsyncSession,
    npc_a_id: str,
    npc_b_id: str,
    location: str | None = None,
) -> dict[str, Any]:
    """Triggers an autonomous NPC-NPC encounter with personality-driven gossip distortion."""
    npc_a = await session.get(Actor, npc_a_id)
    npc_b = await session.get(Actor, npc_b_id)
    world = await session.get(WorldState, 1)
    if not npc_a or not npc_b or not world:
        raise ValueError("Invalid NPCs for encounter")

    loc_id = location or npc_b.location or "cafe"
    loc_name = LOCATION_NAMES.get(loc_id, loc_id)

    # Move both NPCs cleanly to distinct seats at encounter venue
    ax, ay = _seat_for_location(loc_id, 0)
    bx, by = _seat_for_location(loc_id, 1)
    npc_a.location, npc_a.grid_x, npc_a.grid_y = loc_id, ax, ay
    npc_b.location, npc_b.grid_x, npc_b.grid_y = loc_id, bx, by
    npc_a.current_activity = f"正和{npc_b.name}窃窃私语"
    npc_b.current_activity = f"听{npc_a.name}聊街区风声"

    # Compute asymmetric knowledge diff (respecting max_hops < 2)
    rows_a = (
        await session.execute(
            select(ActorKnowledge, Fact)
            .join(Fact, ActorKnowledge.fact_id == Fact.id)
            .where(ActorKnowledge.actor_id == npc_a_id)
        )
    ).all()
    rows_b = (
        await session.execute(
            select(ActorKnowledge, Fact)
            .join(Fact, ActorKnowledge.fact_id == Fact.id)
            .where(ActorKnowledge.actor_id == npc_b_id)
        )
    ).all()

    b_fact_ids = {f.id for _, f in rows_b}
    a_fact_ids = {f.id for _, f in rows_a}

    facts_a_only = [
        {
            "fact_id": f.id,
            "perceived_text": ak.perceived_text,
            "sensitivity": f.sensitivity,
            "about_actor_id": f.about_actor_id,
            "hop_count": ak.hop_count,
        }
        for ak, f in rows_a
        if f.id not in b_fact_ids and ak.hop_count < 2 and npc_b_id not in ak.shared_to
    ]
    # Prefer gossip & recently learned player-related facts over static public facts
    facts_a_only.sort(key=lambda x: (0 if x["sensitivity"] == "gossip" else (1 if x["sensitivity"] == "secret" else 2)))

    facts_b_only = [
        {
            "fact_id": f.id,
            "perceived_text": ak.perceived_text,
            "sensitivity": f.sensitivity,
            "about_actor_id": f.about_actor_id,
            "hop_count": ak.hop_count,
        }
        for ak, f in rows_b
        if f.id not in a_fact_ids and ak.hop_count < 2 and npc_a_id not in ak.shared_to
    ]

    edge_ab = await get_or_create_edge(session, npc_a_id, npc_b_id)
    edge_ba = await get_or_create_edge(session, npc_b_id, npc_a_id)
    all_actors = (await session.execute(select(Actor))).scalars().all()
    actor_id_map = {a.id: a.name for a in all_actors}
    human_actors = [{"id": a.id, "name": a.name} for a in all_actors if a.type == "human"]

    npc_a_dict = {"id": npc_a.id, "name": npc_a.name, "persona": npc_a.persona}
    npc_b_dict = {"id": npc_b.id, "name": npc_b.name, "persona": npc_b.persona}

    if settings.is_live_llm:
        prompt = build_encounter_prompt(
            npc_a_dict,
            npc_b_dict,
            loc_name,
            {"affinity": edge_ab.affinity, "trust": edge_ab.trust, "relation_tag": edge_ab.relation_tag},
            {"affinity": edge_ba.affinity, "trust": edge_ba.trust, "relation_tag": edge_ba.relation_tag},
            facts_a_only,
            facts_b_only,
            actor_id_map,
        )
        fallback = await llm_gateway.mock.generate_encounter(
            npc_a_dict, npc_b_dict, loc_name, facts_a_only, facts_b_only, human_actors
        )
        outcome = await llm_gateway.generate_structured(prompt, EncounterOutcome, fallback=fallback, tier="fast")
    else:
        outcome = await llm_gateway.mock.generate_encounter(
            npc_a_dict, npc_b_dict, loc_name, facts_a_only, facts_b_only, human_actors
        )

    now = utc_now_iso()
    all_human_ids = [h["id"] for h in human_actors]

    # Persist transferred facts with distortion
    pulses: list[dict[str, Any]] = []
    for tf in outcome.transferred_facts:
        fact = await session.get(Fact, tf.fact_id)
        if not fact:
            continue
        if tf.to_id not in actor_id_map or tf.from_id not in actor_id_map:
            continue
        src_know = await session.get(ActorKnowledge, (tf.from_id, tf.fact_id))
        next_hop = (src_know.hop_count + 1) if src_know else 1
        if src_know:
            shared = set(src_know.shared_to)
            shared.add(tf.to_id)
            src_know.shared_to_json = jdump(list(shared))

        existing_dst = await session.get(ActorKnowledge, (tf.to_id, tf.fact_id))
        if existing_dst is None:
            session.add(
                ActorKnowledge(
                    actor_id=tf.to_id,
                    fact_id=tf.fact_id,
                    heard_from=tf.from_id,
                    perceived_text=tf.distorted_text,
                    believed=tf.believed,
                    hop_count=next_hop,
                    shared_to_json="[]",
                    learned_at=now,
                )
            )
        pulses.append(
            {
                "from_id": tf.from_id,
                "to_id": tf.to_id,
                "fact_summary": tf.distorted_text[:46],
                "sentiment": "drama",
            }
        )

    # Apply graph deltas
    applied_deltas: list[dict[str, Any]] = []
    for gd in outcome.graph_deltas:
        if gd.source not in actor_id_map or gd.target not in actor_id_map or gd.source == gd.target:
            continue
        summary = await apply_edge_delta(
            session=session,
            source_id=gd.source,
            target_id=gd.target,
            d_affinity=gd.d_affinity,
            d_trust=gd.d_trust,
            d_tension=gd.d_tension,
            new_tag=gd.new_tag,
            reason=gd.reason,
            apply_decay=False,
            reveal_to=all_human_ids,
        )
        applied_deltas.append(summary)
        pulses.append(
            {
                "from_id": gd.source,
                "to_id": gd.target,
                "fact_summary": gd.reason or outcome.public_bubble_hint,
                "sentiment": "negative" if gd.d_trust < 0 or gd.d_tension > 8 else "positive",
            }
        )

    # Save memories for both NPCs
    dial_summary = " / ".join(f"{actor_id_map.get(l.speaker, l.speaker)}：{l.text}" for l in outcome.dialogue[:2])
    for owner in (npc_a_id, npc_b_id):
        other = npc_b_id if owner == npc_a_id else npc_a_id
        session.add(
            Memory(
                id=f"mem_{uuid.uuid4().hex[:10]}",
                owner_id=owner,
                kind="episodic",
                summary=f"在{loc_name}偶遇{actor_id_map[other]}：{dial_summary[:90]}",
                involved_ids_json=jdump([other]),
                importance=7,
                day=world.day,
                phase=world.phase,
                created_at=now,
            )
        )

    session.add(
        RippleLog(
            id=f"rip_{uuid.uuid4().hex[:10]}",
            day=world.day,
            phase=world.phase,
            event_type="gossip_spread",
            from_actor_id=npc_a_id,
            to_actor_id=npc_b_id,
            headline_snippet=outcome.public_bubble_hint,
            payload_json=jdump(
                {
                    "dialogue": [l.model_dump() for l in outcome.dialogue],
                    "deltas": applied_deltas,
                }
            ),
            created_at=now,
        )
    )
    await session.commit()

    # Broadcast visual updates
    first_a = next((l.text for l in outcome.dialogue if l.speaker == npc_a_id), outcome.public_bubble_hint)
    first_b = next((l.text for l in outcome.dialogue if l.speaker == npc_b_id), "嗯？真的吗？")
    await ws_hub.broadcast(
        "world:actor_moved",
        {
            "actor_id": npc_a.id,
            "location": loc_id,
            "grid_x": ax,
            "grid_y": ay,
            "mood": npc_a.mood,
            "mood_score": npc_a.mood_score,
            "activity": npc_a.current_activity,
            "bubble_text": first_a[:26],
        },
    )
    await ws_hub.broadcast(
        "world:actor_moved",
        {
            "actor_id": npc_b.id,
            "location": loc_id,
            "grid_x": bx,
            "grid_y": by,
            "mood": npc_b.mood,
            "mood_score": npc_b.mood_score,
            "activity": npc_b.current_activity,
            "bubble_text": first_b[:26],
        },
    )
    if applied_deltas:
        await ws_hub.broadcast("graph:delta", {"deltas": applied_deltas})
    for p in pulses:
        await ws_hub.broadcast("ripple:pulse", p)

    return {
        "location": loc_id,
        "dialogue": [
            {"speaker": l.speaker, "speaker_name": actor_id_map.get(l.speaker, l.speaker), "text": l.text}
            for l in outcome.dialogue
        ],
        "transferred_facts": [tf.model_dump() for tf in outcome.transferred_facts],
        "graph_deltas": applied_deltas,
        "hint": outcome.public_bubble_hint,
    }
