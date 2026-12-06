"""Verify Seattle roof heights, buildable width and replacement floor capacity."""

from collections import Counter

import numpy as np
import shapely as g
from shapely.geometry import shape

from model3d import future_city, prep
from model3d.future_plan import require
from model3d.future_proportions import STOREY, capacity_loss, envelope, high_ground, limit, width


def check_caps(plates, tops, proposal, key, layer, triangles):
    """Match an actual horizontal roof triangle at the expected elevation of each building."""
    if not len(plates):
        return
    index = g.STRtree(plates)
    seen = np.zeros(len(plates), bool)
    for batch in triangles(proposal, key, layer, "plan"):
        flat = batch[np.ptp(batch[:, :, 1], axis=1) < 0.001]
        centres = flat.astype(float).mean(axis=1)
        i, j = index.query(g.points(centres[:, 0], -centres[:, 2]), predicate="within")
        seen[j[np.abs(centres[i, 1] - tops[j]) < 0.003]] = True
    require(seen.all(), f"{sum(~seen)} missing {layer} at expected height, first indices {np.flatnonzero(~seen)[:5]}")


def balance(data, lost, available):
    used, covered = Counter(), Counter()
    for key, i, area, _ in data["transfers"]:
        require(area > 0 and str(i) in available, "Unbacked height transfer")
        used[str(i)] += area
        covered[key] += area
    require(covered.keys() == data["lostByCell"].keys(), "Missing height transfers")
    for key, area in data["lostByCell"].items():
        require(abs(covered[key] - area) < 1e-5, "Height transfer shortfall " + key)
    require(set(used) == set(available), "Unallocated replacement storeys")
    require(all(used[i] <= available[i] + 0.1 for i in used), "Replacement roof counted twice")
    # Reconstructed sidecar heights and infill vertices have millimetre precision.
    error = sum(abs(lost[k] - data["lostByCell"].get(k, 0)) for k in lost.keys() | data["lostByCell"].keys())
    require(error < max(1, sum(lost.values()) * 0.001), f"Reconstructed lost floor area differs by {error} m²")
    require(sum(available.values()) >= sum(lost.values()), "Citywide replacement shortfall")


def audit_heights(plan, records, cells, stacks, outlines, b, ids, coast, terrain, proposal, triangles):
    data = plan["architecture"]["proportions"]
    lookup = {c["id"]: c for c in cells}
    surface = future_city.Surface(terrain, [], prep.UP)
    coast.grade(terrain, surface)
    towers = {t["source"]: t for t in plan["summary"]["cascade"]["towers"]}
    plates = [t[0][0] for t in stacks.values()]
    ground = high_ground(plates, surface)
    widths = width([p for tiers in stacks.values() for p, _, _ in tiers])
    lost, available = Counter(), {}
    tops = []
    start = 0
    for j, (i, tiers) in enumerate(stacks.items()):
        r = records[i]
        cell = lookup[r["cell"]]
        prior = tiers[-1][2]
        w = widths[start : start + len(tiers)]
        start += len(tiers)
        plinth = max(0.0, ground[j] - r["base"])
        cap = envelope(tiers, w, plinth, r["type"] in ("Point tower", "Sky garden") and prior >= 75)
        require(r["height"] <= cap + 0.025, f"Height envelope exceeded at {i}")
        n = data["added"].get(str(i), 0)
        if n:
            require(n in (1, 2) and r["levels"] <= 8 and w[0] >= 8.98 and w[-1] >= 7.98, "Narrow replacement site")
            require(cell["coastSafe"] and cell["coastResidents"] > 0, "Unsafe replacement site")
            require(coast.edge.query([r["x"], r["y"]])[0] >= 350, "Replacement inside shoreline exclusion")
            require(abs(r["height"] - prior - n * STOREY) < 0.002, "Missing replacement storey")
            require(tiers[-1][0].area >= 84.9, "Replacement roof below minimum area")
            available[str(i)] = n * tiers[-1][0].area
        elif str(i) in data["original"]:
            require(r["height"] < prior, "Expected a lower roof")
            fitted = [(p, lo, min(hi, r["height"])) for p, lo, hi in tiers if lo < r["height"] - 0.001]
            if cell["coastResidents"]:
                lost[r["cell"]] += capacity_loss(tiers, fitted, w[0])
        elif w[0] < 3 and cell["coastResidents"]:
            lost[r["cell"]] += capacity_loss(tiers, [], w[0])
        top = r["base"] + r["height"]
        if r["source"] in towers:
            tower = towers[r["source"]]
            require(abs(tower["base"] + tower["height"] - top) < 0.003, "Wrong Cascade roof")
            require(tower["height"] <= 9 * 2 * tower["radius"] * 0.76 * 0.88 + 0.01, "Slender Cascade shaft")
            top = tower["base"]
        tops.append(top)
    check_caps(plates, np.array(tops), proposal, plan["planId"], "Rebuilt roofs", triangles)
    adjusted = data["retained"]
    shapes = [shape(outlines[k]) for k in adjusted]
    bases = high_ground(shapes, surface)
    for k, p, z, w in zip(adjusted, shapes, bases, width(shapes)):
        i = int(k)
        top = adjusted[k]
        require(top < b["top"][i] and top <= max(z, b["base"][i]) + limit(w) + 0.01, "Invalid retained height")
        if lookup.get(ids[i], {}).get("coastResidents"):
            lost[ids[i]] += p.area * np.ceil((float(b["top"][i]) - top) / STOREY)
    check_caps(shapes, np.array(list(adjusted.values())), proposal, plan["planId"], "Fitted roofs", triangles)
    balance(data, lost, available)
    stats = plan["summary"]["architecture"]["proportions"]
    require(
        stats["extended"] == len(available)
        and stats["lowered"] == len(data["original"]) - len(available)
        and stats["retainedLowered"] == len(adjusted)
        and stats["extraStoreys"] == sum(data["added"].values())
        and abs(stats["lostFloorM2"] - sum(data["lostByCell"].values())) < 0.01
        and abs(stats["addedFloorM2"] - sum(available.values())) < max(0.01, sum(available.values()) * 1e-5),
        "Height summary differs from the checked allocations",
    )
    print(
        f"Verified {len(plates):,} rebuilt and {len(shapes):,} adjusted retained roof elevations. "
        f"Reconstructed {sum(lost.values()):,.1f} m² lost and {sum(available.values()):,.1f} m² replaced.",
        flush=True,
    )
