"""Retrospective P2 comparison on independent Nordic GPS data. No attack verdict."""

import argparse
from datetime import timedelta
import gzip
import json
from statistics import median

import numpy as np

from .pnt_phase_bins import (BINS, ONSET_OUTPUT, ONSET_STARTS, OUTPUT, SITES, STARTS,
                             TEST, TRAIN, sources)


def detectors(values, follow_up=False):
    """Causal, row-wise daily reset. Missing bins break all histories."""
    result = {k: np.full_like(values, np.nan, dtype=float) for k in ('fixed', 'moving', 'gated')}
    if follow_up:
        result['onset'] = np.full_like(values, np.nan, dtype=float)
    for d, row in enumerate(values):
        base, frozen, history = 0., False, []
        slow, expiry = 0., 0
        for i, x in enumerate(row):
            if not np.isfinite(x):
                base, frozen, history = 0., False, []
                slow, expiry = 0., 0
                continue
            history.append(float(x))
            if len(history) < 4:
                continue
            level = sorted(history[-3:])[1]
            residual = level - base
            result['fixed'][d, i] = level
            result['moving'][d, i] = level - np.median(history[-27:-3])
            result['gated'][d, i] = residual
            if residual >= 1.75:
                frozen = True
            elif residual <= .75:
                frozen = False
            if not frozen:
                base += .16 * max(-1., min(1., residual))
            if follow_up:
                delta = level - slow
                result['onset'][d, i] = delta
                if delta <= .75:
                    expiry = 0
                elif (delta >= 1.75 and len(history) >= 9
                      and level - median(history[-9:-3]) >= 2.5):
                    expiry = i + 36
                if i >= expiry:
                    slow += .16 * max(-1., min(1., delta))
    return result


def normalized(raw, quiet):
    """No test sample in the location or scale. Complete-case support."""
    data = np.log1p(raw)
    common = np.isfinite(data).all(axis=0)
    data[:, ~common] = np.nan
    sample = data[:, :TRAIN][:, quiet[:TRAIN] & common[:TRAIN]]
    if sample.shape[1] < 360:
        raise ValueError('fewer than 30 common quiet calibration hours')
    center = np.median(sample, axis=1)
    scale = 1.4826 * np.median(abs(sample - center[:, None]), axis=1)
    if np.any(scale <= 0):
        raise ValueError('degenerate calibration')
    z = (data - center[:, None, None]) / scale[:, None, None]
    return z, dict(n=sample.shape[1], center=center.tolist(), scale=scale.tolist())


def counts(alarm, support, mask):
    return dict(alarms=int((alarm & support & mask).sum()), n=int((support & mask).sum()),
                requested=int(mask.sum()))


def matched(score, quiet, late):
    """Expected positives at exactly 1% empirical quiet occupancy, tie randomization."""
    q = score[quiet & np.isfinite(score)]
    y = score[late & np.isfinite(score)]
    if not q.size or not y.size:
        return None
    budget = .01 * len(q)
    cutoff = np.sort(q)[::-1][int(budget)]
    weight = (budget - (q > cutoff).sum()) / (q == cutoff).sum()
    return dict(cutoff=float(cutoff), tie_weight=float(weight),
                expected_late=float((y > cutoff).sum() + weight * (y == cutoff).sum()),
                late_n=len(y), quiet_n=len(q))


def evaluate(series, kp, stress=False, follow_up=False):
    quiet, high = kp <= 2, kp >= 7
    tail = np.arange(BINS) % 36 >= 24
    runs = detectors(series, follow_up)
    t = np.arange(BINS)
    trial = (t >= 144) & (t < 180)
    if stress:
        step = detectors(series + 5. * trial, follow_up)
        ramp = detectors(series + np.where(t < 180, 5. * np.minimum(t / 144., 1.), 0.), follow_up)
        if follow_up:
            longer = detectors(series + 5. * ((t >= 144) & (t < 216)), True)
    out = {}
    for key, scores in runs.items():
        ref = scores[:TRAIN][quiet[:TRAIN] & np.isfinite(scores[:TRAIN])]
        if len(ref) < 360:
            raise ValueError('insufficient supported quiet calibration')
        threshold = float(np.quantile(ref, .99, method='higher'))
        test, low, active = scores[TRAIN:], quiet[TRAIN:], high[TRAIN:]
        valid = np.isfinite(test)
        alarm = test > threshold
        masks = dict(quiet=low, high=active, late=active & tail,
                     other=~(low | active), all_bins=np.ones_like(low))
        stats = {k: counts(alarm, valid, mask) for k, mask in masks.items()}
        stats.update(threshold=threshold, train_n=len(ref), train_alarms=int((ref > threshold).sum()),
                     matched=matched(test, low, active & tail),
                     daily_quiet=[counts(a, v, m) for a, v, m in zip(alarm, valid, low)])
        stats['high_blocks'] = [
            dict(day_index=int(d), utc_hour=int(h * 3),
                 **counts(alarm[d], valid[d], (t // 36 == h) & tail))
            for d, h in zip(*np.where(active[:, ::36]))]
        if stress:
            stats['stress'] = {}
            for name, result in [('step', step), ('ramp', ramp)]:
                hit = result[key][TRAIN:] > threshold
                stats['stress'][name] = {
                    part: counts(hit, valid, low & window) for part, window in
                    [('onset', (t >= 144) & (t < 150)), ('late', trial & tail),
                     ('recovery', (t >= 180) & (t < 192)), ('rise', t < 144)]}
            stats['stress']['unmodified_late'] = counts(alarm, valid, low & trial & tail)
            if follow_up:
                last = low & (t >= 204) & (t < 216)
                stats['stress']['sixth_hour'] = counts(longer[key][TRAIN:] > threshold, valid, last)
                stats['stress']['unmodified_sixth'] = counts(alarm, valid, last)
        out[key] = stats
    return out


def study(files, follow_up=False):
    starts = ONSET_STARTS if follow_up else STARTS
    inventory = list(sources(starts))
    if len(files) != len(inventory) or any(
            any(f[k] != v for k, v in expected.items()) for f, expected in zip(files, inventory)):
        raise ValueError('source inventory differs')
    lookup = {(f['site'], f['day']): f for f in files}
    result = {}
    for start in starts:
        ref = lookup['GFZ', str(start)]
        if ref['status'] != 'READ':
            result[str(start)] = dict(unsupported='GFZ label file unavailable or invalid')
            continue
        kp = np.repeat(np.array(ref['kp']).reshape(TRAIN + TEST, 8), 36, axis=1)
        raw = np.full((len(SITES), TRAIN + TEST, BINS), np.nan)
        for i, site in enumerate(SITES):
            for d in range(TRAIN + TEST):
                item = lookup[site, str(start + timedelta(days=d))]
                if item['status'] == 'READ':
                    raw[i, d] = item['mm']
        try:
            z, fit = normalized(raw, kp <= 2)
            result[str(start)] = dict(
                fit=fit, network=evaluate(np.median(z, axis=0), kp, stress=True, follow_up=follow_up),
                local={s: evaluate(x, kp, follow_up=follow_up) for s, x in zip(SITES, z)})
        except ValueError as exc:
            result[str(start)] = dict(unsupported=str(exc))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--onset', action='store_true', help='Use the 2023 and 2025 follow-up')
    args = parser.parse_args()
    path = ONSET_OUTPUT if args.onset else OUTPUT
    data = json.loads(gzip.decompress(path.read_bytes()))
    print(json.dumps(study(data, follow_up=args.onset), sort_keys=True, indent=2, allow_nan=False))
