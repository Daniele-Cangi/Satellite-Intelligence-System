"""Exploratory paired background transfer at the Hel Peninsula Observatory."""

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import tarfile

import numpy as np

from .pnt_solar_radio import (BANDS, EUROPE, SITES, dual_control, matched_rate, paired,
                              radio_labels, radio_seconds)
from .pnt_solar_regional import REPORT, pooled


INVENTORY = Path(__file__).parent / 'inputs' / 'pnt_hel_sources.json'
GRID = range(28830, 50430, 30)
DATES = tuple(datetime(2025, 1, 1) + timedelta(days=i) for i in range(365))
THRESHOLDS = (10000, 3000, 1000)
HEL_SHA = '094ee939172bf462da346895aebdf2de446001f93bb0c824457d17435053a791'


def receivers(data):
    if sha256(data).hexdigest() != HEL_SHA:
        raise ValueError('unexpected Hel archive')
    values = np.full((2, len(DATES), len(GRID)), np.nan)
    days = {}
    with tarfile.open(fileobj=BytesIO(data), mode='r:gz') as archive:
        for i in (0, 1):
            name = f'./cn0_sidereal/dev_2025_v2_gps{i+1}.npz'
            with np.load(BytesIO(archive.extractfile(name).read()), allow_pickle=False) as a:
                doy = a['doys']
                if (a['band'].tolist() != ['G:1C'] or a['method'].tolist() != ['rolling']
                        or a['window'].tolist() != [3] or not np.array_equal(a['grid'], np.arange(0, 86400, 30))
                        or len(doy) != len(set(doy)) or min(doy) < 1 or max(doy) > 365
                        or a['dev'].shape != (len(doy), 2880)):
                    raise ValueError('unexpected Hel layout')
                days[f'gps{i+1}'] = doy.tolist()
                values[i, doy - 1] = -a['dev'][:, np.array(GRID) // 30]
    return values, days


def in_window(data, date):
    """Exclude records outside the requested day and padded scoring window."""
    prefix = date.strftime('LISS%Y%m%d').encode()
    keep = []
    for line in gzip.decompress(data).splitlines():
        # One pre-dawn record has leading NULs. Reject any in-window corruption.
        header = line.lstrip(b'\0')[:18]
        if len(header) != 18 or header[:4] != b'LISS' or not header[4:].isdigit():
            raise ValueError('unidentified RSTN record')
        if header[:12] == prefix and b'075400' <= header[12:] <= b'140600':
            keep.append(line)
    return gzip.compress(b'\n'.join(keep), compresslevel=1)


def verified(root, source):
    data = (root / source['name']).read_bytes()
    if sha256(data).hexdigest() != source['sha256']:
        raise ValueError('changed input: ' + source['name'])
    return data


def labels(root, sources):
    quiet = np.zeros((365, len(GRID)), dtype=bool)
    flux = np.full(quiet.shape, np.nan)
    by_name = {s['url'].rsplit('/', 1)[1].lower(): s for s in sources}
    if len(by_name) != len(sources) or len(sources) != 365:
        raise ValueError('invalid radio inventory')
    for i, date in enumerate(DATES):
        month = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()[date.month - 1]
        source = by_name[f'{date.day:02}{month}25.lis.gz']
        data = verified(root, source)
        seconds, _ = radio_seconds(in_window(data, date), date, 'LISS', 8)
        row = radio_labels(seconds, GRID, 18)
        for j, t in enumerate(GRID):
            quiet[i, j] = row[t]['label'] == 'quiet'
            if row[t]['n'] >= 27:
                flux[i, j] = row[t]['median_sfu']
    return quiet, flux


def score(values, quiet, flux):
    days = np.arange(1, 366)[:, None]
    both = np.isfinite(values).all(axis=0)
    cal = both & quiet & (days <= 90)
    if cal.sum() < 60:
        raise ValueError('insufficient calibration')
    scores, results = {}, {}
    for i, x in enumerate(values):
        center = np.median(x[cal])
        scale = 1.4826 * np.median(np.abs(x[cal] - center))
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError('insufficient scale')
        scores[f'gps{i+1}'] = (x - center) / scale
    scores['average'] = (scores['gps1'] + scores['gps2']) / 2
    for name, first, last in [('Q1', 1, 90), ('buffer', 91, 97), ('Q2_eval', 98, 181),
                              ('Q3', 182, 273), ('Q4', 274, 365), ('evaluation', 98, 365)]:
        period = (days >= first) & (days <= last)
        q = quiet & period & both
        summary = results[name] = dict(quiet=int(q.sum()), all_quiet=int((quiet & period).sum()),
            paired_days=int((q.sum(axis=1) > 0).sum()), paired=int((period & both).sum()),
            requested=int(period.sum()) * len(GRID), methods={}, levels={})
        for m, x in scores.items():
            ref = sorted(x[cal], reverse=True)
            cutoff = ref[len(ref) // 100]
            summary['methods'][m] = dict(cutoff=cutoff, quiet_alarms=int((x[q] > cutoff).sum()))
        for level in THRESHOLDS:
            target = period & (flux >= level)
            h = target & both
            observed = [DATES[i].date().isoformat() for i in np.flatnonzero(h.any(axis=1))]
            info = summary['levels'][str(level)] = dict(all_high=int(target.sum()), high=int(h.sum()),
                                                        observed_days=observed, methods={})
            if q.any() and h.any() and first >= 98:
                for m, x in scores.items():
                    cutoff = summary['methods'][m]['cutoff']
                    info['methods'][m] = dict(fixed_hits=int((x[h] > cutoff).sum()),
                        matched=matched_rate(x[q].tolist(), x[h].tolist(), .01))
    return results


def secondary(root, entries):
    """Compare the original high tags to additional telescopes, without retiming."""
    historical = json.loads(gzip.decompress(REPORT.read_bytes()))
    checks, subset = {}, []
    for case in historical['cases']:
        date = case['event']
        day = datetime.fromisoformat(date)
        event = case['days']['event']
        tags = {int(t) for t, r in event['radio'].items() if r['label'] == 'high'}
        high, observations = set(), {}
        for src in entries:
            if src.get('event') != date:
                continue
            data = verified(root, src)
            same = [line for line in gzip.decompress(data).splitlines()
                    if line[4:12] == date.replace('-', '').encode()]
            seconds, _ = radio_seconds(gzip.compress(b'\n'.join(same)), day, src['station'], src['width'])
            labels = radio_labels(seconds, range(min(tags), max(tags) + 30, 30), case['gpst_minus_utc'])
            observations[src['station']] = {str(t): labels[t] for t in sorted(tags)}
            high.update(t for t in tags if labels[t]['label'] == 'high')
        checks[date] = dict(primary=len(tags), overlap=len(high), secondaries=observations)
        if not high:
            continue
        for t in tags - high:
            event['radio'][str(t)]['label'] = 'unknown'
        # Preserve the original quiet set and calibration. Only the high subset changes.
        for data in case['days'].values():
            data['radio'] = {int(t): v for t, v in data['radio'].items()}
            for band in BANDS:
                for s, values in data['scores'][band].items():
                    data['scores'][band][s] = {int(t): x for t, x in values.items()}
        for name, sites in [('CORS', SITES), ('EPN', EUROPE)]:
            group = case['networks'][name]
            comps = {band: paired(case['days'], band, sites) for band in BANDS}
            group.update(comparisons=comps, dual=dual_control(case['days'], comps, sites))
        subset.append(case)
    return dict(checks=checks, matched={b: pooled(subset, b) for b in (*BANDS, 'dual')})


def lear_values(data, tags):
    """Read the six-character fourth-channel field as recorded, without calibration."""
    rows = {}
    for line in data.splitlines():
        fields = line.split()
        if len(fields) != 9 or len(fields[0]) != 6 or not fields[0].isdigit():
            raise ValueError('unexpected SRD layout')
        stamp = fields[0]
        t = int(stamp[:2]) * 3600 + int(stamp[2:4]) * 60 + int(stamp[4:])
        v = fields[4]
        if t in rows:
            rows[t] = None
        else:
            rows[t] = int(v) if len(v) == 6 and v.isdigit() and int(v) > 0 else None
    samples = [rows[t] for center in tags for t in range(int(center) - 15, int(center) + 15)
               if rows.get(t) is not None]
    return dict(seconds=len(samples), minimum=min(samples, default=None), maximum=max(samples, default=None))


def analyze(root):
    sources = json.loads(INVENTORY.read_text(encoding='utf8'))
    values, days = receivers(verified(root, sources['hel']))
    quiet, flux = labels(root, sources['san_vito'])
    result = score(values, quiet, flux)
    cross = {}
    for item in sources['australia']:
        day = datetime.fromisoformat(item['event']).timetuple().tm_yday
        indices = np.flatnonzero(flux[day - 1] >= 1000)
        tags = [GRID[int(j)] - 18 for j in indices]
        cross[item['event']] = dict(utc_s=tags, san_vito_sfu=flux[day - 1, indices].tolist(),
                                   learmonth=lear_values(verified(root, item), tags))
    return dict(available_doy=days, results=result, australia=cross,
                historical=secondary(root, sources['other']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_bytes((json.dumps(analyze(args.root), allow_nan=False,
                                        sort_keys=True, indent=2) + '\n').encode())
