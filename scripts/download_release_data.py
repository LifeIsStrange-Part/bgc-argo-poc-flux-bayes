"""Download the two all-level Parquet files attached to the GitHub release into the repository root and check their SHA-256.

    python3 scripts/download_release_data.py            # both files (3.6 GB)
    python3 scripts/download_release_data.py cleaned    # only cleaned_data_alldepths.parquet (1.6 GB)

Only needed to rebuild presentation/fits/bins_100dbar.parquet (Part 0) or for the step 12-16 notebooks and the slide 7 figure;
everything else reads files that are in the repository.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/LifeIsStrange-Part/bgc-argo-poc-flux-bayes/releases/download/v1.0/"
FILES = {"cleaned_data_alldepths.parquet": "c484f727cfa8a211b5903c083edb8740642d5a0e06085794f1d2f12160f87a05",
         "source_data_alldepths.parquet": "0d53e019b2a92998fb242c97293bb46aeb1fc5030f4154880605c7e47374ed1a"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


wanted = [n for n in FILES if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
for name in wanted:
    target = ROOT / name
    if target.exists() and sha256(target) == FILES[name]:
        print(f"{name}: already present")
        continue
    print(f"{name}: downloading ...", flush=True)
    urllib.request.urlretrieve(URL + name, target)
    ok = sha256(target) == FILES[name]
    print(f"{name}: {'checksum ok' if ok else 'CHECKSUM MISMATCH'}")
    if not ok:
        sys.exit(1)
