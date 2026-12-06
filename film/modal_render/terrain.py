"""Real georeferenced Seattle horizon, never invented mountain silhouettes.

Build locally: uv run --with pillow python film/modal_render/terrain.py --out /absolute/terrain
"""
import argparse
import hashlib
import io
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import numpy as np


def tile_xy(lon, lat, zoom):
    n = 2 ** zoom
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def build(out, origin=(549454.2532220489, 5272894.036786707), zoom=9, stride=2):
    from PIL import Image
    from rasterio.warp import transform
    out.mkdir(parents=True, exist_ok=True)
    west, south, east, north = -123.8, 46.4, -120.8, 48.5
    x0, y0 = tile_xy(west, north, zoom)
    x1, y1 = tile_xy(east, south, zoom)
    def fetch_tile(key):
        x, y = key
        url = f"https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{zoom}/{x}/{y}.png"
        path = out / f"{zoom}-{x}-{y}.png"
        if path.exists():
            raw = path.read_bytes()
        else:
            with urlopen(url, timeout=60) as response:
                raw = response.read()
            path.write_bytes(raw)
        rgb = np.array(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=float)
        height = rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256 - 32768
        return x, y, height, {"url": url, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    keys = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        tiles = list(pool.map(fetch_tile, keys))
    heights = np.zeros(((y1-y0+1)*256, (x1-x0+1)*256), dtype=np.float32)
    for x, y, values, _ in tiles:
        heights[(y-y0)*256:(y-y0+1)*256, (x-x0)*256:(x-x0+1)*256] = values
    heights = heights[::stride, ::stride]
    rows, cols = np.indices(heights.shape)
    lon = (x0 + (cols*stride + .5)/256) / 2**zoom * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2*(y0 + (rows*stride + .5)/256) / 2**zoom))))
    x, y = transform("EPSG:4326", "EPSG:32610", lon.ravel().tolist(), lat.ravel().tolist())
    x, y = np.array(x).reshape(heights.shape)-origin[0], np.array(y).reshape(heights.shape)-origin[1]
    np.savez_compressed(out / "seattle-horizon.npz", x=x.astype("f4"), y=y.astype("f4"), elevation=heights)
    peaks = {}
    for name, plon, plat in [("Rainier", -121.7603, 46.8523), ("Olympus", -123.7106, 47.8014), ("Glacier Peak", -121.1139, 48.1119)]:
        distance = (lon-plon)**2 * math.cos(math.radians(plat))**2 + (lat-plat)**2
        at = np.unravel_index(np.argmin(distance), distance.shape)
        peaks[name] = {"sample_elevation_m": float(heights[at]), "x": float(x[at]), "y": float(y[at])}
    if peaks["Rainier"]["sample_elevation_m"] < 3800 or peaks["Olympus"]["sample_elevation_m"] < 1900:
        raise ValueError(f"DEM validation failed: {peaks}")
    manifest = {"source": "Mapzen Terrain Tiles / AWS Open Data", "accessed": "2026-12-06",
        "attribution": "3DEP, GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; global ETOPO1 terrain data U.S. NOAA; distributed by Mapzen",
        "source_url": "https://registry.opendata.aws/terrain-tiles/", "crs": "EPSG:32610",
        "origin_utm": origin, "bounds_lonlat": [west, south, east, north], "zoom": zoom,
        "stride": stride, "shape": list(heights.shape), "peaks": peaks, "tiles": [t[3] for t in tiles],
        "npz_sha256": hashlib.sha256((out / "seattle-horizon.npz").read_bytes()).hexdigest(),
        "scope": "Visual distant context only, not hazard terrain or scored city geometry; native heights, no vertical exaggeration"}
    (out / "seattle-horizon.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in ("shape", "peaks", "npz_sha256")}, indent=2))


def add(scene, path, camera=None):
    import bpy
    data = np.load(path)
    x, y, z = data["x"], data["y"], data["elevation"]
    camera = camera or scene.camera
    # Earth curvature matters at 80–120km; city and nearest context stay unchanged
    distance2 = (x-camera.location.x)**2 + (y-camera.location.y)**2
    adjusted = z - distance2 / (2 * 6371000)
    verts = np.stack((x, y, adjusted), axis=-1).reshape(-1, 3)
    h, w = x.shape
    r, c = np.indices((h-1, w-1))
    a = (r*w+c).ravel()
    centres_x = (x[:-1, :-1]+x[1:, 1:])/2
    centres_y = (y[:-1, :-1]+y[1:, 1:])/2
    keep = ~((abs(centres_x) < 9000) & (centres_y > -15000) & (centres_y < 12000))
    a = a[keep.ravel()]
    faces = np.stack((a, a+1, a+w+1, a+w), axis=-1)
    mesh = bpy.data.meshes.new("Real Seattle regional DEM")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new("Georeferenced Olympics Cascades Rainier / USGS via Mapzen", mesh)
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new("Forested foothills rock and alpine snow")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    p = nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = .88
    geom = nodes.new("ShaderNodeNewGeometry")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], separate.inputs[0])
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 500, 2000
    links.new(separate.outputs["Z"], ramp.inputs["Value"])
    colour = nodes.new("ShaderNodeValToRGB")
    colour.color_ramp.elements[0].color = (.055, .09, .07, 1)
    colour.color_ramp.elements[1].color = (.7, .77, .83, 1)
    middle = colour.color_ramp.elements.new(.6)
    middle.color = (.18, .21, .22, 1)
    links.new(ramp.outputs[0], colour.inputs[0])
    links.new(colour.outputs[0], p.inputs["Base Color"])
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    direction = camera.matrix_world.to_quaternion() @ __import__("mathutils").Vector((0, 0, -1))
    heading = math.degrees(math.atan2(direction.x, direction.y)) % 360
    return {"object": obj.name, "faces": len(faces), "heading_degrees_clockwise_from_UTM_north": heading,
            "geography": "Olympics west, Cascades east, Rainier southeast; all fixed at surveyed lon/lat, no camera-relative mountains"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    build(args.out)
