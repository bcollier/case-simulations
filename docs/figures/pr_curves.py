"""Illustrative precision-recall curves for the Fog Line detector (not real data)."""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def curve(q):
    # precision as a function of recall; q in (0,1] = detector quality
    r = np.linspace(0.30, 0.995, 200)
    p = 1 - (1 - q) * 0.15 - (r ** (2 + 10 * q)) * (1 - 0.35 * q) * 0.9
    return r, np.clip(p, 0.05, 1)

stacks = {"Vision (cameras)": ("#3570c8", 0.80, 0.35),
          "Hybrid (+radar)": ("#8a5cc9", 0.84, 0.62),
          "Fusion (+lidar)": ("#2a9466", 0.88, 0.80)}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, (title, idx) in zip(axes, [("Clear day", 1), ("Fog at night", 2)]):
    for name, (c, qc, qf) in stacks.items():
        r, p = curve(qc if idx == 1 else qf)
        ax.plot(r, p, color=c, lw=3, label=name)
    ax.set_title(title, fontsize=15, fontweight="bold", loc="left")
    ax.set_xlabel("Recall: share of real pedestrians the car brakes for", fontsize=11)
    ax.set_xlim(0.3, 1.0); ax.set_ylim(0, 1.02); ax.grid(alpha=.25)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
axes[0].set_ylabel("Precision: share of hard brakes\nthat were for a real hazard", fontsize=11)
# operating points on the fog panel, vision curve
r, p = curve(0.35)
for rv, lab, xy in [(0.70, "High threshold: few phantom\nbrakes, misses pedestrians", (0.33, 0.55)), (0.93, "Low threshold: catches pedestrians,\nbut brakes for shadows", (0.40, 0.16))]:
    i = np.argmin(abs(r - rv)); axes[1].scatter([r[i]], [p[i]], s=90, color="#f0a530", zorder=5, edgecolor="#2a1b00")
    axes[1].annotate(lab, (r[i], p[i]), xytext=xy, fontsize=10, arrowprops=dict(arrowstyle="->", color="#677385"))
axes[0].legend(frameon=False, fontsize=11, loc="lower left")
fig.suptitle("Threshold = moving along the curve (judgment).  Sensors + data = raising the curve (investment).", fontsize=13, x=0.01, ha="left", color="#18212e")
fig.text(0.99, 0.005, "Illustrative curves, not real data", ha="right", fontsize=9, color="#677385")
fig.tight_layout(rect=(0, 0.02, 1, 0.94))
fig.savefig(__file__.replace("figures/pr_curves.py", "img/pr-curves.png"), dpi=170)
