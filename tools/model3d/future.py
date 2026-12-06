"""Build both states of Seattle from the same input arrays as the project's main Blender scene."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from functools import partial
from pathlib import Path

import numpy as np
from shapely import Point

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d import (
    future_architecture,
    future_cascade,
    future_coast,
    future_city,
    future_court,
    future_grove,
    future_harbour,
    future_parcels,
    future_proportions,
    future_spatial,
    queen_anne,
    ring_export,
    prep,
)  # noqa: E402
from model3d.future_edges import read_edges  # noqa: E402
from model3d.future_sites import read_sites  # noqa: E402
from model3d.future_glb import CityFile  # noqa: E402
from model3d.future_imagery import Aerial  # noqa: E402
from model3d.future_plan import ROOT, STYLE, read_plan, require  # noqa: E402
from model3d.future_space import shoreline  # noqa: E402


def removal_mask(prepared, protected, expected):
    removed = prepared & ~protected
    require(np.array_equal(removed, expected), "Stale main-model removal mask. Rebuild prep")
    return removed


def rail_flags(roads, meta, project):
    # Older cached inputs predate the per-strip tunnel flag. Replay the same
    # source segmentation and verify alignment before using its attributes.
    if "rail_tunnel" not in roads:
        flags = []
        lines, _, _ = prep.load_lines([ROOT / f for f in meta["sources"]["railways"]], None, 25 / 111_000, tunnels=flags)
        starts = np.flatnonzero(roads["rail_uv"][:, 0, 1] == 0)
        counts = np.diff(np.r_[starts, len(roads["rail_quads"])])
        require(np.array_equal(counts, [len(line) - 1 for line in lines]), "Stale rail input. Rebuild prep")
        xy = np.array([line[0] for line in lines])
        q = roads["rail_quads"][starts]
        centres = roads["rail_verts"][q[:, [0, 3]], :2].mean(1)
        require(np.allclose(project(*xy.T), centres, atol=0.01, rtol=0), "Rail alignment changed. Rebuild prep")
        roads["rail_tunnel"] = np.repeat(flags, counts)


def build(source, out, film=False):
    meta = json.loads((source / "meta.json").read_text())
    require(meta["city"] == "seattle" and not meta["bbox"], "Use the whole Seattle model")
    require(Path(meta["redesign"]["style_file"]).stem == f"seattle-{STYLE}", "Wrong main-model scenario")
    project = prep.Projector(32610, *meta["origin_lonlat"])
    study_path = "data/model3d/seattle-study.json"
    sources = {
        study_path,
        f"data/shapes/seattle-{STYLE}.geojson",
        f"data/styles/seattle-{STYLE}.geojson",
        "data/styles/seattle.json",
        "data/heritage/seattle-districts.geojson",
    }
    sites = read_sites(project, sources=sources)
    edges = read_edges(root=ROOT, sources=sources)

    def hashes():
        return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in sorted(sources)}

    inputs = hashes()
    cells, changed, summary, transform = read_plan(project)
    stops = [s for s in sites if s["kind"] == "stop"]
    for c in changed:
        if c["kind"] == "new homes" and stops:
            distance, stop = min((float(np.hypot(c["x"] - s["x"], c["y"] - s["y"])), s["id"]) for s in stops)
            c.update(rail_distance=distance, stop=stop)
    t = dict(np.load(source / "terrain.npz"))
    # Mixed restoration cells still contain occupied floor area. Until parcels
    # are assigned, show their existing fabric and report restoration on click.
    mixed = {c["id"] for c in changed if c["measure"] and (c["after"] or c["built"])}
    physical = [c for c in changed if c["id"] not in mixed]
    surface = future_city.Surface(t, physical, prep.UP, edges=edges)
    b = dict(np.load(source / "buildings.npz"))
    roads = dict(np.load(source / "roads.npz"))
    exclusions = list(shoreline(t))
    study_config = json.loads((ROOT / study_path).read_text())
    flair = next(
        (
            s
            for s in sites
            if s["kind"] == "flair" and s["id"] == study_config["candidate"] and s.get("verdict") == "pass" and "x" in s
        ),
        None,
    )
    if flair:
        exclusions.append(
            Point(np.array([flair["x"], flair["y"]]) + study_config["offset_m"]).buffer(study_config["radius_m"] + 1)
        )
    removed, buildings, architecture = future_architecture.prepare(
        b, cells, transform, project, surface, roads, exclusions=exclusions
    )
    coast = future_coast.Coast(t, meta["origin_utm"])
    t = coast.grade(t, surface)
    coast.housing(b, cells, removed, buildings, architecture, project, transform)
    future_parcels.resolve(b, removed, buildings, architecture, cells, project, transform, coast)
    future_proportions.apply(b, removed, buildings, architecture, cells, project, transform, coast)
    if summary["emptyHazardZones"]:
        # The old slope clusters were defined by remaining exposed residents.
        # Keep the reference infrastructure and measure reach against this plan.
        sites = [s for s in sites if s["kind"] != "slope"]
        xy = np.array([(c["x"], c["y"]) for c in cells])
        residents = np.array([c["coastResidents"] for c in cells])
        for site in sites:
            if site["kind"] not in ("stop", "shelter", "dock"):
                continue
            nearby = np.linalg.norm(xy - [site["x"], site["y"]], axis=1) <= site["reach_m"]
            count = 0 if site["kind"] == "dock" else round(float(residents[nearby].sum()))
            site["residents_within_reach"] = count
            group = "residents in the liquefaction zone" if site["kind"] == "dock" else "planned residents"
            site["details"] = f"About {count:,} {group} within {site['reach_m']:,.0f} m straight line"
    summary["coast"] = coast.stats
    summary.update(
        mixed=len(mixed),
        protectedRings=int((~removed).sum()),
        footprints=len(removed),
        replaced=int(removed.sum()),
        measures=dict(Counter(c["measure"] for c in changed if c["measure"])),
    )
    print({k: v for k, v in coast.stats.items() if not isinstance(v, dict)}, flush=True)
    aerial = Aerial(source, meta["origin_utm"])
    city, delta = CityFile(aerial), CityFile(aerial)
    shared, proposal, today = partial(city.emit, "shared"), partial(city.emit, "plan"), partial(delta.emit, "today")
    roads = dict(np.load(source / "roads.npz"))
    rail_flags(roads, meta, project)
    wheel = future_harbour.wheel_source(b)
    original_only = removed.copy()
    original_only[list(b["fitted"])] = True
    base = future_city.buildings(b, original_only, shared, today, wheel=wheel)
    future_parcels.render_retained(b, proposal, architecture["proportions"]["retained"])
    future_city.landmarks(base, shared)
    harbour = future_harbour.bake(shared, today, proposal)
    harbour["wheelSource"] = wheel
    for site in sites:
        if "x" in site:
            site["z"] = float(surface.ground(site["x"], site["y"]))
            site["mapped"] = site.get("verdict", "pass") == "pass"
    study = future_court.court(json.loads((ROOT / study_path).read_text()), sites, b, roads, surface.ground, proposal)
    review = []
    summary["spatial"] = future_spatial.build(
        t,
        surface,
        physical,
        b,
        removed,
        roads,
        dict(np.load(source / "trees.npz")),
        sites,
        study,
        shared,
        today,
        proposal,
        review,
        citywide=dict(buildings=buildings, architecture=architecture),
    )
    buildings, cascade = future_cascade.sites(buildings, architecture["buildings"])
    # Substitute the ride only in display geometry, after the spatial and housing calculations.
    if wheel is not None:
        source_col = architecture["fields"].index("source")
        buildings = [
            building
            for building, row in zip(buildings, architecture["buildings"], strict=True)
            if row[source_col] != wheel
        ]
    summary["cascade"] = future_cascade.bake(city, cascade)
    architecture["summary"]["palette"] = future_architecture.render(buildings, surface.ground, proposal)
    summary["architecture"] = architecture["summary"]
    summary["housingMasses"] = len(architecture["buildings"])
    require(hashes() == inputs, "Plan changed during export. Rebuild")
    out.mkdir(parents=True, exist_ok=True)
    features = []
    if review:
        points, properties = zip(*review)
        lon, lat = project.inverse(np.asarray(points))
        features = [
            dict(type="Feature", geometry=dict(type="Point", coordinates=[x, y]), properties=props)
            for x, y, props in zip(lon, lat, properties)
        ]
    (out / "seattle-crossings-review.geojson").write_text(
        json.dumps(dict(type="FeatureCollection", features=features), separators=(",", ":"))
    )
    info = dict(
        summary=summary,
        harbour=harbour,
        landscape=aerial.landscape,
        origin=meta["origin_lonlat"],
        originUTM=meta["origin_utm"],
        crs=meta["crs"],
        sources=sorted(inputs),
        sha256=inputs,
        study=study,
        rainGrove=dict(
            collectors=future_grove.TREES,
            fields=["east_m", "north_m", "height_m", "radius_m"],
            status="Unscored design study on flood and liquefaction ground",
        ),
        interpretation="Illustrative citywide rebuild. The coastResidents field includes waterfront transfers. The original after field, hazard scenarios and competition scores remain on the source plan.",
    )
    if aerial.tiles:
        info["imagery"] = aerial.credit
    info["planId"] = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    # An unchanged analytical plan can produce a different physical export.
    # Prevent loading an older Today delta alongside newly partitioned streets.
    info["modelId"] = hashlib.sha256(
        json.dumps(
            [info["planId"], summary, info["rainGrove"], harbour, city.count, delta.count], sort_keys=True
        ).encode()
    ).hexdigest()
    future_grove.materials(city)
    city.save(out / "seattle-2080.glb", info)
    if film:
        # The full film file is the same Shared geometry plus the richer Proposed
        # architecture. Its phase names and footprints stay identical to browser.
        film_city = CityFile(aerial)
        # Reuse completed browser layers byte-for-byte below via import-free GLB
        # composition, replacing only the architecture groups with full detail.
        from model3d.future_lod import film_export

        film_export(out / "seattle-2080.glb", out / "seattle-2080-film.glb", film_city, buildings, surface.ground, info)
    ring_export.export(out, project, surface, cells, info)
    delta.save(out / "seattle-today-delta.glb", info)
    xy = np.array([[c["x"], c["y"]] for c in cells])
    heights = surface.ground(*xy.T)
    fields = [
        "id",
        "x",
        "y",
        "z",
        "width",
        "depth",
        "angle",
        "before",
        "after",
        "coastResidents",
        "built",
        "floors",
        "kind",
        "measure",
        "held",
        "grassland",
        "hazard",
        "rail_distance",
        "stop",
        "architecture",
        "buildings",
        "modelFloors",
        "modelFootprint",
    ]
    rows = []
    for c, z in zip(cells, heights):
        c["z"] = float(z)
        rows.append(
            [round(c[k], 6 if k == "angle" else 3) if isinstance(c.get(k), float) else c.get(k) for k in fields]
        )
    views = [dict(name="Skyline", eye=[-1020, 1970, 314], target=[460, -125, 100])]
    # Keep camera intent across plan regenerations by finding a matching built cell.
    homes = [c for c in changed if c["kind"] == "new homes"]
    for label, choices, anchor, offset in [
        ("New homes", [c for c in homes if c["buildings"]], (-77, 1098), (-92, -142, 107)),
        ("Wetlands", [c for c in changed if "pond" in c["measure"]], (1812, -6474), (-272, -406, 246)),
    ]:
        if choices:
            c = min(choices, key=lambda c: (c["x"] - anchor[0]) ** 2 + (c["y"] - anchor[1]) ** 2)
            target = [c["x"], c["y"], c["z"] + c["height"] / 2]
            views.append(dict(name=label, eye=list(np.add(target, offset)), target=target, cell=c["id"]))
    if study:
        views.append(dict(name=study["name"], eye=study["eye"], target=study["target"], study=True))
    views.extend(future_cascade.VIEWS)
    views.append(future_grove.VIEW)
    views.append(queen_anne.VIEW)
    # A cell centre can now lie behind a much taller rebuilt tower. Frame an
    # actual low courtyard building instead of looking into its neighbour's wall.
    candidates = [dict(zip(architecture["fields"], r)) for r in architecture["buildings"]]
    candidates = [r for r in candidates if r["type"] == "Sky garden" and r["height"] < 70]
    if candidates:
        home = min(candidates, key=lambda r: (r["x"] - 3000) ** 2 + (r["y"] - 1200) ** 2)
        target = [home["x"], home["y"], home["base"] + home["height"] / 2]
        view = next(v for v in views if v["name"] == "New homes")
        view.update(eye=list(np.add(target, [-92, -142, 107])), target=target, cell=home["cell"])
    views.append(dict(name="Waterfront", eye=[-800, -280, 700], target=[240, 720, 65]))
    views.append(dict(name="Whole city", eye=[-900, -4100, 42700], target=[0, 0, 0]))
    views.append(dict(name="Lakeside", eye=[2630, -145, 445], target=[3450, 740, 70], cell="r129c186"))
    (out / "seattle-plan.json").write_text(
        json.dumps(
            dict(
                **info,
                views=views,
                sites=sites,
                fields=fields,
                cells=rows,
                architecture=architecture,
                boundaries=surface.boundaries(),
                boundaryNote="Reconstructed from cell shares, own model. Approximate visual boundaries only. Population, official shapes and exposure remain on the source grid.",
            ),
            separators=(",", ":"),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, help="Reuse a full main-model input directory prepared for Compact Sponge"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "twin/public/data/seattle")
    parser.add_argument("--film", action="store_true", help="Also export full-detail architecture for Blender")
    args = parser.parse_args()
    source = args.input or ROOT / "runs/model3d/seattle-2080/input"
    if not args.input:
        prep.run("seattle", None, source, STYLE)
    build(source, args.out, film=args.film)
