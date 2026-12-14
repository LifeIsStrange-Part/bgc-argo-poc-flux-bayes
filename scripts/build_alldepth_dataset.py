#!/usr/bin/env python3
"""
All measured levels of every profile, with sPOC and lPOC concentration and flux (5 and 74 m d-1).

Writes two Parquet files next to source_data_perdepth.xlsx, the all-level counterparts of that file and of
cleaned_data.csv:

  source_data_alldepths.parquet    every level of every profile, nothing removed, high_deep_bbp only flagged
  cleaned_data_alldepths.parquet   levels that pass the rules of step 2: sPOC exists, deep BBP not high,
                                   same-day SST exists, same-day Chl-a exists

lPOC flux uses zoo_excluded = 0 levels only, as in step 0; the lPOC concentration itself is kept at every level.

  python3 build_alldepth_dataset.py <folder with one CSV per profile> <project folder> <folder for partial results>
"""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

W_SPOC, W_LPOC = 5, 74   # m d-1
COLUMNS = ["pres_used", "spoc_mmol_m3", "lpoc_mmol_m3", "zoo_excluded"]
CHUNK = 2000


def one_profile(path):
    d = pd.read_csv(path, usecols=COLUMNS).sort_values("pres_used")
    d.insert(0, "cycle_uid", os.path.basename(path)[:-4])
    return d.rename(columns={"pres_used": "pres"})


def add_flux(d):
    d["spoc_flux_5"] = W_SPOC * d["spoc_mmol_m3"]
    d["lpoc_flux_74"] = W_LPOC * d["lpoc_mmol_m3"].where(d["zoo_excluded"] == 0)
    d["F_5_74"] = d["spoc_flux_5"] + d["lpoc_flux_74"]
    return d


def combine(parts, output, rule=None):
    """Stream the partial files into one Parquet file, so the whole table is never in memory."""
    writer, rows = None, 0
    for part in parts:
        d = pd.read_parquet(part)
        if rule is not None:
            d = d[rule(d)].drop(columns="high_deep_bbp")
        table = pa.Table.from_pandas(d, preserve_index=False)
        writer = writer or pq.ParquetWriter(output, table.schema, compression="zstd")
        writer.write_table(table)
        rows += len(d)
    writer.close()
    return rows


if __name__ == "__main__":
    source, project, parts_dir = sys.argv[1:4]
    os.makedirs(parts_dir, exist_ok=True)
    profiles = pd.read_excel(os.path.join(project, "source_data_perdepth.xlsx"), sheet_name="profiles",
                             usecols=["cycle_uid", "high_deep_bbp", "sst_day", "chl_day"])
    files = sorted(f for f in os.listdir(source) if f.endswith(".csv") and f[0].isdigit())
    failed = []
    for start in range(0, len(files), CHUNK):
        part = os.path.join(parts_dir, f"part_{start:06d}.parquet")
        if os.path.exists(part):      # lets an interrupted run resume
            continue
        tables = []
        for f in files[start:start + CHUNK]:
            try:
                tables.append(one_profile(os.path.join(source, f)))
            except (ValueError, pd.errors.ParserError) as e:
                failed.append((f, str(e)[:80]))
        d = add_flux(pd.concat(tables)).merge(profiles, on="cycle_uid", how="left")
        d.to_parquet(part + ".tmp", index=False)
        os.replace(part + ".tmp", part)
        print(min(start + CHUNK, len(files)), "of", len(files), flush=True)

    parts = sorted(os.path.join(parts_dir, p) for p in os.listdir(parts_dir) if p.endswith(".parquet"))
    n_all = combine(parts, os.path.join(project, "source_data_alldepths.parquet"))
    n_clean = combine(parts, os.path.join(project, "cleaned_data_alldepths.parquet"),
                      rule=lambda d: d["spoc_mmol_m3"].notna() & (d["high_deep_bbp"] == False)
                                     & (d["sst_day"] > -2) & (d["chl_day"] > 0))
    print("files that could not be read:", len(failed), failed[:5])
    print(f"FINISHED: {len(files):,} profiles, {n_all:,} levels in source, {n_clean:,} levels in cleaned", flush=True)
