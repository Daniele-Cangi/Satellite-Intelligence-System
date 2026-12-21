# P2 · Persistent local disagreements and thermal clock drift

**21 December 2026. Historical qualification.** In one logged field test,
two receiver modules on the same host disagree by more than 100 m for
18 consecutive minutes. The run is sensitive to the distance threshold.
The host timestamp is distinct from the position output, but its clock
and latency have no established error bound. In separate thermal records,
extrapolating a temperature curve can increase synchronization error.
Neither result qualifies absolute GNSS time, establishes the true position
or advances P2 to physical attack validation.

[First analysis plan](PNT_LOCAL_TIMING_PLAN.md) ·
[Environmental follow-up plan](PNT_ENVIRONMENT_PLAN.md) ·
[Tests](tests/test_pnt_local_timing.py) ·
[Previous source review](PNT_TIMING_SOURCES.md)

## Timing evidence

* **Event boundaries.** Use the [Jammertest 2025 organizer logs](https://www.jammertest.no/previous-jammertests/)
  with explicit Z times, including the actual [area 1 entries](https://www.jammertest.no/content/files/2026/05/jammertest_2025_log_test_area_1.csv).
  These are external to our receiver analysis. A logged test interval
  does not guarantee uninterrupted RF exposure or a uniform effect.
* **Receipt time.** [SimulaMet GNSS NMEA Jammertest 2025](https://huggingface.co/datasets/SimulaMet/gnss-nmea-jammertest25/tree/5d85e0416cb661c27dd931ea84f094a8dcb6b6f4),
  Mekrache, Evang, Gomola and Cicic (2026), *GNSS Jamming and Spoofing
  Detection Using NMEA Data*, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  We derive minute summaries and distances from the two CSVs. The authors
  report two Sierra 7455 modules and a Linux node clock. Their
  [code](https://github.com/simula/icl-gnss26/blob/c08c4cf31e68001dc5ba16aa3cf6a2c19bbf41bc/utils.py)
  treats stored times as UTC and adds two hours to compare with local
  schedule times. Use stored UTC directly against Z times. The
  [area association](https://github.com/simula/icl-gnss26/blob/c08c4cf31e68001dc5ba16aa3cf6a2c19bbf41bc/const.py)
  supports the daytime subset only. The two evening windows are temporal
  overlaps with unknown site association.
* **Acquisition time.** No independent receiver time tag, oscillator
  discipline history, packet buffering bound, antenna baseline survey
  or independent position truth identified here. A one-second pairing
  check cannot repair a common host-clock offset. A related
  [timing paper](https://ieeexplore.ieee.org/abstract/document/11617613)
  explicitly studies untrusted local clocks. Its abstract does not
  establish a traceable reference for these files.
* **Benign drift experiment.** [Elsts et al. data](https://github.com/IRC-SPHERE/elsts2017-temperature-data/tree/2dc0ddc069673ec922438198282136cdae778c1a)
  and [paper, section IV](https://www2.compute.dtu.dk/~xefa/files/journal/2017_tii_temp.pdf)
  document sensor nodes in a temperature chamber and a separate coordinator
  outside. This is a relative TSCH synchronization reference and a documented
  thermal intervention. It is not a GNSS receiver or UTC reference. No
  license identified for republishing the raw logs. Retain derived statistics
  and hashes only. The indoor and outdoor sessions are environmental
  comparisons. We cannot assign every excursion to temperature.

## What the public GNSS export can measure

The [initial rules](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/759fd6b9c7ad3ec1816d1f0bd36a1bd628c5a0cc)
cover all 13 candidates. No substitutions. Across the 1,328,728 GPS rows
the only quality values are 1 (137,318), 2 (1,187,303) and 3 (4,107).
The lack of explicit zero-quality records makes fix loss unidentifiable.
A missing minute can also reflect export filtering or a transport gap.
We do not count gaps as lost fixes, benign time or recovery. The GPS GSV
summary uses the median across reported PRNs of the largest valid SNR
per PRN per host second, then the median across ≥30 seconds. GSV availability
is separate from position support. No raw receiver locations are retained.

* For the evening of 16 September, event 1.16.5 has 179/179 supported
  minutes on both modules. Both depart by >100 m from their own preceding
  median for 103 consecutive minutes, while their mutual separation never
  exceeds 6.74 m in the same-second minute statistic. Motion, common error
  and unknown exposure cannot be distinguished. No paired after-window.
* For 2.3.17 on 17 September, the organizer notes ambiguity with 2.3.16.
  There are only 117/179 paired minutes (65.4%). The longest individual
  departures are 54 and 52 minutes, with a paired peak of 99.89 m. No
  paired after-window. The partial observations cannot establish the
  absence of a persistent difference.
* Movement relative to an earlier position is not a local fault label.
  The visible effects can be shared or module-specific. Before/after
  windows may overlap other events or each other. Do not pool them into
  a false alarm denominator.

### Additional analysis after exposure

The [module comparison](pnt_module_pairs.py) uses median positions in each
host second for each module, spherical distance (radius 6,371 km, rounded
to centimetres), then the minute median where ≥30 seconds pair. The
sensitivity check takes the smallest distance from module 1 to module 2
at offsets −1, 0, +1 s with all three samples inside that minute, again
requiring ≥30 seconds. This changes support. The interior also removes
five full minutes at each boundary. All runs require strict >100 m.
Missing minutes break runs. Numbers in this table are minutes.

| Event | Paired / requested | Above 100 m | Longest | ±1 s check | Interior with ±1 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.16.5 | 179/179 | 0 | 0 | 0 | 0 |
| 2.1.9 | 14/19 | 0 | 0 | 0 | 0 |
| 2.1.10 | 9/14 | 0 | 0 | 0 | 0 |
| 2.8.2 | 14/14 | 14 | 14 | 14 | 4 |
| 2.2.2 | 8/14 | 0 | 0 | 0 | 0 |
| 2.3.11 | 10/14 | 0 | 0 | 0 | 0 |
| 2.3.17 | 117/179 | 0 | 0 | 0 | 0 |
| 2.5.22 | 2/24 | 1 | 1 | 1 | 1 |
| 2.5.25 | 10/34 | 10 | 10 | 6 | 2 |
| 2.5.6 | 0/14 | 0 | 0 | 0 | 0 |
| 2.5.15 | 14/14 | 8 | 8 | 8 | 3 |
| 2.5.16 | 18/24 | 3 | 3 | 1 | 1 |
| 2.5.26 | 24/24 | 22 | 18 | 18 | 13 |

Only 2.8.2 and 2.5.26 have both ≥80% paired coverage and a ≥10-minute
run. The first is too short to test ten interior minutes. For 2.5.26,
18 September, the 24 whole minutes start at 14:56 UTC. The preceding
30 paired minutes peak at 98.265 m, already near the cutoff. The longest
paired runs at 50, 100, 125 and 200 m are 24, 18, 2 and 2 minutes. At 100 m
individual departures from their own preceding medians last at most four
and zero minutes. This is additional disagreement information at a selected
threshold. Two co-hosted modules cannot demonstrate geographic network
benefit, assign the faulty module or validate an attack classifier.

## Thermal control and transport failure

Use inline temperature preceding the error report in log order, tagged
by the previous absolute slot number (ASN), with a 300-slot age limit.
The device's timing-error field `edr` is an estimate, not the oscillator's
free-running rate. Slopes in the tables are **microseconds of logged error
per 1000 slots**. The first experiment trains on the first 480 bins of
1000 slots, retaining only bins satisfying the synchronization exclusions,
count and span in the plan. Every test temperature lies outside the fit
range. Report mean absolute error (MAE) in the same slope units.

| Chamber node | Train / test bins | Training °C | Test °C | Median MAE | Quadratic MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 352 / 473 | 0.34–37.40 | 37.71–57.61 | 6.462 | 10.187 |
| 2 | 352 / 472 | −5.00–36.67 | 36.94–56.78 | 4.675 | 4.461 |
| 3 | 350 / 459 | 0.48–37.77 | 38.04–57.41 | 6.888 | 24.921 |

Two nodes worsen. The [next test](https://github.com/Daniele-Cangi/Satellite-RF-Observatory/commit/30d04a26f34b39429d15438e4a95124854b58f97)
uses all six indoor and outdoor logs, fitting each device independently.
Bounded uses the same quadratic within the training temperature range
and the median elsewhere. The next 600 bins after the 1800-bin training
period calibrate a strict upper 1% absolute-error threshold separately
for each method. The remaining bins test it.

All three outdoor files have a single backward ASN transition. The
[original results](results/pnt_environment_summary_v1.json) reject each
whole file. After exposure we split on each reversal without stitching,
refitting each segment from scratch. Hashes match the originals. All three
second segments stop before the test period (2149, 2147, 2159 requested
bins), so remain unsupported. Rows marked * below are the first segments,
exploratory only. No cause of the counter reversal is assumed.

| Session / node | In range / test | Median MAE | Quadratic MAE | Bounded MAE | Alerts median / quadratic / bounded |
| --- | ---: | ---: | ---: | ---: | ---: |
| Indoor 1 | 1314/2961 | 0.837 | 2.622 | 1.026 | 6 / 6 / 6 |
| Indoor 2 | 2101/2962 | 2.478 | 3.121 | 2.536 | 8 / 8 / 8 |
| Indoor 3 | 2869/2963 | 3.467 | 3.312 | 3.296 | 10 / 10 / 10 |
| Outdoor 1* | 180/3465 | 5.698 | 2719.563 | 6.232 | 66 / 3117 / 66 |
| Outdoor 2* | 172/3638 | 4.077 | 102.653 | 4.105 | 12 / 1773 / 12 |
| Outdoor 3* | 169/3649 | 4.212 | 67.948 | 4.221 | 10 / 1484 / 10 |

The extreme error is a property of the extrapolated prediction. Outdoor
node 1 trains at 24.28–28.19 °C and tests as high as 50.16 °C.
Bounding the model reduces exceedances from 89.96% to 1.90% there, still
above the 1.5% criterion. The simple median yields the same alert count
and lower MAE. The bounded method beats the median on only one indoor node.
No common improvement. Time bins are serially correlated, and the three
nodes share environmental and coordinator effects. No rate here is a
GNSS false-positive estimate.

## Reproduce

From the repository root with Python 3.13 and the positioning dependencies,
use the [local summaries](results/pnt_local_timing_v1.json.gz),
[environment bins](results/pnt_environment_v1.json.gz),
[separate outdoor segments](results/pnt_outdoor_segments_v1.json.gz)
and [paired minute series](results/pnt_module_pairs_v1.json) offline.

```sh
python -m research.exploratory.pnt_local_timing
python -m research.exploratory.pnt_environment
python -m research.exploratory.pnt_environment --split
python -m pytest -q research/exploratory/tests/test_pnt_local_timing.py
```

Tests recompute all event and thermal summaries, including
[local results](results/pnt_local_summary_v1.json) and
[outdoor segment results](results/pnt_outdoor_summary_v1.json).
Source URLs and SHA-256 values are in the compressed inputs. To rebuild
from original public archives into a separate directory, run

```sh
python -m research.exploratory.pnt_local_inputs cache local.json.gz --download
python -m research.exploratory.pnt_module_pairs cache/gps.csv > pairs.json
python -m research.exploratory.pnt_environment --cache cache --download --output environment.json.gz
python -m research.exploratory.pnt_environment --cache cache --split --output segments.json.gz
```

Omit `--download` for cached files. Compare source hashes before comparing
decoded JSON. Archive availability and transport retry logs can change.
The module comparison reads the retained event boundaries and the verified
GPS CSV. No underlying CSVs or raw device logs are distributed.

**Decision.** Retain this as evidence for relative spatial disagreement
and a separate thermal nuisance control. A defensible next comparison
requires an independently bounded acquisition clock, motion truth, original
no-fix records and documented benign periods for those same receivers.
The [recording criteria](PNT_P2_RECORDING_DECISION.md) and
[earlier persistence failures](PNT_PERSISTENCE.md) remain in force.
