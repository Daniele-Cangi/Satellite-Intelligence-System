"""Held-out NCLT movement comparison with separate endpoint measurements."""

from collections import Counter
import gzip
import json

import numpy as np

from .pnt_motion_archives import DAYS
from .pnt_motion_inputs import OUTPUT, RECEIVERS


def label(row, stress):
    measured = row[0]
    lo, hi = row[3:5] if stress else row[1:3]
    if measured is None:
        return 'no_fix_endpoints'
    if lo is None or hi is None:
        return 'no_reference'
    motion = 'moving' if lo >= 5 else 'short' if hi <= 1 else 'intermediate'
    if measured > hi + 10 or measured < lo - 10:
        quality = 'anomaly'
    elif max(abs(measured - lo), abs(measured - hi)) <= 3:
        quality = 'consistent'
    else:
        quality = 'ambiguous'
    return motion + '_' + quality


def classes(files, target, stress):
    rows = []
    for file in files:
        if file['status'] != 'READ':
            continue
        if len(file[target]) != file['windows']:
            raise ValueError('incomplete window inventory')
        for row in file[target]:
            if row[-1] is not None and row[-2] is None:
                raise ValueError('paired score without local score')
            rows.append((file['day'], label(row, stress), row[-2], row[-1]))
    return rows


def matched(low, high):
    """Test-set discrimination only. Randomize ties to spend exactly 1% in expectation."""
    if not len(low) or not len(high):
        return None
    budget = len(low) * .01
    cut = np.sort(low)[::-1][int(budget)]
    weight = (budget - (low > cut).sum()) / (low == cut).sum()
    return dict(cut=float(cut), weight=float(weight),
                expected=float((high > cut).sum() + weight * (high == cut).sum()))


def counts(rows, cuts):
    stats = {}
    for _, key, local, pair in rows:
        rec = stats.setdefault(key, Counter())
        rec['total'] += 1
        if local is not None:
            rec['local_available'] += 1
        if pair is None:
            continue
        rec['paired'] += 1
        rec['over100'] += int(pair > 100)
        if cuts:
            rec['local_hits'] += int(local > cuts['local'])
            rec['pair_hits'] += int(pair > cuts['pair'])
    return {name: dict(v) for name, v in stats.items()}


def scores(rows, quality):
    return np.array([[local, pair] for _, key, local, pair in rows
                     if key == 'moving_' + quality and pair is not None], float).reshape(-1, 2)


def evaluate(rows, cuts):
    low, high = scores(rows, 'consistent'), scores(rows, 'anomaly')
    days = len({d for d, key, _, pair in rows if key == 'moving_anomaly' and pair is not None})
    data = counts(rows, cuts)
    result = dict(counts=data, anomaly_days=days,
                  matched={name: matched(low[:, j], high[:, j])
                           for j, name in enumerate(('local', 'pair'))})
    if not cuts or not len(low) or not len(high):
        return dict(result, status='INSUFFICIENT')
    positive, negative = data['moving_anomaly'], data['moving_consistent']
    result['criteria'] = dict(
        sample=len(high) >= 30 and len(low) >= 300 and days >= 3,
        coverage=all(c['paired'] >= .7 * c['total'] for c in (positive, negative)),
        control=negative['pair_hits'] / len(low) <= .015,
        frozen_gain=positive['pair_hits'] > positive['local_hits'],
        matched_gain=result['matched']['pair']['expected'] > result['matched']['local']['expected'])
    result['status'] = 'MET' if all(result['criteria'].values()) else 'NOT_MET'
    return result


def compare(files, target, stress):
    train = classes(files[:9], target, stress)
    reference = scores(train, 'consistent')
    cuts = {}
    if len(reference) >= 100:
        cuts = {name: float(np.quantile(reference[:, j], .99, method='higher'))
                for j, name in enumerate(('local', 'pair'))}
    result = dict(cuts=cuts, training=counts(train, cuts))
    for group, block in [('A', files[9:18]), ('B', files[18:])]:
        rows = classes(block, target, stress)
        stats = evaluate(rows, cuts)
        daily, sensitivity = {}, {}
        for f in block:
            day = f['day']
            daily[day] = counts([r for r in rows if r[0] == day], cuts)
            sub = evaluate([r for r in rows if r[0] != day], cuts)
            pos = sub['counts'].get('moving_anomaly', {})
            neg = sub['counts'].get('moving_consistent', {})
            if cuts and pos.get('paired') and neg.get('paired'):
                sensitivity[day] = dict(
                    control=neg['pair_hits'] / neg['paired'],
                    gain=(pos['pair_hits'] - pos['local_hits']) / pos['paired'],
                    matched_gain=(sub['matched']['pair']['expected']
                                  - sub['matched']['local']['expected']) / pos['paired'])
            else:
                sensitivity[day] = None
        stats.update(daily=daily, omit_one=sensitivity)
        result[group] = stats
    return result


def study(files):
    if [f['day'] for f in files] != DAYS:
        raise ValueError('session roster mismatch')
    return {target: {name: compare(files, target, stress)
                     for name, stress in [('stress', True), ('nominal', False)]}
            for target in RECEIVERS}


if __name__ == '__main__':
    files = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    print(json.dumps(study(files), sort_keys=True, indent=2, allow_nan=False))
