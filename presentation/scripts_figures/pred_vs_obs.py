"""Predicted against observed ln F for every model (posterior-mean parameters; prediction = median of each bin's predictive distribution)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]   # repository root
import os, sys, numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy import stats
os.chdir(ROOT)
sys.path.insert(0, "presentation")
from common import design, r2
F = "presentation/fits/draws_{}.npz"
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
y, x = design(bins)
L = lambda k: dict(np.load(F.format(k)))
pred = {}
# single bin (200-300 dbar), no depth
yb, xb = design(bins[bins["bin"] == 2], depth=False)
d = L("5a_single_layer"); pred["log-normal, one bin (200–300 dbar)"] = (yb, xb @ d["beta"].mean(0))
for name, k, med in [("log-normal", "5b_multi_lognormal", lambda d: 0.0), ("Student-t", "5c_multi_student_t", lambda d: 0.0),
                     ("skew-normal", "5e_multi_skew_normal", lambda d: stats.skewnorm(d["alpha"].mean()).ppf(0.5)),
                     ("skew-t", "5f_multi_skew_t", lambda d: stats.jf_skew_t(d["a"].mean(), d["b"].mean()).ppf(0.5))]:
    d = L(k); pred[name] = (y, x @ d["beta"].mean(0) + np.exp(x @ d["gamma"].mean(0)) * med(d))
d = L("5d_multi_mixture")
lam, a, b, g = d["lambda"].mean(), d["alpha"].mean(0), d["beta"].mean(0), d["gamma"].mean(0)
m1, m2 = a[0] + x[:, 1:] @ b[:, 0], a[1] + x[:, 1:] @ b[:, 1]; s1, s2 = np.exp(x @ g[:, 0]), np.exp(x @ g[:, 1])
cdf = lambda v: lam * stats.norm.cdf(v, m1, s1) + (1 - lam) * stats.norm.cdf(v, m2, s2)
lo, hi = np.minimum(m1, m2) - 10, np.maximum(m1, m2) + 10
for _ in range(60):
    mid = (lo + hi) / 2; below = cdf(mid) < .5; lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
pred["two log-normals"] = (y, (lo + hi) / 2)
plt.rcParams.update({"font.size": 13})
fig, ax = plt.subplots(2, 3, figsize=(15, 9.5), sharex=True, sharey=True, constrained_layout=True)
for a_, (name, (obs, p)) in zip(ax.ravel(), pred.items()):
    a_.hexbin(p, obs, gridsize=80, bins="log", cmap="viridis", mincnt=1, extent=(-1, 5, -2, 7))
    a_.plot([-1, 5], [-1, 5], "r--", lw=1.2)
    a_.set_title(name, fontsize=13)
    a_.text(0.04, 0.93, f"r² = {r2(obs, p):.3f}\nn = {len(obs):,}", transform=a_.transAxes, va="top", fontsize=13,
            bbox=dict(facecolor="white", edgecolor="none", alpha=.8))
    print(f"{name:38s} r2 = {r2(obs, p):.4f}")
for a_ in ax[1]: a_.set_xlabel("predicted ln F (median of the predictive distribution)")
for a_ in ax[:, 0]: a_.set_ylabel("observed ln F")
fig.savefig("presentation/figures/part-10_pred_vs_obs.png", dpi=170)