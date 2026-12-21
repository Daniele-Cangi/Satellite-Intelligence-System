"""Local Jammertest node logs and separate temperature chamber data for P2."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
from statistics import median
import time
from urllib.request import urlopen

import numpy as np


OUTPUT = Path(__file__).parent / 'results' / 'pnt_local_timing_v1.json.gz'
CAMPAIGN = 'https://www.jammertest.no/content/files/2026/05/jammertest_2025_log_test_area_'
SIMULA = ('https://huggingface.co/datasets/SimulaMet/gnss-nmea-jammertest25/resolve/'
          '5d85e0416cb661c27dd931ea84f094a8dcb6b6f4/')
LAB = ('https://raw.githubusercontent.com/IRC-SPHERE/elsts2017-temperature-data/'
       '2dc0ddc069673ec922438198282136cdae778c1a/temperature_chamber_2017/')
HASHES = {
    'gps.csv': 'f9222c7265ad4ce67257c779efb14bfd19c6f49d958c48d955bdc36c54e5e612',
    'constellation.csv': 'bbcdc275f7ef610e00d93f9c688f68c3d81199164a208d9b89af4e8349781435',
    'log1.csv': '2650b3b38474d66d33a7cdf9f5945fc5cc17010b2c0adc8ceec38e6630b8a40a',
    'log2.csv': '9b6680dcd1540dd446d41bb27b42517b3026643b7d5691efb3152f3b57704775',
    'log3.csv': '783098c63b33d4f04e5a52bc00e8ce58ade5b9c4d23379c1fc45827114dbe37c',
}
FILES = {**{f'log{i}.csv': f'{CAMPAIGN}{i}.csv' for i in range(1, 4)},
         **{f'node{i}F.txt': f'{LAB}node{i}F.txt' for i in range(1, 4)},
         **{name: SIMULA + name for name in ('gps.csv', 'constellation.csv')}}


def acquire(root, download, files=FILES):
    receipts = {}
    for name, url in files.items():
        path = root / name
        errors = []
        if download and not path.exists():
            for delay in (0, 3, 10):
                time.sleep(delay)
                try:
                    with urlopen(url, timeout=90) as response:
                        data = response.read()
                    path.write_bytes(data)
                    break
                except OSError as exc:
                    errors.append(str(exc))
        if not path.is_file():
            raise FileNotFoundError(name, errors)
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if name in HASHES and digest != HASHES[name]:
            raise ValueError(f'changed source {name}')
        receipts[name] = dict(url=url, size=len(data), sha256=digest, errors=errors)
    return receipts


def utc(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def schedule(root):
    events = []
    for area in range(1, 4):
        with (root / f'log{area}.csv').open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream, delimiter=';'):
                start, end = utc(row['started']), utc(row['ended'])
                if end <= start or int(row['siteid']) != area:
                    raise ValueError('invalid official interval')
                if area != 1:
                    continue
                long = end - start >= timedelta(hours=2)
                daytime = (start.date().isoformat() in ('2025-09-17', '2025-09-18')
                           and start.hour >= 9 and end <= start.replace(hour=16, minute=0,
                                                                    second=0, microsecond=0)
                           and end - start >= timedelta(minutes=15))
                if long or daytime:
                    events.append(dict(id=row['testname'], start=row['started'], end=row['ended'],
                                       cohort='long' if long else 'day'))
    return events


def finite(s):
    try:
        x = float(s)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def minute_summary(seconds):
    counts = Counter()
    positions, sats, strengths = [], [], []
    for s in seconds.values():
        if s['gps']:
            counts['gps'] += 1
            q = s['quality']
            if q == {'lost'}:
                counts['lost'] += 1
            elif q == {'fix'}:
                counts['fix'] += 1
                if s['xy']:
                    positions.append(tuple(map(median, zip(*s['xy']))))
            else:
                counts['unknown'] += 1
        if s['snr']:
            sats.append(len(s['snr']))
            strengths.append(median(max(x) for x in s['snr'].values()))
    return dict(counts=dict(counts), gsv=len(sats), satellites=median(sats) if sats else None,
                strength=median(strengths) if strengths else None,
                center=tuple(map(median, zip(*positions))) if len(positions) >= 30 else None)


def telemetry(root, windows):
    # Keep one sample per host second, independently of repeated sentences.
    rows = defaultdict(lambda: defaultdict(lambda: dict(gps=False, quality=set(), xy=[],
                                                         snr=defaultdict(list))))
    inventory, devices = {}, set()
    for name in ('gps.csv', 'constellation.csv'):
        stats = Counter()
        with (root / name).open(encoding='utf-8-sig', newline='') as stream:
            for r in csv.DictReader(stream):
                stats['total'] += 1
                if not (r['node_id'] and r['module_id']):
                    stats['missing_identity'] += 1
                    continue
                device = (r['node_id'], r['module_id'])
                devices.add(device)
                try:
                    second = math.floor(utc(r['ts']).timestamp())
                except (TypeError, ValueError):
                    stats['bad_host_time'] += 1
                    continue
                minute, slot = divmod(second, 60)
                if minute not in windows:
                    stats['outside'] += 1
                    continue
                stats['selected'] += 1
                s = rows[device, minute][slot]
                if name == 'gps.csv':
                    s['gps'] = True
                    q = finite(r['fix_type'])
                    good = q in (1, 2, 3, 4, 5)
                    s['quality'].add('fix' if good else 'lost' if q == 0 else 'unknown')
                    lat, lon = finite(r['latitude']), finite(r['longitude'])
                    if (good and lat is not None and lon is not None and abs(lat) <= 90
                            and abs(lon) <= 180 and (lat or lon)):
                        s['xy'].append((lat, lon))
                elif r['system'] == 'GP' and r['prn']:
                    strength = finite(r['snr'])
                    if strength is not None and 0 < strength <= 100:
                        s['snr'][r['prn']].append(strength)
        inventory[name] = dict(stats)
    return inventory, sorted(devices), {k: minute_summary(v) for k, v in rows.items()}


def windows_for(event):
    a = utc(event['start']).timestamp() / 60
    b = utc(event['end']).timestamp() / 60
    return dict(before=range(math.floor(a) - 30, math.floor(a)),
                during=range(math.ceil(a), math.floor(b)),
                after=range(math.ceil(b), math.ceil(b) + 30))


def distance(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = (math.sin((lat2 - lat1) / 2)**2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2)**2)
    return round(12742000 * math.asin(math.sqrt(min(1., h))), 2)


def event_series(event, device, rows):
    windows = windows_for(event)
    before = [rows.get((device, m), {}).get('center') for m in windows['before']]
    xy = [p for p in before if p is not None]
    origin = tuple(map(median, zip(*xy))) if len(xy) >= 10 else None
    result = dict(device=device, reference_minutes=len(xy))
    for phase, minutes in windows.items():
        result[phase] = []
        for m in minutes:
            item = rows.get((device, m), {}).copy()
            center = item.pop('center', None)
            item['shift_m'] = distance(center, origin) if center and origin else None
            result[phase].append(item)
    return result


ASN = re.compile(r'asn-([a-fA-F0-9]+)\.([a-fA-F0-9]+)')
ERROR = re.compile(r', edr -?\d+ \((-?\d+)\)$')
TEMP = re.compile(r'T_hdc\s*=\s*([-+\d.]+)\s*C')


def chamber(lines):
    """Estimate slopes of logged error in disjoint 1000-slot intervals."""
    anchor = None
    latest = None
    previous = None
    blocked, bins = set(), defaultdict(dict)
    counts = Counter()
    drift = []
    for line in lines:
        if t := TEMP.search(line):
            latest = (previous, finite(t[1]))
            counts['temperature'] += 1
        if not (match := ASN.search(line)):
            continue
        slot = (int(match[1], 16) << 32) + int(match[2], 16)
        if anchor is None:
            anchor = slot
        if previous is not None and slot < previous:
            counts['backward'] += 1
            latest = None
        previous = slot
        index = (slot - anchor) // 1000
        if ' drift ' in line or ', dr ' in line:
            blocked.add(index)
            if m := re.search(r' drift (-?\d+)$', line):
                drift.append([slot, int(m[1]) / 1024])
        if m := ERROR.search(line):
            counts['errors'] += 1
            if (latest and latest[0] is not None and latest[1] is not None
                    and 0 <= slot - latest[0] <= 300):
                if slot in bins[index]:
                    blocked.add(index)
                bins[index][slot] = (int(m[1]) / 1024, latest[1])
    if anchor is None or previous < anchor or counts['backward']:
        return dict(status='BAD_CLOCK', counts=dict(counts))
    out = []
    requested = (previous - anchor) // 1000 + 1
    for i in range(requested):
        items = bins.get(i, {})
        if i in blocked or len(items) < 30 or max(items) - min(items) < 800:
            continue
        x = np.asarray(list(items), float)
        x -= x.mean()
        y, temperatures = zip(*items.values())
        rate = 1000 * (x @ (np.array(y) - np.mean(y))) / (x @ x)
        out.append([i, median(temperatures), round(float(rate), 6)])
    return dict(status='READ', counts=dict(counts), bins=out, requested=requested,
                blocked=len(blocked), estimates=drift, first_asn=anchor, last_asn=previous)


def collect(root, download):
    receipts = acquire(root, download)
    events = schedule(root)
    minutes = {m for e in events for part in windows_for(e).values() for m in part}
    inventory, devices, rows = telemetry(root, minutes)
    for e in events:
        e['series'] = [event_series(e, d, rows) for d in devices]
    lab = {}
    for i in (1, 2, 3):
        name = f'node{i}F.txt'
        with (root / name).open(encoding='utf-8') as stream:
            lab[name] = chamber(stream)
    return dict(receipts=receipts, inventory=inventory, events=events, lab=lab)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--download', action='store_true')
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    obj = collect(args.root, args.download)
    raw = json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0))
