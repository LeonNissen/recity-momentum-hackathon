"""Stream indexed, vertex-coloured city meshes to glTF 2.0, with spatial tiles for frustum culling."""

import json
import shutil
import struct
import tempfile

import numpy as np

from model3d.future_materials import SURFACES
from model3d.future_palette import SURFACES as PALETTE_SURFACES, material_maps as maps
from model3d.future_trees import canopy_uv, foliage_atlas

# Reuse the shared material library without changing Florian's source file.
SURFACES = {**SURFACES, **PALETTE_SURFACES, **{
    "Rebuilt masonry": ("brick", 12), "Rebuilt timber": ("siding", 12),
    "Rebuilt glass": ("glazing", 12), "Rebuilt roofs": ("roof", 8),
    "Rebuilt terraces": ("meadow", 8), "Rebuilt frames": ("cladding", 8),
}}

# glTF stores linear colour. Quantise once, after converting the sRGB design palette.
_s = np.arange(256) / 255
LINEAR = np.rint(255 * np.where(_s <= 0.04045, _s / 12.92, ((_s + 0.055) / 1.055) ** 2.4)).astype("u1")


def rgb(hex_value):
    return np.array([hex_value >> 16, (hex_value >> 8) & 255, hex_value & 255], dtype="u1")


def triangles(quads):
    return quads[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)


