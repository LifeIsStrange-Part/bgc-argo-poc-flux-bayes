"""Held-out floats for skew-normal, skew-t and two log-normals, exactly as Part 9 did for the log-normal and Student-t.

Same 71 held-out floats (fits/heldout_test_mask.npy), refit on the other 90% with the same Stan model, priors, NUTS settings, seed and
starting values as the full fit (Parts 5e, 5f, 5d); score = log of the posterior-averaged predictive density of each held-out bin, 200 draws.
Usage: python3 heldout_rest.py <model name>
"""
import os
from pathlib import Path
import sys
import time
import warnings

os.chdir(Path(__file__).resolve().parents[2])   # repository root
sys.path.insert(0, "presentation")
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import logsumexp
from common import design, sample

name = sys.argv[1]
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
y, x = design(bins)
test = np.load("presentation/fits/heldout_test_mask.npy")
t = np.load("presentation/fits/draws_5c_multi_student_t.npz")
p = x.shape[1]
SETUP = {
    "skew-normal": ("model/skew_normal_narrow.stan", ["beta", "gamma", "alpha"],
                    {"beta": t["beta"].mean(0), "gamma": t["gamma"].mean(0), "alpha": 1.0}),
    "skew-t": ("model/skew_t_narrow_v2.stan", ["beta", "gamma", "a", "b"],
               {"beta": t["beta"].mean(0), "gamma": t["gamma"].mean(0), "a": t["nu"].mean() / 2, "b": t["nu"].mean() / 2}),
    "two log-normals": ("model/mixture2_narrow.stan", ["alpha", "beta", "gamma", "lambda"],
                        {"alpha": [0.94, 1.78], "beta": np.zeros((p - 1, 2)), "gamma": np.r_[[np.log([0.37, 0.73])], np.zeros((p - 1, 2))], "lambda": 0.31}),
}
stan_file, variables, inits = SETUP[name]
started = time.time()
fit = sample(stan_file, y[~test], x[~test], seed=13, inits=inits)
d = {v: fit.stan_variable(v) for v in variables}
tag = name.replace(" ", "_")
np.savez(f"presentation/fits/draws_9_{tag}_train.npz", divergent=fit.method_variables()["divergent__"], **d)
s = fit.summary()
s = s[s.index.str.startswith(tuple(variables))]
print(f"{name}: {(time.time() - started) / 60:.1f} min | max R-hat {s['R_hat'].max():.4f} | min ESS {s['ESS_bulk'].min():.0f} | "
      f"divergent {int(fit.method_variables()['divergent__'].sum())}", flush=True)

xs, ys = x[test], y[test]
use = np.linspace(0, len(d["gamma"]) - 1, 200).astype(int)
lp = []
for i in use:
    if name == "two log-normals":
        a, b, g, lam = d["alpha"][i], d["beta"][i], d["gamma"][i], d["lambda"][i]
        m1, m2 = a[0] + xs[:, 1:] @ b[:, 0], a[1] + xs[:, 1:] @ b[:, 1]
        lp.append(np.logaddexp(np.log(lam) + stats.norm.logpdf(ys, m1, np.exp(xs @ g[:, 0])),
                               np.log1p(-lam) + stats.norm.logpdf(ys, m2, np.exp(xs @ g[:, 1]))))
    else:
        m, sd = xs @ d["beta"][i], np.exp(xs @ d["gamma"][i])
        z = (ys - m) / sd
        base = stats.skewnorm.logpdf(z, d["alpha"][i]) if name == "skew-normal" else stats.jf_skew_t.logpdf(z, d["a"][i], d["b"][i])
        lp.append(base - np.log(sd))
lpd = logsumexp(np.array(lp), axis=0) - np.log(len(use))
np.save(f"presentation/fits/heldout_lpd_{tag}.npy", lpd)
print(f"{name}: held-out total log density {lpd.sum():.1f}, per bin {lpd.mean():.4f}, {len(lpd)} bins", flush=True)
