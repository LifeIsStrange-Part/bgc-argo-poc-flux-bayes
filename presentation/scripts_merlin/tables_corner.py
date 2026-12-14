"""Posterior mean +- SD of every parameter (5 models with depth) and the corner plot of the two log-normals."""
import os
from pathlib import Path
import sys

os.chdir(Path(__file__).resolve().parents[2])   # repository root
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = "presentation/for_merlin"
os.makedirs(OUT, exist_ok=True)
FILES = {"log-normal": "5b_multi_lognormal", "Student-t": "5c_multi_student_t", "skew-normal": "5e_multi_skew_normal",
         "skew-t": "5f_multi_skew_t", "two log-normals": "5d_multi_mixture"}
TERMS = ["intercept", "T", "C", "Z", "T x C", "T x Z", "C x Z"]
SHAPE = {"Student-t": [("nu", "ν")], "skew-normal": [("alpha", "α (skewness)")], "skew-t": [("a", "a (left tail)"), ("b", "b (right tail)")]}
D = {n: dict(np.load(f"presentation/fits/draws_{k}.npz")) for n, k in FILES.items()}
fmt = lambda v: f"{v.mean():.4f} ± {v.std(ddof=1):.4f}"

table = {}
for n in ["log-normal", "Student-t", "skew-normal", "skew-t"]:
    d = D[n]
    col = {f"μ: {t}": fmt(d["beta"][:, j]) for j, t in enumerate(TERMS)}
    col |= {f"ln σ: {t}": fmt(d["gamma"][:, j]) for j, t in enumerate(TERMS)}
    col |= {lab: fmt(d[v]) for v, lab in SHAPE.get(n, [])}
    table[n] = col
pd.DataFrame(table).fillna("").to_csv(f"{OUT}/table_posterior_single_component.csv")

m = D["two log-normals"]
mix = {}
for k in range(2):
    mix[f"component {k + 1}"] = {"μ: intercept (α)": fmt(m["alpha"][:, k])} | {f"μ: {t}": fmt(m["beta"][:, j, k]) for j, t in enumerate(TERMS[1:])} \
        | {f"ln σ: {t}": fmt(m["gamma"][:, j, k]) for j, t in enumerate(TERMS)}
pd.DataFrame(mix).to_csv(f"{OUT}/table_posterior_two_lognormals.csv")
derived = {"λ (weight of component 1)": m["lambda"], "μ1 = α1": m["alpha"][:, 0], "σ1 = exp(γ1 intercept)": np.exp(m["gamma"][:, 0, 0]),
           "μ2 = α2": m["alpha"][:, 1], "σ2 = exp(γ2 intercept)": np.exp(m["gamma"][:, 0, 1])}
pd.Series({k: fmt(v) for k, v in derived.items()}).to_csv(f"{OUT}/table_two_lognormals_at_mean_predictors.csv", header=["mean ± SD"])
print(pd.DataFrame(table).fillna("").to_string())
print(pd.DataFrame(mix).to_string())
print(pd.Series({k: fmt(v) for k, v in derived.items()}).to_string())


def corner(P, colour, path):
    keys = list(P)
    k = len(keys)
    fig, ax = plt.subplots(k, k, figsize=(2 * k, 2 * k))
    for i, a_name in enumerate(keys):
        for j, b_name in enumerate(keys):
            a = ax[i, j]
            if j > i:
                a.axis("off"); continue
            if i == j:
                a.hist(P[a_name], bins=40, color=colour, histtype="step"); a.set_yticks([])
            else:
                h, xe, ye = np.histogram2d(P[b_name], P[a_name], bins=30)
                hs = np.sort(h.ravel())[::-1]; c = np.cumsum(hs) / hs.sum()
                a.scatter(P[b_name], P[a_name], s=1, color=colour, alpha=.15)
                a.contour((xe[1:] + xe[:-1]) / 2, (ye[1:] + ye[:-1]) / 2, h.T, levels=sorted(hs[np.searchsorted(c, [0.86, 0.39])]), colors="k", linewidths=.8)
                a.text(.05, .9, f"r = {np.corrcoef(P[b_name], P[a_name])[0, 1]:.2f}", transform=a.transAxes, fontsize=7)
            if i == k - 1: a.set_xlabel(b_name)
            else: a.set_xticklabels([])
            if j == 0 and i > 0: a.set_ylabel(a_name)
            elif i != j: a.set_yticklabels([])
            a.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(path, dpi=200)


corner({"μ1 = α1": derived["μ1 = α1"], "σ1": derived["σ1 = exp(γ1 intercept)"], "μ2 = α2": derived["μ2 = α2"],
        "σ2": derived["σ2 = exp(γ2 intercept)"], "λ": derived["λ (weight of component 1)"]}, "#7b3294", f"{OUT}/corner_two_lognormals.png")
