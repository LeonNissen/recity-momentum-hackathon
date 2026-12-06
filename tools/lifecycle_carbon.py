"""Our Seattle carbon screening estimate (#i151); stdlib only, current style outputs are read-only.

uv run python tools/lifecycle_carbon.py --write --log
uv run python tools/lifecycle_carbon.py --check-current
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACTORS = Path("tools/lifecycle_carbon_factors.json")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_path(inputs: dict) -> Path:
    fingerprint = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:16]
    return Path(f"data/lifecycle-carbon/{inputs['city']}-{inputs['style']}-inputs-{fingerprint}.json")


def read_inputs(root: Path, city: str, style: str) -> dict:
    """Use the committed style/land outputs, never rerun or alter a peer's generator."""
    paths = [f"data/styles/{city}.json", f"data/styles/{city}-{style}.geojson", f"data/landcarbon/{city}.json",
             f"data/energy/{city}.json"]
    raw, geo, land, energy = [json.loads((root / p).read_text()) for p in paths]
    card = next(c for c in raw["designs"] if c["design"] == style)
    st = card["style"]
    lc = land["styles"][style]
    cells = [f["properties"] for f in geo["features"] if f["properties"].get("kind") == "new homes"]
    if len(cells) != st["receiving_cells"]:
        raise ValueError("style JSON and receiving GeoJSON disagree; regenerate upstream outputs together")
    for x, y in ((st["receiving_ha"], lc["new_homes"]["built_on_ha"]),
                 (st["freed_built_ha"], lc["emptied"]["freed_built_ha"])):
        if not math.isclose(x, y, abs_tol=0.01):
            raise ValueError("style and land-carbon outputs describe different plans; regenerate upstream outputs")
    if not cells or any(p["floors"] <= 0 or p["floors"] > st["max_floors"] for p in cells):
        raise ValueError("missing receiving blocks or invalid storeys")
    people = sum(p["residents"] for p in cells)
    incumbents = sum(p["residents_today"] for p in cells)
    # Each exported population is rounded to 0.1; allow that rounding, never a different plan.
    if abs(people - incumbents - card["moved"]) > len(cells) * 0.1 + 1:
        raise ValueError("receiving GeoJSON and moved count disagree")
    residential_share = raw["shared"]["residential_share"]
    site_coverage = raw["styles"][style]["site_coverage"]
    minimum = people * st["floor_m2_per_person"]
    # Full plate on every receiving site at its maximum height: a design envelope, not as-built floor area.
    maximum = st["receiving_ha"] * 10000 * residential_share * site_coverage * st["max_floors"]
    if minimum > maximum + len(cells) * 0.1 * st["floor_m2_per_person"]:
        raise ValueError("receiving occupied floor demand exceeds the style's floor envelope")
    return {
        "city": city, "style": style,
        "input_sha256": {p: digest(root / p) for p in paths},
        "receiving_cells": len(cells), "receiving_residents": people,
        "receiving_incumbents": incumbents, "movers": card["moved"],
        "floor_m2_per_person": st["floor_m2_per_person"],
        "receiving_ha": st["receiving_ha"], "maximum_storeys": st["max_floors"],
        "residential_share": residential_share, "site_coverage": site_coverage,
        "new_floor_m2": [minimum, max(minimum, maximum)],
        "freed_footprint_m2": st["freed_built_ha"] * 10000,
        "receiving_existing_residential_floor_m2": incumbents * st["floor_m2_per_person"],
        "biomass_stock_loss_upper_tc": lc["biomass"]["lost_upper_bound_mgc"],
        "dry_roof_potential_gwh_year": card["power"]["rooftop_gwh_outside_flood_zones"],
        "dry_roof_potential_mwp": card["power"]["rooftop_mwp_outside_flood_zones"],
        "today_all_roof_reference_gwh_year": energy["numbers"]["rooftop_gwh"]["value"],
        "today_all_roof_reference_mwp": energy["numbers"]["rooftop_mwp"]["value"],
        "plan_sustainable_scope": "Receiving blocks and freed footprint only; citywide illustrative 3D rebuild excluded",
    }


