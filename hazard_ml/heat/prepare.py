"""Freeze Seattle spatial heat-map emulation data; labels are a published model."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import urllib.parse
import urllib.request

SERVICE = 'https://services.arcgis.com/Ej0PsM5Aw677QF1W/arcgis/rest/services/blocks20_attributes/FeatureServer/0'
ITEM = 'https://www.arcgis.com/sharing/rest/content/items/b2dd37dac0564f3cb9f8b9579e95730f?f=json'
TERMS = 'https://kingcounty.gov/en/dept/kcit/data-information-services/gis-center/about/terms-conditions-copyrights'
SOURCE = 'https://cd10-prod.kingcounty.gov/en/dept/dnrp/nature-recreation/environment-ecology-conservation/climate-change/climate-action/climate-preparedness/heat-tool'
FIELDS = 'OBJECTID,GEO_ID_BLK,pm_MEDIAN,tree_pct,imp_pct,waterdist_MEAN,CITYNAME,heat_mapping_pct'
FEATURES = ['tree_cover_fraction', 'impervious_cover_fraction', 'log1p_source_distance_to_water']


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def spatial_group(lon, lat):
    # Local equirectangular approximation, used only for separation, not area counts.
    x = (lon + 122.45) * 111320 * math.cos(math.radians(47.6))
    y = (lat - 47.45) * 111320
    edge = min(x % 2500, 2500 - x % 2500, y % 2500, 2500 - y % 2500)
    group = f'{math.floor(x / 2500)},{math.floor(y / 2500)}'
    bucket = int(hashlib.sha256(('seattle-heat-v1:' + group).encode()).hexdigest()[:8], 16) % 10
    split = 'test' if bucket < 2 else 'val' if bucket < 4 else 'train'
    return group, split, edge >= 300


def get(url, path):
    data = urllib.request.urlopen(url, timeout=60).read()
    path.write_bytes(data)
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output
    if (root / 'manifest.json').exists():
        raise ValueError('Refusing to replace frozen data')
    root.mkdir(parents=True, exist_ok=True)
    sources = []
    for name, url in [('item.json', ITEM), ('service.json', SERVICE + '?f=json')]:
        get(url, root / name)
        sources.append({'file': name, 'url': url, 'sha256': digest(root / name)})
    rows, rejected, offset = [], {}, 0
    while True:
        params = {'f': 'json', 'where': "CITYNAME = 'Seattle' AND heat_mapping = 1",
                  'outFields': FIELDS, 'returnGeometry': 'false', 'returnCentroid': 'true',
                  'outSR': '4326', 'resultRecordCount': 2000, 'resultOffset': offset,
                  'orderByFields': 'OBJECTID'}
        url = SERVICE + '/query?' + urllib.parse.urlencode(params)
        filename = f'page_{offset:05d}.json'
        page = get(url, root / filename)
        if 'error' in page:
            raise ValueError(page['error'])
        sources.append({'file': filename, 'url': url, 'sha256': digest(root / filename)})
        for feature in page['features']:
            a = feature['attributes']
            c = feature.get('centroid', {})
            required = ['pm_MEDIAN', 'tree_pct', 'imp_pct', 'waterdist_MEAN', 'heat_mapping_pct']
            if any(a.get(k) is None or not math.isfinite(a[k]) for k in required) or not c:
                rejected['missing'] = rejected.get('missing', 0) + 1
                continue
            if a['heat_mapping_pct'] < 99 or not (0 <= a['tree_pct'] <= 1 and 0 <= a['imp_pct'] <= 1) or a['waterdist_MEAN'] < 0:
                rejected['coverage_or_features'] = rejected.get('coverage_or_features', 0) + 1
                continue
            group, split, inside = spatial_group(c['x'], c['y'])
            if not inside:
                rejected['spatial_buffer'] = rejected.get('spatial_buffer', 0) + 1
                continue
            rows.append({'id': a['GEO_ID_BLK'], 'group': group, 'split': split,
                         'longitude': c['x'], 'latitude': c['y'],
                         'features': [a['tree_pct'], a['imp_pct'], math.log1p(a['waterdist_MEAN'])],
                         'reference_evening_c': (a['pm_MEDIAN'] - 32) * 5 / 9})
        offset += len(page['features'])
        if not page.get('exceededTransferLimit'):
            break
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Repeated block IDs')
    counts = {s: sum(r['split'] == s for r in rows) for s in ('train', 'val', 'test')}
    if min(counts.values()) < 100:
        raise ValueError(f'Insufficient spatial sample counts: {counts}')
    protocol = {'task': 'Seattle published evening heat-map emulation', 'city': 'Seattle',
                'reference': 'King County 2020 CAPA HeatWatch model, median by census block; not raw independent thermometer measurements',
                'reference_date': '2020-07-27', 'reference_units': 'Celsius, converted from published Fahrenheit',
                'units_source': 'https://cdn.kingcounty.gov/-/media/king-county/depts/local-services/permits/regional-planning/2024-kccp-update/pubrevdraft/29-eir-current-conditions-2024-kccp-prd-060123.pdf',
                'features': FEATURES, 'excluded_inputs': 'all temperature fields other than target, heat quintiles, population, health, equity, block IDs and coordinates',
                'split_rule': 'Predeclared SHA256 group buckets on 2.5 km local grid; train60%,val20%,test20% by groups; drop centroids within300m of every grid edge',
                'limits': 'Single-day model-derived labels, 2021 canopy/impervious features may postdate2020 response; spatial emulation only, not future forecast, health-risk validation or causal tree-planting effect',
                'source': SOURCE, 'terms': TERMS, 'licence_summary': 'King County permits copying/distribution/use of its information except sale; third-party rights are not warranted',
                'frozen_utc': datetime.now(timezone.utc).isoformat(), 'sources': sources,
                'counts': counts, 'rejected': rejected, 'queried_blocks': offset,
                'trials': [{'num_leaves': leaves, 'seed': seed} for leaves in (7, 15, 31) for seed in (0, 1)],
                'selection': 'Lowest validation MAE; ties num_leaves then seed. Never final-test selection',
                'train_options': {'max_estimators': 500, 'early_stopping_rounds': 30, 'learning_rate': .03}}
    for name, selected in [('trainval.json', [r for r in rows if r['split'] != 'test']),
                           ('test.json', [r for r in rows if r['split'] == 'test'])]:
        (root / name).write_text(json.dumps({'features': FEATURES, 'rows': selected}, indent=1) + '\n')
        protocol[name + '_sha256'] = digest(root / name)
    (root / 'manifest.json').write_text(json.dumps(protocol, indent=2) + '\n')
    print(json.dumps({'counts': counts, 'rejected': rejected, 'manifest_sha256': digest(root / 'manifest.json')}))


if __name__ == '__main__':
    main()
