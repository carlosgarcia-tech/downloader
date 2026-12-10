from datetime import UTC, datetime

import pytest

from app.models.job import DownloadMode, JobStatus, SongProgress
from app.services.job_queue import JobModel


class TestJobQueue:
    @pytest.mark.asyncio
    async def test_create_job(self, test_job_queue, sample_job):
        created = await test_job_queue.create(sample_job)
        assert created.id == sample_job.id
        assert created.status == JobStatus.QUEUED

    @pytest.mark.asyncio
    async def test_get_job(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        retrieved = await test_job_queue.get(sample_job.id)
        assert retrieved is not None
        assert retrieved.url == sample_job.url

    @pytest.mark.asyncio
    async def test_get_nonexistent_job(self, test_job_queue):
        assert await test_job_queue.get("nonexistent") is None

    @pytest.mark.asyncio
    async def test_update_job(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        sample_job.status = JobStatus.DOWNLOADING
        sample_job.progress = 50.0
        updated = await test_job_queue.update(sample_job)
        assert updated.status == JobStatus.DOWNLOADING
        assert updated.progress == 50.0

    @pytest.mark.asyncio
    async def test_update_cannot_revert_terminal_status(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        sample_job.status = JobStatus.COMPLETED
        await test_job_queue.update(sample_job)

        sample_job.status = JobStatus.DOWNLOADING
        updated = await test_job_queue.update(sample_job)
        assert updated.status == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_update_progress_preserves_identity(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        sample_job.playlist_title = "Mi playlist"
        sample_job.status = JobStatus.DOWNLOADING
        await test_job_queue.update(sample_job)

        await test_job_queue.update_progress(
            sample_job.id,
            progress=42.0,
            speed=1024.0,
            current_title="Descargando 1 de 3",
            item_index=1,
            item_count=3,
            songs=[SongProgress(index=1, total=3, title="A", status="downloading")],
        )

        stored = await test_job_queue.get(sample_job.id)
        assert stored.status == JobStatus.DOWNLOADING
        assert stored.playlist_title == "Mi playlist"
        assert stored.progress == 42.0
        assert stored.songs is not None
        assert stored.songs[0].title == "A"

    @pytest.mark.asyncio
    async def test_update_progress_skips_terminal_jobs(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        sample_job.status = JobStatus.COMPLETED
        await test_job_queue.update(sample_job)

        await test_job_queue.update_progress(
            sample_job.id,
            progress=10.0,
            speed=None,
            current_title="late write",
            item_index=0,
            item_count=1,
        )
        stored = await test_job_queue.get(sample_job.id)
        assert stored.progress == 0.0
        assert stored.current_title == ""

    @pytest.mark.asyncio
    async def test_list_jobs(self, test_job_queue, sample_job, sample_video_job):
        await test_job_queue.create(sample_job)
        await test_job_queue.create(sample_video_job)
        assert len(await test_job_queue.list_all()) == 2

    @pytest.mark.asyncio
    async def test_cancel_job(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        assert await test_job_queue.cancel(sample_job.id) is True
        assert (await test_job_queue.get(sample_job.id)).cancel_requested is True

    @pytest.mark.asyncio
    async def test_cancel_flags_live_object(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        test_job_queue.register(sample_job.id, sample_job)
        await test_job_queue.cancel(sample_job.id)
        assert sample_job.cancel_requested is True
        test_job_queue.unregister(sample_job.id)

    @pytest.mark.asyncio
    async def test_cancel_nonexistent_job(self, test_job_queue):
        assert await test_job_queue.cancel("nonexistent") is False

    @pytest.mark.asyncio
    async def test_cancel_completed_job(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        sample_job.status = JobStatus.COMPLETED
        await test_job_queue.update(sample_job)
        assert await test_job_queue.cancel(sample_job.id) is False

    @pytest.mark.asyncio
    async def test_clear_finished(self, test_job_queue, sample_job, sample_video_job):
        await test_job_queue.create(sample_job)
        await test_job_queue.create(sample_video_job)
        sample_job.status = JobStatus.COMPLETED
        sample_video_job.status = JobStatus.ERROR
        await test_job_queue.update(sample_job)
        await test_job_queue.update(sample_video_job)

        assert await test_job_queue.clear_finished() == 2
        assert await test_job_queue.list_all() == []

    @pytest.mark.asyncio
    async def test_delete(self, test_job_queue, sample_job):
        await test_job_queue.create(sample_job)
        assert await test_job_queue.delete(sample_job.id) is True
        assert await test_job_queue.get(sample_job.id) is None
        assert await test_job_queue.delete("missing") is False


class TestJobModel:
    def test_job_model_to_job(self):
        model = JobModel(
            id="test123",
            url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            mode="audio",
            status="queued",
            progress=0.0,
            audio_format="mp3",
            audio_quality="320",
            video_quality="best",
            folder="test",
            current_title="",
            cancel_requested=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        job = model.to_job()
        assert job.id == "test123"
        assert job.mode == DownloadMode.AUDIO
        assert job.status == JobStatus.QUEUED

    def test_job_model_from_job(self, sample_job):
        model = JobModel.from_job(sample_job)
        assert model.id == sample_job.id
        assert model.mode == sample_job.mode.value
        assert model.status == sample_job.status.value

    def test_songs_roundtrip(self, sample_job):
        sample_job.songs = [
            SongProgress(index=0, total=2, title="A", status="completed", progress=100.0),
            SongProgress(index=1, total=2, title="B", status="pending"),
        ]
        sample_job.thumbnail = "https://img.example/cover.jpg"
        restored = JobModel.from_job(sample_job).to_job()
        assert restored.thumbnail == "https://img.example/cover.jpg"
        assert restored.songs == sample_job.songs

    def test_is_playlist_derived(self, sample_job):
        sample_job.url = "https://www.youtube.com/playlist?list=PL123"
        assert JobModel.from_job(sample_job).to_job().is_playlist is True
        sample_job.url = "https://www.youtube.com/watch?v=abc"
        assert JobModel.from_job(sample_job).to_job().is_playlist is False
        sample_job.playlist_title = "Mi lista"
        assert JobModel.from_job(sample_job).to_job().is_playlist is True
