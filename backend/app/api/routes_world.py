from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws_hub import ws_hub
from app.config import settings
from app.db.database import drop_and_recreate_tables, get_db
from app.db.models import (
    Actor,
    ActorKnowledge,
    Fact,
    Memory,
    Newspaper,
    RippleLog,
    SocialEdge,
    WorldState,
    jdump,
    utc_now_iso,
)
from app.db.seed_world import (
    LOCATIONS,
    PHASE_NAMES,
    ensure_player_edges,
    seed_world_if_empty,
)
from app.schemas import (
    JoinRequest,
    NewspaperDTO,
    TriggerEncounterRequest,
    UpdateLlmConfigRequest,
)
from app.services.chat_service import list_rooms_for_player, send_welcome_from_linyi
from app.services.graph_service import actor_to_dto, edge_to_dto, get_graph
from app.services.ripple_service import trigger_npc_encounter
from app.services.sim_service import advance_phase, try_ai_matchmaking

router = APIRouter(prefix="/api", tags=["world"])


def _llm_status_dict() -> dict:
    return {
        "llm_mode": settings.llm_mode,
        "is_live_active": settings.is_live_llm,
        "llm_base_url": settings.llm_base_url,
        "fast_model": settings.fast_model,
        "smart_model": settings.smart_model,
        "has_api_key": bool(settings.effective_smart_api_key),
    }


@router.get("/health")
async def health():
    return {"status": "ok", "service": "echolane-backend", "llm": _llm_status_dict()}


@router.post("/auth/join")
async def join_world(req: JoinRequest, session: AsyncSession = Depends(get_db)):
    nickname = req.nickname.strip()
    # Reuse existing player if same nickname rejoins
    existing = (
        await session.execute(
            select(Actor).where(Actor.type == "human", Actor.name == nickname).limit(1)
        )
    ).scalar_one_or_none()

    if existing:
        player = existing
        player.is_online = True
        player.avatar_key = req.avatar_key or player.avatar_key
        if req.bio_tags:
            player.bio_tags_json = jdump(req.bio_tags[:4])
        await session.commit()
    else:
        humans_count = len((await session.execute(select(Actor).where(Actor.type == "human"))).scalars().all())
        plaza_seats = LOCATIONS[3]["seats"]
        seat = plaza_seats[humans_count % len(plaza_seats)]
        player = Actor(
            id=f"player_{uuid.uuid4().hex[:8]}",
            type="human",
            name=nickname,
            avatar_key=req.avatar_key,
            location="plaza",
            grid_x=seat["x"],
            grid_y=seat["y"],
            mood="happy",
            mood_score=40,
            current_activity="刚搬进回声里，四处张望",
            is_online=True,
            bio_tags_json=jdump(req.bio_tags[:4]),
            persona_json=None,
            created_at=utc_now_iso(),
        )
        session.add(player)
        await session.commit()
        await ensure_player_edges(session, player.id)

    await send_welcome_from_linyi(session, player)
    rooms = await list_rooms_for_player(session, player.id)
    dto = actor_to_dto(player).model_dump()

    await ws_hub.broadcast("world:actor_joined", {"actor": dto}, exclude_player_id=player.id)

    # Check if a second player just joined -> hint matchmaking
    return {
        "player": dto,
        "rooms": [r.model_dump() for r in rooms],
        "llm": _llm_status_dict(),
    }


@router.get("/world/state")
async def world_state(session: AsyncSession = Depends(get_db)):
    world = await session.get(WorldState, 1)
    if not world:
        await seed_world_if_empty(session)
        world = await session.get(WorldState, 1)
    assert world is not None

    actors = (await session.execute(select(Actor))).scalars().all()
    ripples = (
        await session.execute(select(RippleLog).order_by(desc(RippleLog.created_at)).limit(15))
    ).scalars().all()

    return {
        "day": world.day,
        "phase": world.phase,
        "phase_cn": PHASE_NAMES.get(world.phase, world.phase),
        "tick_count": world.tick_count,
        "active_game_id": world.active_game_id,
        "locations": LOCATIONS,
        "actors": [actor_to_dto(a).model_dump() for a in actors],
        "online_player_ids": ws_hub.online_player_ids(),
        "recent_ripples": [
            {
                "id": r.id,
                "day": r.day,
                "phase": r.phase,
                "event_type": r.event_type,
                "from_actor_id": r.from_actor_id,
                "to_actor_id": r.to_actor_id,
                "headline_snippet": r.headline_snippet,
                "created_at": r.created_at,
            }
            for r in ripples
        ],
        "llm": _llm_status_dict(),
    }


@router.get("/graph")
async def fetch_graph(
    view: Literal["player", "god"] = Query(default="player"),
    viewer_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    return (await get_graph(session, view=view, viewer_id=viewer_id)).model_dump()


@router.get("/newspaper/latest")
async def latest_newspaper(session: AsyncSession = Depends(get_db)):
    paper = (
        await session.execute(select(Newspaper).order_by(desc(Newspaper.day)).limit(1))
    ).scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="No newspaper available yet")
    return NewspaperDTO(
        day=paper.day,
        headline=paper.headline,
        lead_story=paper.lead_story,
        gossip_corner=paper.gossip_corner,
        daily_hot_topic=paper.daily_hot_topic,
        featured_actors=paper.featured_actors,
        created_at=paper.created_at,
    ).model_dump()


