"""yt-dlp download pipeline for single tracks and playlists."""

import os
import threading
import time
import traceback
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yt_dlp

from app.config import settings
from app.core.logging import get_logger
from app.models.job import DownloadMode, Job, JobStatus, SongProgress

if TYPE_CHECKING:
    from app.services.job_queue import JobQueue

logger = get_logger(__name__)

# The real concurrency ceiling: shared by single tracks and playlist items.
_global_semaphore = threading.Semaphore(settings.max_concurrent_downloads)

# Item pool large enough that threads can wait on the semaphore without starving.
item_executor = ThreadPoolExecutor(max_workers=32, thread_name_prefix="dl-item")

_ACTIVE_JOBS_LOCK = threading.Lock()
_active_jobs: dict[str, "_JobProgress"] = {}

_AUDIO_TEMPLATE = (
    "%(artist,uploader|Desconocido)s/"
    "%(album,playlist_title|Sencillos)s/"
    "%(track,title)s.%(ext)s"
)
_VIDEO_TEMPLATE = "%(playlist_title|Videos)s/%(title)s.%(ext)s"

_COMMON_YDL_OPTS: dict[str, Any] = {
    "windowsfilenames": True,
    "restrictfilenames": False,
    "noprogress": True,
    "quiet": True,
    "no_warnings": True,
    "ignoreerrors": "only_download",
    "writethumbnail": True,
}


@dataclass
class _ItemState:
    index: int
    progress: float = 0.0
    speed: float = 0.0
    eta: int | None = None
    title: str = ""
    status: str = "pending"  # pending | downloading | completed | error
    error: str | None = None


@dataclass
class _JobProgress:
    lock: threading.Lock = field(default_factory=threading.Lock)
    item_count: int = 0
    items: dict[int, _ItemState] = field(default_factory=dict)
    output_files: list[str] = field(default_factory=list)
    thumbnail: str | None = None


def _songs_snapshot(jp: _JobProgress) -> list[SongProgress]:
    """Build the API-facing song list. The caller must hold ``jp.lock``."""
    return [
        SongProgress(
            index=item.index,
            total=jp.item_count,
            title=item.title,
            status=item.status,
            progress=item.progress,
            speed=item.speed or None,
            eta=item.eta,
            error=item.error,
        )
        for item in sorted(jp.items.values(), key=lambda entry: entry.index)
    ]


def _output_dir(job: Job) -> Path:
    folder = (job.folder or "").strip()
    directory = settings.downloads_dir / folder if folder else settings.downloads_dir
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _mode_opts(job: Job, output_dir: Path) -> dict[str, Any]:
    """Return the format/postprocessor options shared by both download paths."""
    if job.mode == DownloadMode.AUDIO:
        codec = job.audio_format.value
        quality = job.audio_quality.value
        return {
            "format": "bestaudio/best",
            "outtmpl": str(output_dir / _AUDIO_TEMPLATE),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": codec,
                    "preferredquality": quality if codec == "mp3" else "0",
                },
                {"key": "FFmpegMetadata", "add_metadata": True},
                {"key": "EmbedThumbnail"},
            ],
        }

    quality = job.video_quality.value
    height_filter = "" if quality == "best" else f"[height<={quality}]"
    return {
        "format": f"bestvideo{height_filter}+bestaudio/best{height_filter}",
        "merge_output_format": "mp4",
        "outtmpl": str(output_dir / _VIDEO_TEMPLATE),
        "postprocessors": [{"key": "FFmpegMetadata", "add_metadata": True}],
    }


def _build_ydl_opts(
    job: Job, output_dir: Path, progress_hooks: list, postprocessor_hooks: list
) -> dict[str, Any]:
    """Compose the full yt-dlp option set for one download."""
    return {
        **_COMMON_YDL_OPTS,
        "progress_hooks": progress_hooks,
        "postprocessor_hooks": postprocessor_hooks,
        **_mode_opts(job, output_dir),
    }


