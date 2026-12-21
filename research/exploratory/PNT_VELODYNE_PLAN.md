# P2 · Velodyne coverage and capture clocks

Historical exploratory study. See the [earlier laser study](PNT_LIDAR.md).
All GPS, wheel, gyro and planar results are exposed. We inspected planar
and GPS support counts at the start of each session. The first 10 windows
generally have good paired GPS support and little planar coverage. This
motivates a deliberate early-route challenge, not a random sample.
We inspected online format information and tar headers on four dates.
No new 3D points examined before this plan.

* Develop using the first two sessions (8 and 15 January 2012).
  Evaluate the previous A and B rosters in full, nine days each.
  No replacement. Work with the first 512 MiB of each compressed
  archive via HTTP Range, for up to 12 complete scheduled windows per
  session starting at index zero. Preserve every slot including
  unavailable, rejected, missing and incomplete windows. Three transfer
  attempts per range. Keep exact byte digests before measurement decoding.
  Bound local storage by streaming and dropping temporary downloads.
* Use only raw velodyne_hits.bin packets for 3D registration. Exclude
  synchronized clouds, GPS, fused SLAM, IMU, wheels and Hokuyo from
  fitting. Preserve the earlier host-time grid. Check motion estimates
  against odometry only after fitting. Retain the strict planar path
  where available and measure additions and failures separately. Test
  classification on the same receivers, endpoints and interior scores.
  No assertion that this selected sample is sufficient to estimate rare
  false alarm rates. Freeze implementation and quality screens before
  evaluation point access. No change to prior study outcomes.
* Audit the packet cadence against the recorded clock using the published
  firing interval, including gaps and discontinuities. Check whether
  independent hardware time is available for GPS fixes. Seek externally
  referenced public measurements separately. A laser clock cannot
  certify the latency of a GPS fix. No transfer of calibration across
  devices or sessions. No attack or phase promotion claim.

## Freeze after two development prefixes

We inspected packet timing, individual development fits and agreement
with previous odometry. Thirteen of 24 paths pass the selected screen.
Both development requests succeeded on the first attempt. No A or B
points accessed. Preserve complete 100 ms sweeps centered every 400 ms
from −2 to +12 s, at least 90 packets, both ends reached within 10 ms,
and at least 100 points after thinning. Use rigid 6-DoF point-to-plane
ICP with a preceding-laser-step prior. Require ≥120 inliers, minimum
translation information ≥5 on every link, speed ≤2.1 m/s, lateral and
vertical magnitudes ≤0.50 and ≤0.55 m/s, adjacent velocity change
≤1.1 m/s throughout. No correction with another sensor.

Report additions over strict planar coverage in each group and agreement
with the old nominal wheel/inertial midpoint on additions. Seek gains in
both groups with at least 20 additional comparable moving paths each,
median absolute difference ≤1 m and p95 ≤3 m. These are exploratory
engineering screens. Also report the full archive denominator. Use the
prior antenna labels, frozen score thresholds and retrospective 1% ranks
on the union, with nominal, ±250 ms and ±1 s endpoint grids. No claim
of stable discrimination from these small route prefixes.

Check absolute differences from 100 × 552.96 µs on disjoint 100-link
blocks with each increment within half a period of nominal. Count all
other increments and lost blocks separately. The host clock is used to
identify gaps. This is a cadence consistency check, not an external
measurement of GPS acquisition time.