def pv_debt_t(mwp: float, share: float, factor_g: float, factors: dict) -> float:
    p = factors["pv_lifecycle_gco2e_kwh"]
    return mwp * share * p["reference_lifetime_average_yield_kwh_kwp_year"] * p["reference_lifetime_years"] * factor_g / 1000


def avoided_t(gwh: float, share: float, grid_kg: float, year_index: int, degradation: float) -> float:
    return gwh * share * grid_kg * 1000 * max(0.0, 1 - degradation * year_index)


def payback(debt_t: float, gwh: float, share: float, grid_kg: float, factors: dict) -> int | None:
    """First full year cumulative gross displacement repays all charged carbon; stop at one PV life."""
    p = factors["pv_lifecycle_gco2e_kwh"]
    cumulative = 0.0
    for i in range(p["reference_lifetime_years"]):
        cumulative += avoided_t(gwh, share, grid_kg, i, p["annual_linear_degradation"])
        if cumulative >= debt_t:
            return factors["start_year"]["value"] + i
    return None


def estimate(inputs: dict, factors: dict) -> dict:
    floor = inputs["new_floor_m2"]
    demo_floor = [inputs["freed_footprint_m2"] * s + inputs["receiving_existing_residential_floor_m2"]
                  for s in factors["existing_freed_storeys"]["range"]]
    demo = [a * f / 1000 for a, f in zip(demo_floor, factors["demolition_kgco2e_m2"]["range"])]
    biomass = [inputs["biomass_stock_loss_upper_tc"] * s * 44 / 12 for s in factors["biomass_release_share"]["range"]]
    out = {"demolition_floor_m2": demo_floor, "demolition_tco2e": demo, "biomass_release_tco2": biomass,
           "construction": {}, "solar": {}}
    for boundary in ("a1_a5", "a_c"):
        for material in ("concrete", "mass_timber"):
            intensity = factors[f"construction_{boundary}_kgco2e_m2"][material]
            construction = [a * f / 1000 for a, f in zip(floor, intensity)]
            burden = [c + d + b for c, d, b in zip(construction, demo, biomass)]
            name = f"{boundary}.{material}"
            out["construction"][name] = {"construction_tco2e": construction, "with_demolition_biomass_tco2e": burden}
    out["clf_crosscheck"] = {
        boundary: [a * f / 1000 for a, f in zip(floor, factors["clf_crosscheck_kgco2e_m2"][boundary])]
        for boundary in ("a1_a5", "a_c")
    }
    share_range = factors["deployment_share"]["range"]
    p = factors["pv_lifecycle_gco2e_kwh"]
    out["pv_lifecycle_debt_tco2e"] = [pv_debt_t(inputs["dry_roof_potential_mwp"], s, f, factors)
                                      for s, f in zip(share_range, p["range"])]
    for case, grid in factors["grid_kgco2e_kwh"].items():
        gross = [avoided_t(inputs["dry_roof_potential_gwh_year"], s, g, 0, 0)
                 for s, g in zip(share_range, grid["range"])]
        paybacks = {}
        for name, construction in out["construction"].items():
            years = []
            residuals = []
            # Keep PV cost and generation correlated through deployment share, evaluate every corner.
            for b, s, pv, g in itertools.product(construction["with_demolition_biomass_tco2e"], share_range,
                                                p["range"], grid["range"]):
                debt = b + pv_debt_t(inputs["dry_roof_potential_mwp"], s, pv, factors)
                year = payback(debt, inputs["dry_roof_potential_gwh_year"], s, g, factors)
                years.append(year)
                gross_lifetime = sum(avoided_t(inputs["dry_roof_potential_gwh_year"], s, g, i,
                                             p["annual_linear_degradation"]) for i in range(p["reference_lifetime_years"]))
                residuals.append(debt - gross_lifetime)
            finite = [y for y in years if y is not None]
            paybacks[name] = {"earliest_year": min(finite) if finite else None,
                              "latest_year_if_all_corners_repay": max(finite) if finite and len(finite) == len(years) else None,
                              "corners_without_payback": sum(y is None for y in years), "corners": len(years),
                              "remaining_debt_after_pv_life_tco2e": [min(residuals), max(residuals)]}
        out["solar"][case] = {"gross_avoided_first_year_tco2e": gross, "payback": paybacks}
    out["solar"]["no_deployment"] = {"gross_avoided_first_year_tco2e": [0.0, 0.0], "payback": "none: no PV installed"}
    out["today_roof_reference_gross_avoided_tco2e_year"] = {
        name: [avoided_t(inputs["today_all_roof_reference_gwh_year"], s, g, 0, 0)
               for s, g in zip(share_range, grid["range"])]
        for name, grid in factors["grid_kgco2e_kwh"].items()
    }
    return out


