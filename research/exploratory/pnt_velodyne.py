"""Coverage, relative clock and transfer checks on the fixed early-route sample."""

from collections import Counter
import gzip
import json

import numpy as np

from . import pnt_lidar as planar
from .pnt_motion_inputs import DAYS, OUTPUT
from .pnt_motion_joint import REFERENCE, block
from .pnt_velodyne_inputs import RAW
from .pnt_velodyne_scan import GRID, PERIOD


SUMMARY = RAW.parent / 'pnt_velodyne_summary_v1.json'
ARMS = ((0., -.25, -.51), (-.24, 0., -1.24))


def unpack(path):
    data = np.asarray(path)
    if (data.shape != (len(GRID), 16) or not np.isfinite(data).all()
            or not np.array_equal(data[:, 0], GRID)):
        raise ValueError('invalid path grid')
    return data[:, 1:4]*.001, data[:, 4:13].reshape(-1, 3, 3)*1.e-6


def quality(path):
    if path is None:
        return 'unavailable'
    pos, attitude = unpack(path)
    if any(n < 120 or strength < 5 for *_, n, strength, _ in path[1:]):
        return 'geometry'
    velocity = np.einsum('nji,nj->ni', attitude[:-1], np.diff(pos, axis=0)/.4)
    if (max(np.linalg.norm(velocity, axis=1)) > 2.1 or max(abs(velocity[:, 1])) > .5
            or max(abs(velocity[:, 2])) > .55
            or max(np.linalg.norm(np.diff(velocity, axis=0), axis=1)) > 1.1):
        return 'unstable'
    return 'accepted'


def trajectory(path, arm):
    """Horizontal positions in the initial body axes. No external gravity alignment."""
    pos, attitude = unpack(path)
    x, y = (pos + attitude @ arm)[:, :2].T
    # Adapt to the earlier endpoint interpolator. Mounting offset already applied.
    return np.column_stack((GRID, x*1000, y*1000, np.zeros(len(x))))


def outcome(path, ends, measured, shifts):
    if None in measured:
        return 'missing_endpoint'
    # The earlier classifier takes an envelope per antenna. Share its exact labels.
    bounds = []
    for arm, tags in zip(ARMS, ends, strict=True):
        if None in tags or abs(tags[0]) > 550000 or abs(tags[1]-10000000) > 550000:
            raise ValueError('inconsistent endpoint')
        bounds.append(planar.distance(trajectory(path, arm), tags, 0, shifts))
    if min(lo for lo, _ in bounds) < 5:
        return 'below_motion'
    flags = [planar.label([d, lo, hi], False)
             for d, (lo, hi) in zip(measured, bounds, strict=True)]
    if 'moving_ambiguous' in flags:
        return 'ambiguous'
    a, b = [v == 'moving_anomaly' for v in flags]
    if a and b:
        return 'both'
    return 'garmin_only' if a else 'novatel_only' if b else 'control'


def clock_summary(clocks):
    gaps = intervals = blocks = 0
    residual = []
    for entry in clocks:
        span = 0
        for dt, n in entry['histogram']:
            if dt <= 0 or n <= 0:
                raise ValueError('invalid interval')
            intervals += n
            span += dt*n
            gaps += n * (abs(dt-PERIOD) >= PERIOD/2)
        if span != entry['last']-entry['first']:
            raise ValueError('clock span mismatch')
        blocks += entry['blocks']
        residual.extend(abs(t-100*PERIOD) for t in entry['durations'])
    return dict(intervals=intervals, off_cadence=gaps, blocks=blocks,
                residual_us=planar.quantiles(residual))


