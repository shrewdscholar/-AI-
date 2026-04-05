from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._user: dict[int, list[WebSocket]] = defaultdict(list)
        self._conversation: dict[int, list[WebSocket]] = defaultdict(list)
        self._agents: list[WebSocket] = []

    async def connect_user(self, user_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self._user[user_id].append(ws)

    async def connect_conversation(self, conv_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self._conversation[conv_id].append(ws)

    async def connect_agent_broadcast(self, ws: WebSocket) -> None:
        await ws.accept()
        self._agents.append(ws)

    def disconnect_user(self, user_id: int, ws: WebSocket) -> None:
        if ws in self._user[user_id]:
            self._user[user_id].remove(ws)

    def disconnect_conversation(self, conv_id: int, ws: WebSocket) -> None:
        if ws in self._conversation[conv_id]:
            self._conversation[conv_id].remove(ws)

    def disconnect_agent(self, ws: WebSocket) -> None:
        if ws in self._agents:
            self._agents.remove(ws)

    async def send_json_user(self, user_id: int, data: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in self._user.get(user_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_user(user_id, ws)

    async def send_json_conversation(self, conv_id: int, data: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in self._conversation.get(conv_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_conversation(conv_id, ws)

    async def broadcast_agents(self, data: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in self._agents:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_agent(ws)


manager = ConnectionManager()
