"""Figures and tables from the posterior predictive replicates (ppc_all_draws.py), and LOO / WAIC tables."""
import os
from pathlib import Path
import sys
import warnings

os.chdir(Path(__file__).resolve().parents[2])   # repository root
sys.path.insert(0, "presentation")
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import special, stats
from common import design

OUT = "presentation/for_merlin"
FILES = {"log-normal": "5b_multi_lognormal", "Student-t": "5c_multi_student_t", "skew-normal": "5e_multi_skew_normal",
         "skew-t": "5f_multi_skew_t", "two log-normals": "5d_multi_mixture"}
COLOR = {"log-normal": "#888780", "Student-t": "#2a78d6", "skew-normal": "#eb6834", "skew-t": "#1baf7a", "two log-normals": "#7b3294"}
R = {n: dict(np.load(f"presentation/fits/merlin_{k}.npz")) for n, k in FILES.items()}
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
y, x = design(bins)
depth = bins["bin"].values
DEPTHS = [f"{100 * b}–{100 * b + 100} m" for b in range(1, 10)]
SHOW = [1, 5, 9]
Q = [0.1, 1, 50, 99, 99.9]
QN = ["P0.1", "P1", "P50", "P99", "P99.9"]
LNF = "ln F (F in mmol C m$^{-2}$ d$^{-1}$)"

# 1. Posterior predictive histograms, 3 depth bins x 5 models, log y axis, 68% and 95% bands over the 4000 draws
edges = R["log-normal"]["edges"]
centres = (edges[1:] + edges[:-1]) / 2
fig, ax = plt.subplots(3, 5, figsize=(22, 11), sharex=True)
for r, b in enumerate(SHOW):
    obs = np.histogram(y[depth == b], edges)[0]
    for c, n in enumerate(FILES):
        h = R[n]["hist"][:, r, :]
        lo95, lo68, med, hi68, hi95 = np.percentile(h, [2.5, 16, 50, 84, 97.5], axis=0)
        a = ax[r, c]
        a.fill_between(centres, np.maximum(lo95, .3), np.maximum(hi95, .3), step="mid", color=COLOR[n], alpha=.25, lw=0, label="95% of replicates")
        a.fill_between(centres, np.maximum(lo68, .3), np.maximum(hi68, .3), step="mid", color=COLOR[n], alpha=.55, lw=0, label="68% of replicates")
        a.step(centres, np.maximum(obs, .3), where="mid", color="k", lw=1, label="observed")
        a.set(yscale="log", ylim=(0.5, 3 * obs.max()), xlim=(-2.5, 7))
        if r == 0: a.set_title(n, fontsize=14)
        if c == 0: a.set_ylabel(f"{DEPTHS[b - 1]}\nbins per 0.1 of ln F", fontsize=12)
        if r == 2: a.set_xlabel(LNF, fontsize=12)
ax[0, 0].legend(frameon=False, fontsize=10, loc="upper right")
fig.tight_layout()
fig.savefig(f"{OUT}/ppc_hist_3depths.png", dpi=180)

# 2. Percentiles per depth bin: observed, and the posterior median (with 68% interval) over the 4000 replicated data sets
obs_p = np.array([np.percentile(y[depth == b], Q) for b in range(1, 10)])            # (9, 5)
rows = []
for b in range(9):
    for j, qn in enumerate(QN):
        row = {"depth": DEPTHS[b], "percentile": qn, "observed": np.exp(obs_p[b, j])}
        for n in FILES:
            v = np.exp(R[n]["pct"][:, b, j])
            lo, med, hi = np.percentile(v, [16, 50, 84])
            row[n] = med
            row[f"{n} 16%"], row[f"{n} 84%"] = lo, hi
            row[f"{n} / observed"] = med / row["observed"]
        rows.append(row)
pct = pd.DataFrame(rows)
pct.to_csv(f"{OUT}/table_percentiles_per_depth.csv", index=False)

