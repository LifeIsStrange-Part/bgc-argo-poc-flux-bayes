#!/usr/bin/env python3
"""
Daily SST and Chl-a within +-0.5 deg of each profile, for the profile day and the days before it.
Runs on sea or on the Mac; resumes if restarted.

For every profile and every day k = 0 (profile day), 1, ..., days-1 before it, the sum and the number of valid
pixels in the box are stored, so a mean over any set of days can be formed later, pixel-weighted.

  python3 covariates_daily.py --var sst --days 105 --limit 200                  # trial
  python3 covariates_daily.py --var chl --days 105 --workers 12                 # all

SST: env_data/oisst_sst_yearly/oisst_YYYY.nc. Chl-a: GlobColour gap-free 4 km daily from CMEMS, read lazily.
Output: results/1126_daily/{var}_daily{days}d/part_*.npz, each with arrays
cycle_uid (n), sum (n x days) and count (n x days). Combine them with combine_parts().
"""
import argparse
import glob
import logging
import os
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

SEA = os.environ.get("SEA_DATA", ".")
TAGS = os.path.join(SEA, "inputs", "cycles_biome_tags_v3_0531.csv")
SST_DIR = os.path.join(SEA, "env_data", "oisst_sst_yearly")
OUTDIR = os.path.join(SEA, "results", "1126_daily")
CHL_ID = "cmems_obs-oc_glo_bgc-plankton_my_l4-gapfree-multi-4km_P1D"
BOX = 0.5
CHUNK = 2000


def daily_sums(day, times, values, days):
    """values: (time, lat, lon) for one box. Returns sum and count per day before `day`, day 0 first."""
    total, count = np.zeros(days), np.zeros(days, dtype="int32")
    offset = (day - pd.to_datetime(times).normalize()).days.values
    for k in np.unique(offset[(offset >= 0) & (offset < days)]):
        v = values[offset == k].ravel()
        v = v[np.isfinite(v)]
        total[k], count[k] = v.sum(), v.size
    return total, count


def save(out_dir, rows, days):
    uid = np.array([r[0] for r in rows])
    path = os.path.join(out_dir, f"part_{time.time_ns()}.npz")
    np.savez(path + ".tmp.npz", cycle_uid=uid, sum=np.array([r[1] for r in rows]).reshape(len(rows), days),
             count=np.array([r[2] for r in rows]).reshape(len(rows), days))
    os.replace(path + ".tmp.npz", path)


def load_sst(year, days):
    """One calendar year plus the days before it that a window can reach."""
    import xarray as xr
    start = pd.Timestamp(year, 1, 1) - pd.Timedelta(days=days)
    end = pd.Timestamp(year, 12, 31, 23)
    parts = []
    for y in (year - 1, year):
        path = os.path.join(SST_DIR, f"oisst_{y}.nc")
        if os.path.exists(path):
            with xr.open_dataset(path) as ds:
                parts.append(ds["sst"].sel(time=slice(start, end)).load())
    if not parts:
        return None
    sst = xr.concat(parts, dim="time")
    return sst.assign_coords(lon=((sst.lon + 180) % 360) - 180).sortby("lon")


def run_sst(todo, days, out_dir):
    for year, group in todo.groupby(todo["day"].dt.year):
        started = time.time()
        sst = load_sst(year, days)
        if sst is None:
            print(f"  {year}: no OISST files", flush=True)
            continue
        times, lat, lon, values = sst.time.values, sst.lat.values, sst.lon.values, sst.values
        rows = []
        for r in group.itertuples():
            t = np.where((times >= np.datetime64(r.day - pd.Timedelta(days=days - 1))) & (times <= np.datetime64(r.day + pd.Timedelta(hours=23))))[0]
            la = np.where((lat >= r.lat - BOX) & (lat <= r.lat + BOX))[0]
            lo = np.where((lon >= r.lon - BOX) & (lon <= r.lon + BOX))[0]
            rows.append((r.cycle_uid, *daily_sums(r.day, times[t], values[np.ix_(t, la, lo)], days)))
        for i in range(0, len(rows), CHUNK):
            save(out_dir, rows[i:i + CHUNK], days)
        print(f"  {year}: {len(group):,} profiles, {time.time() - started:.0f} s", flush=True)


