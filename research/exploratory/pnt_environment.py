"""Additional independent sessions for the P2 thermal nuisance comparison."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from .pnt_local_inputs import LAB, OUTPUT, acquire, chamber


SESSIONS = ('indoors_08_may_2017', 'outdoors_19_june_2017')
FILES = {f'{name}_node{i}F.txt': LAB.replace('temperature_chamber_2017', name) + f'node{i}F.txt'
         for name in SESSIONS for i in (1, 2, 3)}
INPUT = OUTPUT.parent / 'pnt_environment_v1.json.gz'


def collect(root, download):
    root.mkdir(exist_ok=True, parents=True)
    receipts = acquire(root, download, FILES)
    result = {}
    for name in FILES:
        with (root / name).open(encoding='utf-8', errors='replace') as stream:
            session = chamber(stream)
        session.pop('estimates', None)
        result[name] = session
    return dict(receipts=receipts, sessions=result)


def evaluate(session):
    if session['status'] != 'READ':
        return dict(status=session['status'])
    data = np.asarray(session['bins'], dtype=float).reshape(-1, 3)
    t, c, y = data.T
    train, calibration, test = t < 1800, (t >= 1800) & (t < 2400), t >= 2400
    sizes = [int(a.sum()) for a in (train, calibration, test)]
    result = dict(admitted=sizes, requested=session['requested'])
    if any(n < minimum for n, minimum in zip(sizes, [300, 100, 300])):
        return dict(result, status='INSUFFICIENT')
    center = np.median(y[train])
    lo, hi = c[train].min(), c[train].max()
    matrix = np.polynomial.polynomial.polyvander(c, 2)
    beta, _, rank, _ = np.linalg.lstsq(matrix[train], y[train], rcond=None)
    if rank != 3:
        return dict(result, status='SINGULAR')
    quadratic = matrix @ beta
    inside = (c >= lo) & (c <= hi)
    result.update(status='FIT', train_c=[float(lo), float(hi)], test_c=[float(c[test].min()),
                  float(c[test].max())], test_inside=int((inside & test).sum()),
                  median=float(center), coefficients=beta.tolist())
    for method, predicted in [('constant', center), ('quadratic', quadratic),
                              ('bounded', np.where(inside, quadratic, center))]:
        error = abs(y - predicted)
        threshold = np.quantile(error[calibration], .99, method='higher')
        result[method] = dict(threshold=float(threshold),
                              calibration_alerts=int((error[calibration] > threshold).sum()),
                              test_alerts=int((error[test] > threshold).sum()),
                              test_mae=float(error[test].mean()))
    return result


def study(source):
    return {name: evaluate(source['sessions'][name]) for name in FILES}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.cache and args.output:
        obj = collect(args.cache, args.download)
        raw = json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
        args.output.write_bytes(gzip.compress(raw, mtime=0))
    elif args.cache or args.output or args.download:
        parser.error('rebuild requires --cache and --output')
    else:
        obj = json.loads(gzip.decompress(INPUT.read_bytes()))
    print(json.dumps(study(obj), indent=2, sort_keys=True, allow_nan=False))
