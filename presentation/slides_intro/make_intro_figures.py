"""Figures for the three introduction slides (sinking flux, why log-normal, our data)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch
from scipy import stats

INK, MUTE, BLUE, PAPER, ACCENT = "#0E1A2B", "#6B7A8F", "#2E5F9E", "#FAFAF7", "#E88A5A"
plt.rcParams.update({"font.size": 13, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
                     "axes.spines.top": False, "axes.spines.right": False})
OUT = "presentation/slides_intro/"
bins = pd.read_parquet("presentation/fits/bins_100dbar.parquet")
F = bins["F"].values
y = np.log(F)

# 1. Sinking particles: schematic and the decay of the median flux with depth
fig, ax = plt.subplots(1, 2, figsize=(10, 6.2), gridspec_kw={"width_ratios": [1.1, 1]})
a = ax[0]
a.set(xlim=(0, 10), ylim=(1000, -120)); a.axis("off")
depth = np.linspace(0, 1000, 200)
a.imshow(np.linspace(0, 1, 200)[:, None], extent=(0, 10, 1000, 0), aspect="auto", cmap="Blues", vmin=-0.6, vmax=1.3, alpha=.8)
a.axhline(0, color=INK, lw=1)
a.text(0.2, -40, "sunlit layer: phytoplankton fix CO$_2$", fontsize=12, color=INK, va="center")
rng = np.random.default_rng(1)
for z0 in np.linspace(30, 950, 26):
    n_here = max(1, int(12 * (z0 / 100) ** -0.86))
    a.scatter(rng.uniform(5.2, 9.7, n_here), z0 + rng.uniform(-15, 15, n_here), s=rng.uniform(6, 60, n_here), color="#3B2A1A", alpha=.75, lw=0)
for z0, label in [(170, "aggregates and\nfecal pellets sink"), (470, "eaten and respired\non the way down"), (830, "a small fraction\nreaches the deep ocean")]:
    a.text(0.9, z0, label, fontsize=11.5, color=INK if z0 < 600 else "white", va="center")
a.add_patch(FancyArrowPatch((0.45, 60), (0.45, 970), arrowstyle="-|>", mutation_scale=20, color=INK if True else None, lw=1.2))
a.text(9.95, 30, "0 m", fontsize=10, color=INK, ha="right", va="center")
a.text(9.95, 975, "1000 m", fontsize=10, color="white", ha="right", va="center")
a.set_title("The biological carbon pump", fontsize=14, color=INK, loc="left")

b = ax[1]
med = bins.groupby("bin").agg(p=("pres", "mean"), F=("F", "median"))
z = np.linspace(100, 1000, 200)
b.plot(med["F"].iloc[0] * (z / med["p"].iloc[0]) ** -0.858, z, color=MUTE, lw=2, ls="--", label="Martin curve, F ∝ z$^{-0.86}$")
b.plot(med["F"], med["p"], "o", color=BLUE, ms=8, label="BGC-Argo, median per 100 dbar")
b.set(ylim=(1000, 100), xlabel="sinking POC flux (mmol C m$^{-2}$ d$^{-1}$)", ylabel="depth (dbar ≈ m)")
b.legend(frameon=False, fontsize=11, loc="lower right")
b.set_title("Flux decays with depth", fontsize=14, color=INK, loc="left")
fig.tight_layout()
fig.savefig(OUT + "fig1_sinking.png", dpi=220)

# 2. Product of random factors: F becomes right-skewed, ln F becomes normal
rng = np.random.default_rng(2)
ns = [1, 2, 5, 30]
fig, ax = plt.subplots(2, 4, figsize=(11, 5.6))
for j, n in enumerate(ns):
    f = np.prod(rng.uniform(0.2, 1.8, (200_000, n)), axis=1)
    top, bottom = ax[0, j], ax[1, j]
    top.hist(f, bins=120, range=(0, np.percentile(f, 99)), density=True, color=BLUE)
    top.set_title(f"{n} factor{'s' if n > 1 else ''}", fontsize=13, color=INK)
    lf = np.log(f)
    bottom.hist(lf, bins=120, density=True, color=BLUE)
    g = np.linspace(lf.min(), lf.max(), 300)
    bottom.plot(g, stats.norm.pdf(g, lf.mean(), lf.std()), color=ACCENT if j == 3 else MUTE, lw=2)
    top.set_yticks([]); bottom.set_yticks([])
    top.set_xlabel("F", fontsize=12); bottom.set_xlabel("ln F", fontsize=12)
ax[0, 0].set_ylabel("flux F", fontsize=13); ax[1, 0].set_ylabel("ln F, with a normal", fontsize=13)
fig.suptitle("F = product of n random factors, each uniform between 0.2 and 1.8", fontsize=13, color=INK, x=0.02, ha="left")
fig.tight_layout()
fig.savefig(OUT + "fig2_product.png", dpi=220)

# 3. Our data: F on a linear axis, ln F with a normal
fig, ax = plt.subplots(1, 2, figsize=(12, 3.9))
ax[0].hist(F, bins=200, range=(0, np.percentile(F, 99.5)), color=BLUE)
ax[0].set(xlabel="flux F (mmol C m$^{-2}$ d$^{-1}$)", ylabel="bins", title="Flux: right-skewed")
ax[0].axvline(np.median(F), color=INK, lw=1); ax[0].axvline(F.mean(), color=INK, lw=1, ls="--")
ax[0].text(np.median(F), ax[0].get_ylim()[1] * .97, f"median {np.median(F):.1f}  ", fontsize=11, color=INK, va="top", ha="right")
ax[0].text(F.mean(), ax[0].get_ylim()[1] * .87, f"  mean {F.mean():.1f}", fontsize=11, color=INK, va="top")
ax[1].hist(y, bins=200, range=(-1, 6), density=True, color=BLUE)
g = np.linspace(-1, 6, 400)
ax[1].plot(g, stats.norm.pdf(g, y.mean(), y.std()), color=ACCENT, lw=2, label="normal, same mean and SD")
ax[1].set(xlabel="ln F", ylabel="density", title="ln F: close to normal")
ax[1].legend(frameon=False, fontsize=11)
for a in ax: a.title.set_color(INK); a.title.set_fontsize(14); a.title.set_ha("left"); a.title.set_x(0)
fig.tight_layout()
fig.savefig(OUT + "fig3_data.png", dpi=220)
print("done")
