"""Checks for the co-located Hel background transfer."""

import numpy as np
import pytest

from research.exploratory import pnt_hel_background as study


def test_buffer_unpaired_tags_and_fixed_threshold():
    values = np.full((2, 365, len(study.GRID)), np.nan)
    values[:, 0, :100] = np.arange(100)
    values[:, 90:97] = 10000
    values[:, 97, :3] = [99., 100., 101.]
    values[0, 97, 3] = 1000.
    quiet = np.ones(values.shape[1:], dtype=bool)
    flux = np.full(quiet.shape, 70.)
    flux[97, 1:4] = [1000., 9999., 10000.]
    quiet[97, 1:4] = False
    result = study.score(values, quiet, flux)
    assert result['Q1']['methods']['average']['quiet_alarms'] == 1
    assert result['buffer']['paired'] == 7 * len(study.GRID)
    row = result['evaluation']
    assert (row['paired'], row['quiet'], row['paired_days']) == (3, 1, 1)
    assert row['methods']['average']['quiet_alarms'] == 1
    assert row['levels']['10000']['all_high'] == 1
    assert row['levels']['10000']['high'] == 0
    assert not row['levels']['10000']['methods']
    assert row['levels']['3000']['high'] == 1
    assert row['levels']['1000']['methods']['average']['fixed_hits'] == 2
    assert row['levels']['1000']['methods']['gps1']['matched']['sensitivity'] == 1.


def test_hel_rejects_mismatched_input_and_zero_scale():
    with pytest.raises(ValueError, match='Hel archive'):
        study.receivers(b'wrong')
    quiet = np.ones((365, len(study.GRID)), dtype=bool)
    with pytest.raises(ValueError, match='scale'):
        study.score(np.ones((2, *quiet.shape)), quiet, np.zeros(quiet.shape))


def test_padding_preserves_all_in_window_records_and_rejects_bad_rows():
    from datetime import datetime
    import gzip

    date = datetime(2025, 7, 21)
    early = b'\x00LISS20250721035007junk'
    previous = b'LISS20250720100000junk'
    first = b'LISS20250721075400' + b'       1' * 8
    last = b'LISS20250721140600' + b'       2' * 8
    raw = gzip.compress(b'\n'.join([early, previous, first, last]))
    assert gzip.decompress(study.in_window(raw, date)) == first + b'\n' + last
    bad = study.in_window(gzip.compress(b'\x00' + first), date)
    with pytest.raises(ValueError):
        study.radio_seconds(bad, date, 'LISS', 8)


def test_lear_fields_are_raw_and_duplicate_seconds_are_unavailable():
    def row(t, value):
        return f'0800{t} 000002 000003 000004 {value} 000006 000007 000008 000009'.encode()
    records = [row('00', '000090'), row('01', '000088'), row('01', '000089'),
               row('02', '//////'), row('03', '000000'), row('04', '000091')]
    assert study.lear_values(b'\n'.join(records), [28812]) == dict(seconds=2, minimum=90, maximum=91)


def test_archived_hel_support_and_separate_instrument_check():
    import json

    sources = json.loads(study.INVENTORY.read_bytes())
    all_files = [sources['hel'], *sources['san_vito'], *sources['other'], *sources['australia']]
    assert len({x['name'].lower() for x in all_files}) == len(all_files) == 373
    assert sum(x['size'] for x in all_files) == 192472542
    assert sources['hel']['sha256'] == study.HEL_SHA
    path = study.REPORT.parent / 'pnt_hel_background_v1.json'
    report = json.loads(path.read_bytes())
    result = report['results']
    for key in ('paired_days', 'paired', 'quiet', 'requested'):
        assert sum(result[p][key] for p in ('Q2_eval', 'Q3', 'Q4')) == result['evaluation'][key]
    assert result['evaluation']['quiet'] == 108437
    assert result['evaluation']['methods']['average']['quiet_alarms'] == 5332
    assert result['evaluation']['levels']['10000']['observed_days'] == ['2025-05-19']
    assert report['australia']['2025-05-19']['learmonth']['seconds'] == 36 * 30
    historical = report['historical']
    assert sum(x['overlap'] for x in historical['checks'].values()) == 33
    assert historical['matched']['dual']['high'] == 194
    for row in historical['checks'].values():
        tags = {t for r in row['secondaries'].values() for t, v in r.items() if v['label'] == 'high'}
        assert len(tags) == row['overlap']
