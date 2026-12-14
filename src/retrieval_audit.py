# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Turn the harvest log into an auditable retrieval frame.

The log is the sampling frame: every DOI the queries returned, with the reason it was kept or
rejected. Two rejection classes need human eyes - 'no recognised species' and 'solution phase' -
because an automated parser can be wrong in both directions. This script draws a fixed random
sample of each for review and writes the counts.
"""
from __future__ import annotations

import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def main() -> None:
    log = pd.read_csv(OUT / "harvest_log.csv")
    counts = log.status.value_counts().to_dict()
    total = int(len(log))

    sample = []
    for status, n in (("no recognised species", 40), ("solution phase, not sediment", 40)):
        pool = log[log.status == status]
        take = pool.sample(n=min(n, len(pool)), random_state=0).copy()
        take["review"] = ""
        sample.append(take)
    review = pd.concat(sample, ignore_index=True)
    review.to_csv(OUT / "recall_sample.csv", index=False, encoding="utf-8-sig")

    result = {
        "queries_file": "src/harvest.py:QUERIES (15 queries)",
        "dois_returned": total,
        "status_counts": counts,
        "usable_datasets": int(counts.get("ok", 0)),
        "usable_fraction": counts.get("ok", 0) / total,
        "not_retrievable_401": int(counts.get("HTTP 401", 0)),
        "review_sample": "out/recall_sample.csv (40 + 40, seed 0)",
    }
    (OUT / "retrieval_audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print("\n-> out/retrieval_audit.json and out/recall_sample.csv")


if __name__ == "__main__":
    main()
