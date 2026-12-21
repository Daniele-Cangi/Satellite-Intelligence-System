# P2 · Can a GNSS network detect strong solar radio emission better than one site?

**Retrospective physical comparison, 21 December 2026.** A separate
radiotelescope supplies the environmental labels. On GPS S1, at an expected
1% false-positive fraction on the same quiet samples, the local score
identifies 24.77% of high-flux site-tags and the combined score 29.50%.
An exploratory two-band comparison gives 43.68% and 50.76%. Both are
conditional on measurement availability. Results vary greatly by event,
frequency and geography. Only five solar events were studied. With one
decision per region, a single receiver selected using solar geometry
matches or slightly exceeds the regional median in this sample.

This is evidence about recognizing a common external radio disturbance.
It does not validate spoofing detection, an absolute UTC bound, actual
receiver impairment or safety of a fix. Physical P2 attack qualification
and prospective P3 remain open.

The [second-telescope and Hel study](PNT_HEL_BACKGROUND.md) corroborates
33 of 80 high bins at a second instrument. It also finds large changes in
quiet alarm rates following calibration on a different seasonal background.

[Study code](pnt_solar_radio.py) · [Scores, provenance and decisions](results/pnt_solar_radio_v1.json.gz)
· [Offline tests](tests/test_pnt_solar_radio.py)

## How the evidence was selected

The [SVN63 study](PNT_SVN63.md) had two shared clock jumps, no verified
benign day and a local detector that already saw both. Here we change the
physical question. A natural source has independent power measurements
and large changes in illumination across the Earth. Exposure to high
solar flux is the target, even when a site's antenna is in darkness.
Thus the label refers to the source, not local reception.

