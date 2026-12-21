"""Out-of-sample GPS clock correction against a separate UTC(OP) PPS counter."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np


URL = 'https://indico.in2p3.fr/event/33794/contributions/143354/attachments/86632/130462/raw_data.csv'
DIGEST = '503f9db976a33db27782e51066bbe7b6f67b2d898094fb34ae9db304c6993c86'
DAY = 86400
STEP = 960
METHODS = ('uncorrected', 'last', 'linear6', 'linear24')
SUMMARY = Path(__file__).parent / 'results' / 'pnt_counter_v1.json'


def read(path):
    if not path.exists():
        with urlopen(URL, timeout=120) as response:
            data = response.read()
        if sha256(data).hexdigest() != DIGEST:
            raise ValueError('source changed')
        path.write_bytes(data)
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('counter file changed')
    with path.open('rb') as stream:
        t, counter, u, gps = [np.fromstring(line.split(b',', 1)[1], sep=',') for line in stream]
    if len(t) != 2835454 or len(u) != 3025 or len(t) != len(counter) or len(u) != len(gps):
        raise ValueError('unexpected sample count')
    if not all(np.isfinite(v).all() for v in (t, counter, u, gps)):
        raise ValueError('nonfinite observations')
    if not (np.diff(t) > 0).all() or not (np.diff(u) > 0).all():
        raise ValueError('non-increasing clock')
    return t, counter*1.e9, u, gps


def predict(t, phase, target, delay):
    """No counter input. Round published receiver tags to nearest millisecond."""
    cutoff = target - delay
    stop = np.searchsorted(t, cutoff, side='right')
    if not stop:
        return None
    estimates = [0., phase[stop-1]]
    for hours in (6, 24):
        span = hours*3600
        start = np.searchsorted(t, cutoff-span, side='right')
        if stop-start < .75*span/STEP:
            return None
        x = t[start:stop] - target
        y = phase[start:stop]
        dx = x-x.mean()
        slope = (dx @ (y-y.mean())) / (dx @ dx)
        estimates.append(y.mean()-slope*x.mean())
    return np.array(estimates)


def counter_at(t, counter, target):
    j = np.searchsorted(t, target)
    if j < len(t) and t[j] == target:
        return counter[j]
    if j == 0 or j == len(t) or t[j]-t[j-1] > 2:
        return None
    return np.interp(target, t[j-1:j+1], counter[j-1:j+1])


def summarize(samples):
    report = {}
    for j, name in enumerate(METHODS):
        groups = {}
        for tag, values in samples.items():
            x = np.abs(np.asarray(values)[:, j])
            if tag == 'training':
                threshold = float(np.quantile(x, .99, method='higher'))
            groups[tag] = dict(n=len(x), median=float(np.median(x)),
                               p95=float(np.percentile(x, 95)), maximum=float(max(x)),
                               exceed=int((x > threshold).sum()))
        report[name] = dict(cut_ns=threshold, **groups)
    return report


def study(t, counter, u, gps):
    output = {}
    u = np.round(u, 3)
    stop = int(min(t[-1], len(t)-1, u[-1]))
    for axis, times in (('published', t), ('index', np.arange(len(t)))):
        for delay in (STEP, 2*STEP):
            samples = dict(training=[], A=[], B=[])
            missing = 0
            for target in range(DAY, stop+1, STEP):
                predicted = predict(u, gps, target, delay)
                observed = counter_at(times, counter, target)
                if predicted is None or observed is None:
                    missing += 1
                    continue
                group = 'training' if target < 7*DAY else 'A' if target < 19*DAY else 'B'
                samples[group].append(predicted - observed)
            output[f'{axis}_{delay}'] = dict(missing=missing, **summarize(samples))
    return dict(sha256=DIGEST, counter_samples=len(t), receiver_epochs=len(u),
                counter_step_s=float(np.median(np.diff(t))), stop_s=stop, results=output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, help='Local raw_data.csv, downloaded if absent')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    text = json.dumps(study(*read(args.csv)), indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(text+'\n', encoding='utf8', newline='\n')
    else:
        print(text)
