"""Combined feasibility probe for #i134; does not adopt or overwrite the shown plan."""
import json
from pathlib import Path

import numpy as np

import designer
import energy
import rehousing
import scorecard


def main():
    root = Path(__file__).resolve().parents[1]
    city, context = scorecard.city_context("seattle", root)
    inputs = city["inputs"]
    shared, styles = designer.load_styles()
    shared = designer.rules_of_city(shared, "seattle")
    floor = energy.value(context["energy_constants"], "floor_m2_per_person", context["country"])
    style = designer.fit_height_limit(styles["compact_sponge"], shared, floor)
    original = inputs["homes_ha"].copy()
    built = inputs["area_ha"] * np.nan_to_num(city["bands"]["land_cover:built-up"])[inputs["inside"]]
    inputs["homes_ha"] = np.where(original > 0, built, 0.)
    settings = designer.plan_settings(style, shared, inputs)
    barred = np.logical_or.reduce([s > 0 for s in inputs["shares"].values()])
    barred |= settings["also_barred"] | inputs["_held"] | (inputs["to_settled_m"] > shared["edge_m"])
    upper = np.maximum(inputs["today"], np.where(barred, 0., style["cap"] * inputs["homes_ha"] * (1 - style["green_reserve"])))
    print("Solving built-up-only, zero tolerance, max eight floors", flush=True)
    solved = rehousing.solve_full(inputs["today"], inputs["shares"], upper, tolerance=0., built=inputs["built"],
                                 keep={"rail": inputs["near_rail"]}, blocks=inputs["blocks"],
                                 block_xy_km=inputs["block_xy_km"], held=inputs["_held"])
    plan = solved.pop("plan")
    grown = plan > inputs["today"] + .5
    floors = designer.floors_needed(plan, inputs["homes_ha"], style, shared, floor)
    result = {**solved, "movers": float(np.maximum(inputs["today"] - plan, 0).sum()),
              "receiving_cells": int(grown.sum()), "ground_ha": float(inputs["homes_ha"][grown].sum() * .9),
              "max_floors": float(floors[grown].max()), "median_floors": float(np.median(floors[grown])),
              "residents": float(plan.sum()), "hazards": {h: float(s @ plan) for h, s in inputs["shares"].items()},
              "rail_today": float(inputs["today"][inputs["near_rail"]].sum()), "rail_plan": float(plan[inputs["near_rail"]].sum())}
    print(json.dumps(result, indent=1), flush=True)
    out = root / "runs" / "revision-probe"
    out.mkdir(parents=True, exist_ok=True)
    (out / "probe.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "probe.npz", plan=plan)


if __name__ == "__main__":
    main()
