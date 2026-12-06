"""Seattle visual geometry only. Keep the original parcel and population ledgers intact."""

import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np


def wheel_source(b):
    """Recognise only the surveyed wheel enclosure, independent of source ordering."""
    xy, starts = b["xy"], b["start"]
    centres = np.add.reduceat(xy.astype(float), starts[:-1], axis=0) / np.diff(starts)[:, None]
    matches = np.flatnonzero(np.linalg.norm(centres - [-37.075, -155.602], axis=1) < 1)
    if not len(matches):
        return None
    i = int(matches[0])
    ring = xy[starts[i] : starts[i + 1]]
    if len(matches) != 1 or len(ring) != 4 or not np.allclose(np.ptp(ring, axis=0), [25, 26], atol=1):
        raise ValueError("Pier 57 survey changed. Check the wheel enclosure before replacing its visual proxy.")
    return i


def bake(shared, today, proposal):
    script = Path(__file__).resolve().parents[2] / "twin/future/harbour/export.mjs"
    counts = [0, 0, 0]
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "bay.bin"
        subprocess.run(["node", str(script), str(target)], check=True)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        with target.open("rb") as stream:
            while header := stream.read(12):
                phase, n, m = struct.unpack("<III", header)
                vertices = np.fromfile(stream, "<f4", n * 3).reshape(n, 3)
                colors = np.fromfile(stream, "u1", n * 3).reshape(n, 3)
                faces = np.fromfile(stream, "<u4", m).reshape(m // 3, 3)
                (shared, today, proposal)[phase]("Elliott Bay", vertices, faces, colors)
                counts[phase] += len(faces)
    if not all(counts):
        raise ValueError("Missing harbour phase")
    return dict(sha256=digest, triangles=dict(zip(("shared", "today", "plan"), counts, strict=True)))
