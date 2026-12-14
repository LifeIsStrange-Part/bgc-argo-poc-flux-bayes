"""Posterior predictive replicates for one model with depth, from every one of its 4000 posterior draws, on all 651,590 bins.

Saves to presentation/fits/merlin_<key>.npz:
    pct        (4000, 9, 5)   percentiles P0.1, P1, P50, P99, P99.9 of the replicated ln F in each 100 dbar bin
    hist       (4000, 3, nb)  counts of replicated ln F per 0.1 of ln F, depth bins 100-200, 500-600, 900-1000 dbar
    spread     (4000,)        P99 - P50 of the replicated ln F, all bins
    out_real   (4000,)        share of observed bins outside the central 99.73% predictive interval of their own draw-s distribution
    out_rep    (4000,)        the same share for the replicated data
    elpd_loo, k_hat (651590,) PSIS-LOO from 1000 evenly spaced draws
Usage: python3 ppc_all_draws.py <model name>
"""
import os
from pathlib import Path
import sys
import time
import warnings

os.chdir(Path(__file__).resolve().parents[2])   # repository root
sys.path.insert(0, "presentation")
warnings.filterwarnings("ignore")

import arviz as az
import numpy as np
import pandas as pd
from scipy import special, stats
from common import design

FILES = {"log-normal": "5b_multi_lognormal", "Student-t": "5c_multi_student_t", "skew-normal": "5e_multi_skew_normal",
         "skew-t": "5f_multi_skew_t", "two log-normals": "5d_multi_mixture"}
name = sys.argv[1]
key = FILES[name]
d = dict(np.load(f"presentation/fits/draws_{key}.npz"))
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
y, x = design(bins)
depth = bins["bin"].values                      # 1 = 100-200 dbar ... 9 = 900-1000 dbar
rows = [np.flatnonzero(depth == b) for b in range(1, 10)]
SHOW = [1, 5, 9]
EDGES = np.arange(-3, 7.5 + 0.1, 0.1)
Q = [0.1, 1, 50, 99, 99.9]
LIMIT = stats.norm.cdf(-3)                      # 0.00135 in each tail
S = int(os.environ.get("NDRAWS", len(d["gamma"])))
rng = np.random.default_rng(19)


def params(i, xs):
    if name == "two log-normals":
        a, b, g = d["alpha"][i], d["beta"][i], d["gamma"][i]
        return d["lambda"][i], a[0] + xs[:, 1:] @ b[:, 0], np.exp(xs @ g[:, 0]), a[1] + xs[:, 1:] @ b[:, 1], np.exp(xs @ g[:, 1])
    return xs @ d["beta"][i], np.exp(xs @ d["gamma"][i])


def simulate(i, P):
    n = len(P[1])
    if name == "two log-normals":
        lam, m1, s1, m2, s2 = P
        return np.where(rng.random(n) < lam, rng.normal(m1, s1), rng.normal(m2, s2))
    m, s = P
    z = {"log-normal": lambda: rng.standard_normal(n), "Student-t": lambda: rng.standard_t(d["nu"][i], n) if name == "Student-t" else None,
         "skew-normal": lambda: stats.skewnorm.rvs(d["alpha"][i], size=n, random_state=rng),
         "skew-t": lambda: stats.jf_skew_t.rvs(d["a"][i], d["b"][i], size=n, random_state=rng)}[name]()
    return m + s * z


def cdf(i, v, P):
    if name == "two log-normals":
        lam, m1, s1, m2, s2 = P
        return lam * special.ndtr((v - m1) / s1) + (1 - lam) * special.ndtr((v - m2) / s2)
    m, s = P
    z = (v - m) / s
    if name == "log-normal":
        return special.ndtr(z)
    if name == "Student-t":
        return special.stdtr(d["nu"][i], z)
    if name == "skew-normal":
        return special.ndtr(z) - 2 * special.owens_t(z, d["alpha"][i])
    return stats.jf_skew_t.cdf(z, d["a"][i], d["b"][i])


def loglik(i, v, P):
    if name == "two log-normals":
        lam, m1, s1, m2, s2 = P
        return np.logaddexp(np.log(lam) + stats.norm.logpdf(v, m1, s1), np.log1p(-lam) + stats.norm.logpdf(v, m2, s2))
    m, s = P
    z = (v - m) / s
    base = {"log-normal": lambda: stats.norm.logpdf(z), "Student-t": lambda: stats.t.logpdf(z, d["nu"][i]) if name == "Student-t" else None,
            "skew-normal": lambda: stats.skewnorm.logpdf(z, d["alpha"][i]), "skew-t": lambda: stats.jf_skew_t.logpdf(z, d["a"][i], d["b"][i])}[name]()
    return base - np.log(s)


start = time.time()
pct = np.zeros((S, 9, len(Q)))
hist = np.zeros((S, len(SHOW), len(EDGES) - 1), dtype=np.int32)
spread, out_real, out_rep = np.zeros(S), np.zeros(S), np.zeros(S)
for i in range(S):
    P = params(i, x)
    rep = simulate(i, P)
    for b in range(9):
        pct[i, b] = np.percentile(rep[rows[b]], Q)
    for j, b in enumerate(SHOW):
        hist[i, j] = np.histogram(rep[rows[b - 1]], EDGES)[0]
    p50, p99 = np.percentile(rep, [50, 99])
    spread[i] = p99 - p50
    u_real, u_rep = cdf(i, y, P), cdf(i, rep, P)
    out_real[i] = np.mean((u_real < LIMIT) | (u_real > 1 - LIMIT))
    out_rep[i] = np.mean((u_rep < LIMIT) | (u_rep > 1 - LIMIT))
    if i % 500 == 0:
        print(f"{name}: draw {i} of {S}, {(time.time() - start) / 60:.1f} min", flush=True)

use = np.linspace(0, S - 1, 1000).astype(int)
elpd_loo, k_hat = np.zeros(len(y)), np.zeros(len(y))
for c in range(0, len(y), 20000):
    sl = slice(c, c + 20000)
    ll = np.array([loglik(i, y[sl], params(i, x[sl])) for i in use]).T          # (points, draws)
    lw, k = az.psislw(-ll, reff=1.0)
    elpd_loo[sl], k_hat[sl] = special.logsumexp(lw + ll, axis=1), k
print(f"{name}: LOO done, {(time.time() - start) / 60:.1f} min", flush=True)

np.savez(f"presentation/fits/merlin_{key}.npz", pct=pct, hist=hist, edges=EDGES, spread=spread, out_real=out_real, out_rep=out_rep,
         elpd_loo=elpd_loo, k_hat=k_hat, loo_draws=use)
print(f"{name}: done, {(time.time() - start) / 60:.1f} min", flush=True)
