from __future__ import annotations

import hashlib
import io
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from handtracking.model import (
    MAX_MODEL_BYTES,
    MIN_MODEL_BYTES,
    MODEL_SHA256,
    MODEL_URL,
    MODEL_VERSION,
    ModelIntegrityError,
    ModelLockTimeoutError,
    ensure_model,
    metadata_path,
    model_is_usable,
    read_model_metadata,
    sha256_file,
)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _payload(size: int = MIN_MODEL_BYTES) -> bytes:
    return b"\x5a" * size


class FakeResponse:
    """Minimal stand-in for the object returned by urllib.request.urlopen."""

    def __init__(self, data: bytes, *, declared_size: int | None = None) -> None:
        self._stream = io.BytesIO(data)
        self.headers: dict[str, str] = {}
        if declared_size is None:
            self.headers["Content-Length"] = str(len(data))
        elif declared_size >= 0:
            self.headers["Content-Length"] = str(declared_size)

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        return False


class FakeUrlOpen:
    """Records calls and returns (or raises) the queued responses in order."""

    def __init__(self, *responses: object) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, object]] = []

    def __call__(self, url: str, timeout: float | None = None) -> FakeResponse:
        self.calls.append({"url": url, "timeout": timeout})
        if not self._responses:
            raise AssertionError("urlopen called more times than expected")
        item = self._responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        assert isinstance(item, FakeResponse)
        return item


def _install(monkeypatch: pytest.MonkeyPatch, fake: FakeUrlOpen) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", fake)


def test_pinned_model_constants_are_consistent() -> None:
    assert MODEL_URL.startswith("https://storage.googleapis.com/mediapipe-models/")
    assert MODEL_URL.endswith("/hand_landmarker.task")
    assert MODEL_VERSION == "float16/1"
    assert len(MODEL_SHA256) == 64
    int(MODEL_SHA256, 16)
    assert MIN_MODEL_BYTES < MAX_MODEL_BYTES


def test_sha256_file_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "sample.bin"
    data = b"handtrack" * 100
    path.write_bytes(data)
    assert sha256_file(path) == _digest(data)


def test_missing_model_is_not_usable(tmp_path: Path) -> None:
    assert not model_is_usable(tmp_path / "missing.task")


def test_directory_is_not_usable(tmp_path: Path) -> None:
    assert not model_is_usable(tmp_path)


def test_small_model_is_not_usable(tmp_path: Path) -> None:
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(b"not a model")
    assert not model_is_usable(path)


def test_tampered_model_is_not_usable(tmp_path: Path) -> None:
    payload = _payload()
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(payload)
    assert model_is_usable(path, expected_sha256=_digest(payload))

    tampered = bytearray(payload)
    tampered[0] ^= 0xFF
    path.write_bytes(bytes(tampered))
    assert not model_is_usable(path, expected_sha256=_digest(payload))


def test_oversized_model_is_not_usable(tmp_path: Path) -> None:
    payload = _payload(2048)
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(payload)
    digest = _digest(payload)
    assert model_is_usable(path, expected_sha256=digest, min_bytes=1024, max_bytes=4096)
    assert not model_is_usable(path, expected_sha256=digest, min_bytes=1024, max_bytes=2047)


def test_verified_model_is_reused_without_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _payload()
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(payload)
    fake = FakeUrlOpen()
    _install(monkeypatch, fake)

    assert ensure_model(path, expected_sha256=_digest(payload)) == path
    assert fake.calls == []


def test_download_is_verified_and_metadata_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _payload(MIN_MODEL_BYTES + 10)
    fake = FakeUrlOpen(FakeResponse(payload))
    _install(monkeypatch, fake)
    path = tmp_path / "models" / "hand_landmarker.task"
    progress: list[tuple[int, int | None]] = []

    result = ensure_model(
        path,
        expected_sha256=_digest(payload),
        progress=lambda written, total: progress.append((written, total)),
        timeout=12.5,
        retry_delay=0,
    )

    assert result == path
    assert path.read_bytes() == payload
    assert fake.calls == [{"url": MODEL_URL, "timeout": 12.5}]
    assert progress[-1] == (len(payload), len(payload))
    metadata = read_model_metadata(path)
    assert metadata is not None
    assert metadata["sha256"] == _digest(payload)
    assert metadata["size_bytes"] == len(payload)
    assert metadata["url"] == MODEL_URL
    assert metadata["version"] == MODEL_VERSION
    assert isinstance(metadata["downloaded_at"], str)
    assert sorted(p.name for p in path.parent.iterdir()) == sorted(
        [path.name, metadata_path(path).name]
    )


