"""Audit exported city geometry, original fabric retention and immutable planning inputs."""

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d.future_harbour import wheel_source  # noqa: E402
from model3d.future_plan import ROOT, read_plan, require  # noqa: E402
from model3d.prep import Projector  # noqa: E402
from model3d.future_architecture import (  # noqa: E402
    ACCESS_EXEMPT_CELLS,
    FAMILIES,
    grassland_cells,
    grassland_retention,
    height_for,
    inset,
    massing,
    parts,
)

OLD_WALLS = ("Utility walls", "Residential siding", "Low-rise facades", "Office facades")
NEW_ROOFS = ("Rebuilt roofs", "Rebuilt terraces")


def document(path):
    with path.open("rb") as stream:
        magic, version, total, size, kind = struct.unpack("<4s4I", stream.read(20))
        require(magic == b"glTF" and version == 2 and kind == 0x4E4F534A, f"Invalid GLB {path}")
        require(total == path.stat().st_size, f"Truncated GLB {path}")
        return json.loads(stream.read(size)), size


def triangles(path, plan_id, name, phase):
    """Read a named phase; absent layers are legitimate when no building uses them."""
    doc, size = document(path)
    require(doc["extras"]["planId"] == plan_id, f"Different plan in {path}")

    def data(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        return np.memmap(
            path,
            mode="r",
            offset=28 + size + v["byteOffset"],
            dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]],
            shape=(a["count"], 3) if a["type"] == "VEC3" else (a["count"],),
        )

    for group in doc["nodes"]:
        if group["name"] != name or group.get("extras", {}).get("phase") != phase:
            continue
        for node in group["children"]:
            for p in doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"]:
                v = data(p["attributes"]["POSITION"])
                yield v[data(p["indices"]).reshape(-1, 3)]


def check_photos(path, plan):
    expected = {"Copernicus Sentinel-2 2025": plan["landscape"]["sha256"]}
    for name, layer in plan.get("imagery", {}).get("layers", {}).items():
        expected["USDA NAIP 2023 " + name] = layer["sha256"]
    doc, size = document(path)
    with path.open("rb") as stream:
        for material in doc["materials"]:
            name = material["name"]
            if name not in expected:
                continue
            tex = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
            image = doc["images"][doc["textures"][tex]["source"]]
            view = doc["bufferViews"][image["bufferView"]]
            stream.seek(28 + size + view["byteOffset"])
            digest = hashlib.sha256(stream.read(view["byteLength"])).hexdigest()
            require(digest == expected.pop(name), f"Wrong embedded photograph for {name}")
    require(not expected, f"Missing photographs: {list(expected)}")


def original_cells(b, transform, project):
    n = np.diff(b["start"])
    centres = np.add.reduceat(b["xy"].astype(float), b["start"][:-1], axis=0) / n[:, None]
    col, row = ~transform @ project.inverse(centres)
    ids = np.array([f"r{int(r)}c{int(c)}" for r, c in zip(np.floor(row), np.floor(col))])
    needle = np.hypot(centres[:, 0] + 560.14, centres[:, 1] - 1432.84) < 3
    return ids, needle


def retained_on_grassland(cells, b, ids, transform, project):
    grassland = grassland_cells(cells, transform, project)
    if not len(grassland):
        return np.zeros(len(ids), bool)
    rings = shapely.linearrings(b["xy"], indices=np.repeat(np.arange(len(ids)), np.diff(b["start"])))
    cleared = {c["id"] for c in cells if c["measure"] and not c["after"] and not c["built"]}
    return grassland_retention(shapely.polygons(rings), grassland, ids, cleared)


def previous_height(architecture, index, height):
    """Earlier shoreline and parcel ledgers are checked at their own stage."""
    return architecture.get("proportions", {}).get("original", {}).get(str(index), height)


