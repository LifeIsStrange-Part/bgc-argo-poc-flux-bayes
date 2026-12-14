"""Slide 7: ln F distribution of BGC-Argo flux at 100, 200, 500 and 900 m and all four together, against a normal
with the same mean and SD (log y-axis shows the tails). F = 5 sPOC + 74 lPOC, profile mean within +-10 dbar of each depth."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

NAVY, BLUE, CORAL = "#0E1A2B", "#2E5F9E", "#E88A5A"
lv = pd.read_parquet("cleaned_data_alldepths.parquet", columns=["cycle_uid", "pres", "F_5_74"])
lv = lv[lv["F_5_74"] > 0]
data = {}
for z in [100, 200, 500, 900]:
    w = lv[(lv["pres"] >= z - 10) & (lv["pres"] <= z + 10)]
    data[f"{z} m"] = np.log(w.groupby("cycle_uid")["F_5_74"].mean().values)
data["all depths, all data"] = np.log(lv["F_5_74"].values)     # every measured level with F > 0, 50-2000 dbar

rows = {}
for k, y in data.items():
    m, s = y.mean(), y.std()
    rows[k] = {"profiles": len(y), "excess kurtosis": stats.kurtosis(y), "skewness": stats.skew(y),
               "share above mean+3SD": np.mean(y > m + 3 * s), "share below mean-3SD": np.mean(y < m - 3 * s)}
table = pd.DataFrame(rows).T
print(table.round(4).to_string(), "\n(normal: excess kurtosis 0, 0.0013 beyond each 3SD line)")
table.to_csv("presentation/slides_intro/slide7_tail_stats.csv")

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
fig.savefig("presentation/slides_intro/fig_slide7_depths.png", dpi=220, facecolor="white")
