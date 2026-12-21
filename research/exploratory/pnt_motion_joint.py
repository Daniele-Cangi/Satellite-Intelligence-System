"""Exploratory paired outcome audit on a grid fixed without either GPS stream."""

from collections import Counter
import gzip
import json

import numpy as np

from .pnt_motion import label, matched
from .pnt_motion_inputs import DAYS, OUTPUT, SECOND, travel


REFERENCE = OUTPUT.parent / 'pnt_motion_grid_v1.json.gz'
MODES = ('nominal', 'common', 'independent')


def bounds(paths, starts):
    """No GPS tags as inputs. Cover nominal, common-offset and jitter hypotheses."""
    start = np.asarray(starts, dtype=np.int64) * SECOND
    shifts = (0, -SECOND, SECOND)
    offsets = [(s, s) for s in shifts] + [(s, t) for s in shifts for t in shifts if s != t]
    ref = np.stack([np.stack([travel(p, start + s, start + 10 * SECOND + t)
                               for s, t in offsets], axis=1) for p in paths], axis=2)
    result = []
    for n in (1, 3, 9):
        x = ref[:, :n]
        good = np.isfinite(x).all(axis=(1, 2)) & (abs(x[:, :, 0] - x[:, :, 1]) <= 2.).all(axis=1)
        for reduce in (np.min, np.max):
            result.append(np.where(good, np.round(reduce(x, axis=(1, 2)), 4), None))
    return np.column_stack(result).tolist()


def outcome(a, b, lo, hi):
    if lo is None or hi is None:
        return 'no_reference'
    if lo < 5:
        return 'short' if hi <= 1 else 'intermediate'
    if a is None or b is None:
        return 'missing_endpoint'
    flags = [label([d, lo, hi], False) for d in (a, b)]
    if 'moving_ambiguous' in flags:
        return 'ambiguous'
    return {('moving_consistent', 'moving_consistent'): 'control',
            ('moving_anomaly', 'moving_consistent'): 'garmin_only',
            ('moving_consistent', 'moving_anomaly'): 'novatel_only',
            ('moving_anomaly', 'moving_anomaly'): 'both'}[tuple(flags)]


def rows_for(file, ref, index):
    if ref['day'] != file['day'] or ref['first'] != file['first'] or ref['sha256'] != file['sha256']:
        raise ValueError('grid provenance differs')
    result = []
    for a, b, box in zip(file['gps'], file['gps_rtk'], ref['bounds'], strict=True):
        key = outcome(a[0], b[0], *box[2*index:2*index+2])
        if a[-1] != b[-1]:
            raise ValueError('asymmetric pairing')
        # A stronger comparator sees both step scores but never compares coordinates.
        peak = max(a[-2], b[-2]) if a[-1] is not None else None
        result.append((key, peak, a[-1]))
    return result


def compare(rows, cuts):
    totals = Counter(k for k, _, _ in rows)
    stats = {}
    controls = np.array([[s, p] for k, s, p in rows if k == 'control' and p is not None],
                        float).reshape(-1, 2)
    for name in ('control', 'garmin_only', 'novatel_only', 'both'):
        x = np.array([[s, p] for k, s, p in rows if k == name and p is not None],
                     float).reshape(-1, 2)
        item = dict(total=totals[name], paired=len(x))
        for j, key in enumerate(('step', 'pair')):
            item[key] = dict(hits=int((x[:, j] > cuts[key]).sum()) if cuts else None,
                             matched=matched(controls[:, j], x[:, j]) if name != 'control' else None)
        stats[name] = item
    return dict(counts=dict(totals), groups=stats)


def block(days, cuts):
    rows = [r for day in days.values() for r in day]
    stats = compare(rows, cuts)
    stats['omit_one'] = {}
    for day in days:
        rest = [r for d in days if d != day for r in days[d]]
        groups = compare(rest, cuts)['groups']
        one = [groups[k] for k in ('garmin_only', 'novatel_only') if groups[k]['paired']]
        if one and groups['control']['paired']:
            stats['omit_one'][day] = dict(
                paired=sum(v['paired'] for v in one),
                **{k: sum(v[k]['matched']['expected'] for v in one) for k in ('step', 'pair')})
        else:
            stats['omit_one'][day] = None
    return stats


def study(files, grids):
    if [f['day'] for f in files] != DAYS:
        raise ValueError('session roster mismatch')
    output = {}
    for i, mode in enumerate(MODES):
        days = [rows_for(f, g, i) for f, g in zip(files, grids, strict=True)]
        train = [row for day in days[:9] for row in day]
        controls = [[s, p] for k, s, p in train if k == 'control' and p is not None]
        cuts = {}
        if len(controls) >= 100:
            cuts = dict(zip(('step', 'pair'), map(float, np.quantile(
                controls, .99, axis=0, method='higher'))))
        output[mode] = dict(cuts=cuts, training=compare(train, cuts),
                            A=block(dict(zip(DAYS[9:18], days[9:18])), cuts),
                            B=block(dict(zip(DAYS[18:], days[18:])), cuts))
    return output


if __name__ == '__main__':
    files = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    grids = json.loads(gzip.decompress(REFERENCE.read_bytes()))
    print(json.dumps(study(files, grids), sort_keys=True, indent=2, allow_nan=False))