def architecture_records(architecture, cells, b, transform, project):
    """Check the side table against independent original footprints and solver cells."""
    fields = architecture["fields"]
    require(len(set(fields)) == len(fields), "Duplicate architecture field")
    required = {"source", "cell", "type", "height", "area", "x", "y", "base", "levels"}
    require(required <= set(fields), "Architecture fields missing")
    records = [dict(zip(fields, row, strict=True)) for row in architecture["buildings"]]
    by_id = {c["id"]: c for c in cells}
    ids, needle = original_cells(b, transform, project)
    held = {c["id"] for c in cells if c["held"]}
    empty = {c["id"] for c in cells if c["measure"] and c["after"] <= 0 and c["built"] <= 0}
    excluded = held | empty
    inside = np.isin(ids, list(by_id))
    retained = retained_on_grassland(cells, b, ids, transform, project)
    eligible = inside & ~np.isin(ids, list(excluded)) & ~needle & ~retained
    repairs = architecture.get("parcels", {})
    retired = architecture.get("retiredSources", []) + repairs.get("absorbed", [])
    require(all(eligible[i] for i in retired), "Retired an ineligible source")
    eligible[retired] = False
    sources = [r["source"] for r in records if r["source"] is not None]
    require(all(type(i) is int and 0 <= i < len(ids) for i in sources), "Invalid original source index")
    require(len(sources) == len(set(sources)), "Original footprint rebuilt more than once")
    require(set(sources) == set(np.flatnonzero(eligible)), "Missing or extra rebuilt original footprint")
    for index, r in enumerate(records):
        require(r["cell"] in by_id and r["cell"] not in excluded, "Building on protected or emptied cell")
        require(
            all(np.isfinite(r[k]) for k in ("height", "area", "x", "y", "base", "levels")), "Nonfinite architecture"
        )
        require(r["height"] > 0 and r["area"] > 0 and r["levels"] >= 1, "Invalid building dimensions")
        require(r["type"] in FAMILIES, "Unknown architectural family")
        if r["source"] is not None:
            i = r["source"]
            require(r["cell"] == ids[i], "Wrong source cell")
            require(abs(r["base"] - float(b["base"][i])) < 0.00051, "Rebuilt source foundation moved")
            prior = previous_height(architecture, index, r["height"])
            require(prior > float(b["height"][i]), "Rebuilt building is not taller than today")
            expected_height = max(height_for(by_id[r["cell"]], b["height"][i]), float(b["top"][i] - b["base"][i]) + 3.2)
            if str(i) in repairs.get("extraStoreys", {}):
                expected_height += 3.2
            require(
                abs(prior - expected_height - 3.2 * architecture.get("addedLevels", {}).get(str(index), 0)) < 0.00051,
                "Height not derived from source cell residents and terrain clearance",
            )
            require(
                r["base"] + prior > float(b["top"][i]),
                "Rebuilt top does not clear the original terrain-adjusted roof",
            )
    inhabited_built = {
        c["id"] for c in cells if c.get("coastResidents", c["after"]) > 0 and c["built"] > 0 and not c["held"]
    }
    grassland = {c["id"] for c in cells if c.get("grassland")}
    unbuilt = inhabited_built - {r["cell"] for r in records} - grassland - set(ids[retained])
    missing = unbuilt - ACCESS_EXEMPT_CELLS
    require(not missing, f"{len(missing)} inhabited built cells without new buildings: {sorted(missing)[:15]}")
    if "summary" in architecture:
        hosted = architecture["summary"].get("hostedNearby", [])
        require(sorted(h["cell"] for h in hosted) == sorted(unbuilt), "Hosting ledger differs from unbuilt cells")
        require(
            all(abs(h["residents"] - by_id[h["cell"]]["after"]) < 0.051 for h in hosted),
            "Hosted residents differ from the plan",
        )
    else:
        require(not unbuilt, f"Unbuilt cells without a hosting ledger: {sorted(unbuilt)}")
    families = Counter(r["type"] for r in records)
    require(len(families) >= 6, "Fewer than six architectural families")
    if "summary" in architecture:
        s = architecture["summary"]
        require(s["types"] == dict(families), "Architectural family count differs")
        require(
            s["replacements"] == len(sources) and s["infill"] == len(records) - len(sources), "Building count differs"
        )
    return records, ids, needle, families


def edge_keys(a):
    return np.ascontiguousarray(a, dtype="<f4").reshape(-1, 6).view("V24").ravel()


def original_edges(b, mask):
    """The original renderer emits each nonzero base edge as one upright triangle."""
    starts, xy = b["start"], b["xy"]
    count = np.diff(starts)
    index = np.arange(len(xy))
    nxt = index + 1
    nxt[starts[1:] - 1] = starts[:-1]
    keep = np.repeat(mask, count) & (np.linalg.norm(xy[nxt] - xy, axis=1) > 0.01)
    base = np.repeat(b["base"], count)
    a, z = xy[keep], xy[nxt[keep]]
    return np.unique(edge_keys(np.c_[a[:, 0], base[keep], -a[:, 1], z[:, 0], base[keep], -z[:, 1]]))


