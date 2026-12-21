"""Separate relative-time control using the LC-HERC2 external-clock experiment."""

import argparse
from datetime import date, timedelta
import gzip
from hashlib import sha256
from http.client import HTTPException
import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from urllib.request import Request, urlopen
import zlib

import numpy as np


URL = 'https://zenodo.org/records/19237676/files/LC-HERC2_low-cost_RINEX.zip'
# Stored nested ZIP members from the two central directories. Absolute header
# offsets, compressed RINEX sizes and CRC-32. No extraction to archive paths.
MEMBERS = [
    ('UPT10220.crx.gz', 33562287, 47564453, 964941238),
    ('UPT10550.crx.gz', 1636672631, 49314794, 3718669342),
    ('UPT10880.crx.gz', 3249901245, 47879835, 1217408942),
    ('UPT20220.crx.gz', 3348161397, 51834667, 2508877847),
    ('UPT20550.crx.gz', 5063351848, 52743897, 1897035839),
    ('UPT20880.crx.gz', 6757742597, 51775145, 3400487462),
]
OUTPUT = Path(__file__).parent / 'results' / 'pnt_rubidium_v1.json.gz'
FORWARD = OUTPUT.parent / 'pnt_rubidium_forward_v1.json.gz'
LATE = OUTPUT.parent / 'pnt_rubidium_late_v1.json.gz'


def download(root):
    root.mkdir(exist_ok=True, parents=True)
    records = []
    for name, pos, size, crc in MEMBERS:
        result = dict(name=name, errors=[])
        end = pos+45+size-1
        for _ in range(3):
            try:
                request = Request(URL, headers={'Range': f'bytes={pos}-{end}',
                                                'User-Agent': 'Satellite-RF-Observatory PNT research'})
                with urlopen(request, timeout=120) as response:
                    if (response.status != 206 or response.headers.get('Content-Range')
                            != f'bytes {pos}-{end}/6809524695'):
                        raise OSError('range unavailable')
                    buf = response.read(size+46)
                if (buf[:4] != b'PK\x03\x04' or buf[30:45] != name.encode()
                        or struct.unpack_from('<HH', buf, 26) != (15, 0)
                        or len(buf) != size+45 or zlib.crc32(buf[45:]) != crc):
                    raise OSError('invalid member')
                raw = buf[45:]
                result['sha256'] = sha256(raw).hexdigest()
                (root / name).write_bytes(raw)
                break
            except (OSError, HTTPException) as exc:
                result['errors'].append(str(exc))
        records.append(result)
        print(result, flush=True)
    (root / 'receipts.json').write_text(json.dumps(records, indent=2), encoding='utf8')


def parse(stream, name, codes=None, *, hours=(0, 1)):
    """Selected GPS hours only. Retain L1C phase on GPS/Galileo, no gap filling."""
    expected = date(2026, 1, 1) + timedelta(days=int(name[4:7])-1)
    systems, xyz, station = set(), None, None
    clock_flag = None
    for line in stream:
        if b'MARKER NAME' in line:
            station = line[:60].strip().decode()
        if b'APPROX POSITION XYZ' in line:
            xyz = list(map(float, line[:60].split()))
        if b'RCV CLOCK OFFS APPL' in line:
            clock_flag = int(line[:6])
        if (b'SYS / # / OBS TYPES' in line and line[0:1] in (b'G', b'E')
                and line[:60].split()[2:4] == [b'C1C', b'L1C']):
            systems.add(line[0:1])
        if b'END OF HEADER' in line:
            break
    if len(systems) != 2 or station != name[:4] or xyz is None:
        raise ValueError('unsupported station or phase layout')
    epochs = {}
    offsets = skipped = 0
    for line in stream:
        tokens = line.split()
        if not tokens or tokens[0] != b'>' or date(*map(int, tokens[1:4])) != expected:
            raise ValueError('unexpected epoch')
        hour = int(tokens[4])
        if hour >= hours[1]:
            break
        if hour < hours[0]:
            for _ in range(int(tokens[8])):
                next(stream)
            continue
        t = 60*int(tokens[5])+float(tokens[6])
        if t != int(t) or not 0 <= t < 3600:
            raise ValueError('non-grid epoch')
        t += 3600*hour
        if int(t) in epochs:
            raise ValueError('duplicate or non-grid epoch')
        offsets += int(len(tokens) > 9)
        flag = int(tokens[7])
        if flag not in (0, 1):
            raise ValueError('unexpected event')
        phase = {}
        code = {}
        for _ in range(int(tokens[8])):
            sat = next(stream)
            if sat[:1] not in systems:
                continue
            if (flag or not sat[19:33].strip() or sat[33:34] not in (b' ', b'0')):
                skipped += 1
                continue
            cycles = float(sat[19:33])
            if np.isfinite(cycles) and cycles != 0:
                phase[sat[:3]] = cycles
                if codes is not None and sat[3:17].strip():
                    meters = float(sat[3:17])
                    if np.isfinite(meters) and meters > 0:
                        code[sat[:3]] = meters
        epochs[int(t)] = phase
        if codes is not None:
            codes[int(t)] = code
    return dict(xyz=xyz, clock_flag=clock_flag, epochs=len(epochs),
                offsets=offsets, excluded=skipped), epochs


