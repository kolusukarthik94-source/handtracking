"""Tests for landmark stabilization filters."""

from __future__ import annotations

import pytest

from handtracking.filters import ExponentialMovingAverage, OneEuroFilter, OneEuroFilterConfig
from handtracking.landmarks import Point


def test_ema_initial_sample_returned_unchanged() -> None:
    filt = ExponentialMovingAverage(alpha=0.5)
    point = Point(0.1, 0.2, 0.3)
    assert filt.filter(point) == point


def test_ema_smooths_toward_new_values() -> None:
    filt = ExponentialMovingAverage(alpha=0.5)
    filt.filter(Point(0.0, 0.0, 0.0))
    result = filt.filter(Point(1.0, 1.0, 1.0))
    assert result.x == pytest.approx(0.5)
    assert result.y == pytest.approx(0.5)
    assert result.z == pytest.approx(0.5)


def test_ema_higher_alpha_reacts_faster() -> None:
    fast = ExponentialMovingAverage(alpha=0.9)
    slow = ExponentialMovingAverage(alpha=0.1)
    fast.filter(Point(0.0, 0.0, 0.0))
    slow.filter(Point(0.0, 0.0, 0.0))
    fast_result = fast.filter(Point(1.0, 0.0, 0.0))
    slow_result = slow.filter(Point(1.0, 0.0, 0.0))
    assert fast_result.x > slow_result.x


def test_ema_reset() -> None:
    filt = ExponentialMovingAverage(alpha=0.5)
    filt.filter(Point(0.0, 0.0, 0.0))
    filt.filter(Point(1.0, 0.0, 0.0))
    filt.reset()
    assert filt.filter(Point(2.0, 0.0, 0.0)) == Point(2.0, 0.0, 0.0)


def test_ema_rejects_invalid_alpha() -> None:
    with pytest.raises(ValueError):
        ExponentialMovingAverage(alpha=0.0)
    with pytest.raises(ValueError):
        ExponentialMovingAverage(alpha=1.5)


def test_one_euro_initial_sample_returned_unchanged() -> None:
    filt = OneEuroFilter()
    point = Point(0.1, 0.2, 0.3)
    assert filt.filter(point, timestamp=0.0) == point


def test_one_euro_smooths_values() -> None:
    filt = OneEuroFilter(min_cutoff=1.0, beta=0.0, d_cutoff=1.0)
    filt.filter(Point(0.0, 0.0, 0.0), timestamp=0.0)
    result = filt.filter(Point(1.0, 0.0, 0.0), timestamp=0.1)
    assert result.x < 1.0  # Should be smoothed toward 0


def test_one_euro_reset() -> None:
    filt = OneEuroFilter()
    filt.filter(Point(0.0, 0.0, 0.0), timestamp=0.0)
    filt.filter(Point(1.0, 0.0, 0.0), timestamp=0.1)
    filt.reset()
    assert filt.filter(Point(2.0, 0.0, 0.0), timestamp=0.2) == Point(2.0, 0.0, 0.0)


def test_one_euro_config() -> None:
    config = OneEuroFilterConfig(min_cutoff=2.0, beta=0.5, d_cutoff=0.5)
    filt = OneEuroFilter(config)
    assert filt.filter(Point(0.1, 0.2, 0.3), timestamp=0.0) == Point(0.1, 0.2, 0.3)


def test_one_euro_rejects_invalid_params() -> None:
    with pytest.raises(ValueError):
        OneEuroFilter(min_cutoff=0.0)
    with pytest.raises(ValueError):
        OneEuroFilter(d_cutoff=0.0)