def exported_edges(path, key, phase):
    parts = []
    for name in OLD_WALLS:
        for batch in triangles(path, key, name, phase):
            upright = (batch[:, 2, 1] > batch[:, 1, 1]) & (batch[:, 0, 1] == batch[:, 1, 1])
            parts.append(edge_keys(batch[upright, :2]))
    return np.unique(np.concatenate(parts)) if parts else np.array([], dtype="V24")


def check_replacements(architecture, records, cells, b, coast):
    repairs = architecture["parcels"]
    hosts = repairs["extraStoreys"]
    lookup = {c["id"]: c for c in cells}
    supplied, used = Counter(), Counter()
    for key, source, area, _ in repairs["transfers"]:
        require(area > 0 and str(source) in hosts, "Invalid parcel transfer")
        supplied[key] += area
        used[str(source)] += area
    require(supplied.keys() == repairs["lostByCell"].keys(), "Incomplete parcel compensation")
    for key, area in repairs["lostByCell"].items():
        require(abs(supplied[key] - area) < 1e-6, "Unbalanced parcel compensation " + key)
    seen = set()
    for index, r in enumerate(records):
        i = r["source"]
        if str(i) not in hosts:
            continue
        cell = lookup[r["cell"]]
        require(cell["coastSafe"] and cell["coastResidents"] and r["levels"] <= 8, "Unsafe replacement storey")
        require(str(index) not in architecture["addedLevels"], "Double-counted waterfront storey")
        require(coast.edge.query([r["x"], r["y"]])[0] >= 350, "Replacement too close to shore")
        ring = b["xy"][b["start"][i] : b["start"][i + 1]]
        poly = max(parts(shapely.make_valid(shapely.Polygon(ring))), key=lambda p: p.area).simplify(0.65)
        poly = inset(poly, min(0.8, np.sqrt(poly.area) * 0.035))
        area = massing(poly, previous_height(architecture, index, r["height"]) - 3.2, r["type"])[-1][0].area
        require(abs(area - hosts[str(i)]) < 0.01 and used[str(i)] <= area + 0.01, "Invalid replacement area")
        seen.add(str(i))
    require(seen == set(hosts) == set(used), "Missing replacement buildings")
    print(f"Verified {len(hosts)} replacement storeys covering {sum(hosts.values()):,.2f} m²", flush=True)


def check_parcels(plates, retained, repairs, proposal, key):
    from shapely.geometry import shape

    fitted = [p for p in map(shape, repairs["retained"].values()) if not p.is_empty]
    shapes = np.r_[plates, retained, np.asarray(fitted, dtype=object)]
    i, j = shapely.STRtree(shapes).query(shapes, predicate="intersects")
    u, v = i[i < j], j[i < j]
    areas = shapely.area(shapely.intersection(shapes[u], shapes[v]))
    require(not np.any(areas > 1e-8), f"Overlapping proposed buildings: {areas.sum()} m²")
    # Check the rerendered retained caps independently of the rebuilt roof union.
    faces = [
        shapely.polygons(t[:, :, [0, 2]].astype(float) * [1, -1])
        for t in triangles(proposal, key, "Fitted roofs", "plan")
    ]
    expected = shapely.union_all(fitted)
    actual = shapely.union_all(np.concatenate(faces) if faces else [])
    require(expected.symmetric_difference(actual).area < max(0.01, expected.area * 0.0002), "Fitted roofs differ")
    print(f"Checked {len(shapes):,} proposed footprints, zero intersecting interiors", flush=True)