def _remove_partial(path: str | None) -> None:
    """Best-effort delete of a partial file after cancellation."""
    if not path:
        return
    try:
        os.unlink(path)
        logger.info("Removed partial file after cancel: %s", path)
    except OSError as exc:
        logger.debug("Could not remove partial file %s: %s", path, exc)


def _mark_job_failure(job: Job, error: Exception, *, unexpected: bool = False) -> None:
    """Set the job's terminal failure status, honouring cancellation."""
    if job.cancel_requested:
        job.status = JobStatus.CANCELLED
        logger.info("[job=%s] Cancelled", job.id)
        return

    job.status = JobStatus.ERROR
    job.error = str(error)[:500]
    if unexpected:
        logger.exception("[job=%s] Unexpected download error", job.id)
    else:
        logger.error("[job=%s] Download failed: %s", job.id, str(error)[:300])


def _mark_item_failure(
    job: Job,
    item_index: int,
    item: _ItemState,
    jp: _JobProgress,
    error: Exception,
    *,
    unexpected: bool = False,
) -> None:
    """Record a playlist item failure without touching the job's status."""
    cancelled = job.cancel_requested
    with jp.lock:
        item.status = "error"
        item.error = "Cancelled" if cancelled else str(error)[:500]

    if cancelled:
        logger.info("[job=%s][item=%d] Cancelled", job.id, item_index)
    elif unexpected:
        logger.exception("[job=%s][item=%d] Unexpected error", job.id, item_index)
    else:
        logger.error("[job=%s][item=%d] %s", job.id, item_index, str(error)[:300])


def _single_progress_hook(
    data: dict, job: Job, partial: dict[str, str | None], update_callback: Callable[[Job], object]
) -> None:
    """Forward single-track progress to the queue."""
    if job.cancel_requested:
        raise yt_dlp.utils.DownloadCancelled()

    try:
        status = data.get("status")
        info = data.get("info_dict") or {}

        if status == "downloading":
            partial["path"] = data.get("filename")
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            downloaded = data.get("downloaded_bytes", 0)
            progress = round((downloaded / total) * 100, 1) if total else 0
            update_callback(
                Job(
                    id=job.id,
                    url=job.url,
                    mode=job.mode,
                    status=JobStatus.DOWNLOADING,
                    progress=progress,
                    speed=data.get("speed"),
                    eta=data.get("eta"),
                    current_title=info.get("title", ""),
                    thumbnail=info.get("thumbnail"),
                )
            )
        elif status == "finished":
            update_callback(
                Job(
                    id=job.id,
                    url=job.url,
                    mode=job.mode,
                    status=JobStatus.PROCESSING,
                    progress=100.0,
                )
            )
        elif status == "error":
            update_callback(
                Job(
                    id=job.id,
                    url=job.url,
                    mode=job.mode,
                    status=JobStatus.ERROR,
                    error=str(data.get("error", "Error desconocido"))[:500],
                )
            )
    except Exception as exc:
        logger.error("[job=%s] Progress hook error: %s", job.id, exc)
        logger.debug(traceback.format_exc())


def _single_postprocessor_hook(
    data: dict, job: Job, update_callback: Callable[[Job], object]
) -> None:
    """Capture the final file path for a single track."""
    try:
        if data.get("status") != "finished":
            return
        filepath = data.get("filepath") or (data.get("info_dict") or {}).get("filepath")
        if not filepath:
            return

        absolute = os.path.abspath(filepath)
        if absolute not in (job.output_files or []):
            job.output_files = [*(job.output_files or []), absolute]
        job.output_path = os.path.dirname(absolute)

        info = data.get("info_dict") or {}
        job.current_title = job.current_title or info.get("title", "")
        job.playlist_title = job.playlist_title or (
            info.get("playlist_title") or info.get("playlist") or ""
        )
        job.thumbnail = job.thumbnail or info.get("thumbnail")
        update_callback(job)
    except Exception as exc:
        logger.error("[job=%s] Postprocessor hook error: %s", job.id, exc)
        logger.debug(traceback.format_exc())


