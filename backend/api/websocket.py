import asyncio
import json
from typing import Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

_MAX_BUFFER = 300


class ConnectionManager:
    def __init__(self):
        self._connections: Dict[str, WebSocket] = {}
        # 持久消息缓冲：无论是否有连接都会写入，新客户端接入时重放历史
        self._buffers: Dict[str, List[str]] = {}

    def clear_buffer(self, task_id: str):
        """新一轮执行开始时清空历史，避免 ResultPage 收到旧消息"""
        self._buffers.pop(task_id, None)

    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        self._connections[task_id] = websocket
        # 重放已缓冲的消息（不清除，方便断线重连）
        for text in list(self._buffers.get(task_id, [])):
            try:
                await websocket.send_text(text)
            except Exception:
                break

    def disconnect(self, task_id: str, websocket: WebSocket):
        # 只有当前活跃连接才删除，避免新 WS 连上后被旧 WS 的 close 事件误删
        if self._connections.get(task_id) is websocket:
            self._connections.pop(task_id, None)

    async def send(self, task_id: str, message: dict):
        text = json.dumps(message, ensure_ascii=False)
        # 先写缓冲，保证消息不丢（即使当前 WS 是旧连接或无连接）
        buf = self._buffers.setdefault(task_id, [])
        buf.append(text)
        if len(buf) > _MAX_BUFFER:
            buf.pop(0)
        # 再推给当前活跃连接
        ws = self._connections.get(task_id)
        if ws:
            try:
                await ws.send_text(text)
            except Exception:
                self.disconnect(task_id, ws)

    def is_connected(self, task_id: str) -> bool:
        return task_id in self._connections


manager = ConnectionManager()


@router.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await manager.connect(websocket, task_id)
    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(task_id, websocket)
