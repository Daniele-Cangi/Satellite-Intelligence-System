"""Descriptive transfer of a 1% quiet-sample threshold across 2025.

Real observations are separated from a numerical shift of the final scores.
Hel scores are centred by the original publisher using neighbouring days.
"""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from .pnt_stability_inputs import DAYS, GRID, OUTPUT, SITES


PERIODS = {'early': (98, 181), 'summer': (182, 273), 'late': (274, 365),
           'evaluation': (98, 365)}
START, END = 240, 300


def cutoff(values):
    """Same strict upper-tail order statistic as the Hel background study."""
    if len(values) < 60 or not np.isfinite(values).all():
        raise ValueError('insufficient or invalid calibration')
    k = len(values) // 100
    return -np.partition(-values, k)[k]


def thresholds(score, quiet):
    """Return one threshold per day. The last seven days are a guard band."""
    fixed = cutoff(score[:90][quiet[:90]])
    daily = np.full((len(score), 1), np.nan)
    for i in range(97, len(score)):
        # Day D-35 through D-8 inclusive. Never look past the calendar cutoff.
        mask = quiet[i-35:i-7]
        if mask.any(axis=1).sum() >= 3 and mask.sum() >= 1200:
            daily[i, 0] = cutoff(score[i-35:i-7][mask])
    return fixed, daily


