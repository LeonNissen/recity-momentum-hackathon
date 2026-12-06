"""Illustrative district finishes and shallow architectural detail, independent of massing.

The material adapter keeps future_materials' albedo/ORM/normal contract. Texture
relief and window masks come from that library; pale, tintable wall albedo avoids
multiplying every district colour by the same orange brick photograph.
"""

from collections import Counter
from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image
from shapely.geometry.polygon import orient

from model3d.future_materials import maps as base_maps

# name, source texture, sRGB colour. Seven finishes, three construction treatments
# each; all reuse the existing three-map physically based material pipeline.
FINISHES = (
    ("Warm brick", "brick", 0xC38772),
    ("Pale render", "siding", 0xF1EDE2),
    ("Timber", "siding", 0xC3A16E),
    ("Dark metal", "curtain wall", 0x768893),
    ("Glass", "curtain wall", 0xC2DFE3),
    ("Green facade", "siding", 0x9DB39B),
    ("Coloured accents", "siding", 0x99AFC9),
)
TREATMENTS = ("recessed bays", "balcony ribbons", "vertical screens")
SURFACES = {"Rebuilt palette " + name: ("2080 " + name, 12) for name, _, _ in FINISHES}
SURFACES.update({"Rebuilt reveals": ("cladding", 8), "Rebuilt shopfronts": ("glazing", 8),
                 "Rebuilt living screens": ("meadow", 8)})

# Staggered, jittered design districts, unrelated to solver cells or residents.
# Their 1.4 km grain reads from skyline distance; each allows all seven finishes.
WEIGHTS = (
    (10, 45, 15, 5, 5, 15, 5),
    (5, 18, 45, 7, 5, 15, 5),
    (40, 25, 8, 7, 5, 5, 10),
    (5, 20, 7, 20, 33, 5, 10),
    (5, 20, 15, 5, 5, 40, 10),
    (5, 30, 10, 10, 10, 10, 25),
)


def district(x, y):
    """Nearest jittered centre; no rectangular colour boundary at a plan cell."""
    ix, iy = int(np.floor(x / 1400)), int(np.floor(y / 1400))
    nearest = None
    for a in range(ix - 1, ix + 2):
        for b in range(iy - 1, iy + 2):
            h = (a * 73856093 ^ b * 19349663) & 0xFFFFFFFF
            cx = (a + 0.2 + (h % 601) / 1000) * 1400
            cy = (b + 0.2 + ((h >> 10) % 601) / 1000) * 1400
            candidate = ((x - cx) ** 2 + (y - cy) ** 2, a, b, h % len(WEIGHTS))
            if nearest is None or candidate < nearest:
                nearest = candidate
    _, a, b, theme = nearest
    return f"d{a}:{b}", theme


def finish_for(poly, family, seed):
    x, y = poly.centroid.coords[0]
    key, theme = district(x, y)
    weights = list(WEIGHTS[theme])
    if family in ("Point tower", "Sky garden"):
        weights = [2, 15, 2, 20, 48, 8, 5]
    elif family == "Timber row":
        weights[2] += 22
    # Mixing a street-block hash with parcel seed keeps runs stable while
    # retaining the district's weighted finish mix.
    block = int(np.floor(x / 120)) * 1171 ^ int(np.floor(y / 120)) * 2909
    draw = ((seed * 2654435761) ^ (block * 2246822519)) & 0xFFFFFFFF
    n = draw % sum(weights)
    index = 0
    while n >= weights[index]:
        n -= weights[index]
        index += 1
    name, _, tint = FINISHES[index]
    delta = (draw >> 16) % 15 - 7
    rgb = [max(0, min(255, ((tint >> shift) & 255) + delta)) for shift in (16, 8, 0)]
    color = rgb[0] << 16 | rgb[1] << 8 | rgb[2]
    treatment = (draw >> 8) % 3
    roof = (0x899792, 0xCAD0C6, 0x637D83, 0x6D8491, 0x9BB9BF, 0x7E9E85, 0xA8B4C0)[index]
    garden = (0x829E83, 0xB7C3AB, 0x6F977D, 0x8AADA0, 0x98B5AC, 0x66936E, 0x9CAFA2)[index]
    return dict(name="Rebuilt palette " + name, family=name, color=color, treatment=treatment,
                district=key, roof=roof, garden=garden)


