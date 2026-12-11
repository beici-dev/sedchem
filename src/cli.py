# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Command line entry point.

    sedchem harvest --limit 700
    sedchem report
    sedchem coverage
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sedchem", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("harvest", help="download and harmonise PANGAEA datasets")
    h.add_argument("--limit", type=int, default=700)
    h.add_argument("--workers", type=int, default=4)

    sub.add_parser("report", help="compositional summary of the harmonised table")
    sub.add_parser("coverage", help="how much of the world and how many elements are covered")

    args = ap.parse_args(argv)
    if args.cmd == "harvest":
        from harvest import main as run
        sys.argv = ["harvest", "--limit", str(args.limit), "--workers", str(args.workers)]
        run()
        return 0

    import pandas as pd
    import analysis

    frame = pd.read_parquet(ROOT / "data" / "sediment_long.parquet")
    wide = analysis.wide(frame)

    if args.cmd == "coverage":
        elements = [c for c in wide.columns if c in analysis.UCC_PPM]
        have = wide[elements].notna().sum(axis=1)
        print(f"samples            {len(wide):,}")
        print(f"with coordinates   {wide[['lat', 'lon']].dropna().shape[0]:,}")
        print(f"with 4+ elements   {(have >= 4).sum():,}")
        print(f"with 8+ elements   {(have >= 8).sum():,}")
        print(f"elements available {len(elements)}")
        return 0

    enrichment = analysis.enrichment(wide)
    ok = enrichment.dropna(how="all")
    print(f"samples with an enrichment factor: {len(ok):,}")
    print()
    print(f"{'element':<8}{'n':>7}{'median':>10}{'p95':>12}{'EF>3':>8}")
    for c in ok.columns:
        v = ok[c].dropna()
        if len(v) < 50:
            continue
        print(f"{c:<8}{len(v):>7}{v.median():>10.2f}{v.quantile(0.95):>12.2f}{(v > 3).mean() * 100:>7.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())