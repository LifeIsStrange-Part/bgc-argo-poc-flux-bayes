"""
Flux integrated over 100-200 dbar for each profile, used as a predictor of the flux deeper down.

Trapezoid integral of F over 100-200 dbar, with F interpolated at the two bounds from the nearest levels, as in
extract_inventory.py. A profile counts only if its levels come within 10 dbar of both bounds. Units are
mmol C m-2 d-1 x dbar; after the log and standardization the integral and the 100-200 dbar mean give the same predictor.
"""
import numpy as np
import pandas as pd


def upper_integral(levels, top=100, bottom=200, reach=10):
    """levels: cycle_uid, pres, F (F > 0). Returns a Series cycle_uid -> integral."""
    near = levels[(levels["pres"] >= top - reach) & (levels["pres"] <= bottom + reach)].sort_values(["cycle_uid", "pres"])

    def one(g):
        p, f = g["pres"].values, g["F"].values
        if p.min() > top + reach or p.max() < bottom - reach:
            return np.nan
        grid = np.r_[top, p[(p > top) & (p < bottom)], bottom]
        return np.trapezoid(np.interp(grid, p, f), grid)

    return near.groupby("cycle_uid")[["pres", "F"]].apply(one).rename("upper_integral")
