# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""How much does the harmonisation change the scientific answer?

The compilation exists because a quarter of the source datasets carried a unit error. That is a claim
about the data. It implies a second claim, which is easier to test and more important: that the
errors change the conclusions.

This module tests it directly. The corrections are logged with their factor, so every corrected value
can be divided back to what the archive actually said. Running the same analysis both ways gives the
sensitivity of the result to the cleaning step, on the same data, with nothing else varied.
"""
from __future__ import annotations

import pandas as pd

import analysis


def uncorrect_wide(frame, calibration):
    """Undo every correction, returning the table as the archive would have given it."""
    raw = frame.copy()
    for _, row in calibration.iterrows():
        mask = (raw["doi"] == row["doi"]) & (raw["species"] == row["species"])
        raw.loc[mask, "value"] = raw.loc[mask, "value"] / float(row["factor"])
    return raw


def drop_corrected(frame, calibration):
    """The third arm: discard every dataset that needed a correction, rather than fixing it.

    Correcting and discarding are the two defensible responses to a unit error. They make different
    assumptions, and the difference between them bounds how much the decision matters.
    """
    bad = set(calibration["doi"].unique())
    return frame[~frame["doi"].isin(bad)].copy()


def summarise(endogenous, elements=("Ti", "Fe", "Mn", "Ba", "K", "Ca", "Sr")):
    rows = []
    for element in elements:
        if element not in endogenous:
            continue
        v = endogenous[element].dropna()
        if len(v) < 50:
            continue
        rows.append({"element": element, "n": len(v), "median": v.median(),
                     "p95": v.quantile(0.95), "above_3": float((v > 3).mean())})
    return pd.DataFrame(rows).set_index("element")


def pair(ef):
    p = ef[["Fe", "Mn"]].dropna()
    return len(p), int(((p.Fe >= 3) & (p.Mn >= 3)).sum())


def compare(frame, calibration):
    """The published analysis against the same analysis on the archive's own numbers."""
    corrected_wide = analysis.wide(frame)
    raw_wide = analysis.wide(uncorrect_wide(frame, calibration))

    corrected = summarise(analysis.enrichment(corrected_wide))
    raw = summarise(analysis.enrichment(raw_wide))

    out = corrected.join(raw, lsuffix="_corrected", rsuffix="_raw", how="outer")
    out["median_change"] = out["median_raw"] - out["median_corrected"]
    out["ratio"] = out["median_raw"] / out["median_corrected"]
    return out, {"corrected": pair(analysis.enrichment(corrected_wide)),
                 "raw": pair(analysis.enrichment(raw_wide))}


if __name__ == "__main__":
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    frame = pd.read_parquet(root / "data" / "sediment_long.parquet")
    cal = pd.read_csv(root / "out" / "calibration_log.csv")

    table, pairs = compare(frame, cal)
    print("element  n   median_corrected  median_raw   change    p95_cor  p95_raw   >3_cor  >3_raw")
    for element, r in table.iterrows():
        print(f"{element:<8}{int(r['n_corrected']):>4}{r['median_corrected']:>17.2f}"
              f"{r['median_raw']:>12.2f}{r['median_change']:>+9.2f}"
              f"{r['p95_corrected']:>10.1f}{r['p95_raw']:>9.1f}"
              f"{r['above_3_corrected']*100:>9.1f}{r['above_3_raw']*100:>8.1f}")
    print()
    print("iron and manganese both enriched: corrected", pairs["corrected"], " raw", pairs["raw"])
    table.to_csv(root / "out" / "harmonisation_sensitivity.csv")
    print("\n-> out/harmonisation_sensitivity.csv")
