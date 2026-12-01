"""Figures for VALIDATION.md (called by validate.py)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
INK, MUTED, LINE, BG = "#18212e", "#677385", "#d9dee5", "#ffffff"
NIGHT, AMBER, FOG = "#0e1a2b", "#f0a530", "#eef1f4"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
GOOD, BAD = "#2a9466", "#d2493f"
NICE = {"RW": "Road Warriors", "SB": "Solo Business", "GIG": "Gig Drivers",
        "CAMPUS": "Campus Starters", "SNOW": "Snowbirds", "HH": "Household Anchors",
        "CITY": "City Socials", "BONUS": "Bonus Hunters", "ev_new_parent": "New Parent",
        "ev_new_homeowner": "New Homeowner", "ev_fading": "Fading Wallet",
        "ev_caregiver": "Caregivers"}
ORDER = ["RW", "SB", "GIG", "CAMPUS", "HH", "CITY", "SNOW", "BONUS", "ev_new_parent",
         "ev_new_homeowner", "ev_fading", "ev_caregiver"]
ADV_TARGET = {"SNOW": .75, "BONUS": .75, "GIG": .7, "CAMPUS": .7, "ev_new_homeowner": .6,
              "ev_new_parent": .6, "ev_caregiver": .5, "ev_fading": .5, "RW": .7, "SB": .7,
              "HH": .7, "CITY": .7}


def _style(ax, grid="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=10)
    if grid:
        ax.grid(axis=grid, color=LINE, lw=.6)
        ax.set_axisbelow(True)


def _title(fig, t, sub):
    fig.text(.02, .97, t, fontsize=15, weight="bold", color=INK, va="top")
    fig.text(.02, .905, sub, fontsize=10.5, color=MUTED, va="top")


def fig_naive(res, a, lab):
    fig = plt.figure(figsize=(11, 4.8), facecolor=BG)
    _title(fig, "1. The naive approach still finds the boring tiers",
           "Source A only: total spend + transaction count, scaled, k-means k=3")
    ax = fig.add_axes([.07, .12, .44, .68])
    amt = a["total_trans_amt_12m"].values
    ct = a["total_trans_ct_12m"].values
    order = np.argsort([amt[lab == k].mean() for k in range(3)])
    names = ["Low", "Everyday", "Premium"]
    rng = np.random.default_rng(0)
    idx = rng.choice(len(a), 4000, replace=False)
    for r, k in enumerate(order):
        m = idx[lab[idx] == k]
        tier = res["naive"]["tiers"][names[r]]
        ax.scatter(amt[m] / 1000, ct[m], s=7, alpha=.55, color=SERIES[r], lw=0,
                   label=f"{names[r]}  {tier['share']:.0%}  (attrition {tier['attr']:.0%})")
    ax.set_xlabel("Total spend 2026 ($K)", color=MUTED)
    ax.set_ylabel("Transactions 2026", color=MUTED)
    ax.set_xlim(0, np.percentile(amt, 99.7) / 1000)
    ax.set_ylim(0, np.percentile(ct, 99.7))
    ax.legend(frameon=False, fontsize=9.5, loc="upper left", markerscale=2.5)
    _style(ax, "both")
    ax2 = fig.add_axes([.58, .2, .38, .5])
    comp = res["naive"]["premium_composition"]
    keys = ["Road Warriors", "Solo Business", "Bonus Hunters", "New Homeowner", "Other"]
    cols = [SERIES[0], SERIES[2], BAD, SERIES[3], "#b8c0cc"]
    left = 0
    for k, c in zip(keys, cols):
        v = comp.get(k, 0)
        ax2.barh(0, v, left=left, color=c, height=.5, edgecolor=BG, lw=2)
        if v > .06:
            ax2.text(left + v / 2, 0, f"{v:.0%}", ha="center", va="center", color="white",
                     fontsize=10, weight="bold")
        ax2.text(left + v / 2, -.42 if keys.index(k) % 2 == 0 else .42, k, ha="center",
                 va="center", fontsize=9, color=INK)
        left += v
    ax2.set_xlim(0, 1)
    ax2.set_ylim(-.7, .7)
    ax2.axis("off")
    ax2.set_title("What is inside 'Premium Power Spenders'", fontsize=11.5, color=INK,
                  loc="left")
    fig.text(.58, .14, "Bonus Hunters lose ~$650 each in year 1, yet sit in the 'best' tier.",
             fontsize=9.5, color=BAD)
    fig.savefig(os.path.join(FIG, "fig1_naive_tiers.png"), dpi=150)
    plt.close(fig)


def fig_ladder(res):
    fig = plt.figure(figsize=(10, 4.6), facecolor=BG)
    _title(fig, "2. Difficulty ladder: match to the true lifestyle segments (ARI vs Layer 1)",
           "Bars = measured. Shaded band = SPEC target. Advanced = named segments after HDBSCAN + GMM")
    ax = fig.add_axes([.07, .12, .9, .68])
    lv = ["Naive\n(A: amount + count, k=3)", "Naive+\n(A: credit columns, k=5)",
          "Intermediate\n(A+B: annual shares, k-means 8)", "Advanced\n(A+B+C, monthly, multi-method)"]
    vals = [res["naive"]["ari_l1"], res["naive_plus"]["ari_l1"], res["intermediate"]["ari_l1"],
            res["advanced"]["ari_l1"]]
    bands = [(0, .05), (0, .10), (.45, .60), (.70, 1.0)]
    for i, (v, b) in enumerate(zip(vals, bands)):
        ax.add_patch(plt.Rectangle((i - .38, b[0]), .76, b[1] - b[0], color=AMBER, alpha=.18,
                                   lw=0))
        ok = b[0] - .02 <= v <= b[1] + .02
        ax.bar(i, v, width=.5, color=NIGHT if ok else BAD)
        ax.text(i, v + .02, f"{v:.2f}", ha="center", color=INK, fontsize=11, weight="bold")
    ax.set_xticks(range(4), lv, fontsize=9.5)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Adjusted Rand index", color=MUTED)
    _style(ax)
    fig.savefig(os.path.join(FIG, "fig2_ladder.png"), dpi=150)
    plt.close(fig)


def fig_recall(res):
    fig = plt.figure(figsize=(10, 5.4), facecolor=BG)
    _title(fig, "3. Which hidden segments each approach recovers",
           "Recall of the best cluster with precision >= 0.5. Tick = SPEC target for the advanced approach")
    ax = fig.add_axes([.2, .1, .76, .7])
    y = np.arange(len(ORDER))[::-1]
    for yy, s in zip(y, ORDER):
        n = res["naive"]["segments"][s]["recall"]
        i = res["intermediate"]["segments"][s]["recall"]
        a = res["advanced"]["segments"][s]["recall"]
        ax.plot([0, 1], [yy, yy], color=LINE, lw=.8, zorder=0)
        ax.plot([min(n, i, a), max(n, i, a)], [yy, yy], color="#b8c0cc", lw=2, zorder=1)
        ax.scatter(n, yy, s=55, color="#b8c0cc", zorder=2, label="Naive" if yy == y[0] else None)
        ax.scatter(i, yy, s=55, color=SERIES[0], zorder=3,
                   label="Intermediate" if yy == y[0] else None)
        ax.scatter(a, yy, s=80, color=AMBER, edgecolor=NIGHT, zorder=4,
                   label="Advanced" if yy == y[0] else None)
        ax.plot([ADV_TARGET[s]] * 2, [yy - .3, yy + .3], color=NIGHT, lw=2)
    ax.set_yticks(y, [NICE[s] for s in ORDER], fontsize=10)
    ax.axhline(y[5] - .5, color=LINE, lw=1)
    ax.axhline(y[7] - .5, color=LINE, lw=1)
    ax.set_xlim(-.02, 1.02)
    ax.set_xlabel("Segment recall", color=MUTED)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(-.02, 1.01), ncol=3, fontsize=10)
    _style(ax, "x")
    fig.savefig(os.path.join(FIG, "fig3_segment_recall.png"), dpi=150)
    plt.close(fig)


def fig_methods(res):
    mw = res["method_wins"]
    fig = plt.figure(figsize=(10.5, 4.8), facecolor=BG)
    _title(fig, "4. Does each method win on the segment the SPEC says it should?",
           "Same advanced data. Green = the named method beats k-means by the SPEC margin")
    ax = fig.add_axes([.07, .14, .9, .6])
    tests = [("Snowbirds\nHDBSCAN vs k-means", mw["density_SNOW"]["hdbscan"],
              mw["density_SNOW"]["kmeans8_all_features"], mw["density_SNOW"]["pass"], "recall"),
             ("Bonus Hunters\nHDBSCAN vs k-means", mw["density_BONUS"]["hdbscan"],
              mw["density_BONUS"]["kmeans8_all_features"], mw["density_BONUS"]["pass"], "recall"),
             ("Gig Drivers\nGMM vs k-means", mw["gmm_GIG"]["gmm_full_f1"],
              mw["gmm_GIG"]["kmeans_f1"], mw["gmm_GIG"]["pass"], "F1"),
             ("Campus Starters\nGMM vs k-means", mw["gmm_CAMPUS"]["gmm_full_f1"],
              mw["gmm_CAMPUS"]["kmeans_f1"], mw["gmm_CAMPUS"]["pass"], "F1"),
             ("Caregivers\nWard vs k-means", mw["ward_caregivers"]["ward_f1"],
              mw["ward_caregivers"]["kmeans_k_le_8_best_f1"], mw["ward_caregivers"]["pass"], "F1")]
    for i, (name, m, k, ok, metric) in enumerate(tests):
        ax.bar(i - .17, m, .32, color=GOOD if ok else BAD)
        ax.bar(i + .17, k, .32, color="#b8c0cc")
        ax.text(i - .17, m + .02, f"{m:.2f}", ha="center", fontsize=9.5, color=INK)
        ax.text(i + .17, k + .02, f"{k:.2f}", ha="center", fontsize=9.5, color=MUTED)
        ax.text(i, -.2, metric, ha="center", fontsize=8.5, color=MUTED,
                transform=ax.get_xaxis_transform())
    ax.set_xticks(range(len(tests)), [t[0] for t in tests], fontsize=9.5)
    ax.set_ylim(0, 1.05)
    ax.bar(0, 0, color=GOOD, label="named method (passes)")
    ax.bar(0, 0, color=BAD, label="named method (fails)")
    ax.bar(0, 0, color="#b8c0cc", label="k-means")
    ax.legend(frameon=False, ncol=3, fontsize=9.5, loc="lower left", bbox_to_anchor=(0, 1.02))
    _style(ax)
    fig.savefig(os.path.join(FIG, "fig4_method_wins.png"), dpi=150)
    plt.close(fig)


def fig_leakage(res):
    sc = res["leakage"]["single_column"]
    fig = plt.figure(figsize=(10, 5.4), facecolor=BG)
    _title(fig, "5. Leakage check: one raw column vs the advanced pipeline",
           "Best one-threshold F1 from any single raw column, vs the advanced pipeline's F1")
    ax = fig.add_axes([.2, .1, .76, .7])
    y = np.arange(len(ORDER))[::-1]
    for yy, s in zip(y, ORDER):
        one = sc[s]["best_f1"]
        adv = res["advanced"]["segments"][s]["f1"]
        hidden = s not in ("RW", "SB", "GIG", "CAMPUS", "HH", "CITY")
        ax.plot([one, adv], [yy, yy], color=LINE, lw=3, zorder=1)
        ax.scatter(one, yy, s=60, color=BAD if (hidden and one >= .75) else MUTED, zorder=2,
                   label="best single column" if yy == y[0] else None)
        ax.scatter(adv, yy, s=80, color=AMBER, edgecolor=NIGHT, zorder=3,
                   label="advanced pipeline" if yy == y[0] else None)
    ax.axvline(.75, color=BAD, lw=1, ls="--")
    ax.text(.745, y[0] + .55, "gate for hidden segments (< 0.75)", fontsize=8.5, color=BAD,
            ha="right")
    ax.axhline(y[5] - .5, color=LINE, lw=1)
    ax.set_yticks(y, [NICE[s] for s in ORDER], fontsize=10)
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("F1", color=MUTED)
    ax.set_ylim(y[-1] - .6, y[0] + 1)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(-.02, 1.01), ncol=2, fontsize=10)
    _style(ax, "x")
    fig.savefig(os.path.join(FIG, "fig5_leakage.png"), dpi=150)
    plt.close(fig)


def make_all(res, f, a, key, lab, adv, elbow, sil):
    os.makedirs(FIG, exist_ok=True)
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    fig_naive(res, a, lab)
    fig_ladder(res)
    fig_recall(res)
    fig_methods(res)
    fig_leakage(res)
