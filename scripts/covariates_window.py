#!/usr/bin/env python3
"""
SST and Chl-a over a time window around each profile, within +-0.5 deg. Runs on sea; resumes if restarted.

SST: env_data/oisst_sst_yearly/oisst_YYYY.nc. Chl-a: GlobColour gap-free 4 km daily from CMEMS, read lazily.

  python3 covariates_window.py --var sst --days 20 --limit 500     # trial
  python3 covariates_window.py --var chl --days 20 --workers 12    # all
  python3 covariates_window.py --var sst --days 20 --before        # the 20 days before, up to the profile day

Output: results/1104_window/{var}_window{days}d.csv (or {var}_before{days}d.csv with --before) with the mean and
median of all valid pixels in the window.
A profile with no valid pixel keeps its row, with n_valid = 0.
"""
import argparse
import logging
import os
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

SEA = os.environ.get("SEA_DATA", ".")
TAGS = os.path.join(SEA, "inputs", "cycles_biome_tags_v3_0531.csv")
SST_DIR = os.path.join(SEA, "env_data", "oisst_sst_yearly")
OUTDIR = os.path.join(SEA, "results", "1104_window")
CHL_ID = "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D"
BOX = 0.5


def summarize(key, values):
    v = np.asarray(values, dtype="float64").ravel()
    v = v[np.isfinite(v)]
    if v.size == 0:
        return dict(cycle_uid=key, mean=np.nan, median=np.nan, n_valid=0, err="")
    return dict(cycle_uid=key, mean=float(v.mean()), median=float(np.median(v)), n_valid=int(v.size), err="")


def load_sst(year, days):
    """One calendar year plus the days a window can reach into the years around it."""
    import xarray as xr
    start = pd.Timestamp(year, 1, 1) - pd.Timedelta(days=days)
    end = pd.Timestamp(year, 12, 31, 23) + pd.Timedelta(days=days)
    parts = []
    for y in (year - 1, year, year + 1):
        path = os.path.join(SST_DIR, f"oisst_{y}.nc")
        if os.path.exists(path):
            with xr.open_dataset(path) as ds:
                parts.append(ds["sst"].sel(time=slice(start, end)).load())
    if not parts:
        return None
    sst = xr.concat(parts, dim="time")
    return sst.assign_coords(lon=((sst.lon + 180) % 360) - 180).sortby("lon")


def run_sst(todo, days, out):
    for year, group in todo.groupby(todo["date"].dt.year):
        started = time.time()
        sst = load_sst(year, days)
        if sst is None:
            print(f"  {year}: no OISST files", flush=True)
            continue
        times, lat, lon, values = pd.to_datetime(sst.time.values), sst.lat.values, sst.lon.values, sst.values
        rows = []
        for r in group.itertuples():
            t = np.where((times >= r.t0) & (times <= r.t1))[0]
            la = np.where((lat >= r.lat - BOX) & (lat <= r.lat + BOX))[0]
            lo = np.where((lon >= r.lon - BOX) & (lon <= r.lon + BOX))[0]
            rows.append(summarize(r.cycle_uid, values[np.ix_(t, la, lo)]))
        pd.DataFrame(rows).to_csv(out, mode="a", header=not os.path.exists(out), index=False)
        print(f"  {year}: {len(group):,} profiles, {time.time() - started:.0f} s", flush=True)


CHL = None


def start_worker():
    global CHL
    import copernicusmarine
    import dask
    logging.getLogger("copernicusmarine").setLevel(logging.ERROR)
    dask.config.set(scheduler="synchronous")
    CHL = copernicusmarine.open_dataset(dataset_id=CHL_ID)["CHL"]


def chl_one(r):
    key, t0, t1, lat, lon = r
    try:
        box = CHL.sel(latitude=slice(lat - BOX, lat + BOX), longitude=slice(lon - BOX, lon + BOX),
                      time=slice(t0, t1)).compute()
    except Exception as e:
        return dict(cycle_uid=key, mean=np.nan, median=np.nan, n_valid=0, err=type(e).__name__)
    return summarize(key, box.values)


def run_chl(todo, out, workers):
    jobs = list(todo[["cycle_uid", "t0", "t1", "lat", "lon"]].itertuples(index=False, name=None))
    rows, started = [], time.time()
    with Pool(workers, initializer=start_worker) as pool:
        for n, row in enumerate(pool.imap_unordered(chl_one, jobs, chunksize=4), start=1):
            rows.append(row)
            if n % 500 == 0 or n == len(jobs):
                pd.DataFrame(rows).to_csv(out, mode="a", header=not os.path.exists(out), index=False)
                rows = []
                rate = n / (time.time() - started)
                print(f"  {n:,}/{len(jobs):,}  {rate:.1f}/s  ETA {(len(jobs) - n) / rate / 3600:.1f} h", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--var", choices=["sst", "chl"], required=True)
    p.add_argument("--days", type=int, default=20)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--before", action="store_true", help="window from days before the profile to the profile day")
    a = p.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    suffix = f"_limit{a.limit}" if a.limit else ""
    kind = "before" if a.before else "window"
    out = os.path.join(OUTDIR, f"{a.var}_{kind}{a.days}d{suffix}.csv")

    tags = pd.read_csv(TAGS, usecols=["cycle_uid", "date", "lat", "lon"], parse_dates=["date"]).dropna()
    tags["lon"] = (tags["lon"] + 180) % 360 - 180
    day = tags["date"].dt.normalize()
    tags["t0"] = day - pd.Timedelta(days=a.days)
    tags["t1"] = day + pd.Timedelta(days=0 if a.before else a.days, hours=23)
    if a.limit:
        tags = tags.iloc[:a.limit]
    done = set(pd.read_csv(out, usecols=["cycle_uid"])["cycle_uid"]) if os.path.exists(out) else set()
    todo = tags[~tags["cycle_uid"].isin(done)]
    print(f"{a.var} {kind} {a.days} d: {len(tags):,} profiles, {len(done):,} done, {len(todo):,} to do -> {out}", flush=True)

    if len(todo):
        run_sst(todo, a.days, out) if a.var == "sst" else run_chl(todo, out, a.workers)
    r = pd.read_csv(out)
    print(f"finished: {len(r):,} rows, {r['mean'].isna().sum():,} without a valid pixel, "
          f"mean P1/P50/P99 = {np.nanpercentile(r['mean'], [1, 50, 99]).round(3).tolist()}, "
          f"median window pixels {r['n_valid'].median():.0f}", flush=True)


if __name__ == "__main__":
    main()
