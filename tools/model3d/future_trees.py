"""Multi-angle, alpha-tested tree impostors for city-scale canopy."""

from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt


def crowns(xy, base, height, radius, angle, broad, palette, emit, name):
    # Three intersecting elevations and one overhead crown keep a silhouette
    # from street level to the map view without modelling each leaf or needle.
    slices = []
    for azimuth in (0, np.pi / 3, 2 * np.pi / 3):
        a = angle + azimuth
        side = np.stack([np.cos(a), np.sin(a)], 1) * radius[:, None]
        corners = xy[:, None] + side[:, None] * np.array([-1, 1, 1, -1])[None, :, None]
        slices.append(np.dstack([corners, base[:, None] + height[:, None] * [0, 0, 1, 1]]))
    axis = np.stack([np.cos(angle), np.sin(angle)], 1) * radius[:, None] * 0.85
    other = np.stack([-axis[:, 1], axis[:, 0]], 1)
    cap = (
        xy[:, None]
        + axis[:, None] * np.array([-1, 1, 1, -1])[None, :, None]
        + other[:, None] * np.array([-1, -1, 1, 1])[None, :, None]
    )
    slices.append(np.dstack([cap, base[:, None] + height[:, None] * [0.57, 0.60, 0.66, 0.63]]))
    v = np.stack(slices, axis=1).reshape(-1, 3)
    q = np.arange(len(v)).reshape(-1, 4)
    f = q[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    # Warm/cool variation per instance, with most of the foliage colour in the atlas.
    color = np.clip(126 + 0.86 * palette.astype(float), 0, 255).astype("u1")
    emit(name, v, f, np.repeat(color, 16, axis=0))


def canopy_uv(v):
    trees = v.reshape(-1, 4, 4, 3)
    diameter = np.linalg.norm(trees[:, 0, 1] - trees[:, 0, 0], axis=1)
    height = trees[:, 0, 2, 2] - trees[:, 0, 1, 2]
    column = (diameter < 0.65 * height).astype(float)
    coords = np.empty((len(trees), 4, 4, 2), dtype="f4")
    coords[:, :, :, 0] = (column[:, None, None] + np.array([0.002, 0.998, 0.998, 0.002])) * 0.5
    coords[:, :, :, 1] = (np.array([0, 0, 0, 1])[None, :, None] + np.array([0.998, 0.998, 0.002, 0.002])) * 0.5
    return coords.reshape(-1, 2)


@lru_cache(maxsize=1)
def foliage_atlas():
    size = 512
    rng = np.random.default_rng(219)
    atlas = Image.new("RGBA", (size * 2, size * 2))
    for pine in (False, True):
        for overhead in (False, True):
            im = Image.new("RGBA", (size, size))
            draw = ImageDraw.Draw(im)
            if not overhead:
                draw.polygon([(250, 505), (257, 504), (260, 180), (254, 135)], fill=(98, 88, 71, 255))
            clusters = []
            if not pine or overhead:
                for j in range(94 if not pine else 125):
                    a = rng.uniform(-np.pi, np.pi)
                    r = np.sqrt(rng.random())
                    h = rng.uniform(-1, 1)
                    cx = 255 + 191 * r * np.cos(a)
                    cy = (255 if overhead else 201) + (190 if overhead else 150) * r * np.sin(a)
                    size_clump = rng.uniform(18, 41) * (1.05 - 0.21 * r)
                    if not overhead:
                        draw.line(
                            [(255, 414), (int((cx + 255) / 2), int(cy + 54)), (int(cx), int(cy))],
                            fill=(103, 97, 75, 255),
                            width=4,
                        )
                    clusters.append((cy + h * 55, cx, cy, size_clump, 1.0))
            else:
                for tier in range(18):
                    y = 24 + tier * 21
                    half = 8 + tier * 10.9
                    for a in np.arange(11) * 2 * np.pi / 11 + rng.uniform(0, 2 * np.pi):
                        x = 256 + half * np.cos(a) * rng.uniform(0.82, 1.1)
                        tip = y + 17 * np.sin(a) + rng.uniform(-9, 8)
                        draw.line([(256, y - 12), (int(x), int(tip))], fill=(76, 83, 65, 255), width=3)
                        for t in np.linspace(0.18, 1, 5):
                            clusters.append(
                                (
                                    y + np.sin(a) * 13,
                                    256 + (x - 256) * t,
                                    y + (tip - y) * t,
                                    7 + 12 * t + tier * 0.4,
                                    0.48,
                                )
                            )
            for depth, cx, cy, r, slender in sorted(clusters):
                lum = rng.uniform(0.84, 1.10) * (1.08 - 0.17 * cy / 512)
                base = np.array([99, 129, 72] if not pine else [70, 108, 85])
                for _ in range(130 if not pine or overhead else 24):
                    a = rng.uniform(0, 2 * np.pi)
                    rr = np.sqrt(rng.random())
                    x, y = cx + r * rr * np.cos(a), cy + r * rr * np.sin(a) * slender
                    shine = lum * (
                        1.03 - 0.24 * rr + 0.19 * (-np.sin(a) - 0.55 * np.cos(a)) * rr + rng.uniform(-0.17, 0.15)
                    )
                    col = tuple(np.uint8(np.clip(base * shine, 0, 255))) + (255,)
                    w = rng.uniform(1.7, 5.1)
                    draw.ellipse((x - w, y - w * 0.66, x + w, y + w * 0.66), fill=col)
            # Extend edge colours into transparent texels so distant mip levels stay green.
            rgba = np.asarray(im).copy()
            empty = rgba[:, :, 3] == 0
            nearest = distance_transform_edt(empty, return_distances=False, return_indices=True)
            rgba[:, :, :3] = rgba[nearest[0], nearest[1], :3]
            atlas.paste(Image.fromarray(rgba), (int(pine) * size, int(overhead) * size))
    out = BytesIO()
    atlas.save(out, format="PNG")
    return out.getvalue()
