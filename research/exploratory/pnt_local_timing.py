"""Descriptive timing and persistence audit. No RF classifier or UTC claim."""

import gzip
import json
from statistics import median

import numpy as np

from .pnt_local_inputs import OUTPUT


def longest(flags):
    best = run = 0
    for hit in flags:
        run = run + 1 if hit else 0
        best = max(best, run)
    return best


def period(rows):
    observed, lost, far, visible = [], [], [], []
    for row in rows:
        counts = row.get('counts', {})
        observed.append(counts.get('gps', 0) >= 30)
        zero, positive = counts.get('lost', 0), counts.get('fix', 0)
        lost.append(2 * zero > zero + positive if zero + positive >= 30 else None)
        far.append(row['shift_m'] > 100 if row['shift_m'] is not None else None)
        if row.get('gsv', 0) >= 30:
            visible.append(row['strength'])
    return dict(minutes=len(rows), observed=sum(observed),
                classified=sum(x is not None for x in lost),
                loss=lost.count(True), longest_loss=longest(lost),
                positions=sum(x is not None for x in far),
                far=far.count(True), longest_far=longest(far),
                strength_minutes=len(visible), median_dbhz=median(visible) if visible else None)


def evaluate_event(event):
    result = {k: event[k] for k in ('id', 'start', 'end', 'cohort')}
    result['modules'] = []
    for record in event['series']:
        body = record['during']
        stats = {k: period(record[k]) for k in ('before', 'during', 'after')}
        stats.update(device=record['device'], reference_minutes=record['reference_minutes'],
                     interior=period(body[5:-5]), last_third=period(body[2*len(body)//3:]))
        result['modules'].append(stats)
    return result


def thermal(session):
    if session['status'] != 'READ':
        return dict(status=session['status'])
    data = np.asarray(session['bins'], dtype=float).reshape(-1, 3)
    fit = data[data[:, 0] < 480]
    test = data[data[:, 0] >= 480]
    stats = dict(train=len(fit), test=len(test), requested=session['requested'],
                 blocked=session['blocked'])
    if min(len(fit), len(test)) < 100:
        return dict(stats, status='INSUFFICIENT')
    x = np.polynomial.polynomial.polyvander(fit[:, 1], 2)
    beta, _, rank, _ = np.linalg.lstsq(x, fit[:, 2], rcond=None)
    if rank != 3:
        return dict(stats, status='SINGULAR')
    lo, hi = min(fit[:, 1]), max(fit[:, 1])
    constant = median(fit[:, 2])
    expected = np.polynomial.polynomial.polyval(test[:, 1], beta)
    inside = (lo <= test[:, 1]) & (test[:, 1] <= hi)
    result = dict(stats, status='FIT', constant=float(constant), coefficients=beta.tolist(),
                  train_c=[float(lo), float(hi)],
                  test_c=[float(min(test[:, 1])), float(max(test[:, 1]))])
    for key, keep in [('all', np.ones(len(test), bool)), ('inside', inside), ('outside', ~inside)]:
        actual = test[keep, 2]
        result[key] = dict(n=len(actual))
        if len(actual):
            result[key].update(constant_mae=float(np.mean(abs(actual - constant))),
                               quadratic_mae=float(np.mean(abs(actual - expected[keep]))))
    return result


def study(source):
    return dict(events=[evaluate_event(e) for e in source['events']],
                chamber={k: thermal(v) for k, v in source['lab'].items()})


if __name__ == '__main__':
    source = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    print(json.dumps(study(source), indent=2, sort_keys=True, allow_nan=False))
