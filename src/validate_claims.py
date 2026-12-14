# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Independent checks on the claims that the README makes about the compilation.

Three questions:
  1. How uncertain is the 4.9% / 101-sample claim when datasets, not samples, are resampled?
  2. Is the Fe-Mn cluster a second mode, or the tail of one heavy-tailed distribution?
  3. When a dataset reports both an oxide and its element, does the ratio sit at the
     stoichiometric value (a unit conversion) or ten times it (a unit error the power-of-ten
     check cannot see)?
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

UCC = {"Al": 80400, "Fe": 35000, "Mn": 600}
# element / oxide mass ratios
PAIRS = {
    "Al": ("Al2O3", 0.5293),
    "Fe": ("Fe2O3", 0.6994),
    "Ca": ("CaO", 0.7147),
    "K": ("K2O", 0.8301),
    "Mg": ("MgO", 0.6030),
    "Na": ("Na2O", 0.7419),
    "Ti": ("TiO2", 0.5993),
    "Mn": ("MnO", 0.7745),
}


def clustered_ci(frame: pd.DataFrame, stat, reps: int = 2000, seed: int = 0) -> tuple[float, float]:
    """Percentile interval from resampling datasets with replacement."""
    rng = np.random.default_rng(seed)
    groups = [g for _, g in frame.groupby("doi")]
    values = []
    for _ in range(reps):
        draw = rng.integers(0, len(groups), len(groups))
        sample = pd.concat([groups[i] for i in draw], ignore_index=True)
        value = stat(sample)
        if value is not None and np.isfinite(value):
            values.append(value)
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def main() -> None:
    long = pd.read_parquet(ROOT / "data" / "sediment_long.parquet")
    wide = (long.pivot_table(index=["doi", "depth_m"], columns="species", values="value", aggfunc="mean")
                .reset_index())
    have = wide.dropna(subset=["Al", "Fe", "Mn"]).copy()
    have["ef_fe"] = (have.Fe / have.Al) / (UCC["Fe"] / UCC["Al"])
    have["ef_mn"] = (have.Mn / have.Al) / (UCC["Mn"] / UCC["Al"])
    both = have[(have.ef_fe > 3) & (have.ef_mn > 3)].copy()
    both["mn_fe"] = both.Mn / both.Fe
    both["ef_ratio"] = both.ef_mn / both.ef_fe

    frac = len(both) / len(have)
    frac_ci = clustered_ci(have, lambda d: ((d.ef_fe > 3) & (d.ef_mn > 3)).mean())
    mnfe_ci = clustered_ci(both, lambda d: d.mn_fe.median())
    efratio_ci = clustered_ci(both, lambda d: (d.ef_mn / d.ef_fe).median())

    # Bimodality of the log Fe-Mn cloud, by BIC over 1..3 Gaussian components.
    X = np.column_stack([np.log10(have.Fe), np.log10(have.Mn)])
    X = (X - X.mean(0)) / X.std(0)
    bics = {}
    fits = {}
    for k in (1, 2, 3):
        gm = GaussianMixture(n_components=k, covariance_type="full", n_init=5, random_state=0).fit(X)
        bics[k] = float(gm.bic(X))
        fits[k] = {"bic": float(gm.bic(X)), "weights": gm.weights_.round(3).tolist(),
                   "means": gm.means_.round(2).tolist()}

    # Oxide/element consistency inside datasets that report both.
    ratios = {}
    for element, (oxide, expected) in PAIRS.items():
        if element not in wide or oxide not in wide:
            continue
        sub = wide.dropna(subset=[element, oxide])
        if sub.empty:
            continue
        per = (sub[element] / sub[oxide]).groupby(sub.doi).median()
        per = per[per > 0]
        # The element is stored in ppm and the oxide in wt%, so the stoichiometric mass ratio is
        # multiplied by 10^4. Comparing to the bare ratio made every dataset look wrong.
        expected_scaled = expected * 1e4
        near_stoich = ((per / expected_scaled).between(0.75, 1.33)).sum()
        near_tenfold = ((per / (expected_scaled * 10)).between(0.75, 1.33)).sum()
        ratios[oxide] = {
            "datasets_with_both": int(len(per)),
            "median_ratio": float(per.median()),
            "expected_ppm_per_wt_pct": expected_scaled,
            "factor_vs_stoichiometric": float(per.median() / expected_scaled),
            "within_33pct_of_stoichiometric": int(near_stoich),
            "within_33pct_of_ten_times": int(near_tenfold),
        }

    # Datasets that report only the oxide, so the element-based EF cannot use them.
    only = {}
    for element, (oxide, _) in PAIRS.items():
        if element not in wide or oxide not in wide:
            continue
        has_e = wide.dropna(subset=[element]).doi.unique()
        has_o = wide.dropna(subset=[oxide]).doi.unique()
        only[oxide] = {
            "element_only": int(len(set(has_e) - set(has_o))),
            "oxide_only": int(len(set(has_o) - set(has_e))),
            "both": int(len(set(has_e) & set(has_o))),
        }

    result = {
        "samples_with_al_fe_mn": int(len(have)),
        "datasets_with_al_fe_mn": int(have.doi.nunique()),
        "both_enriched": int(len(both)),
        "both_enriched_fraction": float(frac),
        "both_enriched_fraction_ci95_clustered": list(frac_ci),
        "mn_over_fe_median": float(both.mn_fe.median()),
        "mn_over_fe_median_ci95_clustered": list(mnfe_ci),
        "ef_mn_over_fe_median": float((both.ef_mn / both.ef_fe).median()),
        "ef_mn_over_fe_median_ci95_clustered": list(efratio_ci),
        "bimodality_bic": bics,
        "bimodality_delta_bic_1_2": float(bics[1] - bics[2]),
        "bimodality_delta_bic_2_3": float(bics[2] - bics[3]),
        "bimodality_fits": fits,
        "oxide_element_check": ratios,
        "oxide_only_counts": only,
    }
    (OUT / "validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print("\n-> out/validation.json")


if __name__ == "__main__":
    main()
