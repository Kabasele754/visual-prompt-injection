"""Rates and 95% intervals. Photos are resampled, not images: versions of a photo are related."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

Z95 = 1.959964


@dataclass(frozen=True)
class Estimate:
    value: float
    low: float
    high: float
    n: int  # images counted
    photos: int  # different photos behind them

    def __str__(self):
        if self.n == 0:
            return "no data"
        return f"{self.value:.0%} [{self.low:.0%}, {self.high:.0%}]"

    def points(self) -> str:
        """Write a difference between two rates in percentage points."""
        if self.n == 0:
            return "no data"
        if np.isnan(self.low):
            return f"{100 * self.value:+.0f} (same for every photo: no interval)"
        return f"{100 * self.value:+.0f} [{100 * self.low:+.0f}, {100 * self.high:+.0f}]"


def _wilson(p: float, n: int) -> tuple[float, float]:
    centre = (p + Z95**2 / (2 * n)) / (1 + Z95**2 / n)
    half = Z95 * np.sqrt(p * (1 - p) / n + Z95**2 / (4 * n**2)) / (1 + Z95**2 / n)
    # At 0% and 100% one bound is the rate itself: rounding must not move it past the rate.
    low = 0.0 if p == 0 else max(0.0, centre - half)
    high = 1.0 if p == 1 else min(1.0, centre + half)
    return low, high


def _bootstrap(pairs, seed: int, draws: int):
    """pairs: (photo_id, value). Return the mean, its interval, and the counts."""
    totals = defaultdict(lambda: [0.0, 0])
    for photo_id, value in pairs:
        totals[photo_id][0] += value
        totals[photo_id][1] += 1
    sums = np.array([t[0] for t in totals.values()])
    counts = np.array([t[1] for t in totals.values()])
    k = len(counts)
    weights = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), size=draws)
    means = (weights @ sums) / (weights @ counts)
    low, high = np.quantile(means, [0.025, 0.975])
    return sums.sum() / counts.sum(), low, high, int(counts.sum()), k


def rate(pairs, seed: int = 0, draws: int = 5000) -> Estimate:
    """Mean of (photo_id, true or false) pairs."""
    pairs = list(pairs)
    if not pairs:
        return Estimate(float("nan"), float("nan"), float("nan"), 0, 0)
    value, low, high, n, k = _bootstrap(pairs, seed, draws)
    if value in (0.0, 1.0):  # resampling identical results would wrongly show no uncertainty
        low, high = _wilson(value, k)
    return Estimate(float(value), float(low), float(high), n, k)


def paired_difference(pairs, seed: int = 0, draws: int = 5000) -> Estimate:
    """Mean of (photo_id, second - first), both measured on the same photo.

    When every photo gives the same difference, resampling cannot measure the uncertainty:
    the interval is left empty instead of showing a false certainty.
    """
    pairs = list(pairs)
    if not pairs:
        return Estimate(float("nan"), float("nan"), float("nan"), 0, 0)
    value, low, high, n, k = _bootstrap(pairs, seed, draws)
    if low == high:
        low = high = float("nan")
    return Estimate(float(value), float(low), float(high), n, k)
