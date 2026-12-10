import pytest
from pydantic import ValidationError

from app.models.job import (
    AudioFormat,
    AudioQuality,
    DownloadMode,
    Job,
    JobCreate,
    JobStatus,
    VideoQuality,
    sanitize_folder,
)


class TestEnums:
    def test_download_mode(self):
        assert DownloadMode.AUDIO == "audio"
        assert DownloadMode.VIDEO == "video"

    def test_audio_format(self):
        assert AudioFormat.MP3 == "mp3"
        assert AudioFormat.M4A == "m4a"
        assert AudioFormat.FLAC == "flac"

    def test_audio_quality(self):
        assert AudioQuality.Q320 == "320"
        assert AudioQuality.Q128 == "128"

    def test_video_quality(self):
        assert VideoQuality.BEST == "best"
        assert VideoQuality.Q1080 == "1080"
        assert VideoQuality.Q720 == "720"


class TestSanitizeFolder:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("test", "test"),
            ("test@#$%^&*()", "test"),
            ("", ""),
            ("../../etc", "etc"),
            ("..", ""),
            ("my.folder", "my.folder"),
            ("  spaced  ", "spaced"),
        ],
    )
    def test_sanitize(self, raw, expected):
        assert sanitize_folder(raw) == expected

    def test_max_length(self):
        assert len(sanitize_folder("a" * 250)) == 100


class TestJobCreate:
    def test_valid(self):
        create = JobCreate(
            urls="https://www.youtube.com/watch?v=dQw4w9WgXcQ\nhttps://youtu.be/abc123",
            mode=DownloadMode.AUDIO,
        )
        assert len(create.urls.splitlines()) == 2
        assert create.audio_format == AudioFormat.MP3
        assert create.audio_quality == AudioQuality.Q320
        assert create.video_quality == VideoQuality.BEST

    def test_sanitizes_folder(self):
        create = JobCreate(
            urls="https://youtu.be/abc123",
            mode=DownloadMode.AUDIO,
            folder="../../escape",
        )
        assert create.folder == "escape"

    def test_rejects_unknown_audio_quality(self):
        with pytest.raises(ValidationError):
            JobCreate(
                urls="https://youtu.be/abc123",
                mode=DownloadMode.AUDIO,
                audio_quality="999",
            )


class TestJob:
    def test_defaults(self):
        job = Job(
            url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            mode=DownloadMode.AUDIO,
        )
        assert job.status == JobStatus.QUEUED
        assert job.progress == 0.0
        assert job.audio_format == AudioFormat.MP3
        assert job.audio_quality == AudioQuality.Q320
        assert job.video_quality == VideoQuality.BEST
        assert len(job.id) == 8

    def test_sanitizes_folder(self):
        job = Job(
            url="https://youtu.be/abc123",
            mode=DownloadMode.AUDIO,
            folder="../../etc",
        )
        assert job.folder == "etc"

    def test_to_dict(self):
        job = Job(
            url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            mode=DownloadMode.AUDIO,
        )
        data = job.to_dict()
        assert data["mode"] == "audio"
        assert data["status"] == "queued"
        assert data["audio_quality"] == "320"
        assert "id" in data