class CityFile:
    def __init__(self, aerial=None):
        self.aerial = aerial
        self.data = tempfile.TemporaryFile()
        self.doc = dict(
            asset=dict(version="2.0", generator="Seattle city twin"),
            scene=0,
            scenes=[dict(nodes=[])],
            nodes=[],
            meshes=[],
            accessors=[],
            bufferViews=[],
            materials=[
                dict(
                    name="City colours",
                    doubleSided=True,
                    pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.82),
                )
            ],
        )
        self.groups = {}
        self.finishes = {}
        self.doc.update(
            images=[], textures=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]
        )
        self.count = 0

    def accessor(self, a, component, kind, **extra):
        offset = self.data.tell()
        self.data.write(memoryview(np.ascontiguousarray(a)).cast("B"))
        self.data.write(bytes(-a.nbytes % 4))
        self.doc["bufferViews"].append(
            dict(buffer=0, byteOffset=offset, byteLength=a.nbytes, target=34963 if kind == "SCALAR" else 34962)
        )
        self.doc["accessors"].append(
            dict(bufferView=len(self.doc["bufferViews"]) - 1, componentType=component, count=len(a), type=kind, **extra)
        )
        return len(self.doc["accessors"]) - 1

    def finish(self, kind, photo=None):
        if kind in self.finishes:
            return self.finishes[kind]
        foliage = kind == "foliage"
        if photo:
            payload = self.aerial.region if photo == "region" else self.aerial.tiles[photo]
            textures = (("albedo", payload[1]),)
        elif foliage:
            textures = (("albedo", foliage_atlas()),)
        else:
            textures = zip(("albedo", "roughness-metalness", "normal"), maps(kind), strict=True)
        indices = []
        for role, payload in textures:
            offset = self.data.tell()
            self.data.write(payload)
            self.data.write(bytes(-len(payload) % 4))
            view = len(self.doc["bufferViews"])
            self.doc["bufferViews"].append(dict(buffer=0, byteOffset=offset, byteLength=len(payload)))
            index = len(self.doc["textures"])
            self.doc["images"].append(
                dict(
                    name=f"{kind} {role}",
                    bufferView=view,
                    mimeType="image/png" if foliage or role != "albedo" else "image/jpeg",
                )
            )
            self.doc["textures"].append(dict(source=index, sampler=0))
            indices.append(dict(index=index))
        pbr = dict(baseColorTexture=indices[0], metallicFactor=0, roughnessFactor=0.88)
        mat = dict(name=kind, doubleSided=True, pbrMetallicRoughness=pbr)
        if foliage:
            mat.update(alphaMode="MASK", alphaCutoff=0.30)
        elif not photo:
            pbr.update(metallicRoughnessTexture=indices[1], metallicFactor=1, roughnessFactor=1)
            mat["normalTexture"] = indices[2]
        index = len(self.doc["materials"])
        self.doc["materials"].append(mat)
        self.finishes[kind] = index
        return index

    def emit(self, phase, name, vertices, faces, color, tile=3600, uv=None, photo=None, material=0):
        v = np.asarray(vertices, dtype="f4")
        f = np.asarray(faces, dtype=np.int32).reshape(-1, 3)
        if not len(f):
            return
        if not np.isfinite(v).all() or f.min() < 0 or f.max() >= len(v):
            raise ValueError(f"Invalid mesh {name}")
        colors = np.broadcast_to(rgb(int(color)) if np.isscalar(color) else color, v.shape).astype("u1")
        if name in {"Cascades", "Cascades edge"} and self.aerial:
            (x0, y0, x1, y1), _ = self.aerial.region
            uv = np.c_[(v[:, 0] - x0) / (x1 - x0), (y1 - v[:, 1]) / (y1 - y0)]
            if uv.min() < 0 or uv.max() > 1:
                raise ValueError("Regional texture must cover the surrounding terrain")
            colors = np.full(v.shape, 255, dtype="u1")
            material = self.finish("Copernicus Sentinel-2 2025", "region")
        elif photo:
            material = self.finish("USDA NAIP 2023 " + photo, photo)
        elif (
            self.aerial and self.aerial.tiles and name in {"Ground", "Original ground", "Seattle roofs"} and uv is None
        ):
            # Passing through the remaining area once prevents recursion at the outer edge.
            def draw(label, verts, faces, tint, **options):
                if not options:
                    options["uv"] = verts[:, :2] / SURFACES[label][1]
                self.emit(phase, label, verts, faces, tint, tile=tile, **options)

            return self.aerial.apply(draw, name, v, f, color)
        elif name in {"Planting", "Existing canopy"}:
            material = self.finish("foliage")
            uv = canopy_uv(v)
        elif name in SURFACES:
            kind, scale = SURFACES[name]
            material = self.finish(kind)
            if name in {"Apartment fronts", "Brick apartments", "Timber apartments"} and uv is None:
                # One independent quad per frontage. Anchor the four-storey
                # texture at the eaves, including on diagonal and curved wings.
                walls = v.reshape(-1, 4, 3)
                span = np.linalg.norm(walls[:, 1, :2] - walls[:, 0, :2], axis=1)
                u = span[:, None] * [0, 1, 1, 0] / 17
                uv = np.stack([u, (walls[:, 2:3, 2] - walls[:, :, 2]) / 12], axis=2).reshape(-1, 2)
            elif name in {"Homes", "Facades", "Solar", "Roof gardens"} and uv is None:
                # The proposal combines indexed crescents, polygon fans and
                # strips. Split UVs only where adjacent faces use different
                # projection axes. Vertex count alone cannot identify quads.
                a, b, c = v[f].transpose(1, 0, 2)
                axis = np.abs(np.cross(b - a, c - a)).argmax(1)
                pairs, inv = np.unique((f.astype(np.int64) * 3 + axis[:, None]).ravel(), return_inverse=True)
                used, axis = np.divmod(pairs, 3)
                v, colors, f = v[used], colors[used], inv.reshape(-1, 3)
                uv = (
                    np.column_stack([np.where(axis == 0, v[:, 1], v[:, 0]), np.where(axis == 2, v[:, 1], -v[:, 2])])
                    / scale
                )
            elif uv is None:
                uv = v[:, :2] / scale
        # Keep local index buffers small. Boundary triangles belong to one tile only.
        xy = np.floor(v[f[:, 0], :2] / tile).astype(int)
        ids = xy[:, 0] * 10000 + xy[:, 1]
        order = np.argsort(ids, kind="stable")
        splits = np.flatnonzero(np.diff(ids[order])) + 1
        key = (phase, name)
        if key not in self.groups:
            self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"]))
            group = dict(name=name, extras=dict(phase=phase), children=[])
            self.doc["nodes"].append(group)
            self.groups[key] = group
        group = self.groups[key]
        for part in np.split(order, splits):
            used, inv = np.unique(f[part].ravel(), return_inverse=True)
            pos = v[used][:, [0, 2, 1]].copy()
            pos[:, 2] *= -1  # east, up, south for glTF, right-handed like Blender's east, north, up
            rgba = np.full((len(used), 4), 255, dtype="u1")
            rgba[:, :3] = LINEAR[colors[used]]
            small = len(used) < 65535
            idx = self.accessor(inv.astype("<u2" if small else "<u4"), 5123 if small else 5125, "SCALAR")
            attrs = dict(
                POSITION=self.accessor(pos, 5126, "VEC3", min=pos.min(0).tolist(), max=pos.max(0).tolist()),
                COLOR_0=self.accessor(rgba, 5121, "VEC4", normalized=True),
            )
            if uv is not None:
                # Remove the integer repeat offset before writing each tile. This also
                # keeps the far-water texture coordinates usable on mobile GPUs.
                coords = uv[used]
                attrs["TEXCOORD_0"] = self.accessor((coords - np.floor(coords.min(0))).astype("f4"), 5126, "VEC2")
            group["children"].append(len(self.doc["nodes"]))
            self.doc["nodes"].append(dict(name=f"{name} {len(group['children'])}", mesh=len(self.doc["meshes"])))
            self.doc["meshes"].append(dict(primitives=[dict(attributes=attrs, indices=idx, material=material)]))
        self.count += len(f)

    def save(self, path, metadata):
        if not self.doc["images"]:
            for field in ("images", "textures", "samplers"):
                del self.doc[field]
        size = self.data.tell()
        self.doc.update(buffers=[dict(byteLength=size)], extras=metadata)
        header = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        header += b" " * (-len(header) % 4)
        with path.open("wb") as out:
            out.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(header) + size, len(header), 0x4E4F534A))
            out.write(header)
            out.write(struct.pack("<II", size, 0x004E4942))
            self.data.seek(0)
            shutil.copyfileobj(self.data, out)
        self.data.close()
        print(f"{path}: {self.count:,} triangles, {path.stat().st_size / 1e6:.1f} MB", flush=True)
