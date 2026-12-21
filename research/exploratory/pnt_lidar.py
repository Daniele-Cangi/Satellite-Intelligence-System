"""Replay the laser-only NCLT movement comparison from reduced measurements."""

import argparse
from collections import Counter
import gzip
import json

import numpy as np

from .pnt_lidar_inputs import LAGS, OFFSETS, RAW
from .pnt_motion import label
from .pnt_motion_inputs import DAYS, OUTPUT, SECOND
from .pnt_motion_joint import REFERENCE, block, compare


SUMMARY = RAW.parent / 'pnt_lidar_summary_v1.json'
# Planar offsets from the laser, in its own axes (upside-down installation).
BODY = -.28
ANTENNAS = (-.28+.25j, -.52)
SHIFTS = dict(nominal=[0], quarter=[0, -250_000, 250_000], second=[0, -SECOND, SECOND])


def quality(path):
    if path is None:
        return 'gap'
    t, x, y, h, n, g = np.asarray(path).T
    if len(t) != len(OFFSETS) or (abs(t - OFFSETS) > 60_000).any():
        raise ValueError('laser time outside sampling bin')
    if min(n[1:]) < 10 or min(g[1:]) < 50:
        return 'geometry'
    dt = np.diff(t) / SECOND
    v = np.diff(x + 1j*y) * .001 * np.exp(-1j*h[:-1]*.001) / dt
    lateral = v.imag - .28 * np.diff(h) * .001 / dt
    jitter = np.percentile(abs(np.diff(v)), 90)
    side = np.percentile(abs(lateral), 90)
    if jitter < .4 and side < .24:
        return 'strict'
    return 'relaxed' if jitter < .6 and side < .36 else 'unstable'


def distance(path, endpoints, arm, shifts):
    """Envelope for all combinations of the two tag offsets, no extrapolation."""
    t, x, y, h = np.asarray(path)[:, :4].T
    pos = (x + 1j*y) * .001 + arm * np.exp(1j*h*.001)
    q = np.add.outer(endpoints, shifts)
    if q.min() < t[0] or q.max() > t[-1]:
        raise ValueError('laser path too short')
    start, end = np.interp(q, t, pos)
    d = abs(np.subtract.outer(start, end))
    return round(float(d.min()), 4), round(float(d.max()), 4)


def outcome(path, ends, measured, shifts):
    if any(v is None for v in measured):
        return 'missing_endpoint'
    flags = []
    for tags, d, arm in zip(ends, measured, ANTENNAS, strict=True):
        if None in tags or abs(tags[0]) > 550_000 or abs(tags[1]-10*SECOND) > 550_000:
            raise ValueError('inconsistent endpoint')
        lo, hi = distance(path, tags, arm, shifts)
        if lo < 5:
            return 'below_motion'
        flags.append(label([d, lo, hi], False))
    if 'moving_ambiguous' in flags:
        return 'ambiguous'
    a, b = [flag == 'moving_anomaly' for flag in flags]
    if a and b:
        return 'both'
    return 'garmin_only' if a else 'novatel_only' if b else 'control'


def quantiles(data):
    x = np.asarray(data, dtype=float)
    return dict(n=len(x), median=round(float(np.median(x)), 5),
                p95=round(float(np.percentile(x, 95)), 5),
                maximum=round(float(max(x)), 5)) if len(x) else dict(n=0)


