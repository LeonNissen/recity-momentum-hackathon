"""Tileable illustration materials for Seattle 2080. The GLB embeds every image."""

from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

# Width of one planar texture repeat in metres. Architecture and roads supply local UVs.
SURFACES = {
    "Low-rise facades": ("brick", 12),
    "Office facades": ("curtain wall", 12),
    "Residential siding": ("siding", 12),
    "Utility walls": ("cladding", 8),
    "Shingle roofs": ("shingles", 3.6),
    "Fitted roofs": ("roof", 13),
    "Seattle roofs": ("roof", 13),
    "Mechanical penthouses": ("cladding", 6),
    "Homes": ("cedar", 6),
    "Brick apartments": ("brick", 12),
    "Timber apartments": ("siding", 12),
    "Reed banks": ("meadow", 12),
    "Apartment fronts": ("curtain wall", 12),
    "Roof terraces": ("cedar", 5),
    "Facades": ("glazing", 8),
    "Roof gardens": ("meadow", 16),
    "Solar": ("photovoltaic", 3.5),
    "Ground": ("ground", 42),
    "Original ground": ("ground", 42),
    "Plan ground": ("meadow", 42),
    "Park trails": ("gravel", 5),
    "Paths": ("gravel", 5),
    "Greenways": ("gravel", 5),
    "Streets": ("asphalt", 10),
    "Street links": ("asphalt", 10),
    "Rail repairs": ("track", 5),
    "Local streets in project cells": ("asphalt", 10),
    "Arterials": ("marked asphalt", 12),
    "Rail": ("track", 5),
    "Lakes and Sound": ("water", 38),
    "Proposed lakes": ("water", 38),
    "Proposed water": ("water", 38),
    "Sound beyond city": ("water", 38),
    "Ponds": ("pond", 15),
    "Canals": ("pond", 15),
    "Marsh": ("pond", 15),
}


