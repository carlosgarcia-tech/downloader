"""SQLite-backed job queue with an in-memory live-object registry."""

import asyncio
import json
from collections.abc import Coroutine
from datetime import UTC, datetime
from typing import Any, TypeVar

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    delete,
    event,
    select,
    text,
    update,
)
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings
from app.core.logging import get_logger
from app.models.job import (
    AudioFormat,
    AudioQuality,
    DownloadMode,
    Job,
    JobStatus,
    SongProgress,
    VideoQuality,
)

logger = get_logger(__name__)
T = TypeVar("T")

ACTIVE_STATUSES = frozenset(
    {
        JobStatus.QUEUED,
        JobStatus.STARTING,
        JobStatus.DOWNLOADING,
        JobStatus.PROCESSING,
    }
)
ACTIVE_STATUS_VALUES = frozenset(status.value for status in ACTIVE_STATUSES)
TERMINAL_STATUS_VALUES = frozenset(
    {JobStatus.COMPLETED.value, JobStatus.ERROR.value, JobStatus.CANCELLED.value}
)


class Base(DeclarativeBase):
    pass


class JobModel(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    url: Mapped[str] = mapped_column(String(2048))
    mode: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.QUEUED.value)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    eta: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_title: Mapped[str] = mapped_column(String(512), default="")
    item_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    item_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC)
    )
    audio_format: Mapped[str] = mapped_column(
        String(16), default=AudioFormat.MP3.value
    )
    audio_quality: Mapped[str] = mapped_column(
        String(16), default=AudioQuality.Q320.value
    )
    video_quality: Mapped[str] = mapped_column(
        String(16), default=VideoQuality.BEST.value
    )
    folder: Mapped[str] = mapped_column(String(256), default="")
    output_path: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    output_files: Mapped[str | None] = mapped_column(Text, nullable=True)
    playlist_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    thumbnail: Mapped[str | None] = mapped_column(Text, nullable=True)
    songs: Mapped[str | None] = mapped_column(Text, nullable=True)

    def to_job(self) -> Job:
        """Convert the ORM row into the API-facing job model."""
        return Job(
            id=self.id,
            url=self.url,
            mode=DownloadMode(self.mode),
            status=JobStatus(self.status),
            progress=self.progress,
            speed=self.speed,
            eta=self.eta,
            current_title=self.current_title,
            item_index=self.item_index,
            item_count=self.item_count,
            error=self.error,
            cancel_requested=self.cancel_requested,
            created_at=self.created_at,
            updated_at=self.updated_at,
            audio_format=AudioFormat(self.audio_format),
            audio_quality=AudioQuality(self.audio_quality),
            video_quality=VideoQuality(self.video_quality),
            folder=self.folder,
            output_path=self.output_path,
            output_files=json.loads(self.output_files) if self.output_files else None,
            # Derived: any ?list= URL or a job that resolved a playlist title.
            is_playlist="list=" in self.url or bool(self.playlist_title),
            playlist_title=self.playlist_title,
            thumbnail=self.thumbnail,
            songs=(
                [SongProgress(**song) for song in json.loads(self.songs)]
                if self.songs
                else None
            ),
        )

    @classmethod
    def from_job(cls, job: Job) -> "JobModel":
        """Build an ORM row from a job model."""
        return cls(
            id=job.id,
            url=str(job.url),
            mode=job.mode.value,
            status=job.status.value,
            progress=job.progress,
            speed=job.speed,
            eta=job.eta,
            current_title=job.current_title,
            item_index=job.item_index,
            item_count=job.item_count,
            error=job.error,
            cancel_requested=job.cancel_requested,
            created_at=job.created_at,
            updated_at=job.updated_at,
            audio_format=job.audio_format.value,
            audio_quality=job.audio_quality.value,
            video_quality=job.video_quality.value,
            folder=job.folder,
            output_path=job.output_path,
            output_files=json.dumps(job.output_files) if job.output_files else None,
            playlist_title=job.playlist_title,
            thumbnail=job.thumbnail,
            songs=json.dumps([song.model_dump() for song in job.songs])
            if job.songs
            else None,
        )


