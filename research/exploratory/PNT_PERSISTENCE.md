# P2 · Can adaptation reject drift without learning a persistent change?

**21 December 2026 · historical qualification, joint criteria failed.**
A bounded suspension of learning separates a large rapid numerical step
from a gradual rise on held-out GPS backgrounds. That distinction fails
to deliver sustained sensitivity to a real environmental disturbance.
At frozen thresholds the bounded method alerts on only 0/48 and 3/60
late severe bins. There is no reliable network advantage, verified benign
false-positive estimate, local attack label or P2 promotion.

The first two windows test suspension on elevated residuals. The next
two independently assess a different, duration-limited rule developed
after those results. All four use external geomagnetic context. The
[numerical controls](#separately-injected-shapes) are separate from physical
observations. The [earlier strength experiment](PNT_ALARM_STABILITY.md)
uses different sites, features and reference labels.

## First holdout · 2024

Training coverage was 2,088 and 2,142 quiet decisions. All methods share
5,670/5,760 test decisions in May and 5,681/5,760 in October. Each month
contains only **three days** with severe blocks. Late means the last
hour of each three-hour block, including consecutive blocks in one storm.
Both windows meet the support criteria. Each entry below counts alarms
at the frozen training threshold. The last column alone uses a retrospective
cutoff chosen by ranking the test quiet scores with randomized ties for
exactly 1% expected quiet occupancy.

| Window | Method | Quiet | Severe, all | Severe, late | Late at matched 1% |
| --- | --- | ---: | ---: | ---: | ---: |
| May | Fixed | 8/2943 | 280/429 | 94/144 | 115/144 |
| May | Moving | 63/2943 | 85/429 | 21/144 | 20/144 |
| May | Gated | 8/2943 | 361/429 | 125/144 | 140/144 |
| October | Fixed | 78/2597 | 221/285 | 65/96 | 45/96 |
| October | Moving | 33/2597 | 22/285 | 5/96 | 4/96 |
| October | Gated | 84/2597 | 266/285 | 82/96 | 74/96 |

Gated retains more late activity than moving at both operating points.
Its quiet occupancy rises from 0.27% to 3.23%, over the planned 1.5%
limit in October. Removing each evaluation day in turn leaves the October
fraction between 2.61% and 3.63% (descriptive sensitivity only, no refit).
At matched occupancy, gated KIR0, SOD3 and KEV2 respectively give 133, 138,
113 late alarms in May and 74, 79, 41 in October. The median network adds
two to the best site in May and loses five in October. The best site is
a hindsight benchmark. No uniform network gain.

### Separately injected shapes

Add five standardized units **after** network aggregation, once as an
abrupt three-hour step and separately as a twelve-hour ramp into the
same plateau. The last hour is evaluated only on Kp-quiet bins, with
identical tags. Only the added trajectory has a known cause.

| Method | May step | May ramp | October step | October ramp |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 121/132 | 121/132 | 96/96 | 96/96 |
| Moving | 7/132 | 7/132 | 0/96 | 0/96 |
| Gated | 132/132 | 60/132 | 96/96 | 60/96 |

The unmodified gated score has zero alarms on both matched sets. The
gated detector keeps every late step bin but exceeds the 10% ramp limit
in both windows. The step also leaves 18/144 and 9/108 quiet alarms
in the following hour. This failure motivated a separate time holdout.

## Second holdout · 2023 and 2025

The [follow-up plan and development ledger](PNT_ONSET_PLAN.md) were fixed
in [eb006db](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/eb006db95ebc3a5eb4f0b8a1a6d02f32939a91a0)
before downloading these files. The **onset** rule requires a rise of at
least 2.5 over the preceding six-bin median as well as a residual of at
least 1.75. Learning restarts at residual ≤0.75 or 36 bins after the
latest qualifying onset. This is a deliberately duration-specific test.

Of 210 daily files downloaded, 208 were accepted. Both Finnish files
on 29 October 2025 were rejected for an unexpected phase shift system.
Keep both failures. The two 15-day fits used 2,790 and 1,893 supported
quiet decisions. Evaluation covers 16 April–5 May 2023 and 1–20 November
2025 with 5,700 and 5,538 of 5,760 decisions, respectively. Quiet support
is 3033/3060 and 2157/2268. Severe tails have full coverage on just two
days per period (23–24 April and 12–13 November). These data test temporal
transfer at the same sites. All prespecified support minima are met.

| Period | Method | Quiet | Severe, all | Severe, late | Late at matched 1% |
| --- | --- | ---: | ---: | ---: | ---: |
| 2023 | Fixed | 0/3033 | 102/144 | 26/48 | 41/48 |
| 2023 | Moving | 8/3033 | 2/144 | 0/48 | 0/48 |
| 2023 | Gated | 12/3033 | 59/144 | 18/48 | 20/48 |
| 2023 | Onset | 12/3033 | 2/144 | 0/48 | 3/48 |
| 2025 | Fixed | 2/2157 | 111/177 | 34/60 | 58/60 |
| 2025 | Moving | 9/2157 | 2/177 | 0/60 | 2/60 |
| 2025 | Gated | 13/2157 | 169/177 | 59/60 | 60/60 |
| 2025 | Onset | 3/2157 | 25/177 | 3/60 | 7/60 |

Onset quiet occupancy (0.40%, 0.14%) passes. It beats moving at matched
occupancy but ties moving in 2023 with frozen thresholds. It misses the
five-point margin against fixed by a wide gap in both periods. At matched
occupancy, KIR0, SOD3 and KEV2 using onset yield 1, 14 and 0 late alarms
in 2023 and 5, 11 and 3 in 2025. SOD3 exceeds the network in both.

| Period | Method | Injected step hour 3 | Ramp plateau hour 3 | Extended step hour 6 |
| --- | --- | ---: | ---: | ---: |
| 2023 | Fixed | 111/132 | 111/132 | 96/96 |
| 2023 | Moving | 0/132 | 0/132 | 0/96 |
| 2023 | Gated | 132/132 | 72/132 | 96/96 |
| 2023 | Onset | 132/132 | 0/132 | 34/96 |
| 2025 | Fixed | 44/132 | 44/132 | 18/108 |
| 2025 | Moving | 0/132 | 0/132 | 0/108 |
| 2025 | Gated | 80/132 | 68/132 | 50/108 |
| 2025 | Onset | 107/132 | 0/132 | 0/108 |

Onset passes the prescribed numerical comparison in both periods. During
the ramp **before** the plateau it still raises 17/1701 and 4/957 quiet
alarms, versus 12/1701 and 3/957 unmodified. At hours three and six
unmodified onset gives zero on those same tags. Sixth-hour retention
collapses, with different quiet support by hour. Do not interpret that
difference as a paired estimate of decay. The tests use one amplitude
and start time. A slow physical anomaly could be mistaken for drift,
and a rapid equipment change could be mistaken for an anomaly.

**Decision.** Neither method meets its joint criteria. Preserve both scores
for research. A new experiment needs independently timed, sustained local
changes and verified benign drift at several rates and durations. Reusing
these storms to tune a third rule would be development only.

## Access and technical correction

The [initial run](results/pnt_persistence_v1.json) had no common fit.
[Original receipts](results/pnt_phase_bins_v1.json.gz) include 70 readable
Swedish days, 139 rejected Finnish files and a missing KEV2 file on
18 April (three 404 responses). Both GFZ series were available. Examination
of the rejection and sample event records showed recurring BeiDou phase
header updates. A scan of the Finnish phase update metadata found BeiDou
and continuation records. The original implementation failed closed even
on updates outside GPS. No paired comparisons were available.

The [repair](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/9cf8598)
admits explicit BeiDou shifts and continuations with matching satellite
counts, plus GLONASS metadata, only in the phase reader. GPS updates remain
rejected. The first SOD3 and KEV2 files were checked for successful decoding
before reprocessing all original bytes from the same directory. Same SHA-256
values, candidates, labels, feature, scoring and thresholds. This second
analysis follows access to the first receipts and is reported as a corrected
historical test. It is not a second independent replication.

## Measurement and separation

The [pre-access plan](PNT_PERSISTENCE_PLAN.md) and implementation are in
[dc83359](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/dc83359bba569809344dc410dc0169bd79e398a3).
Both windows are now exposed. Selection used known storm months and archive
metadata. This is a retrospective, deliberately enriched out-of-sample test.

* [EUREF EPN](https://epncb.oma.be/_networkdata/data_access/dailyandhourly/datacentres.php)
  observations via the [BEV regional centre](https://gnss.bev.gv.at/at.gv.bev.dc/data/obs/2024/),
  KIR0 (Sweden), SOD3 and KEV2 (Finland). Only derived summaries are included.
  Daily hashes, source URLs, attempts, parser counts and satellite support
  accompany the [retained inputs](results/pnt_phase_bins_v2.json.gz).
* Definitive three-hour [Kp from GFZ](https://kp.gfz.de/en/data),
  [Matzka et al. (2021), GFZ Data Services](https://doi.org/10.5880/Kp.0001),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The
  [index](https://doi.org/10.1029/2020SW002641) uses magnetic observations
  independent of the GPS phase reader. Expand each label to 36 five-minute
  UTC bins. Quiet denotes Kp ≤ 2 and severe denotes Kp ≥ 7. Other bins
  update the detector too. These global labels cannot distinguish local
  interference from receiver noise, multipath or ionospheric variability.
* Change observable because the earlier short-window S1C fade can itself
  absorb a sustained level shift. Here the target is **sustained variability**
  of the geometry-free GPS carrier difference. Multiply L1C and L2W cycles
  by their respective wavelengths and subtract. Static ambiguities cancel
  in adjacent time differences. For each five-minute interval, measure the
  unscaled median absolute deviation of the 30 s differences in mm per
  satellite, then take the satellite median. No elevation correction,
  explicit slip repair, absolute delay, TEC inversion or position estimate.
  The statistic is insensitive to a constant phase offset and may miss
  smooth ramps in phase itself. Unflagged slips, loss of lock and changes
  in the visible satellite set can bias the observed sample.
* Standardize each log(1 + variability in mm) by the quiet training
  median and scaled MAD. Use the same supported bins for all sites.
  Calibrate separately on 16–30 April and 16–30 September. Freeze each
  decision threshold before assessing 1–20 May and 1–20 October,
  respectively. The daily traces are causal in available scores.
  GFZ labels enter training and evaluation, never the state updates.
  Gaps and midnight discard the learned daily baseline and require
  another four valid bins for a decision. A gap during a disturbance
  may itself bias the outcome.
* Each decision uses the median of three five-minute bins. Fixed subtracts
  zero, moving subtracts the median of up to 24 preceding disjoint bins,
  gated subtracts a running baseline. A residual of 1.75 or more suspends
  learning until the residual falls to 0.75 or less. Otherwise learn
  16% of the clipped residual per bin. This limits background motion to
  0.16 standardized units per five minutes. It cannot identify the cause
  of an abrupt change, and a slow anomaly can still be learned away.

## Reproduction

From the repository root with the positioning dependencies, run

```sh
python -m research.exploratory.pnt_persistence > replay.json
python -m research.exploratory.pnt_persistence --onset > onset.json
python -m pytest -q research/exploratory/tests/test_pnt_persistence.py
```

For an optional rebuild from the public archives, use an empty cache
and a separate output file. Compare each receipt with the retained
inputs before interpreting differences. Live service responses can
change. Omitting `--download` reads an existing directory offline.

```sh
python -m research.exploratory.pnt_phase_bins cache rebuilt.json.gz --download
python -m research.exploratory.pnt_phase_bins cache2 rebuilt2.json.gz --download --onset
```

[Reader](pnt_phase_bins.py) · [Scoring](pnt_persistence.py) ·
[Counts, operating points, support and daily breakdown](results/pnt_persistence_v2.json) ·
[Follow-up inputs](results/pnt_onset_bins_v1.json.gz) and [results](results/pnt_onset_v1.json) ·
[Tests](tests/test_pnt_persistence.py)
