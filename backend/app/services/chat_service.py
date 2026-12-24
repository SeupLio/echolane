from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws_hub import ws_hub
from app.config import settings
from app.db.database import get_session_maker
from app.db.models import (
    Actor,
    ActorKnowledge,
    Fact,
    Memory,
    Message,
    RippleLog,
    Room,
    WorldState,
    jdump,
    utc_now_iso,
)
from app.llm.client import llm_gateway
from app.llm.prompts import build_chat_system_prompt, build_judge_prompt
from app.schemas import MessageDTO, PostTurnJudgment, RoomDTO
from app.services.graph_service import apply_edge_delta, clamp, get_or_create_edge

logger = logging.getLogger(__name__)


def make_dm_room_id(actor_a: str, actor_b: str) -> str:
    pair = sorted([actor_a, actor_b])
    return f"dm__{pair[0]}__{pair[1]}"


async def ensure_dm_room(session: AsyncSession, actor_a_id: str, actor_b_id: str) -> Room:
    room_id = make_dm_room_id(actor_a_id, actor_b_id)
    room = await session.get(Room, room_id)
    if room is not None:
        return room

    a = await session.get(Actor, actor_a_id)
    b = await session.get(Actor, actor_b_id)
    title = f"{a.name if a else actor_a_id} · {b.name if b else actor_b_id}"
    room = Room(
        id=room_id,
        type="dm",
        title=title,
        member_ids_json=jdump([actor_a_id, actor_b_id]),
        created_by=actor_a_id,
        created_at=utc_now_iso(),
    )
    session.add(room)
    await session.commit()
    return room


async def send_welcome_from_linyi(session: AsyncSession, player: Actor) -> Room:
    room = await ensure_dm_room(session, "npc_linyi", player.id)
    existing = (
        await session.execute(select(Message).where(Message.room_id == room.id).limit(1))
    ).scalar_one_or_none()
    if existing is None:
        msg = Message(
            id=f"msg_{uuid.uuid4().hex[:10]}",
            room_id=room.id,
            sender_id="npc_linyi",
            content=(
                f"哎哟，新搬来的{player.name}对吧！我是这条街的包租婆林姨。"
                f"刚安顿好别闷屋里，失眠咖啡馆的阿哲今天脸拉得老长，要不要去凑个热闹？"
                f"晚上桌游吧还有《谁在说谎》局呢！"
            ),
            kind="icebreaker",
            created_at=utc_now_iso(),
        )
        session.add(msg)
        await session.commit()
    return room


async def list_rooms_for_player(session: AsyncSession, player_id: str) -> list[RoomDTO]:
    rooms = (await session.execute(select(Room).order_by(desc(Room.created_at)))).scalars().all()
    actors = {a.id: a for a in (await session.execute(select(Actor))).scalars().all()}
    result: list[RoomDTO] = []
    for r in rooms:
        if player_id not in r.member_ids:
            continue
        last_msg = (
            await session.execute(
                select(Message).where(Message.room_id == r.id).order_by(desc(Message.created_at)).limit(1)
            )
        ).scalar_one_or_none()
        title = r.title
        if r.type == "dm":
            other_id = next((m for m in r.member_ids if m != player_id), None)
            if other_id and other_id in actors:
                title = actors[other_id].name
        result.append(
            RoomDTO(
                id=r.id,
                type=r.type,
                title=title,
                member_ids=r.member_ids,
                created_by=r.created_by,
                context_reason=r.context_reason,
                last_message=last_msg.content[:42] if last_msg else None,
                created_at=r.created_at,
            )
        )
    return result


async def get_room_messages(session: AsyncSession, room_id: str, limit: int = 80) -> list[MessageDTO]:
    rows = (
        await session.execute(
            select(Message).where(Message.room_id == room_id).order_by(Message.created_at.asc()).limit(limit)
        )
    ).scalars().all()
    actors = {a.id: a.name for a in (await session.execute(select(Actor))).scalars().all()}
    return [
        MessageDTO(
            id=m.id,
            room_id=m.room_id,
            sender_id=m.sender_id,
            sender_name=actors.get(m.sender_id, m.sender_id),
            content=m.content,
            kind=m.kind,
            created_at=m.created_at,
        )
        for m in rows
    ]


