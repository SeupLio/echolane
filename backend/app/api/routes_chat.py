from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services.chat_service import (
    ensure_dm_room,
    get_room_messages,
    handle_chat_send,
    list_rooms_for_player,
)

router = APIRouter(prefix="/api/rooms", tags=["chat"])


class OpenDmRequest(BaseModel):
    player_id: str
    target_id: str


class SendMessageRequest(BaseModel):
    sender_id: str
    content: str = Field(min_length=1, max_length=500)
    run_judge_inline: bool = False


@router.get("")
async def get_rooms(player_id: str = Query(...), session: AsyncSession = Depends(get_db)):
    rooms = await list_rooms_for_player(session, player_id)
    return {"rooms": [r.model_dump() for r in rooms]}


@router.post("/dm")
async def open_dm(req: OpenDmRequest, session: AsyncSession = Depends(get_db)):
    room = await ensure_dm_room(session, req.player_id, req.target_id)
    messages = await get_room_messages(session, room.id)
    rooms = await list_rooms_for_player(session, req.player_id)
    room_dto = next((r.model_dump() for r in rooms if r.id == room.id), None)
    return {"room": room_dto, "messages": [m.model_dump() for m in messages]}


@router.get("/{room_id}/messages")
async def room_messages(room_id: str, session: AsyncSession = Depends(get_db)):
    msgs = await get_room_messages(session, room_id)
    return {"messages": [m.model_dump() for m in msgs]}


@router.post("/{room_id}/messages")
async def send_room_message(
    room_id: str,
    req: SendMessageRequest,
    session: AsyncSession = Depends(get_db),
):
    try:
        return await handle_chat_send(
            session=session,
            room_id=room_id,
            sender_id=req.sender_id,
            content=req.content,
            run_judge_inline=req.run_judge_inline,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