def session(record, file, ref):
    for other in (file, ref):
        if (other['day'], other['first'], other['sha256']) != (
                record['day'], record['first'], record['sensor_sha256']):
            raise ValueError('inconsistent grid')
    audit = Counter()
    turns, errors, old_skew, new_skew, bracket = [], [], [], [], []
    tests = {k: [] for k in (*SHIFTS, 'relaxed', 'old_common', 'new_common')}
    for path, gps, lag, a, b, bounds in zip(record['paths'], record['receivers'], record['turns'],
                                          file['gps'], file['gps_rtk'], ref['bounds'], strict=True):
        status = quality(path)
        audit[status] += 1
        ends, (old, before), (new, after) = gps
        audit['old_score'] += int(before is not None)
        audit['new_score'] += int(after is not None)
        common = before is not None and after is not None
        if common:
            audit['both_scores'] += 1
            for u, v in zip(old, new, strict=True):
                if u is not None and v is not None:
                    old_skew.append(u)
                    new_skew.append(v)
        if status == 'strict':
            turns.extend(lag)
            body = distance(path, [0, 10*SECOND], BODY, [0])[0]
            if body >= 5 and bounds[0] is not None:
                errors.append(abs(body - (bounds[0]+bounds[1]) / 2))
            t = np.asarray(path)[:, 0]
            for tags in ends:
                for tag in tags:
                    if tag is not None:
                        bracket.append(int(min(abs(t-tag))))
        for mode, rows in tests.items():
            support = status == 'strict' or (mode == 'relaxed' and status == 'relaxed')
            key = outcome(path, ends, [a[0], b[0]], SHIFTS.get(mode, [0])) if support else 'no_reference'
            score = before if mode == 'old_common' else after
            if mode.endswith('_common') and not common:
                score = None
            rows.append((key, *(score or [None, None])))
    if len(tests['nominal']) != file['windows']:
        raise ValueError('incomplete laser inventory')
    return dict(day=file['day'], counts=audit, turns=turns, errors=errors,
                old_skew=old_skew, new_skew=new_skew, bracket=bracket, tests=tests)


def timing(days, frozen=None):
    pooled = {k: [r for d in days for r in d[k]]
              for k in ('old_skew', 'new_skew', 'bracket', 'errors', 'turns')}
    profile = pooled.pop('turns')
    report = {k: quantiles(v) for k, v in pooled.items()}
    report['counts'] = dict(sum((d['counts'] for d in days), Counter()))
    report['turns'] = len(profile)
    if profile:
        # Absolute turn angle error, microradians. Lag sign is KVH minus laser.
        loss = np.median(profile, axis=0)
        best = min(range(len(LAGS)), key=lambda i: (loss[i], abs(LAGS[i])))
        if frozen is None:
            frozen = int(LAGS[best])
        report.update(best_ms=int(LAGS[best]), frozen_ms=frozen,
                      frozen_error=float(loss[list(LAGS).index(frozen)]),
                      zero_error=float(loss[len(LAGS)//2]), profile=loss.tolist())
    return report


def study(records, files, grids):
    if [r['day'] for r in records] != DAYS:
        raise ValueError('laser roster mismatch')
    days = [session(*args) for args in zip(records, files, grids, strict=True)]
    groups = dict(A=days[9:18], B=days[18:])
    train = timing(days[:9])
    fixed = train['best_ms']
    result = dict(timing=dict(training=train, **{k: timing(v, fixed) for k, v in groups.items()}),
                  daily={d['day']: timing([d], fixed) for d in days})
    for mode in days[0]['tests']:
        rows = [r for d in days[:9] for r in d['tests'][mode]]
        controls = [[s, p] for k, s, p in rows if k == 'control' and p is not None]
        cuts = {}
        if len(controls) >= 100:
            cuts = dict(zip(('step', 'pair'), map(float, np.quantile(
                controls, .99, axis=0, method='higher'))))
        result[mode] = dict(cuts=cuts, training=compare(rows, cuts),
                            **{k: block({d['day']: d['tests'][mode] for d in v}, cuts)
                               for k, v in groups.items()})
    return result


def replay(*, prefix=False):
    records, files, grids = (json.loads(gzip.decompress(p.read_bytes()))
                             for p in (RAW, OUTPUT, REFERENCE))
    if prefix:
        path = RAW.parent / 'pnt_lidar_prefix_v1.json.gz'
        extra, = json.loads(gzip.decompress(path.read_bytes()))
        if (extra['status'] != 'PREFIX' or records[-1]['status'] != 'REJECTED'
                or extra['sha256'] != records[-1]['sha256']
                or extra['receivers'] != records[-1]['receivers']):
            raise ValueError('inconsistent prefix evidence')
        records[-1] = extra
    return study(records, files, grids)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', action='store_true', help='Post hoc sensitivity only')
    args = parser.parse_args()
    print(json.dumps(replay(prefix=args.prefix), sort_keys=True, indent=2, allow_nan=False))
