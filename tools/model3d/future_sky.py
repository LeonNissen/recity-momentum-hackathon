"""Bake a seamless afternoon sky for the viewer and its reflection environment."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates


def sky(path):
    w, h = 2048, 1024
    lat = (0.5 - (np.arange(h)[:, None] + 0.5) / h) * np.pi
    lon = ((np.arange(w)[None, :] + 0.5) / w - 0.5) * 2 * np.pi
    up = np.broadcast_to(np.sin(lat), (h, w))
    east, south = np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon)
    light = np.array([-0.69, 0.62, 0.37])
    sun = np.clip(east * light[0] + up * light[1] + south * light[2], 0, 1)
    z = np.maximum(0, up)
    grad = z**0.54
    color = np.array([222, 220, 199]) + grad[..., None] * np.array([-146, -84, -31])
    color += (sun**6)[..., None] * np.array([32, 19, 2])
    # Two wind-sheared cloud decks recede to the geometric horizon in every direction.
    rng = np.random.default_rng(227)
    floor = np.maximum(0.012, z)
    px, py = east / floor, south / floor

    def field(scale, stretch, seed_offset):
        noise = gaussian_filter(rng.standard_normal((512, 512)), 2.6, mode="wrap")
        noise /= noise.std()
        return map_coordinates(noise, [py * scale / stretch + seed_offset, px * scale + 91], order=1, mode="grid-wrap")

    coarse = field(9, 2.4, 125)
    clouds = coarse + 0.55 * field(22, 2, 233) + 0.24 * field(64, 1.7, 35) + 0.10 * field(170, 1.3, 50)
    density = np.clip((clouds - 0.12) * 0.7, 0, 1) * np.clip(z * 13, 0, 1)
    wisps = np.clip((field(20, 6, 270) + 0.35 * field(60, 6, 50) - 0.4) * 0.22, 0, 0.48) * np.clip(z * 5, 0, 1)
    color += wisps[..., None] * (np.array([220, 224, 223]) - color)
    lightness = np.clip(0.45 + 0.23 * sun - 0.12 * coarse + 0.15 * np.roll(clouds, 3, axis=0), 0, 1)
    cloud = np.array([159, 172, 178]) + lightness[..., None] * np.array([88, 74, 55])
    color += density[..., None] * (cloud - color)
    color += (np.exp(-450 * (1 - sun)) * 36)[..., None] * np.array([1, 0.82, 0.58])
    # A subdued lower hemisphere supplies bounce light to glass and metal.
    below = np.clip(-up * 5, 0, 1)[..., None]
    color = color * (1 - below) + np.array([89, 103, 99]) * below
    Image.fromarray(np.uint8(np.clip(color, 0, 255))).save(path, quality=93)


if __name__ == "__main__":
    sky(Path(__file__).resolve().parents[2] / "twin/future/pacific-sky.jpg")
