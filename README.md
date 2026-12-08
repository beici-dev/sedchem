# sedchem

A harmonised, machine-readable compilation of marine sediment geochemistry, built from PANGAEA.

[![harvest](https://img.shields.io/badge/datasets-274-informational)](#the-compilation)
[![samples](https://img.shields.io/badge/samples-7506-informational)](#the-compilation)
[![licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

## Why this exists

PANGAEA holds tens of thousands of sediment geochemistry datasets. They are individually well
curated and individually unusable at scale: every cruise reports its own column names, its own
units, and its own idea of what to call manganese. Answering a question that spans more than one
expedition therefore starts with weeks of manual reshaping.

This project does the reshaping once, in the open, and reports what had to be decided along the
way. The output is a single long-format table in which every row carries the DOI it came from, so
any number can be traced back to its source dataset.

## The compilation

| | |
| --- | --- |
| source datasets | 274 of 700 attempted |
| samples (dataset + depth) | 7,506 |
| measurements | 115,619 |
| species recognised | 71 |
| samples with survey coordinates | 7,494 |
| samples with 4 or more elements | 5,016 |

Datasets are rejected for stated reasons rather than silently dropped: 173 DOIs returned by search
are not downloadable datasets (parent records and linked publications), 120 had no recognisable
element column, 67 were pore water rather than sediment, 57 were access restricted.

## What makes it hard

Three problems dominate, and each is handled explicitly rather than by hoping.

**Units are not trustworthy.** A column labelled `ppm` may hold weight percent, which shifts every
value by four orders of magnitude. Every species in every dataset is checked against a plausible
concentration window and shifted by whole powers of ten if that brings it inside one. The default
is to leave values alone; a correction only happens when the median is implausible as it stands.
Every correction is written to `out/calibration_log.csv`.

**Quality control columns look exactly like data.** A dataset measuring lithium will often carry
`Li [mg/kg]` next to `Li [mg/kg] (average measured values NIST-...)`. The trailing note is the
only thing that distinguishes them, so the parser reads it and drops columns marked as standards,
duplicates or precision estimates. Notes giving limits of quantification are deliberately kept:
`Li [mg/kg] (LOQ=0.18)` is the measurement.

**Pore water is not sediment.** A great deal of PANGAEA's dissolved chemistry appears under the
same search terms. A dataset is classified as solution phase when most of its columns carry
concentration units like mmol/l, and excluded before any parsing of species.

## Use it

```bash
python -m venv .venv
.venv/Scripts/activate          # source .venv/bin/activate on macOS or Linux
pip install -r requirements.txt
python src/harvest.py --limit 700      # rebuild from PANGAEA, about 20 minutes
python src/cli.py coverage             # what came out
python src/cli.py report               # enrichment factors
```

Or load the parquet directly:

```python
import pandas as pd
frame = pd.read_parquet("data/sediment_long.parquet")
frame[["doi", "lat", "lon", "depth_m", "species", "value"]].head()
```

## Enrichment factors

Composition is normalised to aluminium and compared with upper continental crust
(Taylor & McLennan 1985), which is the conventional detrital reference:

    EF = (X / Al)_sample / (X / Al)_crust

Detrital sediment sits near 1. Values well above 3 indicate an additional source, which in the
marine realm usually means hydrothermal, authigenic or anthropogenic input.

| element | n | median EF | p95 | fraction with EF > 3 |
| --- | ---: | ---: | ---: | ---: |
| Ti | 2,295 | 1.30 | 2.60 | 0.9% |
| Fe | 2,165 | 1.36 | 19.4 | 12.8% |
| Mn | 1,753 | 1.36 | 467 | 30.5% |
| Ba | 1,432 | 1.56 | 26.7 | 29.7% |
| Ca | 1,220 | 11.2 | 108 | 81.7% |
| K | 1,441 | 0.64 | 1.09 | 0.0% |

The median is what the bulk of the ocean looks like; the tail is what is interesting. Iron and
manganese are the pair that matters: their enrichment factors separate metalliferous sediment from
ordinary pelagic clay, and they separate it at the 95th percentile rather than the median.

**Calcium is not an anomaly.** Its median enrichment factor of 11 reflects carbonate, which is
sediment made of shells rather than of rock, and no crustal normalisation makes that go away.

## What this does not do

The trace elements still carry residual unit problems that a power-of-ten check cannot catch,
because the wrong unit sometimes lands inside the plausible window. Vanadium, cobalt and uranium
enrichment factors should be read as indicative only. The major elements - Al, Fe, Mn, Ti, Ca, K -
are reliable, and the analysis in this repository is restricted to them.

This is not a substitute for the source datasets. It is an index into them.

## Data and licence

Underlying data are from PANGAEA (https://pangaea.de) and remain under their original licences,
mostly CC-BY. Each row carries the DOI of its source dataset; cite the originals. The code in this
repository is MIT.
