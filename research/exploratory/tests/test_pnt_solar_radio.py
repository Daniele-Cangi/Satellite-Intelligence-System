"""Offline checks for independent radio labels and the paired benchmark."""

from datetime import datetime
import gzip
import json
from pathlib import Path

import pytest

from research.exploratory import pnt_solar_radio as study
from research.exploratory.tests.test_pnt_texbat_noaa import rinex2


@pytest.mark.parametrize('width', [6, 7, 8])
def test_radio_column_alignment_duplicate_and_invalid_values(width):
    def row(t, value):
        fields = (1, 2, 56789, value, 4, 5, 6, 7)
        return 'LISS201203041100' + t + ''.join(f'{v:>{width}}' for v in fields)

    raw = '\n'.join([row('00', 20000), row('01', 42), row('01', 43), row('02', -1), row('03', '')])
    data = gzip.compress(raw.encode())
    day = datetime(2012, 3, 4)
    flux, counts = study.radio_seconds(data, day, 'LISS', width)
    assert flux == {39600: 20000}
    assert counts['duplicate_rows'] == 1
    assert counts['missing_or_nonpositive'] == 2
    with pytest.raises(ValueError):
        study.radio_seconds(data, day, 'K7OL', width)


def test_offset_labels_and_symmetric_quiet_guard():
    grid = range(600, 1350, 30)
    radio = dict.fromkeys(range(200, 1800), 80)
    for i in range(570, 600):
        radio[i] = 10000
    labels = study.radio_labels(radio, grid, 15)
    assert labels[600]['label'] == 'high'
    assert labels[900]['label'] == 'unknown'
    assert labels[930]['label'] == 'quiet'
    for i in range(570, 574):
        del radio[i]
    assert study.radio_labels(radio, grid, 15)[600]['label'] == 'unknown'


def test_field_selection_and_absent_fields():
    text = rinex2().replace('    S1    C1', '    C1    S1')
    kwargs = dict(midnight=datetime(2012, 9, 14), allow_default_clock=True)
    values, counts = study.rinex2_field_text(text, 'TXAU', 'S1', **kwargs)
    assert values[477900, 2] == 21000002
    assert counts['selected_s1_rows'] == 13
    with pytest.raises(ValueError):
        study.rinex2_field_text(text, 'TXAU', 'S2', **kwargs)


def test_causal_fade_requires_six_prior_samples_and_four_channels():
    series = {(t, prn): 50. for t in range(120, 300, 30) for prn in range(4)}
    for prn in range(4):
        series[300, prn] = 45.
        series[330, prn] = 10.
    assert study.fades(series, range(300, 330, 30), 0)[0] == {300: 5.}
    del series[120, 2]
    assert not study.fades(series, range(300, 330, 30), 0)[0]


def test_matched_rate_ties_are_probabilities_and_not_transfer_results():
    q = [2., 2., 1., 0.]
    result = study.matched_rate(q, [3., 2., 0.], .25)
    assert result['tie_probability'] == .5
    assert result['expected_false_alarms'] == 1
    assert result['sensitivity'] == .5
    assert study.matched_rate(q, [2.], 0.)['sensitivity'] == 0.
    fixed = study.compare([0.] * 100, q, [1.])
    assert fixed['fixed']['calibration_alarms'] == 0
    assert fixed['fixed']['false_alarms'] == 3
    assert study.compare([], q, [1.])['status'] == 'INSUFFICIENT_SUPPORT'
    with pytest.raises(ValueError):
        study.matched_rate([float('nan')], [1.], .01)


def test_solar_geometry_day_and_night():
    day = datetime(2012, 3, 20)
    xyz = [6378137., 0., 0.]
    assert study.solar_elevation(xyz, day, 43200) > 85
    assert study.solar_elevation(xyz, day, 0) < -85


