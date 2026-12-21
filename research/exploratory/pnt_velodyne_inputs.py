"""Fetch bounded NCLT raw prefixes and build independent Velodyne motion records."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import file_digest
from http.client import HTTPException
import json
from pathlib import Path
import tarfile
import tempfile
from urllib.request import Request, urlopen
import zlib

import numpy as np

from .pnt_motion_inputs import BASE, DAYS, OUTPUT
from .pnt_velodyne_scan import GRID, PERIOD, reconstruct, sweeps


PREFIX = 512 * 1024**2
RAW = OUTPUT.parent / 'pnt_velodyne_v1.json.gz'


def download(stream, url, errors):
    for _ in range(3):
        try:
            stream.seek(0)
            stream.truncate()
            headers = {'Range': f'bytes=0-{PREFIX-1}'}
            with urlopen(Request(url, headers=headers), timeout=120) as response:
                span = response.headers.get('Content-Range', '')
                if response.status != 206 or not span.startswith(f'bytes 0-{PREFIX-1}/'):
                    raise OSError('unexpected HTTP range')
                while part := response.read(1024**2):
                    stream.write(part)
                    if stream.tell() > PREFIX:
                        raise OSError('oversized response')
                if stream.tell() != PREFIX:
                    raise OSError('incomplete range')
                return response.headers.get('ETag')
        except (OSError, HTTPException) as exc:
            errors.append(str(exc))
    raise OSError('prefix unavailable')


def clock(tags):
    """Integer host-time increments and 100-link checks on disjoint index blocks."""
    dt = np.diff(tags)
    values, counts = np.unique(dt, return_counts=True)
    blocks = dt[:len(dt)//100*100].reshape(-1, 100)
    single = (abs(blocks-PERIOD) < PERIOD/2).all(axis=1)
    return dict(first=int(tags[0]), last=int(tags[-1]),
                histogram=np.column_stack((values, counts)).tolist(),
                blocks=len(blocks), durations=blocks[single].sum(axis=1).tolist())


def decode(stream, day, first):
    iterator = sweeps(stream, day, first)
    paths, notes = [], []
    try:
        while True:
            frames = []
            for _ in GRID:
                frames.append(next(iterator))
            try:
                paths.append(reconstruct(frames))
                notes.append('fit')
            except (ValueError, np.linalg.LinAlgError) as exc:
                paths.append(None)
                notes.append(str(exc))
    except StopIteration as done:
        tags = done.value
    if not len(tags):
        raise ValueError('no packets')
    missing = 12 - len(paths)
    return dict(paths=paths + [None]*missing, notes=notes + ['prefix ended']*missing,
                clock=clock(tags))


def read(item):
    file, cache = item
    day, first = file['day'], file['first']
    url = BASE.replace('/sensor_data/', '/velodyne_data/') + day+'_vel.tar.gz'
    record = dict(day=day, first=first, url=url, errors=[])
    try:
        local = cache / (day+'.vel') if cache else None
        with (local.open('rb') if local else tempfile.TemporaryFile(dir='.')) as stream:
            if local:
                receipt = json.loads(local.with_suffix('.vjson').read_bytes())
                record['etag'] = receipt['etag']
            else:
                record['etag'] = download(stream, url, record['errors'])
            stream.seek(0)
            record['sha256'] = file_digest(stream, 'sha256').hexdigest()
            if local and (record['sha256'] != receipt['sha256'] or local.stat().st_size != PREFIX):
                raise ValueError('invalid cached development range')
            stream.seek(0)
            record.update(decode(stream, day, first), status='READ')
    except (OSError, tarfile.TarError, zlib.error, ValueError) as exc:
        record.update(status='REJECTED', reason=str(exc), paths=[None]*12, notes=['rejected']*12)
    print(day, record['status'], record.get('reason', ''), flush=True)
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--development-cache', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    files = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    if [f['day'] for f in files] != DAYS:
        raise ValueError('unexpected session order')
    jobs = [(f, args.development_cache) for f in files[:2]] + [(f, None) for f in files[9:]]
    with ThreadPoolExecutor(args.workers) as pool:
        result = list(pool.map(read, jobs))
    raw = json.dumps(result, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0))
