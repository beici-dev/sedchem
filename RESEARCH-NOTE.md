# Harmonising 274 sediment geochemistry datasets from PANGAEA

> This note describes an earlier 274-dataset run. The v0.2.0 release and the README report the
> current run of 352 datasets, 8,653 samples and 101 doubly enriched samples. Where the two differ,
> the README and `out/` are authoritative; the method description here still applies.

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

**Implausible magnitudes are not rare.** 199 species columns across 68 of the 274 datasets - a
quarter of the archive - had a median outside the plausible window. Most were consistent with a
power-of-ten error, and a column labelled ppm frequently held weight percent; the check cannot
distinguish an error from an unusual lithology.
The correction is applied by whole powers of ten, choosing the shift that brings the median closest
to the geometric centre of that window among those that land inside it, and every correction is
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
enrichment factor near 1, as it should. But the iron-manganese plane has a dense cluster away from
the detrital population: 256 samples with both iron and manganese above three times crustal, at a
median EF_Mn/EF_Fe of 22 (the concentration ratio is about 0.38). Whether that cluster is a separate
population or the tail of a heavy-tailed distribution is not tested here; the gap is a description,
not a test.

That is the scientific content available from a harmonised compilation: not a new method, but an
opportunity to see the global distribution as a distribution rather than as a collection of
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
101 carry enrichment factors above 3 for both, at a median EF_Mn/EF_Fe of 17.

## Archived release

DOI: https://doi.org/10.5281/zenodo.25021437
Code: https://github.com/beici-dev/sedchem
