from __future__ import annotations

import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.api.ws_hub import ws_hub
from app.db.database import get_session_maker
from app.db.models import Actor
from app.db.seed_world import LOCATION_NAMES
from app.services.chat_service import handle_chat_send

logger = logging.getLogger(__name__)
router = APIRouter(tags=["ws"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, player_id: str = Query(...)):
    await ws_hub.connect(player_id, websocket)
    maker = get_session_maker()

    async with maker() as session:
        actor = await session.get(Actor, player_id)
        if actor:
            actor.is_online = True
            await session.commit()

    await ws_hub.broadcast("world:presence", {"online_player_ids": ws_hub.online_player_ids()})

    try:
        while True:
            data = await websocket.receive_json()
            ev_type = data.get("type", "")
            payload = data.get("payload", {}) or {}

            if ev_type == "ping":
                await ws_hub.send_to_player(player_id, "pong", {})

            elif ev_type == "player:move":
                loc = payload.get("location", "plaza")
                gx = float(payload.get("grid_x", 12.0))
                gy = float(payload.get("grid_y", 8.0))
                async with maker() as session:
                    actor = await session.get(Actor, player_id)
                    if actor:
                        actor.location = loc
                        actor.grid_x = gx
                        actor.grid_y = gy
                        actor.current_activity = f"在{LOCATION_NAMES.get(loc, loc)}闲逛"
                        await session.commit()
                        await ws_hub.broadcast(
                            "world:actor_moved",
                            {
                                "actor_id": actor.id,
                                "location": actor.location,
                                "grid_x": actor.grid_x,
                                "grid_y": actor.grid_y,
                                "mood": actor.mood,
                                "mood_score": actor.mood_score,
                                "activity": actor.current_activity,
                            },
                        )

            elif ev_type == "chat:send":
                room_id = payload.get("room_id", "")
                content = str(payload.get("content", "")).strip()
                if room_id and content:
                    async with maker() as session:
                        try:
                            await handle_chat_send(session, room_id, player_id, content)
                        except Exception as exc:
                            logger.warning("chat:send failed: %s", exc)
                            await ws_hub.send_to_player(
                                player_id, "error", {"message": f"发送失败：{exc}"}
                            )

    except WebSocketDisconnect:
        fully_offline = ws_hub.disconnect(player_id, websocket)
        if fully_offline:
            async with maker() as session:
                actor = await session.get(Actor, player_id)
                if actor:
                    actor.is_online = False
                    await session.commit()
            await ws_hub.broadcast("world:presence", {"online_player_ids": ws_hub.online_player_ids()})
