"""Free-disk-space checks for output files (no OpenCV import)."""

from __future__ import annotations

import shutil
from pathlib import Path

from .exceptions import DiskSpaceError

_MIB = 1024 * 1024


def ensure_free_space(directory: Path, required_bytes: int) -> None:
    """Raise :class:`DiskSpaceError` when the filesystem holding ``directory`` is full.

    ``directory`` must already exist (for example after ``mkdir(parents=True)``).
    """
    try:
        free = shutil.disk_usage(directory).free
    except OSError as exc:
        raise DiskSpaceError(f"could not determine free space for {directory}: {exc}") from exc
    if free < required_bytes:
        raise DiskSpaceError(
            f"insufficient disk space in {directory}: "
            f"{free // _MIB} MiB free, need at least {required_bytes // _MIB} MiB"
        )
