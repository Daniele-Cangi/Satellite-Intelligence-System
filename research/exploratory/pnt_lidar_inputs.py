"""Raw rebuild of the NCLT Hokuyo short paths and paired receiver inputs."""

import argparse
import gzip
from hashlib import file_digest, sha256
import json
from pathlib import Path
import tarfile

import numpy as np

from .pnt_lidar_scan import SCAN, integrate
from .pnt_motion_inputs import OUTPUT, SECOND, decode, nearest, sample, surface


OFFSETS = np.arange(-10, 61) * 200_000


def select(stream, size, targets):
    """Retain the nearest scan in a disjoint +/-60 ms bin around each target."""
    if size % SCAN.itemsize:
        raise ValueError('partial scan')
    flat = targets.ravel()
    selected = np.zeros(len(flat), dtype=SCAN)
    best = np.full(len(flat), 60_001)
    previous = 0
    remaining = size // SCAN.itemsize
    while remaining:
        n = min(remaining, 4096)
        chunk = np.frombuffer(stream.read(n*SCAN.itemsize), dtype=SCAN, count=n)
        times = chunk['t'].astype(np.int64)
        if times[0] <= previous or (np.diff(times) <= 0).any():
            raise ValueError('non-increasing laser time')
        previous = times[-1]
        left, right = np.searchsorted(flat, [times[0]-60_000, times[-1]+60_001])
        q = flat[left:right]
        idx = nearest(times, q)
        delta = abs(times[idx] - q)
        take = delta < best[left:right]
        selected[left:right][take] = chunk[idx[take]]
        best[left:right][take] = delta[take]
        remaining -= n
    return selected.reshape(targets.shape)


def scans(root, day, starts, *, prefix=False):
    receipt = json.loads((root / (day+'.hokuyo.json')).read_bytes())
    path = root / (day+'_hokuyo.tar.gz')
    with path.open('rb') as raw:
        if receipt['day'] != day or file_digest(raw, 'sha256').hexdigest() != receipt['sha256']:
            raise ValueError('laser archive mismatch')
    found = None
    with tarfile.open(path, 'r|gz') as archive:
        for member in archive:
            if member.name != day+'/hokuyo_30m.bin':
                continue
            if found is not None or not member.isfile():
                raise ValueError('ambiguous laser member')
            size = member.size
            if prefix:
                # Post hoc sensitivity only, ending before the first >1 s jump.
                if (day != '2013-04-05' or size != 360_168_520 or receipt['sha256'] !=
                        '1d6bf842718ec062c15ea863e71bc26f9a670a4e0a2cda12de4876bdff238102'):
                    raise ValueError('unexpected prefix source')
                size = 165_946 * SCAN.itemsize
                receipt['discarded_bytes'] = member.size - size
            found = select(archive.extractfile(member), size,
                           starts[:, None] * SECOND + OFFSETS)
            receipt['scans'] = size // SCAN.itemsize
    if found is None:
        raise ValueError('missing laser member')
    return receipt, found


def paths(root, day, starts, *, prefix=False):
    receipt, selected = scans(root, day, starts, prefix=prefix)
    runs = []
    for start, scan in zip(starts, selected, strict=True):
        t = scan['t'].astype(np.int64) - start * SECOND
        if not (scan['t'] > 0).all():
            runs.append(None)
            continue
        result = integrate(scan['r'].copy(), t)
        runs.append(np.column_stack((t, np.rint(result * [1000, 1000, 1000, 1, 100])))
                    .astype(np.int64).tolist())
    return dict(**receipt, first=int(starts[0]), paths=runs)


RAW = OUTPUT.parent / 'pnt_lidar_paths_v1.json.gz'
LAGS = np.arange(-500, 501, 25)


def pair_inputs(garmin, novatel, starts):
    """Keep original endpoints. Resample only the interior Garmin scores."""
    grid = (starts[:, None] + np.arange(11)) * SECOND
    a, b = [sample(table, grid) for table in (garmin, novatel)]
    # Invalid/missing anchors can have arbitrary nearest tags. Keep queries
    # monotone by using the full original anchor sequence for duplicate checks.
    t, xy, ok = sample(garmin, b[0])
    inside = (a[0][:, :1] < t) & (t < a[0][:, -1:])
    ok &= inside & (abs(t - b[0]) <= 110_000)
    out = []
    for i, start in enumerate(starts):
        ends = []
        for times, _, valid in (a, b):
            ends.append([int(times[i, j] - start*SECOND) if valid[i, j] else None
                         for j in (0, -1)])
        methods = []
        for times, pos, valid in (a, (t, xy, ok)):
            mask = (valid[i] & b[2][i])[1:-1]
            skew = np.where(mask, abs(times[i] - b[0][i])[1:-1], None).tolist()
            adjacent = mask[:-1] & mask[1:]
            scores = None
            if mask.sum() >= 7 and adjacent.sum() >= 5:
                jumps = [surface(p[i, 1:-2], p[i, 2:-1])[adjacent].max()
                         for p in (pos, b[1])]
                delta = surface(pos[i, 1:-1], b[1][i, 1:-1])[mask].max()
                scores = np.round([max(jumps), delta], 4).tolist()
            methods.append([skew, scores])
        out.append([ends, *methods])
    return out


def turn_errors(path, gyro, origin):
    """Compare unsigned 1 s turns to KVH at each lag, without correcting laser time."""
    if path is None:
        return []
    t, heading = np.asarray(path)[:, [0, 3]].T
    grid = np.arange(11) * SECOND
    turn = abs(np.diff(np.interp(grid, t, heading))) / 1000
    q = origin + grid[:, None] + LAGS * 1000
    ix = nearest(gyro[:, 0], q)
    valid = (abs(gyro[ix, 0] - q) <= 30_000) & np.isfinite(gyro[ix, 1])
    good = (turn >= .15) & (valid[1:] & valid[:-1]).all(axis=1)
    delta = np.diff(gyro[ix, 1], axis=0)
    angle = abs((delta + np.pi) % (2*np.pi) - np.pi)
    return np.rint(abs(turn[good, None] - angle[good]) * 1.e6).astype(int).tolist()


def rebuild(root, file, *, prefix=False):
    day = file['day']
    starts = file['first'] + 15*np.arange(file['windows'])
    try:
        record = paths(root, day, starts, prefix=prefix)
        record['status'] = 'PREFIX' if prefix else 'READ'
    except (ValueError, OSError, tarfile.TarError, EOFError) as exc:
        record = json.loads((root / (day+'.hokuyo.json')).read_bytes())
        record.update(first=file['first'], paths=[None]*len(starts),
                      status='REJECTED', reason=str(exc))
    raw = (root / (day+'_sen.tar.gz')).read_bytes()
    if sha256(raw).hexdigest() != file['sha256']:
        raise ValueError('sensor archive mismatch')
    data, _ = decode(raw, day)
    record['sensor_sha256'] = file['sha256']
    record['receivers'] = pair_inputs(data['gps'], data['gps_rtk'], starts)
    record['turns'] = [turn_errors(p, data['kvh'], s*SECOND)
                       for p, s in zip(record['paths'], starts, strict=True)]
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--prefix-only', action='store_true',
                        help='Separate sensitivity using the last session up to the corrupt tail')
    args = parser.parse_args()
    files = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    records = []
    for file in (files[-1:] if args.prefix_only else files):
        result = rebuild(args.cache, file, prefix=args.prefix_only)
        print(file['day'], result['status'], result.get('reason', ''), flush=True)
        records.append(result)
    raw = json.dumps(records, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0))
