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