def cohort(records, old, files, grids, cuts):
    counts, reasons = Counter(), Counter()
    clocks, errors, movements = [], [], []
    tests = {k: {} for k in ('planar', 'union', 'quarter', 'second', 'added')}
    daily = {}
    for rec, prev, file, ref in zip(records, old, files, grids, strict=True):
        day = rec['day']
        if (any((v['day'], v['first']) != (day, rec['first']) for v in (prev, file, ref))
                or prev['sensor_sha256'] != file['sha256'] or file['sha256'] != ref['sha256']
                or len(rec['paths']) != 12 or len(rec['notes']) != 12):
            raise ValueError('inconsistent session')
        if rec['status'] == 'READ':
            clocks.append(rec['clock'])
        elif any(p is not None for p in rec['paths']):
            raise ValueError('rejected archive with estimates')
        reasons.update(rec['notes'])
        for rows in tests.values():
            rows[day] = []
        tally = Counter()
        for i, path in enumerate(rec['paths']):
            before = prev['paths'][i]
            keep = planar.quality(before) == 'strict'
            q = quality(path)
            tally[q] += 1
            added = not keep and q == 'accepted'
            tally['old'] += int(keep)
            tally['added'] += int(added)
            tally['union'] += int(keep or added)
            ends, _, (_, score) = prev['receivers'][i]
            measured = [file[k][i][0] for k in ('gps', 'gps_rtk')]
            if added:
                body = trajectory(path, (0., 0., 0.))
                dist = planar.distance(body, [0, 10000000], 0, [0])[0]
                bounds = ref['bounds'][i][:2]
                if None not in bounds:
                    error = abs(dist-sum(bounds)/2)
                    errors.append(error)
                    if dist >= 5:
                        movements.append(error)
            for mode, rows in tests.items():
                shifts = planar.SHIFTS.get(mode, [0])
                key = 'no_reference'
                if keep and mode != 'added':
                    key = planar.outcome(before, ends, measured, shifts)
                if added and mode != 'planar':
                    key = outcome(path, ends, measured, shifts)
                rows[day].append((key, *(score or [None, None])))
        daily[day] = dict(tally)
        counts.update(tally)
    return dict(counts=dict(counts), notes=dict(reasons), daily=daily,
                clock=clock_summary(clocks), added_errors_m=planar.quantiles(errors),
                added_moving_errors_m=planar.quantiles(movements),
                **{k: block(rows, cuts.get(k, cuts['nominal'])) for k, rows in tests.items()})


def replay(*, audit=False):
    records, old, files, grids = [json.loads(gzip.decompress(p.read_bytes()))
                                  for p in (RAW, planar.RAW, OUTPUT, REFERENCE)]
    if [v['day'] for v in records] != DAYS[:2]+DAYS[9:]:
        raise ValueError('unexpected 3D roster')
    if audit:
        return reference_audit(records[2:], old[9:], files[9:], grids[9:])
    prior = json.loads(planar.SUMMARY.read_bytes())
    cuts = {k: prior[k]['cuts'] for k in planar.SHIFTS}
    return {k: cohort(records[i:j], old[a:b], files[a:b], grids[a:b], cuts)
            for k, i, j, a, b in [('development', 0, 2, 0, 2), ('A', 2, 11, 9, 18),
                                  ('B', 11, 20, 18, 27)]}


def reference_audit(records, old, files, grids):
    """Post hoc cross-check after finding a consistent negative displacement difference."""
    signed, triple, disputed = [], [], []
    for rec, prev, file, ref in zip(records, old, files, grids, strict=True):
        for i, path in enumerate(rec['paths']):
            bounds = ref['bounds'][i][:2]
            if quality(path) != 'accepted' or None in bounds:
                continue
            d = planar.distance(trajectory(path, (0., 0., 0.)), [0, 10000000], 0, [0])[0]
            wheel = sum(bounds)/2
            before = prev['paths'][i]
            if planar.quality(before) == 'strict':
                if wheel >= 5:
                    laser = planar.distance(before, [0, 10000000], planar.BODY, [0])[0]
                    triple.append([d-wheel, laser-wheel, d-laser])
                continue
            if d >= 5:
                signed.append(d-wheel)
            ends, _, (_, score) = prev['receivers'][i]
            a, b = [file[k][i] for k in ('gps', 'gps_rtk')]
            key = outcome(path, ends, [a[0], b[0]], [0])
            if (key.endswith('_only') and score is not None) or abs(d-wheel) > 3:
                disputed.append(dict(day=file['day'], index=i, velodyne=d, midpoint=wheel,
                                     label=key, earlier=[planar.label(row, False) for row in (a, b)]))
    return dict(added_moving=len(signed), shorter=sum(x < 0 for x in signed),
                common_moving=len(triple), common_medians=np.median(triple, axis=0).tolist()
                if triple else None, cross_checks=disputed)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', action='store_true', help='Post hoc reference comparison')
    args = parser.parse_args()
    print(json.dumps(replay(audit=args.audit), sort_keys=True, indent=2, allow_nan=False))
