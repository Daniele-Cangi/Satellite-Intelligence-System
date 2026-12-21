# P2 · Independent timing and the reach of raw 3D laser odometry

**21 December 2026. Historical qualification. P2 remains open.** Three
datasets answer different questions. One has an independent hardware
time comparison. One contrasts internal and external receiver clocks.
One has two moving GPS receivers and raw 3D scans. No dataset here
combines all three with known local faults and documented benign periods.

[Data, attribution and reproduction](PNT_VELODYNE_DATA.md) ·
[Tests](tests/test_pnt_velodyne.py) · [Earlier planar study](PNT_LIDAR.md)

## 1. Independent time at the instrument

[Counter plan](PNT_COUNTER_PLAN.md) · [Aggregate results](results/pnt_counter_v1.json)

The [IN2P3 release](https://indico.in2p3.fr/event/33794/) by Dalmazzone
et al. contains simultaneous physical measurements of the same free-running
rubidium clock. A Keysight counter compares PPS against UTC(OP). A
Septentrio PolaRx5 compares the rubidium clock with GPS time. The
[paper, §2](https://arxiv.org/abs/2407.20825) describes the clock
distribution, including White Rabbit, and the 13-minute receiver fits
reported on a nominal 16-minute schedule. The counter provides an
independent measurement channel at the installation. The shared clock
is the object being measured. The authors removed both initial offsets.
Absolute phase and receiver output latency cannot be recovered here.

Before phase access we fixed the analysis in `6035f57`. Use the 3,025
GPS comparisons to predict the 2,835,454-sample counter series on a
960 s grid, starting at elapsed day 1. Every prediction uses only GPS
comparisons at least 960 s old, under an assumed reporting delay. The
counter is used to score forecasts and set a training threshold on
absolute error. No counter feedback enters the prediction. This independently
evaluates a rolling linear approach related to the published technique
on the authors' already studied measurements. It is not a new experiment
or an independent replication on different instruments.

| Absolute residual in ns, median / p95 | Days [7, 19), n = 1,080 | From day 19, n = 1,244 |
| --- | ---: | ---: |
| No correction | 3,911.65 / 7,750.61 | 15,306.20 / 23,144.12 |
| Latest available comparison | 5.14 / 12.06 | 15.55 / 23.50 |
| Linear, preceding 6 h | **3.97 / 6.06** | **1.63 / 4.17** |
| Linear, preceding 24 h | 3.86 / 11.55 | 4.29 / 10.92 |

There were no missing targets. The six-hour method beats persistence
on median and p95 in both intervals and both timing sensitivities,
including their combination. Its p95 at 1,920 s reporting delay is
6.18 and 4.30 ns. However, the published counter times advance by
about 1.004824 s per record. Interpreting the sample number as elapsed
seconds instead gives p95 of **71.20 and 227.58 ns** at the original
delay. This deliberately different axis illustrates the consequence
of a wrong time association. It is not an uncertainty interval.
Do not infer nanosecond performance for an individual mobile fix.

The higher training 99th percentile for the primary method was 5.23 ns
on 540 training targets. It was exceeded **162/1,080** and **11/1,244**
times. The threshold failed to transfer uniformly despite smaller errors.
These correlated residuals have no event truth labels. They cannot
establish a 1% false alarm rate.

## 2. Are millisecond steps predictable?

[Station plan and extensions](PNT_RUBIDIUM_PLAN.md) · [Implementation](pnt_rubidium.py)

[LC-HERC2](https://doi.org/10.5281/zenodo.19237676) documents an external
rubidium reference at UPT1 and internal timing at UPT2. Both receivers
are Septentrio mosaic-X5 units. Their RINEX positions are about 3.32 km
apart. The headers had no receiver clock correction flag and the tested
epochs had no explicit receiver offset field. The hardware description
does not by itself establish the lock state or a pulse-to-fix association.

We compared matching L1C carrier phases on GPS and Galileo over adjacent
1 Hz epochs. The first-hour UPT2 minus UPT1 GPS increments had medians
416.00, 407.63 and 402.65 ns equivalent on days 022, 055 and 088 of
2026. All 10,794 complete triples were supported. GPS and Galileo
increments differed by at most 1.67 ns equivalent. The p95 absolute
difference of their second differences was under 0.009 ns on each day.
These are differences between medians of correlated measurements.
Propagation, geometry, receiver processing and clock effects remain.

**Post hoc observation.** Each first hour contained two negative steps
near 1 ms. At all six, both code and carrier phase showed a large step
on UPT2 in both constellations. No corresponding large step appeared at
UPT1. The spacing was close to the time needed to accumulate 1 ms at
the measured drift rate. The signal is consistent with clock management.
The mechanism and benign status are unverified. It would be unsafe to
treat every such step as an attack or automatically suppress it.

**Forward checks.** With only the first two event times per date, we
fixed a schedule before parsing hours two and three (`cf05a27`). All
nine later steps matched within ±30 s. The largest error was 13 s.
After this result, we separately froze a 21-hour continuation
(`b4f01a6`). It compares the unchanged schedule to predicting one
interval ahead using only the preceding two confirmed times. A
confirmation requires a three-epoch record, hence the latest evidence
is available no earlier than the following second. This is a historical
replay with no estimate of real-time transport latency.

| Day | Seed period, s | Supported / scheduled centers | Observed | Fixed hits / forecasts | Rolling hits / forecasts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 022 | 2,404 | 75,199 / 75,598 | 30 | 6 / 31 | 30 / 30 |
| 055 | 2,452 | 75,598 / 75,598 | 29 | 4 / 30 | 29 / 29 |
| 088 | 2,479 | 75,598 / 75,598 | 30 | 3 / 30 | 30 / 30 |

All 89 late candidates had station and code corroboration. The fixed
schedule found 13, with 78 unmatched forecasts. The rolling schedule
found all 89 with median absolute timing error 4 s, p95 20.2 s and
maximum 24 s. The ±30 s windows occupy 5,429 of 226,395 supported
seconds. There are 399 unsupported centers, so unrecorded steps are
possible. The three dates come from one installation and the rolling
method depends on correctly observing previous events. Nothing here
establishes transfer to another receiver or discrimination from attacks.

## 3. Additional movement from raw Velodyne returns

[Coverage plan](PNT_VELODYNE_PLAN.md) · [Results](results/pnt_velodyne_summary_v1.json)

The [NCLT paper, §5.5 and §7.3](https://robots.engin.umich.edu/nclt/nclt.pdf)
documents a single computer clock, host synchronization and laser packet
timing. GPS CSVs provide one time field per fix. The released records
do not establish an independent hardware tag for those fixes. Neither
of the other experiments supplies that missing association.

We used the first 512 MiB of each raw Velodyne archive, 20 successful
transfers with no retries. The roster includes two development days and
the previous 18 evaluation days. We selected the first twelve scheduled
windows on each day because the exposed planar study showed many GPS
scores and few strict paths there. The 3D points in A and B were unseen
until the estimator and screen were committed in `36f162c`. This is a
deliberate early-route sample, not a random draw from 5,380 windows.

We estimate six degrees of freedom from raw laser returns alone.
We avoid the motion-compensated clouds, the GPS-fused pose product and
any wheel or attitude priors. A transform maps hits to vehicle axes.
We downsample pavement, estimate local surface normals by principal
components and minimize robust point-to-plane residuals against the
previous sweep. Each window restarts independently. We use 100 ms
sweeps without within-sweep motion compensation. Horizontal movement
is projected onto the initial body axes. Pitch, grade, occlusion,
surface sampling and convergence errors remain potential sources of bias.
Strict planar paths retain precedence. We never choose a trajectory
based on agreement with a GPS or odometry reading.

| Window accounting | A | B |
| --- | ---: | ---: |
| Scheduled | 108 | 108 |
| Short sweeps | 6 | 28 |
| Insufficient geometry | 26 | 9 |
| Unstable movement | 38 | 19 |
| Accepted 3D paths | 38 | 52 |
| Already covered by strict planar paths | 10 | 22 |
| Both methods accepted | 8 | 13 |
| Additional 3D paths | 30 | 39 |
| Union | **40** | **61** |

The union rises from 32/216 to 101/216 in the selected sample. Every
day gains at least one path. Against the **full** prior test roster this
is 1,138 → 1,207 of 5,380 (21.15% → 22.43%). No 3D coverage is
imputed to unprocessed windows. The new laser also contributed ten
paths on the date with a corrupt planar file. That rejection remains.

**Motion accuracy screen failed in B.** Among additions with ≥5 m of
3D-derived horizontal displacement, the median and p95 absolute
differences from the old wheel/inertial midpoint were 0.83 and 1.95 m
in A (23 paths) and 1.07 and 2.01 m in B (15). B misses both the count
of 20 and the median limit of 1 m. An additional path on 23 February
2013 gave 4.24 m against 8.92 m and fell below the movement cut.
No external survey establishes which estimate is correct.

A post hoc signed check found all 38 moving additions shorter than
the wheel midpoint. On the seven overlapping paths with wheel midpoint
≥5 m, the median 3D minus wheel difference was −0.89 m, planar minus
wheel −0.17 m, and 3D minus planar −0.58 m. This suggests systematic
underestimation. No rescaling was fitted to the test sample.

**No discrimination conclusion.** Nominal scored controls rose from
5 to 20 in A and from 3 to 17 in B. The only scored single discrepancy
was Garmin on 20 August, slot 10. Its earlier wheel-based classification
was ambiguous. Neither frozen score triggered. The retrospective 1%
ranking gives one hit for separation and zero for maximum step on that
single case. At ±1 s there are no scored single discrepancies.
These denominators cannot resolve an operational 1% alert budget.

**Cadence check.** Of 2,820,378 and 2,805,545 host tag increments,
15,027 and 18,897 were outside the half-period tolerance around
552.96 µs. Only 14,515/28,199 and 13,555/28,051 complete 100-link
blocks passed the no-gap condition. On these blocks the p95 absolute
departure from 55,296 µs was 12 and 14 µs. Omitted empty packets,
losses and timestamp handling can all affect this comparison.
This is a check against nominal device cadence using the same clock
for gap selection. It cannot certify absolute GPS time.

## Decision

Keep the gains as candidate motion coverage. Before relying on it,
check 3D displacement bias with a separately timed optical or surveyed
trajectory and evaluate longer routes. A moving receiver study still
needs an independently recorded clock edge associated with the actual
fix, documented delays, known local events and benign operating periods.
Preserve the distinction between instrument timing, recurring receiver
steps and position disagreement. P2 does not advance.
