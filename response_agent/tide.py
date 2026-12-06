"""The astronomical tide, fitted by least squares, and what is left: the surge.

The tide is the part of the water level that is known days ahead. For every calendar year the
tide is a harmonic fit on the 366 days BEFORE that year, so it uses nothing from the future:
36 constituents with the standard speeds (degrees per hour, the NOAA list), a mean level, no
nodal corrections (the yearly refit follows the 18.6-year cycle closely enough; what it misses
stays in the residual, where the forecast models can pick it up).

    level = mean of the year before + tide + residual
"""

import numpy as np
import pandas as pd

SPEEDS = {  # degrees per hour
    "M2": 28.9841042, "S2": 30.0, "N2": 28.4397295, "K2": 30.0821373, "K1": 15.0410686,
    "O1": 13.9430356, "P1": 14.9589314, "Q1": 13.3986609, "M4": 57.9682084, "MS4": 58.9841042,
    "MN4": 57.4238337, "M6": 86.9523127, "M8": 115.9364166, "S4": 60.0, "S6": 90.0,
    "M3": 43.4761563, "MK3": 44.0251729, "2MK3": 42.9271398, "2N2": 27.8953548, "MU2": 27.9682084,
    "NU2": 28.5125831, "L2": 29.5284789, "T2": 29.9589333, "R2": 30.0410667, "LAM2": 29.4556253,
    "J1": 15.5854433, "OO1": 16.1391017, "2Q1": 12.8542862, "RHO1": 13.4715145, "M1": 14.4966939,
    "S1": 15.0, "MF": 1.0980331, "MM": 0.5443747, "MSF": 1.0158958, "SSA": 0.0821373, "SA": 0.0410686,
}  # fmt: skip
EPOCH = pd.Timestamp("2000-01-01", tz="UTC")


def design(index: pd.DatetimeIndex) -> np.ndarray:
    hours = np.asarray((index - EPOCH) / pd.Timedelta(hours=1), dtype="float64")
    omega = np.deg2rad(np.array(list(SPEEDS.values())))
    phase = hours[:, None] * omega[None, :]
    return np.hstack([np.cos(phase), np.sin(phase)])


def fit(level: pd.Series) -> tuple[float, np.ndarray]:
    ok = level.notna().to_numpy()
    mean = float(level[ok].mean())
    coef, *_ = np.linalg.lstsq(design(level.index[ok]), level.to_numpy()[ok] - mean, rcond=None)
    return mean, coef


def decompose(level: pd.Series, min_hours: int = 6000) -> pd.DataFrame:
    """Columns: level, mean (of the year before), tide, residual. Years without a usable year before are NaN."""
    out = pd.DataFrame({"level": level, "mean": np.nan, "tide": np.nan})
    for year in sorted(set(level.index.year)):
        start = pd.Timestamp(f"{year}-01-01", tz="UTC")
        before = level[start - pd.Timedelta(days=366) : start - pd.Timedelta(hours=1)]
        if before.notna().sum() < min_hours:
            continue
        mean, coef = fit(before)
        this = level.index.year == year
        out.loc[this, "mean"] = mean
        out.loc[this, "tide"] = design(level.index[this]) @ coef
    out["residual"] = out["level"] - out["mean"] - out["tide"]
    return out
