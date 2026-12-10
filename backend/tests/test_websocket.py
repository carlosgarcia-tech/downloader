import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.api.websocket import ConnectionManager, broadcast_loop, manager
from app.models.job import DownloadMode, Job


class TestConnectionManager:
    @pytest.mark.asyncio
    async def test_connect_disconnect(self):
        connection_manager = ConnectionManager()
        mock_ws = AsyncMock()

        await connection_manager.connect(mock_ws)
        assert len(connection_manager.active) == 1
        mock_ws.accept.assert_called_once()

        connection_manager.disconnect(mock_ws)
        assert connection_manager.active == []

    @pytest.mark.asyncio
    async def test_broadcast(self):
        connection_manager = ConnectionManager()
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()

        await connection_manager.connect(mock_ws1)
        await connection_manager.connect(mock_ws2)
        jobs = [
            Job(id="1", url="https://youtube.com/watch?v=1", mode=DownloadMode.AUDIO),
            Job(id="2", url="https://youtube.com/watch?v=2", mode=DownloadMode.VIDEO),
        ]

        await connection_manager.broadcast(jobs)

        mock_ws1.send_json.assert_called_once()
        mock_ws2.send_json.assert_called_once()
        assert len(mock_ws1.send_json.call_args[0][0]) == 2

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_connections(self):
        connection_manager = ConnectionManager()
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        mock_ws2.send_json.side_effect = Exception("Connection lost")

        await connection_manager.connect(mock_ws1)
        await connection_manager.connect(mock_ws2)
        await connection_manager.broadcast(
            [Job(id="1", url="https://youtube.com/watch?v=1", mode=DownloadMode.AUDIO)]
        )

        assert connection_manager.active == [mock_ws1]


class TestBroadcastLoop:
    @pytest.mark.asyncio
    async def test_broadcast_loop_sends_updates(self):
        first = Job(id="1", url="https://youtube.com/watch?v=1", mode=DownloadMode.AUDIO)
        second = Job(id="2", url="https://youtube.com/watch?v=2", mode=DownloadMode.VIDEO)
        calls = 0

        async def list_all():
            nonlocal calls
            calls += 1
            if calls == 1:
                return [first]
            if calls == 2:
                return [first, second]
            raise asyncio.CancelledError()

        with (
            patch.object(manager, "active", [AsyncMock()]),
            patch("app.api.websocket.job_queue") as mock_queue,
            patch(
                "app.api.websocket.manager.broadcast", new_callable=AsyncMock
            ) as mock_broadcast,
        ):
            mock_queue.list_all.side_effect = list_all
            try:
                await broadcast_loop()
            except asyncio.CancelledError:
                pass

        assert mock_broadcast.call_count == 2
        assert len(mock_broadcast.call_args_list[0][0][0]) == 1
        assert len(mock_broadcast.call_args_list[1][0][0]) == 2

    @pytest.mark.asyncio
    async def test_broadcast_loop_skips_queries_without_clients(self):
        with (
            patch.object(manager, "active", []),
            patch("app.api.websocket.job_queue") as mock_queue,
            patch(
                "app.api.websocket.asyncio.sleep",
                new=AsyncMock(side_effect=asyncio.CancelledError),
            ),
        ):
            try:
                await broadcast_loop()
            except asyncio.CancelledError:
                pass

        mock_queue.list_all.assert_not_called()
