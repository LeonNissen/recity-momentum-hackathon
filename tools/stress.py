"""Stress test (#i64): does a style's plan still hold when each hazard is taken one step worse?

The plan keeps new homes out of the worst case the toolkit counts. This tool asks what happens one tier beyond
that worst case, with the data the toolkit already gave us (no new call):

  flood_margin          a cell within one cell (100 m, diagonals included) of any cell the river or coastal flood touches
  flood_whole_cell      a cell the river flood touches counts with all its residents, not with its flooded share
  wildfire_margin       a cell within one cell of any cell in the wildland-urban interface
  liquefaction_lower    the zone plus the next class down (high and very high, plus moderate)
  landslide_lower       the zone plus the next class down (moderate and above, plus low)

Per style and tier: residents on that ground today, in the plan, and how many of the plan's arriving residents land
on it. A tier "holds" when no arriving resident lands on it and the count does not rise. Then the plan is solved
again with the margins barred for new homes (`rehousing.evaluate(also_barred=...)`), to show what the stricter
rule costs. A tier is our own widening of the toolkit's zone, an assumption: it is not a second hazard map.

Run:  uv run python tools/stress.py --city seattle                  # table on the screen
      uv run python tools/stress.py --city seattle --write --log    # docs/design/<city>/stress-test.md, data/stress/<city>.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import designer  # noqa: E402
import rehousing  # noqa: E402

# name -> (label, what the tier adds to the counted zone, the caption word)
TIERS = {
    "flood_margin": ("Within 100 m of the flood edge", "one cell around every cell the river or coastal flood touches"),
    "flood_whole_cell": ("River flood, whole cell", "all residents of a cell the 1-in-500-year river flood touches"),
    "wildfire_margin": ("Within 100 m of the wildfire edge", "one cell around every cell in the wildland-urban interface"),
    "liquefaction_lower": ("Liquefaction, one class lower", "classes high and very high, plus moderate"),
    "landslide_lower": ("Landslide, one class lower", "classes moderate and above, plus low"),
}
LOWER_CLASS = {"liquefaction_lower": ("liquefaction", "moderate"), "landslide_lower": ("landslide", "low")}


def margin(touched: np.ndarray, cells: int = 1) -> np.ndarray:
    """The mask grown by `cells` in all eight directions: a cell next to a touched cell is in the margin."""
    return ndimage.binary_dilation(touched, structure=np.ones((3, 3), bool), iterations=cells)


def tier_shares(bands: dict[str, np.ndarray], inside: np.ndarray) -> dict[str, np.ndarray]:
    """Per tier, the share of each city cell that lies on the tier's ground (flat over the cells of the city).
    A cell without data for a class map counts as outside, as in the toolkit's own count."""
    def band(name):
        return np.nan_to_num(bands[name]) if name in bands else np.zeros(inside.shape)

    touched = citybench.TOUCHED
    flood = (band("flood_river:in_zone") > touched) | (band("flood_coast") > touched)
    out = {
        "flood_margin": margin(flood).astype(float),
        "flood_whole_cell": (band("flood_river:in_zone") > touched).astype(float),
        "wildfire_margin": margin(band("wildfire:in_zone") > touched).astype(float),
    }
    for name, (hazard, lower) in LOWER_CLASS.items():
        out[name] = np.clip(band(f"{hazard}:in_zone") + band(f"{hazard}:{lower}"), 0.0, 1.0)
    return {name: share[inside] for name, share in out.items()}


def check(today: np.ndarray, plan: np.ndarray, shares: dict[str, np.ndarray]) -> dict[str, dict]:
    """Per tier: residents on its ground today and in the plan, and the plan's arriving residents on it."""
    arriving = np.maximum(0.0, plan - today)
    rows = {}
    for name, share in shares.items():
        now, then, new = float(share @ today), float(share @ plan), float(share @ arriving)
        rows[name] = {"residents_today": now, "residents_plan": then, "arriving": new,
                      "holds": new < 0.5 and then <= now + 0.5}
    return rows


def run(key: str, root: Path, names: list[str] | None = None) -> dict:
    cards, styles, shared, city, _ = designer.run(key, root, names)
    inputs = city["inputs"]
    today = inputs["today"]
    shares = tier_shares(city["bands"], inputs["inside"])
    barred = rehousing.edge_margin(inputs, 1)  # the cells of the two margin tiers
    free_ha = {name: float(inputs["homes_ha"][share <= citybench.TOUCHED].sum()) for name, share in shares.items()}
    result = {"city": city["name"], "key": key, "margin_cells_in_styles_json": int(shared.get("margin_cells", 0)), "sources": city["sources"], "homes_ha": float(inputs["homes_ha"].sum()),
              "homes_ha_outside_tier": free_ha, "styles": {}}
    for card in cards[1:]:
        name, style = card["design"], styles[card["design"]]
        strict = rehousing.evaluate(inputs, style["cap"], rules="v2",
                                    **{**designer.plan_settings(style, shared, inputs), "also_barred": barred})
        result["styles"][name] = {
            "title": style["title"], "cap": style["cap"],
            "plan": {"moved": card["moved"], "mean_move_km": card["mean_move_km"],
                     "any_zone": float(np.maximum.reduce(list(inputs["shares"].values())) @ card["_plan"]),
                     "tiers": check(today, card["_plan"], shares)},
            "strict": {"moved": strict["moved"], "mean_move_km": strict["mean_move_km"], "any_zone": strict["union_low_plan"],
                       "hazards": {h: v["residents_plan"] for h, v in strict["hazards"].items()},
                       "tiers": check(today, strict["_plan"], shares)},
        }
    return result


