"""WebSocket connection manager for live reading streaming.

Clients subscribe to /ws/live and receive every ingested reading in real time.
Optionally filter by device_id via query params (?device_id=xyz).
"""
from fastapi import WebSocket
from typing import Dict, List, Set
import asyncio
import logging
import json

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        # device_id -> set of websockets subscribed to it
        self._by_device: Dict[str, Set[WebSocket]] = {}
        # all-devices subscribers (device_id == "*")
        self._all: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket, device_id: str = "*"):
        await ws.accept()
        if device_id == "*":
            self._all.add(ws)
        else:
            self._by_device.setdefault(device_id, set()).add(ws)
        logger.info(f"WS client connected (device={device_id})")

    def disconnect(self, ws: WebSocket, device_id: str = "*"):
        if device_id == "*":
            self._all.discard(ws)
        else:
            if device_id in self._by_device:
                self._by_device[device_id].discard(ws)
                if not self._by_device[device_id]:
                    del self._by_device[device_id]

    async def broadcast(self, message: dict):
        """Send a reading to all matching subscribers."""
        data = json.dumps(message, default=str)
        dead = []
        targets = list(self._all)
        if message.get("device_id") in self._by_device:
            targets += list(self._by_device[message["device_id"]])

        for ws in targets:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)

        for ws in dead:
            self.disconnect(ws)

    async def broadcast_alarm(self, alert: dict):
        await self.broadcast({"type": "alert", "data": alert})


manager = ConnectionManager()