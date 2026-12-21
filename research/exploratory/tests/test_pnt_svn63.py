from datetime import datetime
import gzip
import json
from pathlib import Path

import pytest

from research.exploratory import pnt_svn63 as study
from research.exploratory.pnt_texbat_noaa import rinex2_c1_text
from research.exploratory.tests.test_pnt_texbat_noaa import rinex2


def test_rinex_211_default_clock_only_by_explicit_opt_in():
    content = '\n'.join(line for line in rinex2().splitlines() if 'RCV CLOCK OFFS APPL' not in line)
    with pytest.raises(ValueError, match='clock'):
        rinex2_c1_text(content, 'TXAU')
    rows, counts = rinex2_c1_text(content, 'TXAU', allow_default_clock=True)
    assert rows[477900, 1] == 21000001.
    assert counts['rinex211_default_clock'] == 1
    for bad in (content.replace('2.11', '2.10'), content.replace('G12\n', 'G12     0.00000\n')):
        with pytest.raises(ValueError, match='clock'):
            rinex2_c1_text(bad, 'TXAU', allow_default_clock=True)


def test_other_gps_week_and_exact_grid():
    content = rinex2().replace(' 12  9 14 12 45', ' 23  7  9 12 45').replace(
        '2012     9    14', '2023     7     9')
    with pytest.raises(ValueError, match='outside'):
        rinex2_c1_text(content, 'TXAU')
    day = datetime(2023, 7, 9)
    rows, _ = rinex2_c1_text(content, 'TXAU', midnight=day)
    assert rows[45900, 13] == 21000013.
    with pytest.raises(ValueError, match='time'):
        rinex2_c1_text(content.replace('0.0000000', '0.0000001'), 'TXAU', midnight=day)


def test_retained_scores_recompute_all_spatial_decisions_and_exposed_contrast():
    path = Path(study.__file__).parent / 'results' / 'pnt_svn63_v1.json.gz'
    retained = json.loads(gzip.decompress(path.read_bytes()))
    assert study.recorded_contrast() == retained['jammertest_2025']
    assert retained['jammertest_2025']['counts']['UNSHARED_AT_SCREEN'] == 102
    for pair in retained['pairs']:
        for day in pair.values():
            grid = range(day['first_gpst_s'], day['first_gpst_s'] + 3600, 30)
            scores = {site: {int(k): v for k, v in rows.items()}
                      for site, rows in day['scores_m'].items()}
            assert len(scores) == 3 and len(day['requested_sites']) == 5
            for site in scores:
                result = study.step_report(scores, site, grid, **retained['screen'])
                assert result['counts'] == day['rotating_local'][site]
        shared = [f for f in pair['event']['flags'] if f['status'] == 'SHARED_STEP']
        assert len(shared) == 3 and len({f['gpst_s'] for f in shared}) == 1
        assert all(f['in_g01_window'] and f['raw_third_m'] < -10 and
                   f['asynchronous_status'] == 'UNSHARED_AT_SCREEN' for f in shared)
        assert not pair['previous_day']['counts'].get('SHARED_STEP')


def test_full_day_extension_preserves_scores_and_exposes_health_conflict():
    root = Path(study.__file__).parent / 'results'
    narrow = json.loads(gzip.decompress((root / 'pnt_svn63_v1.json.gz').read_bytes()))
    daily = json.loads(gzip.decompress((root / 'pnt_svn63_daily_v1.json.gz').read_bytes()))
    assert daily['full_day_extension'] and not narrow['full_day_extension']
    for pair, full in zip(narrow['pairs'], daily['pairs'], strict=True):
        for label, window in pair.items():
            day = full[label]
            assert window['sources'] == day['sources']
            assert day['epochs'] == 2880
            for site, epochs in window['scores_m'].items():
                assert all(day['scores_m'][site][t] == row for t, row in epochs.items())
            assert all(flag in day['flags'] for flag in window['flags'])
    july = daily['pairs'][1]['event']
    later, = [f for f in july['flags'] if f['status'] == 'UNSHARED_AT_SCREEN']
    assert (later['site'], later['prn'], later['gpst_s']) == ('ZSU4', 'G01', 40020)
    before, after = later['nav_context']
    assert before['model'] == after['model'] == before['latest_composite'][0]
    assert before['model']['sv_health'] == 0
    latest, = after['latest_composite']
    assert latest['sv_health'] == 60
    assert 39990 < latest['tx_gpst_s'] <= 40020
