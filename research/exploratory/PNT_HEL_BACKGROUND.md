# P2 · Independent radio checks and background drift at Hel

Two limitations of the [five-event comparison](PNT_SOLAR_RADIO.md)
matter for a diagnostic. A single radio measurement can be misleading.
A threshold calibrated on one season may generate many more alarms in
another. This exploratory follow-up keeps the original scores and failures.

[Analysis](pnt_hel_background.py) · [Data inventory](inputs/pnt_hel_sources.json)
· [Derived results](results/pnt_hel_background_v1.json)
· [Tests](tests/test_pnt_hel_background.py)

## How many historical high labels have a second measurement?

We looked for another [RSTN telescope](https://www.ncei.noaa.gov/products/space-weather/partners/arfl-products-data)
with plausible daytime overlap. We used the same GPS to UTC offsets,
30 s bins, minimum 27 valid seconds and median ≥10,000 SFU at 1415 MHz.
No shift search or rescaling. This is a post-hoc check of high tags only.
The secondary series do not certify every quiet label.

| Date | Original high | Additional telescope | Measurable | Also high |
|---|---:|---|---:|---:|
| 2006-12-06 | 32 | Palehua | 30 | 21 |
| 2011-03-07 | 2 | Palehua year directory unavailable | 0 | 0 |
| 2011-09-24 | 17 | San Vito | 15 | 12 |
| 2012-03-04 | 27 | Sagamore Hill and Learmonth | 23 | 0 |
| 2017-09-06 | 2 | Learmonth, no Sagamore Hill file for the date | 0 | 0 |

Of 80 primary high tags, 33 cross the same threshold elsewhere, 35 have
a measurable second value below it, and 12 lack a usable second value.
In March 2012 the second station starts shortly before the episode. Its
largest available paired median is 766.5 SFU. Learmonth coverage ends
before the high intervals in both 2012 and 2017. Instrument saturation,
pointing, local conditions and timing remain possible contributors.
Failure to corroborate a threshold is not proof of no solar emission.

Restricting *only* the high labels to the 33 with corroboration gives
these matched 1% site-tag sensitivities. The v1 quiet and calibration
records are unchanged within each contributing site-date.

| Field | Paired high | Local | Combined |
|---|---:|---:|---:|
| S1 | 227 | 40.80% | 45.37% |
| S2 | 194 | 50.17% | 56.19% |
| Dual | 194 | 51.86% | 61.86% |

Only two exposed episodes contribute. This subset drops the unsuccessful
March 2012 case and cannot replace the original comparison or establish
generalization. The reference measures the source, not local GNSS harm.

## Does a 1% threshold transfer across 2025?

[Marek Przyborski, Hel Peninsula Observatory, DOI 10.5281/zenodo.22092085](https://doi.org/10.5281/zenodo.22092085)
(CC BY 4.0) provides two co-located receivers in Poland. We use the
derived GPS L1 C/A top-signal deviations, not the catalogue of 229
episodes computed from the same measurements. No raw receiver data or
independent attack truth are included. The two instruments share a site.
Their average tests repeatability and threshold transfer, not geographic
network benefit.

We specified the window, splits, direction and target levels in working
notes after inventory and before reading GNSS deviations. This is exploratory,
without a prospective seal. The source uses a rolling sidereal reference
with neighbouring days on both sides, so scores are inherently retrospective.
Instrument 1 has 261 dates, instrument 2 has 292. They share 259, and both
end on day 298 (25 October). We request all 365 days without replacement.

* Use 08:00:30 through 14:00:00 GPST inclusive, every 30 seconds. Apply
  the original San Vito quiet rule and high rule at UTC = GPST − 18 s.
  Require the correct date and padded 07:54–14:06 UTC window for radio rows.
  Some files include the previous evening. Oversized records at 07:45 on
  19 May and one NUL-prefixed record at 03:50 on 21 July are outside this
  window. In-window records must pass the original strict reader.
* On paired quiet days 1–90, centre negative deviations by each receiver's
  median and divide by 1.4826 times its median absolute deviation. Compare
  both scores and their average. Fix each threshold at the descending quiet
  order statistic indexed from zero by floor(0.01 × calibration count).
  Alert only strictly above. Leave days 91–97 as a buffer because of
  centred smoothing. Evaluate days 98–365 with no adjustments.
* Also measure retrospective detection at exactly 1% expected quiet alarms
  and retain nested 3,000 and 1,000 SFU checks. Missing detections without
  paired coverage have no assigned class.

| Days | Paired days | Paired quiet tags | Receiver 1 alarms | Receiver 2 | Average |
|---|---:|---:|---:|---:|---:|
| 1–90 calibration | 88 | 58,858 | 588 | 588 | 588 |
| 91–97 excluded buffer | 7 | 4,731 | 1,027 | 993 | 1,068 |
| 98–181 | 77 | 50,347 | 3,215 | 2,484 | 3,687 |
| 182–273 | 62 | 41,792 | 1,162 | 1,725 | 1,596 |
| 274–365 partial | 25 | 16,298 | 8 | 121 | 49 |
| 98–365 total | 164 | 108,437 | 4,385 | 4,330 | 5,332 |

The average generates **4.92%** quiet alarms after calibration, compared
with 4.04% and 3.99% individually. Its rate varies from 7.32% to 3.82%
to 0.30% across the three periods. The buffer alone has 22.57%. The
observation documents instability. Seasonal propagation is a possible
confounder mentioned in the source. These are decisions per available
30 s sample conditional on radio quiet, not independent incidents, proof
of benign local reception or a causal diagnosis. Only 118,080 of 192,960
requested evaluation tags have both receivers, including 108,437 of
178,638 radio-quiet tags.

## A doubtful positive reference

San Vito provides 37 high tags during evaluation. All 36 with Hel coverage
are on **19 May**. On these, both individual and averaged scores give
zero detections at both matched and fixed thresholds. At 3,000 and 1,000
SFU, respectively, 39/59 and 42/105 tags are paired. Again none trigger.
The additional covered date is 26 May.

The 19 May San Vito medians range from 15,477.5 to 65,033,835 SFU.
After observing this result, we checked the same UT seconds at
[Learmonth via the Australian Bureau of Meteorology](https://www.sws.bom.gov.au/World_Data_Centre/2/8/9).
All 1,080 seconds are present. The fourth channel stays between 82 and
92 in the six-character records. The website also describes a legacy
four-digit encoding. We compare variation in the raw six-character field
only, without claiming calibrated Australian flux. No comparable excursion
appears. The six other tags on 26 May lack simultaneous positive Australian
readings. We retain the original arithmetic but **do not qualify these as
missed physical solar events**. No alternative truth was selected after
seeing the measurements.

The practical consequence is to require external corroboration or flag
uncertainty in the source and verify the actual alarm fraction on new
background periods before interpreting a gain. Local attack qualification,
independent timing at the receiver and P3 remain open.

## Reproduce

Use the repository Python 3.13 environment and requirements-positioning.txt.
The inventory pins 373 additional files totalling 192,472,542 bytes. The
historical check also uses the retained v1 GNSS scores. Run from repository
root with an empty destination directory.

```python
import hashlib, json
from pathlib import Path
from urllib.request import urlopen

src = json.loads(Path("research/exploratory/inputs/pnt_hel_sources.json").read_bytes())
root = Path("HEL")
root.mkdir()
for item in [src["hel"], *src["san_vito"], *src["australia"], *src["other"]]:
    with urlopen(item["url"], timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise ValueError(item["url"])
    (root / item["name"]).write_bytes(data)
```

```console
python -m research.exploratory.pnt_hel_background HEL reproduced.json
python -m pytest research/exploratory/tests/test_pnt_hel_background.py -q
```

Compare decoded JSON to the archived results, allowing for floating-point
differences across platforms. The offline checks exercise aggregation and
accounting. Full reproduction requires the external observations.