@lru_cache(maxsize=None)
def material_maps(kind):
    """Use Florian's ORM/normal maps, adapting wall albedo without tinting windows orange."""
    match = next((source for name, source, _ in FINISHES if kind == "2080 " + name), None)
    if match is None:
        return base_maps(kind)
    albedo, orm, normal = base_maps(match)
    a = np.array(Image.open(BytesIO(albedo)).convert("RGB"), dtype=float)
    # The shared texture's ORM channels identify glazing independent of colour.
    rough = np.array(Image.open(BytesIO(orm)))[:, :, 1]
    wall = rough > 120
    luminance = a.mean(axis=2)
    neutral = np.clip(luminance * 0.26 + 191, 0, 252)
    a[wall] = np.repeat(neutral[:, :, None], 3, axis=2)[wall]
    # Window colours remain blue-grey; their real normals, frames and blinds stay.
    buf = BytesIO()
    Image.fromarray(a.astype("u1")).save(buf, format="JPEG", quality=91)
    return buf.getvalue(), orm, normal


def audit(buildings):
    counts, treatments, districts = Counter(), Counter(), {}
    for tiers, _, _, family, seed in buildings:
        finish = finish_for(tiers[0][0], family, seed)
        counts[finish["family"]] += 1
        treatments[finish["family"] + " / " + TREATMENTS[finish["treatment"]]] += 1
        districts.setdefault(finish["district"], Counter())[finish["family"]] += 1
    total = len(buildings)
    return dict(
        buildings=total, families=dict(counts), treatments=dict(treatments),
        treatmentCount=len(treatments), shares={k: round(v / max(1, total), 6) for k, v in counts.items()},
        districts={k: dict(v) for k, v in districts.items()},
        interpretation="Illustrative finish districts; no planning or administrative boundaries",
    )


