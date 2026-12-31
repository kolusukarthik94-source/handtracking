"""Landmark stabilization filters.

Available filters:

- :class:`ExponentialMovingAverage`: lightweight real-time filtering with a
  configurable smoothing factor. Higher alpha = more smoothing, more latency.
- :class:`OneEuroFilter`: adaptive filter that balances jitter reduction
  against responsiveness based on movement speed.

All filters operate on :class:`~handtracking.landmarks.Point` values.
"""

from __future__ import annotations

from dataclasses import dataclass

from .landmarks import Point


class ExponentialMovingAverage:
    """Exponential moving average filter for landmark coordinates.

    ``filtered = alpha * new + (1 - alpha) * previous``.

    A higher ``alpha`` reacts faster to changes but passes more jitter through.
    A lower ``alpha`` smooths more but introduces more latency.
    """

    def __init__(self, alpha: float = 0.3) -> None:
        if not 0.0 < alpha <= 1.0:
            raise ValueError("alpha must be greater than 0 and at most 1")
        self._alpha = alpha
        self._initialized = False
        self._x: float = 0.0
        self._y: float = 0.0
        self._z: float = 0.0

    def filter(self, point: Point) -> Point:
        """Filter one landmark point and return the smoothed result."""
        if not self._initialized:
            self._x = point.x
            self._y = point.y
            self._z = point.z
            self._initialized = True
            return point
        self._x = self._alpha * point.x + (1.0 - self._alpha) * self._x
        self._y = self._alpha * point.y + (1.0 - self._alpha) * self._y
        self._z = self._alpha * point.z + (1.0 - self._alpha) * self._z
        return Point(self._x, self._y, self._z)

    def reset(self) -> None:
        """Forget all previous state."""
        self._initialized = False


@dataclass
class OneEuroFilterConfig:
    """Configuration for :class:`OneEuroFilter`."""

    min_cutoff: float = 1.0
    """Minimum cutoff frequency (Hz). Lower = smoother."""

    beta: float = 0.0
    """Speed cutoff slope. Higher = more responsive to fast movement."""

    d_cutoff: float = 1.0
    """Cutoff frequency for the derivative estimator (Hz)."""


class _LowPassFilter:
    """Simple first-order low-pass filter for one axis."""

    def __init__(self, alpha: float) -> None:
        self._alpha = alpha
        self._initialized = False
        self._value: float = 0.0

    def filter(self, value: float) -> float:
        if not self._initialized:
            self._value = value
            self._initialized = True
            return value
        self._value = self._alpha * value + (1.0 - self._alpha) * self._value
        return self._value

    def set_alpha(self, alpha: float) -> None:
        self._alpha = alpha

    def reset(self) -> None:
        self._initialized = False


@dataclass
class _OneEuroState:
    """Primed filter state created on the first sample."""

    x_filter: _LowPassFilter
    y_filter: _LowPassFilter
    z_filter: _LowPassFilter
    dx_filter: _LowPassFilter
    dy_filter: _LowPassFilter
    dz_filter: _LowPassFilter
    last_x: float
    last_y: float
    last_z: float
    last_timestamp: float


class OneEuroFilter:
    """One Euro Filter for adaptive landmark smoothing.

    The One Euro Filter adapts its smoothing based on movement speed: slow
    movement is heavily smoothed (removing jitter), while fast movement is
    passed through with less latency.

    Parameters follow the original paper by Casiez, Roussel, and Vogel (2012).
    Each axis (x, y, z) is filtered independently.
    """

    def __init__(
        self,
        config: OneEuroFilterConfig | None = None,
        *,
        min_cutoff: float = 1.0,
        beta: float = 0.0,
        d_cutoff: float = 1.0,
    ) -> None:
        if config is not None:
            self._min_cutoff = config.min_cutoff
            self._beta = config.beta
            self._d_cutoff = config.d_cutoff
        else:
            self._min_cutoff = min_cutoff
            self._beta = beta
            self._d_cutoff = d_cutoff

        if self._min_cutoff <= 0:
            raise ValueError("min_cutoff must be greater than 0")
        if self._d_cutoff <= 0:
            raise ValueError("d_cutoff must be greater than 0")

        self._state: _OneEuroState | None = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        """Compute the smoothing coefficient for a cutoff frequency."""
        tau = 1.0 / (2.0 * 3.141592653589793 * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def filter(self, point: Point, timestamp: float) -> Point:
        """Filter one landmark point with a timestamp and return the result."""
        if self._state is None:
            x_filter = _LowPassFilter(alpha=1.0)
            y_filter = _LowPassFilter(alpha=1.0)
            z_filter = _LowPassFilter(alpha=1.0)
            dx_filter = _LowPassFilter(alpha=1.0)
            dy_filter = _LowPassFilter(alpha=1.0)
            dz_filter = _LowPassFilter(alpha=1.0)
            # Prime all filters with the initial sample so subsequent calls
            # interpolate from real values instead of from zero.
            x_filter.filter(point.x)
            y_filter.filter(point.y)
            z_filter.filter(point.z)
            self._state = _OneEuroState(
                x_filter=x_filter,
                y_filter=y_filter,
                z_filter=z_filter,
                dx_filter=dx_filter,
                dy_filter=dy_filter,
                dz_filter=dz_filter,
                last_x=point.x,
                last_y=point.y,
                last_z=point.z,
                last_timestamp=timestamp,
            )
            return point

        state = self._state
        dt = max(timestamp - state.last_timestamp, 1e-3)
        state.last_timestamp = timestamp

        # Raw derivative (speed) for each axis.
        dx = (point.x - state.last_x) / dt
        dy = (point.y - state.last_y) / dt
        dz = (point.z - state.last_z) / dt

        # Filtered derivative.
        filtered_dx = state.dx_filter.filter(dx)
        filtered_dy = state.dy_filter.filter(dy)
        filtered_dz = state.dz_filter.filter(dz)

        # Adaptive cutoff based on speed magnitude.
        speed = (
            filtered_dx * filtered_dx + filtered_dy * filtered_dy + filtered_dz * filtered_dz
        ) ** 0.5
        cutoff_x = self._min_cutoff + self._beta * speed
        cutoff_y = self._min_cutoff + self._beta * speed
        cutoff_z = self._min_cutoff + self._beta * speed

        state.x_filter.set_alpha(self._alpha(cutoff_x, dt))
        state.y_filter.set_alpha(self._alpha(cutoff_y, dt))
        state.z_filter.set_alpha(self._alpha(cutoff_z, dt))

        filtered_x = state.x_filter.filter(point.x)
        filtered_y = state.y_filter.filter(point.y)
        filtered_z = state.z_filter.filter(point.z)

        state.last_x = filtered_x
        state.last_y = filtered_y
        state.last_z = filtered_z

        return Point(filtered_x, filtered_y, filtered_z)

    def reset(self) -> None:
        """Forget all previous state."""
        self._state = None
