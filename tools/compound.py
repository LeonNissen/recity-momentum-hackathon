"""Search paired shelter closures and replay the best single extra site (#i90)."""

import argparse
import itertools
import json

import numpy as np

import citybench
import designer
import heritage
import siting
import stress

TIERS = ("flood_margin", "wildfire_margin", "liquefaction_lower", "landslide_lower")


def covered(reach, sites):
    return np.asarray(reach[sites].sum(axis=0)).ravel() > 0


def search(reach, residents, sites, closed):
    """Minimise the largest loss of baseline access over every pair, with at most one new site."""
    baseline = covered(reach, sites)
    pairs = list(itertools.combinations(sorted(closed), 2))
    worst = np.zeros(reach.shape[0])
    scenarios = []

    def displaced(mask, network):
        available = network[~mask[network]]
        return np.where(baseline & ~covered(reach, available), residents, 0.0)

    singles = {name: float(displaced(mask, sites).sum()) for name, mask in closed.items()}
    for a, b in pairs:
        mask = closed[a] | closed[b]
        lost = displaced(mask, sites)
        # Every row is one possible addition. A closed site restores nobody.
        restored = np.where(mask, 0.0, reach @ lost)
        worst = np.maximum(worst, lost.sum() - restored)
        scenarios.append({"hazards": [a, b], "closed": int(mask[sites].sum()), "lost": float(lost.sum())})

    scenarios.sort(key=lambda s: (-s["lost"], s["hazards"]))
    best = int(worst.argmin())
    improve = worst[best] < scenarios[0]["lost"] - 1e-6
    repaired = np.append(sites, best) if improve else sites
    for scenario in scenarios:
        a, b = scenario["hazards"]
        mask = closed[a] | closed[b]
        remaining = float(displaced(mask, repaired).sum())
        scenario.update(remaining=remaining, restored=scenario["lost"] - remaining)
    if not np.isclose(max(s["remaining"] for s in scenarios), worst[best], atol=1e-6, rtol=0):
        raise ValueError("Replay disagrees with candidate search")
    return {"covered": float(residents[baseline].sum()), "already_outside": float(residents[~baseline].sum()),
            "single_losses": singles, "pairs": scenarios}, best if improve else None


def run(key, root):
    source = f"data/siting/{key}.json"
    saved = json.loads((root / source).read_text())
    cards, _, _, city, _ = designer.run(key, root, [saved["style"]])
    inputs = city["inputs"]
    plan = cards[1]["_plan"]
    inside = inputs["inside"]
    xy = siting.cell_xy_m(inside, inputs["area_ha"])
    eligible = np.maximum.reduce(list(inputs["shares"].values())) <= citybench.TOUCHED
    cells = np.flatnonzero(eligible & (inputs["homes_ha"] > 0))
    distance = saved["settings"]["shelter_reach_m"]
    reach = siting.reach_matrix(xy[cells], xy, distance)
    transform = inputs["profile"]["transform"]
    rows, cols = np.nonzero(inside)
    # Retained planned sites may have no built-up receiving ground. Keep them in
    # the closure diagnostic without offering their land for new housing.
    city_index = {(r, c): i for i, (r, c) in enumerate(zip(rows, cols))}
    retained = []
    for site in saved["shelters"]["sites"]:
        col, row = ~transform * (site["lon"], site["lat"])
        retained.append(city_index[(int(np.floor(row)), int(np.floor(col)))])
    cells = np.union1d(cells, retained)
    reach = siting.reach_matrix(xy[cells], xy, distance)
    index = {(rows[c], cols[c]): i for i, c in enumerate(cells)}
    sites = []
    for site in saved["shelters"]["sites"]:
        col, row = (~transform) * (site["lon"], site["lat"])
        sites.append(index[int(np.floor(row)), int(np.floor(col))])
    tiers = stress.tier_shares(city["bands"], inside)
    closed = {name: tiers[name][cells] > citybench.TOUCHED for name in TIERS}
    result, best = search(reach, plan, np.array(sites, dtype=int), closed)
    if not np.isclose(result["covered"], saved["shelters"]["residents_covered_plan"], rtol=0, atol=0.5):
        raise ValueError("Baseline differs from the saved shelter plan. Refresh siting before replay.")
    extra = None
    if best is not None:
        cell = cells[best]
        lon, lat = transform * (cols[cell] + 0.5, rows[cell] + 0.5)
        extra = {"lon": float(lon), "lat": float(lat), "closed_by": [k for k in TIERS if closed[k][best]]}
    sources = [source, *saved["sources"], "tools/scorecard_constants.json", "tools/energy_constants.json"]
    districts = heritage.districts_file(key, root)
    if districts.exists():
        sources.append(str(districts.relative_to(root)))
    return {"city": key, "style": saved["style"], "sites": len(sites), "reach_m": distance,
            "candidate_cells": len(cells), "extra_site": extra, "residents": float(plan.sum()),
            "sources": sources, "call_ids": saved["call_ids"], **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", required=True)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    root = citybench.repo_root()
    result = run(args.city, root)
    text = json.dumps(result, indent=1)
    print(text)
    if args.write:
        out = root / "data/compound" / f"{args.city}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n")
    if args.log:
        import calllog

        prefix = f"{args.city}.compound.{result['style']}"
        numbers = [(f"{prefix}.{name}", str(result[name]), "residents") for name in ("covered", "already_outside")]
        for name, loss in result["single_losses"].items():
            numbers.append((f"{prefix}.{name}.lost", str(loss), "residents"))
        for pair in result["pairs"]:
            key = ".".join(pair["hazards"])
            for name in ("lost", "remaining", "restored"):
                numbers.append((f"{prefix}.{key}.{name}", str(pair[name]), "residents"))
        calllog.make_own_record(root, step="Close shelters touched by each pair of extended zones. Count newly "
                                "uncovered residents, minimise the worst loss with one extra site and replay all pairs.",
                                sources=result["sources"], numbers=numbers, writer="tools/compound.py")


if __name__ == "__main__":
    main()