def test_checksum_mismatch_retries_then_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad = _payload()
    fake = FakeUrlOpen(FakeResponse(bad), FakeResponse(bad))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(ModelIntegrityError, match="checksum mismatch"):
        ensure_model(path, expected_sha256=_digest(b"expected"), attempts=2, retry_delay=0)

    assert len(fake.calls) == 2
    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_transient_network_error_is_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _payload()
    fake = FakeUrlOpen(urllib.error.URLError("temporary failure"), FakeResponse(payload))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    assert ensure_model(path, expected_sha256=_digest(payload), attempts=3, retry_delay=0) == path
    assert len(fake.calls) == 2
    assert path.read_bytes() == payload


def test_retry_budget_is_bounded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeUrlOpen(*(urllib.error.URLError("down") for _ in range(3)))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(urllib.error.URLError):
        ensure_model(
            path,
            expected_sha256=_digest(_payload()),
            attempts=3,
            retry_delay=0,
        )

    assert len(fake.calls) == 3
    assert list(tmp_path.iterdir()) == []


def test_permanent_http_error_is_not_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    error = urllib.error.HTTPError(MODEL_URL, 404, "Not Found", hdrs=None, fp=None)
    fake = FakeUrlOpen(error)
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(urllib.error.HTTPError):
        ensure_model(path, expected_sha256=_digest(_payload()), attempts=3, retry_delay=0)

    assert len(fake.calls) == 1
    assert list(tmp_path.iterdir()) == []


def test_server_http_error_is_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _payload()
    error = urllib.error.HTTPError(MODEL_URL, 503, "Unavailable", hdrs=None, fp=None)
    fake = FakeUrlOpen(error, FakeResponse(payload))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    assert ensure_model(path, expected_sha256=_digest(payload), attempts=2, retry_delay=0) == path
    assert len(fake.calls) == 2


