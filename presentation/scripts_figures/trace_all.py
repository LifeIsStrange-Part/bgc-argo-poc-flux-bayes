"""Trace plots (sampling phase, 4 chains x 1000) for every saved fit, from presentation/fits/."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]   # repository root
import numpy as np, matplotlib.pyplot as plt
F = str(ROOT / "presentation/fits") + "/"
# design columns: 1, T, C, Z, TC, TZ, CZ  (single bin: 1, T, C, TC)
def ch(v): return v.reshape(4, 1000)
M = [("log-normal, one bin", "draws_5a_single_layer", lambda d: [d["beta"][:, 0], d["beta"][:, 2], None, d["gamma"][:, 0], None, None], [None, None]),
     ("log-normal", "draws_5b_multi_lognormal", lambda d: [d["beta"][:, 0], d["beta"][:, 2], d["beta"][:, 3], d["gamma"][:, 0], None, None], [None, None]),
     ("Student-t", "draws_5c_multi_student_t", lambda d: [d["beta"][:, 0], d["beta"][:, 2], d["beta"][:, 3], d["gamma"][:, 0], d["nu"], None], ["ν", None]),
     ("two log-normals (comp. 1)", "draws_5d_multi_mixture", lambda d: [d["alpha"][:, 0], d["beta"][:, 1, 0], d["beta"][:, 2, 0], d["gamma"][:, 0, 0], d["lambda"], d["alpha"][:, 1]], ["λ", "μ intercept, comp. 2"]),
     ("skew-normal", "draws_5e_multi_skew_normal", lambda d: [d["beta"][:, 0], d["beta"][:, 2], d["beta"][:, 3], d["gamma"][:, 0], d["alpha"], None], ["α", None]),
     ("skew-t", "draws_5f_multi_skew_t", lambda d: [d["beta"][:, 0], d["beta"][:, 2], d["beta"][:, 3], d["gamma"][:, 0], d["a"], d["b"]], ["a", "b"]),
     ("skew-t, old prior", "oldprior_draws_5f_multi_skew_t", lambda d: [d["beta"][:, 0], d["beta"][:, 2], d["beta"][:, 3], d["gamma"][:, 0], d["a"], d["b"]], ["a", "b"])]
COLS = ["μ intercept", "μ slope C", "μ slope Z", "ln σ intercept"]
CC = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]
plt.rcParams.update({"font.size": 12})
fig, ax = plt.subplots(len(M), 6, figsize=(24, 2.6 * len(M)), constrained_layout=True)
for r, (name, f, get, extra) in enumerate(M):
    d = np.load(F + f + ".npz"); vals = get(d)
    for c, v in enumerate(vals):
        a = ax[r, c]
        if v is None: a.axis("off"); continue
        for k, line in enumerate(ch(v)): a.plot(line, color=CC[k], lw=0.5, alpha=0.8)
        a.set_title(f"{name}\n{(COLS + extra)[c]}", fontsize=12)
        a.ticklabel_format(useOffset=False); a.locator_params(axis="y", nbins=4)
        if r == len(M) - 1 or (r < len(M) - 1 and False): pass
    ax[r, 0].set_ylabel("value")
for a in ax[-1]: a.set_xlabel("iteration after warm-up") if a.axison else None
fig.savefig(ROOT / "presentation/figures/part-6_trace_all_models.png", dpi=150)
print("ok")