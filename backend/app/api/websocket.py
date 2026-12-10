"""WebSocket fan-out of queue snapshots."""

import asyncio

from fastapi import WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
from app.models.job import Job
from app.services.job_queue import job_queue

logger = get_logger(__name__)


class ConnectionManager:
    """Track connected WebSocket clients and broadcast snapshots."""

    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept and register a client."""
        await websocket.accept()
        self.active.append(websocket)
        logger.info("WebSocket connected, total: %d", len(self.active))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a client if present."""
        if websocket in self.active:
            self.active.remove(websocket)
            logger.info("WebSocket disconnected, total: %d", len(self.active))

    async def broadcast(self, jobs: list[Job]) -> None:
        """Send a snapshot to every client, dropping dead connections."""
        payload = [job.to_dict() for job in jobs]
        dead: list[WebSocket] = []
        for websocket in self.active:
            try:
                await websocket.send_json(payload)
            except Exception as exc:
                logger.debug("Broadcast failed for client, removing: %s", exc)
                dead.append(websocket)
        for websocket in dead:
            self.disconnect(websocket)


manager = ConnectionManager()


async def ws_endpoint(websocket: WebSocket) -> None:
    """Push the current queue on connect and keep the socket open."""
    await manager.connect(websocket)
    try:
        jobs = await job_queue.list_all()
        await websocket.send_json([job.to_dict() for job in jobs])
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as exc:
        logger.error("WebSocket error: %s", exc)
        manager.disconnect(websocket)


async def broadcast_loop() -> None:
    """Broadcast changed snapshots every 0.5s, skipping work with no clients."""
    last_sent: list[Job] | None = None
    while True:
        try:
            if not manager.active:
                last_sent = None
            else:
                jobs = await job_queue.list_all()
                if jobs != last_sent:
                    await manager.broadcast(jobs)
                    last_sent = jobs
        except Exception as exc:
            logger.error("Broadcast loop error: %s", exc)
        await asyncio.sleep(0.5)