def trailing(x):
    """Past-only ranks and location residual, including every finite past score."""
    valid = np.zeros(x.shape, dtype=bool)
    normal = np.zeros_like(valid)
    conservative = np.zeros_like(valid)
    delayed = np.zeros_like(valid)
    delayed_valid = np.zeros_like(valid)
    residual = np.full(x.shape, np.nan)
    for i, day in enumerate(x):
        if not np.isfinite(day).any():
            continue
        past = np.lib.stride_tricks.sliding_window_view(day[:-1], START)
        now = day[START:]
        n = np.isfinite(past).sum(axis=1)
        valid[i, START:] = (n >= 180) & np.isfinite(now)
        # Greater than the (k+1)th largest iff at most k past values are >= now.
        greater_equal = (past >= now[:, None]).sum(axis=1)
        normal[i, START:] = valid[i, START:] & (greater_equal <= n // 100)
        conservative[i, START:] = valid[i, START:] & (greater_equal + 1 <= (n + 1) // 100)
        # A separate reference with a 30-minute guard for persistent deviations.
        reference = past[:, :180]
        complete = np.isfinite(reference).all(axis=1) & np.isfinite(now)
        delayed_valid[i, START:] = complete
        delayed[i, START:] = complete & ((reference >= now[:, None]).sum(axis=1) <= 1)
        ok = valid[i, START:]
        if ok.any():
            residual[i, START:][ok] = now[ok] - np.nanmedian(past[ok], axis=1)
    return valid, normal, conservative, residual, (delayed_valid, delayed)


def decisions(x, fixed, daily, residual_cutoff=None, calibration=None):
    valid, normal, conservative, residual, delayed = trailing(x)
    if residual_cutoff is None:
        residual_cutoff = cutoff(residual[:90][calibration & valid[:90]])
    return {'fixed': (np.isfinite(x), x > fixed),
            'monthly': (np.isfinite(x) & np.isfinite(daily), x > daily),
            'two_hours': (valid, normal),
            'rank_limit': (valid, conservative),
            'guarded': delayed,
            'centered': (valid, residual > residual_cutoff)}, residual_cutoff


def summarize(mask, alarms):
    """Runs restart across midnight, unknown labels, gaps and quiet non-alarms."""
    hits = mask & alarms
    starts = hits & ~np.pad(hits[:, :-1], ((0, 0), (1, 0)))
    n = mask.sum(axis=1)
    per_day = hits.sum(axis=1)[n > 0] / n[n > 0]
    return dict(quiet=int(n.sum()), days=int(len(per_day)), alarms=int(hits.sum()),
                runs=int(starts.sum()), fraction=float(hits.sum() / n.sum()) if n.sum() else None,
                daily_p95=float(np.quantile(per_day, .95)) if len(per_day) else None,
                worst_day=float(per_day.max()) if len(per_day) else None)


def stress(x, common, original, fixed, daily, residual_cutoff):
    """A synthetic 30-minute score step on fully observed, quiet matched blocks."""
    use = common[:, START:END].all(axis=1)
    if not use.any():
        return dict(blocks=0)
    changed = x[use].copy()
    changed[:, START:END] += 3.
    shifted, _ = decisions(changed, fixed, daily[use], residual_cutoff)
    out = dict(blocks=int(use.sum()), days=(np.flatnonzero(use) + 1).tolist(), methods={})
    for method, (_, hits) in shifted.items():
        def count(arr):
            block = arr[:, START:END]
            return dict(first=int(block[:, 0].sum()), first_five_min=int(block[:, :10].sum()),
                        last_five_min=int(block[:, -10:].sum()), last=int(block[:, -1].sum()),
                        total=int(block.sum()))
        out['methods'][method] = dict(unmodified=count(original[method][1][use]),
                                      synthetic=count(hits))
    return out


def evaluate(score, quiet):
    q = quiet & np.isfinite(score)
    fixed, daily = thresholds(score, q)
    decisions_by_method, residual_cutoff = decisions(score, fixed, daily, calibration=q[:90])
    paired = q & np.logical_and.reduce([v for v, _ in decisions_by_method.values()])
    out = dict(fixed_cutoff=float(fixed), residual_cutoff=float(residual_cutoff),
               calibration=summarize(q[:90], score[:90] > fixed),
               numerical_step=stress(score, paired, decisions_by_method, fixed, daily, residual_cutoff),
               methods={})
    for name, (valid, alarm) in decisions_by_method.items():
        methods = out['methods'][name] = {}
        for label, (first, last) in PERIODS.items():
            sl = slice(first-1, last)
            methods[label] = dict(available=summarize((q & valid)[sl], alarm[sl]),
                                  paired=summarize(paired[sl], alarm[sl]))
        deviations = [abs(methods[k]['paired']['fraction'] - .01) for k in PERIODS
                      if k != 'evaluation' and methods[k]['paired']['fraction'] is not None]
        methods['max_abs_period_error'] = max(deviations) if len(deviations) == 3 else None
    return out


def group(raw, quiet, names, requested):
    present = np.isfinite(raw).all(axis=0)
    q = quiet & present
    scores, result = [], {}
    for name, values in zip(names, raw, strict=True):
        cal = values[:90][q[:90]]
        center = np.median(cal)
        scale = 1.4826 * np.median(np.abs(cal - center))
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError('invalid calibration scale')
        score = np.where(present, (values - center) / scale, np.nan)
        scores.append(score)
        result[name] = dict(center=float(center), scale=float(scale), **evaluate(score, q))
    # Median of two is their arithmetic mean.
    result['combined'] = evaluate(np.median(scores, axis=0), q)
    period = (np.arange(1, len(quiet)+1) >= 98) & requested
    return dict(requested=int(period.sum()) * len(GRID), observed=int(present[period].sum()),
                requested_quiet=int(quiet[period].sum()), observed_quiet=int(q[period].sum()),
                scores=result)


def analyze(source, strict=False):
    quiet = np.asarray(source['quiet'], dtype=bool)
    hel = np.asarray(source['hel'], dtype=float)
    epn = np.full((len(SITES), 365, len(GRID)), np.nan)
    expected = {(site, d) for site in SITES for d in DAYS}
    missing = []
    for row in source['epn']:
        s, doy = row['site'], row['doy']
        expected.remove((s, doy))
        if row['status'] != 'READ':
            missing.append(dict(site=s, doy=doy, status=row['status'], reason=row.get('reason')))
            continue
        if strict and row['counts'].get('glonass_only_updates'):
            missing.append(dict(site=s, doy=doy, status='REJECTED',
                                reason='nonstandard RINEX epoch requires explicit interpretation'))
            continue
        epn[SITES.index(s), doy-1] = row['scores']
    if expected:
        raise ValueError('incomplete input inventory')
    return dict(excluded=missing,
                hel=group(hel, quiet, ('gps1', 'gps2'), np.ones(365, dtype=bool)),
                epn=group(epn, quiet, SITES, np.isin(np.arange(1, 366), DAYS)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--scores', type=Path, default=OUTPUT)
    parser.add_argument('--strict', action='store_true', help='reproduce original whole-day exclusions')
    args = parser.parse_args()
    report = analyze(json.loads(gzip.decompress(args.scores.read_bytes())), strict=args.strict)
    args.output.write_bytes((json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n').encode())
