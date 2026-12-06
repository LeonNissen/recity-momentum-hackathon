"""Rebuild Seattle proposal water polygons from the municipal high-water line, in local metres."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as g

URL = "https://services.arcgis.com/ZOyb2t4B0UYuYNYH/ArcGIS/rest/services/Shoreline/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=32610&f=json"
ORIGIN = [549454.2532220489, 5272894.036786707]


def build(raw):
    data = json.loads(raw)
    if data.get("exceededTransferLimit") or data["spatialReference"]["wkid"] != 32610:
        raise ValueError("Need the complete UTM 10N survey")
    lines = [
        g.LineString(np.asarray(p) - ORIGIN)
        for f in data["features"]
        if f["attributes"]["TYPE"] in ("LAK", "PUG", "SLK")
        for p in f["geometry"]["paths"]
    ]
    # Close the survey on the far shore, beyond Seattle. Never close a river mouth
    # with a straight line across the channel. The frame lies outside the terrain.
    frame = g.box(-10000, -14500, 10000, 14500)
    eastern = [(8781, -11360), (8727, -9164), (8537, -1389), (8488, 630), (8381, 5014), (8257, 10059)]
    network = g.MultiLineString(lines)
    for x, y in eastern:
        point = g.shortest_line(g.Point(x, y), network).coords[-1]
        if np.linalg.norm(np.subtract(point, [x, y])) > 2:
            raise ValueError("Recheck survey endpoints")
        lines.append(g.LineString([point, (10500, y)]))
    faces = g.get_parts(g.polygonize(g.get_parts(g.union_all([frame.boundary, *lines], grid_size=0.1))))
    features = []
    for name, x, y, level in [
        ("Sound", -5058, 0, 0),
        ("Ship Canal and Lake Washington", 6035, 1572, 2.5),
        ("Green Lake", 193, 7860, 47.7),
        ("Bitter Lake", -882, 13226, 130.84),
        ("Haller Lake", 514, 12467, 112.58),
    ]:
        (p,) = faces[g.contains_xy(faces, x, y)]
        # Keep surveyed islands, including Harbor Island. Discard sub-parcel slivers.
        p = g.Polygon(p.exterior, [r for r in p.interiors if g.Polygon(r).area >= 400])
        p = g.set_precision(p.simplify(1.25), 0.1)
        if not p.is_valid or p.area < 40000:
            raise ValueError(name)
        features.append(dict(type="Feature", properties=dict(name=name, level=level), geometry=p.__geo_interface__))
    return dict(
        type="FeatureCollection",
        source=URL,
        credit="City of Seattle, Enterprise Data, Shoreline",
        sha256=hashlib.sha256(raw).hexdigest(),
        originUTM=ORIGIN,
        features=features,
    )


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[2] / "data/model3d/seattle-coast.json"
    path.write_text(json.dumps(build(Path(sys.argv[1]).read_bytes()), separators=(",", ":")) + "\n")
