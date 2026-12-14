"""
Predictors for every level, averaged over a window that moves back in time with depth.

A level at pressure z (dbar) gets the pixel-weighted mean over days k0 to k0 + width - 1 before the profile,
with k0 = round(z / speed) - width / 2. With speed = 10 m d-1 and width = 10 days, 100 dbar takes days 5-14
before the profile and 1000 dbar days 95-104. The daily sums come from covariates_daily.py.
"""
import glob
import os

import numpy as np


def load_daily(folder):
    """cycle_uid, daily pixel sums and daily pixel counts (failed reads count as no pixel)."""
    parts = [np.load(p) for p in sorted(glob.glob(os.path.join(folder, "part_*.npz")))]
    uid, total, count = (np.concatenate([p[k] for p in parts]) for k in ("cycle_uid", "sum", "count"))
    return uid, np.nan_to_num(total), count.clip(min=0)


def window_mean(level_uid, pres, daily, speed=10, width=10):
    """Mean over the depth-dependent window for each level; NaN where the window has no valid pixel."""
    uid, total, count = daily
    days = total.shape[1]
    row = np.searchsorted(uid, level_uid)
    found = (row < len(uid)) & (uid[np.minimum(row, len(uid) - 1)] == level_uid)
    k0 = np.rint(pres / speed).astype(int) - width // 2
    k1 = k0 + width
    assert k0.min() >= 0 and k1.max() <= days, "window reaches beyond the extracted days"
    zero = np.zeros((len(uid), 1))
    cum_sum, cum_count = np.hstack([zero, total.cumsum(1)]), np.hstack([zero, count.cumsum(1)])
    row = np.where(found, row, 0)
    s = cum_sum[row, k1] - cum_sum[row, k0]
    n = cum_count[row, k1] - cum_count[row, k0]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(found & (n > 0), s / n, np.nan)


def sort_daily(daily):
    """Sort by cycle_uid so window_mean can look rows up with searchsorted."""
    order = np.argsort(daily[0])
    return tuple(a[order] for a in daily)
