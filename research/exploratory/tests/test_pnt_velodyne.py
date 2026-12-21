"""Synthetic controls and replay of physical P2 measurements."""

import gzip
import io
import json
import tarfile

import numpy as np
import pytest

from research.exploratory import pnt_counter as counter
from research.exploratory import pnt_rubidium as rub
from research.exploratory import pnt_velodyne as vel
from research.exploratory import pnt_velodyne_inputs as inputs
from research.exploratory import pnt_velodyne_scan as scan


def test_packet_format_and_fragment():
    day = 'day'
    raw = scan.HEADER.pack(b'\x9c\xad'*4, 1, 123, 0) + b'x'*8
    for data in (raw, bytes(len(raw))):
        item = tarfile.TarInfo(day+'/velodyne_hits.bin')
        item.size = len(data)+len(raw)
        buf = io.BytesIO(gzip.compress(item.tobuf()+data+raw[:-2]))
        if data == raw:
            assert list(scan.packets(buf, day)) == [(123, b'x'*8)]
        else:
            with pytest.raises(ValueError, match='packet'):
                list(scan.packets(buf, day))


def test_packet_clock_cannot_hide_a_lost_packet():
    tags = np.r_[0, np.cumsum([553]*100+[1106]+[553]*99)]
    result = vel.clock_summary([inputs.clock(tags)])
    assert result['intervals'] == 200 and result['off_cadence'] == 1
    assert result['blocks'] == 2 and result['residual_us'] == dict(
        n=1, median=4., p95=4., maximum=4.)


def test_fit_three_perpendicular_planes_and_motion():
    rng = np.random.default_rng(42)
    planes = []
    for axis in range(3):
        points = rng.uniform(-4, 4, (750, 3))
        points[:, axis] = 5.
        planes.append(points)
    old = np.vstack(planes)
    rotation = scan.Rotation.from_rotvec([.01, -.02, .03]).as_matrix()
    shift = np.array([.22, -.04, .02])
    new = (old-shift) @ rotation
    rot, step, n, strength = scan.fit(old, new, np.eye(3), np.zeros(3))
    assert n >= 120 and strength >= 5
    assert rot == pytest.approx(rotation, abs=.0001)
    assert step == pytest.approx(shift, abs=.001)


def straight():
    return [[int(t), int(t/1000), 0, 0, *list(np.eye(3).ravel()*1.e6), 400, 20, 165]
            for t in scan.GRID]


def test_3d_screen_and_separate_endpoints():
    path = straight()
    assert vel.quality(path) == 'accepted'
    ends = [[0, 10000000], [500000, 9500000]]
    assert vel.outcome(path, ends, [10, 19.2], [0]) == 'novatel_only'
    assert vel.outcome(path, ends, [10, 19.2], [0, -250000, 250000]) == 'ambiguous'
    path[10][1] -= 300
    assert vel.quality(path) == 'unstable'
    path[10][-2] = .25
    assert vel.quality(path) == 'geometry'
    with pytest.raises(ValueError, match='grid'):
        vel.quality(path[:-1])


def test_counter_excludes_future_and_missing_support():
    t = np.arange(0, 100000, 960.)
    phase = 2*t+3
    target = 92160
    expected = counter.predict(t, phase, target, 960)
    assert expected == pytest.approx([0, (target-960)*2+3, target*2+3, target*2+3])
    phase[t > target-960] = 1.e8
    assert counter.predict(t, phase, target, 960) == pytest.approx(expected)
    assert counter.predict(t[:10], phase[:10], target, 960) is None
    assert counter.counter_at(np.array([0., 4.]), [1., 5.], 2.) is None
    assert counter.counter_at(np.array([0., 1.]), [1., 5.], .25) == 2.
    assert counter.counter_at(np.array([0., 1.]), [1., 5.], 2.) is None


def test_common_view_needs_same_satellites_at_both_sites():
    a, b = {}, {}
    for t in range(3):
        a[t] = {f'G{i:02d}'.encode(): i*1.e6 for i in range(4)}
        b[t] = {k: v+17*t*1.57542 for k, v in a[t].items()}
    assert rub.compare(a, b)[0] == [[4, 17., 0.], [0, None, None]]
    del b[2][b'G01']
    assert rub.compare(a, b)[0][0] == [3, None, None]


def test_rubidium_rows_and_counter_results():
    records = json.loads(gzip.decompress(rub.OUTPUT.read_bytes()))
    result = rub.study(records)
    assert set(result) == {'022', '055', '088'}
    for record in records:
        assert all(r['status'] == 'read' and len(r['sha256']) == 64 for r in record['sites'])
        assert len(record['events']) == 2
        for event in record['events']:
            assert all(abs(n) < 500000 for _, *v in event['estimates'][0] for n in v)
            assert all(abs(n) > 500000 for _, *v in event['estimates'][1] for n in v)
    summary = json.loads(counter.SUMMARY.read_bytes())
    assert summary['sha256'] == counter.DIGEST
    for table in summary['results'].values():
        assert table['missing'] == 0
        for key in ('A', 'B'):
            assert table['linear6'][key]['n'] == table['last'][key]['n']


def test_velodyne_offline_coverage_and_outcomes():
    study = vel.replay()
    audit = vel.replay(audit=True)
    assert audit['added_moving'] == audit['shorter'] == 38
    assert audit['common_moving'] == 7
    assert study == json.loads(vel.SUMMARY.read_bytes())
    for name in ('A', 'B'):
        report = study[name]
        assert sum(report['notes'].values()) == 108
        for day in report['daily'].values():
            assert day['union'] == day['old'] + day['added'] <= 12
            assert day['added'] <= day.get('accepted', 0)
        for k in ('control', 'garmin_only', 'novatel_only', 'both'):
            def count(source):
                return report[source]['groups'][k]['paired']
            assert count('union') == count('planar') + count('added')


def test_schedules_ignore_future_steps_and_keep_missing_cases():
    fixed = rub.schedule([100, 2500], [4901, 4903, 7331])
    assert fixed['errors_s'] == {'4900': 1, '7300': None, '9700': None}
    assert fixed['unmatched'] == [4903, 7331]
    seed = [7300, 9700]
    assert rub.rolling(seed, [12110, 14520])['signed_errors_s'] == [10, 0, None]
    assert rub.rolling(seed, [12110, 14999])['signed_errors_s'][0] == 10
    result = rub.forward_study()
    assert [r['supported'] for r in result.values()] == [7198]*3
    assert max(abs(e) for r in result.values() for e in r['errors_s'].values()) == 13
    assert all(not r['unmatched'] for r in result.values())


def test_held_out_day_extensions():
    result = rub.late_study()
    assert sum(r['supported'] for r in result.values()) == 226395
    assert sum(len(r['confirmed']) for r in result.values()) == 89
    assert sum(r['rolling']['hits'] for r in result.values()) == 89
    assert sum(e is not None for r in result.values() for e in r['fixed']['errors_s'].values()) == 13
