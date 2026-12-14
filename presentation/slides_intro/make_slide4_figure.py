"""Slide 4: distribution of the POC export flux compilation of Cael, Bisson & Follett (2018, GBC), all values > 0.
One histogram of F on a log axis with the log-normal fit; nothing else on the figure."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

NAVY, BLUE, CORAL = "#0E1A2B", "#2E5F9E", "#E88A5A"
plt.rcParams.update({"font.size": 15, "axes.edgecolor": NAVY, "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY,
                     "axes.spines.top": False, "axes.spines.right": False})
d = pd.read_excel("source/cael2018/gbc20760-sup-0003-supplementary.xlsx", header=None).set_index(0).T.iloc[:, :7]
F = pd.to_numeric(d.iloc[:, 3], errors="coerce").values
F = F[F >= 1]                                  # user choice: plot and fit F >= 1 mg C m-2 d-1 only (the left tail below 1 is cut)
y = np.log10(F)
fig, ax = plt.subplots(figsize=(7, 4.4))
edges = np.linspace(0, np.ceil(y.max() * 4) / 4, 33)
ax.hist(y, bins=edges, density=True, color=BLUE)
g = np.linspace(edges[0], edges[-1], 300)
ax.plot(g, stats.norm.pdf(g, y.mean(), y.std()), color=CORAL, lw=2.5)
ax.set_xticks([0, 1, 2, 3], ["1", "10", "100", "1000"])
ax.set(xlabel="POC flux (mg C m$^{-2}$ d$^{-1}$), log scale", ylabel="share of measurements")
ax.set_yticks([])
fig.tight_layout()
fig.savefig("presentation/slides_intro/fig_slide4_cael.png", dpi=220, facecolor="white")
s = np.sort(F)[::-1]
print(len(F), 'measurements with F >= 1 | share of flux in the largest 29%:', round(s[: int(round(0.29 * len(s)))].sum() / s.sum(), 3))