def expected_projection(architecture, records, b, wheel=None, coast=None, parcel_check=None, stacks=None):
    """Reconstruct occupied plates from source parcels, including sparse infill.

    The massing rules have independent parcel/LOD tests. Here their source
    polygons are compared spatially to the actual exported triangle projection.
    The parcel check runs before union so duplicate buildings cannot hide behind a shared roof.
    """
    plates = []
    infill = architecture.get("infillFootprints", {})
    for index, record in enumerate(records):
        source = record["source"]
        if wheel is not None and source == wheel:
            continue
        prior = previous_height(architecture, index, record["height"])
        added = architecture.get("addedLevels", {}).get(str(index), 0)
        added += int(str(source) in architecture.get("parcels", {}).get("extraStoreys", {}))
        if source is None:
            require(str(index) in infill, f"Missing infill outline {index}")
            rings = infill[str(index)]
            plate = shapely.Polygon(rings[0], rings[1:])
            tiers = massing(plate, prior - 3.2 * added, record["type"])
        else:
            poly = shapely.Polygon(b["xy"][b["start"][source] : b["start"][source + 1]])
            valid = parts(shapely.make_valid(poly) if not poly.is_valid else poly)
            require(valid, f"Invalid source parcel {source}")
            poly = max(valid, key=lambda p: p.area).simplify(0.65, preserve_topology=True)
            poly = inset(poly, min(0.8, np.sqrt(poly.area) * 0.035))
            tiers = massing(poly, prior - 3.2 * added, record["type"])
            plate = tiers[0][0]
            trimmed = architecture.get("parcels", {}).get("trimmed", {}).get(str(source))
            if trimmed is not None:
                from shapely.geometry import shape

                fitted = shape(trimmed)
                require(fitted.difference(plate).area < 1e-6, "Fitted building exceeds its parcel")
                from model3d.future_parcels import refit_tiers

                tiers = refit_tiers(tiers, fitted)
                plate = fitted
        if stacks is not None:
            roof, lo, _ = tiers[-1]
            tiers[-1] = roof, lo, prior
            stacks[index] = tiers
        require(plate.is_valid and plate.area > 0, f"Invalid occupied footprint {index}")
        # Infill vertices are rounded to millimetres in the compact side table.
        require(abs(plate.area - record["area"]) < max(0.2, plate.length * 0.001), f"Wrong footprint record {index}")
        plates.append(plate)
    if coast is not None:
        require(not shapely.intersects(coast.reserve, plates).any(), "Rebuilt plate enters water or setback")
        print(f"Checked all {len(plates):,} footprints against the complete waterfront reserve", flush=True)
    if parcel_check is not None:
        parcel_check(plates)
    return shapely.union_all(plates, grid_size=0.005)


def check_new_roofs(path, key, expected):
    doc, _ = document(path)
    for group in doc["nodes"]:
        if group.get("extras", {}).get("phase") != "plan":
            continue
        require(group["name"] not in {"Seattle roofs", "Shingle roofs"}, "Original roofs in Proposed")
        for child in group.get("children", []):
            for p in doc["meshes"][doc["nodes"][child]["mesh"]]["primitives"]:
                material = doc["materials"][p["material"]]["name"]
                require(not material.startswith("USDA NAIP"), "Aerial photograph on proposed geometry")
    # Roof gardens, gables and deck finishes can lie above occupied caps. Their
    # projections overlap legitimately; union the actual triangles rather than
    # counting the same ground twice. Spatial subsets bound GEOS working memory.
    tiles, count = {}, 0
    for name in NEW_ROOFS:
        for batch in triangles(path, key, name, "plan"):
            a, b, c = batch.astype(float).transpose(1, 0, 2)
            signed = np.cross(b - a, c - a)[:, 1] / 2
            xy = batch[signed > 1e-8][:, :, [0, 2]].astype(float) * [1, -1]
            polys = shapely.polygons(xy)
            ij = np.floor(xy.mean(axis=1) / 400).astype(int)
            keys = ij[:, 0] * 10000 + ij[:, 1]
            for tile in np.unique(keys):
                tiles.setdefault(int(tile), []).append(polys[keys == tile])
            count += len(batch)
    require(count > 0, "No rebuilt roofs exported")
    # Five millimetres exceeds float32 coordinate roundoff across this city and
    # avoids nearly coincident finish/gable edges defeating GEOS noding.
    projected = [shapely.union_all(np.concatenate(parts), grid_size=0.005) for parts in tiles.values()]
    actual = shapely.union_all(projected, grid_size=0.005)
    area = float(actual.area)
    if isinstance(expected, (float, int)):
        expected_area = expected
        error = abs(area - expected_area)
    else:
        expected_area = expected.area
        error = float(shapely.symmetric_difference(actual, expected, grid_size=0.005).area)
    require(error <= max(2, expected_area * 0.0001), f"Rebuilt roof footprint differs by {error:.3f} m²")
    return count, area, error


