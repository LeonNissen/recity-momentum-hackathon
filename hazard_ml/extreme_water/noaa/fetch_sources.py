"""Bounded public NOAA source receipts for station 9447130 (#i108)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

HERE = Path(__file__).resolve().parent
MD = 'https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/9447130/'
DATA = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?'
SOURCES = {
    'floodlevels_metric.json': MD + 'floodlevels.json?units=metric',
    'datums_metric.json': MD + 'datums.json?units=metric',
    'station_metadata.json': MD[:-1] + '.json?units=metric&expand=details,notices',
    'topten_msl_metric.json': 'https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/product.json?name=toptenwaterlevels&station=9447130&units=metric&datum=MSL',
    'extreme_metadata.json': 'https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/product.json?name=extremewaterlevels&station=9447130&units=metric',
}
for day in ('20221227', '20260104'):
    for product in ('hourly_height', 'water_level'):
        SOURCES[f'{product}_{day}_msl.json'] = DATA + '&'.join([
            f'product={product}', 'station=9447130', f'begin_date={day}', f'end_date={day}',
            'datum=MSL', 'units=metric', 'time_zone=gmt', 'format=json',
            'application=momentum_extreme_water_research',
        ])


def fetch(item):
    name, url = item
    request = urllib.request.Request(url, headers={'User-Agent': 'momentum-extreme-water-source-audit/1.0'})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError('Source receipt exceeds fixed 5 MB cap')
        parsed = json.loads(body)
        if 'error' in parsed:
            raise ValueError(f'{name}: {parsed["error"]}')
        (HERE / name).write_bytes(body)
        return {'file': name, 'url': url, 'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                'status': response.status, 'bytes': len(body),
                'sha256': hashlib.sha256(body).hexdigest(),
                'headers': {k: response.headers[k] for k in ('Date', 'Content-Type', 'Last-Modified', 'ETag') if k in response.headers}}


def main():
    if any((HERE / name).exists() for name in (*SOURCES, 'receipts.json')):
        raise FileExistsError('Frozen source receipts already exist; use a new source-audit folder for a new snapshot')
    with ThreadPoolExecutor(max_workers=3) as executor:
        receipts = list(executor.map(fetch, SOURCES.items()))
    (HERE / 'receipts.json').write_text(json.dumps(receipts, indent=2) + '\n')
    for item in receipts:
        print(item['file'], item['bytes'], item['sha256'])


if __name__ == '__main__':
    main()
