"""Landslide guardian (#i80): rain in, tiered orders out, for the slopes that stay inhabited.

The chain, each link with its source:

  rain            rain.py: daily totals of one NOAA station (public, outside the toolkit)
  threshold       USGS Open-File Report 2006-1064: the cumulative threshold CT, P3 = 3.5 - 0.67 * P15 in
                  inches (88.9 - 0.67 * P15 in mm). P3: rain of the last 3 days. P15: rain of the 15 days
                  before those. The report: on a day the CT is exceeded at one or more of 17 city gauges,
                  one or more landslides happened on 8.4% of days (99 of 1,182), 1978 to 2003.
  tiers           ours, constants below: watch (one more wet day would cross the CT), advisory (CT
                  exceeded), evacuate (CT exceeded and the day's or two days' rain reaches the USGS
                  intensity-duration line I = 82.73 * D^-1.13 mm/h at 24 h or 48 h, held while the
                  3-day rain stays at the line's 72 h value: a proxy, the line is defined on hourly
                  storms of 20 to 55 hours)
  slopes          toolkit: connected groups of 100 m cells in the landslide zone that still carry
                  residents in the plan of a style (tools/designer.py), with roads and nearest shelter
  register        ours: every slope has a steward and an inspection date; overdue ones are escalated
  backtest        the tiers replayed on 1978 to 2003 against the 577 dated landslides of the report

Run:  uv run python landslide.py seattle                 # tables on the screen
      uv run python landslide.py seattle --write --log   # results/seattle/landslide*.json, slopes.geojson, receipts
Method, results and limits: docs/research/landslide-guardian.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage

import rain as rain_data

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path(__file__).resolve().parent / "results"

CT_INTERCEPT_MM = 88.9  # 3.5 inches, USGS OFR 2006-1064
CT_SLOPE = 0.67  # USGS OFR 2006-1064
ID_COEFFICIENT, ID_EXPONENT = 82.73, -1.13  # I = 82.73 * D^-1.13, mm/h and hours, USGS OFR 2006-1064 after Godt (2004)
WATCH_QUANTILE = 0.95  # assumption: "one more wet day" is the 95th percentile of wet days, November to April
WET_MONTHS = (11, 12, 1, 2, 3, 4)  # the report's wet season
INSPECTION_CYCLE_DAYS = 365  # assumption: every inhabited slope is inspected once a year
TIERS = ("none", "watch", "advisory", "evacuate")
ORDERS = {
    "watch": "tell every slope steward; inspect the overdue slopes first, largest first; check drains and culverts",
    "advisory": "warn residents on the slopes; close the roads on the slopes to through traffic; crews on standby",
    "evacuate": "residents of the slopes go to their shelter; roads on the slopes closed; inspect before return",
}


def id_line_mm(hours: float) -> float:
    """Rain in mm over `hours` at the USGS intensity-duration line."""
    return ID_COEFFICIENT * hours ** ID_EXPONENT * hours


def cumulative(rain: pd.Series) -> pd.DataFrame:
    """P3, P15 and the margin over the CT for every day. A missing day counts as no rain."""
    filled = rain.fillna(0.0)
    p3 = filled.rolling(3, min_periods=3).sum()
    p15 = filled.shift(3).rolling(15, min_periods=15).sum()
    return pd.DataFrame({"rain": filled, "p3": p3, "p15": p15, "p2": filled.rolling(2, min_periods=2).sum(),
                         "margin": p3 - (CT_INTERCEPT_MM - CT_SLOPE * p15)})


def watch_mm(rain: pd.Series) -> float:
    wet = rain[rain.index.month.isin(WET_MONTHS) & (rain > 0)]
    return float(wet.quantile(WATCH_QUANTILE))


def tiers(rain: pd.Series, one_more_wet_day_mm: float) -> pd.DataFrame:
    """The tier of every day. The CT counts as exceeded only with measurable rain in the 3 days."""
    frame = cumulative(rain)
    exceeded = (frame["margin"] > 0) & (frame["p3"] > 0)
    intense = (frame["rain"] >= id_line_mm(24)) | (frame["p2"] >= id_line_mm(48))
    still_wet = (exceeded & (frame["p3"] >= id_line_mm(72))).to_numpy()
    evacuate = (exceeded & intense).to_numpy().copy()
    for day in range(1, len(evacuate)):  # an evacuation holds while the 3-day rain stays at the line
        evacuate[day] |= evacuate[day - 1] and still_wet[day]
    tier = np.where(evacuate, "evacuate", np.where(exceeded, "advisory",
                    np.where((frame["margin"] > -one_more_wet_day_mm) & frame["margin"].notna(), "watch", "none")))
    frame["tier"] = tier
    frame.loc[frame["margin"].isna(), "tier"] = "none"
    return frame


def backtest(frame: pd.DataFrame, landslides: pd.Series) -> dict:
    """Per tier: days, days with landslides, landslides. Only the days the landslide record covers."""
    span = frame.loc[landslides.index.min().replace(month=1, day=1):landslides.index.max().replace(month=12, day=31)]
    count = landslides.reindex(span.index).fillna(0)
    out = {"first_day": str(span.index[0].date()), "last_day": str(span.index[-1].date()), "days": int(len(span)),
           "landslides": int(count.sum()), "landslide_days": int((count > 0).sum()), "tiers": {}}
    for name in TIERS:
        on = span["tier"] == name
        out["tiers"][name] = {"days": int(on.sum()), "landslide_days": int((count[on] > 0).sum()),
                              "days_with_3_or_more": int((count[on] >= 3).sum()), "landslides": int(count[on].sum()),
                              "share_of_days_with_a_landslide": float((count[on] > 0).mean()) if on.any() else 0.0}
    alert = span["tier"].isin(["advisory", "evacuate"])
    big = count >= 3
    lead = span["tier"].shift(1).isin(["watch", "advisory", "evacuate"])
    onsets = alert & ~alert.shift(1, fill_value=False)
    out["ct_exceeded"] = {"days": int(alert.sum()), "landslide_days": int((count[alert] > 0).sum()),
                          "share_of_days_with_a_landslide": float((count[alert] > 0).mean()),
                          "share_of_landslide_days_caught": float(alert[count > 0].mean()),
                          "share_of_landslides_caught": float(count[alert].sum() / count.sum()),
                          "days_with_3_or_more_caught": int((alert & big).sum()), "days_with_3_or_more": int(big.sum()),
                          "episodes": int(onsets.sum()), "episodes_with_a_watch_or_alert_the_day_before": int((onsets & lead).sum())}
    out["largest_days"] = [{"date": str(day.date()), "landslides": int(n), "tier": span.at[day, "tier"],
                            "tier_day_before": span["tier"].shift(1).at[day], "p3_mm": float(span.at[day, "p3"]),
                            "p15_mm": float(span.at[day, "p15"])} for day, n in count.nlargest(5).items()]
    return out


def load_per_wet_season(frame: pd.DataFrame) -> dict:
    """Days per tier in an average wet season over the whole rain record: what the orders cost in routine."""
    wet = frame[frame.index.month.isin(WET_MONTHS)]
    seasons = wet.index.year + (wet.index.month >= 11)
    table = wet.groupby([seasons, "tier"]).size().unstack(fill_value=0)
    table = table.iloc[1:-1]  # the first and the last season of the record are cut short
    return {"seasons": int(len(table)), "first_season": int(table.index[0]), "last_season": int(table.index[-1]),
            **{f"{name}_days_mean": float(table[name].mean()) if name in table else 0.0 for name in TIERS[1:]},
            **{f"{name}_days_max": int(table[name].max()) if name in table else 0 for name in TIERS[1:]}}


def is_overdue(last_inspection: str | None, today: pd.Timestamp, cycle_days: int = INSPECTION_CYCLE_DAYS) -> bool:
    """A slope never inspected is overdue; so is one whose last inspection is older than the cycle."""
    return last_inspection is None or (today - pd.Timestamp(last_inspection)).days > cycle_days


def orders_for(tier: str, slopes: list[dict], today: pd.Timestamp) -> list[dict]:
    """The orders of one day: one per tier rule, and one escalation per overdue slope, largest first."""
    if tier == "none":
        return []
    orders = [{"order": tier, "what": ORDERS[tier], "slopes": len(slopes),
               "residents": round(sum(s["residents_plan"] for s in slopes))}]
    for slope in sorted(slopes, key=lambda s: -s["residents_plan"]):
        if is_overdue(slope.get("last_inspection"), today):
            orders.append({"order": "escalate_inspection", "slope": slope["id"], "to": slope["steward"],
                           "residents": round(slope["residents_plan"]), "last_inspection": slope.get("last_inspection")})
    return orders


# ---- the slopes: toolkit data --------------------------------------------------------------------------------

def group_slopes(in_zone_plan: np.ndarray, in_zone_today: np.ndarray, roads: np.ndarray, lon: np.ndarray, lat: np.ndarray,
                 shelters: list[dict], min_residents: float = 1.0) -> list[dict]:
    """Connected groups (8 neighbours) of cells whose plan leaves residents in the zone, largest first."""
    labels, count = ndimage.label(in_zone_plan > 0, structure=np.ones((3, 3)))
    index = np.arange(1, count + 1)
    plan = ndimage.sum(in_zone_plan, labels, index)
    slopes = []
    for label in index[np.argsort(-plan)]:
        cells = labels == label
        residents = float(in_zone_plan[cells].sum())
        if residents < min_residents:
            continue
        weight = in_zone_plan[cells] / residents
        centre_lon, centre_lat = float((lon[cells] * weight).sum()), float((lat[cells] * weight).sum())
        slope = {"id": f"L{len(slopes) + 1:03d}", "cells": int(cells.sum()), "residents_plan": residents,
                 "residents_today": float(in_zone_today[cells].sum()), "road_cells": int(roads[cells].sum()),
                 "lon": centre_lon, "lat": centre_lat, "steward": f"steward of slope L{len(slopes) + 1:03d}, to be named by the city",
                 "last_inspection": None}
        if shelters:
            km = [float(np.hypot((s["lon"] - centre_lon) * 111.32 * np.cos(np.radians(centre_lat)), (s["lat"] - centre_lat) * 110.57))
                  for s in shelters]
            nearest = int(np.argmin(km))
            slope |= {"shelter": shelters[nearest]["id"], "shelter_km": km[nearest]}
        slopes.append(slope)
    return slopes


def city_slopes(key: str, style: str) -> dict:
    """Slopes of a city from the toolkit exports and the plan of a style. Needs tools/ on the path."""
    sys.path.insert(0, str(ROOT / "tools"))
    import citybench
    import designer
    from rasterio import features

    cards, styles, _, city, _ = designer.run(key, ROOT, [style])
    inputs = city["inputs"]
    inside, shape, transform = inputs["inside"], inputs["shape"], inputs["profile"]["transform"]
    share = inputs["shares"]["landslide"]

    def grid(values: np.ndarray) -> np.ndarray:
        full = np.zeros(shape)
        full[inside] = values
        return full

    index = citybench.files_by_call_id(ROOT)
    shapes_ref = (index[inputs["city"]["grids"][0]].get("arguments", {}).get("area") or {}).get("shapes_ref")
    roads, road_files = np.zeros(shape, bool), []
    for record in index.values():
        args = record.get("arguments", {})
        if record.get("tool") == "export_features" and args.get("kind") == "roads" and record.get("files") \
                and (args.get("area") or {}).get("shapes_ref") == shapes_ref:
            path = record["files"][0]["path"]
            lines = [f["geometry"] for f in json.loads((ROOT / path).read_text())["features"] if f.get("geometry")]
            roads |= features.rasterize(lines, out_shape=shape, transform=transform, fill=0, all_touched=True, dtype="uint8").astype(bool)
            road_files.append(path)
    rows, cols = np.indices(shape)
    lon, lat = transform.c + (cols + 0.5) * transform.a, transform.f + (rows + 0.5) * transform.e
    shelter_path = ROOT / "data" / "siting" / f"{key}-shelters.geojson"
    shelters = [{"id": f["id"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
                for f in json.loads(shelter_path.read_text())["features"]] if shelter_path.exists() else []
    plan, today = cards[1]["_plan"], inputs["today"]
    slopes = group_slopes(grid(plan * share), grid(today * share), roads, lon, lat, shelters)
    files = list(dict.fromkeys(city["sources"] + road_files + ["tools/styles.json"]
                               + ([str(shelter_path.relative_to(ROOT))] if shelters else [])))
    by_path = {f["path"]: call_id for call_id, record in index.items() for f in record.get("files", [])}
    return {"city": city["name"], "style": style, "style_title": styles[style]["title"], "slopes": slopes, "sources": files,
            "call_ids": [by_path[p] for p in files if p in by_path],
            "residents_in_zone_plan": float((plan * share).sum()), "residents_in_zone_today": float((today * share).sum()),
            "residents_on_touched_cells_plan": float(plan[share > citybench.TOUCHED].sum()),
            "residents_on_touched_cells_today": float(today[share > citybench.TOUCHED].sum())}


# ---- one run -------------------------------------------------------------------------------------------------

def replay(frame: pd.DataFrame, landslides: pd.Series, slopes: list[dict], first: str, last: str) -> list[dict]:
    days = []
    for day, row in frame.loc[first:last].iterrows():
        orders = orders_for(row["tier"], slopes, day)
        days.append({"date": str(day.date()), "rain_mm": float(row["rain"]), "p3_mm": float(row["p3"]), "p15_mm": float(row["p15"]),
                     "margin_mm": float(row["margin"]), "tier": row["tier"], "landslides_recorded": int(landslides.get(day, 0)),
                     "orders": orders[:1], "escalations": len(orders) - 1 if orders else 0})
    return days


def run(key: str, style: str = "compact_sponge") -> dict:
    rain = rain_data.load(key)
    landslides = rain_data.load_landslides(key)
    one_more = watch_mm(rain)
    frame = tiers(rain, one_more)
    register = city_slopes(key, style)
    slopes = register["slopes"]
    worst = landslides.idxmax()
    latest = frame.iloc[-1]
    return {
        "city": register["city"], "key": key, "style": style, "style_title": register["style_title"],
        "rain": json.loads((rain_data.DATA / f"rain_{key}.json").read_text()),
        "settings": {"ct_mm": f"P3 > {CT_INTERCEPT_MM} - {CT_SLOPE} * P15, with rain in the 3 days", "watch_within_mm": one_more,
                     "watch_rule": f"{WATCH_QUANTILE:.0%} quantile of wet days, November to April, whole record",
                     "evacuate_day_mm": id_line_mm(24), "evacuate_two_day_mm": id_line_mm(48),
                     "evacuate_hold_three_day_mm": id_line_mm(72),
                     "inspection_cycle_days": INSPECTION_CYCLE_DAYS, "orders": ORDERS},
        "backtest": backtest(frame, landslides), "routine": load_per_wet_season(frame),
        "slopes": {k: v for k, v in register.items() if k not in ("slopes", "sources", "call_ids", "city", "style", "style_title")}
        | {"count": len(slopes), "road_cells": int(sum(s["road_cells"] for s in slopes)),
           "largest": slopes[:10], "overdue_today": sum(is_overdue(s["last_inspection"], frame.index[-1]) for s in slopes)},
        "all_slopes": slopes,
        "replay": {"event": str(worst.date()), "days": replay(frame, landslides, slopes, worst - pd.Timedelta(days=10), worst + pd.Timedelta(days=4))},
        "latest": {"date": str(frame.index[-1].date()), "tier": latest["tier"], "p3_mm": float(latest["p3"]), "p15_mm": float(latest["p15"]),
                   "margin_mm": float(latest["margin"])},
        "sources": {"toolkit_files": register["sources"], "call_ids": register["call_ids"],
                    "own_data": [f"response_agent/data/rain_{key}.csv.gz", f"response_agent/data/landslides_{key}_usgs.csv"],
                    "threshold": "USGS Open-File Report 2006-1064, " + rain_data.USGS_URL},
    }


def markdown(result: dict) -> str:
    b, s, r, settings = result["backtest"], result["slopes"], result["routine"], result["settings"]
    ct = b["ct_exceeded"]
    lines = [f"### {result['city']}: landslide guardian, {result['style_title']}", "",
             f"**Slopes**: {s['count']} inhabited slopes, {s['residents_in_zone_plan']:,.0f} residents in the landslide zone in the plan "
             f"({s['residents_in_zone_today']:,.0f} today), {s['road_cells']:,} road cells on them. {s['overdue_today']} have no inspection on record.", "",
             f"**Backtest** {b['first_day']} to {b['last_day']} ({b['days']:,} days, {b['landslides']} landslides on {b['landslide_days']} days), "
             f"one station ({result['rain']['station']}):", "",
             "| Tier | Days | Days with a landslide | Share | Days with 3 or more | Landslides |", "|---|---|---|---|---|---|"]
    for name in TIERS:
        t = b["tiers"][name]
        lines.append(f"| {name} | {t['days']:,} | {t['landslide_days']} | {t['share_of_days_with_a_landslide']:.1%} | {t['days_with_3_or_more']} | {t['landslides']} |")
    lines += ["", f"CT exceeded (advisory or evacuate): {ct['days']:,} days, a landslide on {ct['share_of_days_with_a_landslide']:.1%} of them; "
                  f"{ct['share_of_landslide_days_caught']:.0%} of landslide days and {ct['share_of_landslides_caught']:.0%} of landslides fall on such days; "
                  f"{ct['days_with_3_or_more_caught']} of {ct['days_with_3_or_more']} days with 3 or more. "
                  f"{ct['episodes_with_a_watch_or_alert_the_day_before']} of {ct['episodes']} episodes had a watch the day before.", "",
              f"**Routine** over {r['seasons']} wet seasons: watch {r['watch_days_mean']:.1f} days a season, advisory {r['advisory_days_mean']:.1f}, "
              f"evacuate {r['evacuate_days_mean']:.2f} (most in one season: {r['watch_days_max']}, {r['advisory_days_max']}, {r['evacuate_days_max']}).", "",
              f"Watch: within {settings['watch_within_mm']:.1f} mm of the CT. Evacuate: CT exceeded and {settings['evacuate_day_mm']:.1f} mm in a day "
              f"or {settings['evacuate_two_day_mm']:.1f} mm in two, held while 3 days keep {settings['evacuate_hold_three_day_mm']:.1f} mm.", "", f"**Replay** around {result['replay']['event']}:", "",
              "| Day | Rain mm | P3 | P15 | Margin | Tier | Landslides recorded |", "|---|---|---|---|---|---|---|"]
    for day in result["replay"]["days"]:
        lines.append(f"| {day['date']} | {day['rain_mm']:.1f} | {day['p3_mm']:.1f} | {day['p15_mm']:.1f} | {day['margin_mm']:+.1f} | {day['tier']} | {day['landslides_recorded']} |")
    return "\n".join(lines)


def geojson(result: dict) -> dict:
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": s["id"], "geometry": {"type": "Point", "coordinates": [round(s["lon"], 6), round(s["lat"], 6)]},
         "properties": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items() if k not in ("lon", "lat")}
         | {"call_ids": result["sources"]["call_ids"]}} for s in result["all_slopes"]]}


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    base, b, s, r = f"{result['key']}.landslide", result["backtest"], result["slopes"], result["routine"]
    ct = b["ct_exceeded"]
    numbers = [(f"{base}.slopes.count", json.dumps(s["count"]), "slopes"),
               (f"{base}.slopes.residents_in_zone_plan", json.dumps(round(s["residents_in_zone_plan"], 1)), "residents"),
               (f"{base}.slopes.residents_in_zone_today", json.dumps(round(s["residents_in_zone_today"], 1)), "residents"),
               (f"{base}.slopes.road_cells", json.dumps(s["road_cells"]), "cells"),
               (f"{base}.settings.watch_within_mm", json.dumps(round(result["settings"]["watch_within_mm"], 1)), "mm"),
               (f"{base}.backtest.ct_days", json.dumps(ct["days"]), "days"),
               (f"{base}.backtest.ct_landslide_days", json.dumps(ct["landslide_days"]), "days"),
               (f"{base}.backtest.ct_share_of_days_with_a_landslide", json.dumps(round(ct["share_of_days_with_a_landslide"], 4)), "share"),
               (f"{base}.backtest.share_of_landslide_days_caught", json.dumps(round(ct["share_of_landslide_days_caught"], 4)), "share"),
               (f"{base}.backtest.share_of_landslides_caught", json.dumps(round(ct["share_of_landslides_caught"], 4)), "share"),
               (f"{base}.backtest.days_with_3_or_more_caught", json.dumps(ct["days_with_3_or_more_caught"]), "days"),
               (f"{base}.backtest.days_with_3_or_more", json.dumps(ct["days_with_3_or_more"]), "days"),
               (f"{base}.backtest.episodes", json.dumps(ct["episodes"]), "episodes"),
               (f"{base}.backtest.episodes_with_warning_day_before", json.dumps(ct["episodes_with_a_watch_or_alert_the_day_before"]), "episodes")]
    for name in TIERS[1:]:
        numbers += [(f"{base}.backtest.{name}.days", json.dumps(b["tiers"][name]["days"]), "days"),
                    (f"{base}.backtest.{name}.landslide_days", json.dumps(b["tiers"][name]["landslide_days"]), "days"),
                    (f"{base}.backtest.{name}.landslides", json.dumps(b["tiers"][name]["landslides"]), "landslides"),
                    (f"{base}.routine.{name}_days_mean", json.dumps(round(r[f"{name}_days_mean"], 2)), "days per wet season")]
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city", choices=sorted(rain_data.STATIONS))
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true", help="results/<city>/landslide.json, landslide_replay.json, slopes.geojson")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (tools/calllog.py)")
    args = parser.parse_args(argv)
    result = run(args.city, args.style)
    print(markdown(result))
    if args.write:
        out = RESULTS / args.city
        out.mkdir(parents=True, exist_ok=True)
        (out / "landslide.json").write_text(json.dumps({k: v for k, v in result.items() if k not in ("all_slopes", "replay")}, indent=1, ensure_ascii=False) + "\n")
        (out / "landslide_replay.json").write_text(json.dumps(result["replay"], indent=1, ensure_ascii=False) + "\n")
        (out / "slopes.geojson").write_text(json.dumps(geojson(result), ensure_ascii=False) + "\n")
        print(f"\nwrote results/{args.city}/landslide.json, landslide_replay.json and slopes.geojson")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        calllog.make_own_record(
            ROOT, step="response_agent/landslide.py: the USGS cumulative rain threshold (OFR 2006-1064, P3 = 88.9 - 0.67 * P15 mm) on the daily "
                       f"rain of {result['rain']['station']} (NOAA GHCN-Daily), replayed against the 577 dated landslides of the report's Table 1; "
                       f"slopes = connected 100 m cells of the landslide zone with residents in the plan of style {result['style']}",
            sources=result["sources"]["toolkit_files"] + result["sources"]["own_data"], numbers=numbers, writer="response_agent/landslide.py")
        print(f"logged {len(numbers)} numbers under {args.city}.landslide.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