def _build_single_ydl_opts(
    job: Job,
    update_callback: Callable[[Job], object],
    partial: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    """Build yt-dlp options for a single track.

    Args:
        job: Job being downloaded.
        update_callback: Receives progress snapshots.
        partial: Optional holder filled with the in-flight file path so the
            caller can remove it after cancellation.

    Returns:
        yt-dlp option dictionary.
    """
    partial = partial if partial is not None else {"path": None}
    output_dir = _output_dir(job)
    logger.info(
        "[job=%s] Building yt-dlp options: mode=%s output_dir=%s",
        job.id,
        job.mode.value,
        output_dir,
    )
    return _build_ydl_opts(
        job,
        output_dir,
        [lambda data: _single_progress_hook(data, job, partial, update_callback)],
        [lambda data: _single_postprocessor_hook(data, job, update_callback)],
    )


def _item_progress_hook(
    data: dict,
    job: Job,
    item: _ItemState,
    jp: _JobProgress,
    partial: dict[str, str | None],
) -> None:
    """Update one playlist item's in-memory progress."""
    if job.cancel_requested:
        raise yt_dlp.utils.DownloadCancelled()

    try:
        status = data.get("status")
        info = data.get("info_dict") or {}

        if status == "downloading":
            partial["path"] = data.get("filename")
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            downloaded = data.get("downloaded_bytes", 0)
            with jp.lock:
                item.progress = round((downloaded / total) * 100, 1) if total else 0
                item.speed = data.get("speed") or 0
                item.eta = data.get("eta")
                item.title = info.get("title") or item.title
        elif status == "error":
            with jp.lock:
                item.status = "error"
                item.progress = 0
                item.error = str(data.get("error", "Error desconocido"))[:500]
    except Exception as exc:
        logger.error(
            "[job=%s][item=%d] Progress hook error: %s", job.id, item.index, exc
        )


def _item_postprocessor_hook(
    data: dict, job: Job, item: _ItemState, jp: _JobProgress
) -> None:
    """Mark one playlist item completed and capture its final file path."""
    try:
        if data.get("status") != "finished":
            return
        filepath = data.get("filepath") or (data.get("info_dict") or {}).get("filepath")
        if not filepath:
            return

        absolute = os.path.abspath(filepath)
        info = data.get("info_dict") or {}
        with jp.lock:
            if absolute not in jp.output_files:
                jp.output_files.append(absolute)
            item.status = "completed"
            item.progress = 100.0
            item.title = info.get("title") or item.title
        logger.info(
            "[job=%s][item=%d] Completed: %s", job.id, item.index, absolute
        )
    except Exception as exc:
        logger.error(
            "[job=%s][item=%d] Postprocessor hook error: %s",
            job.id,
            item.index,
            exc,
        )


def _download_item(job: Job, item_index: int, url: str, jp: _JobProgress) -> None:
    """Download one playlist item. Runs in the item pool."""
    partial: dict[str, str | None] = {"path": None}
    item = _ItemState(index=item_index)
    with jp.lock:
        jp.items[item_index] = item

    _global_semaphore.acquire()
    try:
        if job.cancel_requested:
            with jp.lock:
                item.status = "error"
                item.error = "Cancelled"
            return

        with jp.lock:
            item.status = "downloading"
        logger.info(
            "[job=%s][item=%d] Starting download — url=%s",
            job.id,
            item_index,
            url[:80],
        )

        opts = _build_ydl_opts(
            job,
            _output_dir(job),
            [lambda data: _item_progress_hook(data, job, item, jp, partial)],
            [lambda data: _item_postprocessor_hook(data, job, item, jp)],
        )
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        with jp.lock:
            if item.status == "downloading":
                item.status = "completed"
                item.progress = 100.0
    except yt_dlp.utils.DownloadError as exc:
        _mark_item_failure(job, item_index, item, jp, exc)
    except Exception as exc:
        _mark_item_failure(job, item_index, item, jp, exc, unexpected=True)
    finally:
        with jp.lock:
            item_completed = item.status == "completed"
        if job.cancel_requested and not item_completed:
            _remove_partial(partial["path"])
        _global_semaphore.release()


def _is_playlist_url(url: str) -> bool:
    """Return True when the URL carries a YouTube ``list`` query parameter."""
    from urllib.parse import parse_qs, urlparse

    return bool(parse_qs(urlparse(url).query).get("list"))


def download_worker(job: Job, update_callback: Callable[[Job], object]) -> Job:
    """Entry point submitted to the job executor.

    Args:
        job: Job to run.
        update_callback: Persists job snapshots (thread-safe).

    Returns:
        The job with its final status.
    """
    from app.services.job_queue import job_queue

    logger.info(
        "[job=%s] Worker started — url=%s mode=%s", job.id, job.url[:80], job.mode.value
    )
    try:
        job.status = JobStatus.STARTING
        update_callback(job)

        if _is_playlist_url(job.url):
            _download_playlist(job, update_callback)
        else:
            _download_single(job, update_callback)
    except Exception as exc:
        _mark_job_failure(job, exc, unexpected=True)
    finally:
        job_queue.unregister(job.id)

    logger.info("[job=%s] Worker finished — status=%s", job.id, job.status.value)
    update_callback(job)
    return job


def _download_single(job: Job, update_callback: Callable[[Job], object]) -> Job:
    """Download one track without playlist fan-out."""
    partial: dict[str, str | None] = {"path": None}
    _global_semaphore.acquire()
    try:
        if job.cancel_requested:
            job.status = JobStatus.CANCELLED
            return job

        opts = _build_single_ydl_opts(job, update_callback, partial)
        logger.info("[job=%s] Downloading %s", job.id, job.url[:80])
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([str(job.url)])

        if job.cancel_requested:
            job.status = JobStatus.CANCELLED
        else:
            job.status = JobStatus.COMPLETED
            job.progress = 100.0
            job.speed = None
            job.eta = None
    except yt_dlp.utils.DownloadError as exc:
        _mark_job_failure(job, exc)
    except Exception as exc:
        _mark_job_failure(job, exc, unexpected=True)
    finally:
        if job.cancel_requested and not job.output_files:
            _remove_partial(partial["path"])
        _global_semaphore.release()
    return job


def _download_playlist(job: Job, update_callback: Callable[[Job], object]) -> Job:
    """Extract playlist entries, download them in parallel and aggregate progress."""
    logger.info(
        "[job=%s] Playlist detected — extracting entries from %s",
        job.id,
        job.url[:80],
    )
    extract_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(extract_opts) as ydl:
        info = ydl.extract_info(str(job.url), download=False)

    entries = list((info or {}).get("entries") or [])
    if not entries:
        job.status = JobStatus.ERROR
        job.error = "No se encontraron entradas en la playlist"
        return job

    job.item_count = len(entries)
    job.playlist_title = (
        job.playlist_title or info.get("title") or info.get("playlist_title") or ""
    )
    job.thumbnail = job.thumbnail or info.get("thumbnail") or _last_thumbnail(info)
    job.status = JobStatus.DOWNLOADING
    update_callback(job)

    item_urls = _item_urls(entries, job.id)
    if not item_urls:
        job.status = JobStatus.ERROR
        job.error = "No se pudieron resolver las URLs de la playlist"
        return job

    jp = _JobProgress(item_count=job.item_count, thumbnail=job.thumbnail)
    # A retry keeps files produced by the previous attempt.
    if job.output_files:
        jp.output_files.extend(job.output_files)
    for index, _url, title in item_urls:
        jp.items[index] = _ItemState(index=index, title=title)

    with _ACTIVE_JOBS_LOCK:
        _active_jobs[job.id] = jp
    _start_consolidator()

    futures = [
        item_executor.submit(_download_item, job, index, url, jp)
        for index, url, _title in item_urls
    ]
    for future in futures:
        try:
            future.result(timeout=3600)
        except Exception as exc:
            logger.error("[job=%s] Item future raised: %s", job.id, exc)

    with jp.lock:
        output_files = list(jp.output_files)
        songs = _songs_snapshot(jp)
    with _ACTIVE_JOBS_LOCK:
        _active_jobs.pop(job.id, None)

    job.output_files = output_files or None
    job.output_path = os.path.dirname(output_files[0]) if output_files else None
    job.songs = songs

    completed = [song for song in songs if song.status == "completed"]
    failed = [song for song in songs if song.status == "error"]
    if job.cancel_requested:
        job.status = JobStatus.CANCELLED
    elif not completed:
        job.status = JobStatus.ERROR
        job.error = f"Ninguna pista se pudo descargar ({len(failed)} errores)"
    else:
        job.status = JobStatus.COMPLETED
        job.progress = 100.0
        job.speed = None
        job.eta = None
        if failed:
            logger.warning(
                "[job=%s] Playlist completed with %d/%d failed items",
                job.id,
                len(failed),
                job.item_count,
            )

    return job


def _item_urls(entries: list[dict], job_id: str) -> list[tuple[int, str, str]]:
    """Resolve playable URLs from flat playlist entries."""
    items: list[tuple[int, str, str]] = []
    for index, entry in enumerate(entries):
        url = entry.get("url")
        if not url and entry.get("id"):
            url = f"https://www.youtube.com/watch?v={entry['id']}"
        if not url:
            logger.warning(
                "[job=%s][item=%d] Entry has no URL/id, skipping", job_id, index
            )
            continue
        items.append((index, url, entry.get("title") or ""))
    return items


def _last_thumbnail(info: dict) -> str | None:
    """Pick the highest-quality thumbnail URL available."""
    return next(
        (
            thumb["url"]
            for thumb in reversed(info.get("thumbnails") or [])
            if thumb.get("url")
        ),
        None,
    )


# ---------------------------------------------------------------------------
# Consolidator — the only writer of live playlist progress to SQLite.
# ---------------------------------------------------------------------------
_consolidator_lock = threading.Lock()
_consolidator_running = False


def _start_consolidator() -> None:
    """Start the singleton consolidator thread if needed."""
    global _consolidator_running
    with _consolidator_lock:
        if _consolidator_running:
            return
        _consolidator_running = True
        threading.Thread(target=_consolidator_loop, daemon=True, name="consolidator").start()
        logger.info("Consolidator thread started")


def _consolidator_loop() -> None:
    from app.services.job_queue import job_queue

    while True:
        try:
            time.sleep(0.5)
            with _ACTIVE_JOBS_LOCK:
                snapshot = list(_active_jobs.items())
            for job_id, progress in snapshot:
                _consolidate_job(job_id, progress, job_queue)
        except Exception as exc:
            logger.error("Consolidator error: %s", exc)
            logger.debug(traceback.format_exc())


def _consolidate_job(job_id: str, jp: _JobProgress, job_queue: "JobQueue") -> None:
    """Aggregate in-memory item progress and persist it."""
    with jp.lock:
        if jp.item_count == 0:
            return

        total_progress = 0.0
        active_speeds: list[float] = []
        completed = 0
        errored = 0
        for item in jp.items.values():
            total_progress += item.progress
            if item.status == "completed":
                completed += 1
            elif item.status == "error":
                errored += 1
            elif item.speed and item.speed > 0:
                active_speeds.append(item.speed)

        percentage = round(total_progress / jp.item_count, 1)
        average_speed = (
            sum(active_speeds) / len(active_speeds) if active_speeds else None
        )
        items_done = completed + errored
        remaining = jp.item_count - items_done
        current_index = min(items_done + 1, jp.item_count) if remaining else jp.item_count
        label = (
            f"Descargando {current_index} de {jp.item_count}"
            if remaining
            else "Procesando"
        )
        songs = _songs_snapshot(jp)
        output_files = list(jp.output_files)
        thumbnail = jp.thumbnail

    job_queue.update_progress_sync(
        job_id,
        progress=percentage,
        speed=average_speed,
        current_title=label,
        item_index=current_index,
        item_count=jp.item_count,
        songs=songs,
        thumbnail=thumbnail,
        output_files=output_files,
    )
