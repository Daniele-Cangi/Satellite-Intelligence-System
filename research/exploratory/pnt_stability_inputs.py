"""Acquire scores for the exploratory 2025 P2 alarm stability replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path

import hatanaka
import numpy as np

from .pnt_hel_background import DATES, GRID, INVENTORY, labels, receivers, verified
from .pnt_observation_pairing import reference_s1c
from .pnt_solar_radio import BEV, fades


SITES = ('BOR100POL_R', 'WARN00DEU_R', 'ONSA00SWE_R')
DAYS = tuple(i for i in range(1, 366) if i % 7 in (1, 4))
ROOT = Path(__file__).parent
OUTPUT = ROOT / 'results' / 'pnt_stability_scores_v1.json.gz'


def filename(site, doy):
    return f'{site}_2025{doy:03}0000_01D_30S_MO.crx.gz'


def read_site(item):
    root, site, doy = item
    name = filename(site, doy)
    result = dict(site=site, doy=doy, url=f'{BEV}2025/{doy:03}/{name}')
    path = root / name
    if not path.is_file():
        return dict(result, status='UNAVAILABLE')
    data = path.read_bytes()
    result.update(size=len(data), sha256=sha256(data).hexdigest())
    try:
        text = hatanaka.decompress(data, strict=True).decode('ascii')
        values, counts = reference_s1c(text, DATES[doy - 1].date(), site[:9])
    except ValueError as exc:
        return dict(result, status='REJECTED', reason=str(exc))
    scores, support = fades(values, GRID, 0)
    return dict(result, status='READ', counts=counts, paired_prns=[support[t] for t in GRID],
                scores=[scores.get(t) for t in GRID])


def collect(hel, epn, workers):
    sources = json.loads(INVENTORY.read_bytes())
    values, days = receivers(verified(hel, sources['hel']))
    quiet, _ = labels(hel, sources['san_vito'])
    with ProcessPoolExecutor(max_workers=workers) as pool:
        files = list(pool.map(read_site, [(epn, s, d) for d in DAYS for s in SITES]))
    return dict(hel_days=days, hel=np.where(np.isfinite(values), values, None).tolist(),
                quiet=quiet.tolist(), epn=files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('hel', type=Path)
    parser.add_argument('epn', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    result = collect(args.hel, args.epn, args.workers)
    payload = json.dumps(result, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(payload, mtime=0))
