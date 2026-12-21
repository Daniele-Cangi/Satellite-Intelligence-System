"""Motion-reference separation, timing sensitivity and offline evidence replay."""

import gzip
import io
import json
import tarfile

import numpy as np
import pytest

from research.exploratory import pnt_motion as motion
from research.exploratory import pnt_motion_inputs as inputs
from research.exploratory import pnt_motion_joint as joint


def streams():
    # 1 m/s due east, 5 Hz GPS, 1 Hz second receiver.
    def gps(hz):
        t = np.arange(0, 60, 1 / hz)
        return np.column_stack((t * 1e6, np.full_like(t, 3), 0 * t, t / 6371000))
    x = np.arange(0, 60, .02)
    return dict(odometry_mu_100hz=np.column_stack((x * 1e6, x, 0 * x)),
                wheels=np.column_stack((x * 1e6, 1 + 0 * x, 1 + 0 * x)),
                kvh=np.column_stack((x * 1e6, 0 * x)), gps=gps(5), gps_rtk=gps(1))


def test_peer_is_never_an_outcome_input():
    data = streams()
    original = inputs.extract(data)
    for row in original['gps'][1:]:
        assert row == [10, 10, 10, 8, 12, 1, 0]
        assert motion.label(row, True) == 'moving_consistent'
    data['gps_rtk'][:, 3] += .001
    poisoned = inputs.extract(data)
    for a, b in zip(original['gps'], poisoned['gps']):
        assert a[:-1] == b[:-1]
        assert b[-1] > 6000
    data['gps_rtk'][:, 1] = 1
    missing = inputs.extract(data)
    for a, b in zip(original['gps'], missing['gps']):
        assert a[:-1] == b[:-1]
        assert b[-1] is None


def test_score_disjoint_from_target_outcome_and_clock_guard():
    data = streams()
    data['gps'][15 * 5, 3] -= 12 / 6371000
    row = inputs.extract(data)['gps'][1]
    assert row == [22, 10, 10, 8, 12, 1, 0]
    assert motion.label(row, False) == 'moving_anomaly'
    assert motion.label(row, True) == 'moving_ambiguous'
    data['gps'][17 * 5, 3] += 60 / 6371000
    changed = inputs.extract(data)['gps'][1]
    assert row[:5] == changed[:5]
    assert changed[-1] == 60 and changed[-2] == 61
    assert motion.label([0, 0, 0, 0, 1, None, None], True) == 'short_consistent'


def test_no_gap_bridge_or_reference_substitution():
    data = streams()
    data['wheels'] = data['wheels'][~((data['wheels'][:, 0] > 19e6)
                                       & (data['wheels'][:, 0] < 20e6))]
    row = inputs.extract(data)['gps'][1]
    assert motion.label(row, True) == 'no_reference'
    data = streams()
    data['odometry_mu_100hz'][:, 1] *= 2
    assert motion.label(inputs.extract(data)['gps'][1], False) == 'no_reference'
    x = streams()
    x['kvh'][:, 1] = np.pi / 2
    path = inputs.dead_reckoning(x['wheels'], x['kvh'])
    np.testing.assert_allclose(path[1][500], [0, 10], atol=1e-8)


def test_fix_reuse_and_nearest_invalid_cannot_fill_availability():
    # A tag at 0.5 s cannot contribute to both the endpoint and interior score.
    table = np.array([[.5e6, 3, 0., 1.], [2e6, 1, .1, .1], [3e6, 2, .1, .2]])
    _, _, ok = inputs.sample(table, np.array([[0, 1, 2, 3]]) * 1_000_000)
    assert ok.tolist() == [[True, False, False, True]]


def test_exclude_fused_products_before_parsing():
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w:gz') as archive:
        for name in [*inputs.CHANNELS, 'gps_rtk_err', 'groundtruth']:
            text = b'10,1,1,1,1\n' if name in inputs.CHANNELS else b'forbidden'
            item = tarfile.TarInfo('session/' + name + '.csv')
            item.size = len(text)
            archive.addfile(item, io.BytesIO(text))
    data, _ = inputs.decode(raw.getvalue(), 'session')
    assert set(data) == set(inputs.CHANNELS)
    grid, _ = inputs.decode(raw.getvalue(), 'session', grid_only=True)
    assert set(grid).isdisjoint(inputs.RECEIVERS)


def test_matched_ties_and_training_independence():
    m = motion.matched(np.r_[np.zeros(98), 1., 1.], np.array([1., 2.]))
    assert m == dict(cut=1., weight=.5, expected=1.5)
    files = [dict(day=d, status='READ', windows=20, gps=[
        [9, 9, 9, 9, 10, i, 2*i] for i in range(20)]) for d in inputs.DAYS]
    cuts = motion.compare(files, 'gps', True)['cuts']
    files[9]['gps'] = [[50, 9, 9, 9, 10, 0, 500]] * 20
    assert motion.compare(files, 'gps', True)['cuts'] == cuts
    with pytest.raises(ValueError, match='roster'):
        motion.study(files[::-1])


def test_grid_excludes_both_receivers_and_checks_provenance():
    data = streams()
    expected = inputs.extract(data, grid_only=True)
    del data['gps'], data['gps_rtk']
    assert inputs.extract(data, grid_only=True) == expected
    assert expected['bounds'][1] == [10, 10, 10, 10, 8, 12]
    assert joint.outcome(10, 25, 8, 12) == 'novatel_only'
    assert joint.outcome(25, 10, 8, 12) == 'garmin_only'
    assert joint.outcome(25, 25, 8, 12) == 'both'
    assert joint.outcome(12, 12, 8, 12) == 'ambiguous'
    with pytest.raises(ValueError, match='provenance'):
        joint.rows_for(dict(day='a'), dict(day='b'), 0)


def test_offline_motion_receipts_and_denominators():
    files = json.loads(gzip.decompress(inputs.OUTPUT.read_bytes()))
    grids = json.loads(gzip.decompress(joint.REFERENCE.read_bytes()))
    assert sum(f['windows'] for f in files) == 8692
    for f, g in zip(files, grids, strict=True):
        assert f['status'] == g['status'] == 'READ'
        assert set(g['counts']) == {'kvh', 'wheels', 'odometry_mu_100hz'}
        assert all(g['counts'][key] == f['counts'][key] for key in g['counts'])
        assert len(f['sha256']) == 64
    report = motion.study(files)
    assert report == json.loads((inputs.ROOT / 'pnt_motion_summary_v1.json').read_bytes())
    both = joint.study(files, grids)
    assert both == json.loads((inputs.ROOT / 'pnt_motion_joint_v1.json').read_bytes())
    for name in ('A', 'B'):
        for target in inputs.RECEIVERS:
            out = report[target]['stress'][name]
            assert out['status'] == 'NOT_MET'
            for key, stats in out['counts'].items():
                assert stats.get('paired', 0) <= stats.get('local_available', 0) <= stats['total']
                for field, n in stats.items():
                    assert sum(row.get(key, {}).get(field, 0) for row in out['daily'].values()) == n
            assert sum(x['total'] for x in out['counts'].values()) == sum(
                both['common'][name]['counts'].values())
