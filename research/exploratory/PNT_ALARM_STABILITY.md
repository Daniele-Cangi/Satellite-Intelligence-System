# P2 · Can a quieter alarm still see a sustained anomaly?

**21 December 2026, exploratory.** Updating the reference too quickly can
hide the signal we want to measure. A conservative two-hour rank rule
takes the combined Hel score from 4.361% to 1.127% alerts on matched
solar-quiet tags. On the historical radio episodes the corresponding
regional rule recognizes only 18 of 112 paired high tags, versus 62 for
a fixed threshold. Allowing a 30-minute delay in updates restores 61
detections but triples quiet alarms. No method is promoted to deployment.

[Scoring](pnt_alarm_stability.py) · [Input processing](pnt_stability_inputs.py)
· [Retained inputs](results/pnt_stability_scores_v1.json.gz)
· [Results](results/pnt_alarm_stability_v1.json)
· [Original admission rule](results/pnt_alarm_strict_v1.json)
· [Historical replay](pnt_solar_transfer.py) and [results](results/pnt_solar_transfer_v1.json)
· [Tests](tests/test_pnt_alarm_stability.py)
· [Search for independent attack timing](PNT_TIMING_SOURCES.md)

## Data and access order

* Reuse the [Hel and San Vito inputs](PNT_HEL_BACKGROUND.md), including
  [Marek Przyborski's 2025 derived deviations](https://doi.org/10.5281/zenodo.22092085)
  (CC BY 4.0). Both instruments share one observatory. Their underlying
  rolling reference includes future days. Their scores cannot be used to
  demonstrate a real-time detector.
* We chose BOR1 (Poland), WARN (Germany) and ONSA (Sweden) from the
  [EUREF EPN archives](https://epncb.oma.be/_networkdata/data_access/dailyandhourly/datacentres.php)
  after checking file listings. Before reading new station values, working
  notes specified 2025 days congruent to 1 or 4 modulo 7, no replacement,
  GPS S1C, common support, the three initial methods and a numerical step.
  This samples two fixed weekdays, not a random year. The 315 daily
  [BEV files](https://gnss.bev.gv.at/at.gv.bev.dc/data/obs/2025/)
  total 1,365,070,870 bytes. URLs, SHA-256, native counts, per-tag support
  and derived scores are in the compressed inputs. No raw files are shipped.
* Follow the [five-minute GPS fade](PNT_SOLAR_RADIO.md) for S1C only,
  using at least four GPS satellites with six prior readings each in
  the preceding ten slots. For each receiver, subtract its Q1 paired
  quiet median and divide by 1.4826 times its Q1 paired quiet MAD.
  Score Hel using negative deviations. For the combined score use the
  median of three standardized EPN stations or the mean of two at Hel.
  Require all instruments in each group even for local comparisons.
* Four WARN files initially failed the strict event rule (days 32,
  218, 288 and 326). Each contains a single flag-4 GLONASS slot or
  code/phase header change before the study window. The revised S1C reader
  admits only these two types of single-record GLONASS header update.
  The code-range reader remains strict. With the four days excluded,
  the 28-day EPN combined fraction is 311/32,591 (1.013%). Including them
  gives 337/33,899 (0.994%). Both runs are retained.
* Use 08:00:30 through 14:00:00 GPST, 30 s slots. The [RSTN](https://www.ncei.noaa.gov/products/space-weather/partners/arfl-products-data)
  San Vito quiet label at UTC = GPST − 18 s requires 21 centred bins
  with at least 27 valid seconds each and all maxima below 500 SFU.
  This is a retrospective proxy. Local interference, multipath, propagation
  and receiver changes can remain. We use “quiet alarm” for a positive
  decision conditional on that label. A true benign false-positive rate
  requires an independently verified benign setting.
* Days 1–90 calibrate. Days 91–97 are excluded from evaluation.
  Evaluation covers 98–181, 182–273 and 274–365. Hel ends on 25 October,
  with only 118,080/192,960 requested evaluation tags observed and
  108,437/178,638 quiet tags available. EPN covers all 55,440 requested
  evaluation tags on 77 sampled days, including 51,651 quiet.
  The two groups differ in sampling, measurement and geography. Results
  within a group are paired. A between-group difference cannot isolate
  the value of geographic separation.

## Alarm rules

For a nominal 1% threshold the original rule alerts strictly above the
(1 + floor(n/100))th largest reference score. Ties are conservative.
All short histories restart daily and require the first 240 slots to
elapse. They use no contemporaneous radio labels. Reference windows
always exclude the current tag.

1. **Fixed** uses Q1 paired quiet scores.
2. **28 days** (`monthly`) recalibrates each day on quiet scores from
   D−35 to D−8 inclusive, requiring three represented days and 1,200
   tags. This leaves seven full days between reference and evaluation.
   Old evaluation days can subsequently be calibration observations.
3. **Two hours** uses the preceding 240 slots, requiring 180 valid.
4. **Rank limit**, added after the initial results, requires
   1 + count(past ≥ current) ≤ floor((n+1)/100). With 240 exchangeable,
   continuous past values the original rule would accept 3 of 241 ranks
   and this one 2 of 241. Serial dependence and ties preclude an exact
   operational guarantee.
5. **Centred** subtracts the preceding two-hour median, then applies
   a fixed Q1 threshold calibrated on those residuals.
6. **Guarded** uses the oldest 180 of the preceding 240 slots, requiring
   all 180. Skipping the most recent 30 minutes tests whether an ongoing
   change contaminates the reference. Centring and guarding were also
   post-hoc responses. The guard has the same duration as the synthetic
   step, a deliberate advantage in that test.

## Measured quiet alarms

Entries are percentages. Within each group the three columns are the
three evaluation periods. Pooled rates weight each paired tag equally.
The common intersection contains 67,347 tags at Hel on 155 days and
33,899 EPN tags on 77 days. Full available scores including warm-up
where possible are reported separately in the JSON.

| Combined rule | Hel early / summer / late | Hel pooled | EPN early / summer / late | EPN pooled |
|---|---|---:|---|---:|
| Fixed | 7.209 / 2.302 / 0.028 | 4.361 | 0.680 / 0.648 / 0.613 | 0.646 |
| 28 days | 0.950 / 0.021 / 0.093 | 0.491 | 1.020 / 0.864 / 1.099 | 0.994 |
| Two hours | 1.865 / 1.445 / 1.012 | 1.583 | 1.265 / 1.106 / 1.270 | 1.212 |
| Rank limit | 1.377 / 0.986 / 0.659 | 1.127 | 0.727 / 0.726 / 0.929 | 0.796 |
| Centred | 3.828 / 2.658 / 0.297 | 2.858 | 0.821 / 0.726 / 0.673 | 0.737 |
| Guarded | 3.455 / 2.444 / 0.947 | 2.704 | 1.105 / 1.080 / 1.270 | 1.153 |

**Proximity to 1% and stability are distinct.** On EPN the 28-day
rule reduces the worst period error from 0.387 to 0.136 percentage
points, but produces more alerts and a wider range than the fixed
rule. Individual 28-day rates range from 0.876% to 1.159%. On full
available tags the combined fixed and 28-day rates are 318/51,651
and 505/51,651. At Hel the original fixed result is still 5,332/108,437
(4.92%). The different paired denominator explains the 4.361% above.

On matched Hel tags the fixed rule yields 2,937 alerts in 709 runs.
The two-hour method reduces alert tags to 1,066 but increases runs to
775. The rank limit gives 759 in 586 runs. A run ends on a gap,
a non-quiet label, a negative decision or a day boundary. These runs
are not independent incidents. The worst daily quiet fraction under
the rank limit is 6.61% versus 87.24% fixed. The 28-day rule still
reaches 33.26% on its worst day. No binomial precision is inferred.

## Numerical persistence test

Add 3 standardized units to the final score for the 60 samples starting
at 10:00:30 GPST on completely quiet, paired blocks. This deliberately
changes **scores only**. It simulates neither an RF emitter nor loss of
tracking. The threshold history sees the altered scores, as it would
see any prior measurement. Each block is a separate trial. Later days
are not recalibrated on injected values.

| Rule | Hel first / last out of 87 | EPN first / last out of 39 |
|---|---:|---:|
| Fixed | 71 / 67 | 38 / 38 |
| 28 days | 18 / 16 | 38 / 39 |
| Two hours | 77 / 6 | 38 / 0 |
| Rank limit | 75 / 6 | 37 / 0 |
| Centred | 80 / 71 | 38 / 38 |
| Guarded | 76 / 77 | 37 / 37 |

These counts include pre-existing alerts. For example, without the
step the Hel rank limit already fires on two first and two last tags.
All unmodified counts are retained. The test suggested checking whether
adaptation also suppresses measured high-flux responses.

## Retrospective physical cross-check

We re-read two extra hours before the original three-hour windows of
the five [exposed solar events](PNT_SOLAR_RADIO.md), for D and D−1.
Every used source digest and every overlapping GNSS score and radio
label must agree with the original report. The additional history is
for warm-up only. Preserve the dual-band regional median and both
D−1 local choices. Refit fixed and centred thresholds on the original
D−1 quiet window. The 28-day method is unavailable on these short
recordings. No substitute history was used.

Nine region-days retain 112/160 requested high tags. Requiring all
methods and both selected sites leaves 1,158 common quiet tags instead
of 1,273. The first two numeric columns are actual threshold transfers
for the regional median. The last three are **retrospective sensitivities**
at exactly 1% expected quiet positives per region-day. We rank signed
distances above each method's boundary and use the original fractional
tie rule. This diagnostic adjusts the threshold after seeing the quiet
distribution and cannot provide an online guarantee.

| Rule | Network hits / 112 | Quiet alarms / 1,158 | By coverage | By elevation | Network |
|---|---:|---:|---:|---:|---:|
| Fixed | 62 | 6 | 52.68% | 57.14% | 56.25% |
| Two hours | 25 | 14 | 23.35% | 23.35% | 25.00% |
| Rank limit | 18 | 11 | 15.38% | 18.06% | 17.86% |
| Centred | 62 | 8 | 52.68% | 57.14% | 56.25% |
| Guarded | 61 | 18 | 52.61% | 58.86% | 52.68% |

The rapid rank rule suppresses measured responses even at the same
retrospective false-positive fraction. A more stable quiet fraction
alone is insufficient. Neither the 28-day EPN result nor a low rate
at Hel establishes a reliable local attack alarm. The five dates were
already used for development, include source disagreement, and measure
external solar flux, not receiver harm. The two 2025 groups use different
observables from this regional check. P2 physical attack qualification
and prospective P3 remain open.

## Reproduction

Use Python 3.13 and `requirements-positioning.txt` from the repository root.
The retained inputs alone reproduce both 2025 comparisons offline.

```console
python -m research.exploratory.pnt_alarm_stability repeated.json
python -m research.exploratory.pnt_alarm_stability strict.json --strict
python -m pytest research/exploratory/tests/test_pnt_alarm_stability.py -q
```

For raw reproduction use the HEL and SOLAR download instructions in
[the Hel report](PNT_HEL_BACKGROUND.md) and [the solar report](PNT_SOLAR_RADIO.md).
Download the 315 BEV inputs to a new directory. Do not overwrite
the archived results if a source changes.

```python
import gzip, hashlib, json
from pathlib import Path
from urllib.request import urlopen
from research.exploratory.pnt_stability_inputs import OUTPUT

root = Path("EPN")
root.mkdir()
for row in json.loads(gzip.decompress(OUTPUT.read_bytes()))["epn"]:
    with urlopen(row["url"], timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(row["url"])
    (root / row["url"].rsplit("/", 1)[1]).write_bytes(data)
```

```console
python -m research.exploratory.pnt_stability_inputs HEL EPN scores.json.gz
python -m research.exploratory.pnt_alarm_stability from_raw.json --scores scores.json.gz
python -m research.exploratory.pnt_solar_transfer SOLAR historical.json
```

Compare decoded JSON objects rather than gzip headers. Platform-specific
roundoff may differ. The EPN collector records unavailable and rejected
files. Check the inventory before interpreting any partial replay.
