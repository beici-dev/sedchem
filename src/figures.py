# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""The two figures that carry the argument.

    python src/figures.py

Figure 1: where the enriched samples are.
Figure 2: what the calibration changed, and how much of the archive needed it.
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import analysis

FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)


def main() -> None:
    frame = pd.read_parquet(ROOT / "data" / "sediment_long.parquet")
    wide = analysis.wide(frame)
    ef = analysis.enrichment(wide)
    joined = wide[["lat", "lon"]].join(ef)

    fig, axes = plt.subplots(2, 1, figsize=(11, 8.5), sharex=True)

    panels = [("Fe", "Iron enrichment factor", 12.0),
              ("Mn", "Manganese enrichment factor", 12.0)]

    for ax, (element, label, cap) in zip(axes, panels):
        v = joined[["lon", "lat", element]].dropna()
        if v.empty:
            continue
        v = v[(v[element] > 0) & np.isfinite(v[element])]
        enriched = v[v[element] >= 3]
        normal = v[v[element] < 3]
        ax.scatter(normal.lon, normal.lat, s=4, c="#9aa5b1", alpha=0.45, linewidths=0,
                   label=f"EF < 3  (n = {len(normal):,})")
        ax.scatter(enriched.lon, enriched.lat, s=16, c="#9b2226", alpha=0.85, linewidths=0,
                   label=f"EF >= 3  (n = {len(enriched):,})")
        ax.set_ylabel("latitude")
        ax.set_title(f"{label}: median {v[element].median():.2f}, "
                     f"p95 {v[element].quantile(0.95):.1f}, "
                     f"{(v[element] >= 3).mean()*100:.0f}% of samples above 3", fontsize=10)
        ax.set_ylim(-80, 85)
        ax.grid(alpha=0.25)
        ax.legend(loc="lower left", fontsize=8, framealpha=0.9, markerscale=2)

    axes[-1].set_xlabel("longitude")
    fig.suptitle("Where the enriched samples are\n"
                 f"{len(wide):,} samples harmonised from {frame.doi.nunique()} PANGAEA datasets", fontsize=12.5)
    fig.tight_layout()
    fig.savefig(FIG / "enrichment_map.png", dpi=170, bbox_inches="tight", facecolor="white")
    print("figures/enrichment_map.png")

    cal_path = ROOT / "out" / "calibration_log.csv"
    if cal_path.exists():
        cal = pd.read_csv(cal_path)
        fig2, ax = plt.subplots(figsize=(7.4, 3.6))
        counts = cal.action.value_counts()
        order = ["x0.001", "x0.01", "x0.1", "x10", "x100", "x1000"]
        counts = counts.reindex([o for o in order if o in counts.index])
        bars = ax.barh(range(len(counts)), counts.values, color="#0a9396")
        ax.set_yticks(range(len(counts)))
        ax.set_yticklabels(counts.index)
        ax.invert_yaxis()
        ax.set_xlabel("species columns corrected")
        ax.set_title(f"Unit corrections applied during harmonisation\n"
                     f"{len(cal):,} columns across {cal.doi.nunique()} datasets",
                     fontsize=11)
        for b, v in zip(bars, counts.values):
            ax.text(v + 1, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=9)
        ax.grid(axis="x", alpha=0.3)
        fig2.tight_layout()
        fig2.savefig(FIG / "calibration.png", dpi=170, bbox_inches="tight", facecolor="white")
        print("figures/calibration.png")




def femn_crossplot() -> None:
    """Fe against Mn enrichment: the classical hydrothermal discrimination, at global scale."""
    frame = pd.read_parquet(ROOT / "data" / "sediment_long.parquet")
    wide = analysis.wide(frame)
    ef = analysis.enrichment(wide)
    n_datasets = frame.doi.nunique()
    pair = ef[["Fe", "Mn"]].dropna()
    pair = pair[(pair.Fe > 0.01) & (pair.Mn > 0.01)]
    if pair.empty:
        print("no samples with both Fe and Mn")
        return

    both = pair[(pair.Fe >= 3) & (pair.Mn >= 3)]
    one = pair[(pair.Fe >= 3) ^ (pair.Mn >= 3)]
    neither = pair[(pair.Fe < 3) & (pair.Mn < 3)]

    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    ax.scatter(neither.Fe, neither.Mn, s=9, c="#9aa5b1", alpha=0.5, linewidths=0,
               label=f"neither enriched (n = {len(neither):,})")
    ax.scatter(one.Fe, one.Mn, s=16, c="#ee9b00", alpha=0.7, linewidths=0,
               label=f"one of the two (n = {len(one):,})")
    ax.scatter(both.Fe, both.Mn, s=26, c="#9b2226", alpha=0.85, linewidths=0,
               label=f"both enriched (n = {len(both):,})")

    ax.axvline(3, color="#333", ls="--", lw=1)
    ax.axhline(3, color="#333", ls="--", lw=1)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("iron enrichment factor  (Fe/Al relative to crust)")
    ax.set_ylabel("manganese enrichment factor  (Mn/Al relative to crust)")
    ax.set_title("Metalliferous sediment is a separate population, not a tail\n"
                 f"{len(pair):,} samples with both iron and manganese, from {n_datasets} PANGAEA datasets", fontsize=11)
    ax.legend(loc="lower right", fontsize=8.5, framealpha=0.92, markerscale=1.6)
    ax.grid(alpha=0.25, which="both")
    fig.tight_layout()
    fig.savefig(FIG / "fe_mn_crossplot.png", dpi=170, bbox_inches="tight", facecolor="white")
    print("figures/fe_mn_crossplot.png")

    # what fraction of the both-enriched group is Mn-dominant
    if len(both):
        ratio = (both.Mn / both.Fe)
        print(f"  both enriched: {len(both):,}  Mn/Fe median {ratio.median():.1f}")


if __name__ == "__main__":
    main()
    femn_crossplot()
