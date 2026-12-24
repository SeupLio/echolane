from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketHub:
    """In-process WebSocket hub tracking all connected human players."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    async def connect(self, player_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.setdefault(player_id, set()).add(ws)

    def disconnect(self, player_id: str, ws: WebSocket) -> bool:
        """Removes socket; returns True if player has no remaining active sockets."""
        conns = self._connections.get(player_id)
        if not conns:
            return True
        conns.discard(ws)
        if not conns:
            self._connections.pop(player_id, None)
            return True
        return False

    def online_player_ids(self) -> list[str]:
        return list(self._connections.keys())

    @staticmethod
    def _envelope(event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"type": event_type, "ts": int(time.time() * 1000), "payload": payload}

    async def send_to_player(self, player_id: str, event_type: str, payload: dict[str, Any]) -> None:
        conns = list(self._connections.get(player_id, set()))
        if not conns:
            return
        msg = self._envelope(event_type, payload)
        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(player_id, ws)

    async def send_to_members(self, member_ids: list[str], event_type: str, payload: dict[str, Any]) -> None:
        for mid in set(member_ids):
            if mid in self._connections:
                await self.send_to_player(mid, event_type, payload)

    async def broadcast(
        self,
        event_type: str,
        payload: dict[str, Any],
        exclude_player_id: str | None = None,
    ) -> None:
        msg = self._envelope(event_type, payload)
        for pid in list(self._connections.keys()):
            if exclude_player_id and pid == exclude_player_id:
                continue
            for ws in list(self._connections.get(pid, set())):
                try:
                    await ws.send_json(msg)
                except Exception:
                    self.disconnect(pid, ws)


ws_hub = WebSocketHub()
