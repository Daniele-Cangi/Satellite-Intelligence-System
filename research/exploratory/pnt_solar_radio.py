"""Retrospective P2 study: GNSS fades vs independently measured solar emission.

All dates, sites, bands, windows and scoring rules are fixed for this replay.
The radio target is neither a spoofing label nor local service failure.
"""

import argparse
from calendar import isleap
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import gzip
import json
from math import asin, cos, degrees, floor, hypot, isfinite, pi, radians, sin
from pathlib import Path
from statistics import median, pstdev

import hatanaka

from positioning.calibration import geodetic
from .pnt_texbat_noaa import digest, rinex2_field_text


# Event day, start UTC hour, GPST minus UTC, RSTN station, field width.
CASES = (('2006-12-06', 18, 14, 'K7OL', 6),
         ('2011-09-24', 12, 15, 'K7OL', 7),
         ('2017-09-06', 11, 18, 'LISS', 8),
         ('2011-03-07', 19, 15, 'K7OL', 7),
         ('2012-03-04', 10, 15, 'LISS', 7))
SITES = ('WES2', 'GODE', 'ZNY1', 'ZMA1', 'ZJX1', 'ZTL4', 'CRO1')
EUROPE = ('VILL', 'EBRE', 'CAGL', 'MATE', 'NOT1', 'NICO', 'GRAS', 'LAMP')
BANDS = ('S1', 'S2')
METHODS = ('local', 'peers', 'combined')
TARGETS = (0., .001, .01)
RADIO = 'https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-radio/rstn-1-second/'
CORS = 'https://noaa-cors-pds.s3.amazonaws.com/rinex/'
BEV = 'https://gnss.bev.gv.at/at.gv.bev.dc/data/obs/'


def unavailable(day, site):
    return ((day.year == 2017 and site in ('WES2', 'CAGL'))
            or (day.year == 2006 and (site == 'NICO' or (site == 'VILL' and day.day != 6))))


def sources(day):
    ymd = day.strftime('%Y/%m/')
    if day.year == 2017:
        radio = 'san-vito/' + ymd + day.strftime('%dsep%y.lis.gz')
    elif day.year == 2012:
        radio = 'san-vito/' + ymd + day.strftime('%dMAR%y.LIS.gz')
    else:
        month = {12: 'DEC', 9: 'SEP', 3: 'MAR'}[day.month]
        radio = 'sagamore-hill/' + ymd + day.strftime('%d' + month + '%y.K7O.gz')
    yield 'radio', RADIO + radio
    for site in SITES:
        s = site.lower()
        yield site, CORS + day.strftime('%Y/%j/') + s + '/' + s + day.strftime('%j0.%yd.gz')
    for site in EUROPE:
        extension = 'gz' if unavailable(day, site) else 'Z'
        yield site, BEV + day.strftime('%Y/%j/') + site.lower() + day.strftime('%j0.%yd.') + extension


def solar_elevation(xyz, day, utc_s):
    """Approximate geometric elevation in degrees, NOAA GML fractional-year model."""
    lat, lon, _, _ = geodetic(xyz)
    year = 366 if isleap(day.year) else 365
    g = 2 * pi / year * (day.timetuple().tm_yday - 1 + utc_s / 86400 - .5)
    minutes = 229.18 * (.000075 + .001868*cos(g) - .032077*sin(g)
                        - .014615*cos(2*g) - .040849*sin(2*g))
    dec = (.006918 - .399912*cos(g) + .070257*sin(g) - .006758*cos(2*g)
           + .000907*sin(2*g) - .002697*cos(3*g) + .00148*sin(3*g))
    angle = radians((utc_s / 60 + minutes) / 4 - 180) + lon
    return degrees(asin(sin(lat)*sin(dec) + cos(lat)*cos(dec)*cos(angle)))


def radio_seconds(data, day, station, width):
    """Fourth RSTN flux column. Discard every copy of ambiguous UTC seconds."""
    prefix = station + day.strftime('%Y%m%d')
    seconds, seen, counts = {}, set(), Counter()
    for line in gzip.decompress(data).decode('ascii').splitlines():
        if (len(line) != 18 + 8 * width or not line.startswith(prefix)
                or not line[12:18].isdigit()):
            raise ValueError('unexpected RSTN identity, date or record layout')
        hh, mm, ss = (int(line[i:i+2]) for i in (12, 14, 16))
        if hh >= 24 or mm >= 60 or ss >= 60:
            raise ValueError('invalid RSTN time')
        t = hh * 3600 + mm * 60 + ss
        counts['rows'] += 1
        if t in seen:
            counts['duplicate_rows'] += 1
            seconds.pop(t, None)
            continue
        seen.add(t)
        cell = line[18 + 3 * width:18 + 4 * width].strip()
        if cell and int(cell) > 0:
            seconds[t] = int(cell)
        else:
            counts['missing_or_nonpositive'] += 1
    counts['positive_unique_seconds'] = len(seconds)
    return seconds, dict(counts)


