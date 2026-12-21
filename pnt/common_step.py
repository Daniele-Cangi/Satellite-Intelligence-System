"""Cross-site corroboration of abrupt satellite-specific code changes.

Inputs are simultaneous station observations keyed by GPST second of day.
Never interpret absent support as a negative observation.
"""

from collections import Counter
from itertools import combinations
from math import isfinite
from statistics import median

from .model import nearest_record


def centered_change(series, t, *, raw_third=False):
    """Causal 30 s difference with a leave-one-PRN-out receiver control.

    Feed satellite residuals for first differences, unmodelled codes for
    the independent-of-NAV third difference. Never bridge missing samples.
    """
    coefficients = (1, -3, 3, -1) if raw_third else (1, -1)
    epochs = [series.get(t - 30 * i, {}) for i in range(len(coefficients))]
    common = set.intersection(*(set(epoch) for epoch in epochs))
    if len(common) < 4:
        return {}
    changes = {sv: sum(c * epoch[sv] for c, epoch in zip(coefficients, epochs))
               for sv in sorted(common)}
    if not all(map(isfinite, changes.values())):
        raise ValueError('nonfinite satellite change')
    scores = {sv: value - median(v for other, v in changes.items() if other != sv)
              for sv, value in changes.items()}
    if not all(map(isfinite, scores.values())):
        raise ValueError('nonfinite centered change')
    return scores


def classify(local_m, peer_values_m, *, threshold_m, tolerance_m):
    """Peers exclude the local receiver. Values must be for the same PRN and tag.

    Site identity, physical separation and alignment belong to input qualification.
    The local result never depends on which peers supplied data.
    """
    if not (isfinite(threshold_m) and isfinite(tolerance_m)
            and 0 <= tolerance_m < threshold_m):
        raise ValueError('invalid step screen')
    if not all(map(isfinite, [local_m, *peer_values_m.values()])):
        raise ValueError('invalid step measurement')
    if abs(local_m) < threshold_m:
        return 'BELOW_SCREEN'
    if len(peer_values_m) < 2:
        return 'INSUFFICIENT_PEERS'
    agreeing = sum(abs(v) >= threshold_m and abs(v - local_m) <= tolerance_m
                   for v in peer_values_m.values())
    if agreeing >= 2:
        return 'SHARED_STEP'
    if all(abs(v) < threshold_m for v in peer_values_m.values()):
        return 'UNSHARED_AT_SCREEN'
    return 'DISAGREEMENT'


def step_report(series, local, grid, *, threshold_m, tolerance_m):
    """Compare local, remote-only and joint evidence without changing support.

    series maps site -> tag -> PRN -> centered change (metres). Remote-only
    counts include satellites missing locally. A shared step is a spatial
    observation, never an attribution. Retain every crossing and all gaps.
    """
    screen = dict(threshold_m=threshold_m, tolerance_m=tolerance_m)
    classify(0., {}, **screen)  # validate even when there are no scores
    if local not in series or len(series) < 3:
        raise ValueError('expected local and at least two reference series')
    counts = Counter(epochs=0, epochs_with_local_scores=0, local_scores=0,
                     paired_scores=0, network_scores=0, network_agreements=0)
    records = []
    for t in grid:
        here = series[local].get(t, {})
        others = {name: data.get(t, {}) for name, data in series.items() if name != local}
        counts['epochs'] += 1
        counts['epochs_with_local_scores'] += bool(here)
        details = []
        for sv in sorted(set(here).union(*others.values())):
            remote = {name: scores[sv] for name, scores in others.items() if sv in scores}
            if not all(map(isfinite, remote.values())):
                raise ValueError('invalid peer measurement')
            remote_flags = [x for x in remote.values() if abs(x) >= threshold_m]
            agreement = any(abs(x - y) <= tolerance_m
                            for x, y in combinations(remote_flags, 2))
            counts['network_scores'] += len(remote) >= 2
            counts['network_agreements'] += agreement
            status = 'NO_LOCAL_SCORE'
            if sv in here:
                counts['local_scores'] += 1
                counts['paired_scores'] += len(remote) >= 2
                status = classify(here[sv], remote, **screen)
                counts[status] += 1
            if remote_flags or status not in ('NO_LOCAL_SCORE', 'BELOW_SCREEN'):
                details.append(dict(prn=sv, local_m=here.get(sv), peers_m=remote,
                                    network_agreement=agreement, status=status))
        records.append(dict(gpst_s=t, local_prns=sorted(here),
                            peer_prns={k: sorted(v) for k, v in others.items()},
                            crossings=details))
    return dict(screen=screen, counts=dict(counts), epochs=records,
                scope='Exploratory 30 s satellite steps only. No timing, cause or RF verdict.')


def from_fixed_epochs(epochs, *, threshold_m, tolerance_m):
    """Use standalone fits, never a satellite set filtered by the local receiver."""
    series, grid = {}, []
    for epoch in epochs:
        t = epoch['gpst_s']
        if (type(t) is not int or not 0 <= t < 86400 or t % 30
                or (grid and t != grid[-1] + 30)
                or any(tag != t for tag in epoch.get('receiver_measurement_gpst_s', {}).values())):
            raise ValueError('expected consecutive synchronized grid epochs')
        grid.append(t)
        for name, fit in epoch['standalone_receiver_fits'].items():
            residuals = series.setdefault(name, {})
            if fit['status'] == 'EVALUATED':
                residuals[t] = fit['satellite_residuals_m']
    scores = {name: {t: centered_change(data, t) for t in grid}
              for name, data in series.items()}
    return step_report(scores, 'local', grid, threshold_m=threshold_m, tolerance_m=tolerance_m)


def nav_context(records, nav, ctx, sv, t):
    """Audit the offline fit against recorded transmission tags, including unhealthy issues."""
    def tx(record):
        # RINEX transmission tag is relative to the week of toe.
        return ((record.gps_week - ctx.gps_week) * 604800
                + record.transmission_sow - ctx.sow_midnight)

    def issue(record):
        return dict(iode=record.iode, sv_health=record.sv_health,
                    toc_gpst_s=(record.toc_gps - ctx.day).total_seconds(),
                    tx_gpst_s=tx(record))

    current = [r for r in records if r.satellite == sv and tx(r) <= t]
    last = max(map(tx, current), default=None)
    return dict(model=issue(nearest_record(nav, sv, t, ctx)),
                latest_composite=[issue(r) for r in current if tx(r) == last])


def annotate_navigation(steps, history, nav, ctx):
    """Expose conflicts at both samples. Never change an observed crossing."""
    for epoch in steps['epochs']:
        t = epoch['gpst_s']
        for row in epoch['crossings']:
            endpoints = [nav_context(history, nav, ctx, row['prn'], tag)
                         for tag in (t - 30, t)]
            row['nav_context'] = endpoints
            warnings = set()
            for tag, endpoint in zip((t - 30, t), endpoints):
                if endpoint['model']['tx_gpst_s'] > tag:
                    warnings.add('MODEL_TRANSMISSION_AFTER_TAG')
                latest = endpoint['latest_composite']
                if not latest:
                    warnings.add('NO_PRIOR_RECORDED_TRANSMISSION')
                if any(record['sv_health'] != 0 for record in latest):
                    warnings.add('NONZERO_HEALTH_IN_LATEST_RECORD')
                if any(record != endpoint['model'] for record in latest):
                    warnings.add('MODEL_DIFFERS_FROM_LATEST_RECORD')
            row['nav_warnings'] = sorted(warnings)
