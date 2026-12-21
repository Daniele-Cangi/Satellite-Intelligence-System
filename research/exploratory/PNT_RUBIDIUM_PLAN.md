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

## Extension after the first hour

The six apparent negative steps near one millisecond prompted a
post hoc station check. We selected absolute increments over 500,000 ns
in either constellation and compared individual code and phase
increments in both stations. All six appear on UPT2 in both observables.
On each date the gap between the first two is close to the time needed
to accumulate 1 ms at that day's median relative phase rate. This
motivates a separate forward test. The complete compact files were
downloaded and passed through the converter. Until this extension,
only the first hour was parsed for measurements. Remaining output was
discarded without inspection.

Predict a fixed schedule from the first two step times on each date,
spacing equal to their difference, without updates. Check seconds
3601 through 10798 of the same three dates, using only complete triples
within hours two and three. Same common-view increments. A measured
step must be below −500,000 ns in both systems. Require code and phase
below −500,000 ns in both systems at UPT2 and absolute increments below
500,000 ns at UPT1, at least four satellites in each estimate. Report
missing support, all unmatched candidates and all forecasts. One-to-one
match within ±30 s (about 1.25% of a cycle). Measure signed timing
errors. No refit. This tests recurrence at one installation only. It
does not identify the mechanism or authorize suppressing an alarm.

## Longer horizon after the forward test

The nine fixed forecasts in hours two and three all matched with
absolute errors up to 13 s. Test whether this persists from 03:00
through 23:59:59 GPS time on the same dates. Measurements beyond
the first three hours have not been parsed. Use complete triples
within that interval (centers 10801 to 86398). Keep the original
fixed schedule without updating it. Compare a rolling forecast
made after each confirmed step from the last two observed times.
Start the rolling forecast with the final two steps from the
forward check. No updates between events. Match to the very next
observed step within ±30 s. Include losses, extra events and
unsupported intervals. A forecast outside the test span is not
scored. No changes to the first two studies or case attribution.
