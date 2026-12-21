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