def radio_labels(seconds, grid, offset):
    """Noncausal environmental labels only. Never expose them to the fade score."""
    bins = {}
    for t in range(grid.start - 300, grid.stop + 300, 30):
        center = t - offset
        values = [seconds[i] for i in range(center - 15, center + 15) if i in seconds]
        bins[t] = dict(n=len(values), median_sfu=median(values) if values else None,
                       peak_sfu=max(values, default=None))
    rows = {}
    for t in grid:
        item = bins[t]
        label = 'unknown'
        if item['n'] >= 27 and item['median_sfu'] >= 10000:
            label = 'high'
        elif all(bins[s]['n'] >= 27 and bins[s]['peak_sfu'] < 500
                 for s in range(t - 300, t + 301, 30)):
            label = 'quiet'
        rows[t] = dict(label=label, **item)
    return rows


def fades(values, grid, sow):
    """Current GPS signal drop relative to that PRN's preceding five minutes."""
    series = defaultdict(dict)
    for (tow, prn), value in values.items():
        if grid.start - 300 <= tow - sow < grid.stop:
            series[tow - sow][prn] = value
    scores, support = {}, {}
    for t in grid:
        drops = []
        for sv, value in series[t].items():
            old = [series[s][sv] for s in range(t - 300, t, 30) if sv in series[s]]
            if len(old) >= 6:
                drops.append(median(old) - value)
        support[t] = len(drops)
        if len(drops) >= 4:
            scores[t] = median(drops)
    return scores, support


def matched_rate(quiet, high, rate):
    """Expected hit fraction at an exact empirical quiet budget, randomizing ties.

    The largest quiet value itself is excluded at zero budget. This is a
    descriptive ROC coordinate, never a threshold proposed for future use.
    """
    if not quiet or not high or not 0 <= rate < 1:
        raise ValueError('both label classes and a valid quiet budget required')
    if not all(map(isfinite, [*quiet, *high])):
        raise ValueError('nonfinite score')
    budget = len(quiet) * rate
    cutoff = sorted(quiet, reverse=True)[floor(budget)]
    above = sum(x > cutoff for x in quiet)
    weight = (budget - above) / quiet.count(cutoff)
    hits = sum(x > cutoff for x in high) + weight * high.count(cutoff)
    return dict(cutoff=cutoff, tie_probability=weight, expected_hits=hits,
                sensitivity=hits / len(high), expected_false_alarms=budget)


