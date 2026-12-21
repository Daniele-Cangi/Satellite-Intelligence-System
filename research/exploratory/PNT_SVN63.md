# Spatial corroboration of abrupt GPS code changes

Exploratory P2 development, 21 December 2026. **Two documented satellite
events, six station views.** Separate fixed-site fits show synchronous G01
steps. A local receiver already sees both. The extra observation is that the
same signed change also occurs at two other sites. Simply subtracting their
mean would leave at most 0.552 m at the six crossings and hide both events
from a 10 m screen. Keep the shared and local evidence separately.

[Hour results](results/pnt_svn63_v1.json.gz) ·
[Full-day extension](results/pnt_svn63_daily_v1.json.gz) ·
[Analysis](pnt_svn63.py) · [Reusable step comparison](../../pnt/common_step.py)

## Question and exposure

[GPS SPS Performance Analysis 2023, Appendix A.6](https://www.gps.gov/sites/default/files/2026-01/2023_GPSPerformanceAnalysis_sps_20250804.pdf#page=96)
reports two clock phase events on SVN63, PRN 01, roughly 27 and 40 m.
The onset minutes, satellite, approximate amplitudes and dates were known
before analysis. Broadcast geometry was checked for visibility before
choosing two regional groups from the [NOAA station list](https://geodesy.noaa.gov/CORS/sort_sites.shtml).
That published analysis supplies external context. Independence from all
its underlying tracking inputs is unverified. A code step is not a direct
measurement of clock phase or of the publication's user range error.

Before opening the OBS files we chose the five sites per region below,
the previous day at identical GPST tags, one hour centred on each reported
UTC minute start, a 120 s onset window starting there, the rules below,
a third-difference check and deliberately asynchronous peers. This was a
development choice recorded in working notes, without independent review
or prospective registration. No candidate replacement. All available
stations rotate through the local role. Source IDs, URLs, SHA-256 of every
acquired file, original 404s, coordinates, exclusions, scores, crossings and
individual peer values are in the results.

| Region | CORS with both days | Original HTTP 404 on both days | ECEF separations |
|---|---|---|---|
| Pacific | ASPA, MKEA, ZHN1 | HAL1, HNLC | 307–4,108 km |
| Caribbean and Florida | CHIN, CRO1, ZSU4 | PRMI, VITH | 167–1,931 km |

NOAA supplied 12/20 daily observation files and 4/4 daily navigation files
(11,562,501 bytes total). The missing files are unavailable at the requested
paths. Physical station separation does not eliminate shared GPS, receiver
family, broadcast product, processing or distribution dependencies.

## Computation

Use RINEX 2.11 GPS C1 and GPST tags at 30 s, no interpolation. The optional
clock-offset field is absent throughout. We explicitly opt into the
[RINEX 2.11 default of zero](https://files.igs.org/pub/data/format/rinex211.txt)
only when no per-epoch clock value is supplied. The TEXBAT adapter still
requires an explicit zero by default. Published XYZ plus antenna offsets
give approximate ECEF, without a survey error budget. The project broadcast
model uses nearest healthy toc, two-hour age cap with toe and fit checks,
10° mask, transmit-time iteration, Earth rotation, simple troposphere and
six-iteration median receiver clock fit. No ionosphere or C1 hardware/group
delay correction. This is offline model consistency. Nearest healthy toc
does not establish which message was in use, or even available, at reception.

At receiver i, difference the satellite's code residual in metres over the
preceding 30 s. Subtract the median difference of all **other** satellites
with both samples at that site, requiring at least three. This removes
an additive receiver-wide change, including the fitted scalar clock.
A common time shift, gradual drift, persistent offset or simultaneous
changes to many satellites can therefore be missed or redistributed.
The local score never depends on remote support. Peer sites may centre on
different satellites. We compare the same local score, PRN and tag before
and after adding peer evidence. Missing peer scores stay in the local count.

* An exploratory crossing requires absolute change ≥10 m. These round
  engineering values were chosen knowing the event scale. They are not
  integrity limits or a fitted false-alarm budget.
* The network alone requires two peer crossings within 5 m of each other.
  A shared local crossing requires two peer crossings each within 5 m of
  the signed local change. The two comparisons are distinct. If both peers
  are below threshold the crossing is unshared at this screen. Fewer than
  two scores is insufficient. Other unsupported agreement is disagreement.
* As a separate diagnostic, apply coefficients (1, −3, 3, −1) to raw C1 at
  the current and three preceding tags and centre over the other qualifying
  PRNs. This cancels quadratic trends without using NAV, amplifies noise
  and shares the original code inputs. It cannot prove the underlying cause.
* GPST = UTC + 18 s for these dates. Windows are half-open. The first grid
  tag at or after the lower bound is used. Up to 90 s of prior history is
  read. Offsets below refer to the reported **minute start**. Neither
  receiver GPST nor publication timestamps qualify local alarm latency.

## One-hour results

| GPST day | Local scores | With two peers | Shared | Insufficient crossings |
|---|---:|---:|---:|---:|
| 24 Jan | 3,483 | 2,550 | 0 | 0 |
| 25 Jan | 3,444 | 2,493 | 3 | 0 |
| 9 Jul | 3,616 | 3,186 | 0 | 1 |
| 10 Jul | 3,567 | 3,135 | 3 | 1 |

All 1,440 available site-epochs yielded at least one score out of 2,400
requested site-epochs. Each onset window has 12/12 G01 site-tags supported
among the three reporting sites, 12/20 among all candidates. Both control
windows have the same G01 coverage. Coverage over all PRNs is 11,364/14,110
for two-peer support. The counts are correlated views, not independent trials.

| UTC minute | First GPST tag | Site | Step m | Raw third difference m |
|---|---|---|---:|---:|
| 25 Jan 16:02 | 16:03:00 | ASPA | −26.822 | −29.770 |
| | | MKEA | −27.259 | −25.136 |
| | | ZHN1 | −27.373 | −27.743 |
| 10 Jul 09:57 | 09:57:30 | CHIN | −40.003 | −38.415 |
| | | CRO1 | −40.609 | −40.575 |
| | | ZSU4 | −40.499 | −41.527 |

All six local crossings also have peer-only agreement. The tags correspond
to +42 and +12 s from the published minute starts. Replacing the two peer
scores with their previous-day values at the same GPST second leaves each
local score fixed and changes all six classifications to unshared. This is
a deliberately mismatched software control. No physical challenge was
introduced. Neither previous-day hour has a shared crossing. ZSU4 G14 changes
by +599,581 and +599,580 m at GPST seconds 34,440 and 34,200 on July 9 and 10
respectively. Both use the first two C1 values after missing samples. Only
CHIN supplies a peer score, so neither is classified as local or shared.

## Post hoc full-day stress test

After inspecting the hours, we applied the unchanged rule to all four
full days. These **include** the earlier hours. They are not replications.
All original window scores and flags agree. Of 57,600 planned site-tags,
34,560 are in acquired files' grids and 34,547 have scores. Twelve first
tags need history. ZSU4 also lacks the initial July 9 epoch. Counts below
include every local crossing, with no restriction to G01.

| Day | Local scores | Two peers | Shared | Unshared | Insufficient |
|---|---:|---:|---:|---:|---:|
| Jan 24 | 74,974 | 47,457 | 0 | 0 | 1 |
| Jan 25 | 74,941 | 47,433 | 3 | 0 | 0 |
| Jul 9 | 77,281 | 66,045 | 0 | 0 | 4 |
| Jul 10 | 76,653 | 65,445 | 3 | 1 | 2 |

Seven of fourteen crossings lack two peers. Even MKEA G26 at +26.31 m,
comparable in magnitude to the January clock event, remains unresolved.
All fourteen have exactly one crossing PRN locally. There are no additional
shared crossings or disagreements. Prior-day observations are uncertified.
None of these counts estimates a population false-alarm probability.

A different G01 episode at 40,020 GPST s on July 10 is unshared. ZSU4
shows −5,396,273 m, CRO1 −0.61 m and CHIN +0.09 m. The two samples follow
a gap at all three sites. ZSU4 raw C1 alone changes by −5,384,716 m.
This observation cannot be attributed to an attack. A local range or
continuity check would already question that measurement.

We added a **post hoc NAV audit** at both endpoints of every flagged
interval. The daily composite's latest recorded transmission tag at or
before the sample is compared with the offline model selection. All ties
are retained. The model uses healthy IODE 46 at both endpoints of this
later G01 jump. At 39,990 s the latest recorded issue agrees. At 40,008 s,
between the two samples, the composite reports IODE 78 with health 60.
Neither composite history nor the published event implies that a given
site received or applied that message. Do not equate an offline fit with
a usable signal. No crossing was dropped after this check. At the two
original G01 events both model and latest composite have health zero at
both endpoints, although January uses different issues (52 and 54).

Appendix A.6 reports July onset at 09:57 UTC, a fault ending at 10:20
and conflicting cessation/resumption wording. [FAA ARAIM Q3 2023,
Table 7-1](https://www.nstb.tc.faa.gov/reports/2023_Q3_araim_report_v1.0.pdf#page=73)
lists a projected-error interval of 10:10–11:10 and a separate 10:20
notice. We retain the original onset source and do not infer a precise
outage label or adjust the windows.

## Transfer to exposed JammerTest 2025

Using the exact same screen on the [existing FGI 2.3.5
report](PNT_JAMMERTEST_2025_COHERENT.md), we derive changes from the
standalone C1C fits of the stationary receiver, TRO1 and KIRU. All
261 local scores have both peers. There are 291 two-peer scores computed
independently of local availability, with zero peer-only agreements.

| Conditional plan segment | Epochs with scores / requested | Local crossings / scores | Crossing epochs |
|---|---:|---:|---:|
| Before | 3/4 | 0/30 | 0 |
| During | 20/20 | 90/182 | 12 |
| After | 6/6 | 12/49 | 2 |

All 102 local crossings are unshared. At those tags the largest absolute
peer score is 1.53 m or less. The first is at 49,230 GPST s. The first
requested epoch lacks prior history. Eight nominal in-plan epochs show
no local crossing. Two later epochs do. Conditional plan membership
inherits the original CEST interpretation without an independent RF log.
These are neither verified misses nor false alarms. There are 14 affected
epochs with 2–10 crossings each, not 102 separate incidents.

A simple **post hoc local control**, counting simultaneous crossing PRNs,
already separates this multi-PRN example from the G01 steps. It cannot
establish spatial extent. Conversely, seeing the same step elsewhere does
not establish its origin. At these stations, the useful addition is
corroboration, not an observed improvement in attack detection. A stronger
comparison needs matched single-PRN local and shared events, independent
labels of reception and health, documented benign exposure and a declared
false-alarm and time budget. No threshold tuning, P2 closure or P3 reveal.

## Reproduction

Use Python 3.13 and `requirements-positioning.txt` from the repository root.
The original run used Windows, Python 3.13.16 and the pinned dependencies.
The following Python snippet retrieves only the 16 recorded public inputs.
Use a fresh directory. Stop on any changed input. The original 404s remain
part of this study regardless of later archive changes.

```python
import gzip, hashlib, json
from pathlib import Path
from urllib.request import urlopen

root = Path("INPUTS")
root.mkdir(exist_ok=False)
path = Path("research/exploratory/results/pnt_svn63_v1.json.gz")
report = json.loads(gzip.decompress(path.read_bytes()))
for pair in report["pairs"]:
    for day in pair.values():
        for item in day["sources"].values():
            if "sha256" not in item:
                continue
            url = item["url"]
            with urlopen(url, timeout=60) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(url)
            (root / url.rsplit("/", 1)[1]).write_bytes(data)
```

```console
python -m research.exploratory.pnt_svn63 INPUTS hours.json.gz
python -m research.exploratory.pnt_svn63 INPUTS days.json.gz --full-day
python -m pytest pnt/tests/test_common_step.py research/exploratory/tests/test_pnt_svn63.py -q
```

Compare decoded JSON, including source digests, counts, exclusions, signed
scores and flags. Low-order floating-point digits may vary across platforms.
The tests recompute the spatial decisions from retained hour scores, check
overlap with the full days and replay the retained JammerTest fits. The
raw-input runs above are separate. No original RF samples are redistributed.
