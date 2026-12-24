from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws_hub import ws_hub
from app.config import settings
from app.db.models import (
    Actor,
    Memory,
    Message,
    Newspaper,
    RippleLog,
    Room,
    SocialEdge,
    WorldState,
    jdump,
    utc_now_iso,
)
from app.db.seed_world import LOCATIONS, PHASE_NAMES
from app.llm.client import llm_gateway
from app.llm.prompts import build_diary_prompt, build_matchmaker_prompt, build_newspaper_prompt
from app.schemas import MatchmakerDecision, NewspaperDraft, RoomDTO
from app.services.ripple_service import trigger_npc_encounter

PHASE_ORDER = ["morning", "evening", "night"]

PHASE_ACTIVITIES = {
    "npc_azhe": {
        "morning": "擦拭意式咖啡机，对着账本皱眉",
        "evening": "烘豆子，一边偷听门口街坊八卦",
        "night": "在老街桌游吧点了一杯冰美式准备上桌",
    },
    "npc_linyi": {
        "morning": "拎着钥匙在公告栏前巡街拉家常",
        "evening": "串门去失眠咖啡馆顺便打听新鲜事",
        "night": "在老街桌游吧吆喝年轻人组局破冰",
    },
    "npc_xiaoman": {
        "morning": "缩在咖啡馆角落画街区人物速写",
        "evening": "在桌游吧擦牌整理今晚的传闻卡",
        "night": "戴着耳机暗中观察桌游吧众人微表情",
    },
    "npc_laozhou": {
        "morning": "在旧物铺盘核桃擦拭复古放映机",
        "evening": "泡壶老茶等着拿情报来换东西的客人",
        "night": "摇着折扇溜达进桌游吧准备看戏搅局",
    },
}


def _assign_seat(loc_id: str, used_counts: dict[str, int]) -> tuple[float, float]:
    loc = next((l for l in LOCATIONS if l["id"] == loc_id), LOCATIONS[0])
    idx = used_counts.get(loc_id, 0)
    used_counts[loc_id] = idx + 1
    seat = loc["seats"][idx % len(loc["seats"])]
    return seat["x"], seat["y"]


