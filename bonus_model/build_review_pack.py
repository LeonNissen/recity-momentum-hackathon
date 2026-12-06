"""Build the offline, prediction-visible human review kit (#i135).

uv run --project bonus_model python bonus_model/build_review_pack.py
Network is used only for missing public NAIP clips, never by the finished HTML.
The frozen blind-review protocol and AI answers are deliberately not imported.
"""

import base64
import csv
import hashlib
import json
import math
import random
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.features import shapes
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT

from common import REPO, read_labels
from finds import HAZARDS, hazard_bands

OUT = REPO / "docs/bonus-review"
RESULTS = REPO / "bonus_model/results/seattle"
SEED = 20261206
FIELDS = ["pack_id", "reviewer", "date", "outside_team", "find_id", "verdict", "note"]
COLORS = {"flood_river": "#00baff", "flood_coast": "#e34cff", "landslide": "#ff8b24",
          "liquefaction": "#ff4059", "wildfire": "#9cfa35"}
NAMES = {"flood_river": "River flood", "flood_coast": "Coastal flood", "landslide": "Landslide",
         "liquefaction": "Ground liquefaction", "wildfire": "Wildfire"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def data_uri(data, mime="image/jpeg"):
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def context_box(f):
    w, s, e, n = f["box"]
    return [w - (e-w)/2, s - (n-s)/2, e + (e-w)/2, n + (n-s)/2]


def get_json(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def aerial(find, items, token):
    box = context_box(find)
    # Only one date/tile is used per image: fail rather than silently mosaic dates.
    w, s, e, n = box
    eligible = [i for i in items if i["bbox"][0] <= w and i["bbox"][1] <= s
                and i["bbox"][2] >= e and i["bbox"][3] >= n]
    if not eligible:
        raise ValueError(f"No single NAIP tile covers {find['id']}")
    item = sorted(eligible, key=lambda i: i["id"])[0]
    path = OUT / "aerial" / (find["id"] + ".jpg")
    width = 400
    height = round(width * (n-s) / ((e-w) * math.cos(math.radians((s+n)/2))))
    if not path.exists():
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3"):
            with rasterio.open(item["assets"]["image"]["href"] + "?" + token) as src:
                with WarpedVRT(src, crs="EPSG:4326", transform=from_bounds(*box, width, height),
                               width=width, height=height, resampling=Resampling.bilinear) as vrt:
                    rgb = vrt.read([1, 2, 3]).transpose(1, 2, 0)
        if (rgb.max(axis=-1) == 0).mean() > .01:
            raise ValueError(f"Missing NAIP pixels for {find['id']}")
        Image.fromarray(rgb).save(path, quality=86)
    return find["id"], {"item": item["id"], "date": item["properties"]["datetime"][:10],
        "native_gsd_m": item["properties"]["gsd"], "bbox": box, "pixels": [width, height],
        "href": item["assets"]["image"]["href"], "sha256": sha(path.read_bytes())}


def overlay(find, profile, hazards):
    w, s, e, n = context_box(find)
    # Crop before polygonising. Keep the same nearest-neighbour 10 m grid as the finds generator.
    c0, r0 = ~profile["transform"] * (w, n)
    c1, r1 = ~profile["transform"] * (e, s)
    r0, c0 = max(0, math.floor(r0)), max(0, math.floor(c0))
    r1, c1 = min(profile["height"], math.ceil(r1)), min(profile["width"], math.ceil(c1))
    transform = profile["transform"] * rasterio.Affine.translation(c0, r0)
    layers, evidence = [], {}
    for hazard in find["hazards"]:
        mask = (hazards[HAZARDS[hazard][0]][r0:r1, c0:c1] > .5).astype("uint8")
        paths = []
        geometries = []
        for geometry, value in shapes(mask, mask=mask.astype(bool), transform=transform):
            if value != 1:
                continue
            geometries.append(geometry)
            for ring in geometry["coordinates"]:
                coords = [(100*(x-w)/(e-w), 100*(n-y)/(n-s)) for x, y in ring]
                paths.append("M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in coords) + " Z")
        evidence[hazard] = {"band": HAZARDS[hazard][0], "threshold": "> 0.5", "geometries": geometries}
        d = " ".join(paths)
        layers.append(f'<g class="zone" data-zone="{hazard}"><path d="{d}" fill="{COLORS[hazard]}" fill-opacity=".07" stroke="black" stroke-width="1.2"/><path d="{d}" fill="none" stroke="{COLORS[hazard]}" stroke-width=".6"/></g>')
    return "".join(layers), evidence


def build():
    OUT.mkdir(exist_ok=True)
    (OUT / "aerial").mkdir(exist_ok=True)
    raw = (RESULTS / "finds.json").read_bytes()
    finds = sorted(json.loads(raw)["finds"], key=lambda f: f["id"])
    draw = random.Random(SEED).sample([f["id"] for f in finds], 10)
    items = json.loads((OUT / "naip-items.json").read_text())["features"]
    token = ""
    if any(not (OUT / "aerial" / (f["id"] + ".jpg")).exists() for f in finds):
        token = get_json("https://planetarycomputer.microsoft.com/api/sas/v1/token/naip")["token"]
    with ThreadPoolExecutor(4) as pool:
        imagery = dict(pool.map(lambda f: aerial(f, items, token), finds))
    manifest = json.loads((REPO / "bonus_model/data/manifest_seattle.json").read_text())
    tile_cache, cards, evidence = {}, {}, {}
    for f in finds:
        entry = manifest[f["tile"]]
        if f["tile"] not in tile_cache:
            _, profile = read_labels(REPO / entry["labels"]["file"])
            tile_cache[f["tile"]] = (profile, hazard_bands(REPO / entry["hazards"]["file"], profile))
        zone, geometry = overlay(f, *tile_cache[f["tile"]])
        im = imagery[f["id"]]
        chip = (RESULTS / f["chip"]).read_bytes()
        evidence[f["id"]] = {"find": f, "aerial": im, "chip_sha256": sha(chip), "zone_outlines": geometry}
        width, height = im["pixels"]
        toggles = " ".join(f'<label style="color:{COLORS[h]}"><input type="checkbox" data-hazard="{h}" checked>{NAMES[h]}</label>' for h in f["hazards"])
        shares = ", ".join(f'{NAMES[h]} {v:.0%}' for h, v in f["hazards"].items())
        image_data = data_uri((OUT / "aerial" / (f["id"] + ".jpg")).read_bytes())
        cards[f["id"]] = f'''<article id="{f['id']}" data-find="{f['id']}">
<h3>{f['id']} · Model says: {f['class'] if f['class']=='green' else 'built-up'}</h3>
<p>{f['lat']}, {f['lon']} · Target {f['scene_date']} · Reported zone shares: {shares}</p>
<div class="images"><figure><img alt="Sentinel-2 chip and model classes for {f['id']}" src="{data_uri(chip)}"><figcaption>Satellite input, {f['scene_date']} · Copernicus Sentinel-2, 10 m<br>Left: satellite, right: prediction (red built, green vegetation). Yellow square: review only this box</figcaption></figure>
<figure><svg role="img" aria-label="Dated aerial with exact find box and hazard outlines" viewBox="0 0 100 100" preserveAspectRatio="none" style="aspect-ratio:{width}/{height}"><image preserveAspectRatio="none" href="{image_data}" width="100" height="100"/>{zone}<rect x="25" y="25" width="50" height="50" fill="none" stroke="black" stroke-width="1.2"/><rect x="25" y="25" width="50" height="50" fill="none" stroke="yellow" stroke-width=".6" stroke-dasharray="2,1"/></svg><figcaption>USDA NAIP aerial · {im['date']} · native {im['native_gsd_m']} m<br>Yellow dashed box = same find; surroundings for context. North up. <a href="https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/{im['item']}">Source / acquisition date</a></figcaption></figure></div>
<div class="toggles">{toggles}</div><p class="small">Toggle outlines to see roofs and trees. Coloured lines enclose toolkit hazard cells; an outline along the image edge means the zone continues beyond it. Source receipt <code>{f['hazard_call_id']}</code>. Zones are supplied data, not independently verified here</p>
<p><strong>Is this built-up / green as the model says, and does it lie in the marked zone?</strong></p>
<p>Review the whole yellow box: built-up = roofs, roads and other developed surfaces; green = trees, grass and other vegetation. Mixed or unclear? Choose unsure</p>
<div class="answers">{''.join(f'<label><input type="radio" name="v-{f["id"]}" value="{v}">{v.title()}</label>' for v in ('pass','fail','unsure'))}<button class="clear" type="button">Clear</button></div>
<label>Note (why fail/unsure, mixed cover, date mismatch)<textarea rows="2"></textarea></label></article>'''
    metadata = {"protocol": "prediction-visible-human-v1", "seed": SEED,
                "draw_algorithm": "Python random.Random(seed).sample(sorted(find_ids), 10), without replacement",
                "finds_sha256": sha(raw), "finds_geojson_sha256": sha((RESULTS / "finds.geojson").read_bytes()),
                "draw": draw, "population": [f["id"] for f in finds], "evidence": evidence,
                "hazard_inputs": {t: {"file": manifest[t]["hazards"]["file"],
                    "sha256": sha((REPO / manifest[t]["hazards"]["file"]).read_bytes())} for t in tile_cache}}
    pack_id = "seattle-" + sha(json.dumps(metadata, sort_keys=True).encode())[:16]
    metadata["pack_id"] = pack_id
    (OUT / "manifest.json").write_text(json.dumps(metadata, indent=1) + "\n")
    ordered = draw + [f["id"] for f in finds if f["id"] not in draw]
    with (OUT / "results-template.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows({"pack_id": pack_id, "find_id": fid} for fid in ordered)
    instructions = (OUT / "instructions.html").read_text()
    instructions = instructions[instructions.index('<section'):instructions.index('</section>')+10]
    js = (Path(__file__).with_name("review_pack_ui.js")).read_text()
    document = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Seattle outside review</title><style>
body{font:17px/1.5 system-ui;background:#101d28;color:#eef4f8;max-width:1100px;margin:24px auto;padding:0 20px}a{color:#81d9ff}h1,h2,h3{line-height:1.2}article,section{background:#192c39;border:1px solid #536a7a;border-radius:10px;padding:22px;margin:22px 0}figure{margin:0}figcaption,.small{font-size:14px;color:#c2d2df}.images{display:grid;grid-template-columns:1.25fr 1fr;gap:20px;align-items:start}img,svg{width:100%;display:block}img{image-rendering:pixelated}label{display:inline-block;margin:8px 15px 8px 0}textarea{display:block;width:95%;font:inherit}input,button{font:inherit}input[type=radio],input[type=checkbox]{width:20px;height:20px;vertical-align:middle}button{padding:9px;cursor:pointer}.answers{display:flex;gap:16px;align-items:center}.identity input{display:block}.sticky{position:sticky;top:0;background:#101d28;padding:10px;z-index:2}details article{margin:15px 0}.zone{pointer-events:none}#status{color:#b5f3b6}@media(max-width:650px){.images{grid-template-columns:1fr}.answers{gap:2px}}@media print{body{background:white;color:black;font:11pt/1.3 system-ui}.sticky,button,.toggles{display:none}article{break-inside:avoid;background:white;color:black;border:1px solid #888}figcaption,.small{color:#333}details>summary{display:none}section{background:white;color:black}input,textarea{border:1px solid #777}}
</style>'''
    document += instructions + f'<section><h2>Record your review</h2><p>Pack <code>{pack_id}</code> · Seed {SEED} · {len(finds)} reported finds · Random ten, no replacements</p><div class="identity"><label>Initials or outside reviewer 1<input id="reviewer" autocomplete="off"></label><label>Date (YYYY-MM-DD)<input id="date" type="date"></label><label><input id="outside" type="checkbox">I am outside the project team and these are my own observations</label></div><p>No answers are sent anywhere. Export your CSV before closing or refreshing; answers are held in this tab only</p></section><div class="sticky"><button id="download">Download results CSV</button> <span id="status">No verdicts recorded</span></div><h2>The random ten · allow about 90 seconds each</h2>'
    document += "".join(cards[fid] for fid in draw)
    document += f'<h2>Appendix · full reported set ({len(finds)})</h2><p>The ten above plus the {len(finds)-10} below are the full set. No need to review the appendix within 20 minutes</p><p>' + " · ".join(f'<a href="#{fid}">{fid}</a>' for fid in ordered) + '</p><details><summary>Open remaining finds</summary>'
    document += "".join(cards[fid] for fid in ordered if fid not in draw) + '</details>'
    document += '<script>const PACK=' + json.dumps({k: metadata[k] for k in ("pack_id", "draw", "population")}) + ';\n' + js + '</script></html>'
    (OUT / "review.html").write_text(document)
    print(json.dumps({"pack_id": pack_id, "seed": SEED, "population": len(finds), "draw": draw,
                      "html_bytes": len(document.encode())}, indent=2))


if __name__ == "__main__":
    build()