def check_cascade(plan, source, proposal, delta, film, coast):
    from model3d.future_cascade import PAIR
    from model3d.future_space import shoreline

    layout = plan["summary"]["cascade"]
    towers = layout["towers"]
    ids = {t["source"] for t in towers}
    eligible = {
        r[0] for r in plan["architecture"]["buildings"] if r[3] >= 100 and r[2] in ("Point tower", "Sky garden")
    }
    require(len(eligible) == layout["eligible"] and ids <= eligible, "Stale Cascade source parcels")
    require(len(ids) == len(towers) and len(ids) > len(eligible) / 2, "Missing or duplicated Cascade tower")
    require(layout["pair"] == [i for i, _, _ in PAIR] and len(set(layout["bridges"])) == 2, "Missing skybridge pair")
    with np.load(source / "terrain.npz") as terrain:
        water = shapely.STRtree(shoreline(terrain))
    pads = [shapely.Point(t["x"], t["y"]).buffer(t["radius"]) for t in towers]
    pads.extend(shapely.Point(x, y).buffer(44) for _, x, y in PAIR)
    require(not water.query(pads, predicate="intersects").size, "Cascade overlaps mapped water")

    if coast is not None:
        require(not shapely.intersects(coast.reserve, pads).any(), "Cascade enters the waterfront reserve")

    def layers(path):
        doc, _ = document(path)
        result = {}
        for i in doc["scenes"][0]["nodes"]:
            layer = doc["nodes"][i]
            if not layer["name"].startswith("Cascade "):
                continue
            require(layer["extras"]["phase"] == "plan", "Cascade outside Proposed")
            count = 0
            for child in layer["children"]:
                for p in doc["meshes"][doc["nodes"][child]["mesh"]]["primitives"]:
                    mat = doc["materials"][p["material"]]
                    require(mat["name"] == layer["name"], "Wrong Cascade material")
                    if mat["name"] in {"Cascade glass", "Cascade sprays"}:
                        require(
                            "TEXCOORD_0" in p["attributes"] and "baseColorTexture" in mat["pbrMetallicRoughness"],
                            "Missing Cascade texture",
                        )
                    count += doc["accessors"][p["indices"]]["count"] // 3
            require(count > 0, "Empty Cascade layer")
            result[layer["name"]] = count
        return result

    counts = layers(proposal)
    require(
        {"Cascade glass", "Cascade sprays", "Cascade frame", "Cascade pavers"} <= counts.keys(),
        "Missing Cascade geometry",
    )
    require(not layers(delta), "Cascade present in Today")
    if film.exists():
        require(layers(film) == counts, "Cascade differs between film and browser exports")
    print(f"Cascade: {len(pads)} sites on land, {len(counts)} Proposed layers, {sum(counts.values()):,} triangles")


