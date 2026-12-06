"""Build a city of data/autocity/ (the autocity page, #i122), today and proposed, for the Seattle 2080 viewer.

    uv run python tools/model3d/future_any.py --city oakland --style compact

writes twin/public/data/<city>/<city>-2080.glb, <city>-today-delta.glb and <city>-plan.json for
twin/future.html?city=<city>. Seattle has its own spatial plan in future.py; this build shares its terrain,
buildings, canopy and restored land, and draws the new homes as varied districts between the kept streets
(future_districts.py). How it differs from Seattle: docs/model3d.md, "Any city".
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from functools import partial
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d import future_city, future_design, future_districts, prep  # noqa: E402
from model3d.future_glb import CityFile, rgb, triangles  # noqa: E402
from model3d.future_imagery import Aerial  # noqa: E402
from model3d.future_plan import ROOT, read_plan, require  # noqa: E402


def streets(roads, surface, shared, today):
    """Arterials, rail and the local streets of new-homes cells stay; the local streets of restored land go."""
    v, q = roads["road_verts"], roads["road_quads"]
    centre = v[q, :2].mean(1)
    restored = surface.changed(centre) & ~homes_at(surface, centre) & (roads["road_group"] != 0)

    def ribbon(name, verts, quads, corners, mask, tint, emit):
        # The prep model stores strip length in metres and the cross section in [0,1].
        uv = np.empty((len(verts), 2), dtype="f4")
        uv[quads] = corners
        uv[:, 1] /= 5 if name == "Rail" else 12
        emit(name, verts, triangles(quads[mask]), tint, uv=uv)

    major = roads["road_group"] == 0
    for name, mask, emit in [
        ("Arterials", major, shared),
        ("Streets", ~restored & ~major, shared),
        ("Local streets in project cells", restored, today),
    ]:
        ribbon(name, v, q, roads["road_uv"], mask, 0xCBCAC5, emit)
    if "rail_quads" in roads:
        ribbon("Rail", roads["rail_verts"], roads["rail_quads"], roads["rail_uv"], slice(None), 0xEBE8DD, shared)


def homes_at(surface, xy):
    r, c = np.floor((surface.terms(*xy.T) @ surface.coeff + 0.5) / surface.up).astype(int).T
    inside = (r >= 0) & (c >= 0) & (r < len(surface.paint)) & (c < surface.paint.shape[1])
    hit = np.zeros(len(r), bool)
    hit[inside] = np.all(surface.paint[r[inside], c[inside]] == rgb(future_city.LAND["new homes"]), axis=1)
    return hit


def build(source, out, name, style):
    require(name != "seattle", "Seattle is built by future.py")
    meta = json.loads((source / "meta.json").read_text())
    require(meta["city"] == name and not meta["bbox"], f"Use the whole {name} model")
    require(Path(meta["redesign"]["style_file"]).stem == f"{name}-{style}", "Wrong main-model scenario")
    epsg = int(meta["crs"].split()[0].removeprefix("EPSG:"))
    project = prep.Projector(epsg, *meta["origin_lonlat"])
    cells, changed, summary, transform = read_plan(project, city=name, style=style)
    t = dict(np.load(source / "terrain.npz"))
    surface = future_city.Surface(t, changed, prep.UP)
    b = dict(np.load(source / "buildings.npz"))
    removed = np.load(source / "redesign.npz")["building_removed"]
    # Cross-check the main scene's exact removal mask against the current solver cells.
    centre = np.add.reduceat(b["xy"].astype(float), b["start"][:-1], axis=0) / np.diff(b["start"])[:, None]
    lon, lat = project.inverse(centre)
    col, row = ~transform @ (lon, lat)
    indices = (
        np.clip(row.astype(int), 0, len(surface.paint) - 1),
        np.clip(col.astype(int), 0, surface.paint.shape[1] - 1),
    )
    require(np.array_equal(removed, surface.paint[indices][:, 0] > 0), "Stale main-model removal mask. Rebuild prep")
    summary.update(
        footprints=len(removed),
        replaced=int(removed.sum()),
        measures=dict(Counter(c["measure"] for c in changed if c["measure"])),
    )
    aerial = Aerial(source, meta["origin_utm"])
    city, delta = CityFile(aerial), CityFile(aerial)
    proposal, today = partial(city.emit, "plan"), partial(delta.emit, "today")

    def shared(name, *args, **kw):
        # The exporter drapes Seattle's regional photograph over a mesh named Cascades; this city's has none.
        city.emit("shared", "Surroundings" if name == "Cascades" else name, *args, **kw)
    future_city.terrain(t, surface, shared, today, proposal)
    roads = dict(np.load(source / "roads.npz"))
    streets(roads, surface, shared, today)
    trees = dict(np.load(source / "trees.npz"))
    future_city.canopy(trees, surface.changed(trees["xyz"][::6][:, :2]), shared, today)
    future_city.buildings(b, removed, shared, today, needle=False)
    # One batch per layer name before the exporter tiles it.
    batches = {}

    def collect(layer, vertices, faces, colors):
        batches.setdefault(layer, []).append((np.asarray(vertices), np.asarray(faces), np.asarray(colors)))

    future_design.design([c for c in changed if c["kind"] != "new homes"], surface.ground, collect)
    limits = next(d for d in json.loads((ROOT / f"data/styles/{name}.json").read_text())["designs"] if d["design"] == style)["style"]
    homes = [c for c in changed if c["kind"] == "new homes"]
    floor_m2, top = limits["floor_m2_per_person"], int(limits["max_floors"])
    site = future_districts.Site(roads, b, removed, homes)
    areas, report = future_districts.draw(homes, site, floor_m2, top, surface.ground, collect, np.random.default_rng(2080))
    require({c["id"] for c in homes} == areas.keys(), "Missing or extra housing cells")
    require(report["floorAreaModelled"] <= report["floorAreaNeeded"] + len(homes), "Model floor area exceeds the plan")
    summary["massing"] = dict(floorM2PerPerson=floor_m2, maxFloors=top, **report)
    print(summary, flush=True)
    for layer, parts in sorted(batches.items()):
        vertices, faces, colors = zip(*parts)
        offsets = np.cumsum([0] + [len(v) for v in vertices[:-1]])
        proposal(layer, np.concatenate(vertices), np.concatenate([f + o for f, o in zip(faces, offsets, strict=True)]),
                 np.concatenate([np.broadcast_to(c, (len(v), 3)) if c.ndim == 1 else c for c, v in zip(colors, vertices)]))
    out.mkdir(parents=True, exist_ok=True)
    sources = [f"data/shapes/{name}-{style}.geojson", f"data/styles/{name}-{style}.geojson", f"data/styles/{name}.json"]
    inputs = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in sources}
    info = dict(
        summary=summary,
        origin=meta["origin_lonlat"],
        originUTM=meta["origin_utm"],
        crs=meta["crs"],
        sources=sources,
        sha256=inputs,
        interpretation=f"{style_title(style)} scenario. Building replacement follows the main model's centre rule. New homes keep the local streets: "
        "each new-homes cell holds its housed residents' floor area within the style's height limit, on ground free of roads, railways and kept buildings. "
        "District types, architecture, parks, planting and restoration geometry are illustrative.",
    )
    if aerial.tiles:
        info["imagery"] = aerial.credit
    info["planId"] = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    info["modelId"] = hashlib.sha256(json.dumps([info["planId"], summary, city.count, delta.count], sort_keys=True).encode()).hexdigest()
    city.save(out / f"{name}-2080.glb", info)
    delta.save(out / f"{name}-today-delta.glb", info)
    heights = surface.ground(*np.array([[c["x"], c["y"]] for c in cells]).T)
    fields = ["id", "x", "y", "z", "width", "depth", "angle", "before", "after", "built", "floors", "kind", "measure", "held", "hazard"]
    rows = []
    for c, z in zip(cells, heights):
        c["z"] = float(z)
        rows.append([round(c[k], 6 if k == "angle" else 3) if isinstance(c.get(k), float) else c.get(k) for k in fields])
    plan = dict(
        **info,
        city=city_name(name),
        styleTitle=style_title(style),
        views=camera_views(cells),
        sites=[],
        study=None,
        fields=fields,
        cells=rows,
        boundaries=surface.boundaries(),
    )
    (out / f"{name}-plan.json").write_text(json.dumps(plan, separators=(",", ":"), allow_nan=False))


def city_name(key):
    import autocity_registry

    return next((c["name"] for c in autocity_registry.cities() if c["key"] == key), key.replace("_", " ").title())


def style_title(style):
    return json.loads((ROOT / "tools/styles.json").read_text()).get(style, {}).get("title", style.replace("_", " ").title())


def camera_views(cells):
    """The viewer's camera stops for a city without hand-placed ones: the densest new district, the largest
    cluster of new homes and of restored land (eye 400 m to 900 m off, from the south-west), and the whole city."""
    xy = np.array([[c["x"], c["y"]] for c in cells])
    z = np.array([c["z"] for c in cells])

    def densest(mask, weight):
        if not mask.any():
            return None
        pts, w = xy[mask], weight[mask]
        near = np.array([(w * (np.hypot(*(pts - p).T) < 600)).sum() for p in pts])
        return int(np.flatnonzero(mask)[np.argmax(near)])

    floors = np.array([c["floors"] or 0 for c in cells], float)
    homes = np.array([c["kind"] == "new homes" for c in cells])
    land = np.array([c["kind"] != "new homes" and bool(c["measure"]) for c in cells])
    views = []
    for name, i, eye, cell in [
        ("New district", densest(homes, floors), (-520, -700, 380), False),
        ("New homes", densest(homes, np.ones(len(cells))), (-234, -298, 147), True),
        ("Restored land", densest(land, np.ones(len(cells))), (-322, -406, 246), True),
    ]:
        i = 0 if i is None else i
        target = [round(float(xy[i, 0]), 1), round(float(xy[i, 1]), 1), round(float(z[i]), 1)]
        view = dict(name=name, eye=[target[0] + eye[0], target[1] + eye[1], target[2] + eye[2]], target=target)
        if cell:
            view["cell"] = cells[i]["id"]
        views.append(view)
    span = float(np.ptp(xy, axis=0).max())
    centre = xy.mean(axis=0)
    views.append(dict(name="Whole city", eye=[round(float(centre[0]) - 0.03 * span, 1), round(float(centre[1]) - 0.16 * span, 1), round(1.7 * span, 1)],
                      target=[round(float(centre[0]), 1), round(float(centre[1]), 1), 0.0]))
    return views


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--city", required=True, help="a city of data/autocity/")
    parser.add_argument("--style", required=True, help="a style of data/styles/<city>.json")
    parser.add_argument("--input", type=Path, help="reuse a prepared main-model input directory")
    parser.add_argument("--out", type=Path, help="default twin/public/data/<city>")
    args = parser.parse_args()
    source = args.input or ROOT / f"runs/model3d/{args.city}-2080/input"
    if not args.input:
        prep.run(args.city, None, source, args.style)
    build(source, args.out or ROOT / "twin/public/data" / args.city, args.city, args.style)
