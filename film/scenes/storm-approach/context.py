"""Fit the shared real regional DEM around a shot's actual city crop

This changes only which existing regional faces are visible. Vertex coordinates,
curvature correction, material and mountain compass positions remain unchanged.
"""

import json

import bpy
import numpy as np


def fit_context(scene, bounds, terrain_path):
    """Return updated DEM metadata for bounds=(xmin,xmax,ymin,ymax), in model metres

    A100m margin around the source crop avoids coincident city/regional surfaces.
    terrain_path is the exact NPZ passed to the shared look helper.
    """
    if "regional_terrain" in scene:
        report = json.loads(scene["regional_terrain"])
    else:
        report = json.loads(scene["shared_look_receipt"])["terrain"]
    obj = scene.objects[report["object"]]
    with np.load(terrain_path) as data:
        x, y = data["x"], data["y"]
        rows, columns = x.shape
        if len(obj.data.vertices) != rows * columns:
            raise ValueError("Regional DEM mesh does not match the source NPZ grid")
        centre_x = (x[:-1, :-1] + x[1:, 1:]) / 2
        centre_y = (y[:-1, :-1] + y[1:, 1:]) / 2
    xmin, xmax, ymin, ymax = map(float, bounds)
    if not xmin < xmax or not ymin < ymax:
        raise ValueError("City crop bounds must be xmin<xmax and ymin<ymax")
    margin = 100.0
    mask_bounds = (xmin - margin, xmax + margin, ymin - margin, ymax + margin)
    keep = ((centre_x < mask_bounds[0]) | (centre_x > mask_bounds[1])
            | (centre_y < mask_bounds[2]) | (centre_y > mask_bounds[3]))
    row, col = np.indices((rows - 1, columns - 1))
    first = (row * columns + col)[keep]
    faces = np.stack((first, first + 1, first + columns + 1, first + columns), axis=-1)
    previous = obj.data
    mesh = bpy.data.meshes.new("Real regional DEM outside this shot's city crop")
    mesh.from_pydata([tuple(vertex.co) for vertex in previous.vertices], [], faces.tolist())
    for mat in previous.materials:
        mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    original_face_count = len(previous.polygons)
    obj.data = mesh
    bpy.data.meshes.remove(previous)
    report.update({"faces": len(faces), "previous_faces": original_face_count,
                   "source_grid_shape": [rows, columns], "city_crop_bounds_m": [xmin, xmax, ymin, ymax],
                   "city_exclusion_bounds_m": list(mask_bounds), "city_margin_m": margin,
                   "context_adjustment": "Original real DEM vertices and material; only face selection changed"})
    scene["regional_terrain"] = json.dumps(report)
    shared = json.loads(scene["shared_look_receipt"])
    shared["terrain"] = report
    scene["shared_look_receipt"] = json.dumps(shared)
    return report
