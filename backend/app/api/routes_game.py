from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.game.fsm import (
    advance_round_or_settle,
    create_game,
    enter_voting_phase,
    get_active_game,
    send_discussion,
    send_whisper,
    submit_claim,
    submit_vote,
)
from app.game.rumor_chain import (
    RUMOR_SEED_PROMPTS,
    create_rumor_game,
    get_latest_rumor_game,
    submit_human_relay,
    submit_rumor_vote,
)
from app.schemas import CreateGameRequest

router = APIRouter(prefix="/api/game", tags=["game"])


class ClaimRequest(BaseModel):
    actor_id: str
    claimed_truth: bool
    speech: str = Field(default="", max_length=200)


class DiscussRequest(BaseModel):
    actor_id: str
    content: str = Field(min_length=1, max_length=200)


class WhisperRequest(BaseModel):
    from_id: str
    to_id: str
    content: str = Field(min_length=1, max_length=200)


class VoteRequest(BaseModel):
    actor_id: str
    choice: str


class ActionActorRequest(BaseModel):
    actor_id: str | None = None


@router.get("/active")
async def active_game(viewer_id: str | None = Query(default=None), session: AsyncSession = Depends(get_db)):
    game = await get_active_game(session, viewer_id=viewer_id)
    return {"game": game}


@router.post("/create")
async def api_create_game(req: CreateGameRequest, session: AsyncSession = Depends(get_db)):
    try:
        game = await create_game(session, req.host_id, req.invited_actor_ids)
        return {"game": game}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/claim")
async def api_claim(session_id: str, req: ClaimRequest, session: AsyncSession = Depends(get_db)):
    try:
        return {"game": await submit_claim(session, session_id, req.actor_id, req.claimed_truth, req.speech)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/discuss")
async def api_discuss(session_id: str, req: DiscussRequest, session: AsyncSession = Depends(get_db)):
    try:
        return {"game": await send_discussion(session, session_id, req.actor_id, req.content)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/whisper")
async def api_whisper(session_id: str, req: WhisperRequest, session: AsyncSession = Depends(get_db)):
    try:
        return {"game": await send_whisper(session, session_id, req.from_id, req.to_id, req.content)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/start-voting")
async def api_start_voting(
    session_id: str,
    req: ActionActorRequest | None = None,
    session: AsyncSession = Depends(get_db),
):
    try:
        return {
            "game": await enter_voting_phase(
                session, session_id, requester_id=req.actor_id if req else None
            )
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/vote")
async def api_vote(session_id: str, req: VoteRequest, session: AsyncSession = Depends(get_db)):
    try:
        return {"game": await submit_vote(session, session_id, req.actor_id, req.choice)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/next")
async def api_next(
    session_id: str,
    req: ActionActorRequest | None = None,
    session: AsyncSession = Depends(get_db),
):
    try:
        return {
            "game": await advance_round_or_settle(
                session, session_id, requester_id=req.actor_id if req else None
            )
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --- Mini-game #2: 《偏见传话筒 · Rumor Chain》 ---

class CreateRumorRequest(BaseModel):
    host_id: str
    seed_text: str = Field(default="", max_length=120)


class RelayRumorRequest(BaseModel):
    actor_id: str
    rewritten_text: str = Field(min_length=2, max_length=140)


class VoteRumorRequest(BaseModel):
    voter_id: str
    suspect_actor_id: str


@router.get("/rumor/seeds")
async def api_rumor_seeds():
    return {"seeds": RUMOR_SEED_PROMPTS}


@router.get("/rumor/active")
async def api_rumor_active(
    viewer_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    return {"rumor_game": await get_latest_rumor_game(session, viewer_id=viewer_id)}


@router.post("/rumor/create")
async def api_rumor_create(req: CreateRumorRequest, session: AsyncSession = Depends(get_db)):
    try:
        return {"rumor_game": await create_rumor_game(session, req.host_id, req.seed_text)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/rumor/{session_id}/relay")
async def api_rumor_relay(
    session_id: str,
    req: RelayRumorRequest,
    session: AsyncSession = Depends(get_db),
):
    try:
        return {
            "rumor_game": await submit_human_relay(
                session, session_id, req.actor_id, req.rewritten_text
            )
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/rumor/{session_id}/vote")
async def api_rumor_vote(
    session_id: str,
    req: VoteRumorRequest,
    session: AsyncSession = Depends(get_db),
):
    try:
        return {
            "rumor_game": await submit_rumor_vote(
                session, session_id, req.voter_id, req.suspect_actor_id
            )
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
