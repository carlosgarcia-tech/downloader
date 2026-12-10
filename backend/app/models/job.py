"""Domain models for downloads and queue jobs."""

from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

FOLDER_MAX_LENGTH = 100


class JobStatus(str, Enum):
    QUEUED = "queued"
    STARTING = "starting"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


TERMINAL_STATUSES = frozenset(
    {JobStatus.COMPLETED, JobStatus.ERROR, JobStatus.CANCELLED}
)


class DownloadMode(str, Enum):
    AUDIO = "audio"
    VIDEO = "video"


class AudioFormat(str, Enum):
    MP3 = "mp3"
    M4A = "m4a"
    FLAC = "flac"


class AudioQuality(str, Enum):
    Q128 = "128"
    Q192 = "192"
    Q256 = "256"
    Q320 = "320"


class VideoQuality(str, Enum):
    BEST = "best"
    Q2160 = "2160"
    Q1440 = "1440"
    Q1080 = "1080"
    Q720 = "720"
    Q480 = "480"


def sanitize_folder(value: str) -> str:
    """Return a filesystem-safe single folder segment.

    Only alphanumerics, spaces, dots, hyphens and underscores survive. Leading
    and trailing dots are stripped so ``..`` can never escape the downloads
    directory.

    Args:
        value: Raw folder label supplied by the client.

    Returns:
        A safe folder name, possibly empty.
    """
    if not value:
        return ""
    cleaned = "".join(
        char for char in value if char.isalnum() or char in (" ", "-", "_", ".")
    )
    cleaned = cleaned.strip(" .")
    return cleaned[:FOLDER_MAX_LENGTH]


class JobCreate(BaseModel):
    """Validated payload for creating one or more download jobs."""

    model_config = ConfigDict(validate_assignment=True)

    urls: str
    mode: DownloadMode
    audio_format: AudioFormat = AudioFormat.MP3
    audio_quality: AudioQuality = AudioQuality.Q320
    video_quality: VideoQuality = VideoQuality.BEST
    folder: str = ""

    @field_validator("folder")
    @classmethod
    def _sanitize_folder(cls, value: str) -> str:
        return sanitize_folder(value)


class SongProgress(BaseModel):
    """Live progress for one item inside a playlist download."""

    index: int
    total: int
    title: str = ""
    status: str = "pending"  # pending | downloading | processing | completed | error
    progress: float = 0.0
    speed: float | None = None
    eta: int | None = None
    error: str | None = None


class Job(BaseModel):
    """A download job and its observable progress."""

    model_config = ConfigDict(validate_assignment=True)

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    url: str
    mode: DownloadMode
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    speed: float | None = None
    eta: int | None = None
    current_title: str = ""
    item_index: int | None = None
    item_count: int | None = None
    error: str | None = None
    cancel_requested: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    audio_format: AudioFormat = AudioFormat.MP3
    audio_quality: AudioQuality = AudioQuality.Q320
    video_quality: VideoQuality = VideoQuality.BEST
    folder: str = ""
    output_path: str | None = None
    output_files: list[str] | None = None
    is_playlist: bool = False
    playlist_title: str | None = None
    thumbnail: str | None = None
    songs: list[SongProgress] | None = None

    @field_validator("folder")
    @classmethod
    def _sanitize_folder(cls, value: str) -> str:
        return sanitize_folder(value)

    def to_dict(self) -> dict:
        """Serialize the job to JSON-compatible primitives."""
        return self.model_dump(mode="json")
