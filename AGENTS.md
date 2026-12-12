# AGENTS.md

Instructions for anyone working in this repository, human or model.

## What this is

A harmonised compilation of marine sediment geochemistry from PANGAEA, and a sensitivity analysis of what the harmonisation does to the conclusions.

## Run it

```
python src/harvest.py        # rebuild the compilation from PANGAEA
python src/harmonise.py      # apply the 231 unit corrections
python src/sensitivity.py    # the three-arm comparison
python -m pytest tests -q
```

**Verify before you claim a change works:** The calibration log out/calibration_log.csv must be committed; a test reads it.

## Rules

- Every correction is logged with its factor and is reversible. Never correct without logging.
- The fraction in the README is over samples with both elements, not all samples. Say which.
- neighbour_risk.py measures whether correcting flattens real geographic contrast. It does, partly, and the README says so.

## Do not

- Do not remove out/calibration_log.csv from the repository; it is the evidence for a published claim.
- Do not correct toward average crust; that pulls data toward the reference being tested.

## Licence

Apache-2.0 — copyright beici-dev.
