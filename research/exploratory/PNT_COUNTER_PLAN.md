# P2 · Independent hardware timing reference

Historical control on the [IN2P3 measurements](https://indico.in2p3.fr/event/33794/)
from [the synchronization study](https://arxiv.org/abs/2407.20825).
The counter compares the free-running rubidium PPS with UTC(OP).
A separate Septentrio times that clock against GPS. Both channels share
the rubidium standard. The dataset removes both initial offsets.
No transfer to other hardware, campaigns or clock scales.

We read the published study and reader, hashed the original CSV and
inspected labels and time axes only. There are 2,835,454 counter samples
at a constant published step near 1.004824 s and 3,025 receiver epochs,
usually 960 s apart. No inspection of recorded phase values before this
plan. The counter axis raises an association question for 1 PPS data.
Use the published elapsed times and report a sensitivity using sample
number as seconds. Neither reconstruction certifies individual edges.

* Evaluate every 960 s from elapsed day 1 through the common support of
  both counter time hypotheses. Train through day 7 exclusive, test
  from day 7 to 19 exclusive and from day 19 onward. Interpolate the
  counter linearly without extrapolation. Keep gaps over 2 s unsupported.
* Predict the counter reading using only prior receiver data available
  with a conservative assumed reporting delay of 960 s. No counter
  readings in estimator fitting. Compare no correction, latest reported
  value, rolling linear extrapolation over 6 h (primary) and 24 h. Use
  physical elapsed times and at least 75% of nominal history in each
  rolling interval. Repeat with a 1,920 s delay. No real-time latency
  guarantee. No external correction of the shared initial epoch.
* For identical supported targets report median, 95th percentile and
  maximum absolute residual in ns and exceedance of each training
  higher 99th percentile. Check whether 6 h improves median and p95
  against persistence on both test intervals under all assumptions.
  No clean-event or attack labels. Exceedance is not a false alarm
  estimate. No new parameter selection from test errors.
