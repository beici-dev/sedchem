# Harmonising 274 sediment geochemistry datasets from PANGAEA

## The problem

PANGAEA holds the largest open collection of marine geochemistry in existence. It is also, at
scale, unusable: each of its tens of thousands of datasets is a separate text file with its own
column names, its own units and its own vocabulary. Any question that spans more than one
expedition - is metalliferous sediment enriched in the same elements everywhere, does the
enrichment survive normalisation, how much of the ocean is affected - starts with months of manual
reshaping that nobody publishes and everybody repeats.

This is an attempt to do that reshaping once, in the open, and to say precisely what had to be
decided.

## What was built

A parser for PANGAEA's text format, a harmoniser that maps heterogeneous columns onto a fixed
species vocabulary, and a per-dataset calibration step that checks every species against a
plausible concentration window before accepting it.

The output is 7,506 samples from 274 datasets, 115,619 measurements across 71 species, every row
carrying the DOI of its source.

## Three things that turned out to matter

**Unit errors are not rare.** 199 species columns across 68 of the 274 datasets - a quarter of the
archive - had a median concentration inconsistent with any plausible sediment composition. Most
were out by a factor of ten or a hundred. A column labelled ppm frequently held weight percent.
The correction is applied by whole powers of ten, choosing the shift that brings the median closest
to the crustal reference among those that land inside the plausible window, and every correction is
logged.

**Quality-control columns are indistinguishable from measurements except by their parenthetical
note.** `Li [mg/kg]` and `Li [mg/kg] (average measured values NIST-...)` sit side by side. The
parser keeps the first and drops the second. Notes giving limits of quantification are kept, since
`Li [mg/kg] (LOQ=0.18)` is the measurement.

**Pore water contaminates the search results.** A large fraction of the dissolved chemistry in the
archive is returned by the same queries. Datasets are classified by the majority unit of their
columns and excluded before any species parsing.

## What the data shows

Normalised to aluminium and compared with upper continental crust, most marine sediment sits at an
enrichment factor near 1, as it should. But the distribution has a second mode: 256 samples with
both iron and manganese above three times crustal, with a median Mn/Fe ratio of 22. These are not
a tail of the detrital population. They are a separate population, and the gap between the two is
visible without any modelling.

That is the scientific content available from a harmonised compilation: not a new method, but the
first opportunity to see the global distribution as a distribution rather than as a collection of
case studies.

## What is not solved

Trace elements still carry residual unit errors that a power-of-ten check cannot catch, because the
wrong unit sometimes lands inside the plausible window. Vanadium, cobalt and uranium enrichment
factors should be read as indicative. The major elements - aluminium, iron, manganese, titanium,
calcium, potassium - are reliable, and the analysis is restricted to them.

This is an index into PANGAEA, not a replacement for it.

## Final numbers

352 datasets, 8,665 samples, 137,365 measurements. 231 species columns across 87 datasets - a
quarter of the archive - needed a unit correction. Of 2,052 samples with both iron and manganese,
101 carry enrichment factors above 3 for both, at a median Mn/Fe of 17.

## Archived release

DOI: https://doi.org/10.5281/zenodo.24984738
Code: https://github.com/beici-dev/sedchem
