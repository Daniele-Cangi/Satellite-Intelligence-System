"""Relative-motion inputs for the NCLT P2 comparison. No GPS-fused trajectory."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

import numpy as np

from .pnt_motion_archives import BASE, DAYS


ROOT = Path(__file__).parent / 'results'
OUTPUT = ROOT / 'pnt_motion_windows_v1.json.gz'
CHANNELS = {'odometry_mu_100hz': (0, 1, 2), 'wheels': (0, 1, 2), 'kvh': (0, 1),
            'gps': (0, 1, 3, 4), 'gps_rtk': (0, 1, 3, 4)}
RECEIVERS = ('gps', 'gps_rtk')
SECOND = 1_000_000


def decode(raw, day, grid_only=False):
    """Allowlist the five members before CSV parsing. Do not extract to disk."""
    names = {f'{day}/{key}.csv': key for key in CHANNELS
             if not grid_only or key not in RECEIVERS}
    data, audit = {}, {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r|gz') as archive:
        for member in archive:
            if member.name not in names:
                continue
            key = names[member.name]
            if key in data or not member.isfile():
                raise ValueError(f'ambiguous archive member {key}')
            stream = archive.extractfile(member)
            table = np.loadtxt(io.BytesIO(stream.read()), delimiter=',', usecols=CHANNELS[key], ndmin=2)
            if not len(table):
                raise ValueError(f'empty channel {key}')
            times = table[:, 0]
            if not np.all(np.isfinite(times) & (times == np.floor(times)) & (times > 0)):
                raise ValueError(f'invalid clock {key}')
            audit[key] = dict(rows=len(table), backward=int((np.diff(times) < 0).sum()))
            if audit[key]['backward']:
                table = table[np.argsort(times, kind='stable')]
            repeated = np.diff(table[:, 0]) == 0
            duplicate = np.r_[False, repeated] | np.r_[repeated, False]
            audit[key]['ambiguous_rows'] = int(duplicate.sum())
            data[key] = table[~duplicate]
            if not len(data[key]):
                raise ValueError(f'no distinct timestamps {key}')
    missing = sorted(set(names.values()) - set(data))
    if missing:
        raise ValueError('missing ' + ','.join(missing))
    return data, audit


def nearest(t, query):
    right = np.minimum(np.searchsorted(t, query), len(t) - 1)
    left = np.maximum(0, right - 1)
    return np.where(abs(t[right] - query) < abs(t[left] - query), right, left)


def trajectory(table):
    """Segment a metric path at missing samples and gaps longer than 250 ms."""
    good = np.isfinite(table).all(axis=1)
    t = table[good, 0].astype(np.int64)
    if len(t) < 2:
        raise ValueError('insufficient reference path')
    jumps = (np.diff(t) > SECOND // 4) | (np.diff(np.flatnonzero(good)) > 1)
    return t, table[good, 1:3], np.r_[0, np.cumsum(jumps)]


def dead_reckoning(wheels, gyro):
    """Trapezoid integration, using KVH heading and mean wheel speed only."""
    t = wheels[:, 0].astype(np.int64)
    if len(t) < 2 or len(gyro) < 2:
        raise ValueError('insufficient wheel or heading data')
    j = nearest(gyro[:, 0], t)
    h = gyro[j, 1]
    v = wheels[:, 1:3].mean(axis=1)
    velocity = v[:, None] * np.column_stack((np.cos(h), np.sin(h)))
    valid = (abs(gyro[j, 0] - t) <= 100_000) & np.isfinite(velocity).all(axis=1)
    step = (velocity[1:] + velocity[:-1]) * (np.diff(t)[:, None] / (2 * SECOND))
    step[~(valid[1:] & valid[:-1])] = 0.
    xy = np.vstack(([0., 0.], np.cumsum(step, axis=0)))
    xy[~valid] = np.nan
    return trajectory(np.column_stack((t, xy)))


def travel(path, start, end):
    t, xy, segment = path
    a, b = nearest(t, start), nearest(t, end)
    ok = ((abs(t[a] - start) <= 100_000) & (abs(t[b] - end) <= 100_000)
          & (segment[a] == segment[b]) & (a < b))
    return np.where(ok, np.linalg.norm(xy[b] - xy[a], axis=-1), np.nan)


def surface(a, b):
    """Horizontal great-circle distance. Input pairs are latitude, longitude in radians."""
    lat, lon = np.moveaxis((a - b) / 2, -1, 0)
    h = np.sin(lat)**2 + np.cos(a[..., 0]) * np.cos(b[..., 0]) * np.sin(lon)**2
    return 12_742_000 * np.arcsin(np.sqrt(np.clip(h, 0., 1.)))


def sample(table, grid):
    t = table[:, 0].astype(np.int64)
    ix = nearest(t, grid)
    points = table[ix, 2:4].copy()
    ok = ((abs(t[ix] - grid) <= 550_000) & np.isin(table[ix, 1], (2, 3))
          & np.isfinite(points).all(axis=-1) & (abs(points[..., 0]) <= np.pi / 2)
          & (abs(points[..., 1]) <= np.pi) & (points != 0).any(axis=-1))
    # Both endpoints take precedence. Drop both interior uses of a repeated fix.
    duplicate = np.diff(ix, axis=1) == 0
    ok[:, 1:-1] &= ~(duplicate[:, :-1] | duplicate[:, 1:])
    points[~ok] = np.nan
    return t[ix], points, ok


def features(target, peer, paths):
    times, points, valid = target
    a, b = times[:, 0], times[:, -1]
    endpoints = valid[:, 0] & valid[:, -1]
    measured = surface(points[:, 0], points[:, -1])
    offsets = (0, -SECOND, SECOND)
    ref = np.stack([np.stack([travel(path, a + u, b + v) for u in offsets for v in offsets], axis=1)
                    for path in paths], axis=2)
    results = []
    for ranges in (ref[:, :1], ref):
        coherent = (np.abs(ranges[:, :, 0] - ranges[:, :, 1]) <= 2.).all(axis=1)
        support = endpoints & coherent & np.isfinite(ranges).all(axis=(1, 2))
        low, high = ranges.min(axis=(1, 2)), ranges.max(axis=(1, 2))
        results.extend([np.where(support, d, np.nan) for d in (low, high)])
    interior = valid[:, 1:-1]
    adjacent = interior[:, 1:] & interior[:, :-1]
    own = (interior.sum(axis=1) >= 7) & (adjacent.sum(axis=1) >= 5)
    step = surface(points[:, 1:-2], points[:, 2:-1])
    local = np.where(own, np.where(adjacent, step, 0.).max(axis=1), np.nan)
    common = interior & peer[2][:, 1:-1]
    paired = ((common.sum(axis=1) >= 7)
              & ((common[:, 1:] & common[:, :-1]).sum(axis=1) >= 5))
    delta = surface(points[:, 1:-1], peer[1][:, 1:-1])
    pair = np.where(paired, np.where(common, delta, 0.).max(axis=1), np.nan)
    return np.column_stack((measured, *results, local, pair))


def extract(data, grid_only=False):
    odom = trajectory(data['odometry_mu_100hz'])
    paths = (odom, dead_reckoning(data['wheels'], data['kvh']))
    first = (int(odom[0][0]) + 15 * SECOND - 1) // (15 * SECOND) * 15
    stop = int(odom[0][-1]) // SECOND - 10
    if not first <= stop <= first + 86400:
        raise ValueError('unexpected odometry span')
    starts = np.arange(first, stop + 1, 15, dtype=np.int64)
    if grid_only:
        from .pnt_motion_joint import bounds
        return dict(first=first, bounds=bounds(paths, starts))
    grid = (starts[:, None] + np.arange(11)) * SECOND
    both = [sample(data[key], grid) for key in RECEIVERS]
    result = dict(first=first, windows=len(starts))
    for i, key in enumerate(RECEIVERS):
        values = features(both[i], both[1-i], paths)
        result[key] = np.where(np.isfinite(values), np.round(values, 4), None).tolist()
    return result


def read(task):
    root, day, grid_only = task
    record = json.loads((root / (day + '.json')).read_bytes())
    name = day + '_sen.tar.gz'
    if record['day'] != day or record['url'] != BASE + name:
        raise ValueError('unexpected source')
    if 'sha256' not in record:
        return dict(record, status='UNAVAILABLE')
    raw = (root / name).read_bytes()
    if sha256(raw).hexdigest() != record['sha256']:
        raise ValueError('archive digest changed')
    try:
        data, audit = decode(raw, day, grid_only)
        return dict(record, status='READ', counts=audit, **extract(data, grid_only))
    except (ValueError, OSError, tarfile.TarError, EOFError) as exc:
        return dict(record, status='REJECTED', reason=str(exc))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--grid-only', action='store_true', help='Emit independent reference grid')
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        items = list(pool.map(read, [(args.cache, day, args.grid_only) for day in DAYS]))
    raw = json.dumps(items, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0))
