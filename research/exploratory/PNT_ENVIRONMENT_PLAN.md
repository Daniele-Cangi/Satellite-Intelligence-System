# P2 · Independent indoor and outdoor sessions

After the [chamber study](PNT_LOCAL_TIMING_PLAN.md) showed exclusively
out-of-range temperature at evaluation and worse absolute errors for two
nodes, test a simple support rule. Use the same public revision and all
three node logs from both other sessions. Before this commit only directory
metadata and masked format checks on the first 25 kB of node 1 of each
new session were used. No temperature, drift or error used in selection.
These sessions share equipment or methods and cannot establish population
performance. No claim that every temperature change is the cause of an
individual timing excursion.

This commit fixes [inputs and scorer](pnt_environment.py). Same intake,
clock order, slope and exclusion rules. Use bins 0–1799 to fit the median
and quadratic models, 1800–2399 for each model's higher 99th percentile
of absolute error, and all later bins to test. Third method uses quadratic
only within the observed training temperature range, otherwise the training
median. Require 300, 100, 300 admitted bins and full rank. No replacements.
Keep failures and missing bins. Compare test mean absolute error and count
of strict exceedances for all methods. Require lower error than constant
and ≤1.5% test exceedances for the bounded method on all six sessions for
consistent benefit. No GNSS false alarm assertion. The two-module spatial
analysis of already exposed JammerTest files remains exploratory.
