"""An optional open civic roof at a screened Flair point. All dimensions are illustrative."""

import numpy as np

from model3d.future_glb import rgb
from model3d.future_plan import require


def clearance(point, xy, starts):
    """Horizontal distance to the nearest filled ring, including points inside concave rings."""
    a = xy - point
    b = np.roll(a, -1, axis=0)
    b[starts[1:] - 1] = a[starts[:-1]]
    d = b - a
    u = np.clip(-(a * d).sum(1) / np.maximum((d * d).sum(1), 1e-15), 0, 1)
    crossing = ((a[:, 1] > 0) != (b[:, 1] > 0)) & ((a[:, 0] * d[:, 1] - a[:, 1] * d[:, 0]) * np.sign(d[:, 1]) > 0)
    if (np.add.reduceat(crossing, starts[:-1]) % 2).any():
        return 0.0
    return float(np.linalg.norm(a + u[:, None] * d, axis=1).min())


def court(study, sites, buildings, roads, ground, emit):
    hub = next((s for s in sites if s["kind"] == "shelter" and s["id"] == study["compare_shelter"]), None)
    flair = next((s for s in sites if s["kind"] == "flair" and s["id"] == study["candidate"]), None)
    # A changed or rejected site must never silently inherit the design.
    if not flair or flair.get("verdict") != "pass" or "x" not in flair:
        return None
    centre = np.array([flair["x"], flair["y"]], float)
    distance = round(float(np.linalg.norm(centre - [hub["x"], hub["y"]]))) if hub else None
    flair["sourceName"] = flair["name"]
    flair["name"] = "Powerhouse candidate " + flair["id"]
    if distance is not None:
        flair["details"] += f". The current {hub['id']} point is {distance} m from this candidate."
    centre += study["offset_m"]
    radius = study["radius_m"]
    require(radius > 0, "Invalid court radius")
    gap = clearance(centre, buildings["xy"], buildings["start"])
    require(gap > radius + 0.5, "Court overlaps an existing building. Review the study site")
    nearby = []
    for kind in ("road", "rail"):
        q = roads[kind + "_verts"][roads[kind + "_quads"], :2]
        major = q[roads["road_group"] == 0] if kind == "road" else q
        major = major[(major.min(1) <= centre + radius).all(1) & (major.max(1) >= centre - radius).all(1)]
        if len(major):
            require(
                clearance(centre, major.reshape(-1, 2), np.arange(0, len(major) * 4 + 1, 4)) > radius,
                "Court crosses major street or rail",
            )
        nearby.extend(q[(q.min(1) <= centre + radius).all(1) & (q.max(1) >= centre - radius).all(1)])
    paths = np.asarray(nearby).reshape(-1, 2)
    starts = np.arange(0, len(paths) + 1, 4)

    tau = 2 * np.pi

    def xy(a, r):
        return centre + r * np.array([np.cos(a), np.sin(a)])

    edge = np.array([xy(a, radius) for a in np.arange(48) * tau / 48])
    base = float(ground(*edge.T).max())

    def pt(a, r, z):
        return np.r_[xy(a, r), base + z]

    verts, faces, colours = [], [], []

    def panel(a, b, c, d, colour):
        i = len(verts)
        verts.extend([a, b, c, d])
        faces.extend([[i, i + 1, i + 2], [i, i + 2, i + 3]])
        colours.extend([rgb(colour)] * 4)

    def beam(a, b, width, colour):
        axis = b - a
        axis /= np.linalg.norm(axis)
        u = np.cross(axis, [0, 0, 1] if abs(axis[2]) < 0.9 else [1, 0, 0])
        u *= width / (2 * np.linalg.norm(u))
        v = np.cross(axis, u)
        offsets = [u + v, v - u, -u - v, u - v]
        for j, k in zip(offsets, offsets[1:] + offsets[:1]):
            panel(a + j, a + k, b + k, b + j, colour)
        panel(*(a + j for j in reversed(offsets)), colour)
        panel(*(b + j for j in offsets), colour)

    # Six rising petals frame an oculus. Dark photovoltaic strips sit between pale ribs.
    timber, rim = 0xBA6330, 0xFFF0C6

    def roof(a, t):
        wave = (1 + np.cos(6 * a)) / 2
        r = radius * (0.22 + t * (0.64 + 0.14 * wave))
        return pt(a, r, 7 + 1.3 * wave + t * t * (4 + 8 * wave + 2 * np.cos(a)))

    for i in range(96):
        a, b = i * tau / 96, (i + 1) * tau / 96
        for j in range(6):
            t, u = j / 6, (j + 1) / 6
            panel(roof(a, t), roof(a, u), roof(b, u), roof(b, t), timber)
            if 0 < j < 5:
                lift = [0, 0, 0.08]
                panel(
                    *(
                        roof(angle, level) + lift
                        for angle, level in [
                            (a + 0.003, t + 0.007),
                            (a + 0.003, u - 0.007),
                            (b - 0.003, u - 0.007),
                            (b - 0.003, t + 0.007),
                        ]
                    ),
                    [0x184457, 0x286179, 0x254A61][i % 3],
                )
            if i % 2 == 0:
                beam(roof(a, t), roof(a, u), 0.22, rim)
        for t in (0, 1):
            beam(roof(a, t), roof(b, t), 0.36, rim)

    # Place each branching column in its sector, clear of mapped paths and rail.
    for i in range(6):
        a = i * tau / 6
        options = [(a + da, radius * r) for r in (0.53, 0.66, 0.41, 0.76) for da in (0, 0.15, -0.15, 0.3, -0.3)]
        foot = next((xy(b, r) for b, r in options if not len(paths) or clearance(xy(b, r), paths, starts) > 1.35), None)
        require(foot is not None, "No clear support for the court")
        fork = np.r_[foot, base + 4]
        beam(np.r_[foot, float(ground(*foot)) - 0.5], fork, 0.85, timber)
        for da, t in [(-tau / 24, 0.68), (tau / 24, 0.68), (0, 0.12)]:
            beam(fork, roof(a + da, t), 0.44, timber)
    emit("Rain court study", verts, faces, np.asarray(colours))
    target = [*centre, base + 9]
    return dict(
        **study,
        shelterDistanceM=distance,
        buildingClearanceM=round(gap - radius, 2),
        target=target,
        eye=[*(centre + [49, -53]), base + 37],
    )