def facade(mesh, tiers, base, height, family, seed, finish, detail):
    """Bounded detail: roof fascia, deep bays, balcony lips and a glazed shop base.

    Geometry is decoration only. Occupied caps stay in the architecture module,
    so independent footprint/roof audits do not count a balcony as living area.
    Browser has at most two street faces and three balcony levels per building.
    """
    poly = orient(tiers[0][0])
    ring = np.asarray(poly.exterior.coords)[:-1]
    delta = np.roll(ring, -1, axis=0) - ring
    lengths = np.linalg.norm(delta, axis=1)
    trim = 0xDDE1DC if finish["family"] != "Pale render" else 0xA8B5B6

    def quad(name, points, color):
        v = np.asarray(points)
        mesh.mesh(name, v, [[0, 1, 2], [0, 2, 3]], color, v[:, [0, 2]] / 8)

    def panel(a, b, normal, depth, lo, hi, color, name="Rebuilt reveals"):
        a, b = a + normal * depth, b + normal * depth
        quad(name, [[*a, lo], [*b, lo], [*b, hi], [*a, hi]], color)

    # Vertical fascia has no new horizontal roof projection, and catches light
    # at the roofline even on the small houses without expensive window meshes.
    top_poly, _, hi = tiers[-1]
    mesh.walls("Rebuilt reveals", top_poly, base + hi - 0.22, base + hi + 0.12, trim)
    if height < 8 or poly.area < 140:
        return
    edges = np.argsort(-lengths, kind="stable")[:2 if detail == "browser" else 4]
    for edge in edges:
        span = lengths[edge]
        if span < 7:
            continue
        a, direction = ring[edge], delta[edge] / span
        normal = np.array([direction[1], -direction[0]])
        if finish["family"] == "Green facade":
            for t in (0.21, 0.68):
                left = a + direction * span * t
                right = left + direction * min(1.4, span * 0.08)
                panel(left, right, normal, 0.16, base + max(1, tiers[0][2] - 3.1),
                      base + tiers[0][2] - 0.25, 0x668A68, "Rebuilt living screens")
        # Two measured bays are enough for the street-scale cue. No added
        # subdivisions on curved landmark facades or on tiny parcel edges.
        bays = min(2 if detail == "browser" else 5, int(span // 5))
        width = min(3.3, (span - 2) / max(1, bays) * 0.72)
        for j in range(bays):
            mid = a + direction * span * (j + 1) / (bays + 1)
            left, right = mid - direction * width / 2, mid + direction * width / 2
            # Shopfront at the original wall, under a projecting canopy; the
            # wall behind the glass is opaque, preserving occlusion and audits.
            if family in ("Mixed-use podium", "Courtyard block"):
                panel(left, right, normal, 0.035, base + 0.45, base + 2.8, 0x6F9DA8, "Rebuilt shopfronts")
                p, q = left + normal * 0.65, right + normal * 0.65
                quad("Rebuilt reveals", [[*left, base + 3], [*right, base + 3],
                                      [*q, base + 3.08], [*p, base + 3.08]], finish["color"])
            if seed % 3 == 0 and detail == "browser":
                continue
            # Detail stays on the actual lower tier: no floating balcony above
            # a setback. Film adds levels without changing occupied massing.
            limit = min(tiers[0][2] - 1, height - 1)
            levels = np.arange(3.5, limit, 6.4 if detail == "browser" else 3.2)
            if detail == "browser":
                levels = levels[:3]
            for z in levels:
                lo, hi = base + z, min(base + z + 2.2, base + tiers[0][2] - 0.2)
                if hi <= lo:
                    continue
                if finish["treatment"] == 1:
                    p, q = left + normal * 0.85, right + normal * 0.85
                    quad("Rebuilt reveals", [[*left, lo], [*right, lo], [*q, lo], [*p, lo]], trim)
                    panel(left, right, normal, 0.85, lo, lo + 0.24, trim)
                    panel(left, right, normal, 0.85, lo + 0.85, lo + 1.03, 0x738D8E)
                    for end, outer in ((left, p), (right, q)):
                        quad("Rebuilt reveals", [[*end, lo], [*outer, lo], [*outer, lo + 1.03],
                                              [*end, lo + 1.03]], trim)
                elif finish["treatment"] == 2:
                    panel(left, right, normal, 0.04, lo, hi, 0x8BB5BD, "Rebuilt shopfronts")
                    for t in (0.05, 0.50, 0.95):
                        inner = left + (right - left) * t
                        outer = inner + normal * 0.55
                        quad("Rebuilt reveals", [[*inner, lo], [*outer, lo], [*outer, hi], [*inner, hi]], trim)
                        panel(inner, inner + direction * 0.10, normal, 0.55, lo, hi, trim)
                else:
                    # Glass sits 0.24 m behind the proud frame: actual side
                    # returns give parallax, rather than a second flat grid.
                    panel(left, right, normal, 0.04, lo, hi, 0x8BB5BD, "Rebuilt shopfronts")
                    for end, sign in ((left, -1), (right, 1)):
                        outer = end + direction * sign * 0.16
                        p, q = end + normal * 0.28, outer + normal * 0.28
                        quad("Rebuilt reveals", [[*end, lo], [*p, lo], [*p, hi], [*end, hi]], trim)
                        quad("Rebuilt reveals", [[*p, lo], [*q, lo], [*q, hi], [*p, hi]], trim)
                    panel(left, right, normal, 0.28, hi, hi + 0.16, trim)
