# P2 · Can two GPS receivers separate real movement from local anomalies?

**21 December 2026. Historical qualification. The prespecified advantage
criteria fail.** On a moving platform, receiver separation contains
information about large discrepancies with non-GNSS odometry. It does
not reliably outperform a simple local jump check at equal control-alert
rates. A disagreement alone cannot tell which receiver is right.

[Fixed plan](PNT_MOTION_PLAN.md) · [Data dictionary and attribution](PNT_MOTION_DATA.md)
· [Inputs](results/pnt_motion_windows_v1.json.gz) · [Primary results](results/pnt_motion_summary_v1.json)
· [Independent grid](results/pnt_motion_grid_v1.json.gz) · [Joint results](results/pnt_motion_joint_v1.json)
· [Tests](tests/test_pnt_motion.py)

## Frozen comparison

All 27 archives were readable (2,754,927,003 bytes, no transport
failures). No timestamp reversal or duplicate group in the five selected
streams. There are 3,312 training windows and 2,746 and 2,634 windows
in test groups A and B. These are **ten-second windows**, not independent
incidents. Modes, clock association, reference agreement and interior
support all affect eligibility. No synthetic change was added.

The target is Garmin. Its endpoint displacement is compared with
non-GNSS estimates, with independent ±1 s shifts at both ends.
Training had 247 paired consistent moving windows. Frozen cutoffs
were 3.1698 m for the largest local one-second step and 33.4237 m for
the largest separation. Counts below use identical paired windows.

| Garmin, with time stress | A | B |
| --- | ---: | ---: |
| Moving anomaly proxy, eligible | 28 | 64 |
| With local score | 27 | 64 |
| With both scores | 9 | 57 |
| Sessions contributing paired anomalies | 5 | 8 |
| Paired consistent movement / eligible | 250/257 | 157/159 |
| Local alerts on anomalies | 6/9 | 42/57 |
| Pair alerts on anomalies | 6/9 | 45/57 |
| Local alerts on consistent movement | 0/250 | 1/157 |
| Pair alerts on consistent movement | 0/250 | 2/157 |
| Local hits at matched 1% | 6/9 | 43/57 |
| Pair hits at matched 1% | 8/9 | 39/57 |
| Pair >100 m on anomalies | 5/9 | 30/57 |
| Pair >100 m on controls | 0/250 | 0/157 |

Thus at the frozen pair threshold 3 and 12 paired anomalies are missed.
The pair also has **no decision** on 19 and 7 eligible anomalies.
It covers only 32.1% of group A anomalies. Neither group has the required
300 paired controls, and A also misses the 30-anomaly minimum. There
are 1,932 and 1,724 moving windows with ambiguous discrepancy, 274 and
277 without target endpoints, and 2 and 1 without usable reference.
The remaining 253 and 409 have short or intermediate displacement.
A claim over the full route would be unjustified.

At matched 1% alert occupancy on consistent movement, deleting one
session at a time gives pair minus local sensitivity differences from
+12.5 to +33.3 percentage points in A and −10.2 to +5.7 in B. No
paired control alerts in A. In B, 4 November 2012 is worst at 1/13
(7.7%). The aggregate B control fraction is 2/157 (1.27%) and reaches
1.53% on one deletion. Even the sign of the gain is unstable.

### Timing and target sensitivity

Each alternative below uses its own training cutoffs and its own common
support. A change of timing assumptions changes **which windows qualify**.
All matched columns compare hits at exactly 1% expected control alerts.

| Target and timing | Group | Paired anomalies / eligible | Local matched | Pair matched | Frozen pair on controls |
| --- | --- | ---: | ---: | ---: | ---: |
| Garmin nominal | A | 16/42 | 11 | 11 | 4/1877 |
| Garmin nominal | B | 83/94 | 51 | 42 | 29/1526 |
| NovAtel nominal | A | 35/208 | 13 | 18 | 13/1952 |
| NovAtel nominal | B | 130/236 | 32 | 68 | 32/1646 |
| NovAtel stressed | A | 29/160 | 11 | 19 | 1/284 |
| NovAtel stressed | B | 102/182 | 31 | 48 | 9/258 |

