import json
import subprocess
import sys
from dataclasses import replace

import pytest

from pnt.common_step import centered_change, classify, from_fixed_epochs, step_report
from pnt.fixed_site import analyze
from pnt.model import day_context
from pnt.tests.test_fixed_site import (DAY, TIME, POSITIONS, constellation, nav_text,
                                       observations, rinex, source_files)


SCREEN = dict(threshold_m=10., tolerance_m=5.)


def test_common_clock_cancels_but_single_channel_step_survives():
    first = dict(a=7., b=12., c=17., d=20.)
    second = {k: v + 150. for k, v in first.items()}
    epochs = {0: first, 30: second}
    assert centered_change(epochs, 30) == dict.fromkeys(first, 0.)
    second['c'] -= 27.
    assert centered_change(epochs, 30) == dict(a=0., b=0., c=-27., d=0.)
    assert not centered_change(epochs, 60)
    del second['a']
    assert not centered_change(epochs, 30)


def test_raw_difference_cancels_quadratic_motion_and_requires_history():
    data = {t: {s: i * t**2 + t for i, s in enumerate('abcd')} for t in range(0, 120, 30)}
    data[90]['b'] += 40
    assert centered_change(data, 90, raw_third=True)['b'] == 40
    del data[30]
    assert not centered_change(data, 90, raw_third=True)


@pytest.mark.parametrize('remote,expected', [
    ({'x': -10, 'y': -15}, 'SHARED_STEP'),
    ({'x': -10, 'y': -15.01}, 'DISAGREEMENT'),
    ({'x': -10, 'y': -9}, 'DISAGREEMENT'),
    ({'x': 10, 'y': 10}, 'DISAGREEMENT'),
    ({'x': 0, 'y': 1}, 'UNSHARED_AT_SCREEN'),
    ({'x': 0}, 'INSUFFICIENT_PEERS'),
])
def test_signed_concordance_never_averages_away_disagreement(remote, expected):
    assert classify(-10., remote, **SCREEN) == expected


def test_remote_only_control_independent_of_local_and_missing_data():
    series = {'local': {}, 'x': {30: {'s': 30.}}, 'y': {30: {'s': 31.}}}
    for local_value, expected in [(None, 'NO_LOCAL_SCORE'), (-30., 'DISAGREEMENT'),
                                  (1., 'BELOW_SCREEN'), (32., 'SHARED_STEP')]:
        if local_value is not None:
            series['local'][30] = {'s': local_value}
        report = step_report(series, 'local', [0, 30], **SCREEN)
        assert report['counts']['network_agreements'] == 1
        assert report['counts']['paired_scores'] == int(local_value is not None)
        assert report['epochs'][1]['crossings'][0]['status'] == expected


def test_reject_invalid_screen_tags_and_nonfinite_observations():
    for limit in [0., 4., float('nan'), float('inf')]:
        with pytest.raises(ValueError):
            classify(2., {}, threshold_m=limit, tolerance_m=5.)
    with pytest.raises(ValueError):
        classify(10., {'a': float('nan')}, **SCREEN)
    with pytest.raises(ValueError, match='synchronized'):
        from_fixed_epochs([dict(gpst_s=30, receiver_measurement_gpst_s={'A': 29.99})], **SCREEN)


def test_cli_opt_in_reports_absent_history(tmp_path):
    paths, nav = source_files(tmp_path)
    output = tmp_path / 'report.json'
    command = [sys.executable, '-m', 'pnt', 'analyze', DAY.isoformat(), str(paths['local']), str(nav),
               '--reference', 'A=' + str(paths['A']), '--reference', 'B=' + str(paths['B']),
               '--start', str(TIME), '--stop', str(TIME + 30), '--output', str(output),
               '--step-screen', '10', '5']
    subprocess.run(command, check=True)
    report = json.loads(output.read_bytes())
    assert report['satellite_steps']['counts']['epochs_with_local_scores'] == 0
    assert report['assessments']['network_detection_gain'] == 'NOT_ASSESSED'


@pytest.mark.parametrize('shared', [True, False])
def test_identical_local_input_with_distinct_peers_and_health_transition(tmp_path, shared):
    nav = constellation()
    tow = day_context(DAY).sow_midnight + TIME
    nav['G01'] = [replace(nav['G01'][0], transmission_sow=tow - 30)]
    new = replace(nav['G01'][0], sv_health=60, transmission_sow=tow + 12)
    path = tmp_path / 'brdc.n'
    extra = nav_text({'G01': [new]}).splitlines(keepends=True)[2:]
    path.write_text(nav_text(nav) + ''.join(extra), encoding='ascii')
    first, second = observations(nav), observations(nav, time=TIME + 30)
    paths = {}
    for site, xyz in POSITIONS.items():
        if shared or site == 'local':
            second[site]['G01'] = tuple(v - 27. for v in second[site]['G01'])
        paths[site] = tmp_path / (site + '.rnx')
        paths[site].write_text(rinex(site.upper(), xyz, {TIME: first[site], TIME + 30: second[site]}),
                               encoding='ascii')
    local = paths.pop('local')
    options = dict(start_s=TIME, stop_s=TIME + 60)
    original = analyze(local, paths, path, DAY.isoformat(), **options)
    report = analyze(local, paths, path, DAY.isoformat(), step_screen=(10., 5.), **options)
    diagnostics = report.pop('satellite_steps')
    assert report == original
    row, = diagnostics['epochs'][1]['crossings']
    assert row['local_m'] == pytest.approx(-27., abs=.01)
    assert row['status'] == ('SHARED_STEP' if shared else 'UNSHARED_AT_SCREEN')
    assert row['network_agreement'] == shared
    assert row['nav_warnings'] == ['MODEL_DIFFERS_FROM_LATEST_RECORD',
                                   'NONZERO_HEALTH_IN_LATEST_RECORD']
