"""Slide 8: one flat shape sketch per likelihood (illustrative parameters), standard normal as a grey dashed reference."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

z = np.linspace(-5, 7, 600)
normal = stats.norm.pdf(z)
shapes = {
    "1_lognormal": normal,
    "2_skew_normal": stats.skewnorm.pdf(z, 4, loc=-1.1, scale=1.5),
    "3_student_t": stats.t.pdf(z, 2),
    "4_skew_t": stats.jf_skew_t.pdf(z, 4, 1.5, loc=-0.6),
    "5_two_lognormals": 0.35 * stats.norm.pdf(z, -0.9, 0.5) + 0.65 * stats.norm.pdf(z, 0.8, 1.1),
}
for name, p in shapes.items():
    fig, ax = plt.subplots(figsize=(2.3, 0.45))
    if name != "1_lognormal":
        ax.plot(z, normal, color="#9AA3AE", lw=1.2, ls="--")
    ax.fill_between(z, p, color="#2E5F9E", alpha=0.25, lw=0)
    ax.plot(z, p, color="#2E5F9E", lw=1.8)
    ax.set(xlim=(-5, 7), ylim=(0, max(p.max(), normal.max()) * 1.05))
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(f"presentation/slides_intro/fig_slide8_shape_{name}.png", dpi=300, facecolor="white")
    plt.close(fig)
# all five stacked, for a quick look
fig, axes = plt.subplots(5, 1, figsize=(2.3, 2.6))
for a, (name, p) in zip(axes, shapes.items()):
    if name != "1_lognormal": a.plot(z, normal, color="#9AA3AE", lw=1.2, ls="--")
    a.fill_between(z, p, color="#2E5F9E", alpha=0.25, lw=0); a.plot(z, p, color="#2E5F9E", lw=1.8); a.axis("off")
fig.tight_layout(); fig.savefig("presentation/slides_intro/fig_slide8_shapes_preview.png", dpi=200, facecolor="white")
