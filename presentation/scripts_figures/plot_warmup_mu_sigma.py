"""Two figures: mu intercept and ln sigma intercept, warm-up + sampling, 4 chains, every model (2 x 3 panels)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]   # repository root
import json, numpy as np, matplotlib.pyplot as plt
F = str(ROOT / "presentation") + "/"
MODELS = [("5a", "log-normal, one bin"), ("5b", "log-normal"), ("5c", "Student-t"),
          ("5e", "skew-normal"), ("5f", "skew-t"), ("5d", "two log-normals (component 1)")]
PAR = {"mu": ("beta[1]", "alpha[1]", "μ intercept"), "sigma": ("gamma[1]", "gamma[1,1]", "ln σ intercept")}
CC = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]
def init_value(init, name):
    if "[" not in name: return init[name]
    base, idx = name[:-1].split("["); idx = [int(i) - 1 for i in idx.split(",")]
    v = np.array(init[base]); return float(v[tuple(idx)]) if v.ndim == len(idx) else float(v.flat[idx[0]])
plt.rcParams.update({"font.size": 15})
for tag, (par, par_mix, label) in PAR.items():
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.5), constrained_layout=True)
    for a, (key, name) in zip(ax.ravel(), MODELS):
        d = np.load(F + f"fits/warmup_demo_{key}.npz"); cols = list(d["columns"]); arr = d["draws"]; inits = json.loads(str(d["inits"]))
        p = par_mix if key == "5d" else par; k = cols.index(p)
        for ch in range(4):
            line = np.r_[init_value(inits[ch], p), arr[:, ch, k]]
            a.plot(np.arange(len(line)), line, color=CC[ch], lw=1.3, label=f"chain {ch + 1}")
        a.axvspan(0, 300, color="0.93", zorder=0); a.axvline(300, color="0.5", lw=1, ls="--")
        a.set_title(name); a.locator_params(axis="y", nbins=5)
    for a in ax[1]: a.set_xlabel("iteration")
    for a in ax[:, 0]: a.set_ylabel(label)
    ax[0, 0].legend(frameon=False, fontsize=12, loc="lower right")
    fig.savefig(F + f"figures/part-6_warmup_{tag}.png", dpi=170)
print("ok")