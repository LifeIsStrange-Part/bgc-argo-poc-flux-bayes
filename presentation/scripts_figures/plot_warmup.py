"""Convergence figure: 4 chains from 4 starting points, warm-up (300) + sampling (100), every model."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]   # repository root
import json, numpy as np, matplotlib.pyplot as plt
F = str(ROOT / "presentation") + "/"
ROWS = [("5a", "log-normal, one bin", ["beta[1]", "beta[3]", None, "gamma[1]", None, None]),
        ("5b", "log-normal", ["beta[1]", "beta[3]", "beta[4]", "gamma[1]", None, None]),
        ("5c", "Student-t", ["beta[1]", "beta[3]", "beta[4]", "gamma[1]", "nu", None]),
        ("5e", "skew-normal", ["beta[1]", "beta[3]", "beta[4]", "gamma[1]", "alpha", None]),
        ("5f", "skew-t", ["beta[1]", "beta[3]", "beta[4]", "gamma[1]", "a", "b"]),
        ("5d", "two log-normals", ["alpha[1]", "beta[2,1]", "beta[3,1]", "gamma[1,1]", "lambda", "alpha[2]"])]
LABEL = {"beta[1]": "μ intercept", "beta[3]": "μ slope C", "beta[4]": "μ slope Z", "gamma[1]": "ln σ intercept", "nu": "ν",
         "alpha": "α", "a": "a", "b": "b", "alpha[1]": "μ intercept, comp. 1", "beta[2,1]": "μ slope C, comp. 1",
         "beta[3,1]": "μ slope Z, comp. 1", "gamma[1,1]": "ln σ intercept, comp. 1", "lambda": "λ", "alpha[2]": "μ intercept, comp. 2"}
CC = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]
def init_value(init, name):
    if "[" not in name: return init[name]
    base, idx = name[:-1].split("["); idx = [int(i) - 1 for i in idx.split(",")]
    v = np.array(init[base]); return float(v[tuple(idx)]) if v.ndim == len(idx) else float(v.flat[idx[0]])
plt.rcParams.update({"font.size": 12})
fig, ax = plt.subplots(len(ROWS), 6, figsize=(24, 2.7 * len(ROWS)), constrained_layout=True)
for r, (key, name, pars) in enumerate(ROWS):
    d = np.load(F + f"fits/warmup_demo_{key}.npz"); cols = list(d["columns"]); arr = d["draws"]; inits = json.loads(str(d["inits"]))
    nw = 300
    for c, par in enumerate(pars):
        a = ax[r, c]
        if par is None: a.axis("off"); continue
        k = cols.index(par)
        for ch in range(4):
            line = np.r_[init_value(inits[ch], par), arr[:, ch, k]]
            a.plot(np.arange(len(line)), line, color=CC[ch], lw=0.9)
        a.axvspan(0, nw, color="0.93", zorder=0); a.axvline(nw, color="0.5", lw=0.8, ls="--")
        a.set_title(f"{name}\n{LABEL[par]}", fontsize=12); a.locator_params(axis="y", nbins=4)
for a in ax[-1]:
    if a.axison: a.set_xlabel("iteration (grey: warm-up)")
fig.savefig(F + "figures/part-6_warmup_convergence_all_models.png", dpi=150)
print("ok")