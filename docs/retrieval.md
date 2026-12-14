# Retrieval frame and recall audit

The compilation is only as good as the set of datasets it could see. This file records that set,
so a reader can tell a coverage gap from a rejection.

## What was searched

Fifteen queries, run against the PANGAEA search API:

```
marine sediment geochemistry
sediment major elements
sediment trace elements
hydrothermal sediment
metalliferous sediment
sediment XRF
sediment ICP-MS
marine sediment aluminium iron manganese
sediment rare earth elements
sediment bulk composition
core sediment chemical composition
sediment barium strontium
sediment iron manganese ratio
sediment titanium zirconium
ocean sediment element concentrations
```

The list lives in `src/harvest.py` (`QUERIES`). The run used `--limit 600 --workers 4`; the
per-query cap and the union of results are in `out/harvest_log.csv`.

## What came back

880 DOIs, with the disposition of every one:

| status | n | meaning |
| --- | ---: | --- |
| `ok` | 352 | downloaded, parsed, at least one species recognised |
| `not a dataset` | 195 | PANGAEA parent record or linked publication; HTTP 400 |
| `no recognised species` | 163 | downloaded, but no column mapped to the species vocabulary |
| `solution phase, not sediment` | 80 | pore water or dissolved chemistry, excluded by unit majority |
| `HTTP 401` | 74 | **not retrieved**: restricted or login-only at the time of the run |
| `no metadata` | 16 | no coordinates or depth |

Usable fraction: 352 / 880 = 40%. The 74 HTTP 401 records are a coverage gap, not a rejection: if
they are open now, the compilation is missing them. The full list is in `out/harvest_log.csv`.

## What still needs a human

`out/recall_sample.csv` contains 40 random `no recognised species` records and 40 random
`solution phase` records (seed 0), with an empty `review` column. For each, open the DOI and answer:

- `no recognised species`: did the dataset actually contain a sediment geochemistry table? If yes,
  the parser has a false negative and the species vocabulary needs the missing column name.
- `solution phase`: was it pore water / dissolved chemistry, or a bulk sediment table misclassified
  by the unit-majority rule? If the latter, the classifier has a false positive.

Report the two error rates beside the counts. Until that is done, the 352 is a lower bound on what
the archive contains, not an estimate of recall.

## Reproducibility limits

PANGAEA is a live archive. The search returns what it returns on the day; `--limit 600` truncates
each query. A rerun today will not return the same 880 DOIs. The log is the record of this run, and
the numbers in the paper describe this frame, not the archive as a whole.