# 3. p_B tail test for the five models (slide 19 style)
spread = lambda a: np.diff(np.percentile(a, [50, 99]))[0]
t_spread = spread(y)
fig, ax = plt.subplots(5, 2, figsize=(9, 19))
pb = {}
for r, n in enumerate(FILES):
    rr = R[n]
    pairs = [("P99 − P50 of ln F", np.full(len(rr["spread"]), t_spread), rr["spread"]),
             ("share outside the 99.73% interval", rr["out_real"], rr["out_rep"])]
    pb[n] = {}
    for c, (lab, real, rep) in enumerate(pairs):
        a = ax[r, c]
        p = np.mean(rep >= real)
        a.scatter(rep, real, s=4, alpha=.3, color=COLOR[n])
        lo, hi = min(real.min(), rep.min()), max(real.max(), rep.max())
        pad = .05 * (hi - lo) + 1e-9
        a.plot([lo - pad, hi + pad], [lo - pad, hi + pad], "k--", lw=.8)
        a.set(xlabel=f"{lab}, replicated", ylabel=f"{lab}, real data", title=f"p_B = {p:.3f}")
        pb[n][f"{lab}: p_B"] = p
        pb[n][f"{lab}: real"] = np.median(real)
        pb[n][f"{lab}: replicated, 2.5-97.5%"] = f"{np.percentile(rep, 2.5):.4f}–{np.percentile(rep, 97.5):.4f}"
    ax[r, 0].annotate(n, (0, 1.15), xycoords="axes fraction", fontsize=12, fontweight="bold")
fig.tight_layout()
fig.savefig(f"{OUT}/pB_tail_5models.png", dpi=180)
pb = pd.DataFrame(pb).T
pb.to_csv(f"{OUT}/table_pB.csv")
print(pb.to_string())

# 4. LOO (PSIS, 1000 draws) and lppd from the same draws, so that p_LOO = lppd - elpd_LOO
D = {n: dict(np.load(f"presentation/fits/draws_{k}.npz")) for n, k in FILES.items()}


def loglik(n, d, i, xs, v):
    if n == "two log-normals":
        a, b, g, lam = d["alpha"][i], d["beta"][i], d["gamma"][i], d["lambda"][i]
        m1, m2 = a[0] + xs[:, 1:] @ b[:, 0], a[1] + xs[:, 1:] @ b[:, 1]
        s1, s2 = np.exp(xs @ g[:, 0]), np.exp(xs @ g[:, 1])
        return np.logaddexp(np.log(lam) + stats.norm.logpdf(v, m1, s1), np.log1p(-lam) + stats.norm.logpdf(v, m2, s2))
    m, s = xs @ d["beta"][i], np.exp(xs @ d["gamma"][i])
    z = (v - m) / s
    base = {"log-normal": lambda: stats.norm.logpdf(z), "Student-t": lambda: stats.t.logpdf(z, d["nu"][i]) if n == "Student-t" else None,
            "skew-normal": lambda: stats.skewnorm.logpdf(z, d["alpha"][i]), "skew-t": lambda: stats.jf_skew_t.logpdf(z, d["a"][i], d["b"][i])}[n]()
    return base - np.log(s)


loo = {}
for n in FILES:
    use = R[n]["loo_draws"]
    lppd = np.zeros(len(y))
    for c in range(0, len(y), 20000):
        sl = slice(c, c + 20000)
        ll = np.array([loglik(n, D[n], i, x[sl], y[sl]) for i in use])
        lppd[sl] = special.logsumexp(ll, axis=0) - np.log(len(use))
    e = R[n]["elpd_loo"]
    loo[n] = {"elpd_LOO": e.sum(), "p_LOO": lppd.sum() - e.sum(), "Pareto k > 0.7": int((R[n]["k_hat"] > 0.7).sum()),
              "Pareto k > 0.5": int((R[n]["k_hat"] > 0.5).sum()), "max Pareto k": R[n]["k_hat"].max()}
best = max(loo, key=lambda n: loo[n]["elpd_LOO"])
for n in FILES:
    diff = R[n]["elpd_loo"] - R[best]["elpd_loo"]
    loo[n]["difference to best"] = diff.sum()
    loo[n]["SE of difference"] = np.sqrt(len(diff)) * diff.std()
loo = pd.DataFrame(loo).T
loo.to_csv(f"{OUT}/table_loo.csv")
print(loo.round(2).to_string())
