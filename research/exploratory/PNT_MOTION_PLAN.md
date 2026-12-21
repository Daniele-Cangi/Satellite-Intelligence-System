# P2 · Relative position and time on a moving platform

21 December 2026. Historical out-of-sample qualification, no attack or
absolute UTC claim. Before measurement access we consulted the NCLT site,
paper, sensor specification and example reader. For the first archive
we hashed the compressed file, inspected filenames, field counts and the
README only. Never use fused ground truth, RTK errors, satellite products
or GPS fits to set the reference trajectory, time alignment or selection.

## Selection and reference

* Use all 27 sensor archives listed by the University of Michigan
  [NCLT project](https://robots.engin.umich.edu/nclt/), in fixed order
  below. Rows define training, test A and test B. No replacement.
  Cache bytes only until scoring code is committed. Hash before decode.
  Three transport attempts per file. Preserve errors and unsupported
  days. Document technical corrections and prior exposures.

```
2012-01-08 2012-01-15 2012-01-22 2012-02-02 2012-02-04 2012-02-05 2012-02-12 2012-02-18 2012-02-19
2012-03-17 2012-03-25 2012-03-31 2012-04-29 2012-05-11 2012-05-26 2012-06-15 2012-08-04 2012-08-20
2012-09-28 2012-10-28 2012-11-04 2012-11-16 2012-11-17 2012-12-01 2013-01-10 2013-02-23 2013-04-05
```

* Admit only odometry_mu_100hz, wheels, kvh, gps and gps_rtk CSVs.
  Use the computer's published microsecond time axis and odometry clock
  extent. No fit of GNSS-derived time, scale, heading or position.
  Use local horizontal displacement magnitude over 10 s at 15 s integer
  UTIME grid starts. No absolute origin or yaw needed. Independently
  integrate wheel speeds along the KVH heading. These computations share
  sensors. Check continuous support and ≤2 m agreement with the published
  local odometry. Include ±1 s timing stress at each endpoint. Neither
  control establishes a traceable acquisition time or bounds odometry drift.
* Primary target is Garmin. Repeat with NovAtel as target. Neither is
  truth. Admit finite mode 2 or 3 fixes, nearest to each integer second
  within 0.55 s, no duplicated samples in scores or reused outcome
  endpoints. For labels, compare target displacement at seconds 0 and
  10 with odometry at the reported target times, with the other receiver
  completely excluded. Movement requires reference displacement ≥5 m.
  Stationary-like displacement ≤1 m is separate, not evidence of no
  motion along a closed path. Require consistent classes across timing
  offsets and reference estimates. A large anomaly proxy requires a
  discrepancy >10 m throughout. A consistent control requires ≤3 m
  throughout. Everything else stays ambiguous or unsupported.
* Scores use only seconds 1–9, disjoint from target endpoints. Use
  maximum horizontal receiver separation versus largest one-second
  target-only step. Require ≥7 distinct interior seconds for both
  receivers on matched support and ≥5 consecutive-second transitions
  (not necessarily contiguous). Also measure local coverage alone.
  Outcomes and scores share the target stream but no exact samples.
  This tests association with displacement errors, not causal detection
  or independent fault attribution.

## Assessment

Compare moving anomalies against consistent real movement. Calibrate
each strict > threshold on the higher 99th percentile of matched
training controls. Require ≥100 training controls. Report held-out
support, alerts and misses by window and session, ambiguous outcomes,
worst session, original 100 m cutoff and a retrospective equal 1%
control-alert comparison with fractional ties. Never deploy a cutoff
derived from the test set. Preserve stationary-like and intermediate
counts separately. Repeat with nominal timing only. Cases invisible
to a displacement-magnitude test include a constant offset or a change
of direction alone.

For a consistent advantage with the primary target and timing stress
require, in **each** test group, ≥30 matched moving anomalies on ≥3
sessions, ≥300 matched moving controls, ≥70% paired coverage of both
eligible moving classes, ≤1.5% paired control alerts, and higher
sensitivity than the local step at both frozen and matched operating
points. Do not select receivers or groups by results. Treat sessions as
clusters and show sensitivity to deleting one session. No independent
population coverage, security qualification or transfer to JammerTest.