def decode(raw, name, codes=None, *, hours=(0, 1)):
    import hatanaka
    import shutil
    import sys

    program = 'crx2rnx.exe' if sys.platform == 'win32' else 'crx2rnx'
    binary = Path(hatanaka.__file__).parent / 'bin' / program
    with tempfile.TemporaryFile(dir='.') as source:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as zipped:
            shutil.copyfileobj(zipped, source)
        source.seek(0)
        with subprocess.Popen([str(binary)], stdin=source, stdout=subprocess.PIPE) as proc:
            try:
                result = parse(proc.stdout, name, codes, hours=hours)
                while proc.stdout.read(1024**2):
                    pass
            finally:
                proc.stdout.close()
            if proc.wait() != 0:
                raise ValueError('invalid compact RINEX')
    return result


def compare(first, second, *, hours=(0, 1)):
    """Median common-view phase increment and second difference in ns."""
    rows = []
    for t in range(hours[0]*3600+1, hours[1]*3600-1):
        series = [r.get(j, {}) for r in (first, second) for j in (t-1, t, t+1)]
        shared = set.intersection(*(set(e) for e in series))
        row = []
        for system in (b'G', b'E'):
            sats = sorted(k for k in shared if k.startswith(system))
            if len(sats) < 4:
                row.append([len(sats), None, None])
                continue
            p = np.array([[e[k] for k in sats] for e in series])
            diff = (p[3:] - p[:3]) / 1.57542
            velocity = np.diff(diff, axis=0)
            row.append([len(sats), round(float(np.median(velocity[0])), 6),
                        round(float(np.median(velocity[1]-velocity[0])), 6)])
        rows.append(row)
    return rows


def individual(phase, code, t, system):
    """Post hoc attribution check. One-second station increments in ns equivalent."""
    series = [r.get(epoch, {}) for r in (phase, code) for epoch in (t-1, t)]
    sats = sorted(k for k in set.intersection(*(set(e) for e in series)) if k.startswith(system))
    if len(sats) < 4:
        return [len(sats), None, None]
    a, b, c, d = np.array([[e[k] for k in sats] for e in series])
    return [len(sats), round(float(np.median(b-a)/1.57542), 3),
            round(float(np.median(d-c)/.299792458), 3)]


def events(rows, series, codes, *, hours=(0, 1)):
    result = []
    for t, pair in enumerate(rows, hours[0]*3600+1):
        if any(value is not None and abs(value) > 500000 for _, value, _ in pair):
            result.append(dict(second=t, estimates=[
                [individual(phase, code, t, system) for system in (b'G', b'E')]
                for phase, code in zip(series, codes, strict=True)]))
    return result


def build(root, *, hours=(0, 1)):
    records = json.loads((root / 'receipts.json').read_bytes())
    if [r['name'] for r in records] != [m[0] for m in MEMBERS]:
        raise ValueError('unexpected day roster')
    output = []
    for first, second in zip(records[:3], records[3:], strict=True):
        series, codes = [], [{}, {}]
        for receipt, code in zip((first, second), codes, strict=True):
            if 'sha256' not in receipt:
                receipt['status'] = 'unavailable'
                series.append({})
                continue
            name = receipt['name']
            raw = (root / name).read_bytes()
            if sha256(raw).hexdigest() != receipt['sha256']:
                raise ValueError('member changed')
            try:
                meta, data = decode(raw, name, code, hours=hours)
                receipt.update(meta, status='read')
            except (ValueError, EOFError, gzip.BadGzipFile, StopIteration) as exc:
                receipt.update(status='rejected', reason=str(exc))
                data = {}
            print(receipt, flush=True)
            series.append(data)
        rows = compare(*series, hours=hours)
        output.append(dict(sites=[first, second], rows=rows,
                           events=events(rows, series, codes, hours=hours)))
    return output


def stats(x):
    return dict(n=len(x), median=float(np.median(x)), p95_abs=float(np.percentile(abs(x), 95)),
                max_abs=float(max(abs(x)))) if len(x) else dict(n=0)


def study(records):
    output = {}
    for i, record in enumerate(records):
        a, b = record['sites']
        if (a['name'], b['name']) != (MEMBERS[i][0], MEMBERS[i+3][0]):
            raise ValueError('date mismatch')
        values = np.asarray(record['rows'], float)
        if values.shape != (3598, 2, 3):
            raise ValueError('unexpected time grid')
        common = np.isfinite(values).all(axis=(1, 2))
        both = values[common]
        day = {}
        for j, key in [(1, 'increment_ns'), (2, 'second_difference_ns')]:
            gps, gal = both[:, :, j].T
            day[key] = dict(gps=stats(gps), galileo=stats(gal), difference=stats(gps-gal))
        if a['status'] == b['status'] == 'read':
            day['baseline_m'] = float(np.linalg.norm(np.subtract(a['xyz'], b['xyz'])))
        output[a['name'][4:7]] = day
    if len(output) != 3:
        raise ValueError('incomplete days')
    return output


