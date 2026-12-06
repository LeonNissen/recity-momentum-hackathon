"""Hourly sea level of one tide gauge, from the UHSLC Fast Delivery database.

Source: University of Hawaii Sea Level Center, https://uhslc.soest.hawaii.edu (one CSV per
station: year, month, day, hour, level in mm above the station datum, -32767 for a gap; UTC).
Licence as stated in the dataset's ERDDAP metadata: "may be used and redistributed for free".
These are observations from outside the toolkit: every number derived from them is ours and
carries no toolkit receipt.

    uv run python gauge.py san_francisco      # download, trim to 1990 onwards, save
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from cities import GAUGES

DATA = Path(__file__).resolve().parent / "data"
URL = "https://uhslc.soest.hawaii.edu/data/csv/fast/hourly/h{id}.csv"
FIRST_YEAR = 1990


def fetch(city_id: str) -> Path:
    gauge = GAUGES[city_id]
    url = URL.format(id=gauge["uhslc_id"])
    request = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    raw = urllib.request.urlopen(request, timeout=120).read()
    frame = pd.read_csv(pd.io.common.BytesIO(raw), header=None, names=["year", "month", "day", "hour", "mm"])
    frame = frame[frame["year"] >= FIRST_YEAR]
    DATA.mkdir(exist_ok=True)
    out = DATA / f"gauge_{city_id}.csv.gz"
    frame.to_csv(out, index=False, compression={"method": "gzip", "mtime": 0})
    meta = {
        "city": city_id,
        **gauge,
        "source_url": url,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "source_bytes": len(raw),
        "kept": f"rows from {FIRST_YEAR} on",
        "rows": int(len(frame)),
        "gaps": int((frame["mm"] < -30000).sum()),
        "first": "-".join(str(int(v)) for v in frame.iloc[0][["year", "month", "day"]]),
        "last": "-".join(str(int(v)) for v in frame.iloc[-1][["year", "month", "day"]]),
        "unit": "mm above the station datum, hourly, UTC",
    }
    (DATA / f"gauge_{city_id}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    return out


def load(city_id: str) -> pd.Series:
    """Level in metres above the station datum on a gap-free hourly UTC index; gaps are NaN."""
    path = DATA / f"gauge_{city_id}.csv.gz"
    if not path.exists():
        raise SystemExit(f"{path} is missing: run `uv run python gauge.py {city_id}`")
    frame = pd.read_csv(path)
    index = pd.to_datetime(frame[["year", "month", "day", "hour"]], utc=True)
    level = pd.Series(np.where(frame["mm"] < -30000, np.nan, frame["mm"] / 1000.0), index=index)
    level = level[~level.index.duplicated()]
    return level.reindex(pd.date_range(level.index[0], level.index[-1], freq="h"))


if __name__ == "__main__":
    for name in sys.argv[1:] or list(GAUGES):
        print(fetch(name), json.loads((DATA / f"gauge_{name}.json").read_text())["rows"], "rows")
