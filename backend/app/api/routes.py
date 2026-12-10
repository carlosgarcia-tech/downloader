"""REST endpoints for the download queue."""

import os
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from starlette.background import BackgroundTask

from app.config import settings
from app.core.logging import get_logger
from app.core.security import invalid_urls, parse_urls
from app.models.job import Job, JobCreate, JobStatus
from app.services.download import download_worker
from app.services.job_queue import job_queue

logger = get_logger(__name__)
router = APIRouter()

DOWNLOADS_ROOT = settings.downloads_dir.resolve()
executor: Any = None


def set_executor(exec_instance: Any) -> None:
    """Register the thread pool used to run download workers."""
    global executor
    executor = exec_instance


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def safe_resolve(path_str: str) -> Path:
    """Resolve a path and ensure it is a readable file inside downloads.

    Args:
        path_str: Candidate path produced by the download pipeline.

    Returns:
        The resolved file path.

    Raises:
        HTTPException: 403 when the path escapes the downloads directory,
            404 when the file no longer exists.
    """
    resolved = Path(path_str).resolve()
    if not resolved.is_relative_to(DOWNLOADS_ROOT):
        logger.warning("Path traversal attempt blocked: %s", path_str)
        raise HTTPException(403, "Ruta fuera del directorio permitido")
    if not resolved.is_file():
        logger.warning("File not found on disk: %s", resolved)
        raise HTTPException(404, "Archivo no encontrado en disco")
    return resolved


def _safe_zip_name(job: Job) -> str:
    """Build a filesystem-safe download filename for a job archive."""
    raw = (job.playlist_title or job.id).strip()
    cleaned = "".join(
        char for char in raw if char.isalnum() or char in (" ", "-", "_", ".")
    ).strip(" .")
    return f"{(cleaned or job.id)[:100]}.zip"


async def get_job_or_404(job_id: str) -> Job:
    """Return a job or raise a 404."""
    job = await job_queue.get(job_id)
    if not job:
        logger.warning("Job not found: %s", job_id)
        raise HTTPException(404, "Trabajo no encontrado")
    return job


async def _enqueue(job: Job) -> None:
    """Persist a job and submit it to the worker pool."""
    if executor is None:
        raise HTTPException(503, "Servicio de descargas no inicializado")
    await job_queue.create(job)
    job_queue.register(job.id, job)
    executor.submit(download_worker, job, job_queue.update_sync)


@router.post("/api/jobs", response_model=dict)
async def create_jobs(req: JobCreate, request: Request) -> dict[str, list[str]]:
    """Create one download job per valid URL."""
    client = _client_ip(request)
    urls = parse_urls(req.urls)
    logger.info("[%s] POST /api/jobs — mode=%s urls=%d", client, req.mode.value, len(urls))

    if not urls:
        raise HTTPException(400, "No se proporcionaron URLs válidas")

    rejected = invalid_urls(urls)
    if rejected:
        logger.warning("[%s] Invalid URLs rejected: %s", client, rejected[:5])
        shown = ", ".join(rejected[:3])
        extra = f" y {len(rejected) - 3} más" if len(rejected) > 3 else ""
        raise HTTPException(
            400,
            "Solo se aceptan enlaces de YouTube o YouTube Music. "
            f"Corrige: {shown}{extra}",
        )

    created: list[str] = []
    for url in urls:
        job = Job(
            url=url,
            mode=req.mode,
            audio_format=req.audio_format,
            audio_quality=req.audio_quality,
            video_quality=req.video_quality,
            folder=req.folder,
        )
        await _enqueue(job)
        created.append(job.id)

    logger.info("[%s] Created %d jobs: %s", client, len(created), created)
    return {"created": created}


@router.get("/api/jobs", response_model=list[Job])
async def list_jobs() -> list[Job]:
    """Return the queue, newest first."""
    return await job_queue.list_all()


@router.delete("/api/jobs/{job_id}")
async def cancel_job(job_id: str, request: Request) -> dict[str, bool]:
    """Request cancellation of an active job."""
    logger.info("[%s] DELETE /api/jobs/%s", _client_ip(request), job_id)
    if not await job_queue.cancel(job_id):
        raise HTTPException(404, "Trabajo no encontrado o no cancelable")
    return {"ok": True}


@router.post("/api/jobs/{job_id}/retry", response_model=dict)
async def retry_job(job_id: str, request: Request) -> dict[str, str]:
    """Replace a failed or cancelled job with a fresh attempt."""
    old = await job_queue.get(job_id)
    if not old:
        raise HTTPException(404, "Trabajo no encontrado")
    if old.status not in (JobStatus.ERROR, JobStatus.CANCELLED):
        raise HTTPException(409, "Solo se pueden reintentar trabajos con error o cancelados")

    job = Job(
        url=str(old.url),
        mode=old.mode,
        audio_format=old.audio_format,
        audio_quality=old.audio_quality,
        video_quality=old.video_quality,
        folder=old.folder,
    )
    if old.output_files:
        # Keep files the previous attempt produced; yt-dlp skips them.
        job.output_files = [path for path in old.output_files if os.path.exists(path)]

    await _enqueue(job)
    # Replacing the old job prevents retry pile-ups on the same row.
    await job_queue.delete(old.id)
    logger.info(
        "[%s] Retry created: id=%s (replaced %s)", _client_ip(request), job.id, old.id
    )
    return {"id": job.id}


@router.post("/api/jobs/clear")
async def clear_finished() -> dict[str, object]:
    """Delete completed, failed and cancelled jobs."""
    count = await job_queue.clear_finished()
    return {"ok": True, "cleared": count}


@router.get("/api/jobs/{job_id}/download")
async def download_job(job_id: str) -> Response:
    """Serve the single output file, redirecting multi-file jobs to a ZIP."""
    job = await get_job_or_404(job_id)
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(409, "El job todavía no terminó")
    if job.output_files:
        return RedirectResponse(f"/api/jobs/{job_id}/download-zip")
    if not job.output_path:
        raise HTTPException(404, "No hay archivo de salida para este job")

    path = safe_resolve(job.output_path)
    return FileResponse(path, filename=path.name, media_type="application/octet-stream")


@router.get("/api/jobs/{job_id}/download-zip")
async def download_job_zip(job_id: str) -> FileResponse:
    """Package every output file into a ZIP that preserves relative paths."""
    job = await get_job_or_404(job_id)
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(409, "El job todavía no terminó")
    if not job.output_files:
        raise HTTPException(404, "No hay archivos para este job")

    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp.close()
    try:
        with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as archive:
            for file_str in job.output_files:
                path = safe_resolve(file_str)
                archive.write(path, arcname=path.relative_to(DOWNLOADS_ROOT).as_posix())
    except HTTPException:
        os.unlink(tmp.name)
        raise
    except Exception as exc:
        os.unlink(tmp.name)
        logger.error("Error creating zip for job %s: %s", job_id, exc)
        raise HTTPException(500, "Error creando el archivo ZIP") from exc

    return FileResponse(
        tmp.name,
        filename=_safe_zip_name(job),
        media_type="application/zip",
        background=BackgroundTask(os.unlink, tmp.name),
    )


@router.get("/api/health")
async def health_check() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}
