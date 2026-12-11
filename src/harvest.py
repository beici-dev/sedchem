# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Harvest PANGAEA sediment geochemistry into one parquet table.

    python src/harvest.py --limit 600 --workers 4

Downloads run in a small thread pool with a pause between requests. PANGAEA is a public archive
run by a research institute; four workers is enough to make a harvest of several hundred datasets
take minutes rather than an hour, and few enough not to look like an attack.

Roughly a third of the DOIs returned by search are not downloadable datasets - parent records and
linked publications - and answer 400. Those are recorded and skipped rather than treated as errors.
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import threading
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import harmonise
import pangaea

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "data"
OUT = ROOT / "out"

QUERIES = [
    "marine sediment geochemistry",
    "sediment major elements",
    "sediment trace elements",
    "hydrothermal sediment",
    "metalliferous sediment",
    "sediment XRF",
    "sediment ICP-MS",
    "marine sediment aluminium iron manganese",
    "sediment rare earth elements",
    "sediment bulk composition",
    "core sediment chemical composition",
    "sediment barium strontium",
    "sediment iron manganese ratio",
    "sediment titanium zirconium",
    "ocean sediment element concentrations",
]

_lock = threading.Lock()


def collect_dois(limit: int) -> list[str]:
    dois: list[str] = []
    seen: set[str] = set()
    per_query = max(20, limit // len(QUERIES) + 5)
    for q in QUERIES:
        found = []
        for attempt in range(3):
            try:
                found = pangaea.search_dois(q, limit=per_query)
                break
            except Exception as exc:
                print(f"  search attempt {attempt + 1} failed for {q!r}: {type(exc).__name__}", flush=True)
                time.sleep(2.0 * (attempt + 1))
        new = [d for d in found if d not in seen]
        seen.update(new)
        dois.extend(new)
        if len(dois) >= limit:
            break
    return dois[:limit]


def fetch(doi: str, pause: float) -> tuple[str, object, str, list]:
    time.sleep(pause)
    try:
        ds = pangaea.download(doi)
    except urllib.error.HTTPError as exc:
        return doi, None, "not a dataset" if exc.code == 400 else f"HTTP {exc.code}", []
    except Exception as exc:
        return doi, None, f"error: {type(exc).__name__}", []
    try:
        df, why = harmonise.harmonise(ds)
    except Exception as exc:
        return doi, None, f"parse error: {type(exc).__name__}", []
    if not len(df):
        return doi, None, why, []
    df["title"] = ds.meta.get("Citation", "")[:120]
    fixes = df.attrs.get("calibration", [])
    return doi, df, "ok", fixes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=600)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pause", type=float, default=0.15)
    args = ap.parse_args()

    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)

    print("collecting DOIs", flush=True)
    dois = collect_dois(args.limit)
    print(f"{len(dois)} DOIs to try\n", flush=True)

    frames, log, calibration_log = [], [], []
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(fetch, d, args.pause) for d in dois]
        for fut in futures:
            doi, df, status, fixes = fut.result()
            for f in fixes:
                if f.get("action") not in (None, "dropped"):
                    calibration_log.append({"doi": doi, **f})
            log.append({"doi": doi, "status": status,
                        "species": df.species.nunique() if df is not None and len(df) else 0,
                        "rows": len(df) if df is not None else 0})
            if df is not None and len(df):
                frames.append(df)
            with _lock:
                done += 1
                if done % 50 == 0:
                    print(f"  {done}/{len(dois)}  kept {len(frames)}  "
                          f"rows {sum(len(f) for f in frames):,}", flush=True)

    if not frames:
        sys.exit("no usable datasets")

    frame = pd.concat(frames, ignore_index=True)
    frame.to_parquet(CACHE / "sediment_long.parquet", index=False)
    pd.DataFrame(log).to_csv(OUT / "harvest_log.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(calibration_log).to_csv(OUT / "calibration_log.csv", index=False, encoding="utf-8-sig")

    print("\n--- harvest summary ---")
    print(f"datasets kept       {len(frames)} / {len(dois)}")
    print(f"rows                {len(frame):,}")
    print(f"samples (doi+depth) {frame.groupby(['doi','depth_m']).ngroups:,}")
    print(f"species             {frame.species.nunique()}")
    print(pd.DataFrame(log).status.value_counts().to_string())
    if calibration_log:
        cal = pd.DataFrame(calibration_log)
        print(f"\\nunit corrections applied: {len(cal):,} across {cal.doi.nunique()} datasets")
        print(cal.action.value_counts().head(8).to_string())


if __name__ == "__main__":
    main()
