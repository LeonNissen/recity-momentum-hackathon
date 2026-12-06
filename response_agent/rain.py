"""Daily rain of one station, and the dated landslides of the USGS Seattle report.

Rain: NOAA NCEI Daily Summaries (GHCN-Daily), one CSV per station: date, precipitation in mm.
US government data, public domain. Observations from outside the toolkit: every number derived
from them is ours and carries no toolkit receipt.

Landslides: Table 1 of USGS Open-File Report 2006-1064 (Chleborad, Baum and Godt, "Rainfall
thresholds for forecasting landslides in the Seattle, Washington, area: exceedance and
probability"), 577 landslides with known dates, 1978 to 2003. US government work, public domain.

    uv run python rain.py seattle                    # download the rain record, save
    uv run python rain.py seattle --usgs report.txt  # also read Table 1 from `pdftotext -layout` output
"""

import argparse
import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
URL = ("https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations={id}"
       "&startDate={first}&endDate={last}&dataTypes=PRCP&units=metric&format=csv")
USGS_URL = "https://pubs.usgs.gov/of/2006/1064/pdf/of2006-1064.pdf"

STATIONS = {
    "seattle": {
        "ghcnd_id": "USW00024233",
        "station": "Seattle-Tacoma International Airport",
        "first": "1948-01-01",
        "distance_note": "a stand-in: at the airport south of the city, outside its boundary; the USGS thresholds were built on 17 "
                         "City of Seattle gauges inside the city, whose hourly records are not in this download",
    },
}


def fetch(city_id: str, last: str) -> Path:
    station = STATIONS[city_id]
    url = URL.format(id=station["ghcnd_id"], first=station["first"], last=last)
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=180).read()
    frame = pd.read_csv(pd.io.common.BytesIO(raw))[["DATE", "PRCP"]].rename(columns={"DATE": "date", "PRCP": "mm"})
    DATA.mkdir(exist_ok=True)
    out = DATA / f"rain_{city_id}.csv.gz"
    frame.to_csv(out, index=False, compression={"method": "gzip", "mtime": 0})
    meta = {"city": city_id, **station, "source_url": url, "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_bytes": len(raw), "rows": int(len(frame)), "gaps": int(frame["mm"].isna().sum()),
            "first": str(frame["date"].iloc[0]), "last": str(frame["date"].iloc[-1]),
            "unit": "mm of precipitation per calendar day, local standard time"}
    (DATA / f"rain_{city_id}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    return out


def load(city_id: str) -> pd.Series:
    """Rain in mm on a gap-free daily index; a missing day is NaN."""
    path = DATA / f"rain_{city_id}.csv.gz"
    if not path.exists():
        raise SystemExit(f"{path} is missing: run `uv run python rain.py {city_id}`")
    frame = pd.read_csv(path, parse_dates=["date"])
    rain = frame.set_index("date")["mm"]
    return rain.reindex(pd.date_range(rain.index[0], rain.index[-1], freq="D"))


def usgs_table_1(text: str) -> Counter:
    """Landslides per day from the text of Table 1: every MM/DD/YY after the table's first heading."""
    start = [m.start() for m in re.finditer(r"Table 1\.\s+1978.2003 database of 577", text)]
    if len(start) < 2:
        raise ValueError("Table 1 not found: pass the output of `pdftotext -layout of2006-1064.pdf`")
    days: Counter = Counter()
    for month, day, year in re.findall(r"(?<![\d/])(\d\d)/(\d\d)/(\d\d)(?![\d/])", text[start[1]:]):
        century = 1900 if int(year) >= 78 else 2000
        days[f"{century + int(year):04d}-{month}-{day}"] += 1
    return days


def write_usgs(city_id: str, text_path: Path, pdf_sha256: str | None = None) -> Path:
    days = usgs_table_1(text_path.read_text())
    out = DATA / f"landslides_{city_id}_usgs.csv"
    out.write_text("date,landslides\n" + "".join(f"{d},{n}\n" for d, n in sorted(days.items())))
    meta = {"city": city_id, "source": "USGS Open-File Report 2006-1064, Table 1", "source_url": USGS_URL,
            "source_pdf_sha256": pdf_sha256, "landslides": sum(days.values()), "days": len(days),
            "report_says": "577 landslides on 172 days",
            "read_with": "pdftotext -layout, then every MM/DD/YY after the heading of Table 1 (rain.usgs_table_1)"}
    (DATA / f"landslides_{city_id}_usgs.json").write_text(json.dumps(meta, indent=2) + "\n")
    return out


def load_landslides(city_id: str) -> pd.Series:
    frame = pd.read_csv(DATA / f"landslides_{city_id}_usgs.csv", parse_dates=["date"])
    return frame.set_index("date")["landslides"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city", choices=sorted(STATIONS))
    parser.add_argument("--last", default="2026-11-30", help="last day to ask for")
    parser.add_argument("--usgs", type=Path, help="text of the USGS report, from pdftotext -layout")
    parser.add_argument("--usgs-pdf", type=Path, help="the PDF itself, for its SHA-256 in the metadata")
    args = parser.parse_args()
    print(fetch(args.city, args.last), json.loads((DATA / f"rain_{args.city}.json").read_text())["rows"], "rows")
    if args.usgs:
        sha = hashlib.sha256(args.usgs_pdf.read_bytes()).hexdigest() if args.usgs_pdf else None
        print(write_usgs(args.city, args.usgs, sha), json.loads((DATA / f"landslides_{args.city}_usgs.json").read_text()))
