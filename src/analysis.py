# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Compositional analysis of the harmonised sediment table.

The questions are the ones a geochemist would actually ask of a global sediment compilation:

  * which elements move together, and does the structure survive normalising to Al;
  * which samples are enriched above detrital background, and in what;
  * can the enrichment be recognised from a handful of elements, without the full suite.

Enrichment factors are computed against a reference composition rather than against the sample
mean, because the sample mean of a global compilation is a mixture of every depositional
environment and is not a background.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Upper continental crust, Taylor & McLennan (1985), ppm. A conventional detrital reference.
UCC_PPM = {
    "Al": 80400, "Ti": 4100, "Fe": 35000, "Mn": 600, "Mg": 13500, "Ca": 29500,
    "Na": 28900, "K": 28600, "P": 700, "Ba": 550, "Sr": 350, "Rb": 112,
    "Zr": 190, "Y": 22, "Nb": 12, "Cr": 35, "Ni": 20, "Co": 10, "Cu": 25,
    "Zn": 71, "Pb": 20, "U": 2.8, "Th": 10.7, "V": 60, "Sc": 11, "Li": 20,
}

# Elements used for the enrichment calculation. Al is the normaliser, not a target.
NORMALISER = "Al"


def wide(frame: pd.DataFrame) -> pd.DataFrame:
    """One row per sample (dataset + depth), one column per species."""
    if frame.empty:
        return frame
    key = frame["doi"].astype(str) + "|" + frame["depth_m"].round(3).astype(str)
    out = frame.assign(sample=key).pivot_table(
        index="sample", columns="species", values="value", aggfunc="mean")
    meta = frame.assign(sample=key).groupby("sample")[["doi", "lat", "lon", "depth_m"]].first()
    return meta.join(out)


def enrichment(wide_frame: pd.DataFrame, elements=None) -> pd.DataFrame:
    """Enrichment factor relative to Al and to upper continental crust.

    EF = (X/Al)_sample / (X/Al)_UCC. Values near 1 are detrital; above about 3 suggests an
    additional source, which in marine sediment usually means hydrothermal, authigenic or
    anthropogenic input.
    """
    if NORMALISER not in wide_frame:
        return pd.DataFrame(index=wide_frame.index)
    al = wide_frame[NORMALISER]
    targets = elements or [e for e in UCC_PPM if e in wide_frame and e != NORMALISER]
    out = pd.DataFrame(index=wide_frame.index)
    for e in targets:
        if e not in UCC_PPM or UCC_PPM[e] <= 0:
            continue
        out[e] = (wide_frame[e] / al) / (UCC_PPM[e] / UCC_PPM[NORMALISER])
    return out


def coverage(wide_frame: pd.DataFrame, min_elements: int = 4) -> pd.DataFrame:
    """Samples with enough elements measured to say anything about them."""
    element_cols = [c for c in wide_frame.columns if c in UCC_PPM or c in ("SiO2", "TiO2")]
    have = wide_frame[element_cols].notna().sum(axis=1)
    return wide_frame[have >= min_elements]
