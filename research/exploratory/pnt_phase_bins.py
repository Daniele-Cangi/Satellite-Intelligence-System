"""Five-minute robust carrier variability from daily BEV files and separate GFZ labels."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.request import urlopen
import warnings

import hatanaka
import numpy as np

from .pnt_observation_pairing import reference_phase
from .pnt_solar_radio import BEV


SITES = ('KIR000SWE_R', 'SOD300FIN_R', 'KEV200FIN_R')
STARTS = (date(2024, 4, 16), date(2024, 9, 16))
ONSET_STARTS = (date(2023, 4, 1), date(2025, 10, 17))
TRAIN, TEST = 15, 20
BINS = 288
OUTPUT = Path(__file__).parent / 'results' / 'pnt_phase_bins_v2.json.gz'
ONSET_OUTPUT = OUTPUT.parent / 'pnt_onset_bins_v1.json.gz'


def sources(starts=STARTS):
    for start in starts:
        end = start + timedelta(days=TRAIN + TEST - 1)
        url = f'https://kp.gfz.de/app/json/?start={start}T00:00:00Z&end={end}T21:00:00Z&index=Kp'
        yield dict(site='GFZ', day=str(start), name=f'{start}.json', url=url)
        for i in range(TRAIN + TEST):
            day = start + timedelta(days=i)
            for site in SITES:
                name = f'{site}_{day:%Y%j}0000_01D_30S_MO.crx.gz'
                yield dict(site=site, day=str(day), name=name, url=f'{BEV}{day:%Y/%j}/{name}')


def acquire(task):
    root, source = task
    path = root / source['name']
    errors = []
    if not path.exists():
        for delay in (0, 3, 10):
            time.sleep(delay)
            try:
                with urlopen(source['url'], timeout=60) as response:
                    data = response.read()
                path.write_bytes(data)
                break
            except OSError as exc:
                errors.append(str(exc))
    return dict(source, errors=errors)


def variability(rows):
    # GPST 00:00:30..23:59:30 -> UTC 00:00:12..23:59:12.
    # No difference crosses a UTC bin, day boundary or missing observation.
    phase = np.full((BINS * 10, 32), np.nan)
    for (t, sv), (a, b) in rows.items():
        if t:
            phase[int(t // 30) - 1, int(sv[1:]) - 1] = 299792458 * (a / 1575420000 - b / 1227600000)
    delta = np.diff(phase.reshape(BINS, 10, 32), axis=1)
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', 'All-NaN slice encountered', RuntimeWarning)
        spread = np.nanmedian(abs(delta - np.nanmedian(delta, axis=1, keepdims=True)), axis=1)
        spread[np.isfinite(delta).sum(axis=1) < 7] = np.nan
        count = np.isfinite(spread).sum(axis=1)
        mm = 1000 * np.nanmedian(spread, axis=1)
    return dict(prns=count.tolist(), mm=[round(float(v), 4) if n >= 4 else None
                                         for n, v in zip(count, mm)])


def labels(raw, start):
    obj = json.loads(raw)
    stamps = [f'{start + timedelta(days=i)}T{h:02d}:00:00Z'
              for i in range(TRAIN + TEST) for h in range(0, 24, 3)]
    if (obj['datetime'] != stamps or obj['status'] != ['def'] * len(stamps)
            or len(obj['Kp']) != len(stamps) or not all(0 <= k <= 9 for k in obj['Kp'])):
        raise ValueError('incomplete or non-definitive Kp')
    return dict(kp=obj['Kp'], meta=obj['meta'])


def extract(task):
    root, source = task
    path = root / source['name']
    if not path.exists():
        return dict(source, status='UNAVAILABLE')
    raw = path.read_bytes()
    receipt = dict(source, size=len(raw), sha256=sha256(raw).hexdigest())
    day = date.fromisoformat(source['day'])
    try:
        if source['site'] == 'GFZ':
            values = labels(raw, day)
        else:
            text = hatanaka.decompress(raw, strict=True).decode('ascii')
            rows, counts = reference_phase(text, day, source['site'][:9])
            values = dict(counts=counts, **variability(rows))
    except (ValueError, KeyError, TypeError, OSError, hatanaka.HatanakaException) as exc:
        return dict(receipt, status='REJECTED', reason=str(exc))
    return dict(receipt, status='READ', **values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--onset', action='store_true', help='Use the 2023 and 2025 follow-up')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    files = list(sources(ONSET_STARTS if args.onset else STARTS))
    if args.download:
        with ThreadPoolExecutor(max_workers=3) as pool:
            files = list(pool.map(acquire, [(args.cache, f) for f in files]))
        (args.cache / 'attempts.json').write_text(json.dumps(files, indent=2))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        result = list(pool.map(extract, [(args.cache, f) for f in files]))
    payload = json.dumps(result, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(payload, mtime=0))