class JobQueue:
    """Persist jobs in SQLite and expose the live objects workers mutate."""

    def __init__(self, database_url: str | None = None):
        self.engine = create_async_engine(database_url or settings.database_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)
        self._memory: dict[str, Job] = {}
        self._main_loop: asyncio.AbstractEventLoop | None = None

        @event.listens_for(self.engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

    def set_main_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Store the FastAPI loop used by the synchronous worker wrappers."""
        self._main_loop = loop

    def register(self, job_id: str, job: Job) -> None:
        """Track the live job object a worker thread is mutating."""
        self._memory[job_id] = job

    def unregister(self, job_id: str) -> None:
        """Forget a finished job's live object."""
        self._memory.pop(job_id, None)

    async def init(self) -> None:
        """Create missing tables and recover jobs interrupted by a crash."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            for column, ddl in (("thumbnail", "TEXT"), ("songs", "TEXT")):
                try:
                    await conn.execute(
                        text(f"ALTER TABLE jobs ADD COLUMN {column} {ddl}")
                    )
                except OperationalError:
                    logger.debug("Column %s already exists", column)

            result = await conn.execute(
                update(JobModel)
                .where(JobModel.status.in_(ACTIVE_STATUS_VALUES))
                .values(
                    status=JobStatus.ERROR.value,
                    error="Servidor reiniciado — trabajo interrumpido",
                )
            )
            if result.rowcount:
                logger.info("Reset %d stuck jobs after restart", result.rowcount)

    async def close(self) -> None:
        """Dispose the database engine."""
        await self.engine.dispose()

    async def create(self, job: Job) -> Job:
        """Persist a new job and return its stored representation."""
        async with self.session_factory() as session:
            model = JobModel.from_job(job)
            session.add(model)
            await session.commit()
            return model.to_job()

    async def get(self, job_id: str) -> Job | None:
        """Return one job by id, or ``None`` when it does not exist."""
        async with self.session_factory() as session:
            model = await session.get(JobModel, job_id)
            return model.to_job() if model else None

    async def update(self, job: Job) -> Job:
        """Apply a full job snapshot, never reverting a terminal status."""
        async with self.session_factory() as session:
            model = await session.get(JobModel, job.id)
            if not model:
                return job
            if (
                model.status in TERMINAL_STATUS_VALUES
                and job.status.value not in TERMINAL_STATUS_VALUES
            ):
                return model.to_job()

            model.status = job.status.value
            model.progress = job.progress
            model.speed = job.speed
            model.eta = job.eta
            model.current_title = job.current_title
            model.item_index = job.item_index
            model.item_count = job.item_count
            model.error = job.error
            # Preserve cancel flags raised between snapshots.
            model.cancel_requested = job.cancel_requested or model.cancel_requested
            model.output_path = job.output_path
            model.output_files = json.dumps(job.output_files) if job.output_files else None
            model.playlist_title = job.playlist_title
            model.thumbnail = job.thumbnail
            model.songs = (
                json.dumps([song.model_dump() for song in job.songs])
                if job.songs
                else None
            )
            model.updated_at = datetime.now(UTC)
            await session.commit()
            return model.to_job()

    async def update_progress(
        self,
        job_id: str,
        *,
        progress: float,
        speed: float | None,
        current_title: str,
        item_index: int | None,
        item_count: int | None,
        songs: list[SongProgress] | None = None,
        thumbnail: str | None = None,
        output_files: list[str] | None = None,
    ) -> None:
        """Write only live progress fields, preserving identity and terminal state."""
        async with self.session_factory() as session:
            model = await session.get(JobModel, job_id)
            if not model or model.status in TERMINAL_STATUS_VALUES:
                return

            model.progress = progress
            model.speed = speed
            model.current_title = current_title
            model.item_index = item_index
            model.item_count = item_count
            if songs is not None:
                model.songs = json.dumps([song.model_dump() for song in songs])
            if thumbnail is not None:
                model.thumbnail = thumbnail
            if output_files is not None:
                model.output_files = json.dumps(output_files) if output_files else None
            model.updated_at = datetime.now(UTC)
            await session.commit()

    async def list_all(self) -> list[Job]:
        """Return every job, newest first."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(JobModel).order_by(JobModel.created_at.desc())
            )
            return [model.to_job() for model in result.scalars().all()]

    async def delete(self, job_id: str) -> bool:
        """Hard-delete a job row (used when retrying replaces the old job)."""
        async with self.session_factory() as session:
            model = await session.get(JobModel, job_id)
            if not model:
                return False
            await session.delete(model)
            await session.commit()
            return True

    async def cancel(self, job_id: str) -> bool:
        """Flag an active job for cancellation, including its live object."""
        async with self.session_factory() as session:
            model = await session.get(JobModel, job_id)
            if not model or model.status not in ACTIVE_STATUS_VALUES:
                return False

            model.cancel_requested = True
            await session.commit()
            live = self._memory.get(job_id)
            if live:
                live.cancel_requested = True
            return True

    async def clear_finished(self) -> int:
        """Delete completed, failed and cancelled jobs. Returns rows removed."""
        async with self.session_factory() as session:
            result = await session.execute(
                delete(JobModel).where(
                    JobModel.status.in_(
                        [
                            JobStatus.COMPLETED.value,
                            JobStatus.ERROR.value,
                            JobStatus.CANCELLED.value,
                        ]
                    )
                )
            )
            await session.commit()
            return int(getattr(result, "rowcount", 0))

    def _run_sync(self, coroutine: Coroutine[Any, Any, T]) -> T:
        if self._main_loop is None:
            return asyncio.run(coroutine)
        future = asyncio.run_coroutine_threadsafe(coroutine, self._main_loop)
        return future.result(timeout=10)

    def update_sync(self, job: Job) -> Job:
        """Run :meth:`update` from a worker thread."""
        return self._run_sync(self.update(job))

    def update_progress_sync(
        self,
        job_id: str,
        *,
        progress: float,
        speed: float | None,
        current_title: str,
        item_index: int | None,
        item_count: int | None,
        songs: list[SongProgress] | None = None,
        thumbnail: str | None = None,
        output_files: list[str] | None = None,
    ) -> None:
        """Run :meth:`update_progress` from a worker thread."""
        self._run_sync(
            self.update_progress(
                job_id,
                progress=progress,
                speed=speed,
                current_title=current_title,
                item_index=item_index,
                item_count=item_count,
                songs=songs,
                thumbnail=thumbnail,
                output_files=output_files,
            )
        )


job_queue = JobQueue()
