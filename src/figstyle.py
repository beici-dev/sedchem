# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Shared journal style for sedchem figures (SciencePlots + Crameri palettes)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scienceplots  # noqa: F401
import cmcrameri.cm as cmc  # noqa: F401

plt.style.use(["science", "no-latex"])
plt.rcParams.update({
    "figure.dpi": 120,
    "savefig.dpi": 400,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.linewidth": 0.6,
    "axes.edgecolor": "#1F2937",
    "axes.titlesize": 0,
    "axes.labelsize": 8,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "axes.grid": True,
    "grid.color": "#E3E8ED",
    "grid.linewidth": 0.35,
    "grid.alpha": 0.7,
    "legend.frameon": False,
    "legend.fontsize": 6.6,
    "xtick.direction": "out",
    "ytick.direction": "out",
})

SEQ = cmc.batlow
TEAL = "#0F4D92"
RUST = "#973F4E"
GOLD = "#A26E12"
GREY = "#C3CCD5"
INK = "#1F2937"
MUTED = "#6B7785"


def label_panel(ax, text, x=-0.10, y=1.03):
    ax.text(x, y, text, transform=ax.transAxes, fontsize=9, fontweight="bold",
            ha="left", va="bottom", color=INK)


def save(fig, path):
    fig.savefig(str(path))
    plt.close(fig)
    return path