def test_peer_score_excludes_local_values_and_other_regional_network():
    grid = range(0, 3600, 30)
    radio = {t: {'label': 'quiet' if t < 3000 else 'high'} for t in grid}
    data = {s: {t: t / 30 for t in grid} for s in 'ABCD'}
    days = {'calibration': dict(radio=radio, scores={'S1': data}),
            'event': dict(radio=radio, scores={'S1': {s: v.copy() for s, v in data.items()}})}

    def compute():
        return study.paired(days, 'S1', ('A', 'B', 'C'))['sites']['A']['methods']

    before = compute()
    days['event']['scores']['S1']['D'][3090] = 10000.
    assert compute() == before
    days['event']['scores']['S1']['A'][3090] = -9999.
    after = compute()
    assert after['peers'] == before['peers']
    assert after['local'] != before['local']
    del days['event']['scores']['S1']['C']
    assert compute()['local']['status'] == 'INSUFFICIENT_SUPPORT'


def test_recompute_every_comparison_from_retained_scores():
    path = Path(study.__file__).parent / 'results' / 'pnt_solar_radio_v1.json.gz'
    retained = json.loads(gzip.decompress(path.read_bytes()))
    assert len(retained['cases']) == 5
    missing, count = 0, 0
    for case in retained['cases']:
        days = case['days']
        for day in days.values():
            assert len(day['radio']) == 360
            day['radio'] = {int(t): v for t, v in day['radio'].items()}
            for band in study.BANDS:
                for site, vals in day['scores'][band].items():
                    day['scores'][band][site] = {int(t): x for t, x in vals.items()}
            for source in day['sources'].values():
                count += 1
                missing += source.get('original_http_status') == 404
        for name, sites in [('CORS', study.SITES), ('EPN', study.EUROPE)]:
            region = case['networks'][name]
            comps = {band: study.paired(days, band, sites) for band in study.BANDS}
            assert comps == region['comparisons']
            assert study.dual_control(days, comps, sites) == region['dual']
            for row in region['dual'].values():
                for values in row['methods'].values():
                    if values['status'] == 'EVALUATED':
                        fixed = values['fixed']
                        assert fixed['hits'] == len(fixed['alarm_tags']['high'])
                        assert fixed['false_alarms'] == len(fixed['alarm_tags']['quiet'])
    assert (count, missing) == (240, 11)


def test_regional_comparison_is_sensitive_to_local_choice():
    from research.exploratory import pnt_solar_regional as regional

    report = json.loads(gzip.decompress(regional.REPORT.read_bytes()))
    result = regional.analyze(report)
    rows = [r for pair in result['regions'].values() for r in pair.values()]
    assert len(rows) == 10
    assert sum(r['labels']['high'] for r in rows) == 160
    assert result['regions']['2006-12-06']['EPN']['status'] == 'INSUFFICIENT_SUPPORT'
    observed = [r for r in rows if r['status'] == 'EVALUATED']
    assert len(observed) == 9
    assert sum(r['paired']['quiet'] for r in observed) == 1273
    assert sum(r['paired']['high'] for r in observed) == 112
    for m, expected, hits, false in [('coverage', 58.992, 54, 17), ('elevation', 63.992, 56, 17),
                                     ('network', 63, 62, 6)]:
        results = [r['methods'][m] for r in observed]
        roc = [x['matched']['0.01'] for x in results]
        assert sum(x['expected_false_alarms'] for x in roc) == pytest.approx(12.73)
        assert sum(x['expected_hits'] for x in roc) == pytest.approx(expected)
        assert sum(x['fixed']['hits'] for x in results) == hits
        assert sum(x['fixed']['false_alarms'] for x in results) == false
    assert all(0.05 < x['dual']['gain'] < 0.125 for x in result['omit'].values())


def test_no_event_data_for_regional_selection_and_no_fallback():
    from research.exploratory import pnt_solar_regional as regional

    report = json.loads(gzip.decompress(regional.REPORT.read_bytes()))
    case = next(c for c in report['cases'] if c['event'] == '2012-03-04')
    before = regional.regional(case, 'EPN')
    assert before['choices'] == {'coverage': 'EBRE', 'elevation': 'NICO'}
    del case['days']['event']['scores']['S1']['NICO']
    after = regional.regional(case, 'EPN')
    assert after['choices'] == before['choices']
    assert after['paired']['high'] == 0
    assert after['status'] == 'INSUFFICIENT_SUPPORT'
