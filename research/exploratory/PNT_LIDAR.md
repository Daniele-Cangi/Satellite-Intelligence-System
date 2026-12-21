# P2 · Laser motion and relative time

**21 December 2026. Historical qualification. Sampling improved in both
groups. The stable discrimination criterion failed.** At the same
retrospective 1% alert budget on consistent movement, receiver separation
found 0 of 3 single discrepancies in A and 6 of 13 in B. The larger of
the two individual steps found 1 and 2, respectively. More synchronous
samples did not increase these detection counts on common support.

[Development and freeze](PNT_LIDAR_PLAN.md) · [Data, sources and replay](PNT_LIDAR_DATA.md)
· [Full results](results/pnt_lidar_summary_v1.json) · [Tests](tests/test_pnt_lidar.py)

## What is independent?

The [NCLT](https://robots.engin.umich.edu/nclt/) platform carried two GPS
receivers and a horizontal 30 m Hokuyo. We used the raw laser ranges alone
to estimate local planar poses over 14 seconds around each 10-second
comparison. No GPS, fused SLAM, inertial, wheel or surveyed position
initialized or constrained the fits. The grid start and extent come from
the previous study's host timestamps. The laser and GPS share a platform,
environment and published computer clock. The GPS outcomes were already
exposed in the [wheel study](PNT_MOTION.md). Only the laser measurements
in A and B were held out until the method freeze in commit `e114953`.

Each estimate starts at the origin. Point-to-line registration aligns
successive scans using the preceding laser step scaled by elapsed time.
It seeks nearby returns within 16 beam indices and 0.8 m, downweights
large residuals and allows up to nine iterations. Local translation
strength is determinant divided by trace after yaw elimination. We reject
weak, implausible or irregular links and screen within-window velocity
changes and lateral motion. We developed this screen on nine sessions
with access to the prior odometry. Planar assumptions, pitch, occlusions,
repeated surfaces, moving objects and accumulated errors remain risks.
No loop closures, external position fixes or within-scan deskewing.

## Time transfer and its price

Both associations start from the same original integer grid and preserve
the same receiver endpoints. The new one seeks a Garmin sample within
110 ms of each interior NovAtel tag. We include all GPS sessions here,
even where laser reconstruction failed. Timing distributions compare
only interior seconds valid in both methods on jointly scored windows.

| GPS measurements | A | B |
| --- | ---: | ---: |
| All scheduled windows | 2,746 | 2,634 |
| Old → new scored windows | 2,283 → 2,042 | 2,280 → 2,160 |
| Common interior sample pairs | 17,718 | 18,964 |
| Median absolute tag difference, ms | 180.0 → 29.5 | 87.4 → 40.5 |
| 95th percentile, ms | 438.6 → 81.1 | 340.1 → 88.9 |
| Valid GPS endpoints on strict laser paths | 1,768 | 1,982 |
| 95th percentile to nearest retained scan, ms | 94.6 | 92.5 |

Both tag statistics improved on each of the 18 days. The cap and
selection contribute to this result. The receiver score loses 361
of 4,563 previously supported windows. The scan distances are before
interpolation. No clock error or transport-delay bound follows.

Independently, 1,111 development turns gave minimum median unsigned
angle disagreement with the KVH gyro at 0 ms on a 25 ms lag grid.
The same lag minimized pooled losses on 692 and 625 test turns
(2.73 and 3.36 mrad). One of 17 usable test sessions preferred −50 ms
(29 April, 13 turns). We applied no offset. This checks relative timing
of two motion sensors only. GPS acquisition latency, time-tag buffering
and absolute UTC remain unverified.

## Reference coverage

All 27 laser archives transferred (3,342,371,145 bytes). The frozen
reader admitted 26, with 5,040,410 scans, and rejected 5 April 2013.
No synthetic perturbation of GPS coordinates was used.

| Window disposition | A | B |
| --- | ---: | ---: |
| Missing scans or rejected file | 1 | 280 |
| Insufficient geometry or implausible step | 1,632 | 1,298 |
| Unstable velocity | 381 | 297 |
| Pass only with relaxed limits | 195 | 158 |
| Pass strict laser screen | 537 | 601 |
| Strict, body displacement ≥5 m and old reference available | 363 | 368 |
| Median absolute difference from old midpoint, m | 0.40 | 0.67 |
| 95th percentile, m | 0.86 | 1.16 |
| Maximum, m | 6.80 | 4.26 |

Only 1,138/5,380 test windows pass the strict laser screen. Three of
731 comparable movements differ by more than 3 m. These comparisons
use integer host times at the vehicle origin. They measure agreement
between modalities, not position accuracy. No window was removed for
disagreeing with the earlier reference. The screen selects environments
with trackable surfaces, which can also affect GPS availability.

## Divergence against movement

For each antenna we interpolate laser-derived position at its own two
fix times, including planar mounting offsets. We compare horizontal
displacement magnitudes. Consistency means within 3 m. A discrepancy
requires more than 10 m. Both laser displacements must reach 5 m.
A single discrepancy requires the other receiver to be consistent.
This overlooks constant position biases and cannot establish the cause
or the faulty device. Scores and labels share GPS streams but no fixes.

| Nominal, scored / eligible | A | B |
| --- | ---: | ---: |
| Consistent movement | 112/132 | 118/123 |
| Garmin discrepancy only | 1/1 | 5/5 |
| NovAtel discrepancy only | 2/14 | 8/12 |
| Both discrepant | 3/16 | 23/28 |
| Sessions with scored single discrepancies | 3 | 6 |

The remaining strict paths in A and B respectively had missing endpoints
(198, 219), insufficient motion (103, 144) or ambiguous outcomes (73, 70).
Missing scores are especially frequent for NovAtel discrepancies in A.

| Expected hits at 1% on controls | A, pair vs step | B, pair vs step |
| --- | ---: | ---: |
| Nominal | 0 vs 1 of 3 | 6 vs 2 of 13 |
| Independent endpoint shifts up to 250 ms on the specified grid | 0 vs 1 of 2 | 4 vs 1 of 10 |
| Independent endpoint shifts up to 1 s on the specified grid | no positives | 1 vs 1 of 1 |
| Relaxed laser screen, nominal | 3 vs 1 of 6 | 8 vs 3 of 19 |

The 1% comparisons set thresholds separately on each evaluation group,
with randomized ties in expectation. They measure retrospective ranking.
The nominal pair-minus-step difference after omitting one day ranges
from −1 to 0 in A and +1 to +6 in B. The more permissive screen changes
the direction in A. Only 12 and 11 controls survive the 1 s stress.
Neither group reaches the planned 20 nominal single discrepancies.
Windows can overlap an incident. These are small, dependent samples.

Separately, 173 training controls yielded fixed thresholds of 24.3585 m
for separation and 31.7722 m for steps. Nominal control alerts were
1/112 vs 1/112 in A and 2/118 vs 1/118 in B, with single-discrepancy
hits 0 vs 0 and 7 vs 0. The fixed rates differ. They cannot establish
a gain at equal false alarms. There were only 16 training controls at
1 s stress, so no fixed threshold there. Consistency is a proxy for
normal movement, not an independently certified absence of anomalies.

## Post hoc trajectory checks

Visual inspection of the first scored single discrepancy (17 March,
window 305, zero-based) showed a brief reversal. The frozen 90th
percentile screen can miss isolated jumps. Two additional checks
apply separately to the nominal result. Reproduce both offline with
`python -m research.exploratory.pnt_lidar_sensitivity`.

* Flag a peak change of local velocity over 1.5 m/s between adjacent
  links anywhere on a strict path. This exploratory cutoff flags
  38/537 in A and 50/601 in B, including one scored single discrepancy
  per group. It cannot distinguish true acceleration from fit failure.
  Excluding those paths leaves 100 and 101 scored controls and gives
  0 vs 1 of 2 and 7 vs 2 of 12 at a newly matched 1% budget.
* Require the same classification using the older odometry and
  wheel/gyro envelope at each GPS endpoint time. Two of 16 scored
  single discrepancies become ambiguous on NovAtel (17 March, window
  305 and 1 December, window 266). The intersection retains 107 and
  111 scored controls, with 0 vs 1 of 2 and 6 vs 2 of 12. These labels
  still share the GPS measurements and the host clock.

Neither check changes the primary result. They expose sensitivity
to the reference and the influence of a few high-scoring controls.

## Corrupted tail and next evidence

The final 30 m member has 360,168,520 bytes, leaving 600 bytes beyond
165,976 records. Dropping just those bytes would still leave implausible
timestamps. The default retains all 278 windows as missing references.
After preserving the rejection in `e599fa9`, a separate sensitivity
kept the 165,946 full records before the first timestamp jump over 1 s.
It recovered 67 strict windows and raised B controls to 133. Expected
nominal hits stayed 6 vs 2 of 13. No change to the primary comparison.

P2 stays open. Useful next evidence requires a separate acquisition-time
reference for GPS fixes, independently documented local events and benign
conditions, and position coverage in the scenes lost by planar matching.
A denser or optical trajectory could improve coverage. It would still
need independent timing and validation against known motion.
