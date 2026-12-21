"""Post-hoc sensitivity checks on the exposed P2 solar report, no new data.

One alert per region and tag. Two local reference choices use only D-1
observations and a nominal time, never event-day availability or flux.
Run python -m research.exploratory.pnt_solar_regional from the repo root.
"""

from datetime import datetime
import gzip
import json
from pathlib import Path
from statistics import median

from .pnt_solar_radio import BANDS, compare, solar_elevation, standardized


REPORT = Path(__file__).parent / 'results' / 'pnt_solar_radio_v1.json.gz'
METHODS = ('coverage', 'elevation', 'network')


def pooled(cases, band):
    """Sum matched expected hits without retuning individual site-date ROCs."""
    rows = []
    for case in cases:
        for group in case['networks'].values():
            sites = group['dual'] if band == 'dual' else group['comparisons'][band]['sites']
            rows.extend(x for x in sites.values() if x['methods']['local']['status'] == 'EVALUATED')
    n = sum(x['support']['high'] for x in rows)
    rates = {m: sum(x['methods'][m]['matched']['0.01']['expected_hits'] for x in rows) / n
             for m in ('local', 'combined')}
    return dict(high=n, **rates, gain=rates['combined'] - rates['local'])


def fused(day, scales):
    for t, radio in day['radio'].items():
        a, b = [standardized(day, band, t, scales[band]) for band in BANDS]
        yield t, radio['label'], {s: (a[s] + b[s]) / 2 for s in a.keys() & b.keys()}


def choose(cal, scales, date, offset):
    """Pick two controls with deterministic site-name tie breaking."""
    quiet = [values for _, label, values in fused(cal, scales) if label == 'quiet']
    midpoint = min(map(int, cal['radio'])) - 30 + 5400 - offset
    eligible = {}
    for site in sorted(scales['S1'].keys() & scales['S2'].keys()):
        n = sum(site in values for values in quiet)
        xyz = cal['sources'][site].get('approx_xyz_m')
        if n >= 60 and xyz:
            angle = solar_elevation(xyz, datetime.fromisoformat(date), midpoint)
            eligible[site] = dict(coverage=n, elevation=angle)
    choices = {m: max(eligible, key=lambda s: eligible[s][m]) for m in METHODS[:2]} if eligible else {}
    return eligible, choices


def regional(case, name):
    scales = {b: case['networks'][name]['comparisons'][b]['scales'] for b in BANDS}
    days = case['days']
    sites, choices = choose(days['calibration'], scales, case['event'], case['gpst_minus_utc'])
    result = dict(eligible=sites, choices=choices, status='INSUFFICIENT_SUPPORT')
    records = {'cal': [], 'quiet': [], 'high': []}
    available = {m: {'quiet': [], 'high': []} for m in METHODS}
    labels = {'quiet': 0, 'high': 0}
    for split in ('calibration', 'event'):
        for t, label, values in fused(days[split], scales):
            if label not in labels or (split == 'calibration' and label != 'quiet'):
                continue
            row = {m: values[s] for m, s in choices.items() if s in values}
            active = [values[s] for s in sites if s in values]
            if len(active) >= 3:
                row['network'] = median(active)
            if split == 'event':
                labels[label] += 1
                for m, x in row.items():
                    available[m][label].append((int(t), x))
            if len(row) == len(METHODS):
                records['cal' if split == 'calibration' else label].append((int(t), row))
    result.update(labels=labels, paired={k: len(v) for k, v in records.items()})
    methods = {}
    for m in METHODS:
        stats = compare(**{k: [r[m] for _, r in group] for k, group in records.items()})
        if stats['status'] != 'EVALUATED':
            return result
        cutoff = stats['fixed']['cutoff']
        methods[m] = dict(matched=stats['matched'], fixed=stats['fixed'],
                          available={k: len(v) for k, v in available[m].items()},
                          alarm_tags={k: sorted(t for t, x in v if x > cutoff)
                                      for k, v in available[m].items()})
    return dict(result, status='EVALUATED', methods=methods)


def analyze(report):
    cases = report['cases']
    omit, regions = {}, {}
    for case in cases:
        date = case['event']
        remaining = [other for other in cases if other['event'] != date]
        omit[date] = {band: pooled(remaining, band) for band in (*BANDS, 'dual')}
        regions[date] = {name: regional(case, name) for name in case['networks']}
    return dict(omit=omit, regions=regions)


if __name__ == '__main__':
    print(json.dumps(analyze(json.loads(gzip.decompress(REPORT.read_bytes()))),
                     indent=2, sort_keys=True, allow_nan=False))
