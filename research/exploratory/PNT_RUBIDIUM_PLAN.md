# P2 · Separate acquisition-clock check

Exploratory historical study on [LC-HERC2](https://doi.org/10.5281/zenodo.19237676).
The catalogue identifies external rubidium on UPT1 and internal timing
on UPT2. These are separate sites and antennas. The question is whether
the released carrier phases show a common short-term relative timing
signature across constellations. No claim about the clock at NCLT.

Prior access includes the nested ZIP directories, RINEX headers and
initial compact records for day 021 only. Select the next day, middle
and last day from the published span, days 022, 055 and 088 of 2026.
Use the first GPS hour of each. Three requests at most per member,
validate byte range, filename and ZIP CRC, then hash before decoding.
No imputation or replacement. Keep transport and parsing failures.

For every set of three adjacent 1 Hz epochs require at least four
common satellites with valid continuous L1C phase per constellation,
without flagged epochs or phase loss indicators. For each satellite
subtract UPT1 phase from UPT2, convert to ns-equivalent, then take
first and second time differences. Compare medians over GPS and
Galileo separately on the same supported triples, including tails,
missingness and disagreement. Constant phase ambiguities cancel.
Differencing twice suppresses smooth range rates. Receiver clock
steering, ionosphere, local motion, multipath, cycle slips and geometry
can all remain. GPS labels cannot prove acquisition simultaneity.
This is a relative phase comparison, not a time interval counter,
a direct oscillator readout, a hardware event log or a UTC bound.
