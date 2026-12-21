"""Synthetic geometry and clock controls plus offline NCLT evidence replay."""

import gzip
import io
import json

import numpy as np
import pytest

from research.exploratory import pnt_lidar as study
from research.exploratory import pnt_lidar_inputs as inputs
from research.exploratory.pnt_lidar_scan import RAYS, SCAN, points, register


def room(x, y, yaw):
    u, v = np.cos(RAYS+yaw), np.sin(RAYS+yaw)
    with np.errstate(divide='ignore'):
        r = np.minimum((np.where(u >= 0, 6., -4.)-x)/u,
                       (np.where(v >= 0, 5., -4.)-y)/v)
    return points(np.rint((100+r)*200).astype(np.uint16))


def test_synthetic_registration_and_absent_geometry():
    old, new = room(0, 0, 0), room(.22, .03, .025)
    fit = register(old, new, 0., 0., 0.)
    assert fit[:3] == pytest.approx((.22, .03, .025), abs=.002)
    empty = points(np.zeros(1081, np.uint16))
    assert register(empty, new, 0., 0., 0.)[-2:] == (0, 0.)


def test_scan_ties_gaps_and_corrupt_clocks():
    assert SCAN.itemsize == 2170
    data = np.zeros(3, dtype=SCAN)
    data['t'] = [90000, 110000, 360001]
    q = np.array([[100000, 300000]])
    selected = inputs.select(io.BytesIO(data.tobytes()), data.nbytes, q)
    assert selected['t'].tolist() == [[90000, 0]]
    with pytest.raises(ValueError, match='partial'):
        inputs.select(io.BytesIO(b''), 100, q)
    with pytest.raises(ValueError, match='increasing'):
        inputs.select(io.BytesIO(data[::-1].tobytes()), data.nbytes, q)


def test_new_pairing_keeps_outcomes_and_cannot_reuse_them():
    def gps(t):
        return np.column_stack((np.rint(t*1.e6), np.full(len(t), 3), 0*t, (1+t)/6371000))

    garmin = gps(np.arange(0, 11, .2))
    novatel = gps(np.arange(11)+.39)
    start = np.array([0])
    ends, old, new = inputs.pair_inputs(garmin, novatel, start)[0]
    assert ends == [[0, 10_000_000], [390_000, 10_390_000]]
    assert old == [[390000]*9, [1., .39]]
    assert new == [[10000]*9, [1., .01]]
    garmin[[0, 50], 3] += .005
    assert inputs.pair_inputs(garmin, novatel, start)[0][1:] == [old, new]
    garmin[6:30, 1] = 1
    assert inputs.pair_inputs(garmin, novatel, start)[0][2][1] is None


def linear_path():
    return [[int(t), int(t/1000), 0, 0, 30, 200] for t in inputs.OFFSETS]


def test_quality_and_separate_antenna_times():
    p = linear_path()
    assert study.quality(p) == 'strict'
    assert study.quality(None) == 'gap'
    ends = [[0, 10_000_000], [500_000, 9_500_000]]
    assert study.outcome(p, ends, [10, 19.1], [0]) == 'novatel_only'
    assert study.outcome(p, ends, [10, 19.1], study.SHIFTS['quarter']) == 'ambiguous'
    assert study.outcome(p, ends, [30, 20], [0]) == 'both'
    assert study.outcome(p, ends, [None, 20], [0]) == 'missing_endpoint'
    with pytest.raises(ValueError, match='too short'):
        study.distance(p, ends[0], 0, [3_000_000])
    p[2][4] = 9
    assert study.quality(p) == 'geometry'
    p[2][4] = 30
    for i, row in enumerate(p):
        row[2] = 100*i
    assert study.quality(p) == 'unstable'


def test_shifted_gyro_and_angle_wrap():
    p = linear_path()
    for row in p:
        row[3] = round(.0002*max(0, row[0]-3.e6))
    t = np.arange(-1_000_000, 11_000_000, 10000)
    gyro = np.column_stack((t, (6.2 + np.maximum(0, t-3_100_000)*2.e-7) % (2*np.pi)))
    errors = inputs.turn_errors(p, gyro, 0)
    assert len(errors) == 7
    assert inputs.LAGS[np.argmin(np.sum(errors, axis=0))] == 100
    assert not inputs.turn_errors(p, gyro[:100], 0)


def test_replay_and_accounting():
    files = json.loads(gzip.decompress(inputs.RAW.read_bytes()))
    assert [f['day'] for f in files] == study.DAYS
    assert sum(len(f['paths']) for f in files) == 8692
    for f in files:
        assert len(f['sha256']) == 64 and len(f['sensor_sha256']) == 64
        for _, _, (tags, scores) in f['receivers']:
            assert all(t is None or 0 <= t <= 110000 for t in tags)
            if scores is not None:
                assert tags.count(None) <= 2
    result = study.replay()
    assert result == json.loads(study.SUMMARY.read_bytes())
    for group, n in zip(('training', 'A', 'B'), (3312, 2746, 2634)):
        audit = result['timing'][group]
        assert audit['old_skew']['n'] == audit['new_skew']['n']
        assert sum(result['nominal'][group]['counts'].values()) == n
        for label in ('control', 'garmin_only', 'novatel_only', 'both'):
            assert (result['old_common'][group]['groups'][label]['paired']
                    == result['new_common'][group]['groups'][label]['paired'])


def test_prefix_is_separate_from_frozen_rejection():
    frozen = json.loads(study.SUMMARY.read_bytes())
    extra = study.replay(prefix=True)
    last = study.DAYS[-1]
    assert frozen['daily'][last]['counts']['gap'] == 278
    assert extra['daily'][last]['counts']['strict'] == 67
    assert extra['nominal']['A'] == frozen['nominal']['A']
    assert extra['nominal']['cuts'] == frozen['nominal']['cuts']
    assert extra['nominal']['B']['groups']['control']['paired'] == 133


def test_isolated_velocity_spikes_and_corroboration():
    from research.exploratory.pnt_lidar_sensitivity import peak_change, sensitivity

    p = linear_path()
    p[23][1] -= 400
    assert study.quality(p) == 'strict'
    assert peak_change(p) > 1.5
    result = sensitivity()
    assert result['A']['flagged'] == 38
    assert result['B']['flagged'] == 50
    assert result['A']['changed'] == [['2012-03-17', 305]]
    assert result['B']['changed'] == [['2012-12-01', 266]]
    assert result['A']['corroborated']['groups']['control']['paired'] == 107
    assert result['B']['corroborated']['groups']['control']['paired'] == 111
