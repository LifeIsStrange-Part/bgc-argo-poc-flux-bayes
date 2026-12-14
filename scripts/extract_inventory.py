#!/usr/bin/env python3
"""
Integrate sPOC and lPOC over three depth layers for every profile (mmol C m-2).

A profile is left empty in a layer if it does not reach the layer: its levels must come within 10 dbar of
both layer bounds, the same half-width as the depth windows of step 0. lPOC uses zoo_excluded = 0 levels only.

  python3 extract_inventory.py <folder with one CSV per profile> <output csv> <folder for partial results>
"""
import os
import sys

import numpy as np
import pandas as pd

LAYERS = [(100, 200), (200, 500), (500, 900)]
COLUMNS = ["pres_used", "spoc_mmol_m3", "lpoc_mmol_m3", "zoo_excluded"]
CHUNK = 5000


def integrate(pres, conc, top, bottom):
    """Trapezoid integral from top to bottom, or NaN if the levels do not reach both bounds."""
    keep = np.isfinite(pres) & np.isfinite(conc)
    p, c = pres[keep], conc[keep]
    if p.size == 0 or p.min() > top + 10 or p.max() < bottom - 10:
        return np.nan, np.nan
    inside = (p > top) & (p < bottom)
    grid = np.r_[top, p[inside], bottom]
    return np.trapezoid(np.interp(grid, p, c), grid), np.diff(grid).max()


def one_profile(path):
    uid = os.path.basename(path)[:-4]
    rows = []
    try:
        d = pd.read_csv(path, usecols=COLUMNS).sort_values("pres_used")
    except (ValueError, pd.errors.ParserError) as e:
        return [dict(cycle_uid=uid, top=t, bottom=b, read_error=str(e)[:80]) for t, b in LAYERS]
    pres, spoc = d["pres_used"].values, d["spoc_mmol_m3"].values
    lpoc = d["lpoc_mmol_m3"].where(d["zoo_excluded"] == 0).values
    for top, bottom in LAYERS:
        s, s_gap = integrate(pres, spoc, top, bottom)
        l, l_gap = integrate(pres, lpoc, top, bottom)
        rows.append(dict(cycle_uid=uid, top=top, bottom=bottom, spoc_inv=s, lpoc_inv=l,
                         spoc_max_gap=s_gap, lpoc_max_gap=l_gap))
    return rows


if __name__ == "__main__":
    source, output, parts = sys.argv[1:4]
    files = sorted(f for f in os.listdir(source) if f.endswith(".csv") and not f.startswith("._"))
    for start in range(0, len(files), CHUNK):
        part = os.path.join(parts, f"part_{start:06d}.csv")
        if os.path.exists(part):      # lets an interrupted run resume
            continue
        rows = [r for f in files[start:start + CHUNK] for r in one_profile(os.path.join(source, f))]
        pd.DataFrame(rows).to_csv(part, index=False)
        print(start + CHUNK, "of", len(files), flush=True)
    table = pd.concat([pd.read_csv(os.path.join(parts, p)) for p in sorted(os.listdir(parts))
                       if p.startswith("part_")])
    table.to_csv(output, index=False)
    print("FINISHED", table.shape, flush=True)
