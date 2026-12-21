"""Post hoc checks following visual inspection of the first scored discrepancy."""

import gzip
import json

import numpy as np

from .pnt_lidar import OUTPUT, RAW, REFERENCE, compare, label, session


def peak_change(path):
    t, x, y, h = np.asarray(path)[:, :4].T
    velocity = np.diff(x + 1j*y) * .001 * np.exp(-1j*h[:-1]*.001) / (np.diff(t)*1.e-6)
    return float(max(abs(np.diff(velocity))))


def corroborated(key, garmin, novatel):
    """Use the older two-path envelope at each receiver's own nominal times."""
    agree, disagree = 'moving_consistent', 'moving_anomaly'
    expected = {'control': (agree, agree), 'garmin_only': (disagree, agree),
                'novatel_only': (agree, disagree), 'both': (disagree, disagree)}
    return expected.get(key) == (label(garmin, False), label(novatel, False))


def audit(days):
    smooth, shared, flagged, changed = [], [], [], []
    for record, file, grid in days:
        rows = session(record, file, grid)['tests']['nominal']
        for i, row in enumerate(rows):
            key, _, score = row
            if key == 'no_reference':
                continue
            peak = peak_change(record['paths'][i])
            if peak <= 1.5:
                smooth.append(row)
            else:
                flagged.append(row)
            if corroborated(key, file['gps'][i], file['gps_rtk'][i]):
                shared.append(row)
            elif key.endswith('_only') and score is not None:
                changed.append([file['day'], i])
    return dict(flagged=len(flagged), changed=changed,
                smooth=compare(smooth, {}), corroborated=compare(shared, {}))


def sensitivity():
    data = [json.loads(gzip.decompress(p.read_bytes())) for p in (RAW, OUTPUT, REFERENCE)]
    days = list(zip(*data, strict=True))
    return dict(A=audit(days[9:18]), B=audit(days[18:]))


if __name__ == '__main__':
    print(json.dumps(sensitivity(), sort_keys=True, indent=2, allow_nan=False))