1. Development used 6 December 2006, 24 September 2011 and 6 September
   2017. Previous studies and RSTN peaks were known. Before examining GPS
   measurements we recorded the dates, hours, stations, five-minute fade,
   radio labels, paired scores and comparison budgets in working notes.
   See [2006 saturation](https://doi.org/10.1002/2017SW001658),
   [2011 receiver impact](https://doi.org/10.1002/swe.20057) and
   [2017 frequency dependence](https://doi.org/10.1029/2019SW002198).
2. After those results, we added the remaining two peaks above 10,000 SFU
   between 11 and 21 UTC from [Flores-Soriano, Table 1](https://doi.org/10.1051/swsc/2024034).
   We specified the two-band and displaced-peer comparisons before opening
   their CORS files. The literature already discusses those episodes.
3. After the American failure on 4 March 2012, we added a separate
   eight-site European group for **every** date, keeping the original
   results. No cross-region pooling of peers. Approximate solar elevations
   use RINEX header XYZ, project geodetic conversion and the
   [NOAA fractional-year formula](https://gml.noaa.gov/grad/solcalc/solareqns.PDF).
   Angles are diagnostic, without refraction, antenna gain or terrain.
   We did not filter on angle.

These choices are exploratory. No prospective confirmation or independent
replication is claimed. Prior studies of the same Sun are not extra trials.
Two of the dates have just two high bins each.

| Date | UT interval on all three days | GPST−UTC s | RSTN | High / quiet / unknown on event day | Quiet D−1 / D−2 |
|---|---|---:|---|---:|---:|
| 2006-12-06 | 18–21 | 14 | Sagamore Hill | 32 / 99 / 229 | 256 / 299 |
| 2011-09-24 | 12–15 | 15 | Sagamore Hill | 17 / 131 / 212 | 339 / 360 |
| 2017-09-06 | 11–14 | 18 | San Vito | 2 / 109 / 249 | 336 / 360 |
| 2011-03-07 | 19–22 | 15 | Sagamore Hill | 2 / 201 / 157 | 318 / 316 |
| 2012-03-04 | 10–13 | 15 | San Vito | 27 / 146 / 187 | 286 / 299 |

**Sources.** [AFRL/NOAA RSTN](https://www.ncei.noaa.gov/products/space-weather/partners/arfl-products-data)
provides the 15 daily one-second series. We read column four of the eight
radio channels ([layout](https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-radio/rstn-1-second/docs/rstn-format-new.txt)).
The archives have fixed 6-, 7- and 8-character fields, checked per case.
Ambiguous duplicate seconds are discarded entirely. Empty, zero and
negative values cannot supply quiet evidence. Timestamps are nominal UTC.
An SFU is 10⁻²² W m⁻² Hz⁻¹. Saturation prevents inferring true peak power.
The 1415 MHz total flux is a proxy for L-band conditions. It differs from
polarized power at GPS L1/L2 or at any local antenna.

[NOAA CORS](https://geodesy.noaa.gov/CORS/sort_sites.shtml) sites WES2,
GODE, ZNY1, ZMA1, ZJX1, ZTL4, CRO1 and [EUREF EPN via BEV](https://epncb.oma.be/_networkdata/data_access/dailyandhourly/datacentres.php)
sites VILL, EBRE, CAGL, MATE, NOT1, NICO, GRAS, LAMP supply 214/225
requested daily GNSS files. Each band is declared in 156 files. The other
58 lack the field and 11 URLs returned 404. RINEX 2 signal fields retain
receiver units. No SNR flags or inferred C/N₀ substitute for missing S1 or S2.
The optional zero clock default is explicit for strength data in
[RINEX 2.10](https://files.igs.org/pub/data/format/rinex210.txt) and
[2.11](https://files.igs.org/pub/data/format/rinex211.txt). All acquired
inputs total 111,938,470 bytes. Full paths, sizes, digests, receiver metadata,
support and exclusions remain in the compressed report.

## Pairing and measurement

* Use the 360 exact 30-second GPST tags within each UTC interval. For each
  nominal UTC centre, take seconds −15 through +14. High requires at least
  27 valid seconds and median flux ≥10,000 SFU. Quiet requires all 21 bins
  within ±5 minutes to have at least 27 valid seconds and maxima <500 SFU.
  All else is unknown. This centred environmental label is for offline
  scoring only. The quiet guard excludes ambiguous transitions and can
  make discrimination easier. It certifies neither benign RF nor a clean fix.
* At a site, subtract each current GPS S1 value from the median of its
  preceding ten grid values, requiring six present. Take the median over
  at least four such PRNs. Repeat separately on S2. This causal control
  can adapt away persistent fades. Lost tracking can remove the most affected
  samples. Retain every raw score and per-tag paired PRN count.
* Use D−1 quiet samples only for centring (median) and scaling (population
  standard deviation). Require 60 and nonzero scale. For each rotating
  site, compare its score, the median of at least two other sites and
  the median including that site. All use the same local and peer-supported
  tags. Other regions and the local value never enter a peer-only score.
  Several receivers share hardware and processing. The same combined
  score is repeated when rotating the local role.
* The exploratory dual score averages standardized S1 and S2 at each site.
  Compare against moving the peer array forward one hour, wrapping within
  each three-hour interval. Use peers available both now and at the shifted
  time, retaining the same local measurement throughout. This negative
  control needs future availability and deliberately breaks timing. It
  is not an independent experiment or an online rule.
* Evaluation uses D and D−2. For each method and site-date, sort quiet
  scores descending. At budget p times the quiet count, take the boundary
  value at the zero-based floor of that budget. Admit strictly larger
  scores, and the fraction of boundary ties necessary to spend the exact
  budget in expectation. Use the same tie probability for high scores.
  This is a retrospective ROC comparison. No evaluation labels tune the
  second, deterministic test, which applies the **strict** D−1 1% threshold
  to both evaluation days. D−2 precedes calibration, so this is not live
  validation. A false alarm means a positive 30 s decision in an RSTN-quiet
  bin, not a count of independent incidents per hour.

## Results and falsification checks

Within each row below, sensitivities are percentages averaged equally
over eligible local stations. Each cell gives **local / other sites /
combined** at matched 1% expected false positives. A row is one region
viewing one event. The same event can appear twice.

| Day | Network | S1 | S2 | Dual | Dual shifted |
|---|---|---:|---:|---:|---:|
| 2006-12-06 | CORS | 55.2 / 63.8 / 66.2 | 63.4 / 73.7 / 79.7 | 79.4 / 89.6 / 89.6 | 0 |
| 2006-12-06 | EPN | insufficient | insufficient | insufficient | — |
| 2011-09-24 | CORS | 36.7 / 47.9 / 47.1 | 52.9 / 58.8 / 58.8 | 51.8 / 63.0 / 64.7 | 0 |
| 2011-09-24 | EPN | 39.7 / 41.2 / 41.2 | 52.9 / 58.8 / 58.8 | 49.4 / 52.9 / 58.8 | 0 |
| 2017-09-06 | CORS | 33.3 / 27.9 / 50.0 | 83.5 / 100 / 100 | 100 / 100 / 100 | 83.3 |
| 2017-09-06 | EPN | 25 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 50 |
| 2011-03-07 | CORS | 22.6 / 57.1 / 50 | 7.2 / 14.3 / 0 | 28.6 / 100 / 100 | 0 |
| 2011-03-07 | EPN | 2.4 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 |
| 2012-03-04 | CORS | 4.6 / 1.1 / 0 | 2.6 / 0 / 0 | 5.4 / 0.5 / 0 | 3.2 |
| 2012-03-04 | EPN | 5.6 / 6.7 / 5.5 | 64.8 / 70.4 / 70.4 | 59.1 / 70.4 / 70.4 | 0 |

**Aggregation matters.** Here we sum expected hits and divide by the
paired high count, weighting each observed site-tag equally. The last
column counts changes versus local within site-dates at 1%.

| Score | High / quiet support | Local → combined at 0% | At 0.1% | At 1% | Other sites alone at 1% | Better / tied / worse |
|---|---:|---:|---:|---:|---:|---:|
| S1 | 703 / 24,278 | 18.63 → 27.60 | 19.17 → 27.60 | 24.77 → 29.50 | 29.49 | 28 / 12 / 12 |
| S2 | 656 / 23,761 | 35.06 → 44.66 | 36.21 → 44.66 | 41.99 → 46.34 | 45.88 | 17 / 27 / 7 |
| Dual | 656 / 23,737 | 35.98 → 50.15 | 36.41 → 50.15 | 43.68 → 50.76 | 49.85 | 23 / 24 / 4 |

There are 80 high bins over five event days. At 15 requested sites that is
1,200 possible high site-tags. On dual scores 544 are unsupported, including
unavailable files, missing observables, calibration, tracking gaps and the
shift-control intersection. They are not true negatives. Counting all
unsupported high tags as missed gives about 23.88% local and 27.75% combined
at matched 1% on available quiet tags. Equal weighting of the 51 eligible
dual site-dates instead gives 52.16% and 65.83%, heavily weighting short
episodes. The displaced dual comparison falls to 3.35% per site-tag. Peer
data alone achieve nearly all the pooled performance. These results do
not demonstrate unique value of adding the local receiver to the network.

**Deterministic transfer check.** Counts below use D−1 thresholds and
the same support within each row. Here the realized false-alarm fractions
are free to differ. They are not the matched ROC estimates.

| Score | Local hits / false alarms | Peers | Combined |
|---|---:|---:|---:|
| S1 | 170 / 230 | 219 / 353 | 225 / 246 |
| S2 | 272 / 220 | 301 / 247 | 304 / 260 |
| Dual | 281 / 269 | 328 / 216 | 333 / 146 |

The single-band gains cost additional alarms in aggregate. For example,
on September 2011 CORS S1, 43 → 56 hits coincide with 29 → 49 quiet
alarms. Dual counts look more favourable overall but on March 2012 EPN
they rise from 16 to 20 quiet alarms. On March 2012 CORS the combined
dual method misses all 189 paired high site-tags. On September 2017
both dual methods already catch every high bin. Per-site alarm tags
are retained for all three splits. No alert latency is inferred from
centred labels, GNSS time or the shifted control.

**Physical interpretation.** In March 2012 the Sun is about −12° to +10°
at calibrated American sites during high tags versus +39° to +45° at
European sites. European S2 changes substantially, S1 very little. In
March 2011 the European group is dark, about −52° to −24°, and the CORS
group sunlit, about +24° to +40°. The contrast is consistent with direction
and frequency dependence. It does not isolate those effects from receiver
families, geography, polarization or unmeasured local interference. The
largest single-band benefit can disappear with a stronger local control.

Antenna responses, epochs and site rotations are correlated. Five selected
events do not justify binomial population precision or prospective
generalization. The next physical claim needs independently labelled
**local** challenges and benign exposure, measured reception timing,
availability and an out-of-sample false-alarm budget. This analysis does
not convert a common-mode detector into a local attack alarm.

## Does the gain survive a single decision per region?

We added two post-hoc checks after inspecting the preceding results.
[Regional analysis and event omissions](pnt_solar_regional.py) read the
same archived scores. Neither check adds independent events.

First, remove both regions of one event at a time from the original pooled
site-tag comparison without refitting. The 1% dual gain stays positive,
between +5.10 and +12.47 percentage points. The ranges for S1 and S2
are +3.28 to +11.12 and +2.71 to +7.83 points. These are influence ranges,
not confidence intervals.

Second, change the unit to one decision per region per 30 s. Use only D−1
for scaling, selection and fixed calibration. Evaluate **D alone**, without
the shifted control or D−2. Require station coordinates on D−1 and at least
60 simultaneous dual quiet scores per candidate. Choose one receiver by
highest D−1 dual quiet count and a second by highest estimated solar
elevation at the event window midpoint, breaking ties alphabetically.
The choices can coincide. The second control uses knowledge of the source
and nominal window. It does not read D measurements or peak times.
The network takes the median of at least three eligible receivers present
at that epoch. Require both selected receivers and network for pairing,
without fallback. This tests one regional alarm against deliberately
chosen sites. It changes several design features together.

Nine region-days contribute 112 of 160 requested high region-tags and
1,273 of 1,372 quiet region-tags. EPN 2006 is unsupported (32 high and
99 quiet). CORS 2006 loses 16 more high tags on intersection. Each matched
column uses equal expected quiet fractions per region-day. The last two
columns instead apply the strict D−1 threshold to the paired D tags.

| Dual method | At 0% | At 0.1% | At 1% | D−1 hits / 112 | D−1 quiet alarms / 1,273 |
|---|---:|---:|---:|---:|---:|
| Local by coverage | 45.54% | 46.15% | 52.67% | 54 | 17 |
| Local by elevation | 56.25% | 56.34% | 57.14% | 56 | 17 |
| Regional median | 55.36% | 55.36% | 56.25% | 62 | 6 |

The gain **disappears against the geometry-based local control**. At 1%
the difference amounts to less than one expected hit overall (63 versus
63.992). March 2012 CORS contributes 1 versus 6.73. These small differences
cannot rank the methods reliably. The favourable transferred counts at
different false-positive fractions answer a different question. Allowing
each method its own available tags at those same fixed thresholds gives
57/122, 59/115 and 65/118 high detections respectively, with the same quiet
counts. Missing decisions remain unclassified. D is later than D−1, but
all dates were exposed, labels still use future flux, and two regions
can experience the same solar event. There is no prospective test here.

## Other source checks

* [Consumer-device Android study](https://github.com/S7AM1NA/GNSS-Spoofing-Dataset/tree/569eb15af19f34bb18fab07733e219b028ac0e25)
  describes clean and synchronized attacks but the GitHub release list
  was empty at inspection. The single sample cannot implement that pairing.
* [CG-SpoofGNSS](https://github.com/agilawood4/CG-SpoofGNSS) described the
  planned data tables. Only its README was present. A schema is insufficient.
* [Fraunhofer IIS 2025](https://github.com/FelixOtt94/FraunhoferIIS_Jammertest2025)
  and [Zenodo](https://zenodo.org/records/21332689) describe separate test areas,
  RF snapshots and campaign metadata. The inventory alone does not establish
  a bounded time link to a particular FGI receiver epoch or an independently
  certified local clean interval. No RF payload was used for this study.

## Reproduce

Use Python 3.13 and the existing `requirements-positioning.txt`. From the
repository root, download the exact 229 compressed inputs into a new directory.
The original missing URLs remain missing by design. Stop on changed bytes.

```python
import gzip, hashlib, json
from pathlib import Path
from urllib.request import urlopen

path = Path("research/exploratory/results/pnt_solar_radio_v1.json.gz")
report = json.loads(gzip.decompress(path.read_bytes()))
root = Path("SOLAR")
root.mkdir()
for case in report["cases"]:
    for day in case["days"].values():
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
python -m research.exploratory.pnt_solar_radio SOLAR repeated.json.gz
python -m research.exploratory.pnt_solar_regional
python -m pytest research/exploratory/tests/test_pnt_solar_radio.py -q
```

The test reconstructs every paired comparison from the retained scores.
The separate raw-input run also verifies parsing and score construction
when compared to the archived JSON. Compare decoded values rather than
gzip headers. Floating-point details can vary by platform.
