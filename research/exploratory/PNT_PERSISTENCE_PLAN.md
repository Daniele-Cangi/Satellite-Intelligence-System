# P2 · Nordic carrier variability, historical holdout

21 December 2026. Selection before opening these measurements. Exploratory
qualification, no prospective confirmation or operational change. The prior
[alarm comparison](PNT_ALARM_STABILITY.md) exposed 2025 Hel and EPN scores
and selected historical solar cases. Development checked 2025-01-01
BOR1/WARN/ONSA and GFZ, the three new sites' 2025-01-01 headers, a Gaussian
smoke test (seed 42) and 2024 directory listings. May and October 2024 were
chosen for known large storms. This deliberately enriched sample cannot
estimate deployment prevalence. No 2024 measurements or GFZ series from
these windows were read in this design step.

* The same commit fixes [sources and feature](pnt_phase_bins.py),
  [parser](pnt_observation_pairing.py) and [analysis](pnt_persistence.py).
  Use KIR0, SOD3 and KEV2, 15 calibration days from 16 April and 16 September
  respectively, then all days 1–20 May and 1–20 October. No replacements.
  Acquire each file up to three times on transport errors, hash before decode.
  Retain failures, counts, derived bins and source receipts. Engineering repair
  only with access and impact documented. Unusable labelled blocks stay missing.
* Use GPS L1C/L2W geometry-free changes (mm per 30 s). Within UTC five-minute
  bins take per-satellite MAD (at least seven adjacent differences), then
  median over at least four satellites. Exclude flagged phase, no interpolation.
  GPST minus 18 s, last bin one sample shorter. Standardize log1p(mm) per
  station by median and 1.4826 MAD on common definitive Kp ≤ 2 calibration
  data only. Compare the median network against each station on common support.
  GFZ Kp is independent magnetic context, no individual GNSS fault label.
* Fixed, prior two-hour median (expanding at startup) and gated residual
  all score the last three bins' median, starting at bin four after reset.
  Reset daily and on gaps. Update gated baseline by 0.16 times the residual
  clipped at ±1 after scoring, hold at ≥1.75 until ≤0.75. Fit each threshold
  separately on calibration Kp ≤ 2 at the higher 99th percentile, strict >.
  All intervening bins update state without labels. No tuning after access.
* Primary physical comparison in **each** window requires ≥90% support in
  quiet and severe tails, ≥360 quiet and ≥36 late severe supported bins,
  gated quiet occupancy ≤1.5%, late gated occupancy higher than moving
  and at most 5 percentage points below fixed. Late means last hour of each
  Kp ≥ 7 three-hour block. Separately require gated to beat moving at equal
  1% empirical quiet occupancy by retrospective ROC interpolation. Compare
  network to all sites there too. Never deploy that evaluation-derived cutoff.
  Report daily quiet counts and each severe block. Correlated bins and
  neighboring blocks are not independent replications. No significance claim.
* Separate numerical control on the network score for every test day,
  +5 from 12 to 15 UTC versus a linear rise from zero at midnight to the
  same plateau, both ending at 15. Measure on quiet tags, report early,
  late, rise and recovery. Require ≥36 supported late quiet points per
  window, gated ≥80% on the step and ≤10% on the ramp in the final hour.
  The shape is known only here. Neither this control nor a storm can prove
  local attack sensitivity or calibrate a verified benign false alarm rate.
* Evaluate both windows once as a batch. Keep all outcomes even if the
  comparison fails. The entire batch becomes exposed for future work.
