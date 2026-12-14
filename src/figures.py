# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""The figures that carry the argument.

    python src/figures.py

enrichment_map.png  global Fe and Mn enrichment, two panels
calibration.png     unit corrections by factor
fe_mn_crossplot.png Fe-Mn enrichment plane with marginal distributions
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import analysis
import figstyle
from figstyle import GOLD, GREY, INK, MUTED, RUST, TEAL, label_panel, save

FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)


def enrichment_map(frame: pd.DataFrame, wide: pd.DataFrame, ef: pd.DataFrame) -> None:
    joined = wide[["lat", "lon"]].join(ef)
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.6), sharex=True)
    panels = [("Fe", "Iron enrichment factor"), ("Mn", "Manganese enrichment factor")]
    for i, (ax, (element, label)) in enumerate(zip(axes, panels)):
        v = joined[["lon", "lat", element]].dropna()
        v = v[(v[element] > 0) & np.isfinite(v[element])]
        normal = v[v[element] < 3]
        enriched = v[v[element] >= 3]
        ax.scatter(normal.lon, normal.lat, s=2.5, c=GREY, alpha=0.55, linewidths=0,
                   label=f"EF < 3  (n = {len(normal):,})", rasterized=True, zorder=2)
        ax.scatter(enriched.lon, enriched.lat, s=9, c=RUST if element == "Fe" else TEAL,
                   alpha=0.85, linewidths=0, label=f"EF ≥ 3  (n = {len(enriched):,})",
                   rasterized=True, zorder=3)
        ax.set_ylabel("latitude")
        ax.set_ylim(-80, 86)
        ax.set_xlim(-180, 180)
        ax.set_xticks(np.arange(-180, 181, 60))
        ax.set_yticks(np.arange(-60, 61, 30))
        ax.set_aspect(1.0)
        ax.grid(True, color="#d9dde1", lw=0.35, alpha=0.7)
        ax.legend(loc="lower left", handletextpad=0.4, labelspacing=0.25, markerscale=2.2,
                  borderpad=0.3)
        ax.text(0.012, 0.96, label, transform=ax.transAxes, va="top", ha="left",
                fontsize=7.2, color=INK)
        label_panel(ax, "ab"[i], x=-0.075, y=1.01)
    axes[-1].set_xlabel("longitude")
    save(fig, FIG / "enrichment_map.png")
    print("figures/enrichment_map.png")


def calibration() -> None:
    cal = pd.read_csv(ROOT / "out" / "calibration_log.csv")
    counts = cal.action.value_counts()
    order = ["x0.001", "x0.01", "x0.1", "x10", "x100", "x1000"]
    counts = counts.reindex([o for o in order if o in counts.index])
    fig, ax = plt.subplots(figsize=(4.6, 2.8))
    y = np.arange(len(counts))
    ax.barh(y, counts.values, color=TEAL, edgecolor="white", linewidth=0.5, height=0.68, zorder=2)
    ax.set_yticks(y)
    ax.set_yticklabels(counts.index)
    ax.invert_yaxis()
    for yi, v in zip(y, counts.values):
        ax.text(v + 1.2, yi, f"{v}", va="center", fontsize=6.5, color=INK)
    ax.set_xlabel("species columns corrected")
    ax.text(0.98, 0.04, f"{len(cal):,} columns · {cal.doi.nunique()} datasets",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6.2, color=MUTED)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, counts.max() * 1.15)
    save(fig, FIG / "calibration.png")
    print("figures/calibration.png")


