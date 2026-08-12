from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import asyncio
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        # device_id -> set of WebSocket (for live device streams )
        self.device_connections: Dict[str, set] = {}
        # clients subscribed to the global live feed (dashboard)
        self.global_connections: set = set()

    async def connect_device(self, device_id: str, websocket: WebSocket):
        await websocket.accept()
        if device_id not in self.device_connections:
            self.device_connections[device_id] = set()
        self.device_connections[device_id].add(websocket)

    def connect_global(self, websocket: WebSocket):
        self.global_connections.add(websocket)

    def disconnect_device(self, device_id: str, websocket: WebSocket):
        ws_set = self.device_connections.get(device_id, set())
        ws_set.discard(websocket)
        if not ws_set:
            self.device_connections.pop(device_id, None)

    def disconnect_global(self, websocket: WebSocket):
        self.global_connections.discard(websocket)

    async def broadcast_reading(self, reading: dict):
        """Send a reading to all subscribed clients and device listeners."""
        payload = json.dumps({"type": "reading", "data": reading}, default=str)
        disconnected = []
        for ws in list(self.global_connections):
            try:
                await ws.send_text(payload)
            except Exception as e:
                logger.warning(f"Global WS send failed: {e}")
                disconnected.append(ws)
        for ws in disconnected:
            self.global_connections.discard(ws)

        device_id = reading.get("device_id")
        if device_id:
            for ws in list(self.device_connections.get(device_id, set())):
                try:
                    await ws.send_text(payload)
                except Exception as e:
                    logger.warning(f"Device WS send failed: {e}")
                    self.disconnect_device(device_id, ws)

    async def broadcast_alert(self, alert: dict):
        """Notify all clients of an active alert."""
        payload = {"type": "alert", "data": alert}
        disconnected = []
        for ws in list(self.global_connections):
            try:
                await ws.send_text(json.dumps(payload, default=str))
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.global_connections.discard(ws)


manager = ConnectionManager()