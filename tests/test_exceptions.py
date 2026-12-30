"""Tests for the shared exception hierarchy."""

from __future__ import annotations

import pytest

from handtracking import config, exceptions, gestures, model
from handtracking.exceptions import (
    CameraError,
    ConfigFileError,
    DiskSpaceError,
    GestureConfigError,
    HandTrackError,
    ModelError,
    ModelIntegrityError,
    ModelLockTimeoutError,
    RecordingError,
    ResolutionError,
)

_ALL_ERRORS: tuple[type[BaseException], ...] = (
    ConfigFileError,
    GestureConfigError,
    ModelError,
    ModelIntegrityError,
    ModelLockTimeoutError,
    CameraError,
    ResolutionError,
    RecordingError,
    DiskSpaceError,
)


def test_every_error_derives_from_handtrack_error() -> None:
    for error in _ALL_ERRORS:
        assert issubclass(error, HandTrackError), error.__name__


def test_legacy_compatibility_bases_are_preserved() -> None:
    assert issubclass(ConfigFileError, ValueError)
    assert issubclass(GestureConfigError, ValueError)
    assert issubclass(ModelError, OSError)
    assert issubclass(ModelIntegrityError, OSError)
    assert issubclass(ModelLockTimeoutError, OSError)
    assert issubclass(RecordingError, OSError)
    assert issubclass(CameraError, RuntimeError)
    assert issubclass(ResolutionError, ValueError)


def test_model_error_subclasses() -> None:
    assert issubclass(ModelIntegrityError, ModelError)
    assert issubclass(ModelLockTimeoutError, ModelError)
    assert issubclass(DiskSpaceError, RecordingError)
    assert issubclass(DiskSpaceError, ModelError) is False


def test_original_modules_reexport_the_shared_classes() -> None:
    assert config.ConfigFileError is exceptions.ConfigFileError
    assert gestures.GestureConfigError is exceptions.GestureConfigError
    assert model.ModelError is exceptions.ModelError
    assert model.ModelIntegrityError is exceptions.ModelIntegrityError
    assert model.ModelLockTimeoutError is exceptions.ModelLockTimeoutError


def test_errors_catchable_through_base_and_legacy_types() -> None:
    with pytest.raises(HandTrackError):
        raise ConfigFileError("missing")
    with pytest.raises(ValueError):
        raise ConfigFileError("missing")
    with pytest.raises(HandTrackError):
        raise ModelError("download failed")
    with pytest.raises(OSError):
        raise ModelError("download failed")
    with pytest.raises(RecordingError):
        raise DiskSpaceError("no space left")


def test_error_messages_are_preserved() -> None:
    with pytest.raises(ModelIntegrityError, match="checksum mismatch"):
        raise ModelIntegrityError("checksum mismatch")
