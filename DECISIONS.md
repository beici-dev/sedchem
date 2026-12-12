# Decisions

Dated records of the forks in the road, what was chosen, and what it cost.

## 2026-12-09 — Correct the unit errors, do not discard the datasets

**The problem.** A quarter of the source datasets carried a unit error no metadata field revealed. Discarding them loses 87 datasets; correcting them risks getting the correction wrong.

**The choice.** Every correction is logged with its factor and is reversible, so the decision can be inspected rather than baked in. sensitivity.py then measures what the decision costs.

## 2026-12-10 — The cleaning decision moves the tail, not the centre

**The problem.** Undoing every correction takes the fraction of samples enriched in both iron and manganese from 4.9% to 14.8%; discarding the suspect datasets takes it to 2.6%. The medians barely move.

**The choice.** The README states the range rather than the published figure alone, and a test pins it.

## 2026-12-11 — Correcting pulls neighbouring datasets into agreement

**The problem.** A reader objected that centring suspect columns on a plausible window could flatten real geographic contrast. Measured: 71 corrected pairs have an uncorrected neighbour within 100 km, and the median gap falls from 1.08 to 0.85 decades. 59% move closer, 41% further apart.

**The choice.** Reported as a limitation with the numbers rather than dismissed. The data cannot distinguish a correct fix from an over-correction without independent evidence for the neighbour.
