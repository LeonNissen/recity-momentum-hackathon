"""Conservative raster local-inertial shallow water, an own model (#i139).

Governing equations: h_t + div(q) = source - storage capture;
q_t + g h grad(z+h) + g n² |q| q / h**(7/3) = 0 on each face.
The advective acceleration terms of the full shallow-water equations are omitted.
This is a Bates-style local-inertial approximation, not a full momentum solver,
Landlab implementation, calibrated forecast, or engineering safety assessment.

Faces share exactly one flux, including at wet/dry fronts. Outgoing face fluxes
are scaled by the donor cell's available water before either neighbour updates;
there is no removal of negative depths after a step. All outer faces are closed.
Prescribed-stage cells exchange water with an external reservoir; every signed
exchange is recorded, including initialization and recession. Capacity is finite
initially-empty local storage, not an unaccounted sink or an infinite infiltration.

Background checked against the official Landlab OverlandFlow documentation:
https://landlab.csdms.io/user_guide/overland_flow_user_guide.html
The solver here is independent code and does not call the Landlab API.
"""

from __future__ import annotations

import time
from collections.abc import Callable

import numpy as np

GRAVITY = 9.81
WET_THRESHOLD_M = 0.05


def _field(value, shape, name):
    array = np.broadcast_to(np.asarray(value, dtype=np.float64), shape).copy()
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite")
    return array


