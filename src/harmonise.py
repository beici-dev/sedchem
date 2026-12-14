# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Turn many heterogeneous PANGAEA datasets into one long-format table.

Every dataset has its own column set, its own units and its own idea of what to call manganese.
This module maps the columns onto a fixed vocabulary so that rows from different cruises and
different decades can sit in the same table.

The output is long format - one row per (sample, species, value) - because the overlap between
datasets is sparse and widening would produce a mostly empty matrix.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

# Species vocabulary. Left side is what PANGAEA headers tend to say; right side is what we store.
# Oxides are kept as oxides: converting them to element equivalents would silently change what a
# published number means, and the ratio-based analyses below work either way.
ELEMENTS = {
    "Al": "Al", "Ba": "Ba", "Be": "Be", "Bi": "Bi", "Br": "Br", "Ca": "Ca", "Cd": "Cd",
    "Ce": "Ce", "Cl": "Cl", "Co": "Co", "Cr": "Cr", "Cs": "Cs", "Cu": "Cu", "Dy": "Dy",
    "Er": "Er", "Eu": "Eu", "F": "F", "Fe": "Fe", "Ga": "Ga", "Gd": "Gd", "Hf": "Hf",
    "Ho": "Ho", "I": "I", "K": "K", "La": "La", "Li": "Li", "Lu": "Lu", "Mg": "Mg",
    "Mn": "Mn", "Mo": "Mo", "Na": "Na", "Nb": "Nb", "Nd": "Nd", "Ni": "Ni", "P": "P",
    "Pb": "Pb", "Pr": "Pr", "Rb": "Rb", "S": "S", "Sb": "Sb", "Sc": "Sc", "Si": "Si",
    "Sm": "Sm", "Sn": "Sn", "Sr": "Sr", "Ta": "Ta", "Tb": "Tb", "Th": "Th", "Ti": "Ti",
    "Tl": "Tl", "Tm": "Tm", "U": "U", "V": "V", "W": "W", "Y": "Y", "Yb": "Yb",
    "Zn": "Zn", "Zr": "Zr",
}
OXIDES = {
    "SiO2": "SiO2", "TiO2": "TiO2", "Al2O3": "Al2O3", "Fe2O3": "Fe2O3", "FeO": "FeO",
    "MnO": "MnO", "MgO": "MgO", "CaO": "CaO", "Na2O": "Na2O", "K2O": "K2O",
    "P2O5": "P2O5", "LOI": "LOI",
}
OTHER = {
    "TOC": "TOC", "Corg": "TOC", "CaCO3": "CaCO3", "Ccarb": "Ccarb",
    "opal": "opal", "Opal": "opal", "BSi": "opal",
}
SPECIES = {}
for _d in (ELEMENTS, OXIDES, OTHER):
    SPECIES.update({k.lower(): v for k, v in _d.items()})

# Canonical unit per species family, and the factors to get there.
# Elements are stored in ppm (mg/kg); oxides and the rest in wt%.
UNIT_FACTORS = {
    "ppm": 1.0, "mg/kg": 1.0, "ug/g": 1.0, "µg/g": 1.0, "mug/g": 1.0,
    "ppb": 0.001, "ug/kg": 0.001,
    "wt%": 10000.0, "%": 10000.0, "percent": 10000.0, "g/100g": 10000.0,
    "g/kg": 1000.0, "mg/g": 1000.0,
}

# Pore water and bottom water are dissolved chemistry, not sediment composition. PANGAEA holds
# a great deal of it under the same search terms, and mixing it in would be a category error.
SOLUTION_UNITS = ("mmol/l", "mol/l", "umol/l", "µmol/l", "meq/l", "mmol(eq)/l", "mg/l", "ug/l")

DEPTH_KEYS = ("depth sed", "depth, sediment", "depth mbsf", "mbsf", "depth", "depth top")
LAT_KEYS = ("latitude",)
LON_KEYS = ("longitude",)


def canonical_unit(unit: str) -> str:
    u = (unit or "").strip().lower().replace(" ", "")
    if u in UNIT_FACTORS:
        return "ppm" if UNIT_FACTORS[u] < 100 else "wt%"
    return ""


def to_ppm_factor(unit: str) -> float | None:
    u = (unit or "").strip().lower().replace(" ", "")
    return UNIT_FACTORS.get(u)


def clean_number(x) -> float:
    """PANGAEA marks detection limits as <0.01 and gaps as empty. Keep the limit as a value."""
    if x is None:
        return np.nan
    s = str(x).strip()
    if not s or s.lower() in ("nan", "na", "-", ""):
        return np.nan
    s = s.lstrip("<>=~ ")
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return np.nan