def numbers(tree: dict, base: str):
    """Every numeric output gets its own receipt, including endpoints and payback diagnostics."""
    if isinstance(tree, dict):
        for k, v in tree.items():
            yield from numbers(v, f"{base}.{k}")
    elif isinstance(tree, list):
        for i, v in enumerate(tree):
            yield from numbers(v, f"{base}.{i}")
    elif isinstance(tree, (int, float)) and not isinstance(tree, bool):
        yield base, json.dumps(tree), "see metric suffix and research doc"


def span(values: list, scale: float = 1.0, digits: int = 2) -> str:
    return f"{values[0] / scale:,.{digits}f}–{values[1] / scale:,.{digits}f}"


def markdown(inputs: dict, result: dict, factors: dict) -> str:
    lines = ["# Seattle life-cycle carbon — our order-of-magnitude estimate", "",
             "#i151, 6 December 2026. Requested after Geoffrey round four's sustainability attack; Geoffrey is PangeAI's product agent, not the judges' rubric. **Our screening estimate**, not a toolkit result, engineering bill of quantities or RICS-compliant whole-life assessment.", "",
             "## What the current plan costs", "",
             "The receiving blocks have a carbon cost of millions of tonnes. Mass timber reduces the sourced construction comparison, but its broader life-cycle range overlaps concrete. Solar potential does not establish carbon neutrality: the low-carbon Seattle counterfactual does not repay this debt within one PV life under these assumptions.", "",
             f"Current snapshot: `{inputs['city']}/{inputs['style']}`, {inputs['receiving_cells']:,} receiving cells, {inputs['movers']:,.0f} movers; {inputs['maximum_storeys']:g}-storey limit. Hashes in the [input snapshot](../../{snapshot_path(inputs)}) identify this exact plan. **Check freshness before quoting**: `uv run python tools/lifecycle_carbon.py --check-current`. No #i134 data or results-generator files are changed by this tool.", "",
             "| Quantity | Our scenario range | Basis |", "|---|---:|---|",
             f"| New receiving-block floor | {span(inputs['new_floor_m2'], 1e6)} million m² | All receiving residents, incumbents included; occupied-floor demand to full maximum-height plate |",
             f"| Existing floor demolished | {span(result['demolition_floor_m2'], 1e6)} million m² | Freed footprint × 1–3 equivalent storeys, plus existing residential floor at receiving sites |",
             f"| Demolition A5.1 | {span(result['demolition_tco2e'], 1e6)} Mt CO₂e | UK RICS default ±50%, our transfer assumption |",
             f"| Biomass stock loss | 0–{inputs['biomass_stock_loss_upper_tc']:,.0f} t C | Current land-carbon upper bound; zero to complete oxidation scenario |",
             f"| Biomass release | {span(result['biomass_release_tco2'], 1e3)} thousand t CO₂ | Stock loss × release share × 44/12; not measured emissions |", "",
             "| New construction boundary | Concrete, Mt CO₂e | Mass timber, Mt CO₂e |", "|---|---:|---:|"]
    for boundary, label in (("a1_a5", "PNW A1–A5 construction only"), ("a_c", "Broader A–C life-cycle sensitivity, Australia")):
        lines.append(f"| {label} | {span(result['construction'][boundary + '.concrete']['construction_tco2e'], 1e6)} | {span(result['construction'][boundary + '.mass_timber']['construction_tco2e'], 1e6)} |")
        lines.append(f"| {label} + demolition + biomass | {span(result['construction'][boundary + '.concrete']['with_demolition_biomass_tco2e'], 1e6)} | {span(result['construction'][boundary + '.mass_timber']['with_demolition_biomass_tco2e'], 1e6)} |")
    lines += ["", f"Independent CLF multifamily structure/enclosure/interiors cross-check, all materials: A1–A5 {span(result['clf_crosscheck']['a1_a5'], 1e6)} Mt; A–C {span(result['clf_crosscheck']['a_c'], 1e6)} Mt. These replace construction factors for comparison; never add the three studies together. Their scopes differ and none supplies a complete city inventory.", "",
              "## Rooftop potential and conditional payback", "",
              f"The **current plan's dry-roof potential** is {inputs['dry_roof_potential_mwp']:,.1f} MWp / {inputs['dry_roof_potential_gwh_year']:,.1f} GWh/year before this sensitivity's degradation. It is neither installed generation nor the README's today's-roofs potential. We assume 50–100% deployment additional to a no-new-PV baseline. PV life-cycle cost is {span(result['pv_lifecycle_debt_tco2e'], 1e6)} Mt CO₂e, charged in full at the start, including the reference inverter replacement and end-of-life.", "",
              f"For the README reference, **today's roofs** offer {inputs['today_all_roof_reference_gwh_year']:,.1f} GWh/year / {inputs['today_all_roof_reference_mwp']:,.1f} MWp of potential, including roofs in flood zones and roofs the plan removes. Hypothetically deploying 50–100% would gross-avoid {span(result['today_roof_reference_gross_avoided_tco2e_year']['seattle_low'], 1e3)} thousand t CO₂e/year under the low Seattle factors, or {span(result['today_roof_reference_gross_avoided_tco2e_year']['unspecified_supply_sensitivity'], 1e3)} thousand under the higher-emissions sensitivity. **That is potential, not plan generation, and is never credited in the plan payback below.**", "",
              "| Displaced supply assumption | Gross avoided first-year emissions, thousand t CO₂e/year |", "|---|---:|"]
    for case, solar in result["solar"].items():
        lines.append(f"| {case} | {span(solar['gross_avoided_first_year_tco2e'], 1e3)} |")
    lines += ["", "Gross avoids grid emissions; it does not subtract PV embodied cost. Payback below **does** charge PV cost plus demolition, construction and biomass. Starting full operation in 2030 is our illustration, not the plan schedule. Each endpoint evaluates all cost/deployment/grid corners with the same PV share used in both cost and generation. Null means no payback within 30 operating years, through 2059; never extrapolate free electricity beyond panel life.", "",
              "| Supply | Building budget boundary/material | First full payback year, range | No-payback corners |", "|---|---|---|---:|"]
    for case, solar in result["solar"].items():
        if "payback" not in solar or not isinstance(solar["payback"], dict):
            continue
        for name, pb in solar["payback"].items():
            early, late = pb["earliest_year"], pb["latest_year_if_all_corners_repay"]
            text = "none within PV life" if early is None else f"{early}–{late if late is not None else 'no payback within PV life'}"
            lines.append(f"| {case} | {name} | {text} | {pb['corners_without_payback']}/{pb['corners']} |")
    lines += ["", "No deployment means no avoided emissions and no payback. Corner counts describe a sensitivity grid, **not probabilities**. A–C payback is a **budget-equivalent** comparison that charges future building embodied impacts at year zero, not a construction cash-flow trajectory. A1–A5 payback covers only that narrower construction scope. Solar could also be installed without relocation: these are gross bundle comparisons, not proof that the relocation causes the solar benefit.", "",
              "## Method, factors and sources", "",
              "The tool reads `data/styles/<city>.json`, `<city>-<style>.geojson`, `data/landcarbon/<city>.json` and the separate today's-roofs reference in `data/energy/<city>.json`. It checks receiving-cell count, moved residents and matching land areas before computing. It never invokes the solver. For existing source hashes, changes require a rerun; the immutable receipt snapshot preserves what was actually calculated.", "",
              "New floor low = Σ receiving residents × the plan's residential m²/person. New floor high = receiving ha × 10,000 × residential share × site coverage × maximum storeys. This conservative maximum plate avoids inventing per-cell site areas missing from GeoJSON. Both endpoints include incumbents: using movers alone would omit rebuilt housing already on receiving sites. It assumes replacement of all receiving residential floor; a vertical-extension/reuse scheme needs its own inventory.", "",
              "Demolition floor = freed built footprint × assumed equivalent old storeys + receiving incumbents × residential m²/person. The freed footprint is a ground/footprint proxy, **never floor area by itself**. Source blocks and receiving blocks are separate sets. One–three storeys is our sensitivity, not an upper bound; vacant/non-residential receiving-site floor and retained heritage need a building inventory. Partial footprint reduction is treated as equivalent demolition area, not an assertion that every old building is removed.", "",
              "Building carbon = floor × intensity / 1,000 (kg to tonnes). Biomass = stock loss × release share × 44/12. PV debt = deployed MWp × 1,000 × 976 kWh/kWp/year × 30 years × PV g/kWh / 1,000,000. This translates the reference LCA to debt per installed kWp; it does not apply Swiss yield to Seattle generation. Annual gross avoided t = plan potential GWh × deployment × 1,000 × displaced kg/kWh × (1 − 0.007 × elapsed years). Payback is the first full calendar year when accumulated gross avoided tonnes meet all charged debt. Grid factors are frozen; no transmission losses, export curtailment or additional battery emissions are hidden in the equation.", "",
              "| Factor | Value / source and transfer limitation |", "|---|---|"]
    for key, factor in factors.items():
        if not isinstance(factor, dict):
            continue
        if key == "grid_kgco2e_kwh":
            entries = [(f"grid/{k}", v) for k, v in factor.items()]
        else:
            entries = [(key, factor)]
        for name, entry in entries:
            values = {k: v for k, v in entry.items() if isinstance(v, (list, int, float))}
            source = entry.get("source", "")
            if entry.get("url"):
                source = f"[{source}]({entry['url']})"
            lines.append(f"| {name} | `{json.dumps(values)}`; {source}. {entry.get('scope', '')} |")
    lines += ["", "Plan inputs and the residential-floor assumption are from [designer.py](../../tools/designer.py), [energy constants](../../tools/energy_constants.json) and [land carbon](land-carbon.md). The 62.4 m²/person input is the plan's national residential assumption, not a Seattle GIA measurement. Atomic carbon-to-CO₂ conversion is stoichiometry, not a sequestration forecast. We apply residential floor as an approximate benchmark reference unit without a gross/net-area conversion; this can undercount shared circulation, parking and services.", "",
              "## Limits and what to improve", "",
              "This is an order-of-magnitude screen. No promised carbon-neutral year follows from it. Material study ranges are design/uncertainty envelopes, not confidence intervals for our Seattle blocks. A–C includes life-cycle embodied stages in the cited study; it does not cover all operational energy or a complete city system. The PNW and Australian figures have different system boundaries; timber forest regrowth, harvest leakage and eventual release are not a new negative credit here.", "",
              "Unquantified: non-residential replacement, remaining-city/illustrative 3D rebuild, infrastructure/roads/transit, geotechnical works, contaminated soil remediation, actual heritage retention, heat/water/whole-building operational changes, relocation travel, battery production/replacement and wetland methane. Soil-stock and 2050 planting potentials stay separate and are never subtracted. Preserving/reusing existing structure, avoiding whole-city demolition, procuring lower-carbon concrete and using timber only with defensible forest/end-of-life accounting deserve a detailed design comparison. Source-specific floor inventories and verified hourly marginal grid displacement would most improve this estimate.", "",
              "## Reproduce and receipts", "", "```sh", "uv run python tools/lifecycle_carbon.py --write --log",
              "uv run python tools/lifecycle_carbon.py --check-current", "uv run python -m unittest tools/test_lifecycle_carbon.py", "```", "",
              f"Outputs: [JSON](../../data/lifecycle-carbon/{inputs['city']}-{inputs['style']}.json), [input snapshot](../../{snapshot_path(inputs)}), [factors](../../tools/lifecycle_carbon_factors.json). Every numeric input/result has an own-receipt key `{inputs['city']}.lifecycle_carbon.{inputs['style']}.*` in `data/calls/`; the result JSON lists the keys. Receipts hash the calculation, factors and content-addressed snapshot, so a concurrent #i134 plan update does not silently relabel this estimate or invalidate unrelated gates. `--check-current` detects a changed upstream plan; rerun and commit outputs/receipts/doc together after #i134 lands. Old input snapshots remain to keep prior own receipts valid.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="seattle")
    parser.add_argument("--style", default="compact_sponge")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--check-current", action="store_true")
    args = parser.parse_args(argv)
    inputs = read_inputs(ROOT, args.city, args.style)
    stem = Path(f"data/lifecycle-carbon/{args.city}-{args.style}")
    snapshot = snapshot_path(inputs)
    if args.check_current:
        output = ROOT / f"{stem}.json"
        if not output.is_file() or json.loads(output.read_text())["inputs"] != inputs:
            parser.exit(1, "STALE carbon estimate: current style/land outputs differ; rerun --write --log\n")
        print("carbon snapshot matches 4 current plan/reference input hashes and all derived inputs")
        return 0
    factors = json.loads((ROOT / FACTORS).read_text())
    result = estimate(inputs, factors)
    base = f"{args.city}.lifecycle_carbon.{args.style}"
    logged = list(numbers({"inputs": inputs, "result": result}, base))
    payload = {"label": "Our estimate, not toolkit output", "input_snapshot": snapshot.as_posix(), "inputs": inputs, "result": result,
               "numbers": {k.removeprefix(base + '.'): {"value": json.loads(v), "unit": u, "receipt": k}
                           for k, v, u in logged}}
    if args.log and not args.write:
        parser.error("--log requires --write so its input snapshot is durable")
    if args.write:
        (ROOT / stem).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / snapshot).write_text(json.dumps(inputs, indent=2) + "\n")
        (ROOT / f"{stem}.json").write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
        (ROOT / "docs/research/seattle-life-cycle-carbon.md").write_text(markdown(inputs, result, factors))
    if args.log:
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        import calllog
        sources = [snapshot.as_posix(), FACTORS.as_posix(), "tools/lifecycle_carbon.py"]
        source_hashes = [{"path": s, "sha256": digest(ROOT / s)} for s in sources]
        expected = [{"key": k, "value": json.loads(v), "unit": u} for k, v, u in logged]
        old = next((r for r in calllog.load_records(ROOT) if r.get("writer") == "tools/lifecycle_carbon.py"
                    and r.get("sources") == source_hashes and r.get("numbers") == expected), None)
        receipt = old or calllog.make_own_record(
            ROOT, step="Our lifecycle screening estimate: current style floor envelope, demolition, biomass, material study alternatives and 30-year PV cost/displacement corner payback; methodology/factors in indexed research doc",
            sources=sources, numbers=logged, writer="tools/lifecycle_carbon.py")
        print(f"own receipt: {receipt['id']}, {len(logged)} numeric values")
    print(f"our estimate: new floor {span(inputs['new_floor_m2'], 1e6)} million m2; demolition {span(result['demolition_tco2e'], 1e6)} Mt CO2e")
    for name, row in result["construction"].items():
        print(f"{name} + demolition/biomass: {span(row['with_demolition_biomass_tco2e'], 1e6)} Mt CO2e")
    for name, row in result["solar"].items():
        print(f"{name}: gross potential avoided {span(row['gross_avoided_first_year_tco2e'], 1e3)} kt CO2e/year")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
