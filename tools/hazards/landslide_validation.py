"""Repeatable idealized runout checks; numerical verification, not Seattle calibration.

uv run python tools/hazards/landslide_validation.py
"""
from __future__ import annotations

import json

import numpy as np

from landslide_runout import G, force, solve


def incline_transient() -> list[dict]:
    """Uniform incline Riccati solution u(t)=sqrt(a/b)tanh(sqrt(ab)t)."""
    slope, mu, xi, depth, end = 0.5, 0.2, 200., 2., 5.
    bed = np.tile(-slope * np.arange(5) * 10, (5, 1))
    h = np.full(bed.shape, depth)
    acceleration = G * (slope - mu) / np.sqrt(1 + slope**2)
    drag = G / (xi * depth)
    expected = np.sqrt(acceleration / drag) * np.tanh(np.sqrt(acceleration * drag) * end)
    checks = []
    for dt in [.01, .005]:
        state = np.array([h.copy(), np.zeros_like(h), np.zeros_like(h)])
        for _ in range(round(end / dt)):
            state = force(state, bed, dt, (10, 10), mu, xi)
        speed = float((state[1] / h).mean())
        checks.append({"dt_s": dt, "time_s": end, "analytic_speed_m_s": float(expected), "speed_m_s": speed,
                       "absolute_error_m_s": abs(speed - float(expected))})
    return checks


def resolution_study() -> list[dict]:
    """Same 9,600 m³ rectangular cap, 0.4 slope to flat at x=180 m, 40 seconds.

    Fixed 600 x 400 m closed domain. Release x=[60,120), y=[160,240),
    thickness 2 m; mu=0.2, xi=200 m/s². All three grids resolve the same
    release volume exactly. This is synthetic ground, not new source terrain.
    """
    checks = []
    for dx in [20., 10., 5.]:
        x = (np.arange(round(600 / dx)) + .5) * dx
        y = (np.arange(round(400 / dx)) + .5) * dx
        xx, yy = np.meshgrid(x, y)
        bed = np.maximum(0, 72 - .4 * xx)
        release = np.where((xx >= 60) & (xx < 120) & (yy >= 160) & (yy < 240), 2., 0.)
        state = solve(bed + release, release, (dx, dx), .2, 200., np.array([0., 40.]))
        final, reached = state["thickness_m"][-1], state["reached"][-1]
        checks.append({"cell_m": dx, "initial_volume_m3": state["check"]["initial_volume_m3"],
                       "relative_mass_error": state["check"]["relative_mass_error"],
                       "center_of_mass_x_m": float((final * xx).sum() / final.sum()),
                       "area_reached_m2": float(reached.sum() * dx * dx),
                       "eastmost_reached_center_m": float(xx[reached].max()),
                       "max_speed_m_s": float(state["max_speed_m_s"].max()),
                       "boundary_reached": state["check"]["boundary_reached"]})
    return checks


if __name__ == "__main__":
    print(json.dumps({"kind": "own numerical verification on synthetic ground, not event validation",
                      "incline_transient": incline_transient(), "resolution_study": resolution_study()}, indent=2))
