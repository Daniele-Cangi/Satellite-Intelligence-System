"""Carrier admission, causal adaptation, separation of calibration and assessment."""

import gzip
import json

import numpy as np
import pytest

from research.exploratory import pnt_persistence as study
from research.exploratory import pnt_phase_bins as bins
from research.exploratory.pnt_observation_pairing import reference_codes
from research.exploratory.tests.test_pnt_observation_pairing import DAY, rinex


def test_signed_phase_rejects_flags_on_either_band():
    hdr = rinex(extra_header=f'{"KIR0":60}MARKER NAME').replace('C1C C2W', 'L1C L2W')
    body = hdr.rsplit('G01', 1)[0] + 'G01' + f'{-1234.:14.3f} 7{2367.:14.3f}0'
    rows, _ = bins.reference_phase(body, DAY, 'KIR000SWE')
    assert rows == {(28800., 'G01'): (-1234., 2367.)}
    for i in [17, 33]:
        bad = list(body)
        bad[body.rindex('G01') + i] = '1'
        rows, status = bins.reference_phase(''.join(bad), DAY, 'KIR000SWE')
        assert not rows and status['flagged_phase'] == 1
    with pytest.raises(ValueError, match='non-grid'):
        bins.reference_phase(body.replace('0.0000000  0  1', '0.5000000  0  1'), DAY, 'KIR000SWE')


def test_mad_and_support_never_span_a_gap_or_bin():
    # 9 differences with magnitudes 0..8 cycles, MAD 2 cycles.
    rows = {(30*t, f'G{i:02}'): (10 + (t-1)*(t-2)/2, 1)
            for i in range(1, 5) for t in range(1, 12)}
    r = bins.variability(rows)
    assert r['mm'][0] == pytest.approx(2000 * 299792458 / 1575420000)
    assert r['prns'][:2] == [4, 0]
    del rows[90, 'G04']
    assert bins.variability(rows)['prns'][0] == 4
    del rows[30, 'G04']
    r = bins.variability(rows)
    assert r['prns'][0] == 3 and r['mm'][0] is None


def test_freeze_release_missing_data_and_future_invariance():
    x = np.zeros((2, 100))
    x[0, 10:60] = 5
    x[0, 60:65] = 1
    x[0, 65:70] = .5
    x[0, 70] = np.nan
    s = study.detectors(x)
    assert s['moving'][0, 59] == 0
    assert np.all(s['gated'][0, 11:60] == 5)
    assert s['gated'][0, 64] == 1
    assert s['gated'][0, 69] < .5
    assert s['gated'][0, 74] == s['gated'][1, 3] == 0
    x[:, 50:] = -10
    for key, values in study.detectors(x).items():
        np.testing.assert_equal(s[key][:, :50], values[:, :50])
        assert np.isnan(s[key][0, 70:74]).all()


def test_calibration_independent_of_future_labels_and_values():
    x = np.random.default_rng(42).uniform(1, 10, (3, 35, 288))
    kp = np.zeros(x.shape[1:])
    x[1, 0, 0] = np.nan
    z, fit = study.normalized(x, kp <= 2)
    assert np.isnan(z[:, 0, 0]).all()
    scores = study.evaluate(z[0], kp)
    x[:, study.TRAIN:] *= 100
    kp[study.TRAIN:] = 8
    changed, second = study.normalized(x, kp <= 2)
    assert second == fit
    for name, result in study.evaluate(changed[0], kp).items():
        assert scores[name]['threshold'] == result['threshold']
        assert result['matched'] is None
    with pytest.raises(ValueError, match='30 common'):
        study.normalized(x, kp > 7)


def test_ties_match_exact_quiet_budget():
    x = np.r_[np.zeros(98), 1., 1., 2., 1., np.nan]
    low = np.arange(len(x)) < 100
    s = study.matched(x, low, ~low)
    assert s == dict(cutoff=1., tie_weight=.5, expected_late=1.5, late_n=2, quiet_n=100)