async def _load_npc_epistemic_context(session: AsyncSession, npc_id: str) -> tuple[list[dict], list[dict]]:
    know_rows = (
        await session.execute(
            select(ActorKnowledge, Fact)
            .join(Fact, ActorKnowledge.fact_id == Fact.id)
            .where(ActorKnowledge.actor_id == npc_id)
            .order_by(desc(ActorKnowledge.learned_at))
            .limit(8)
        )
    ).all()
    known_facts = [
        {
            "fact_id": f.id,
            "heard_from": ak.heard_from,
            "sensitivity": f.sensitivity,
            "perceived_text": ak.perceived_text,
            "about_actor_id": f.about_actor_id,
        }
        for ak, f in know_rows
    ]

    mem_rows = (
        await session.execute(
            select(Memory)
            .where(Memory.owner_id == npc_id)
            .order_by(desc(Memory.day), desc(Memory.importance), desc(Memory.created_at))
            .limit(5)
        )
    ).scalars().all()
    memories = [
        {"day": m.day, "phase": m.phase, "summary": m.summary, "kind": m.kind} for m in mem_rows
    ]
    return known_facts, memories


async def _run_post_turn_judge(
    npc_id: str,
    speaker_id: str,
    user_msg: str,
    npc_reply: str,
) -> dict[str, Any]:
    """Slow-lane async state judge running on its own DB session."""
    maker = get_session_maker()
    async with maker() as session:
        npc = await session.get(Actor, npc_id)
        speaker = await session.get(Actor, speaker_id)
        world = await session.get(WorldState, 1)
        if not npc or not speaker or not world:
            return {}

        edge = await get_or_create_edge(session, npc_id, speaker_id)
        all_actors = (await session.execute(select(Actor))).scalars().all()
        actor_id_map = {a.id: a.name for a in all_actors}

        npc_dict = {
            "id": npc.id,
            "name": npc.name,
            "persona": npc.persona,
            "mood": npc.mood,
            "mood_score": npc.mood_score,
        }
        speaker_dict = {"id": speaker.id, "name": speaker.name}
        edge_dict = {
            "affinity": edge.affinity,
            "trust": edge.trust,
            "tension": edge.tension,
            "relation_tag": edge.relation_tag,
        }

        if settings.is_live_llm:
            prompt = build_judge_prompt(npc_dict, speaker_dict, edge_dict, user_msg, npc_reply, actor_id_map)
            judgment = await llm_gateway.generate_structured(
                prompt=prompt,
                schema=PostTurnJudgment,
                fallback=PostTurnJudgment(),
                tier="fast",
            )
        else:
            judgment = await llm_gateway.mock.judge_turn(npc_dict, speaker_dict, edge_dict, user_msg, npc_reply)

        # Update NPC mood
        npc.mood = judgment.mood_after
        npc.mood_score = clamp(npc.mood_score + clamp(judgment.mood_delta, -25, 25), -100, 100)

        # Update directed edge NPC -> speaker
        delta_summary = await apply_edge_delta(
            session=session,
            source_id=npc_id,
            target_id=speaker_id,
            d_affinity=judgment.edge_delta.d_affinity,
            d_trust=judgment.edge_delta.d_trust,
            d_tension=judgment.edge_delta.d_tension,
            new_tag=judgment.edge_delta.new_relation_tag,
            add_leverage=judgment.edge_delta.add_leverage,
            reason=judgment.edge_delta.reason,
            apply_decay=True,
            mood_score=npc.mood_score,
            reveal_to=[speaker_id],
        )

        # Save episodic memory
        if judgment.memory_worthy and judgment.memory_summary:
            session.add(
                Memory(
                    id=f"mem_{uuid.uuid4().hex[:10]}",
                    owner_id=npc_id,
                    kind="episodic",
                    summary=judgment.memory_summary,
                    involved_ids_json=jdump([speaker_id]),
                    importance=clamp(judgment.memory_importance, 1, 10),
                    day=world.day,
                    phase=world.phase,
                    created_at=utc_now_iso(),
                )
            )

        # Save extracted facts into epistemic ledger
        now = utc_now_iso()
        new_fact_ids: list[str] = []
        for ef in judgment.extracted_facts:
            fid = f"fact_{uuid.uuid4().hex[:8]}"
            about_id = ef.about_actor_id if ef.about_actor_id in actor_id_map else None
            session.add(
                Fact(
                    id=fid,
                    content=ef.content,
                    is_true=ef.is_true,
                    sensitivity=ef.sensitivity,
                    about_actor_id=about_id,
                    origin_actor_id=speaker_id,
                    created_day=world.day,
                    created_at=now,
                )
            )
            await session.flush()
            session.add(
                ActorKnowledge(
                    actor_id=npc_id,
                    fact_id=fid,
                    heard_from=speaker_id,
                    perceived_text=ef.content,
                    believed=True,
                    hop_count=0,
                    shared_to_json="[]",
                    learned_at=now,
                )
            )
            session.add(
                ActorKnowledge(
                    actor_id=speaker_id,
                    fact_id=fid,
                    heard_from="self",
                    perceived_text=ef.content,
                    believed=True,
                    hop_count=0,
                    shared_to_json=jdump([npc_id]),
                    learned_at=now,
                )
            )
            new_fact_ids.append(fid)

        # Log ripple if meaningful shift
        if abs(delta_summary["d_trust"]) >= 8 or abs(delta_summary["d_tension"]) >= 10:
            session.add(
                RippleLog(
                    id=f"rip_{uuid.uuid4().hex[:10]}",
                    day=world.day,
                    phase=world.phase,
                    event_type="edge_shift",
                    from_actor_id=npc_id,
                    to_actor_id=speaker_id,
                    headline_snippet=f"{speaker.name}与{npc.name}交谈后，{npc.name}对其印象变为「{delta_summary['new_tag']}」",
                    payload_json=jdump(delta_summary),
                    created_at=now,
                )
            )

        await session.commit()

        # Broadcast live graph delta + mood + ripple pulse!
        await ws_hub.broadcast("graph:delta", {"deltas": [delta_summary]})
        await ws_hub.broadcast(
            "world:actor_moved",
            {
                "actor_id": npc.id,
                "location": npc.location,
                "grid_x": npc.grid_x,
                "grid_y": npc.grid_y,
                "mood": npc.mood,
                "mood_score": npc.mood_score,
                "activity": npc.current_activity,
                "bubble_text": npc_reply[:24] + ("…" if len(npc_reply) > 24 else ""),
            },
        )
        if judgment.ripple_intent.should_trigger and judgment.ripple_intent.target_actor_id:
            sentiment = "negative" if delta_summary["d_trust"] < 0 else "drama"
            await ws_hub.broadcast(
                "ripple:pulse",
                {
                    "from_id": npc_id,
                    "to_id": judgment.ripple_intent.target_actor_id,
                    "fact_summary": judgment.ripple_intent.topic or f"{npc.name}心里有了新盘算",
                    "sentiment": sentiment,
                },
            )

        return {"delta": delta_summary, "new_facts": new_fact_ids, "ripple": judgment.ripple_intent.model_dump()}


