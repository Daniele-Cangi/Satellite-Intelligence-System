"""Fetch the fixed NCLT sensor roster without decoding measurements."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.request import urlopen


DAYS = """2012-01-08 2012-01-15 2012-01-22 2012-02-02 2012-02-04 2012-02-05 2012-02-12 2012-02-18 2012-02-19
2012-03-17 2012-03-25 2012-03-31 2012-04-29 2012-05-11 2012-05-26 2012-06-15 2012-08-04 2012-08-20
2012-09-28 2012-10-28 2012-11-04 2012-11-16 2012-11-17 2012-12-01 2013-01-10 2013-02-23 2013-04-05""".split()
BASE = 'https://s3.us-east-2.amazonaws.com/nclt.perl.engin.umich.edu/sensor_data/'


def fetch(root, day, *, hokuyo=False):
    name = day + ('_hokuyo.tar.gz' if hokuyo else '_sen.tar.gz')
    base = BASE.replace('/sensor_data/', '/hokuyo_data/') if hokuyo else BASE
    path = root / name
    record = dict(day=day, url=base + name, errors=[])
    if not path.is_file():
        for delay in (0, 3, 10):
            time.sleep(delay)
            try:
                with urlopen(record['url'], timeout=120) as response:
                    data = response.read()
                    if len(data) != int(response.headers.get('Content-Length', len(data))):
                        raise OSError('incomplete archive')
            except OSError as exc:
                record['errors'].append(str(exc))
                continue
            path.write_bytes(data)
            break
    if path.is_file():
        data = path.read_bytes()
        record.update(size=len(data), sha256=sha256(data).hexdigest())
    receipt = day + ('.hokuyo.json' if hokuyo else '.json')
    (root / receipt).write_text(json.dumps(record, indent=2), encoding='utf8')
    return record


def download(root, *, hokuyo=False):
    root.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(lambda day: fetch(root, day, hokuyo=hokuyo), DAYS))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('--hokuyo', action='store_true')
    args = parser.parse_args()
    files = download(args.cache, hokuyo=args.hokuyo)
    print(len(files), sum(f.get('size', 0) for f in files), [f for f in files if f['errors']])