async def try_ai_matchmaking(session: AsyncSession, force: bool = False) -> RoomDTO | None:
    """AI host (typically 林姨) notices two human players and creates a 3-person icebreaker group."""
    humans = (await session.execute(select(Actor).where(Actor.type == "human"))).scalars().all()
    if len(humans) < 2:
        return None

    # Prefer online humans; fall back to any 2 humans when forced for demo
    online_ids = set(ws_hub.online_player_ids())
    candidates = [h for h in humans if h.id in online_ids]
    if len(candidates) < 2:
        if not force:
            return None
        candidates = list(humans[:2])

    pa, pb = candidates[0], candidates[1]

    # Check if an AI group already exists for this pair unless force=True
    existing_groups = (
        await session.execute(select(Room).where(Room.type == "ai_group"))
    ).scalars().all()
    if not force:
        for g in existing_groups:
            if pa.id in g.member_ids and pb.id in g.member_ids:
                return None

    players_summary = [
        {"id": p.id, "name": p.name, "bio_tags": p.bio_tags, "location": p.location}
        for p in (pa, pb)
    ]
    npcs = (await session.execute(select(Actor).where(Actor.type == "npc"))).scalars().all()
    npcs_summary = [
        {"id": n.id, "name": n.name, "matchmaking_drive": n.persona.get("matchmaking_drive", 0.5)}
        for n in npcs
    ]

    if settings.is_live_llm:
        prompt = build_matchmaker_prompt(players_summary, npcs_summary)
        fallback = await llm_gateway.mock.decide_matchmaking(players_summary)
        decision = await llm_gateway.generate_structured(
            prompt, MatchmakerDecision, fallback=fallback, tier="fast"
        )
    else:
        decision = await llm_gateway.mock.decide_matchmaking(players_summary)

    if not decision.should_create_group:
        return None

    host_id = decision.host_npc_id if any(n.id == decision.host_npc_id for n in npcs) else "npc_linyi"
    host_npc = next(n for n in npcs if n.id == host_id)
    now = utc_now_iso()
    room_id = f"grp_{uuid.uuid4().hex[:8]}"
    members = [pa.id, pb.id, host_id]

    room = Room(
        id=room_id,
        type="ai_group",
        title=decision.group_title or "回声里破冰小聚群",
        member_ids_json=jdump(members),
        created_by=host_id,
        context_reason=decision.context_reason or "AI 局主撮合破冰",
        created_at=now,
    )
    session.add(room)
    await session.flush()

    ice_msg = Message(
        id=f"msg_{uuid.uuid4().hex[:10]}",
        room_id=room_id,
        sender_id=host_id,
        content=decision.icebreaker_message
        or f"@{pa.name} @{pb.name} 你们俩挺投缘的，来群里打个招呼，晚上一起去桌游吧玩一局！",
        kind="icebreaker",
        created_at=now,
    )
    session.add(ice_msg)

    world = await session.get(WorldState, 1)
    session.add(
        RippleLog(
            id=f"rip_{uuid.uuid4().hex[:10]}",
            day=world.day if world else 1,
            phase=world.phase if world else "evening",
            event_type="ai_match",
            from_actor_id=host_id,
            to_actor_id=pa.id,
            headline_snippet=f"{host_npc.name}牵线把{pa.name}和{pb.name}拉进了「{room.title}」",
            payload_json=jdump({"room_id": room_id, "members": members}),
            created_at=now,
        )
    )
    await session.commit()

    dto = RoomDTO(
        id=room.id,
        type=room.type,
        title=room.title,
        member_ids=members,
        created_by=host_id,
        context_reason=room.context_reason,
        last_message=ice_msg.content[:42],
        created_at=now,
    )

    await ws_hub.send_to_members(
        [pa.id, pb.id],
        "room:created",
        {
            "room": dto.model_dump(),
            "host_name": host_npc.name,
            "icebreaker_msg": ice_msg.content,
        },
    )
    await ws_hub.broadcast(
        "ripple:pulse",
        {
            "from_id": host_id,
            "to_id": pa.id,
            "fact_summary": f"{host_npc.name}撮合 {pa.name} × {pb.name} 破冰建群",
            "sentiment": "positive",
        },
    )
    return dto


async def generate_diaries_for_all_npcs(session: AsyncSession, day: int, phase: str) -> list[dict]:
    npcs = (await session.execute(select(Actor).where(Actor.type == "npc"))).scalars().all()
    now = utc_now_iso()
    created: list[dict] = []
    for npc in npcs:
        mems = (
            await session.execute(
                select(Memory)
                .where(Memory.owner_id == npc.id)
                .order_by(desc(Memory.created_at))
                .limit(4)
            )
        ).scalars().all()
        mem_texts = [m.summary for m in mems]
        npc_dict = {"id": npc.id, "name": npc.name, "persona": npc.persona}
        if settings.is_live_llm:
            try:
                diary_text = await llm_gateway.generate_text(
                    build_diary_prompt(npc_dict, day, phase, mem_texts), tier="fast", max_tokens=160
                )
            except Exception:
                diary_text = await llm_gateway.mock.generate_diary(npc_dict, day, mem_texts)
        else:
            diary_text = await llm_gateway.mock.generate_diary(npc_dict, day, mem_texts)

        diary_text = diary_text.strip()
        session.add(
            Memory(
                id=f"diary_{uuid.uuid4().hex[:10]}",
                owner_id=npc.id,
                kind="diary",
                summary=diary_text,
                involved_ids_json="[]",
                importance=8,
                day=day,
                phase=phase,
                created_at=now,
            )
        )
        created.append({"npc_id": npc.id, "npc_name": npc.name, "diary": diary_text})
    await session.commit()
    return created