def test_definitive_kp_clock_and_inventory_fail_closed():
    start = bins.STARTS[0]
    obj = dict(datetime=[f'{start + bins.timedelta(days=i)}T{h:02d}:00:00Z'
                         for i in range(35) for h in range(0, 24, 3)],
               status=['def'] * 280, Kp=[1] * 280, meta={})
    assert len(bins.labels(json.dumps(obj), start)['kp']) == 280
    for key, value in [('status', 'now'), ('datetime', 'wrong'), ('Kp', -1)]:
        other = dict(obj, **{key: [value] + obj[key][1:]})
        with pytest.raises(ValueError):
            bins.labels(json.dumps(other), start)
    with pytest.raises(ValueError, match='inventory'):
        study.study(list(bins.sources())[::-1])


def test_non_gps_exception_is_phase_only_and_cannot_hide_a_gps_update():
    hdr = rinex(extra_header=f'{"KIR0":60}MARKER NAME')
    event = ('> 2024 09 11 08 00  0.0000000  4  2\n'
             + f'{"C L2I  0.00000   2 C08":60}SYS / PHASE SHIFT\n'
             + f'{"                   C01":60}SYS / PHASE SHIFT\n')
    code = hdr.replace('> 2024', event + '> 2024')
    phase = code.replace('C1C C2W', 'L1C L2W')
    assert bins.reference_phase(phase, DAY, 'KIR000SWE')[1]['non_gps_updates'] == 1
    with pytest.raises(ValueError, match='nonstandard'):
        reference_codes(code, DAY)
    for before, after in [('C L2I', 'G L1C'), ('C01', 'G01'), ('C08', 'G08'),
                          ('2 C08', '3 C08'), ('SYS / PHASE SHIFT', 'SYS / SCALE FACTOR')]:
        with pytest.raises(ValueError, match='phase'):
            bins.reference_phase(phase.replace(before, after), DAY, 'KIR000SWE')


def test_failed_original_and_identical_archive_inputs():
    root = bins.OUTPUT.parent
    original = json.loads(gzip.decompress((root / 'pnt_phase_bins_v1.json.gz').read_bytes()))
    assert study.study(original) == json.loads((root / 'pnt_persistence_v1.json').read_bytes())
    corrected = json.loads(gzip.decompress(bins.OUTPUT.read_bytes()))
    for old, current in zip(original, corrected, strict=True):
        assert old.get('sha256') == current.get('sha256')
        if old['status'] != 'REJECTED':
            assert old == current


def test_onset_needs_a_jump_expires_and_stays_causal():
    x = np.zeros((2, 220))
    x[0, 12:] = 5
    x[1] = np.minimum(np.arange(220) / 144., 1.) * 5
    scores = study.detectors(x, True)
    assert scores['onset'][0, 47] == 5
    assert scores['onset'][0, 110] < .01
    assert scores['gated'][0, 110] == 5
    assert np.nanmax(scores['onset'][1, 120:180]) < .3
    x[:, 100:] = 20
    x[:, 130] = np.nan
    after = study.detectors(x, True)['onset']
    np.testing.assert_equal(after[:, :100], scores['onset'][:, :100])
    assert np.isnan(after[:, 130:134]).all()
    assert np.all(after[:, 135] < 20)


@pytest.mark.parametrize('path, report, follow_up', [
    (bins.OUTPUT, 'pnt_persistence_v2.json', False),
    (bins.ONSET_OUTPUT, 'pnt_onset_v1.json', True),
])
def test_retained_study_and_original_decisions(path, report, follow_up):
    files = json.loads(gzip.decompress(path.read_bytes()))
    result = study.study(files, follow_up=follow_up)
    saved = json.loads((path.parent / report).read_bytes())
    for name, window in result.items():
        # libm log1p and robust statistics may differ in the last bits.
        expected = saved[name]
        if 'unsupported' in expected:
            assert window == expected
            continue
        for field in ('center', 'scale'):
            np.testing.assert_allclose(window['fit'].pop(field), expected['fit'].pop(field),
                                       rtol=1e-12)
        for group, ref in [(window['network'], expected['network'])] + [
                (window['local'][s], expected['local'][s]) for s in bins.SITES]:
            for method, row in group.items():
                target = ref[method]
                assert row.pop('threshold') == pytest.approx(target.pop('threshold'), abs=1e-12, rel=0)
                assert row.pop('matched') == pytest.approx(target.pop('matched'), abs=1e-12, rel=0)
    assert result == saved
