"""Same as make_slide7_depths.py, but for the 100 dbar bin means used in the model fits (presentation/fits/bins_100dbar.parquet)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

NAVY, BLUE, CORAL = "#0E1A2B", "#2E5F9E", "#E88A5A"
b = pd.read_parquet("presentation/fits/bins_100dbar.parquet", columns=["bin", "F"])
data = {f"{100 * k}–{100 * k + 100} m": np.log(b.loc[b["bin"] == k, "F"].values) for k in [1, 2, 5, 9]}
data["all bins, 100–1000 m"] = np.log(b["F"].values)
rows = {}
for k, y in data.items():
    m, s = y.mean(), y.std()
    rows[k] = {"bins": len(y), "SD of ln F": s, "excess kurtosis": stats.kurtosis(y), "skewness": stats.skew(y),
               "share above mean+3SD": np.mean(y > m + 3 * s), "share below mean-3SD": np.mean(y < m - 3 * s)}
for k in range(1, 10):
    y = np.log(b.loc[b["bin"] == k, "F"].values); m, s = y.mean(), y.std()
    rows.setdefault(f"(bin {100 * k}–{100 * k + 100})", {"bins": len(y), "SD of ln F": s, "excess kurtosis": stats.kurtosis(y), "skewness": stats.skew(y),
                     "share above mean+3SD": np.mean(y > m + 3 * s), "share below mean-3SD": np.mean(y < m - 3 * s)})
print(pd.DataFrame(rows).T.round(4).to_string(), "\n(normal: excess kurtosis 0, 0.0013 beyond each 3SD line)")
pd.DataFrame(rows).T.to_csv("presentation/slides_intro/slide7_tail_stats_bins.csv")

plt.rcParams.update({"font.size": 15, "axes.edgecolor": NAVY, "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY,
                     "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 5, figsize=(16, 3.8), sharey=True)
for a, (k, y) in zip(axes, data.items()):
    m, s = y.mean(), y.std()
    edges = np.linspace(m - 6 * s, m + 7 * s, 70)
    a.hist(y, bins=edges, density=True, color=BLUE)
    g = np.linspace(edges[0], edges[-1], 400)
    a.plot(g, stats.norm.pdf(g, m, s), color=CORAL, lw=2.2)
    a.set(yscale="log", ylim=(1e-5, 2), title=k, xlabel="ln F")
    a.title.set_color(NAVY)
axes[0].set_ylabel("density")
fig.tight_layout()
fig.savefig("presentation/slides_intro/fig_slide7_bins.png", dpi=220, facecolor="white")
