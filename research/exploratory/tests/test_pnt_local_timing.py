"""Offline checks for GNSS host-time support and independent thermal controls."""

import gzip
import json

import numpy as np
import pytest

from research.exploratory import pnt_environment as env
from research.exploratory import pnt_local_inputs as inputs
from research.exploratory import pnt_local_timing as timing
from research.exploratory import pnt_module_pairs as pairs


def stored(name):
    raw = (inputs.OUTPUT.parent / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)


def compare(actual, expected):
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for key in expected:
            compare(actual[key], expected[key])
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    elif isinstance(expected, float):
        assert actual == pytest.approx(expected, rel=1e-8, abs=1e-8)
    else:
        assert actual == expected


def test_host_timestamps_are_not_shifted_twice_or_rounded():
    assert inputs.utc('2025-09-17 10:45:00') == inputs.utc('2025-09-17T12:45:00+02:00')
    times = inputs.windows_for(dict(start='2025-09-17T10:45:00.001Z',
                                    end='2025-09-17T11:00:00.000Z'))
    assert len(times['during']) == 14
    assert times['during'].start - times['before'].stop == 1
    assert times['after'].start == times['during'].stop
    assert inputs.distance((0, 0), (0, 0)) == 0
    assert inputs.distance((0, -179.999), (0, 179.999)) == pytest.approx(222.39)


def test_one_vote_per_second_and_no_imputation_of_loss():
    bad = dict(gps=True, quality={'lost'}, xy=[], snr={})
    mixed = dict(gps=True, quality={'lost', 'fix'}, xy=[(1, 2)] * 10, snr={})
    sample = inputs.minute_summary({i: bad if i < 29 else mixed for i in range(60)})
    assert sample['counts'] == dict(gps=60, lost=29, unknown=31)
    assert sample.pop('center') is None
    sample['shift_m'] = None
    out = timing.period([sample, dict(shift_m=None)])
    assert out['observed'] == 1 and out['classified'] == out['loss'] == 0
    sample['counts']['lost'] += 1
    assert timing.period([sample])['loss'] == 1
    assert timing.longest([True, True, None, True]) == 2


def test_pairing_missing_seconds_and_motion_sensitivity():
    xy = {(t, '1'): (0., .002 * t) for t in range(60)}
    xy.update({(t, '2'): (0., .002 * (t + 1)) for t in range(60)})
    item = pairs.separations(xy, 0)
    assert item['same'][0] == 60 and item['same'][1] > 200
    assert item['guarded'] == [58, 0.]
    for t in range(31):
        del xy[t, '2']
    gap = pairs.separations(xy, 0)
    assert gap['same'] == [29, None]
    out = pairs.summary([item, gap, item])
    assert out['same']['longest'] == 1 and out['guarded']['over100'] == 0


def example_lines():
    for t in range(0, 2000, 20):
        if t % 100 == 0:
            yield 'T_hdc = 20.25 C'
        yield f'TSCH: {{asn-0.{t:x} link-x}} bc-0 rx 131, edr 1 ({t * 1024})'


def test_thermal_slope_no_future_temperature_or_cross_reset_fit():
    lines = list(example_lines())
    x = inputs.chamber(lines)
    assert x['bins'] == [[0, 20.25, 1000.], [1, 20.25, 1000.]]
    assert inputs.chamber(lines + lines)['status'] == 'BAD_CLOCK'
    assert [s['bins'] for s in env.segments(lines + lines)] == [x['bins'], x['bins']]
    lines[10] = lines[10].replace(', edr', ', dr 1 (100), edr')
    assert inputs.chamber(lines)['bins'] == [[1, 20.25, 1000.]]
    assert inputs.chamber([l for l in lines if 'T_hdc' not in l])['bins'] == []


def test_environment_holdout_cannot_change_training_or_limits():
    t = np.arange(3000)
    source = dict(status='READ', requested=3000, bins=np.column_stack([t, t % 20, t % 5]))
    a = env.evaluate(source)
    source['bins'][2400:, 1:] += 500
    b = env.evaluate(source)
    assert a['coefficients'] == b['coefficients']
    for method in ('constant', 'quadratic', 'bounded'):
        assert a[method]['threshold'] == b[method]['threshold']
    assert b['test_inside'] == 0
    assert b['constant']['test_mae'] == b['bounded']['test_mae']
    assert env.evaluate(dict(source, bins=source['bins'][:2400]))['status'] == 'INSUFFICIENT'


def test_replay_preserves_exclusions_and_pair_support():
    source = stored(inputs.OUTPUT.name)
    compare(timing.study(source), stored('pnt_local_summary_v1.json'))
    assert len(source['events']) == 13
    paired = stored('pnt_module_pairs_v1.json')
    minutes = {int(k): v for k, v in paired['minutes'].items()}
    assert pairs.summarize(source['events'], minutes) == paired['events']
    assert sum(paired['fix_field'].values()) == source['inventory']['gps.csv']['total']
    for row in paired['events']:
        for section in ('before', 'during', 'after', 'interior'):
            stats = row[section]
            assert stats['guarded']['n'] <= stats['same']['n'] <= stats['same']['requested']
    original, split = stored(env.INPUT.name), stored(env.SEGMENTS.name)
    assert set(original['sessions']) == set(env.FILES)
    assert len(split['sessions']) == 6
    assert original['receipts'] == split['receipts']
    compare(env.study(original), stored('pnt_environment_summary_v1.json'))
    compare(env.study(split), stored('pnt_outdoor_summary_v1.json'))
