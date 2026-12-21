# P2 · Bounded suspension on rapid onset

21 December 2026. A second question after the two [2024 windows](PNT_PERSISTENCE_PLAN.md)
became exposed. Keep those failures. Does requiring a rapid onset and
limiting adaptation suspension distinguish a three-hour plateau from a
slow rise of the same amplitude? Also test what happens after expiry.

## Development only

The 2024 gated detector retained 132/132 and 96/96 late step bins but
alarmed on 60/132 and 60/96 late ramp bins. Add a second condition for
freezing, requiring the last three-bin median to exceed the median of
the previous six by at least 2.5 standardized units. Keep the 1.75
residual gate and 0.75 release. Development variants on the exposed 2024
scores, in order, below. All retained every late step bin.

| Variant | Quiet alarms May / Oct | Severe late May / Oct | Numerical late ramp May / Oct |
| --- | --- | --- | --- |
| Rapid onset 2.5 | 24 / 44 | 80 / 37 | 26 / 0 |
| Rapid onset 3.5 | 24 / 44 | 80 / 37 | 26 / 0 |
| 2.5 with median of first three on restart after gap | 24 / 44 | 80 / 37 | 26 / 0 |
| 2.5 with expiry after 36 bins | 24 / 44 | 56 / 24 | 2 / 0 |
| Denominators | 2943 / 2597 | 144 / 96 | 132 / 96 |

Use the last variant for a new test. Resume learning after 36 bins unless
another qualifying rapid onset renews the hold. Release earlier when
residual ≤0.75. This time scale was selected on development data to protect
three hours. The cost in longer episodes matters.

## Before new measurement access

* Same sites, GPS fields, GFZ labels, acquisition, hash and retry rules,
  eligibility, calibration, support minima, metrics, matched comparisons
  and joint criteria as the [first plan](PNT_PERSISTENCE_PLAN.md), using
  the corrected phase reader. Replace gated by onset as the primary method,
  retaining fixed, moving and gated as comparators. Additionally report
  the sixth hour of a +5 step from 12 to 18 UTC, quiet tags only,
  descriptively, without changing the prior three-hour criterion.
* New 15-day training periods from 1 April 2023 and 17 October 2025,
  then test 16 April–5 May 2023 and 1–20 November 2025. Known storm
  periods, same stations, temporal holdout only. The previous P2 studies
  used other European receivers in 2025. Only directory listings were
  consulted for these new Nordic inputs. No inspection of these files or
  corresponding Kp values in this development. No substitutions.
* This commit fixes the implementation and both periods, to be assessed
  together. Do not select follow-up cases by results. No promotion on
  failed conditions. Keep all support and negative outcomes.