def confirm(event, pair):
    if not all(v is not None and v < -500000 for _, v, _ in pair):
        return False
    ext, internal = event['estimates']
    return (len(ext) == len(internal) == 2
            and all(n >= 4 and abs(p) < 500000 and abs(c) < 500000 for n, p, c in ext)
            and all(n >= 4 and p < -500000 and c < -500000 for n, p, c in internal))


def schedule(seed, later, *, start=3601, stop=10799):
    """Fixed cycle from hour one, then one-to-one matching without updates."""
    if len(seed) != 2 or not 1 <= seed[0] < seed[1] < 3599:
        raise ValueError('two ordered seed events required')
    forecasts = {}
    unmatched = sorted(later)
    period = seed[1]-seed[0]
    for target in range(seed[1]+period, stop, period):
        if target < start:
            continue
        near = [t for t in unmatched if abs(t-target) <= 30]
        forecasts[str(target)] = None
        if near:
            match = min(near, key=lambda t: abs(t-target))
            forecasts[str(target)] = match-target
            unmatched.remove(match)
    return dict(period_s=period, errors_s=forecasts, unmatched=unmatched)


def forward_study():
    first, later = [json.loads(gzip.decompress(p.read_bytes())) for p in (OUTPUT, FORWARD)]
    output = {}
    for previous, record in zip(first, later, strict=True):
        if (len(record['rows']) != 7198 or
                [s['sha256'] for s in previous['sites']] != [s['sha256'] for s in record['sites']]):
            raise ValueError('incompatible forward data')
        initial = [e['second'] for e in previous['events']]
        candidates = [e['second'] for e in record['events']]
        observed = [e['second'] for e in record['events']
                    if confirm(e, record['rows'][e['second']-3601])]
        supported = np.isfinite(np.array(record['rows'], float)).all(axis=(1, 2))
        key = previous['sites'][0]['name'][4:7]
        output[key] = dict(seed=initial, supported=int(supported.sum()), candidates=candidates,
                           confirmed=observed, **schedule(initial, observed))
    return output


def rolling(seed, observed):
    """Issue a single new forecast on each event, even after a miss."""
    a, b = seed
    errors, missed = [], []
    for actual in [*observed, None]:
        target = 2*b-a
        ok = 10801 <= target <= 86398
        if ok:
            errors.append(None if actual is None else actual-target)
        if actual is not None:
            if not ok or abs(actual-target) > 30:
                missed.append(actual)
            a, b = b, actual
    return dict(forecasts=len(errors), unmatched=missed,
                hits=sum(v is not None and abs(v) <= 30 for v in errors),
                signed_errors_s=errors)


def late_study():
    prior = forward_study()
    result = {}
    early, late = [json.loads(gzip.decompress(p.read_bytes())) for p in (OUTPUT, LATE)]
    for initial, record in zip(early, late, strict=True):
        day = initial['sites'][0]['name'][4:7]
        if (len(record['rows']) != 75598 or
                [s['sha256'] for s in initial['sites']] != [s['sha256'] for s in record['sites']]):
            raise ValueError('incompatible late data')
        observed = [e['second'] for e in record['events']
                    if confirm(e, record['rows'][e['second']-10801])]
        fixed = schedule(prior[day]['seed'], observed, start=10801, stop=86399)
        valid = np.isfinite(np.array(record['rows'], float)).all(axis=(1, 2))
        result[day] = dict(supported=int(valid.sum()), candidates=len(record['events']),
                           confirmed=observed, fixed=fixed,
                           rolling=rolling(prior[day]['confirmed'][-2:], observed))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', type=Path)
    parser.add_argument('--rebuild', type=Path)
    parser.add_argument('--output', type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--forward', action='store_true', help='Use hours two and three')
    selection.add_argument('--late', action='store_true', help='Use remaining 21 hours')
    args = parser.parse_args()
    if args.download:
        download(args.download)
    elif args.rebuild:
        if not args.output:
            parser.error('specify --output for a rebuild')
        hours = (3, 24) if args.late else (1, 3) if args.forward else (0, 1)
        encoded = json.dumps(build(args.rebuild, hours=hours),
                             sort_keys=True, allow_nan=False).encode()
        args.output.write_bytes(gzip.compress(encoded, mtime=0))
    elif args.late:
        print(json.dumps(late_study(), indent=2, allow_nan=False))
    elif args.forward:
        print(json.dumps(forward_study(), indent=2, allow_nan=False))
    else:
        print(json.dumps(study(json.loads(gzip.decompress(OUTPUT.read_bytes()))),
                         indent=2, allow_nan=False))