# Plausible concentration ranges in ppm, used to detect unit errors. Deliberately wide: a
# manganese nodule and a pelagic clay differ by orders of magnitude and both are valid.
PLAUSIBLE_PPM = {
    "Al": (5e3, 2e5), "Fe": (1e3, 3e5), "Mn": (10, 1e5), "Mg": (1e3, 1.5e5), "Ca": (1e3, 4e5),
    "Na": (1e3, 1e5), "K": (1e3, 8e4), "Ti": (100, 3e4), "P": (50, 3e4), "Ba": (10, 2e4),
    "Sr": (10, 2e4), "Rb": (1, 500), "Zr": (5, 3000), "Y": (1, 500), "Nb": (0.5, 200),
    "Cr": (2, 3000), "Ni": (2, 1e4), "Co": (0.5, 1e4), "Cu": (1, 1e4), "Zn": (2, 1e4),
    "Pb": (0.5, 3000), "U": (0.1, 500), "Th": (0.5, 500), "V": (2, 2000), "Sc": (0.5, 200),
    "Li": (1, 500), "Mo": (0.1, 500), "As": (0.5, 2000), "Cd": (0.02, 200),
}

# Reference values for species stored in wt%.
PLAUSIBLE_WT = {"SiO2": (5, 100), "TiO2": (0.01, 10), "Al2O3": (0.5, 40), "Fe2O3": (0.2, 40),
                "FeO": (0.05, 20), "MnO": (0.005, 10), "MgO": (0.1, 30), "CaO": (0.1, 60),
                "Na2O": (0.05, 15), "K2O": (0.05, 10), "P2O5": (0.01, 5),
                "TOC": (0.01, 30), "CaCO3": (0.05, 100), "opal": (1, 100)}


def calibrate(records: list[tuple[str, float, float]]) -> tuple[list[tuple[str, float, float]], list[dict]]:
    """Rescale or drop species whose magnitude is inconsistent with a plausible concentration window.

    Unit errors in archived datasets are common: a column labelled ppm may hold weight percent,
    which shifts every value by four orders of magnitude. Rather than trusting the header, each
    species is checked against a plausible window and shifted by whole powers of ten if that
    brings it inside. Anything still outside is dropped.
    """
    if not records:
        return records, []
    frame = pd.DataFrame(records, columns=["species", "value", "depth_m"])
    keep, fixes = [], []
    for species, group in frame.groupby("species"):
        window = PLAUSIBLE_PPM.get(species) if species in PLAUSIBLE_PPM else PLAUSIBLE_WT.get(species)
        if window is None:
            keep.append(group)
            continue
        lo, hi = window
        median = float(group.value.median())

        # Leaving a value alone is the default. A correction is only considered when the median
        # is implausible as it stands, and then the smallest shift that fixes it wins - otherwise
        # a legitimate 16 wt% calcium would be "corrected" down into the window.
        if lo <= median <= hi:
            keep.append(group)
            continue

        # The target is the geometric centre of the plausible window, not the crustal value.
        # Pulling corrections toward crust would bias every dataset against the enrichment the
        # analysis is looking for.
        reference = (lo * hi) ** 0.5
        candidates = [k for magnitude in (1, 2, 3, 4) for k in (magnitude, -magnitude)
                      if lo <= median * (10.0 ** k) <= hi]
        chosen = None
        if candidates:
            chosen = min(candidates,
                         key=lambda k: abs(np.log10(median * (10.0 ** k)) - np.log10(reference)))

        if chosen is None:
            # no power of ten lands inside the window; keep extreme but plausible values
            if lo / 50 <= median <= hi * 50:
                keep.append(group)
            else:
                fixes.append({"species": species, "action": "dropped",
                              "median": median, "factor": None})
            continue
        fixed = group.copy()
        fixed["value"] = fixed["value"] * (10.0 ** chosen)
        scaled = float(fixed.value.median())
        if not (lo / 50 <= scaled <= hi * 50):
            fixes.append({"species": species, "action": "dropped", "median": median,
                          "factor": 10.0 ** chosen})
            continue
        keep.append(fixed)
        fixes.append({"species": species, "action": f"x{10.0 ** chosen:g}",
                      "median": median, "factor": 10.0 ** chosen})
    if not keep:
        return [], fixes
    out = pd.concat(keep, ignore_index=True)
    return list(out.itertuples(index=False, name=None)), fixes



