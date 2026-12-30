"""Shared exception hierarchy for HandTrack.

Every application-specific error derives from :class:`HandTrackError` so callers can
catch framework failures with a single ``except`` clause while the original
``ValueError`` / ``OSError`` compatibility is preserved for existing handlers.
"""

from __future__ import annotations


class HandTrackError(Exception):
    """Base class for every HandTrack-specific error."""


class ConfigFileError(HandTrackError, ValueError):
    """Raised when an external configuration file is missing or invalid."""


class GestureConfigError(HandTrackError, ValueError):
    """Raised when gesture definitions or configuration files are invalid."""


class ModelError(HandTrackError, OSError):
    """Base error for model download and validation failures."""


class ModelIntegrityError(ModelError):
    """A downloaded or cached model failed size or checksum validation."""


class ModelLockTimeoutError(ModelError):
    """Timed out waiting for another process to finish a model download."""


class CameraError(HandTrackError, RuntimeError):
    """Raised when the camera cannot be opened, read, or reconnected."""


class ResolutionError(HandTrackError, ValueError):
    """Raised when a capture resolution cannot be supported by the device."""


class RecordingError(HandTrackError, OSError):
    """Raised when a screenshot or video recording cannot be written."""


class DiskSpaceError(RecordingError):
    """Raised when free disk space is insufficient for the requested output."""