CHL = None


def start_worker():
    global CHL
    import copernicusmarine
    import dask
    logging.getLogger("copernicusmarine").setLevel(logging.ERROR)
    dask.config.set(scheduler="synchronous")
    CHL = copernicusmarine.open_dataset(dataset_id=CHL_ID)["CHL"]


def chl_one(job):
    key, day, lat, lon, days = job
    try:
        box = CHL.sel(latitude=slice(lat - BOX, lat + BOX), longitude=slice(lon - BOX, lon + BOX),
                      time=slice(day - pd.Timedelta(days=days - 1), day + pd.Timedelta(hours=23))).compute()
    except Exception:
        return key, np.full(days, np.nan), np.full(days, -1, dtype="int32")   # count -1 marks a failed read
    return (key, *daily_sums(day, box.time.values, box.values, days))


def run_chl(todo, days, out_dir, workers):
    jobs = [(r.cycle_uid, r.day, r.lat, r.lon, days) for r in todo.itertuples()]
    rows, started = [], time.time()
    with Pool(workers, initializer=start_worker) as pool:
        for n, row in enumerate(pool.imap_unordered(chl_one, jobs, chunksize=4), start=1):
            rows.append(row)
            if len(rows) == 500 or n == len(jobs):
                save(out_dir, rows, days)
                rows = []
                rate = n / (time.time() - started)
                print(f"  {n:,}/{len(jobs):,}  {rate:.1f}/s  ETA {(len(jobs) - n) / rate / 3600:.1f} h", flush=True)


def combine_parts(out_dir):
    parts = [np.load(p) for p in sorted(glob.glob(os.path.join(out_dir, "part_*.npz")))]
    if not parts:
        return np.array([]), np.zeros((0, 0)), np.zeros((0, 0))
    return tuple(np.concatenate([p[k] for p in parts]) for k in ("cycle_uid", "sum", "count"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--var", choices=["sst", "chl"], required=True)
    p.add_argument("--days", type=int, default=105)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    suffix = f"_limit{a.limit}" if a.limit else ""
    out_dir = os.path.join(OUTDIR, f"{a.var}_daily{a.days}d{suffix}")
    os.makedirs(out_dir, exist_ok=True)

    tags = pd.read_csv(TAGS, usecols=["cycle_uid", "date", "lat", "lon"], parse_dates=["date"]).dropna()
    tags["lon"] = (tags["lon"] + 180) % 360 - 180
    tags["day"] = tags["date"].dt.normalize()
    if a.limit:
        tags = tags.iloc[:a.limit]
    done = set(combine_parts(out_dir)[0])
    todo = tags[~tags["cycle_uid"].isin(done)]
    print(f"{a.var} daily, {a.days} days: {len(tags):,} profiles, {len(done):,} done, {len(todo):,} to do -> {out_dir}", flush=True)

    if len(todo):
        run_sst(todo, a.days, out_dir) if a.var == "sst" else run_chl(todo, a.days, out_dir, a.workers)
    uid, total, count = combine_parts(out_dir)
    failed = (count < 0).any(axis=1).sum()
    empty = (count.clip(min=0).sum(axis=1) == 0).sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = total.sum(axis=1) / count.clip(min=0).sum(axis=1)
    print(f"finished: {len(uid):,} profiles, {failed:,} failed reads, {empty:,} without any valid pixel, "
          f"mean over all days P1/P50/P99 = {np.nanpercentile(mean, [1, 50, 99]).round(3).tolist()}, "
          f"median pixels per day {np.median(count[count >= 0]):.0f}", flush=True)


if __name__ == "__main__":
    main()