def femn_crossplot(frame: pd.DataFrame, wide: pd.DataFrame, ef: pd.DataFrame) -> None:
    pair = ef[["Fe", "Mn"]].dropna()
    pair = pair[(pair.Fe > 0.01) & (pair.Mn > 0.01)]
    both = pair[(pair.Fe >= 3) & (pair.Mn >= 3)]
    one = pair[(pair.Fe >= 3) ^ (pair.Mn >= 3)]
    neither = pair[(pair.Fe < 3) & (pair.Mn < 3)]

    fig = plt.figure(figsize=(6.4, 6.0))
    gs = GridSpec(4, 4, figure=fig, hspace=0.05, wspace=0.05)
    ax = fig.add_subplot(gs[1:4, 0:3])
    ax_top = fig.add_subplot(gs[0, 0:3], sharex=ax)
    ax_right = fig.add_subplot(gs[1:4, 3], sharey=ax)

    ax.scatter(neither.Fe, neither.Mn, s=7, c=GREY, alpha=0.65, linewidths=0,
               label=f"neither enriched (n = {len(neither):,})", rasterized=True, zorder=2)
    ax.scatter(one.Fe, one.Mn, s=10, c=GOLD, alpha=0.75, linewidths=0,
               label=f"one of the two (n = {len(one):,})", rasterized=True, zorder=3)
    ax.scatter(both.Fe, both.Mn, s=15, c=RUST, alpha=0.9, linewidths=0,
               label=f"both enriched (n = {len(both):,})", rasterized=True, zorder=4)
    ax.axvline(3, color=INK, ls=(0, (3, 2)), lw=0.7, zorder=5)
    ax.axhline(3, color=INK, ls=(0, (3, 2)), lw=0.7, zorder=5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("iron enrichment factor  (Fe/Al relative to UCC)")
    ax.set_ylabel("manganese enrichment factor  (Mn/Al relative to UCC)")
    ax.legend(loc="lower right", handletextpad=0.4, labelspacing=0.3, markerscale=1.5,
              borderpad=0.35, frameon=True, facecolor="white", framealpha=0.9, edgecolor="none")
    ax.text(3.3, 0.02, "EF = 3", transform=ax.get_xaxis_transform(), fontsize=6.2,
            color=INK, va="bottom")
    ax.text(0.012, 3.3, "EF = 3", transform=ax.get_yaxis_transform(), fontsize=6.2,
            color=INK, ha="left", va="bottom", rotation=90)

    bins = np.logspace(np.log10(0.02), np.log10(500), 62)
    ax_top.hist(neither.Fe, bins=bins, color=GREY, alpha=0.9, lw=0)
    ax_top.hist(one.Fe, bins=bins, color=GOLD, alpha=0.9, lw=0)
    ax_top.hist(both.Fe, bins=bins, color=RUST, alpha=0.95, lw=0)
    ax_top.set_xscale("log")
    ax_top.axvline(3, color=INK, ls=(0, (3, 2)), lw=0.7)
    ax_top.set_yticks([])
    ax_top.set_ylabel("count")
    ax_top.tick_params(labelbottom=False, left=False, right=False)
    for s in ("top", "right", "left"):
        ax_top.spines[s].set_visible(False)

    ax_right.hist(neither.Mn, bins=bins, orientation="horizontal", color=GREY, alpha=0.9, lw=0)
    ax_right.hist(one.Mn, bins=bins, orientation="horizontal", color=GOLD, alpha=0.9, lw=0)
    ax_right.hist(both.Mn, bins=bins, orientation="horizontal", color=RUST, alpha=0.95, lw=0)
    ax_right.set_yscale("log")
    ax_right.axhline(3, color=INK, ls=(0, (3, 2)), lw=0.7)
    ax_right.set_xticks([])
    ax_right.tick_params(labelleft=False, bottom=False, top=False)
    for s in ("top", "right", "bottom"):
        ax_right.spines[s].set_visible(False)

    save(fig, FIG / "fe_mn_crossplot.png")
    print("figures/fe_mn_crossplot.png")
    if len(both):
        ratio = float((both.Mn / both.Fe).median())
        print(f"  both enriched: {len(both):,}  EF_Mn/EF_Fe median {ratio:.1f}")


def main() -> None:
    frame = pd.read_parquet(ROOT / "data" / "sediment_long.parquet")
    wide = analysis.wide(frame)
    ef = analysis.enrichment(wide)
    enrichment_map(frame, wide, ef)
    calibration()
    femn_crossplot(frame, wide, ef)


if __name__ == "__main__":
    main()
