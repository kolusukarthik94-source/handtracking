"""Download, verify, and cache the MediaPipe Hand Landmarker model bundle."""

from __future__ import annotations

import hashlib
import http.client
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_VERSION = "float16/1"
# Pinned digest of the official bundle at MODEL_URL. Verified against Google's
# object metadata (size 7,819,105 bytes; MD5 15318430ea3851670fe9914116a9cfad)
# before being recorded here.
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
MIN_MODEL_BYTES = 1_000_000
MAX_MODEL_BYTES = 64 * 1024 * 1024
CHUNK_SIZE = 256 * 1024
DEFAULT_TIMEOUT = 60.0
DEFAULT_ATTEMPTS = 3
DEFAULT_RETRY_DELAY = 0.5
MAX_RETRY_DELAY = 4.0
DEFAULT_LOCK_TIMEOUT = 120.0
LOCK_POLL_INTERVAL = 0.1
STALE_LOCK_SECONDS = 300.0
METADATA_SUFFIX = ".metadata.json"

_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")

ProgressCallback = Callable[[int, int | None], None]


class ModelError(OSError):
    """Base error for model download and validation failures."""


class ModelIntegrityError(ModelError):
    """A downloaded or cached model failed size or checksum validation."""


class ModelLockTimeoutError(ModelError):
    """Timed out waiting for another process to finish a model download."""


def _normalize_digest(expected_sha256: str | None) -> str | None:
    if expected_sha256 is None:
        return None
    digest = expected_sha256.strip().lower()
    if not _SHA256_PATTERN.match(digest):
        raise ValueError("expected_sha256 must be a 64-character hexadecimal SHA-256 digest")
    return digest


def _validate_limits(
    *,
    min_bytes: int,
    max_bytes: int,
    attempts: int,
    retry_delay: float,
    timeout: float,
    lock_timeout: float,
    poll_interval: float,
    stale_lock_seconds: float,
) -> None:
    if min_bytes < 1:
        raise ValueError("min_bytes must be at least 1")
    if max_bytes < min_bytes:
        raise ValueError("max_bytes must be greater than or equal to min_bytes")
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if retry_delay < 0:
        raise ValueError("retry_delay must be zero or greater")
    if timeout <= 0:
        raise ValueError("timeout must be greater than zero")
    if lock_timeout < 0:
        raise ValueError("lock_timeout must be zero or greater")
    if poll_interval <= 0:
        raise ValueError("poll_interval must be greater than zero")
    if stale_lock_seconds < 0:
        raise ValueError("stale_lock_seconds must be zero or greater")