def compare(cal, quiet, high):
    """Keep calibration and evaluation false alarm fractions separate."""
    if len(cal) < 60 or not quiet or not high:
        return {'status': 'INSUFFICIENT_SUPPORT'}
    # Strictly above the selected quiet order statistic, including at ties.
    cutoff = sorted(cal, reverse=True)[len(cal) // 100]
    return dict(status='EVALUATED',
                fixed=dict(cutoff=cutoff, calibration_alarms=sum(x > cutoff for x in cal),
                           false_alarms=sum(x > cutoff for x in quiet),
                           hits=sum(x > cutoff for x in high)),
                matched={str(f): matched_rate(quiet, high, f) for f in TARGETS})


def load_day(root, day, grid, offset, station, width):
    reports, scores = {}, {band: {} for band in BANDS}
    sow = ((day.weekday() + 1) % 7) * 86400
    for site, url in sources(day):
        meta = reports[site] = dict(url=url)
        if unavailable(day, site):
            meta['original_http_status'] = 404
            continue
        data = (root / url.rsplit('/', 1)[1]).read_bytes()
        meta.update(sha256=digest(data), size=len(data))
        if site == 'radio':
            seconds, meta['counts'] = radio_seconds(data, day, station, width)
            radio = radio_labels(seconds, grid, offset)
            continue
        content = hatanaka.decompress(data, strict=True).decode('ascii')
        header = content.split('END OF HEADER', 1)[0].splitlines()
        positions = [s[:60].split() for s in header if s[60:].strip() == 'APPROX POSITION XYZ']
        if len(positions) == 1 and len(positions[0]) == 3:
            xyz = list(map(float, positions[0]))
            if 6e6 < hypot(*xyz) < 7e6:
                meta['approx_xyz_m'] = xyz
                angles = [solar_elevation(xyz, day, t - offset)
                          for t in grid if radio[t]['label'] == 'high']
                if angles:
                    meta['solar_elevation_high_deg'] = [min(angles), max(angles)]
        meta['receiver'] = [s[20:60].strip() for s in header if s[60:].strip() == 'REC # / TYPE / VERS']
        types = [s[:60].split() for s in header if s[60:].strip() == '# / TYPES OF OBSERV']
        meta['types'] = types
        for band in BANDS:
            if not any(band in line for line in types):
                meta[band] = {'status': 'NO_FIELD'}
                continue
            try:
                values, counts = rinex2_field_text(content, site, band, midnight=day,
                                                    allow_default_clock=True)
            except ValueError as exc:
                meta[band] = dict(status='REJECTED', reason=str(exc))
                continue
            row, support = fades(values, grid, sow)
            scores[band][site] = row
            meta[band] = dict(status='READ', counts=counts, paired_prns=support)
    return dict(day=day.date().isoformat(), sources=reports, radio=radio, scores=scores)


def calibration(days, band, sites):
    """Standardize each station separately using only its prior-day quiet bins."""
    cal = days['calibration']
    scales = {}
    for site in sites:
        values = cal['scores'][band].get(site, {})
        sample = [x for t, x in values.items() if cal['radio'][t]['label'] == 'quiet']
        if len(sample) >= 60 and (scale := pstdev(sample)) > 0:
            scales[site] = dict(n=len(sample), center=median(sample), scale=scale)

    return scales


def standardized(day, band, t, scales):
    return {site: (values[t] - scales[site]['center']) / scales[site]['scale']
            for site, values in day['scores'][band].items() if site in scales and t in values}


def paired(days, band, sites):
    scales = calibration(days, band, sites)
    rows = {site: [] for site in sites}
    for key, day in days.items():
        for t, label in day['radio'].items():
            scaled = standardized(day, band, t, scales)
            for site in sites:
                remote = [v for other, v in scaled.items() if other != site]
                if len(remote) < 2 or site not in scaled:
                    continue
                rows[site].append(dict(day=key, gpst_s=t, label=label['label'],
                                       local=scaled[site], peers=median(remote),
                                       combined=median(scaled.values()), n_peers=len(remote)))

    return dict(scales=scales, sites=metrics(rows, METHODS))


def metrics(rows, methods):
    results = {}
    for site, records in rows.items():
        groups = dict(cal=[r for r in records if r['day'] == 'calibration' and r['label'] == 'quiet'],
                      quiet=[r for r in records if r['day'] != 'calibration' and r['label'] == 'quiet'],
                      high=[r for r in records if r['day'] != 'calibration' and r['label'] == 'high'])
        stats = {method: compare(**{k: [r[method] for r in group] for k, group in groups.items()})
                 for method in methods}
        for method, result in stats.items():
            if result['status'] != 'EVALUATED':
                continue
            fixed = result['fixed']
            fixed['alarm_tags'] = {
                key: sorted([r['day'], r['gpst_s']] for r in group if r[method] > fixed['cutoff'])
                for key, group in groups.items()}
        results[site] = dict(support={k: len(v) for k, v in groups.items()}, methods=stats)
    return results


def dual_control(days, comparisons, sites):
    """Alternative local control and a deliberately asynchronous peer ablation.

    All four methods use exactly the same stations and tags. The time shift
    wraps inside each three-hour interval and is for offline diagnosis only.
    """
    rows = {site: [] for site in sites}
    for key, day in days.items():
        fused = {}
        for t in day['radio']:
            a, b = [standardized(day, band, t, comparisons[band]['scales']) for band in BANDS]
            fused[t] = {s: (a[s] + b[s]) / 2 for s in a.keys() & b.keys()}
        start = min(fused)
        for t, here in fused.items():
            shifted = fused[start + (t - start + 3600) % 10800]
            for site, local in here.items():
                peers = sorted((here.keys() & shifted.keys()) - {site})
                if len(peers) < 2:
                    continue
                remote = [here[s] for s in peers]
                rows[site].append(dict(day=key, gpst_s=t, label=day['radio'][t]['label'],
                                       local=local, peers=median(remote),
                                       combined=median([local, *remote]),
                                       shifted=median([local, *(shifted[s] for s in peers)])))
    return metrics(rows, (*METHODS, 'shifted'))


def analyze(root):
    cases = []
    for event, start, offset, station, width in CASES:
        midnight = datetime.fromisoformat(event)
        grid = range(start * 3600 + 30, (start + 3) * 3600 + 30, 30)
        days = {label: load_day(root, midnight - timedelta(days=i), grid, offset, station, width)
                for i, label in enumerate(('event', 'calibration', 'control'))}
        networks = {}
        for name, sites in [('CORS', SITES), ('EPN', EUROPE)]:
            comparisons = {band: paired(days, band, sites) for band in BANDS}
            networks[name] = dict(comparisons=comparisons, dual=dual_control(days, comparisons, sites))
        cases.append(dict(event=event, gpst_minus_utc=offset, radio_station=station,
                          days=days, networks=networks))
    return dict(study='P2 solar emission, exploratory v1', cases=cases)


def summarize(report):
    for case in report['cases']:
        print(case['event'])
        for key, day in case['days'].items():
            print(key, dict(Counter(x['label'] for x in day['radio'].values())))
        for name, network in case['networks'].items():
            groups = {band: c['sites'] for band, c in network['comparisons'].items()}
            for band, sites in {**groups, 'dual': network['dual']}.items():
                rows = [r for r in sites.values() if r['methods']['local']['status'] == 'EVALUATED']
                print(name, band, len(rows), 'sites', {
                    m: sum(r['methods'][m]['matched']['0.01']['sensitivity'] for r in rows) / len(rows)
                    for m in rows[0]['methods']} if rows else 'INSUFFICIENT_SUPPORT')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('choose a new output file')
    report = analyze(args.inputs)
    payload = json.dumps(report, sort_keys=True, allow_nan=False).encode('ascii')
    with args.output.open('xb') as stream:
        stream.write(gzip.compress(payload, mtime=0))
    summarize(report)
