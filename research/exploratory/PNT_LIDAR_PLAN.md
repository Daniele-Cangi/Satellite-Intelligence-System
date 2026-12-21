# P2 · Laser trajectory and time alignment

21 December 2026. Historical qualification on the [NCLT roster](PNT_MOTION_PLAN.md).
GPS, inertial and wheel records and prior outcomes are exposed. All 27
Hokuyo archives are new to this analysis. No selection by GPS discrepancy.
Archive order, nine training sessions and two test groups of nine are
unchanged. No substitutions. Use first nine for engineering development,
including laser measurements, before freezing code and criteria on A and B.
Inspect only listings, format, member names, byte counts and hashes on
the latter until then. Three attempts on I/O failure, hashes before
decode, retain missing and rejected cases. Log any repairs and exposures.

* Reconstruct short planar paths from 30 m scans alone, without any GPS,
  odometry, wheel, gyro, fused pose or receiver-derived initial estimate,
  constraints, alignment or selection. Use sensor times and fixed host
  window boundaries. Check displacement against the prior wheel/inertial
  reference only after laser estimation. Keep weak geometry and gaps visible.
* Reduce the measurable sampling mismatch by pairing the high-rate
  receiver directly to the lower-rate tags rather than rounding both
  separately to integer seconds. Report timing distributions on common
  support and lost availability. Relate laser times to the actual fix
  times and separately test timing perturbations. No claim that sample
  separation is an acquisition latency bound or that UTC is traceable.
* Scores remain interior to each ten-second interval. Compare divergence
  against the larger of the two individual local steps, including the
  equal 1% retrospective control comparison and training-frozen thresholds.
  Use laser displacements at the endpoints for single-discrepancy vs
  consistent movement, plus separate ambiguous, shared and unsupported
  windows. Results are dependent across time. This does not provide
  independent attack labels or a surveyed trajectory.

## Implementation freeze before laser access on A and B

All 27 transfers succeeded. On the first nine sessions we inspected raw
scans, experimented with laser quality cutoffs against the older motion
estimates and checked paired support, classifications and timing. Multiple
cutoffs were tried. Even many inliers could accompany a badly underestimated
displacement. In development the unfiltered laser movement subset had
563/2579 disagreements over 3 m with the older reference midpoint
(before lever correction). The chosen screen reduced that to 1/510,
at considerable cost in coverage. This is development, not replication.
Using antenna offsets and the new pairing gave 173 training controls.
The turn-loss minimum was at zero lag. No GPS-derived calibration.

* Take the nearest 30 m scan within 60 ms of each 200 ms target from
  -2 to +12 s, inclusive. Use all 71 or declare a gap. Apply the fixed
  point-to-line estimator in pnt_lidar_scan.py. Restart each window.
  Require all 70 links to have at least 10 inliers and translation
  strength at least 0.50. Require 90th percentiles below 0.40 m/s for
  adjacent local velocity changes and 0.24 m/s for absolute lateral
  speed corrected for the laser's forward offset. Repeat at 0.60 and
  0.36. Compare strict laser body movement ≥5 m to the older reference
  midpoint on the integer grid, no conditioning on GPS or agreement.
* Compare unsigned one-second laser turns ≥0.15 rad with gyro increments
  on a -500…500 ms grid every 25 ms, with both nearest KVH samples
  within 30 ms at every lag. Minimize median absolute difference on
  training, ties towards zero. Check transfer of that lag. No retiming.
* Keep both original GPS endpoint fixes. Pair each interior NovAtel
  tag with its nearest Garmin record within 110 ms, strictly inside
  the Garmin endpoints. Preserve mode, duplicate and support rules.
  Score both methods only on common valid seconds within each method.
  Compare time separation on the same supported windows and seconds,
  and repeat discrimination with the old and new associations on
  common windows. No interpolation of receiver coordinates.
* Interpolate the laser-derived antenna paths at each receiver's own
  tags. Use Table 4 planar offsets in the inverted laser frame. Primary
  analysis is nominal. Repeat with independent endpoint shifts from
  {0, ±250 ms} and {0, ±1 s}. Require both displacements ≥5 m,
  discrepancy >10 m or consistency ≤3 m throughout each envelope.
  A positive has exactly one discrepancy with the other consistent.
  Controls require both consistent. Retain all other cases separately.
* Apply the prior higher 99th percentile cuts with strict exceedance
  when ≥100 training controls and retrospective 1% randomized-tie
  comparison separately per test group. Report day omissions. Require
  lower median and p95 tag separations in both groups for a sampling
  improvement. For a stable discrimination advantage require ≥100
  controls and ≥20 paired single discrepancies in each test group,
  strictly more expected detections in each group and every one-day
  omission, at nominal and both timing stresses. These are exploratory
  screens. No phase gate or independent fault attribution.
