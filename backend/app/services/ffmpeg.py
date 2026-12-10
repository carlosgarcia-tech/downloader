"""FFmpeg availability check."""

import shutil
import subprocess
from pathlib import Path

from app.core.logging import get_logger

logger = get_logger(__name__)


class FFmpegNotFoundError(RuntimeError):
    """Raised when ffmpeg is not installed or not on PATH."""


def verify_ffmpeg() -> Path:
    """Return the ffmpeg executable path or raise :class:`FFmpegNotFoundError`.

    Raises:
        FFmpegNotFoundError: ffmpeg is missing or cannot be executed.
    """
    executable = shutil.which("ffmpeg")
    if not executable:
        raise FFmpegNotFoundError(
            "FFmpeg no encontrado en PATH. Instálalo:\n"
            "  - Windows: winget install ffmpeg\n"
            "  - Mac: brew install ffmpeg\n"
            "  - Linux: sudo apt install ffmpeg"
        )

    try:
        result = subprocess.run(
            [executable, "-version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise FFmpegNotFoundError(f"No se pudo ejecutar FFmpeg: {exc}") from exc

    if result.returncode != 0:
        raise FFmpegNotFoundError(
            f"FFmpeg respondió con código {result.returncode}: {result.stderr.strip()}"
        )

    logger.info("FFmpeg found: %s", executable)
    return Path(executable)
