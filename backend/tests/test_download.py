from unittest.mock import MagicMock, patch

from app.config import settings
from app.models.job import AudioFormat, JobStatus, VideoQuality
from app.services.download import (
    _build_single_ydl_opts,
    _item_urls,
    download_worker,
)


class TestBuildYdlOpts:
    def test_build_audio_opts(self, sample_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        sample_job.folder = "test_artist"
        sample_job.audio_format = AudioFormat.MP3
        sample_job.audio_quality = "320"

        opts = _build_single_ydl_opts(sample_job, MagicMock())

        assert opts["format"] == "bestaudio/best"
        assert opts["postprocessors"][0]["preferredcodec"] == "mp3"
        assert opts["postprocessors"][0]["preferredquality"] == "320"
        assert "test_artist" in opts["outtmpl"]

    def test_build_video_opts(self, sample_video_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        sample_video_job.folder = "test_playlist"
        sample_video_job.video_quality = VideoQuality.Q1080

        opts = _build_single_ydl_opts(sample_video_job, MagicMock())

        assert "bestvideo[height<=1080]+bestaudio" in opts["format"]
        assert opts["merge_output_format"] == "mp4"
        assert "test_playlist" in opts["outtmpl"]

    def test_build_video_best_quality(self, sample_video_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        sample_video_job.video_quality = VideoQuality.BEST

        opts = _build_single_ydl_opts(sample_video_job, MagicMock())

        assert "bestvideo+bestaudio" in opts["format"]
        assert "[height<=" not in opts["format"]

    def test_common_opts(self, sample_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        opts = _build_single_ydl_opts(sample_job, MagicMock())

        assert opts["windowsfilenames"] is True
        assert opts["quiet"] is True
        assert opts["no_warnings"] is True
        assert opts["ignoreerrors"] == "only_download"
        assert "progress_hooks" in opts
        assert opts["writethumbnail"] is True


class TestItemUrls:
    def test_uses_url_or_id(self):
        entries = [
            {"url": "https://youtu.be/1", "title": "One"},
            {"id": "abc", "title": "Two"},
            {"title": "No url"},
        ]
        assert _item_urls(entries, "job") == [
            (0, "https://youtu.be/1", "One"),
            (1, "https://www.youtube.com/watch?v=abc", "Two"),
        ]


class TestDownloadWorker:
    def test_download_worker_success(self, sample_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        with patch("app.services.download.yt_dlp.YoutubeDL") as mock_ydl:
            mock_ydl.return_value.__enter__.return_value = MagicMock()

            callback = MagicMock()
            result = download_worker(sample_job, callback)

            assert result.status == JobStatus.COMPLETED
            assert result.progress == 100.0
            callback.assert_called()

    def test_download_worker_cancelled(self, sample_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        sample_job.cancel_requested = True

        with patch("app.services.download.yt_dlp.YoutubeDL") as mock_ydl:
            mock_ydl.return_value.__enter__.return_value = MagicMock()
            result = download_worker(sample_job, MagicMock())

        assert result.status == JobStatus.CANCELLED

    def test_download_worker_error(self, sample_job, tmp_path, monkeypatch):
        monkeypatch.setattr(settings, "downloads_dir", tmp_path)
        from yt_dlp.utils import DownloadError as YTDLPDownloadError

        with patch("app.services.download.yt_dlp.YoutubeDL") as mock_ydl:
            mock_ydl.return_value.__enter__.return_value = MagicMock()
            mock_ydl.return_value.__enter__.return_value.download.side_effect = (
                YTDLPDownloadError("Video unavailable")
            )

            result = download_worker(sample_job, MagicMock())

        assert result.status == JobStatus.ERROR
        assert "Video unavailable" in result.error
