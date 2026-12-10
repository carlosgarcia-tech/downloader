import io
import zipfile

import pytest
from fastapi import HTTPException

from app.api import routes
from app.models.job import DownloadMode, Job, JobStatus


class TestSafeResolve:
    def test_resolves_file_inside_downloads(self, tmp_path, monkeypatch):
        downloads = tmp_path / "downloads"
        downloads.mkdir()
        target = downloads / "track.mp3"
        target.write_text("audio")
        monkeypatch.setattr(routes, "DOWNLOADS_ROOT", downloads.resolve())

        assert routes.safe_resolve(str(target)) == target.resolve()

    def test_blocks_path_traversal(self, tmp_path, monkeypatch):
        downloads = tmp_path / "downloads"
        downloads.mkdir()
        outside = tmp_path / "secret.mp3"
        outside.write_text("secret")
        monkeypatch.setattr(routes, "DOWNLOADS_ROOT", downloads.resolve())

        with pytest.raises(HTTPException) as error:
            routes.safe_resolve(str(outside))
        assert error.value.status_code == 403

    def test_missing_file(self, tmp_path, monkeypatch):
        downloads = tmp_path / "downloads"
        downloads.mkdir()
        monkeypatch.setattr(routes, "DOWNLOADS_ROOT", downloads.resolve())

        with pytest.raises(HTTPException) as error:
            routes.safe_resolve(str(downloads / "missing.mp3"))
        assert error.value.status_code == 404


class TestZipName:
    def test_sanitizes_title(self):
        job = Job(
            url="https://youtu.be/abc",
            mode=DownloadMode.AUDIO,
            playlist_title="../../Mi: Lista?",
        )
        assert routes._safe_zip_name(job) == "Mi Lista.zip"

    def test_falls_back_to_id(self):
        job = Job(id="abc123", url="https://youtu.be/abc", mode=DownloadMode.AUDIO)
        assert routes._safe_zip_name(job) == "abc123.zip"


class TestZipDownload:
    @pytest.mark.asyncio
    async def test_zip_preserves_relative_paths(
        self, async_client, test_job_queue, tmp_path, monkeypatch
    ):
        downloads = tmp_path / "downloads"
        nested = downloads / "Artist" / "Album"
        nested.mkdir(parents=True)
        first = nested / "one.mp3"
        second = downloads / "two.mp3"
        first.write_text("one")
        second.write_text("two")
        monkeypatch.setattr(routes, "DOWNLOADS_ROOT", downloads.resolve())

        job = Job(
            url="https://youtu.be/abc",
            mode=DownloadMode.AUDIO,
            status=JobStatus.COMPLETED,
            output_files=[str(first), str(second)],
            playlist_title="Lista",
        )
        await test_job_queue.create(job)

        response = await async_client.get(f"/api/jobs/{job.id}/download-zip")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            assert sorted(archive.namelist()) == ["Artist/Album/one.mp3", "two.mp3"]

    @pytest.mark.asyncio
    async def test_zip_rejects_outside_file(
        self, async_client, test_job_queue, tmp_path, monkeypatch
    ):
        downloads = tmp_path / "downloads"
        downloads.mkdir()
        outside = tmp_path / "outside.mp3"
        outside.write_text("secret")
        monkeypatch.setattr(routes, "DOWNLOADS_ROOT", downloads.resolve())

        job = Job(
            url="https://youtu.be/abc",
            mode=DownloadMode.AUDIO,
            status=JobStatus.COMPLETED,
            output_files=[str(outside)],
        )
        await test_job_queue.create(job)

        response = await async_client.get(f"/api/jobs/{job.id}/download-zip")
        assert response.status_code == 403