The NovAtel comparison looks more promising at matched occupancy, but
stressed coverage is 18.1% and 56.0%, with 9/258 (3.49%) frozen control
alerts in B. Worst is 6/44 on 4 November 2012. No alternative passes
both groups. The receiver name does not guarantee an RTK-fixed solution.

## Exploratory test after exposure · which receiver disagrees?

A single-target discrepancy can coincide with an error on the second
receiver. We therefore computed a [second comparison](pnt_motion_joint.py)
after seeing the primary outcome. Here the reference reader excludes
both GPS CSVs before numeric parsing. Both paths are queried **on the
odometry grid itself**. No GPS timestamp enters this trajectory or its
query times. The GPS fixes are still associated by published host tags.
Nominal uses the two grid times, common shifts both together by −1, 0,
or +1 s, and independent tests all nine combinations. These hypotheses
do not exhaust clock errors or differences in actual sampling times.

Require movement and exactly one large displacement discrepancy with the
other endpoint distance consistent. Both consistent defines the control.
The comparator now takes the larger of the two individual local step
scores without comparing their reported coordinates. Calibration uses
the same nine training sessions. This comparison uses both GPS streams
to define the classes, with separate endpoint and interior samples.
It is a consistency study, not independent causal attribution.

| Timing | Group | Single discrepancy, paired / eligible | Paired controls | Larger step at 1% | Pair at 1% |
| --- | --- | ---: | ---: | ---: | ---: |
| Nominal | A | 21/45 | 1756 | 7 | 7 |
| Nominal | B | 64/71 | 1363 | 17 | 40 |
| Common | A | 17/37 | 1630 | 6 | 7 |
| Common | B | 49/56 | 1255 | 12 | 30 |
| Independent | A | 3/4 | 126 | 1 | 1 |
| Independent | B | 5/6 | 93 | 4 | 4 |

In B with common shift, 14/21 Garmin-only and 16/28 NovAtel-only
discrepancies trigger the pair at matched occupancy. Removing one day
at a time leaves a gain of 18.2–45.2 points in B but 0–15.4 in A.
The more severe independent timing test leaves only eight paired
single-discrepancy windows across both groups. The remaining cases are
not silently treated as controls. For example, under common shift both
receivers disagree in 26 and 42 moving windows. Only 6 and 37 have paired
scores. Shared errors and direction-only errors can escape this approach.

**Decision.** Keep divergence as contextual evidence. The timing model,
receiver, support and comparator change the result. No proof of local
attack detection or deployment-level false alarms. The
[JammerTest disagreements](PNT_LOCAL_TIMING.md) remain unattributed.
An independent surveyed trajectory with bounded clock association on the
same challenged platform is still needed for absolute error attribution.

## Which references are independent?

