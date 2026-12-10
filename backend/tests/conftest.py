import asyncio
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Make the backend package importable as ``app`` in tests.
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from app.models.job import AudioFormat, DownloadMode, Job, VideoQuality  # noqa: E402
from app.services.job_queue import JobQueue  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture
def test_job_queue(tmp_path):
    queue = JobQueue(database_url=f"sqlite+aiosqlite:///{tmp_path / 'jobs.db'}")
    asyncio.run(queue.init())
    yield queue
    asyncio.run(queue.close())


@pytest_asyncio.fixture
async def async_client(test_job_queue):
    """API client backed by a temp DB and a fake executor.

    Each test gets its own client IP so the process-wide rate limiter does not
    leak state across tests.
    """
    from app.api import routes

    transport = ASGITransport(
        app=app,
        client=(f"test-{uuid4().hex}", 12345),
    )
    with (
        patch.object(routes, "job_queue", test_job_queue),
        patch.object(routes, "executor", MagicMock()),
    ):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


@pytest.fixture
def sample_job():
    return Job(
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        mode=DownloadMode.AUDIO,
        audio_format=AudioFormat.MP3,
        audio_quality="320",
        video_quality=VideoQuality.BEST,
        folder="test_folder",
    )


@pytest.fixture
def sample_video_job():
    return Job(
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        mode=DownloadMode.VIDEO,
        video_quality=VideoQuality.Q1080,
        folder="test_video",
    )
