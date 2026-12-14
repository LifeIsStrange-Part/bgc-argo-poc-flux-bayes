"""Short NUTS runs that keep warm-up, for the convergence figure: 300 warm-up + 100 sampling, 4 chains from 4 prior draws.
Full data (all bins; single-bin model: its 200-300 dbar bin). Usage: python warmup_demo.py <key>"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]   # repository root
import sys, time, json
import numpy as np, pandas as pd, cmdstanpy
sys.path.insert(0, str(ROOT / "presentation"))
from common import design
ROOT = str(ROOT) + "/"
key = sys.argv[1]
STAN = {"5a": "lognormal_narrow", "5b": "lognormal_narrow", "5c": "student_t_narrow", "5d": "mixture2_narrow",
        "5e": "skew_normal_narrow", "5f": "skew_t_narrow_v2"}[key]
bins = pd.read_parquet(ROOT + "presentation/fits/bins_100dbar.parquet")
if key == "5a":
    y, x = design(bins[bins["bin"] == 2], depth=False)
else:
    y, x = design(bins)
p = x.shape[1]
rng = np.random.default_rng(20261203)
def prior_init():
    if key == "5d":
        return {"alpha": np.sort(rng.normal(1.5, 0.5, 2)).tolist(), "beta": rng.normal(0, 0.3, (p - 1, 2)).tolist(),
                "gamma": np.vstack([rng.normal(-0.5, 0.3, (1, 2)), rng.normal(0, 0.1, (p - 1, 2))]).tolist(),
                "lambda": float(rng.beta(2, 2))}
    d = {"beta": np.r_[rng.normal(1.5, 0.5), rng.normal(0, 0.3, p - 1)].tolist(),
         "gamma": np.r_[rng.normal(-0.5, 0.3), rng.normal(0, 0.1, p - 1)].tolist()}
    if key == "5c": d["nu"] = float(rng.gamma(2, 1 / 0.1))
    if key == "5e": d["alpha"] = float(rng.normal(0, 5))
    if key == "5f": d["a"], d["b"] = float(rng.gamma(4, 1 / 0.5)), float(rng.gamma(4, 1 / 0.5))
    return d
inits = [prior_init() for _ in range(4)]
t0 = time.time()
fit = cmdstanpy.CmdStanModel(stan_file=ROOT + f"model/{STAN}.stan").sample(
    data=dict(N=len(y), p=p, y=y, x=x, prior_only=0), chains=4, parallel_chains=4, seed=20261203,
    iter_warmup=300, iter_sampling=100, save_warmup=True, adapt_delta=0.9, inits=inits, show_progress=False)
arr = fit.draws(inc_warmup=True)              # (iterations, chains, columns)
np.savez(ROOT + f"presentation/fits/warmup_demo_{key}.npz", draws=arr, columns=np.array(fit.column_names),
         inits=json.dumps(inits), N=len(y))
print(key, "done", f"{(time.time() - t0) / 60:.1f} min", arr.shape, flush=True)