@lru_cache(maxsize=None)
def maps(kind):
    """RGB albedo, roughness/metalness and tangent-space relief, all periodic."""
    n = 512
    rng = np.random.default_rng(2080 + sum(map(ord, kind)))
    y, x = (np.indices((n, n)) + 0.5) / n
    grain = rng.standard_normal((n, n))

    def noise(sigma):
        a = gaussian_filter(rng.standard_normal((n, n)), sigma, mode="wrap")
        return a / max(0.001, a.std())

    mottling = noise(17)
    flecks = noise(2)

    def solid(color):
        return np.broadcast_to(color, (n, n, 3)).astype(float).copy()

    height = np.zeros_like(x)
    rough = np.full_like(x, 0.83)
    metal = np.zeros_like(x)
    albedo = solid([221, 219, 213])
    if kind in ("brick", "curtain wall", "siding"):
        # Four different floors and six bays per tile. Blinds, glazing and lit interiors
        # vary by window. Framing and relief follow the same masks as the finish.
        bx, by = (x * 6).astype(int), (y * 4).astype(int)
        u, v = x * 6 % 1, y * 4 % 1
        modern = kind == "curtain wall"
        left, top, bottom = (0.025, 0.06, 0.84) if modern else (0.14, 0.17, 0.79)
        courses = (y * 116).astype(int)
        mortar = (y * 116 % 1 < 0.10) | ((x * 55 + courses % 2 * 0.5) % 1 < 0.065)
        if kind == "brick":
            albedo = solid([200, 177, 155])
            albedo[mortar] = [225, 216, 197]
        elif kind == "siding":
            albedo = solid([196, 204, 198])
            albedo *= (0.87 + 0.13 * (y * 76 % 1))[..., None]
        else:
            albedo = solid([106, 128, 140])
            albedo[(v > 0.9) | (v < 0.026)] = [189, 197, 193]
        frame = (u > left) & (u < 1 - left) & (v > top) & (v < bottom)
        pane = (u > left + 0.026) & (u < 1 - left - 0.026) & (v > top + 0.035) & (v < bottom - 0.034)
        albedo[frame] = [71, 77, 76]
        ref = 0.68 + 0.28 * (1 - v) + 0.10 * mottling + rng.uniform(-0.13, 0.13, (4, 6))[by, bx]
        glass = solid([109, 151, 168] if modern else [94, 125, 135]) * ref[..., None]
        warm = rng.random((4, 6))[by, bx] > 0.90
        glass[warm] = [194, 165, 123]
        shade = v < rng.uniform(-0.35, 0.65, (4, 6))[by, bx]
        glass[shade] = np.array([171, 178, 171]) * (0.82 + 0.12 * (y[shade] * 124 % 1))[:, None]
        albedo[pane] = glass[pane]
        albedo[pane & (np.abs(u - 0.50) < 0.014)] = [89, 98, 98]
        sill = (u > left - 0.027) & (u < 1 - left + 0.027) & (v >= bottom) & (v < bottom + 0.038)
        albedo[sill] = [219, 213, 195]
        height[frame], height[pane], height[sill] = -2, -4, 2
        rough[pane], metal[pane] = 0.22, 0.34
    elif kind == "shingles":
        row = (y * 16).astype(int)
        tile = (x * 9 + (row % 2) * 0.5) % 1
        shade = 0.94 + 0.08 * (y * 16 % 1) + 0.015 * grain
        shade[(tile < 0.02) | (y * 16 % 1 < 0.055)] *= 0.66
        albedo = solid([196, 196, 193]) * shade[..., None]
        height = (y * 16 % 1) * 1.4
    elif kind in ("cedar", "cladding", "glazing", "photovoltaic", "roof"):
        if kind in ("cladding", "cedar"):
            seam = x * (22 if kind == "cedar" else 13) % 1
            albedo = solid([221, 203, 180] if kind == "cedar" else [205, 211, 210])
            albedo += (noise((15, 1.2)) * 6)[..., None]
            albedo[seam < 0.065] *= 0.61
            height[seam < 0.065] = -1.5
        elif kind == "roof":
            seam = (x * 5 % 1 < 0.025) | ((y * 2 + (x * 5).astype(int) % 2 * 0.5) % 1 < 0.014)
            albedo = solid([198, 204, 202])
            albedo[seam] *= 0.72
            height[seam] = 1.5
            albedo += (mottling * 6 + flecks * 2)[..., None]
        else:
            solar = kind == "photovoltaic"
            albedo = solid([134, 169, 193] if solar else [189, 214, 222])
            albedo += (mottling * 6 + 9 * np.cos(2 * np.pi * (x - y)))[..., None]
            bars = (x * (4 if solar else 3) % 1 < 0.045) | (y * (4 if solar else 1) % 1 < 0.035)
            albedo[bars] = [236, 236, 225] if solar else [95, 107, 110]
            height[bars] = 1.1
            rough[:], metal[:] = (0.26, 0.43) if solar else (0.22, 0.36)
    elif kind in ("water", "pond"):
        waves = noise((2.2, 11)) * 0.46 + noise((1.1, 6)) * 0.22 + noise((7, 19)) * 0.34
        height = waves * (7 if kind == "water" else 3)
        albedo = solid([196, 211, 210]) + (waves * 10 + mottling * 4)[..., None]
        rough[:] = (0.29 if kind == "water" else 0.52) + 0.035 * waves
    elif kind in ("asphalt", "marked asphalt", "track"):
        albedo = solid([114, 119, 120]) + (4 * mottling + 5 * grain)[..., None]
        height = flecks * 0.24
        if kind == "marked asphalt":
            stripe = (abs(x - 0.5) < 0.010) | (abs(x - 0.030) < 0.007) | (abs(x - 0.97) < 0.007)
            albedo[stripe] = [195, 191, 170]
            albedo[(abs(x - 0.5) < 0.010)] = [214, 182, 113]
            albedo[(abs(abs(x - 0.5) - 0.235) < 0.007) & (y < 0.33)] = [209, 209, 193]
        elif kind == "track":
            albedo[:] = solid([137, 133, 124]) + (13 * grain)[..., None]
            albedo[(y * 8 % 1 < 0.33) & (abs(x - 0.5) < 0.36)] = [97, 84, 73]
            rails = abs(abs(x - 0.5) - 0.218) < 0.014
            albedo[rails] = [202, 203, 194]
            metal[rails], rough[rails] = 0.72, 0.38
    else:
        relief = 8 * mottling + 6 * noise(6) + 6 * flecks + 4 * grain
        albedo = solid([213, 215, 193] if kind == "meadow" else [224, 224, 216])
        albedo += relief[..., None]
        height = flecks * 0.42
    if kind not in ("water", "pond"):
        albedo += (grain * 1.7)[..., None]
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    normal = np.stack([-dx, dy, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    orm = np.stack([np.ones_like(x), np.clip(rough, 0, 1), metal], -1)

    def encode(a, fmt):
        buf = BytesIO()
        Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(buf, format=fmt, quality=91)
        return buf.getvalue()

    return encode(albedo, "JPEG"), encode(orm * 255, "PNG"), encode((normal + 1) * 127.5, "PNG")