The [NCLT paper](https://robots.engin.umich.edu/nclt/nclt.pdf), sections
2–7, describes a Garmin 18x and NovAtel DL-4 on one Segway. Antenna
centres are separated horizontally by about 0.35 m. We use **neither
receiver as truth**. A correct solution can differ because of the lever
arms, rotation, sampling and latency. These effects are not corrected.
The >10 m endpoint criterion targets gross discrepancies. The ≤3 m control
band is an operational convention, not a sensor error bound.

* The published local odometry integrates wheel encoders, a fibre-optic
  gyro and inertial measurements. It is relative to the run start. We
  recompute a second path by trapezoidal integration of mean left/right
  wheel speed along KVH heading, as specified by the archive README.
  The two paths share hardware. Their agreement tests internal consistency
  only. Wheel slip, sensor bias and odometric drift can affect both.
  The global SLAM solution uses the NovAtel receiver. We exclude that
  solution and the RTK error product before numeric parsing.
* The same computer timestamps the sensor streams. NCLT §5.5 describes
  KVH arrival times and [Olson's passive synchronization method](https://april.eecs.umich.edu/media/pdfs/olson2010.pdf)
  for other sensors apart from the camera. We use **relative host time**
  and fix the grid from odometry before sampling GPS. We have no traceable
  independent UTC clock, per-device latency bound or proof against common
  timestamp errors. Sensor timing can enter synchronization. Nine offset
  combinations stress the label association. They cannot certify it.
* The [selection](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/c944464ae0057fefc3a74bcdbb166a01d11c39e4)
  fixes all 27 sessions from the [NCLT archive](https://robots.engin.umich.edu/nclt/).
  We downloaded compressed bytes and recorded hashes before decoding
  measurements. The [implementation](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/9c15c9988c8bb08fc1ab4b1b0b1801d2bb62bca1)
  was committed before processing. The first nine sessions calibrate both
  rules. March–August 2012 and September 2012–April 2013 are separate
  nine-session evaluations. They share platform and campus with training.

## What a window tests

Every 15 seconds on the integer host-time grid we request ten seconds of
travel. At both ends take the target receiver's nearest validly reported
position under the [admission rules](PNT_MOTION_DATA.md). Compare the
horizontal great-circle distance (6,371 km sphere) to the two horizontal
reference displacements at those timestamps, with independent endpoint
shifts of −1, 0 and +1 second. Require both paths throughout and agreement
within two metres for each shift. Nominal uses the unshifted pair only.

Let the reference envelope be the smallest and largest such displacements.
Moving means the entire envelope is ≥5 m. Short means the envelope stays
≤1 m, which includes possible return paths. A target distance over 10 m
outside the envelope is an anomaly proxy. A target distance within 3 m
of both extremes is consistent. Other discrepancies remain ambiguous.
This label is independent of the peer, but uses the target's own endpoint
observations. It cannot reveal a constant translation, rotation or a
direction error with the correct length. Movement and error can coexist.

Only seconds 1–9 enter scores. The local rule takes the largest one-second
step by the target. The pair takes the largest simultaneous separation
on admitted host-grid tags. Pairing is approximate, with up to 1.1 s
between two selected tags. No shared fixes with outcome endpoints.
The score and endpoint positions can still be statistically dependent.
We assess the same windows for both rules and separately count how often
a local-only score would have been available. Missing or unsupported
intervals do not count as correct decisions.

Frozen thresholds are the higher empirical 99th percentiles on paired,
consistent moving **training** windows, with strict exceedance. The
second comparison uses the evaluation controls retrospectively, with
randomization at ties to attain exactly 1% in expectation. These cutoffs
cannot be used for deployment. Deleting a session does not refit training
thresholds. It recomputes the retrospective comparison. This sensitivity
analysis does not supply independent confidence intervals.

## Reproduce

Use Python 3.13 with the repository's positioning requirements. The
following commands use the retained adapted database offline.

```sh
python -m research.exploratory.pnt_motion
python -m research.exploratory.pnt_motion_joint
python -m pytest -q research/exploratory/tests/test_pnt_motion.py
```

For a separate rebuild of the [reference and score inputs](pnt_motion_inputs.py)
from the [original archives](pnt_motion_archives.py), use a fresh cache.
Check each SHA-256 receipt and compare the decompressed JSON to the two
stored inputs before interpreting results. The [primary scorer](pnt_motion.py)
reads the stored files, never updates them and reports every session.

```sh
python -m research.exploratory.pnt_motion_archives cache
python -m research.exploratory.pnt_motion_inputs cache windows.json.gz
python -m research.exploratory.pnt_motion_inputs cache grid.json.gz --grid-only
```

Data from Carlevaris-Bianco, Ushani and Eustice (2016), University of
Michigan NCLT. The adapted database remains openly available under
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), contents under
[DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).
