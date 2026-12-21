"""Evaluate short-history threshold transfer on the exposed solar events."""

import argparse
from datetime import datetime, timedelta
import gzip
import json
from pathlib import Path
from statistics import median

import numpy as np

from .pnt_alarm_stability import START, cutoff, trailing
from .pnt_solar_radio import BANDS, CASES, load_day, matched_rate
from .pnt_solar_regional import METHODS, REPORT, choose, fused


def extended(root, original, params, delta):
    date, hour, offset, station, width = params
    midnight = datetime.fromisoformat(date) - timedelta(days=delta)
    grid = range(hour * 3600 + 30 - START * 30, (hour + 3) * 3600 + 30, 30)
    extra = load_day(root, midnight, grid, offset, station, width)
    for site, source in extra['sources'].items():
        if source.get('sha256') != original['sources'][site].get('sha256'):
            raise ValueError('input differs from v1')
    for band in BANDS:
        overlap = {s: {str(t): v for t, v in x.items() if t >= grid[START]}
                   for s, x in extra['scores'][band].items()}
        if overlap != original['scores'][band]:
            raise ValueError('overlap differs from v1')
    if {str(t): extra['radio'][t] for t in grid[START:]} != original['radio']:
        raise ValueError('radio overlap differs from v1')
    return extra


def series(day, scales, sites, choices):
    scores = np.full((len(METHODS), len(day['radio'])), np.nan)
    labels = []
    for j, (_, label, row) in enumerate(fused(day, scales)):
        labels.append(label)
        for i, method in enumerate(METHODS[:-1]):
            scores[i, j] = row.get(choices[method], np.nan)
        peers = [row[s] for s in sites if s in row]
        if len(peers) >= 3:
            scores[-1, j] = median(peers)
    return scores, np.array(labels)


def matched_margins(event, labels, common, prior, prior_residual, residual, signals):
    """Rank the signed distance from each method's own time-varying boundary."""
    margins = dict(fixed=event - prior[:, None], centered=residual - prior_residual[:, None])
    for method in ('two_hours', 'rank_limit', 'guarded'):
        values = margins[method] = np.full(event.shape, np.nan)
        for i, series_row in enumerate(event):
            for j in np.flatnonzero(common):
                past = series_row[j-START:j-60 if method == 'guarded' else j]
                ref = sorted(past[np.isfinite(past)], reverse=True)
                k = (len(ref)+1)//100 - 1 if method == 'rank_limit' else len(ref)//100
                values[i, j] = series_row[j] - ref[k]
    out = {}
    for method, matrix in margins.items():
        if not np.array_equal(matrix[:, common] > 0, signals[method][1][:, common]):
            raise ValueError('inconsistent transferred decision')
        out[method] = {}
        for m, row in zip(METHODS, matrix):
            q = row[common & (labels == 'quiet')].tolist()
            h = row[common & (labels == 'high')].tolist()
            if q and h:
                out[method][m] = matched_rate(q, h, .01)
    return out


def compare(days, case, name):
    scales = {b: case['networks'][name]['comparisons'][b]['scales'] for b in BANDS}
    sites, choices = choose(case['days']['calibration'], scales, case['event'], case['gpst_minus_utc'])
    if len(sites) < 3:
        return dict(status='INSUFFICIENT_SITES')
    cal, cal_labels = series(days['calibration'], scales, sites, choices)
    event, labels = series(days['event'], scales, sites, choices)
    mask = (cal_labels == 'quiet') & np.isfinite(cal).all(axis=0)
    mask[:START] = False
    if mask.sum() < 60:
        return dict(status='INSUFFICIENT_CALIBRATION')
    _, _, _, cal_residual, _ = trailing(cal)
    centered = mask & np.isfinite(cal_residual).all(axis=0)
    if centered.sum() < 60:
        return dict(status='INSUFFICIENT_HISTORY')
    prior = np.array([cutoff(x[mask]) for x in cal])
    prior_residual = np.array([cutoff(x[centered]) for x in cal_residual])
    valid, normal, conservative, residual, delayed = trailing(event)
    signals = dict(fixed=(np.isfinite(event), event > prior[:, None]),
                   two_hours=(valid, normal), rank_limit=(valid, conservative),
                   centered=(valid, residual > prior_residual[:, None]), guarded=delayed)
    supported = {k: v.all(axis=0) for k, (v, _) in signals.items()}
    for m in supported.values():
        m[:START] = False
    common = np.logical_and.reduce(list(supported.values()))

    def evaluate(support, alerts):
        out = {}
        for label in ('quiet', 'high'):
            use = support & (labels == label)
            out[label] = dict(n=int(use.sum()), **{m: int(x[use].sum()) for m, x in zip(METHODS, alerts)})
        return out

    return dict(status='EVALUATED', choices=choices, fixed=prior.tolist(),
                centered=prior_residual.tolist(), calibration=int(mask.sum()),
                matched=matched_margins(event, labels, common, prior, prior_residual, residual, signals),
                calibration_centered=int(centered.sum()),
                methods={m: dict(available=evaluate(supported[m], alerts), paired=evaluate(common, alerts))
                         for m, (_, alerts) in signals.items()})


def analyze(root):
    cases = json.loads(gzip.decompress(REPORT.read_bytes()))['cases']
    out = {}
    for case, params in zip(cases, CASES, strict=True):
        if case['event'] != params[0]:
            raise ValueError('case order differs')
        days = {k: extended(root, case['days'][k], params, i)
                for i, k in enumerate(('event', 'calibration'))}
        out[case['event']] = {name: compare(days, case, name) for name in case['networks']}
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('solar', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_bytes((json.dumps(analyze(args.solar), sort_keys=True, indent=2,
                                        allow_nan=False) + '\n').encode())
