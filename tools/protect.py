"""Protect those who stay: how far the residents a plan leaves in a zone are from safe ground, and the wildfire edge (#i65).

A plan moves most residents out of the worst-case zones, never all. For the ones who stay this tool measures two
in-place answers the toolkit's maps do not count:

- **Refuge reach.** For each ground hazard (river flood, coastal flood, landslide, liquefaction): the residents still in
  the zone and the share of them within `REFUGE_M` of a refuge cell. Until shelter sites exist (#i17) a refuge is any
  land cell of the city outside all four ground zones. Distances are straight lines between 100 m cell centres, so
  they are a floor of the walk.
- **Wildfire edge.** The ring of wild vegetation (tree cover, shrubland, grassland, half the cell or more, under one
  resident) that touches a settled cell of the wildfire zone: where a fuel break and defensible space would go. Its
  area, and the residents of the zone who live next to it.

    uv run python tools/protect.py --city seattle                      # all styles, table
    uv run python tools/protect.py --city seattle --styles compact_sponge
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402
import rehousing  # noqa: E402

REFUGE_M = 400.0  # the ticket's reach; the mean evacuation walk in Tōhoku 2011 was about 450 m (city-design-principles.md)
GROUND_ZONES = ("flood_river", "flood_coast", "landslide", "liquefaction")
WILD_CLASSES = ("tree cover", "shrubland", "grassland")
WILD_SHARE = 0.5  # a ring cell is at least half wild vegetation
SETTLED = 1.0  # residents in the zone part of a cell from which it counts as settled


def wild_share(inputs: dict, root: Path) -> np.ndarray:
    """Share of each city cell under tree cover, shrubland or grassland, from the city's logged land-cover grid."""
    bands = citybench.load_city(inputs["city"], root, citybench.files_by_call_id(root))[0]
    return np.add.reduce([np.nan_to_num(bands[f"land_cover:{c}"]) for c in WILD_CLASSES])[inputs["inside"]]


def measure(inputs: dict, plan: np.ndarray, wild: np.ndarray) -> dict:
    """Refuge reach per ground hazard and the wildfire edge ring, for residents per cell `plan` (cells inside the city)."""
    shape, inside, shares = inputs["shape"], inputs["inside"], inputs["shares"]

    def grid(flat, fill=0.0):
        g = np.full(shape, fill, dtype=float)
        g[inside] = flat
        return g

    ground = np.maximum.reduce([shares[z] for z in GROUND_ZONES])
    land = (inputs["homes_ha"] > 0) | (inputs["built"] > 0) | (plan >= SETTLED)
    refuge = land & (ground == 0)
    to_refuge = rehousing.distance_m(grid(refuge) > 0, inputs["area_ha"])[inside]
    reach = {}
    for zone in GROUND_ZONES:
        staying = plan * shares[zone]
        total = float(staying.sum())
        near = float(staying[to_refuge <= REFUGE_M].sum())
        reach[zone] = {
            "residents": total, "within_reach": near, "share_within_reach": near / total if total else None,
            "mean_m": float(staying @ np.where(np.isfinite(to_refuge), to_refuge, 0.0) / total) if total else None,
            "farthest_m": float(to_refuge[staying >= SETTLED].max()) if (staying >= SETTLED).any() else None,
        }
    every = plan * ground  # residents in the zone that covers most of their cell: a floor of "in any ground zone"
    total = float(every.sum())
    near = float(every[to_refuge <= REFUGE_M].sum())
    reach["any_ground_zone"] = {"residents": total, "within_reach": near, "share_within_reach": near / total if total else None}

    fire = plan * shares["wildfire"]
    settled = grid(fire >= SETTLED) > 0
    around = np.ones((3, 3), bool)
    ring = grid((plan < SETTLED) & (wild >= WILD_SHARE)) > 0
    ring &= ndimage.binary_dilation(settled, structure=around)
    beside = (ndimage.binary_dilation(ring, structure=around) & settled)[inside]
    fire_total = float(fire.sum())
    covered = float(fire[beside].sum())
    return {
        "refuge_m": REFUGE_M, "refuge_cells": int(refuge.sum()), "reach": reach,
        "wildfire": {"residents": fire_total, "ring_cells": int(ring.sum()),
                     "ring_ha": float((inputs["area_ha"] * wild)[ring[inside]].sum()),
                     "residents_beside_ring": covered, "share_beside_ring": covered / fire_total if fire_total else None},
    }


def table(name: str, today: dict, plan: dict) -> str:
    lines = [f"{name}: residents who stay in a zone, and the share within {plan['refuge_m']:.0f} m of ground outside the four ground zones",
             f"{'zone':<16}{'today':>10}{'in reach':>10}{'plan':>10}{'in reach':>10}{'mean m':>8}{'farthest m':>12}"]
    for zone, p in plan["reach"].items():
        t = today["reach"][zone]

        def share(v):
            return "-" if v["share_within_reach"] is None else f"{v['share_within_reach']:.0%}"

        mean = "-" if p.get("mean_m") is None else f"{p['mean_m']:.0f}"
        far = "-" if p.get("farthest_m") is None else f"{p['farthest_m']:.0f}"
        lines.append(f"{zone:<16}{t['residents']:>10,.0f}{share(t):>10}{p['residents']:>10,.0f}{share(p):>10}{mean:>8}{far:>12}")
    w, w0 = plan["wildfire"], today["wildfire"]
    beside = "-" if w["share_beside_ring"] is None else f"{w['share_beside_ring']:.0%}"
    lines.append(f"wildfire: {w0['residents']:,.0f} residents in the zone today, {w['residents']:,.0f} in the plan; edge ring "
                 f"{w['ring_ha']:,.0f} ha in {w['ring_cells']:,} cells, {w['residents_beside_ring']:,.0f} residents beside it ({beside})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import designer

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--styles", default="", help="comma-separated style names; default all")
    args = parser.parse_args(argv)
    root = citybench.repo_root()
    cards, styles, _, city, _ = designer.run(args.city, root, [s for s in args.styles.split(",") if s] or None)
    inputs = city["inputs"]
    wild = wild_share(inputs, root)
    today = measure(inputs, inputs["today"], wild)
    for card in cards[1:]:
        print(table(f"{city['name']}, {styles[card['design']]['title']}", today, measure(inputs, card["_plan"], wild)), end="\n\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
