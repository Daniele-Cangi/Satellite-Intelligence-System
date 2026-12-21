# P2 · Local duration and benign clock drift, historical intake

21 December 2026. Exploratory qualification. This commit fixes the
[input code and source revisions](pnt_local_inputs.py) and [analysis](pnt_local_timing.py).
Before scoring, we read campaign descriptions, actual event logs for
areas 1–3, dates, source listings and CSV headers. We inspected chamber
record structure, ASN ranges, line counts and timeslot columns, including
masked examples, without using temperature, drift, fix, position or strength
values to choose methods. The streams were publicly available. This is
not prospective confirmation. Download each missing file up to three
times on I/O failure. Hash before analysis, keep receipts and rejections.
No substitution. Record parser repairs and prior access before rerunning.

## Local GNSS

* SimulaMet NMEA. Use all node/module pairs, with no silent subset choice.
  Use the local Linux clock as UTC per the authors' reader and the
  organizers' actual UTC event log, not a time obtained from the reported
  position. Neither source proves independent oscillator discipline,
  bounded error or acquisition-to-host latency. No UTC or security verdict.
* Area 1, all logged tests ≥2 hours on any day. Separately, all ≥15 min
  wholly inside the companion analysis windows 09–16 UTC on September
  17–18. Two long and eleven daytime candidates. The latter have documented
  group-level area association. Outside these hours treat site association
  as unknown. Report even empty windows, keep the 2.3.16/2.3.17 ambiguity.
* Whole UTC minutes inside each event, last third, interior removing five
  minutes at both ends, and adjacent 30 full minutes each side. The
  interior is a sensitivity check only. Adjacent periods may contain other
  tests. None is a certified negative. Per host second count only unambiguous
  fix quality (zero versus 1–5). Require ≥30 classified seconds per minute,
  majority zero for reported loss. Record separate GPS GSV strength support.
  Median reported coordinates within second then minute, ≥30 valid seconds.
  Reference is the componentwise median of ≥10 valid preceding minutes.
  Measure >100 m departure from it by spherical distance. Neither stability
  nor a fixed surveyed site is assumed. Require ≥10 consecutive positive
  minutes per endpoint to describe persistence. Missing minutes break runs.
  To describe event-wide observability require ≥80% endpoint coverage in
  that module. Do not equate missing output with invalid fixes or recovery.

## Benign thermal changes

* Elsts et al., all three chamber node logs. The separate temperature
  CSVs have different slot origins. Use only preceding inline HDC values
  within 300 slots of the preceding ASN tag. Use logged beacon error
  (edr parentheses, 1/1024 microsecond) against ASN within successive
  1000-slot bins starting at the first tag. Reject backward clocks, omit
  bins with duplicate error tags or logged synchronization/drift updates,
  require ≥30 errors spanning ≥800 slots. Least-squares slope gives
  change in logged error in microseconds per 1000 slots. Preserve sparse
  drift reports separately. No absolute phase or free-oscillator claim.
* Fit the first 480 bins per node. Compare quadratic dependence on
  temperature with a training median on all later bins by MAE. Require
  ≥100 admitted bins per split and full rank. Report extrapolation
  separately. A common improvement requires lower overall MAE on every
  node. Nodes share one environment. These are independent of the GNSS
  campaign and cannot provide its false alarm denominator.
