import asyncio
import json
from typing import Dict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self._connections: Dict[str, WebSocket] = {}
        self._queues: Dict[str, asyncio.Queue] = {}

    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        self._connections[task_id] = websocket
        self._queues[task_id] = asyncio.Queue()

    def disconnect(self, task_id: str):
        self._connections.pop(task_id, None)
        self._queues.pop(task_id, None)

    async def send(self, task_id: str, message: dict):
        ws = self._connections.get(task_id)
        if ws:
            try:
                await ws.send_text(json.dumps(message, ensure_ascii=False))
            except Exception:
                self.disconnect(task_id)

    def is_connected(self, task_id: str) -> bool:
        return task_id in self._connections


manager = ConnectionManager()


@router.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await manager.connect(websocket, task_id)
    try:
        while True:
            # 保持连接，等待 ping
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # 发送心跳
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(task_id)
