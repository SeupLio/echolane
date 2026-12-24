from __future__ import annotations

from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Actor, SocialEdge, jdump, utc_now_iso
from app.schemas import ActorDTO, EdgeDTO, GraphResponse


def clamp(val: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, val))


def actor_to_dto(actor: Actor) -> ActorDTO:
    persona = actor.persona
    return ActorDTO(
        id=actor.id,
        type=actor.type,
        name=actor.name,
        avatar_key=actor.avatar_key,
        location=actor.location,
        grid_x=actor.grid_x,
        grid_y=actor.grid_y,
        mood=actor.mood,
        mood_score=actor.mood_score,
        current_activity=actor.current_activity,
        is_online=actor.is_online,
        bio_tags=actor.bio_tags,
        role_title=persona.get("role") if persona else None,
    )


def edge_to_dto(edge: SocialEdge) -> EdgeDTO:
    return EdgeDTO(
        source=edge.source_id,
        target=edge.target_id,
        affinity=edge.affinity,
        trust=edge.trust,
        tension=edge.tension,
        leverage_tags=edge.leverage_tags,
        relation_tag=edge.relation_tag,
    )


async def get_graph(
    session: AsyncSession,
    view: Literal["player", "god"] = "player",
    viewer_id: str | None = None,
) -> GraphResponse:
    actors = (await session.execute(select(Actor))).scalars().all()
    edges = (await session.execute(select(SocialEdge))).scalars().all()

    filtered_edges: list[EdgeDTO] = []
    for e in edges:
        if view == "god" or not viewer_id:
            filtered_edges.append(edge_to_dto(e))
        elif e.source_id == viewer_id or e.target_id == viewer_id or viewer_id in e.revealed_to:
            filtered_edges.append(edge_to_dto(e))

    return GraphResponse(
        view=view,
        nodes=[actor_to_dto(a) for a in actors],
        edges=filtered_edges,
    )


async def get_or_create_edge(session: AsyncSession, source_id: str, target_id: str) -> SocialEdge:
    edge = await session.get(SocialEdge, (source_id, target_id))
    if edge is None:
        edge = SocialEdge(
            source_id=source_id,
            target_id=target_id,
            affinity=15,
            trust=40,
            tension=10,
            leverage_tags_json="[]",
            relation_tag="初识街坊",
            interaction_count=0,
            revealed_to_json="[]",
            updated_at=utc_now_iso(),
        )
        session.add(edge)
        await session.flush()
    return edge


async def apply_edge_delta(
    session: AsyncSession,
    source_id: str,
    target_id: str,
    d_affinity: int = 0,
    d_trust: int = 0,
    d_tension: int = 0,
    new_tag: str | None = None,
    add_leverage: list[str] | None = None,
    reason: str = "",
    apply_decay: bool = True,
    mood_score: int = 0,
    reveal_to: list[str] | None = None,
) -> dict:
    edge = await get_or_create_edge(session, source_id, target_id)

    # 1. Hard clamp raw inputs
    lo_a, hi_a = (-15, 15) if apply_decay else (-20, 20)
    lo_t, hi_t = (-20, 15) if apply_decay else (-25, 20)
    lo_ten, hi_ten = (-15, 20) if apply_decay else (-20, 25)
    raw_a = clamp(int(d_affinity), lo_a, hi_a)
    raw_t = clamp(int(d_trust), lo_t, hi_t)
    raw_ten = clamp(int(d_tension), lo_ten, hi_ten)

    # 2. Marginal decay for repeated positive farming in the same phase
    if apply_decay:
        k = edge.interaction_count
        decay = 1.0 if k < 3 else (0.5 if k < 6 else 0.2)
        if raw_a > 0:
            raw_a = max(1, round(raw_a * decay))
        if raw_t > 0:
            raw_t = max(1, round(raw_t * decay))
        edge.interaction_count += 1

    # 3. Mood modifier
    if mood_score < -30:
        if raw_a > 0:
            raw_a = round(raw_a * 0.7)
        if raw_t > 0:
            raw_t = round(raw_t * 0.7)
        if raw_ten > 0:
            raw_ten = round(raw_ten * 1.25)

    old_a, old_t, old_ten = edge.affinity, edge.trust, edge.tension
    edge.affinity = clamp(edge.affinity + raw_a, -100, 100)
    edge.trust = clamp(edge.trust + raw_t, 0, 100)
    edge.tension = clamp(edge.tension + raw_ten, 0, 100)

    if new_tag and new_tag.strip():
        edge.relation_tag = new_tag.strip()[:32]

    if add_leverage:
        tags = list(edge.leverage_tags)
        for item in add_leverage:
            if item and item not in tags:
                tags.append(item[:32])
        edge.leverage_tags_json = jdump(tags[-6:])

    if reveal_to:
        rev = set(edge.revealed_to)
        rev.update(reveal_to)
        edge.revealed_to_json = jdump(list(rev))

    edge.updated_at = utc_now_iso()
    await session.flush()

    return {
        "source": source_id,
        "target": target_id,
        "affinity": edge.affinity,
        "trust": edge.trust,
        "tension": edge.tension,
        "d_affinity": edge.affinity - old_a,
        "d_trust": edge.trust - old_t,
        "d_tension": edge.tension - old_ten,
        "new_tag": edge.relation_tag,
        "leverage_tags": edge.leverage_tags,
        "reason": reason,
    }
