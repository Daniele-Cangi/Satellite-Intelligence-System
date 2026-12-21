"""Exploratory GPS SVN63 step diagnosis on four exposed NOAA CORS days."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import gzip
import json
from pathlib import Path

import numpy as np

from pnt.common_step import centered_change, classify, from_fixed_epochs, nav_context, step_report
from pnt.fixed_site import admit_codes
from pnt.model import broadcast_navigation, day_context, fit_clock, navigation_blocks
from positioning.navigation import parse_gps_record
from .pnt_texbat_clock_context import station_codes_and_position
from .pnt_texbat_noaa import digest


# UTC minutes from GPS SPS Performance Analysis 2023, Appendix A.6.
CASES = (
    (25, 16 * 3600 + 2 * 60, ('MKEA', 'HAL1', 'HNLC', 'ASPA', 'ZHN1')),
    (191, 9 * 3600 + 57 * 60, ('CRO1', 'PRMI', 'VITH', 'CHIN', 'ZSU4')),
)
# Both days of each pair. The original acquisition returned HTTP 404.
UNAVAILABLE = {'HAL1', 'HNLC', 'PRMI', 'VITH'}
SCREEN = dict(threshold_m=10., tolerance_m=5.)
ARCHIVE = 'https://noaa-cors-pds.s3.amazonaws.com/rinex/2023/'


def station_series(codes, position, nav, ctx, grid):
    """Fit each site separately. No remote mask, clock or tested-PRN selection."""
    raw, residuals, failures = defaultdict(dict), {}, {}
    for (tow, prn), code in codes.items():
        t = tow - int(ctx.sow_midnight)
        if grid.start - 90 <= t < grid.stop:
            raw[t][f'G{prn:02d}'] = code
    for t in range(max(0, grid.start - 30), grid.stop, 30):
        admitted, excluded, records = admit_codes(
            raw.get(t, {}), position, nav, t, ctx, code_transform=lambda x: x)
        if excluded:
            failures[t] = excluded
        if len(admitted) < 4:
            failures.setdefault(t, {})['fit'] = 'INSUFFICIENT_CODES'
            continue
        try:
            fit = fit_clock(admitted, position, records, t, ctx)
        except ValueError as exc:
            failures.setdefault(t, {})['fit'] = str(exc)
            continue
        residuals[t] = fit['satellite_residuals_m']
    return {t: centered_change(residuals, t) for t in grid}, raw, failures


def peers(series, site, t, sv):
    return {name: values[t][sv] for name, values in series.items()
            if site != name and sv in values[t]}


def summarize(series, raw, grid, origin, control=None):
    counts, flags = Counter(), []
    for site, epochs in series.items():
        for t in grid:
            scores = epochs[t]
            counts['station_epochs_with_scores'] += bool(scores)
            for sv, value in scores.items():
                remote = peers(series, site, t, sv)
                eligible = len(remote) >= 2
                counts['local_scores'] += 1
                counts['paired_scores'] += eligible
                target = sv == 'G01' and 0 <= t - origin < 120
                if target:
                    counts['onset_g01_scores'] += 1
                    counts['paired_onset_g01_scores'] += eligible
                status = classify(value, remote, **SCREEN)
                counts[status] += 1
                if status == 'BELOW_SCREEN':
                    continue
                row = dict(site=site, gpst_s=t, prn=sv, in_g01_window=target,
                           offset_from_utc_minute_s=t - origin, local_m=value,
                           local_flag_count=sum(abs(x) >= SCREEN['threshold_m'] for x in scores.values()),
                           recent_code_present=[sv in raw[site].get(t - k, {})
                                                for k in (90, 60, 30, 0)],
                           peers_m=remote, status=status,
                           raw_third_m=centered_change(raw[site], t, raw_third=True).get(sv))
                if control is not None:
                    shifted = peers(control, site, t, sv)
                    row.update(previous_day_peers_m=shifted,
                               asynchronous_status=classify(value, shifted, **SCREEN))
                flags.append(row)
    comparisons = {site: step_report(series, site, grid, **SCREEN)['counts']
                   for site in series}
    return dict(counts=dict(counts), flags=flags, rotating_local=comparisons)


def one_day(root, doy, origin, sites, control=None, *, full_day=False):
    midnight = datetime(2023, 1, 1) + timedelta(days=doy - 1)
    ctx = day_context(midnight.date())
    start = ((origin - 1800 + 29) // 30) * 30
    grid = range(0, 86400, 30) if full_day else range(start, start + 3600, 30)
    sources, positions, series, raw, failures = {}, {}, {}, {}, {}

    def read(rel, key):
        data = (root / Path(rel).name).read_bytes()
        sources[key] = dict(url=f'{ARCHIVE}{doy:03d}/{rel}', sha256=digest(data))
        return data

    nav_bytes = read(f'brdc{doy:03d}0.23n.gz', 'nav')
    nav, counts = broadcast_navigation(nav_bytes)
    sources['nav']['intake'] = counts
    for name in sites:
        rel = f'{name.lower()}/{name.lower()}{doy:03d}0.23d.gz'
        if name in UNAVAILABLE:
            sources[name] = dict(url=f'{ARCHIVE}{doy:03d}/{rel}', original_http_status=404)
            continue
        codes, xyz, counts = station_codes_and_position(
            read(rel, name), name, midnight=midnight, allow_default_clock=True)
        if not 6e6 < np.linalg.norm(xyz) < 7e6:
            raise ValueError('invalid station ECEF')
        if any(np.linalg.norm(xyz - other) < 1000 for other in positions.values()):
            raise ValueError('coincident or nearby station coordinates')
        positions[name] = xyz
        sources[name].update(antenna_ecef_m=xyz.tolist(), intake=counts)
        series[name], raw[name], failures[name] = station_series(codes, xyz, nav, ctx, grid)

    result = summarize(series, raw, grid, origin, control)
    # Post hoc context only. Do not recensor scores at a newly discovered outage.
    records = [parse_gps_record(block) for block in navigation_blocks(nav_bytes)]
    for row in result['flags']:
        t, sv = row['gpst_s'], row['prn']
        row['nav_context'] = [nav_context(records, nav, ctx, sv, tag) for tag in (t - 30, t)]
        row['raw_c1_change_m'] = {site: data[t][sv] - data[t - 30][sv]
                                  for site, data in raw.items()
                                  if sv in data.get(t, {}) and sv in data.get(t - 30, {})}
    return dict(day=midnight.date().isoformat(), origin_gpst_s=origin,
                first_gpst_s=grid.start, epochs=len(grid), requested_sites=list(sites),
                sources=sources, exclusions=failures, scores_m=series,
                **result)


def recorded_contrast():
    """Re-score retained, exposed C1C fits without touching the old report."""
    path = Path(__file__).parent / 'results' / 'pnt_jammertest_2025_coherent_v1.json.gz'
    data = path.read_bytes()
    report = json.loads(gzip.decompress(data))
    result = from_fixed_epochs(report['epochs'], **SCREEN)
    return dict(source=path.name, sha256=digest(data), **result)


def analyze(root, *, full_day=False):
    pairs = []
    for doy, utc, sites in CASES:
        origin = utc + 18
        control = one_day(root, doy - 1, origin, sites, full_day=full_day)
        event = one_day(root, doy, origin, sites, control['scores_m'], full_day=full_day)
        pairs.append(dict(previous_day=control, event=event))
    return dict(study='SVN63 C1 exploratory v1', screen=SCREEN, pairs=pairs,
                full_day_extension=full_day,
                jammertest_2025=recorded_contrast())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--full-day', action='store_true', help='post hoc full-day stress test')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('choose a new output file')
    report = analyze(args.inputs, full_day=args.full_day)
    payload = json.dumps(report, sort_keys=True, allow_nan=False).encode('ascii')
    with args.output.open('xb') as stream:
        stream.write(gzip.compress(payload, mtime=0))
    for pair in report['pairs']:
        for day in pair.values():
            print(day['day'], day['counts'])
            for flag in day['flags']:
                print(flag)