# Reference concentrations, upper continental crust (Taylor & McLennan 1985), ppm. Used to choose
# between competing unit corrections: a value labelled ppm that is really weight percent could be
# multiplied by 1e3 or 1e4 and still land inside the plausible window for iron, so the correction
# that puts the median closest to crust is preferred.
REFERENCE_PPM = {
    "Al": 80400, "Fe": 35000, "Mn": 600, "Mg": 13500, "Ca": 29500, "Na": 28900, "K": 28600,
    "Ti": 4100, "P": 700, "Ba": 550, "Sr": 350, "Rb": 112, "Zr": 190, "Y": 22, "Nb": 12,
    "Cr": 35, "Ni": 20, "Co": 10, "Cu": 25, "Zn": 71, "Pb": 20, "U": 2.8, "Th": 10.7,
    "V": 60, "Sc": 11, "Li": 20, "Mo": 1.5, "As": 4.8, "Cd": 0.09,
}


@dataclass
class Harmonised:
    frame: pd.DataFrame
    datasets_used: int
    datasets_rejected: int
    rejection_reasons: dict[str, int]


def _coord(meta: dict, keys) -> float:
    text = meta.get("Coverage", "") + " " + meta.get("Event(s)", "")
    for key in keys:
        m = re.search(key + r"\s*:\s*(-?\d+\.?\d*)", text, re.I)
        if m:
            try:
                return float(m.group(1))
            except ValueError:
                pass
    return np.nan


def parse_header(col: str) -> tuple[str, str, str]:
    """Split a PANGAEA column header into base name, unit and trailing note.

    Headers come in three shapes:
        Al [mg/kg]
        Li [mg/kg] (LOQ=0.18)
        Li [mg/kg] (average measured values NIST-...)
    The note after the unit marks replicates and quality-control columns, which must not be
    loaded as if they were samples.
    """
    col = col.strip()
    m = re.match(r"^(.+?)\s*\[([^\]]*)\]\s*(.*)$", col)
    if not m:
        return col, "", ""
    return m.group(1).strip(), m.group(2).strip(), m.group(3).strip()


# Notes that mark a column as quality control rather than a measurement. Limits of
# quantification are deliberately absent: "Li [mg/kg] (LOQ=0.18)" is the measurement.
QC_MARKERS = ("std dev", "standard deviation", "average measured", "nist",
              "replicate", "relative standard", "rsd", "blank", "certified",
              "duplicate", "precision")


def is_qc(note: str) -> bool:
    low = note.lower()
    return any(k in low for k in QC_MARKERS)


def harmonise(dataset) -> tuple[pd.DataFrame, str]:
    """Return long-format rows for one dataset, or a reason it cannot be used."""
    if not dataset.rows or not dataset.header:
        return pd.DataFrame(), "empty"
    if not dataset.meta:
        return pd.DataFrame(), "no metadata"

    lat = _coord(dataset.meta, LAT_KEYS)
    lon = _coord(dataset.meta, LON_KEYS)

    parsed = [(col, *parse_header(col)) for col in dataset.header]

    # Category check first: a dataset that is mostly dissolved chemistry is pore water, and the
    # occasional carbonate column inside it does not make it a sediment composition dataset.
    unit_list = [u.lower().replace(" ", "") for _, _, u, _ in parsed if u]
    if unit_list and sum(u in SOLUTION_UNITS for u in unit_list) >= max(1, len(unit_list) // 2):
        return pd.DataFrame(), "solution phase, not sediment"

    depth_col = None
    species_cols: dict[str, tuple[str, float]] = {}
    for col, base, unit, note in parsed:
        blow = base.lower()
        if any(blow.startswith(k) for k in DEPTH_KEYS) and depth_col is None:
            depth_col = col
            continue
        if is_qc(note):
            continue
        key = SPECIES.get(blow)
        if key is None:
            continue
        factor = to_ppm_factor(unit)
        if factor is None:
            continue
        species_cols[col] = (key, factor)

    if not species_cols:
        return pd.DataFrame(), "no recognised species"

    depths = [clean_number(r[dataset.header.index(depth_col)]) for r in dataset.rows] \
        if depth_col else [np.nan] * len(dataset.rows)

    records = []
    index = {col: i for i, col in enumerate(dataset.header)}
    for row, depth in zip(dataset.rows, depths):
        for col, (key, factor) in species_cols.items():
            value = clean_number(row[index[col]])
            if not np.isfinite(value) or value < 0:
                continue
            if key in OXIDES or key in OTHER.values():
                wt = value * factor / 10000.0
                if not (0 < wt <= 100):
                    continue
                records.append((key, wt, depth))
            else:
                ppm = value * factor
                if not (0 < ppm <= 1e6):
                    continue
                records.append((key, ppm, depth))
    if not records:
        return pd.DataFrame(), "no numeric values"

    records, fixes = calibrate(records)
    if not records:
        return pd.DataFrame(), "all species implausible after calibration"
    df = pd.DataFrame(records, columns=["species", "value", "depth_m"])
    df.attrs["calibration"] = fixes
    df["doi"] = dataset.doi
    df["lat"] = lat
    df["lon"] = lon
    return df, "ok"
