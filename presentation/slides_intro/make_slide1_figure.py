"""Slide 1 figure: from production to sinking particles, and what flux means."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle

INK, MUTE, PAPER = "#0E1A2B", "#6B7A8F", "#FAFAF7"
GREEN, DETRITUS, PELLET, ZOO = "#3E8E41", "#7A5C3A", "#3B2A1A", "#C77D3A"
rng = np.random.default_rng(3)
fig, ax = plt.subplots(figsize=(9.5, 6.2))
fig.patch.set_facecolor(PAPER)
ax.set(xlim=(0, 10), ylim=(10, 0)); ax.axis("off")
ax.imshow(np.linspace(0, 1, 300)[:, None], extent=(0, 10, 10, 0.6), aspect="auto", cmap="Blues", vmin=-0.5, vmax=1.4, alpha=.85)
ax.plot([0, 10], [0.6, 0.6], color=INK, lw=1)
for x in np.linspace(3.5, 9.5, 5):
    ax.plot([x, x + 0.25], [0.15, 0.45], color="#E8B53A", lw=2)
ax.text(0.15, 0.3, "sunlight, CO$_2$", fontsize=16, color=INK, va="center")


def label(y, n, head, text):
    ax.text(0.15, y, f"{n}", fontsize=26, color=INK, va="center", fontweight="bold")
    ax.text(0.75, y - 0.02, head, fontsize=20, color=INK, va="bottom", fontweight="bold")
    ax.text(0.75, y + 0.12, text, fontsize=16.5, color=INK, va="top", linespacing=1.3)


# 1 production: phytoplankton cells
label(1.6, "1", "Production", "phytoplankton fix CO$_2$\ninto organic carbon")
ax.scatter(rng.uniform(5.0, 9.8, 140), rng.uniform(0.9, 2.4, 140), s=rng.uniform(4, 16, 140), color=GREEN, alpha=.9, lw=0)

# 2 particle formation: aggregation and fecal pellets
label(3.9, "2", "Particle formation", "cells stick into marine snow;\nzooplankton make fecal pellets")
for cx, cy in [(5.8, 3.7), (7.6, 4.2)]:
    pts = rng.normal(0, 0.18, (40, 2))
    ax.scatter(cx + pts[:, 0], cy + pts[:, 1] * 0.8, s=10, color=GREEN, alpha=.8, lw=0)
    ax.add_patch(Ellipse((cx, cy), 0.75, 0.6, color=DETRITUS, alpha=.35, lw=0))
ax.add_patch(Ellipse((9.0, 3.4), 0.55, 0.26, color=ZOO, alpha=.95))
ax.plot([9.25, 9.5], [3.35, 3.2], color=ZOO, lw=1.5); ax.plot([9.25, 9.5], [3.45, 3.6], color=ZOO, lw=1.5)
for k in range(3):
    ax.add_patch(Ellipse((8.6 - 0.05 * k, 3.75 + 0.3 * k), 0.12, 0.22, color=PELLET))

# 3 sinking through a surface at depth z
label(6.6, "3", "Sinking", "most are eaten or respired\non the way down")
zline = 8.2
for x, y0, s, w in [(5.6, 5.4, 140, 0.9), (6.5, 6.0, 60, 0.6), (7.4, 5.6, 200, 1.2), (8.3, 6.3, 40, 0.5), (9.2, 5.8, 90, 0.8), (6.0, 7.3, 50, 0.6), (8.8, 7.5, 120, 1.0)]:
    ax.scatter([x], [y0], s=s, color=DETRITUS if s > 70 else PELLET, alpha=.9, lw=0)
    ax.add_patch(FancyArrowPatch((x, y0 + 0.25), (x, y0 + 0.25 + w), arrowstyle="-|>", mutation_scale=12, color="white", lw=1.3))
ax.add_patch(Rectangle((5.0, zline - 0.05), 4.8, 0.1, color="white", alpha=.9))
ax.text(5.0, zline + 0.45, "1 m$^2$ at depth z", fontsize=17, color="white", va="center")
ax.text(5.0, zline + 0.95, "flux = carbon crossing it per day", fontsize=17, color="white", va="center", fontweight="bold")
ax.annotate("", xy=(9.95, 9.6), xytext=(9.95, 1.0), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.2))
ax.text(9.85, 1.05, "depth", fontsize=15, color=INK, ha="right", va="top")
fig.tight_layout(pad=0.2)
fig.savefig("presentation/slides_intro/fig_slide1_process.png", dpi=220, facecolor=PAPER)
