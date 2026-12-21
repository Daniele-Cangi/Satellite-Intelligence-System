"""Exposed SimulaMet paired-receiver diagnostics. No location or attack truth."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median

from .pnt_local_inputs import HASHES, OUTPUT, distance, finite, utc, windows_for
from .pnt_local_timing import longest


def positions(path, minutes):
    if sha256(path.read_bytes()).hexdigest() != HASHES['gps.csv']:
        raise ValueError('unexpected GPS file')
    quality = Counter()
    xy = defaultdict(list)
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for r in csv.DictReader(stream):
            quality[r['fix_type']] += 1
            if r['node_id'] != '3102' or r['module_id'] not in ('1', '2'):
                raise ValueError('unexpected node/module')
            sec = math.floor(utc(r['ts']).timestamp())
            if sec // 60 not in minutes:
                continue
            lat, lon = finite(r['latitude']), finite(r['longitude'])
            if (finite(r['fix_type']) in (1, 2, 3, 4, 5) and lat is not None and lon is not None
                    and abs(lat) <= 90 and abs(lon) <= 180 and (lat or lon)):
                xy[sec, r['module_id']].append((lat, lon))
    return dict(quality), {key: tuple(map(median, zip(*v))) for key, v in xy.items()}


def separations(xy, minute):
    """Same host second, plus a stricter check on identical support at ±1 s."""
    together, guarded = [], []
    for sec in range(60 * minute, 60 * minute + 60):
        a, b = xy.get((sec, '1')), xy.get((sec, '2'))
        if a is None or b is None:
            continue
        d = distance(a, b)
        together.append(d)
        if sec % 60 in (0, 59):
            continue
        left, right = xy.get((sec - 1, '2')), xy.get((sec + 1, '2'))
        if left is not None and right is not None:
            guarded.append(min(d, distance(a, left), distance(a, right)))
    return {name: [len(seq), median(seq) if len(seq) >= 30 else None]
            for name, seq in [('same', together), ('guarded', guarded)]}


def summary(values):
    result = {}
    for mode in ('same', 'guarded'):
        medians = [v[mode][1] for v in values]
        valid = [x for x in medians if x is not None]
        flags = [x is not None and x > 100 for x in medians]
        result[mode] = dict(n=len(valid), requested=len(values), over100=sum(flags),
                            over1000=sum(x > 1000 for x in valid), longest=longest(flags),
                            peak_m=max(valid, default=None),
                            sensitivity={str(t): longest(x is not None and x > t for x in medians)
                                         for t in (50, 125, 200)})
    return result


def summarize(events, by_minute):
    results = []
    for e in events:
        periods = windows_for(e)
        periods['interior'] = periods['during'][5:-5]
        results.append(dict(id=e['id'], start=e['start'],
                            **{k: summary([by_minute[m] for m in v]) for k, v in periods.items()}))
    return results


def study(path):
    events = json.loads(gzip.decompress(OUTPUT.read_bytes()))['events']
    minutes = {m for e in events for part in windows_for(e).values() for m in part}
    quality, xy = positions(path, minutes)
    by_minute = {m: separations(xy, m) for m in minutes}
    return dict(events=summarize(events, by_minute), fix_field=quality, minutes=by_minute)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gps', type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.gps), sort_keys=True, indent=2, allow_nan=False))