def test_declared_oversized_download_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"x" * 128
    fake = FakeUrlOpen(FakeResponse(payload, declared_size=MAX_MODEL_BYTES + 1))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(ModelIntegrityError, match="limit"):
        ensure_model(path, expected_sha256=_digest(payload), min_bytes=1, attempts=1)

    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_stream_larger_than_limit_is_aborted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"x" * 500
    fake = FakeUrlOpen(FakeResponse(payload, declared_size=-1))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(ModelIntegrityError, match="exceeded"):
        ensure_model(path, expected_sha256=_digest(payload), min_bytes=1, max_bytes=100, attempts=1)

    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_incomplete_download_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _payload()
    fake = FakeUrlOpen(FakeResponse(payload, declared_size=len(payload) + 10))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(ModelIntegrityError, match="incomplete"):
        ensure_model(path, expected_sha256=_digest(payload), attempts=1)

    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_too_small_download_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = b"small"
    fake = FakeUrlOpen(FakeResponse(payload))
    _install(monkeypatch, fake)
    path = tmp_path / "hand_landmarker.task"

    with pytest.raises(ModelIntegrityError, match="unexpectedly small"):
        ensure_model(path, expected_sha256=_digest(payload), attempts=1)

    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_corrupted_cached_model_is_replaced(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(_payload())
    replacement = _payload(MIN_MODEL_BYTES + 7)
    fake = FakeUrlOpen(FakeResponse(replacement))
    _install(monkeypatch, fake)

    result = ensure_model(path, expected_sha256=_digest(replacement), attempts=1)

    assert result == path
    assert path.read_bytes() == replacement
    assert len(fake.calls) == 1


def test_failed_repair_keeps_existing_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "hand_landmarker.task"
    original = _payload()
    path.write_bytes(original)
    fake = FakeUrlOpen(urllib.error.URLError("offline"))
    _install(monkeypatch, fake)

    with pytest.raises(urllib.error.URLError):
        ensure_model(path, expected_sha256=_digest(b"different"), attempts=1, retry_delay=0)

    assert path.read_bytes() == original
    assert not (tmp_path / (path.name + ".lock")).exists()
    assert all(not p.name.endswith(".part") for p in tmp_path.iterdir())


def test_force_redownloads_valid_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "hand_landmarker.task"
    path.write_bytes(_payload())
    replacement = _payload(MIN_MODEL_BYTES + 3)
    fake = FakeUrlOpen(FakeResponse(replacement))
    _install(monkeypatch, fake)

    result = ensure_model(
        path,
        force=True,
        expected_sha256=_digest(replacement),
        attempts=1,
    )

    assert result == path
    assert path.read_bytes() == replacement
    assert len(fake.calls) == 1


def test_concurrent_download_waits_for_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _payload()
    path = tmp_path / "hand_landmarker.task"
    lock_path = tmp_path / "hand_landmarker.task.lock"
    lock_path.write_text("other process\n", encoding="ascii")
    fake = FakeUrlOpen(FakeResponse(payload))
    _install(monkeypatch, fake)
    results: list[Path] = []
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            results.append(
                ensure_model(
                    path,
                    expected_sha256=_digest(payload),
                    lock_timeout=5.0,
                    poll_interval=0.01,
                    retry_delay=0,
                )
            )
        except BaseException as exc:  # pragma: no cover - surfaced via assertion below
            errors.append(exc)

    thread = threading.Thread(target=worker)
    started = time.monotonic()
    thread.start()
    time.sleep(0.2)
    assert thread.is_alive()
    assert fake.calls == []
    lock_path.unlink()
    thread.join(timeout=5)

    assert not thread.is_alive()
    assert errors == []
    assert results == [path]
    assert time.monotonic() - started >= 0.19
    assert path.read_bytes() == payload


def test_download_lock_retries_after_windows_permission_denial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    if os.name != "nt":
        pytest.skip("Windows-only delete-pending lock race")
    payload = _payload()
    path = tmp_path / "hand_landmarker.task"
    lock_path = tmp_path / "hand_landmarker.task.lock"
    fake = FakeUrlOpen(FakeResponse(payload))
    _install(monkeypatch, fake)
    real_open = os.open
    denied_once = {"done": False}

    def flaky_open(filename: object, flags: int, mode: int = 0o777) -> int:
        if Path(str(filename)) == lock_path and not denied_once["done"]:
            denied_once["done"] = True
            raise PermissionError(13, "Permission denied", str(filename))
        return real_open(filename, flags, mode)  # type: ignore[arg-type]

    monkeypatch.setattr("handtracking.model.os.open", flaky_open)

    result = ensure_model(
        path,
        expected_sha256=_digest(payload),
        lock_timeout=2.0,
        poll_interval=0.01,
        retry_delay=0,
    )

    assert result == path
    assert denied_once["done"] is True
    assert path.read_bytes() == payload


def test_lock_timeout_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "hand_landmarker.task"
    (tmp_path / "hand_landmarker.task.lock").write_text("busy\n", encoding="ascii")
    fake = FakeUrlOpen()
    _install(monkeypatch, fake)

    with pytest.raises(ModelLockTimeoutError, match="timed out"):
        ensure_model(
            path,
            expected_sha256=_digest(_payload()),
            lock_timeout=0.0,
            poll_interval=0.01,
        )

    assert fake.calls == []


def test_stale_lock_is_removed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _payload()
    path = tmp_path / "hand_landmarker.task"
    lock_path = tmp_path / "hand_landmarker.task.lock"
    lock_path.write_text("stale\n", encoding="ascii")
    old = time.time() - 3600
    os.utime(lock_path, (old, old))
    fake = FakeUrlOpen(FakeResponse(payload))
    _install(monkeypatch, fake)

    result = ensure_model(
        path,
        expected_sha256=_digest(payload),
        stale_lock_seconds=60.0,
        retry_delay=0,
    )

    assert result == path
    assert not lock_path.exists()
    assert len(fake.calls) == 1


@pytest.mark.parametrize("digest", ["", "abc", "z" * 64, "a" * 63])
def test_invalid_expected_digest_is_rejected(tmp_path: Path, digest: str) -> None:
    with pytest.raises(ValueError, match="expected_sha256"):
        ensure_model(tmp_path / "hand_landmarker.task", expected_sha256=digest)
    with pytest.raises(ValueError, match="expected_sha256"):
        model_is_usable(tmp_path / "hand_landmarker.task", expected_sha256=digest)


@pytest.mark.parametrize("url", ["http://example.com/model.task", "file:///tmp/model.task"])
def test_non_https_url_is_rejected(tmp_path: Path, url: str) -> None:
    with pytest.raises(ValueError, match="https"):
        ensure_model(tmp_path / "hand_landmarker.task", url=url)


@pytest.mark.parametrize(
    "overrides",
    [
        {"attempts": 0},
        {"min_bytes": 0},
        {"min_bytes": 10, "max_bytes": 5},
        {"timeout": 0},
        {"retry_delay": -1},
        {"lock_timeout": -1},
        {"poll_interval": 0},
        {"stale_lock_seconds": -1},
    ],
)
def test_invalid_options_are_rejected(tmp_path: Path, overrides: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        ensure_model(tmp_path / "hand_landmarker.task", **overrides)  # type: ignore[arg-type]


def test_metadata_missing_or_corrupt_returns_none(tmp_path: Path) -> None:
    path = tmp_path / "hand_landmarker.task"
    assert read_model_metadata(path) is None
    metadata_path(path).write_text("{not json", encoding="utf-8")
    assert read_model_metadata(path) is None
    metadata_path(path).write_text("[1, 2, 3]", encoding="utf-8")
    assert read_model_metadata(path) is None