def sha256_file(path: Path, *, chunk_size: int = CHUNK_SIZE) -> str:
    """Return the hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def model_is_usable(
    path: Path,
    *,
    expected_sha256: str | None = MODEL_SHA256,
    min_bytes: int = MIN_MODEL_BYTES,
    max_bytes: int = MAX_MODEL_BYTES,
) -> bool:
    """Return True when a cached bundle exists, fits the size limits, and matches the digest."""
    digest = _normalize_digest(expected_sha256)
    path = Path(path)
    try:
        if not path.is_file():
            return False
        size = path.stat().st_size
        if size < min_bytes or size > max_bytes:
            return False
        if digest is None:
            return True
        return sha256_file(path) == digest
    except OSError:
        return False


def metadata_path(model_path: Path) -> Path:
    """Return the sidecar metadata path used for a cached model."""
    model_path = Path(model_path)
    return model_path.with_name(model_path.name + METADATA_SUFFIX)


def read_model_metadata(model_path: Path) -> dict[str, object] | None:
    """Read cached model metadata, or return None when it is missing or unreadable."""
    try:
        data = json.loads(metadata_path(model_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_metadata(model_path: Path, *, url: str, sha256: str | None, size_bytes: int) -> None:
    payload = {
        "url": url,
        "version": MODEL_VERSION,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    target = metadata_path(model_path)
    temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        temporary.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, target)
    except OSError as exc:
        logger.warning("Could not write model metadata to %s: %s", target, exc)
    finally:
        temporary.unlink(missing_ok=True)


def _lock_is_stale(lock_path: Path, stale_after: float) -> bool:
    try:
        age = time.time() - lock_path.stat().st_mtime
    except OSError:
        return False
    return age > stale_after


@contextmanager
def _download_lock(
    lock_path: Path,
    *,
    timeout: float,
    poll_interval: float,
    stale_after: float,
) -> Iterator[None]:
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except OSError as exc:
            # Windows can report a lock file that is being deleted as access denied
            # instead of "already exists"; treat both as contention.
            contention = isinstance(exc, FileExistsError) or (
                isinstance(exc, PermissionError) and os.name == "nt"
            )
            if not contention:
                raise
            if _lock_is_stale(lock_path, stale_after):
                logger.warning("Removing stale model download lock %s", lock_path)
                lock_path.unlink(missing_ok=True)
                continue
            if time.monotonic() >= deadline:
                raise ModelLockTimeoutError(
                    f"timed out after {timeout:.1f}s waiting for another process to finish "
                    f"downloading the model (lock: {lock_path}); "
                    "remove the lock file if no download is running"
                ) from None
            time.sleep(poll_interval)
            continue
        try:
            os.write(fd, f"pid={os.getpid()} started={time.time():.0f}\n".encode("ascii"))
        finally:
            os.close(fd)
        try:
            yield
        finally:
            lock_path.unlink(missing_ok=True)
        return


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in (408, 429) or exc.code >= 500
    return isinstance(
        exc,
        (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            http.client.HTTPException,
            ModelIntegrityError,
        ),
    )


def _download_once(
    url: str,
    temporary: Path,
    *,
    progress: ProgressCallback | None,
    timeout: float,
    expected_sha256: str | None,
    min_bytes: int,
    max_bytes: int,
) -> None:
    digest = hashlib.sha256()
    written = 0
    # Scheme is validated as https in ensure_model before this call.
    with urllib.request.urlopen(url, timeout=timeout) as response:  # nosec B310
        total_header = response.headers.get("Content-Length")
        total = int(total_header) if total_header and total_header.isdigit() else None
        if total is not None and total > max_bytes:
            raise ModelIntegrityError(
                f"model download is larger than the {max_bytes}-byte limit "
                f"(Content-Length: {total})"
            )
        with temporary.open("wb") as handle:
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise ModelIntegrityError(f"model download exceeded the {max_bytes}-byte limit")
                handle.write(chunk)
                digest.update(chunk)
                if progress is not None:
                    progress(written, total)
            handle.flush()
            os.fsync(handle.fileno())

    if total is not None and written != total:
        raise ModelIntegrityError(f"model download was incomplete ({written} of {total} bytes)")
    if written < min_bytes:
        raise ModelIntegrityError(
            f"downloaded model is unexpectedly small ({written} bytes; minimum is {min_bytes})"
        )
    if expected_sha256 is not None:
        actual = digest.hexdigest()
        if actual != expected_sha256:
            raise ModelIntegrityError(
                f"model checksum mismatch: expected {expected_sha256}, got {actual}"
            )


def _download_with_retries(
    path: Path,
    *,
    url: str,
    progress: ProgressCallback | None,
    timeout: float,
    expected_sha256: str | None,
    min_bytes: int,
    max_bytes: int,
    attempts: int,
    retry_delay: float,
) -> None:
    for attempt in range(1, attempts + 1):
        temporary = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.part")
        try:
            _download_once(
                url,
                temporary,
                progress=progress,
                timeout=timeout,
                expected_sha256=expected_sha256,
                min_bytes=min_bytes,
                max_bytes=max_bytes,
            )
            os.replace(temporary, path)
            _write_metadata(
                path,
                url=url,
                sha256=expected_sha256 or sha256_file(path),
                size_bytes=path.stat().st_size,
            )
            return
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            if attempt >= attempts or not _is_retryable(exc):
                raise
            delay = min(retry_delay * (2 ** (attempt - 1)), MAX_RETRY_DELAY)
            logger.warning(
                "Model download attempt %d/%d failed (%s); retrying in %.1fs",
                attempt,
                attempts,
                exc,
                delay,
            )
            if delay > 0:
                time.sleep(delay)


def ensure_model(
    path: Path,
    *,
    url: str = MODEL_URL,
    force: bool = False,
    progress: ProgressCallback | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    expected_sha256: str | None = MODEL_SHA256,
    min_bytes: int = MIN_MODEL_BYTES,
    max_bytes: int = MAX_MODEL_BYTES,
    attempts: int = DEFAULT_ATTEMPTS,
    retry_delay: float = DEFAULT_RETRY_DELAY,
    lock_timeout: float = DEFAULT_LOCK_TIMEOUT,
    poll_interval: float = LOCK_POLL_INTERVAL,
    stale_lock_seconds: float = STALE_LOCK_SECONDS,
) -> Path:
    """Return a usable model path, downloading and verifying it atomically when needed.

    A cached bundle that fails size or checksum validation is replaced with a fresh
    verified download. The existing file is only overwritten after the new download has
    passed validation, so a failed download never destroys a previously usable file.
    """
    digest = _normalize_digest(expected_sha256)
    _validate_limits(
        min_bytes=min_bytes,
        max_bytes=max_bytes,
        attempts=attempts,
        retry_delay=retry_delay,
        timeout=timeout,
        lock_timeout=lock_timeout,
        poll_interval=poll_interval,
        stale_lock_seconds=stale_lock_seconds,
    )
    if urlparse(url).scheme != "https":
        raise ValueError("model download url must use https")

    path = Path(path).expanduser()

    def usable() -> bool:
        return model_is_usable(
            path,
            expected_sha256=digest,
            min_bytes=min_bytes,
            max_bytes=max_bytes,
        )

    if not force and usable():
        return path
    if path.exists() and not force:
        logger.warning("Cached model at %s failed validation; downloading a fresh copy", path)

    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    with _download_lock(
        lock_path,
        timeout=lock_timeout,
        poll_interval=poll_interval,
        stale_after=stale_lock_seconds,
    ):
        if not force and usable():
            return path
        _download_with_retries(
            path,
            url=url,
            progress=progress,
            timeout=timeout,
            expected_sha256=digest,
            min_bytes=min_bytes,
            max_bytes=max_bytes,
            attempts=attempts,
            retry_delay=retry_delay,
        )
    return path