def audit(folder=None, source=None):
    folder = folder or ROOT / "twin/public/data/seattle"
    source = source or ROOT / "runs/model3d/seattle-2080/input"
    plan = json.loads((folder / "seattle-plan.json").read_text())
    for path, digest in plan["sha256"].items():
        require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"Stale input {path}")
    proposal, delta = (folder / name for name in ("seattle-2080.glb", "seattle-today-delta.glb"))
    for path in (proposal, delta):
        require(
            document(path)[0]["extras"].get("modelId") == plan.get("modelId"),
            "Different physical model in " + str(path),
        )
    check_photos(proposal, plan)
    if plan.get("rainGrove"):
        proposal_doc, _ = document(proposal)
        grove_layers = {
            node["name"]
            for node in proposal_doc["nodes"]
            if node.get("extras", {}).get("phase") == "plan" and node["name"].startswith("Rain Grove ")
        }
        require(
            grove_layers == {"Rain Grove " + name for name in ("timber", "glazing", "lights", "skywalk", "climbers")},
            "Rain Grove geometry missing from citywide proposal",
        )
    key = plan["planId"]
    require(hashlib.sha256(json.dumps(plan["sha256"], sort_keys=True).encode()).hexdigest() == key, "Bad plan digest")
    project = Projector(32610, *plan["origin"])
    cells, _, summary, transform = read_plan(project)
    exported = {row[0]: dict(zip(plan["fields"], row, strict=True)) for row in plan["cells"]}
    require(len(exported) == len(cells), "Cell count differs")
    for c in cells:
        row = exported[c["id"]]
        require(
            row["held"] == c["held"]
            and row.get("grassland", False) == c["grassland"]
            and row["floors"] == c["floors"]
            and all(abs(row[k] - c[k]) <= 0.00051 for k in ("before", "after", "built")),
            "Stale cell " + c["id"],
        )
    b = dict(np.load(source / "buildings.npz"))
    coast = None
    if "coast" in plan["summary"]:
        from model3d.future_coast import Coast

        terrain = dict(np.load(source / "terrain.npz"))
        coast = Coast(terrain, plan["originUTM"])
        stats = plan["summary"]["coast"]
        require(coast.stats["surveySHA256"] == stats["surveySHA256"], "Stale shoreline")
        sent, received = stats["removedByCell"], stats["addedByCell"]
        require(abs(sum(sent.values()) - sum(received.values())) < 1e-6, "Waterfront capacity lost")
        require(
            stats["addedFloorM2"] * stats["residentialShare"] >= sum(sent.values()) * stats["floorM2PerPerson"],
            "Missing replacement floor area",
        )
        capacity = Counter()
        for i, n in plan["architecture"]["addedLevels"].items():
            r = dict(zip(plan["architecture"]["fields"], plan["architecture"]["buildings"][int(i)], strict=True))
            require(
                1 <= n <= 2 and r["levels"] <= 8 and coast.edge.query([r["x"], r["y"]])[0] >= 350,
                "Invalid inland addition",
            )
            source_id = r["source"]
            if source_id is None:
                rings = plan["architecture"]["infillFootprints"][i]
                plate = shapely.Polygon(rings[0], rings[1:])
            else:
                ring = b["xy"][b["start"][source_id] : b["start"][source_id + 1]]
                plate = max(parts(shapely.make_valid(shapely.Polygon(ring))), key=lambda p: p.area).simplify(0.65)
                plate = inset(plate, min(0.8, np.sqrt(plate.area) * 0.035))
            top = massing(plate, previous_height(plan["architecture"], i, r["height"]) - 3.2 * n, r["type"])[-1][0]
            capacity[r["cell"]] += n * top.area
        require(set(capacity) == set(received), "Housing ledger differs from built additions")
        # Infill outlines are stored to the nearest millimetre.
        require(abs(sum(capacity.values()) - stats["addedFloorM2"]) < 1, "Added floor area differs from geometry")
        for k, area in capacity.items():
            require(
                area * stats["residentialShare"] + 0.1 >= received[k] * stats["floorM2PerPerson"],
                "Insufficient added floor area in " + k,
            )
        print(
            f"Verified {sum(capacity.values()):,.1f} m² of added floor area in {len(capacity):,} receiving cells",
            flush=True,
        )
        for c in cells:
            k = c["id"]
            actual = exported[k]["coastResidents"]
            require(
                abs(actual - c["after"] + sent.get(k, 0) - received.get(k, 0)) < 0.00051 and actual >= 0,
                "Bad waterfront balance " + k,
            )
            require(k not in received or c["coastSafe"], "Unsuitable host " + k)
            c["coastResidents"] = actual
    records, ids, needle, families = architecture_records(plan["architecture"], cells, b, transform, project)
    print(
        f"Verified {len(cells):,} planning cells and {len(records):,} building records; reconstructing occupied plates",
        flush=True,
    )
    landmark_proxies = needle.copy()
    wheel = None
    if plan.get("harbour"):
        wheel = wheel_source(b)
        require(wheel == plan["harbour"]["wheelSource"], "Incorrect wheel substitution")
        for path, phases in [(proposal, ("shared", "plan")), (delta, ("today",))]:
            for phase in phases:
                count = sum(len(batch) for batch in triangles(path, key, "Elliott Bay", phase))
                require(count > 0 and count == plan["harbour"]["triangles"][phase], "Missing harbour geometry")
        if wheel is not None:
            landmark_proxies[wheel] = True
    held = {c["id"] for c in cells if c["held"]}
    inside = np.isin(ids, [c["id"] for c in cells])
    retained = retained_on_grassland(cells, b, ids, transform, project)
    shared_mask = (np.isin(ids, list(held)) | retained | ~inside) & ~landmark_proxies
    shared_mask[plan["architecture"].get("retiredContext", [])] = False
    shared_mask[plan["architecture"].get("portSources", [])] = True
    parcel_check = None
    repairs = plan["architecture"].get("parcels")
    if repairs is not None:
        from functools import partial
        from model3d.future_space import retained_shapes

        adjusted = plan["architecture"].get("proportions", {}).get("retained", {})
        outlines = dict(repairs["retained"])
        for index in adjusted:
            i = int(index)
            if index not in outlines:
                ring = b["xy"][b["start"][i] : b["start"][i + 1]]
                poly = shapely.Polygon(ring)
                outlines[index] = (poly if poly.is_valid else poly.buffer(0)).__geo_interface__
        repairs = dict(repairs, retained=outlines)
        changed = [int(i) for i in repairs["retained"]]
        require(shared_mask[changed].all(), "Refitted a non-retained original")
        shared_mask[changed] = False
        check_replacements(plan["architecture"], records, cells, b, coast)
        parcel_check = partial(
            check_parcels, retained=retained_shapes(b, ~shared_mask), repairs=repairs, proposal=proposal, key=key
        )
    stacks = {} if "proportions" in plan["architecture"] else None
    expected = expected_projection(plan["architecture"], records, b, wheel, coast, parcel_check, stacks)
    if stacks is not None:
        from model3d.check_proportions import audit_heights

        audit_heights(plan, records, cells, stacks, repairs["retained"], b, ids, coast, terrain, proposal, triangles)
        del stacks
    grassland = grassland_cells(cells, transform, project)
    if len(grassland):
        shapely.prepare(expected)
        overlap = grassland[shapely.intersects(expected, grassland)]
        area = float(shapely.area(shapely.intersection(overlap, expected)).sum())
        require(area == 0, f"Rebuilt footprints overlap grassland cells by {area} m²")
        print(f"Checked {len(grassland):,} grassland cells, rebuilt footprint overlap {area} m²", flush=True)
    print(f"Expected occupied projection: {expected.area:.2f} m²; checking browser roof triangles", flush=True)
    roofs = check_new_roofs(proposal, key, expected)
    print(f"Browser projected-roof mismatch: {roofs[2]:.4f} m²; checking original walls", flush=True)
    shared_edges = original_edges(b, shared_mask)
    today_edges = original_edges(b, ~shared_mask & ~landmark_proxies)
    actual_shared = exported_edges(proposal, key, "shared")
    require(
        np.array_equal(actual_shared, shared_edges), "Shared original fabric differs from heritage/outside boundary"
    )
    require(
        np.array_equal(exported_edges(delta, key, "today"), today_edges), "Today original fabric missing or duplicated"
    )
    film = folder / "seattle-2080-film.glb"
    if plan["summary"].get("cascade"):
        check_cascade(plan, source, proposal, delta, film, coast)
    if film.exists():
        film_doc, _ = document(film)
        require(film_doc["extras"]["planId"] == key, "Film and browser plans differ")
        require(
            film_doc["extras"]["summary"]["architecture"] == plan["architecture"]["summary"],
            "Film and browser building summaries differ",
        )
        require(film_doc["extras"].get("modelId") == plan.get("modelId"), "Film physical model differs")

        def roof_digest(path):
            digest = hashlib.sha256()
            for name in NEW_ROOFS:
                digest.update(name.encode())
                for batch in triangles(path, key, name, "plan"):
                    digest.update(np.ascontiguousarray(batch, dtype="<f4").tobytes())
            return digest.hexdigest()

        # Film only adds floor rims and equipment: occupied roofs themselves
        # are byte-identical. Prove that directly instead of repeating GEOS's
        # multi-million-triangle spatial union on the same geometry.
        require(
            roof_digest(film) == roof_digest(proposal),
            "Film occupied roof triangles differ from audited browser geometry",
        )
        print(
            f"Verified {len(shared_edges):,} Shared and {len(today_edges):,} Today wall edges; film roofs byte-identical",
            flush=True,
        )
    print(key, summary)
    print(f"{len(cells)} immutable planning cells; {len(records)} rebuilt buildings; {dict(families)}")
    print(f"{roofs[0]} roof triangles, {roofs[1]:.2f} m² projected union, spatial mismatch {roofs[2]:.4f} m²")
    print(
        f"{sum(r['area'] for r in records):.2f} m² summed illustrative footprint; rounded sum minus snapped union {sum(r['area'] for r in records) - expected.area:.2f} m²"
    )
    print(
        f"{len(shared_edges)} retained original wall edges; {len(today_edges)} Today edges; {int((~inside).sum())} outside-boundary rings"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    audit(args.folder, args.input)