def simulate(
    z: np.ndarray,
    dx: float,
    dy: float,
    minutes: np.ndarray | list[float],
    *,
    source_weights: np.ndarray | None = None,
    discharge: float | Callable[[float], float] | None = None,
    stage_mask: np.ndarray | None = None,
    stage: float | Callable[[float], float | np.ndarray] | None = None,
    closed: np.ndarray | None = None,
    roughness: float | np.ndarray = 0.04,
    capacity: float | np.ndarray | None = None,
    initial_depth: np.ndarray | None = None,
    cfl: float = 0.5,
    max_dt: float = 10.0,
    wet_threshold_m: float = WET_THRESHOLD_M,
    max_steps: int = 2_000_000,
) -> dict:
    """Route water, returning sampled state stacks and an independent volume ledger.

    ``z`` is a north-first raster of bed/surface elevation in metres; ``dx`` and
    ``dy`` are positive cell dimensions in metres. qx/velocity_x point east;
    qy/velocity_y point south (increasing raster row), NOT geographic north.
    ``minutes`` must be strictly increasing, start at zero, and is the output
    cadence; integration uses its own adaptive substeps. Callables receive seconds.
    ``discharge`` is total nonnegative m³/s, distributed over normalized nonnegative
    source weights. ``stage`` is elevation in the same datum as z, scalar or a
    full-grid array. ``closed`` cells and faces touching them are impermeable.
    ``capacity`` is m³ of local storage per m² of cell; stored water cannot flow.

    Stacks are float32 for export; balance is calculated from the unrounded
    float64 solution. Never-wet arrival times are NaN. Velocity is zero for cells
    shallower than ``wet_threshold_m`` to avoid assigning speeds to numerical films.
    """
    started = time.perf_counter()
    z = np.asarray(z, dtype=np.float64)
    if z.ndim != 2 or min(z.shape) < 1 or not np.isfinite(z).all():
        raise ValueError("z must be a finite nonempty 2D array")
    if not (dx > 0 and dy > 0 and np.isfinite(dx + dy)):
        raise ValueError("dx and dy must be positive and finite")
    if not (0 < cfl <= 0.5 and max_dt > 0 and np.isfinite(max_dt) and wet_threshold_m > 0 and np.isfinite(wet_threshold_m)):
        raise ValueError("require 0 < cfl <= .5, finite max_dt > 0 and wet_threshold_m > 0")
    minutes = np.asarray(minutes, dtype=np.float64)
    if minutes.ndim != 1 or len(minutes) < 1 or not np.isfinite(minutes).all() or minutes[0] != 0 or (np.diff(minutes) <= 0).any():
        raise ValueError("minutes must be finite, strictly increasing, and start at zero")
    shape = z.shape
    h = _field(0 if initial_depth is None else initial_depth, shape, "initial_depth")
    n = _field(roughness, shape, "roughness")
    cap = _field(0 if capacity is None else capacity, shape, "capacity")
    wall = np.broadcast_to(np.asarray(False if closed is None else closed, dtype=bool), shape)
    reservoir = np.broadcast_to(np.asarray(False if stage_mask is None else stage_mask, dtype=bool), shape)
    if (h < 0).any() or (n < 0).any() or (cap < 0).any():
        raise ValueError("initial_depth, roughness and capacity must be nonnegative")
    if (wall & reservoir).any() or (h[wall] > 0).any() or (cap[wall | reservoir] > 0).any():
        raise ValueError("closed cells cannot contain water or stage; closed/stage cells cannot store water")
    if reservoir.any() and stage is None:
        raise ValueError("stage required when stage_mask is nonempty")
    weights = _field(0 if source_weights is None else source_weights, shape, "source_weights")
    if (weights < 0).any() or (weights[wall | reservoir] > 0).any():
        raise ValueError("source_weights must be nonnegative and outside closed/stage cells")
    weight_sum = float(weights.sum())
    if discharge is not None and weight_sum <= 0:
        raise ValueError("discharge requires nonzero source_weights")
    if weight_sum > 0:
        weights /= weight_sum
    area = dx * dy
    stored = np.zeros(shape, dtype=np.float64)
    qx = np.zeros((shape[0], shape[1] + 1), dtype=np.float64)
    qy = np.zeros((shape[0] + 1, shape[1]), dtype=np.float64)
    open_x = ~(wall[:, :-1] | wall[:, 1:])
    open_y = ~(wall[:-1, :] | wall[1:, :])
    bed_x = np.maximum(z[:, :-1], z[:, 1:])
    bed_y = np.maximum(z[:-1, :], z[1:, :])
    n2x = ((n[:, :-1] + n[:, 1:]) / 2) ** 2
    n2y = ((n[:-1, :] + n[1:, :]) / 2) ** 2
    initial = float(h.sum() * area)
    inflow = boundary = 0.0
    steps = limited_faces = 0
    smallest_dt = np.inf
    largest_dt = max_speed = 0.0
    arrival = np.full(shape, np.nan, dtype=np.float64)
    frames_h, frames_s, frames_vx, frames_vy, balances = [], [], [], [], []

    def force_stage(second):
        nonlocal boundary
        if reservoir.any():
            level = stage(second) if callable(stage) else stage
            levels = _field(level, shape, "stage")
            wanted = np.maximum(levels[reservoir] - z[reservoir], 0.0)
            boundary += float((wanted - h[reservoir]).sum() * area)
            h[reservoir] = wanted

    def capture():
        held = np.minimum(h, np.maximum(cap - stored, 0.0))
        h[:] -= held
        stored[:] += held

    def observe(second):
        newly = np.isnan(arrival) & (h >= wet_threshold_m) & ~wall
        arrival[newly] = second / 60

    def save(second):
        nonlocal max_speed
        vx, vy = np.zeros(shape), np.zeros(shape)
        wet = h >= wet_threshold_m
        np.divide((qx[:, :-1] + qx[:, 1:]) / 2, h, out=vx, where=wet)
        np.divide((qy[:-1, :] + qy[1:, :]) / 2, h, out=vy, where=wet)
        max_speed = max(max_speed, float(np.hypot(vx, vy).max()))
        frames_h.append(h.astype(np.float32))
        frames_s.append(stored.astype(np.float32))
        frames_vx.append(vx.astype(np.float32))
        frames_vy.append(vy.astype(np.float32))
        surface, held = float(h.sum() * area), float(stored.sum() * area)
        balances.append({"minute": second / 60, "initial_m3": initial, "inflow_m3": inflow,
                         "boundary_m3": boundary, "surface_m3": surface, "stored_m3": held,
                         "residual_m3": initial + inflow + boundary - surface - held})

    force_stage(0.0)
    capture()
    observe(0.0)
    save(0.0)
    second = 0.0
    for target in minutes[1:] * 60:
        while second < target - 1e-9:
            if steps >= max_steps:
                raise RuntimeError(f"INCONCLUSIVE: exceeded {max_steps} integration steps at {second / 60:.3f} min")
            # Gravity-wave CFL for the local-inertial equations (advection omitted).
            speed = np.sqrt(GRAVITY * max(float(h.max()), 1e-5))
            dt = min(max_dt, cfl * min(dx, dy) / max(speed, 1e-5), target - second)
            rate = 0.0
            if weight_sum > 0 and discharge is not None:
                rate = float(discharge(second + dt / 2) if callable(discharge) else discharge)
                if rate < 0 or not np.isfinite(rate):
                    raise ValueError("discharge must be finite and nonnegative")
                # A strong source can fill a dry source cell within one step.
                # Bound gravity-wave speed by that predicted depth, not just
                # yesterday's dry state, before transporting the added water.
                predicted = float(np.max(h + weights * (rate * dt / area)))
                dt = min(dt, cfl * min(dx, dy) / np.sqrt(GRAVITY * max(predicted, 1e-5)))
                rate = float(discharge(second + dt / 2) if callable(discharge) else discharge)
                if rate < 0 or not np.isfinite(rate):
                    raise ValueError("discharge must be finite and nonnegative")
            if not np.isfinite(dt) or dt <= 0:
                raise RuntimeError("nonfinite or nonpositive integration step")
            smallest_dt, largest_dt = min(smallest_dt, dt), max(largest_dt, dt)
            if weight_sum > 0 and discharge is not None:
                volume = rate * dt
                h += weights * (volume / area)
                inflow += volume
            eta = z + h
            hx = np.maximum(np.maximum(eta[:, :-1], eta[:, 1:]) - bed_x, 0.0)
            hy = np.maximum(np.maximum(eta[:-1, :], eta[1:, :]) - bed_y, 0.0)
            # A completely dry face carries no momentum. Powers are bounded only
            # in the friction denominator, not by adding a water film to the bed.
            fx, fy = qx[:, 1:-1], qy[1:-1, :]
            fx[:] = np.where((hx > 1e-8) & open_x,
                             (fx - GRAVITY * hx * dt * (eta[:, 1:] - eta[:, :-1]) / dx)
                             / (1 + GRAVITY * dt * n2x * np.abs(fx) / np.maximum(hx, 1e-8) ** (7 / 3)), 0.0)
            fy[:] = np.where((hy > 1e-8) & open_y,
                             (fy - GRAVITY * hy * dt * (eta[1:, :] - eta[:-1, :]) / dy)
                             / (1 + GRAVITY * dt * n2y * np.abs(fy) / np.maximum(hy, 1e-8) ** (7 / 3)), 0.0)
            # One donor scale acts on ALL its outgoing faces. Use a few ulps of
            # headroom so subtraction cannot create negative roundoff depths.
            outgoing = (np.maximum(qx[:, 1:], 0) - np.minimum(qx[:, :-1], 0)) / dx
            outgoing += (np.maximum(qy[1:, :], 0) - np.minimum(qy[:-1, :], 0)) / dy
            scale = np.minimum(1.0, h / np.maximum(dt * outgoing, 1e-300))
            scale *= 1 - 32 * np.finfo(np.float64).eps
            sx = np.where(fx >= 0, scale[:, :-1], scale[:, 1:])
            sy = np.where(fy >= 0, scale[:-1, :], scale[1:, :])
            limited_faces += int(np.count_nonzero((sx < .999999) & (fx != 0)) + np.count_nonzero((sy < .999999) & (fy != 0)))
            fx *= sx
            fy *= sy
            # Separate incoming/outgoing sums preserve positivity without clipping.
            outgoing = (np.maximum(qx[:, 1:], 0) - np.minimum(qx[:, :-1], 0)) / dx
            outgoing += (np.maximum(qy[1:, :], 0) - np.minimum(qy[:-1, :], 0)) / dy
            incoming = (np.maximum(qx[:, :-1], 0) - np.minimum(qx[:, 1:], 0)) / dx
            incoming += (np.maximum(qy[:-1, :], 0) - np.minimum(qy[1:, :], 0)) / dy
            h[:] = (h - dt * outgoing) + dt * incoming
            if (h < 0).any() or not np.isfinite(h).all():
                raise RuntimeError("solver produced negative/nonfinite depth; no clipping applied")
            second += dt
            steps += 1
            force_stage(second)
            capture()
            observe(second)
        second = float(target)
        save(second)
    scale_volume = max(initial, inflow, abs(boundary), float(h.sum() * area), 1.0)
    maximum_residual = max(abs(b["residual_m3"]) for b in balances)
    return {"depth_m": np.asarray(frames_h), "storage_m": np.asarray(frames_s),
            "velocity_x_m_s": np.asarray(frames_vx), "velocity_y_m_s": np.asarray(frames_vy),
            "arrival_min": arrival.astype(np.float32), "minutes": minutes.copy(), "balance": balances,
            "diagnostics": {"steps": steps, "min_dt_s": None if steps == 0 else smallest_dt,
                            "max_dt_s": largest_dt, "limited_face_steps": limited_faces,
                            "max_sampled_speed_m_s": max_speed, "wet_threshold_m": wet_threshold_m,
                            "maximum_mass_residual_m3": maximum_residual,
                            "relative_mass_residual": maximum_residual / scale_volume,
                            "elapsed_seconds": time.perf_counter() - started}}