@router.get("/npcs/{npc_id}/inspector")
async def npc_inspector(npc_id: str, session: AsyncSession = Depends(get_db)):
    npc = await session.get(Actor, npc_id)
    if not npc:
        raise HTTPException(status_code=404, detail="Actor not found")

    memories = (
        await session.execute(
            select(Memory).where(Memory.owner_id == npc_id).order_by(desc(Memory.created_at)).limit(20)
        )
    ).scalars().all()

    know_rows = (
        await session.execute(
            select(ActorKnowledge, Fact)
            .join(Fact, ActorKnowledge.fact_id == Fact.id)
            .where(ActorKnowledge.actor_id == npc_id)
            .order_by(desc(ActorKnowledge.learned_at))
        )
    ).all()

    edges = (
        await session.execute(select(SocialEdge).where(SocialEdge.source_id == npc_id))
    ).scalars().all()
    actors_map = {a.id: a.name for a in (await session.execute(select(Actor))).scalars().all()}

    return {
        "actor": actor_to_dto(npc).model_dump(),
        "persona": npc.persona,
        "diaries": [
            {"id": m.id, "day": m.day, "phase": m.phase, "summary": m.summary, "created_at": m.created_at}
            for m in memories
            if m.kind == "diary"
        ],
        "memories": [
            {
                "id": m.id,
                "kind": m.kind,
                "day": m.day,
                "phase": m.phase,
                "summary": m.summary,
                "importance": m.importance,
                "created_at": m.created_at,
            }
            for m in memories
            if m.kind != "diary"
        ],
        "known_facts": [
            {
                "fact_id": f.id,
                "original_content": f.content,
                "perceived_text": ak.perceived_text,
                "is_distorted": ak.perceived_text != f.content,
                "sensitivity": f.sensitivity,
                "heard_from": actors_map.get(ak.heard_from, ak.heard_from),
                "hop_count": ak.hop_count,
            }
            for ak, f in know_rows
        ],
        "outgoing_edges": [
            {**edge_to_dto(e).model_dump(), "target_name": actors_map.get(e.target_id, e.target_id)}
            for e in edges
        ],
    }


@router.get("/world/facts")
async def world_facts(
    view: Literal["player", "god"] = Query(default="player"),
    viewer_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    actors_map = {a.id: a.name for a in (await session.execute(select(Actor))).scalars().all()}
    if view == "god" or not viewer_id:
        facts = (await session.execute(select(Fact).order_by(desc(Fact.created_at)))).scalars().all()
        knows = (await session.execute(select(ActorKnowledge))).scalars().all()
        holders_map: dict[str, list[dict]] = {}
        for ak in knows:
            holders_map.setdefault(ak.fact_id, []).append(
                {
                    "actor_id": ak.actor_id,
                    "actor_name": actors_map.get(ak.actor_id, ak.actor_id),
                    "perceived_text": ak.perceived_text,
                    "heard_from": actors_map.get(ak.heard_from, ak.heard_from),
                }
            )
        return {
            "facts": [
                {
                    "id": f.id,
                    "content": f.content,
                    "is_true": f.is_true,
                    "sensitivity": f.sensitivity,
                    "about_name": actors_map.get(f.about_actor_id, None) if f.about_actor_id else None,
                    "holders": holders_map.get(f.id, []),
                }
                for f in facts
            ]
        }

    rows = (
        await session.execute(
            select(ActorKnowledge, Fact)
            .join(Fact, ActorKnowledge.fact_id == Fact.id)
            .where(ActorKnowledge.actor_id == viewer_id)
            .order_by(desc(ActorKnowledge.learned_at))
        )
    ).all()
    return {
        "facts": [
            {
                "id": f.id,
                "content": ak.perceived_text,
                "is_true": f.is_true,
                "sensitivity": f.sensitivity,
                "heard_from": actors_map.get(ak.heard_from, ak.heard_from),
            }
            for ak, f in rows
        ]
    }


# --- Demo / Debug Console Endpoints ---

@router.post("/debug/advance-phase")
async def debug_advance_phase(session: AsyncSession = Depends(get_db)):
    return await advance_phase(session)


@router.post("/debug/trigger-encounter")
async def debug_trigger_encounter(req: TriggerEncounterRequest, session: AsyncSession = Depends(get_db)):
    try:
        return await trigger_npc_encounter(session, req.npc_a, req.npc_b, req.location)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/debug/trigger-matchmaking")
async def debug_trigger_matchmaking(session: AsyncSession = Depends(get_db)):
    room = await try_ai_matchmaking(session, force=True)
    if not room:
        raise HTTPException(status_code=400, detail="至少需要 2 位真人玩家入驻才能触发 AI 破冰撮合群（可再开一个标签页登录玩家 B）")
    return {"room": room.model_dump()}


@router.post("/debug/reset-world")
async def debug_reset_world(session: AsyncSession = Depends(get_db)):
    await session.close()
    await drop_and_recreate_tables()
    from app.db.database import get_session_maker

    async with get_session_maker()() as fresh:
        await seed_world_if_empty(fresh)
    await ws_hub.broadcast("world:reset", {"message": "世界已重置为 Day 1 初始状态"})
    return {"status": "reset_complete"}


@router.get("/debug/llm-config")
async def get_llm_config():
    return _llm_status_dict()


@router.post("/debug/llm-config")
async def update_llm_config(req: UpdateLlmConfigRequest):
    if req.llm_mode is not None:
        settings.llm_mode = req.llm_mode
    if req.llm_base_url is not None and req.llm_base_url.strip():
        settings.llm_base_url = req.llm_base_url.strip()
    if req.llm_api_key is not None:
        settings.llm_api_key = req.llm_api_key.strip()
    if req.fast_model is not None and req.fast_model.strip():
        settings.fast_model = req.fast_model.strip()
    if req.smart_model is not None and req.smart_model.strip():
        settings.smart_model = req.smart_model.strip()
    return _llm_status_dict()