def markdown(result: dict) -> str:
    lines = [f"# Stress test: {result['city']}, one tier beyond the worst case", "",
             "Generated by `tools/stress.py` (#i64). Our own widening of the toolkit's zones on the logged 100 m grids, an "
             "assumption and not a second hazard map: the margins are one cell (100 m) around the counted zone, the class "
             "tiers add the next class down of the 1 km liquefaction and landslide maps. **Arriving** = residents the plan "
             "newly places on that ground. A tier holds when nobody arrives on it and its count does not rise. "
             f"Numbers: `data/stress/{result['key']}.json`, receipts `{result['key']}.stress.<style>.*`.", ""]
    lines += ["| Tier | What it adds | Built-up + open ground outside it, ha |", "|---|---|---|"]
    for name, (label, adds) in TIERS.items():
        lines.append(f"| {label} | {adds} | {result['homes_ha_outside_tier'][name]:,.0f} of {result['homes_ha']:,.0f} |")
    for name, s in result["styles"].items():
        lines += ["", f"## {s['title']} (cap {s['cap']:.0f})", "",
                  "| Tier | Residents today | In the plan | Arriving | Holds | With margins barred: in the plan | Arriving |",
                  "|---|---|---|---|---|---|---|"]
        for tier, (label, _) in TIERS.items():
            p, q = s["plan"]["tiers"][tier], s["strict"]["tiers"][tier]
            lines.append(f"| {label} | {p['residents_today']:,.0f} | {p['residents_plan']:,.0f} | {p['arriving']:,.0f} | "
                         f"{'yes' if p['holds'] else 'no'} | {q['residents_plan']:,.0f} | {q['arriving']:,.0f} |")
        lines += ["", f"Margins barred for new homes (flood and wildfire edge): {s['strict']['any_zone']:,.0f} residents left in a "
                      f"counted zone instead of {s['plan']['any_zone']:,.0f}, {s['strict']['moved']:,.0f} moved instead of "
                      f"{s['plan']['moved']:,.0f}, mean move {s['strict']['mean_move_km']:.2f} km instead of {s['plan']['mean_move_km']:.2f}."]
    return "\n".join(lines) + "\n"


def own_numbers(result: dict) -> list[tuple[str, str, str]]:
    numbers = []
    for name, s in result["styles"].items():
        k = f"{result['key']}.stress.{name}"
        for variant in ("plan", "strict"):
            numbers.append((f"{k}.{variant}.any_zone", json.dumps(round(s[variant]["any_zone"], 1)), "residents"))
            numbers.append((f"{k}.{variant}.moved", json.dumps(round(s[variant]["moved"], 1)), "residents"))
            for tier, row in s[variant]["tiers"].items():
                for what in ("residents_today", "residents_plan", "arriving"):
                    numbers.append((f"{k}.{variant}.{tier}.{what}", json.dumps(round(row[what], 1)), "residents"))
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of citybench.CITIES")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all")
    parser.add_argument("--write", action="store_true", help="docs/design/<city>/stress-test.md and data/stress/<city>.json")
    parser.add_argument("--log", action="store_true", help="log the numbers as own numbers (calllog)")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    result = run(args.city, root, [s for s in args.styles.split(",") if s] or None)
    text = markdown(result)
    print(text)
    if args.write:
        doc = root / "docs" / "design" / args.city / "stress-test.md"
        data = root / "data" / "stress" / f"{args.city}.json"
        doc.parent.mkdir(parents=True, exist_ok=True)
        data.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(text)
        data.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
        print(f"wrote {doc.relative_to(root)} and {data.relative_to(root)}")
    if args.log:
        import calllog

        numbers = own_numbers(result)
        calllog.make_own_record(
            root, step="tools/stress.py: the styles' plans of tools/designer.py counted on ground one tier beyond each counted zone "
                       "(one cell around the flood and wildfire zones, the next liquefaction and landslide class down), and the "
                       "same plans solved again with the two margins barred for new homes",
            sources=result["sources"] + ["tools/styles.json"], numbers=numbers, writer="tools/stress.py")
        print(f"logged {len(numbers)} numbers under {args.city}.stress.*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
