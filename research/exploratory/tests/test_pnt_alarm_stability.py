"""Independent order checks, missingness and retained evidence for P2."""

import gzip
import json

import numpy as np
import pytest

from research.exploratory import pnt_alarm_stability as study
from research.exploratory import pnt_observation_pairing as pairing
from research.exploratory import pnt_solar_transfer as transfer
from research.exploratory.tests.test_pnt_observation_pairing import DAY, rinex


def strength_file():
    return rinex(extra_header=f'{"BOR1":60}MARKER NAME').replace('C2W', 'S1C').replace(
        '21000005.000', '      45.000')


def test_s1c_kept_distinct_from_code_and_native_time():
    text = strength_file()
    rows, _ = pairing.reference_s1c(text, DAY, 'BOR100POL')
    assert rows == {(28800, 'G01'): 45.}
    with pytest.raises(ValueError, match='signals'):
        pairing.reference_codes(text, DAY, signals=('S1C',))
    with pytest.raises(ValueError, match='marker'):
        pairing.reference_s1c(text, DAY, 'WARN00DEU')
    with pytest.raises(ValueError, match='non-grid'):
        pairing.reference_s1c(text.replace('0.0000000  0  1', '0.1250000  0  1'), DAY, 'BOR100POL')


@pytest.mark.parametrize('label', ['GLONASS SLOT / FRQ #', 'GLONASS COD/PHS/BIS'])
def test_scope_of_glonass_exception(label):
    event = '> 2024 09 11 07 00  0.0000000  4  1\n' + ' ' * 60 + label + '\n'
    s = strength_file().replace('> 2024', event + '> 2024')
    assert pairing.reference_s1c(s, DAY, 'BOR100POL')[1]['glonass_only_updates'] == 1
    with pytest.raises(ValueError, match='nonstandard'):
        pairing.reference_codes(s, DAY, signals=('C1C',))
    with pytest.raises(ValueError, match='header update'):
        pairing.reference_s1c(s.replace(label, 'SYS / # / OBS TYPES'), DAY, 'BOR100POL')


def test_rank_limits_match_sorted_history_with_ties_and_no_future_values():
    rng = np.random.default_rng(42)
    a = rng.integers(0, 100, (2, 720)).astype(float)
    a[1, :100] = np.nan
    ok, raw, limited, residual, (guard, delayed) = study.trailing(a)
    for i, row in enumerate(a):
        for j in range(240, len(row)):
            prev = row[j-240:j]
            ordered = sorted(prev[np.isfinite(prev)], reverse=True)
            n = len(ordered)
            assert ok[i, j] == (n >= 180)
            if ok[i, j]:
                assert raw[i, j] == (row[j] > ordered[n//100])
                assert limited[i, j] == (row[j] > ordered[(n+1)//100-1])
                assert residual[i, j] == row[j] - np.median(ordered)
            assert guard[i, j] == np.isfinite(prev[:180]).all()
            if guard[i, j]:
                assert delayed[i, j] == (row[j] > sorted(prev[:180], reverse=True)[1])
    a[:, 400:] += 1e5
    later = study.trailing(a)
    assert np.array_equal(later[1][:, :400], raw[:, :400])
    assert np.allclose(later[3][:, :400], residual[:, :400], equal_nan=True)


def test_seven_day_gap_and_absent_history():
    a = np.broadcast_to(np.arange(365.)[:, None], (365, 720)).copy()
    mask = np.ones_like(a, dtype=bool)
    fixed, daily = study.thresholds(a, mask)
    assert fixed == 89
    assert daily[97, 0] == 89
    assert daily[98, 0] == 90
    mask[62:90] = False
    assert np.isnan(study.thresholds(a, mask)[1][97, 0])


def test_runs_end_at_gaps_and_midnight():
    mask = np.array([[True, False, True], [True, True, False]])
    r = study.summarize(mask, np.ones_like(mask))
    assert (r['runs'], r['alarms'], r['quiet']) == (3, 4, 4)


def test_held_scores_reproduce_both_admission_rules():
    source = json.loads(gzip.decompress(study.OUTPUT.read_bytes()))
    assert len(source['epn']) == 315
    assert sum(x['size'] for x in source['epn']) == 1365070870
    assert all(len(x['sha256']) == 64 for x in source['epn'])
    for strict, name in [(True, 'strict'), (False, 'stability')]:
        path = study.OUTPUT.parent / f'pnt_alarm_{name}_v1.json'
        retained = json.loads(path.read_bytes())
        assert study.analyze(source, strict=strict) == retained
        for group in ('hel', 'epn'):
            scores = retained[group]['scores']['combined']
            assert len({m['evaluation']['paired']['quiet'] for m in scores['methods'].values()}) == 1
    assert retained['hel']['scores']['combined']['methods']['fixed']['evaluation']['available']['alarms'] == 5332


def test_transfer_margins_and_retained_fixed_reference():
    data = json.loads((study.OUTPUT.parent / 'pnt_solar_transfer_v1.json').read_bytes())
    rows = [r for pair in data.values() for r in pair.values() if r['status'] == 'EVALUATED']
    assert len(rows) == 9
    for label, expected in [('high', 62), ('quiet', 6)]:
        assert sum(r['methods']['fixed']['available'][label]['network'] for r in rows) == expected
    for row in rows:
        n = row['methods']['fixed']['paired']['quiet']['n']
        for values in row['matched'].values():
            assert all(v['expected_false_alarms'] == n * .01 for v in values.values())
    x = np.broadcast_to(np.arange(300.), (3, 300))
    labels = np.where(x[0] < 285, 'quiet', 'high')
    valid, normal, limited, residual, delayed = study.trailing(x)
    prior = np.full(3, 250.)
    prior_residual = np.zeros(3)
    signals = dict(fixed=(valid, x > 250), two_hours=(valid, normal), rank_limit=(valid, limited),
                   centered=(valid, residual > 0), guarded=delayed)
    roc = transfer.matched_margins(x, labels, valid[0], prior, prior_residual, residual, signals)
    assert roc['fixed']['network']['sensitivity'] == 1.
    assert roc['guarded']['network']['sensitivity'] == pytest.approx(.01)