async def handle_chat_send(
    session: AsyncSession,
    room_id: str,
    sender_id: str,
    content: str,
    run_judge_inline: bool = False,
) -> dict[str, Any]:
    """Handles human message persistence, fast-lane streaming NPC reply, and slow-lane judge."""
    room = await session.get(Room, room_id)
    sender = await session.get(Actor, sender_id)
    world = await session.get(WorldState, 1)
    if not room or not sender or not world:
        raise ValueError("Invalid room or sender")

    now = utc_now_iso()
    user_msg = Message(
        id=f"msg_{uuid.uuid4().hex[:10]}",
        room_id=room_id,
        sender_id=sender_id,
        content=content.strip(),
        kind="text",
        created_at=now,
    )
    session.add(user_msg)
    await session.commit()

    user_dto = {
        "id": user_msg.id,
        "room_id": room_id,
        "sender_id": sender_id,
        "sender_name": sender.name,
        "content": user_msg.content,
        "kind": "text",
        "created_at": now,
    }
    await ws_hub.send_to_members(room.member_ids, "chat:message", user_dto)

    # If human talks to another human directly in DM, also slightly increase mutual affinity!
    member_actors = (
        await session.execute(select(Actor).where(Actor.id.in_(room.member_ids)))
    ).scalars().all()
    human_peers = [a for a in member_actors if a.type == "human" and a.id != sender_id]
    for peer in human_peers:
        d1 = await apply_edge_delta(
            session, sender_id, peer.id, d_affinity=3, d_trust=2, reason="街区群聊互动升温", reveal_to=[sender_id, peer.id]
        )
        d2 = await apply_edge_delta(
            session, peer.id, sender_id, d_affinity=3, d_trust=2, reason="街区群聊互动升温", reveal_to=[sender_id, peer.id]
        )
        await session.commit()
        await ws_hub.broadcast("graph:delta", {"deltas": [d1, d2]})

    # Determine responding NPC(s) in the room
    npcs = [a for a in member_actors if a.type == "npc"]
    npc_replies: list[dict[str, Any]] = []
    judge_results: list[dict[str, Any]] = []

    for npc in npcs[:1]:  # At most 1 NPC replies per turn to keep conversation crisp
        edge = await get_or_create_edge(session, npc.id, sender_id)
        known_facts, recent_memories = await _load_npc_epistemic_context(session, npc.id)

        history_rows = (
            await session.execute(
                select(Message)
                .where(Message.room_id == room_id)
                .order_by(desc(Message.created_at))
                .limit(10)
            )
        ).scalars().all()
        history_rows.reverse()

        npc_dict = {
            "id": npc.id,
            "name": npc.name,
            "location": npc.location,
            "mood": npc.mood,
            "mood_score": npc.mood_score,
            "current_activity": npc.current_activity,
            "persona": npc.persona,
        }
        speaker_dict = {"id": sender.id, "name": sender.name}
        edge_dict = {
            "affinity": edge.affinity,
            "trust": edge.trust,
            "tension": edge.tension,
            "relation_tag": edge.relation_tag,
            "leverage_tags": edge.leverage_tags,
        }
        world_dict = {"day": world.day, "phase": world.phase}

        reply_msg_id = f"msg_{uuid.uuid4().hex[:10]}"
        chunks: list[str] = []

        if settings.is_live_llm:
            sys_prompt = build_chat_system_prompt(
                npc_dict,
                world_dict,
                speaker_dict,
                edge_dict,
                known_facts,
                recent_memories,
                room_context=room.context_reason,
            )
            llm_messages = [
                {"role": "assistant" if m.sender_id == npc.id else "user", "content": m.content}
                for m in history_rows
            ]
            try:
                async for piece in llm_gateway.stream_text(sys_prompt, llm_messages, tier="smart"):
                    chunks.append(piece)
                    await ws_hub.send_to_members(
                        room.member_ids,
                        "chat:chunk",
                        {
                            "room_id": room_id,
                            "message_id": reply_msg_id,
                            "sender_id": npc.id,
                            "sender_name": npc.name,
                            "delta_text": piece,
                            "done": False,
                        },
                    )
            except Exception as exc:
                logger.error("Live stream_text failed (%s), using mock fallback", exc)
                async for piece in llm_gateway.mock.stream_chat(
                    npc_dict, speaker_dict, edge_dict, content, known_facts
                ):
                    chunks.append(piece)
                    await ws_hub.send_to_members(
                        room.member_ids,
                        "chat:chunk",
                        {
                            "room_id": room_id,
                            "message_id": reply_msg_id,
                            "sender_id": npc.id,
                            "sender_name": npc.name,
                            "delta_text": piece,
                            "done": False,
                        },
                    )
        else:
            async for piece in llm_gateway.mock.stream_chat(
                npc_dict, speaker_dict, edge_dict, content, known_facts
            ):
                chunks.append(piece)
                await ws_hub.send_to_members(
                    room.member_ids,
                    "chat:chunk",
                    {
                        "room_id": room_id,
                        "message_id": reply_msg_id,
                        "sender_id": npc.id,
                        "sender_name": npc.name,
                        "delta_text": piece,
                        "done": False,
                    },
                )

        full_reply = "".join(chunks).strip() or "嗯，我听见了。"
        reply_now = utc_now_iso()
        npc_msg = Message(
            id=reply_msg_id,
            room_id=room_id,
            sender_id=npc.id,
            content=full_reply,
            kind="text",
            created_at=reply_now,
        )
        session.add(npc_msg)
        await session.commit()

        npc_dto = {
            "id": reply_msg_id,
            "room_id": room_id,
            "sender_id": npc.id,
            "sender_name": npc.name,
            "content": full_reply,
            "kind": "text",
            "created_at": reply_now,
        }
        await ws_hub.send_to_members(
            room.member_ids,
            "chat:chunk",
            {
                "room_id": room_id,
                "message_id": reply_msg_id,
                "sender_id": npc.id,
                "sender_name": npc.name,
                "delta_text": "",
                "done": True,
            },
        )
        await ws_hub.send_to_members(room.member_ids, "chat:message", npc_dto)
        npc_replies.append(npc_dto)

        if run_judge_inline:
            res = await _run_post_turn_judge(npc.id, sender_id, content, full_reply)
            judge_results.append(res)
        else:
            asyncio.create_task(_run_post_turn_judge(npc.id, sender_id, content, full_reply))

    return {"user_message": user_dto, "npc_replies": npc_replies, "judge_results": judge_results}
