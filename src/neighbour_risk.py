# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Does correcting a unit pull a dataset toward its neighbours?

A reader on the published article raised this: moving every suspect column onto a plausible window
could compress the very geographic differences a global compilation is meant to reveal. The criticism
has a testable form. If a corrected dataset has a nearby dataset measuring the same element that was
not corrected, compare how far apart the two were before the correction and after.

Both outcomes are informative. Pulling them together is what a correct fix looks like when one of the
pair was mislabelled, and it is also what an over-correction looks like. This script reports how
often each happens and by how much, so the limitation can be stated with a number rather than
acknowledged in the abstract.
"""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

import numpy as np
import pandas as pd


def haversine(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(radians, [lat1, lon1, lat2, lon2])
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(h))


def median_tables(frame, calibration):
    """Per (dataset, species) medians, corrected and as the archive reported them."""
    corrected = frame.groupby(["doi", "species"]).value.median().rename("corrected")
    raw = frame.copy()
    for _, row in calibration.iterrows():
        mask = (raw.doi == row.doi) & (raw.species == row.species)
        raw.loc[mask, "value"] = raw.loc[mask, "value"] / float(row.factor)
    as_reported = raw.groupby(["doi", "species"]).value.median().rename("raw")
    return pd.concat([corrected, as_reported], axis=1).dropna()


def neighbour_shift(frame, calibration, radius_km=100.0):
    """For each corrected pair with an uncorrected neighbour, how much the gap moved."""
    sites = frame.groupby("doi")[["lat", "lon"]].first()
    med = median_tables(frame, calibration)

    rows = []
    for _, record in calibration.iterrows():
        doi, species = record.doi, record.species
        if doi not in sites.index or (doi, species) not in med.index:
            continue
        here = sites.loc[doi]
        corrected_dois = set(calibration[calibration.species == species].doi)
        candidates = frame[(frame.species == species) & (~frame.doi.isin(corrected_dois))].doi.unique()

        best, best_distance = None, np.inf
        for other in candidates:
            if other not in sites.index:
                continue
            there = sites.loc[other]
            distance = haversine(here.lat, here.lon, there.lat, there.lon)
            if distance < best_distance:
                best, best_distance = other, distance
        if best is None or best_distance > radius_km or (best, species) not in med.index:
            continue

        after_value, before_value = med.loc[(doi, species)]
        neighbour = med.loc[(best, species), "corrected"]
        if min(after_value, before_value, neighbour) <= 0:
            continue

        before = abs(np.log10(before_value / neighbour))
        after = abs(np.log10(after_value / neighbour))
        rows.append({"species": species, "neighbour_km": best_distance,
                     "log10_gap_before": before, "log10_gap_after": after,
                     "change": after - before})

    return pd.DataFrame(rows)


if __name__ == "__main__":
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    frame = pd.read_parquet(root / "data" / "sediment_long.parquet")
    calibration = pd.read_csv(root / "out" / "calibration_log.csv")

    table = neighbour_shift(frame, calibration)
    print(f"{len(table)} corrected pairs with an uncorrected neighbour within 100 km\n")
    print(f"  log10 gap to the neighbour, before  median {table.log10_gap_before.median():.2f}")
    print(f"  log10 gap to the neighbour, after   median {table.log10_gap_after.median():.2f}")
    print(f"  moved closer {100 * (table.change < 0).mean():.0f}%, "
          f"further {100 * (table.change > 0).mean():.0f}%")
    print()
    for species, group in table.groupby("species"):
        if len(group) < 3:
            continue
        print(f"  {species:<5} n={len(group):>2}  before {group.log10_gap_before.median():.2f}  "
              f"after {group.log10_gap_after.median():.2f}  change {group.change.median():+.2f}")
    table.to_csv(root / "out" / "neighbour_shift.csv", index=False)
    print("\n-> out/neighbour_shift.csv")