async def generate_daily_newspaper(session: AsyncSession, day: int) -> Newspaper:
    existing = await session.get(Newspaper, day)
    if existing:
        return existing

    logs = (
        await session.execute(
            select(RippleLog).order_by(desc(RippleLog.created_at)).limit(10)
        )
    ).scalars().all()
    humans = (await session.execute(select(Actor).where(Actor.type == "human"))).scalars().all()
    player_names = [h.name for h in humans]
    highlights = [l.headline_snippet for l in logs]

    if settings.is_live_llm:
        fallback = await llm_gateway.mock.generate_newspaper(day, highlights, player_names)
        draft = await llm_gateway.generate_structured(
            build_newspaper_prompt(day, highlights, player_names),
            NewspaperDraft,
            fallback=fallback,
            tier="smart",
        )
    else:
        draft = await llm_gateway.mock.generate_newspaper(day, highlights, player_names)

    paper = Newspaper(
        day=day,
        headline=draft.headline,
        lead_story=draft.lead_story,
        gossip_json=jdump(draft.gossip_corner[:3]),
        daily_hot_topic=draft.daily_hot_topic,
        featured_json=jdump([h.id for h in humans] + ["npc_azhe", "npc_linyi"]),
        created_at=utc_now_iso(),
    )
    session.add(paper)
    await session.commit()
    await ws_hub.broadcast(
        "newspaper:published",
        {
            "day": paper.day,
            "headline": paper.headline,
            "lead_story": paper.lead_story,
            "gossip_corner": paper.gossip_corner,
            "daily_hot_topic": paper.daily_hot_topic,
            "featured_actors": paper.featured_actors,
            "created_at": paper.created_at,
        },
    )
    return paper


async def advance_phase(session: AsyncSession) -> dict[str, Any]:
    """Advances world time: morning -> evening -> night -> next day morning."""
    world = await session.get(WorldState, 1)
    assert world is not None

    idx = PHASE_ORDER.index(world.phase)
    if idx == len(PHASE_ORDER) - 1:
        world.day += 1
        world.phase = "morning"
    else:
        world.phase = PHASE_ORDER[idx + 1]
    world.tick_count += 1
    world.updated_at = utc_now_iso()

    # Reset per-phase farming counters
    edges = (await session.execute(select(SocialEdge))).scalars().all()
    for e in edges:
        e.interaction_count = 0

    # Move NPCs according to their schedule
    npcs = (await session.execute(select(Actor).where(Actor.type == "npc"))).scalars().all()
    used_counts: dict[str, int] = {}
    moved_payloads: list[dict] = []
    for npc in npcs:
        sched = npc.persona.get("schedule", {})
        target_loc = sched.get(world.phase, npc.location)
        gx, gy = _assign_seat(target_loc, used_counts)
        npc.location, npc.grid_x, npc.grid_y = target_loc, gx, gy
        npc.current_activity = PHASE_ACTIVITIES.get(npc.id, {}).get(world.phase, "在街区闲逛")
        moved_payloads.append(
            {
                "actor_id": npc.id,
                "location": npc.location,
                "grid_x": gx,
                "grid_y": gy,
                "mood": npc.mood,
                "mood_score": npc.mood_score,
                "activity": npc.current_activity,
            }
        )

    await session.commit()

    banner = {
        "morning": f"第 {world.day} 天·清晨阳光洒满青石板，新的一期《回声早报》已贴上公告栏！",
        "evening": f"第 {world.day} 天·落日余晖亮起，街坊们开始串门交换白天的八卦……",
        "night": f"第 {world.day} 天·夜幕降临，老街桌游吧霓虹亮起，《谁在说谎》即将开局！",
    }[world.phase]

    await ws_hub.broadcast(
        "world:phase_changed",
        {"day": world.day, "phase": world.phase, "phase_cn": PHASE_NAMES[world.phase], "banner_text": banner},
    )
    for mp in moved_payloads:
        await ws_hub.broadcast("world:actor_moved", mp)

    side_effects: dict[str, Any] = {"banner": banner}

    if world.phase == "evening":
        pair = ("npc_linyi", "npc_azhe") if world.day % 2 == 1 else ("npc_laozhou", "npc_xiaoman")
        side_effects["encounter"] = await trigger_npc_encounter(session, pair[0], pair[1], "cafe")
        matched = await try_ai_matchmaking(session, force=False)
        if matched:
            side_effects["matchmaking_room"] = matched.model_dump()
    elif world.phase == "night":
        side_effects["diaries"] = await generate_diaries_for_all_npcs(session, world.day, world.phase)
    elif world.phase == "morning" and world.day > 1:
        paper = await generate_daily_newspaper(session, world.day)
        side_effects["newspaper"] = {"day": paper.day, "headline": paper.headline}

    return {"day": world.day, "phase": world.phase, "side_effects": side_effects}
