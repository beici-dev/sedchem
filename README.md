# sedchem

A harmonised, machine-readable compilation of marine sediment geochemistry, built from PANGAEA.

[![site](https://img.shields.io/badge/all%20five%20tools-one%20page-0a6b7c)](https://beici-dev.github.io/beici-dev/)
[![ci](https://github.com/beici-dev/sedchem/actions/workflows/ci.yml/badge.svg)](https://github.com/beici-dev/sedchem/actions/workflows/ci.yml)
![datasets](https://img.shields.io/badge/datasets-352-informational)
![samples](https://img.shields.io/badge/samples-8665-informational)
![measurements](https://img.shields.io/badge/measurements-137%2C365-informational)
![licence](https://img.shields.io/badge/licence-MIT-blue)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beici-dev/sedchem/blob/main/sedchem-in-five-minutes.ipynb)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24984737.svg)](https://doi.org/10.5281/zenodo.24984737)

**Public correction (2026-12-11).** The dev.to table originally omitted the denominator and the eligible-sample count: 14.8% is 304/2,052 samples with both Fe and Mn measured, not 304/8,653 (3.5%), and the discard arm drops to 265 datasets and 1,597 eligible samples. The table and the section "Does the cleaning change the answer?" now show these counts.

## Why this exists

PANGAEA holds the largest open collection of marine geochemistry in existence. It is also, at
scale, unusable: each of its tens of thousands of datasets is a separate text file with its own
column names, its own units and its own vocabulary. Any question that spans more than one
expedition starts with weeks of manual reshaping that nobody publishes and everybody repeats.

This project does the reshaping once, in the open, and reports what had to be decided.

## The compilation

| | |
| --- | --- |
| DOIs attempted | 880 |
| datasets kept | **352** |
| samples (dataset + depth) | **8,665** |
| measurements | **137,365** |
| species recognised | 71 |
| samples with survey coordinates | 8,653 |
| unit corrections applied | **231 columns across 87 datasets (25%)** |

Rejections carry reasons rather than disappearing: 195 DOIs returned by search are not downloadable
datasets (parent records and linked publications), 163 had no recognisable element column, 80 were
pore water rather than sediment, 74 were access restricted, 16 lacked metadata.

## What makes it hard

**Units are not trustworthy.** A column labelled `ppm` may hold weight percent, which shifts every
value by four orders of magnitude. Every species in every dataset is checked against a plausible
concentration window; a correction is applied only when the median is implausible as it stands, and
the shift chosen is the one landing closest to the centre of that window. Corrections are never
pulled toward crustal composition, because that would bias the data against the enrichment the
analysis is looking for. Every correction is written to `out/calibration_log.csv`. That file has one row per corrected `(doi, species)` column, with columns `doi, species, action, median`, and `factor`; join on `(doi, species)` to flag, exclude, or undo those columns in `data/sediment_long.parquet`. It is included in the released archive.

**Quality control sits next to data and looks identical.** A lithium dataset carries both
`Li [mg/kg]` and `Li [mg/kg] (average measured values NIST-...)`. Only the trailing note separates
them, so the parser reads it and drops standards, duplicates and precision estimates. Notes giving
limits of quantification are kept: `Li [mg/kg] (LOQ=0.18)` is the measurement.

**Pore water hides among the sediments.** Much of PANGAEA's dissolved chemistry appears under the
same search terms. A dataset is classified as solution phase when most of its columns carry units
like mmol/l, and excluded before any species parsing.

## Three ways to use it

| | what you need | what you get |
| --- | --- | --- |
| **Read it here on GitHub** | nothing | the code and the outputs it produced |
| **Run it on Colab** | a Google account | an editable copy that runs in the browser |
| **Run it locally** | Python 3.10 or later | the same, on your own machine |

The notebook committed here has its outputs saved, so the GitHub view shows what the code produces
without running anything. The Colab link is a convenience rather than an archive: it depends on an
undocumented Google URL scheme and now asks for a sign-in. The durable copies are this repository and
the DOI-archived release, both of which will outlast any of the three routes above.

To run it locally:

    pip install -e ".[test]"
    jupyter lab sedchem-in-five-minutes.ipynb

### Try it without installing anything

[Open the notebook in Colab](https://colab.research.google.com/github/beici-dev/sedchem/blob/main/sedchem-in-five-minutes.ipynb) - it loads the committed parquet straight from GitHub,
reproduces the enrichment table below, and asserts that the numbers it computes match what is
written here. If the notebook and the README ever disagree, that assertion fails loudly.

## Use it

```bash
python -m venv .venv
.venv/Scripts/activate          # source .venv/bin/activate on macOS or Linux
pip install -r requirements.txt
python src/harvest.py --limit 900      # rebuild from PANGAEA, about 25 minutes
python src/cli.py coverage
python src/cli.py report
python src/figures.py
python src/validate_claims.py      # clustered CI, mixture test, oxide/element check
python src/retrieval_audit.py      # retrieval frame and the recall-review sample
pytest tests -q
```

Or load the parquet directly:

```python
import pandas as pd
frame = pd.read_parquet("data/sediment_long.parquet")
frame[["doi", "lat", "lon", "depth_m", "species", "value"]].head()
```

## What the data shows

Composition is normalised to aluminium and compared with upper continental crust
(Taylor & McLennan 1985), the conventional detrital reference:

    EF = (X / Al)_sample / (X / Al)_crust

| element | n | median EF | p95 | fraction with EF > 3 |
| --- | ---: | ---: | ---: | ---: |
| Ti | 2,591 | 1.27 | 2.6 | 1.0% |
| Fe | 2,470 | 1.34 | 3.0 | 5.1% |
| Mn | 2,052 | 1.48 | 56 | 35.4% |
| Ba | 1,743 | 1.65 | 6.9 | 23.9% |
| K | 1,736 | 0.65 | 1.1 | 0.0% |
| Ca | 1,272 | 9.33 | 53 | 79.3% |

The detrital elements behave as they should: titanium at 1.27 with almost nothing above 3, and
potassium below 1 because marine clay is potassium-poor relative to average crust. Calcium sits at
9 because much of the sea floor is made of shells rather than rock, and no crustal normalisation
makes that go away.

Manganese is the element that departs. Its median is 1.48, close to detrital, but its upper tail
reaches fifty times crustal and a third of all samples exceed 3. That is authigenic manganese oxide,
and it is the signal that separates metalliferous sediment from ordinary pelagic clay.

Of the 2,052 samples from 70 datasets with both iron and manganese, **101 have both enrichment
factors above 3** — 4.9%, with a dataset-clustered 95% interval of [2.1%, 9.5%]. Their median
EF_Mn/EF_Fe is 17; the concentration ratio Mn/Fe is 0.29. The width of that interval is the honest
statement: the fraction is a property of these 70 datasets, not a global constant. The cluster is
distinct in the iron-manganese plane; a two-component mixture fits far better than one (below), but
mixture components are not geological populations.

![Fe and Mn enrichment](figures/fe_mn_crossplot.png)

*Figure 1. Iron–manganese enrichment plane for the 2,052 samples with both elements measured (101 samples enriched in both; dataset-clustered 95% interval [2.1%, 9.5%]). The marginal distributions and the two-component mixture are a descriptive summary of this dataset, not a global geological classification. Rendered from `out/` result tables by `src/figures.py`.*

## Does the cleaning change the answer?

The compilation exists because a quarter of the species columns had medians outside a plausible
window, most consistent with a unit error. That implies a second claim, which is testable: that the
errors change the conclusions.

Every correction is logged with its factor, so the archive's own numbers can be recovered exactly by
dividing them back out. Three arms, same data, nothing else varied:

| arm | datasets | samples | with both Fe and Mn | enriched in both | fraction of those |
| --- | ---: | ---: | ---: | ---: | ---: |
| as archived, no correction | 352 | 8,653 | 2,052 | 304 | 14.8% |
| corrected, as published | 352 | 8,653 | 2,052 | 101 | 4.9% |
| every suspect dataset discarded | 265 | 7,618 | 1,597 | 42 | 2.6% |

**The same data supports 2.6%, 4.9% or 14.8%, depending on what is done with the unit errors.** The fraction is of samples that have both elements measured, not of all samples; a reader who divides 304 by 8,653 gets 3.5%, and that is the wrong denominator. The dataset-clustered interval on the 4.9% arm is [2.1%, 9.5%].

**Two independent checks.** A two-component Gaussian mixture on log Fe and log Mn improves BIC by 1469 over one component, and a third component by another 621: the cloud is not a single lognormal. Where a dataset reports both an oxide and its element, Fe2O3/Fe and MnO/Mn sit at the stoichiometric ratio (factors 1.00 and 1.03), while MgO/Mg and TiO2/Ti do not (0.29 and 53). The last two are the class of non-decimal unit error the power-of-ten check cannot catch. `out/validation.json` carries the numbers.

Arm C also changes the population, not only the values: it keeps 265 of 352 datasets, and the set eligible for the iron-manganese comparison falls to 1,597. Comparing 2.6% directly with 4.9% therefore mixes the effect of the rule with the effect of a smaller and non-random sample.

The medians barely move, and that is the point worth taking away:

| element | median, corrected | median, as archived | change |
| --- | ---: | ---: | ---: |
| Ti | 1.27 | 1.27 | -0.00 |
| Fe | 1.34 | 1.35 | +0.01 |
| Mn | 1.48 | 1.50 | +0.02 |
| Ba | 1.65 | 1.42 | -0.23 |
| Ca | 9.33 | 11.18 | +1.85 |

Calcium is the largest mover at +1.85, which is 20% of its corrected value; strontium moves 26%,
barium 14%, and the rest by less than 2%. That is not nothing, and the earlier draft of this section
said the medians stayed within 0.23, which was wrong. What holds is the comparison with the tail:

| element | p95, corrected | p95, as archived | factor |
| --- | ---: | ---: | ---: |
| Fe | 3.0 | 175.9 | 59x |
| Mn | 56.4 | 4289.4 | 76x |
| Ca | 52.8 | 1072.2 | 20x |

**Cleaning decisions do not move the centre of a distribution. They move the tail, and the tail is
where the conclusion lives**, because the finding is a claim about how many samples are enriched.

Reproduce it with `python src/sensitivity.py`.

## Does correcting compress the geographic signal?

A reader raised this on the published article, and it is the strongest objection to the method.
Moving a suspect column onto a plausible window could flatten the real differences between regions,
which is the opposite of what a global compilation is for.

It has a testable form. Where a corrected dataset has a neighbour within 100 km measuring the same
element that was **not** corrected, the gap between the two can be compared before and after.

| | value |
| --- | --- |
| corrected pairs with such a neighbour | 71 |
| median gap to the neighbour, as archived | 1.08 decades |
| median gap, after correction | 0.85 decades |
| pairs that moved closer | 59% |
| pairs that moved further apart | 41% |

**The correction pulls neighbouring datasets into closer agreement on average, by about a factor of
1.6 in the median.** That is the honest description and it cuts both ways.

Pulling them together is what a correct fix looks like when one member of a neighbouring pair was
mislabelled. Yttrium is the clearest case: two datasets within 100 km disagreed by 2.2 decades, which
is not physically plausible for the same element in neighbouring cores, and the correction brought
them to 0.22.

Pulling them together is also what an over-correction looks like. Lead goes the other way, 1.02 to
1.69, and so does chromium, 0.54 to 1.62; those corrections pushed a pair apart.

**The data cannot distinguish these two readings without independent evidence for the uncorrected
member of the pair.** So the statement this repository can honestly make is narrower than "the
corrections are right": they are logged, reversible, and their effect on neighbour agreement is
measured and reported here rather than assumed benign.

Reproduce it with `python src/neighbour_risk.py`; the per-pair table is written to `out/neighbour_shift.csv`.

## What is not solved

Trace elements still carry residual unit errors that a power-of-ten check cannot catch, because the
wrong unit sometimes lands inside the plausible window. Nickel, copper and vanadium enrichment
factors should be read as indicative rather than quantitative.

The oxide/element check finds the same class in the major elements: Fe2O3/Fe and MnO/Mn sit at the
stoichiometric ratio (1.00 and 1.03), but MgO/Mg is 0.29 and TiO2/Ti 53 times the expected ratio in
the datasets that report both. Aluminium, iron and manganese are the basis of the headline; titanium
and magnesium are not treated as quantitative.

The 4.9% is a property of the 70 datasets with both Fe and Mn measured, with a dataset-clustered
interval of [2.1%, 9.5%]. The retrieval frame is 880 DOIs: 352 usable, 74 not retrievable (HTTP 401),
and two rejection classes awaiting human review. `docs/retrieval.md` records the queries and counts;
`out/recall_sample.csv` is the fixed sample to review. The parser drops the NIST/CRM columns, so the
unit corrections have not yet been checked against a certified reference material. That is the next
validation to do, and it is a limitation of this release rather than a solved problem.

This is an index into PANGAEA, not a replacement for it.

## Cite it

The concept DOI always resolves to the most recent version:

    beici-dev (2026). sedchem: a harmonised compilation of marine sediment geochemistry from PANGAEA.
    Zenodo. https://doi.org/10.5281/zenodo.24984737

This release specifically:

    https://doi.org/10.5281/zenodo.25344632

If you need the exact artefact you used, cite the version DOI. If you want to point at the project,
cite the concept DOI.

## Data and licence

Underlying data are from PANGAEA (<https://pangaea.de>) and remain under their original licences,
mostly CC-BY. Every row carries the DOI of its source dataset; cite the originals. The code here is
MIT.

## Related

- [minform](https://github.com/beici-dev/minform) - [doi:10.5281/zenodo.25011912](https://doi.org/10.5281/zenodo.25011912). Mineral formula recalculation from microprobe analyses.
- [bc-prospectivity](https://github.com/beici-dev/bc-prospectivity) - preprint, [doi:10.5281/zenodo.25000642](https://doi.org/10.5281/zenodo.25000642). Three inflations in spatial machine learning, measured on three public spatial tasks.
- [petrocalc](https://github.com/beici-dev/petrocalc) - [doi:10.5281/zenodo.24985366](https://doi.org/10.5281/zenodo.24985366). Standard petrological calculations, validated against the literature.
- [grainstat](https://github.com/beici-dev/grainstat) - [doi:10.5281/zenodo.24985394](https://doi.org/10.5281/zenodo.24985394). Grain size statistics for siliciclastic sediment.

All of them are by the same author and share one idea: a number is only worth reporting if someone can check it.
