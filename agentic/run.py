"""Run the agentic design loop on one city (#i115).

    uv run python agentic/run.py --mock --rounds 2                  # offline, deterministic agents, no cost
    uv run python agentic/run.py --rounds 3 --model sonnet          # headless Claude Code agents
    uv run python agentic/run.py --rounds 3 --write                 # also agentic/runs/<city>-<time>/

Writes trace.json (every proposal, its measured numbers and the checker's verdict), state.json (the final rules
and projects) and report.md (the trajectory). Method: agentic/README.md.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import agents as agents_mod  # noqa: E402
import loop  # noqa: E402
from roles import ROLES  # noqa: E402

ROWS = [
    ("Residents housed", lambda m: m["residents_plan"], "{:,.0f}"),
    ("Residents moved", lambda m: m["moved"], "{:,.0f}"),
    ("Mean move, km", lambda m: m["mean_move_km"], "{:.2f}"),
    *[(f"Residents in {h}", (lambda h: lambda m: m["hazards"][h]["residents"])(h), "{:,.0f}")
      for h in ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")],
    *[(f"Built m² in {h}", (lambda h: lambda m: m["hazards"][h]["built_m2"])(h), "{:,.0f}")
      for h in ("flood_river", "flood_coast", "liquefaction", "landslide", "wildfire")],
    ("Density cap (after the height fit)", lambda m: m["cap_used"], "{:.0f}"),
    ("Floors of new blocks, median", lambda m: m["floors_median"], "{:.0f}"),
    ("New homes ground, ha", lambda m: m["new_homes_ha"], "{:,.0f}"),
    ("Trees kept on new ground, ha", lambda m: m["trees_kept_on_new_ground_ha"], "{:,.0f}"),
    ("Residents within 800 m of a shelter", lambda m: m["shelter_share"], "{:.1%}"),
    ("Zone residents within 800 m of a shelter", lambda m: m["zone_residents_shelter_share"], "{:.1%}"),
    ("Residents within 500 m of a stop", lambda m: m["stop_share"], "{:.1%}"),
    ("Residents within 300 m of green", lambda m: m["green_300m_share"], "{:.1%}"),
    ("Rooftop solar outside floods, GWh/yr", lambda m: m["power"]["rooftop_gwh_outside_flood_zones"], "{:,.0f}"),
    ("Solar fields, GWh/yr", lambda m: m["solar_field_gwh"], "{:,.1f}"),
    ("Tree cover, ha", lambda m: m["green"]["tree_cover_ha"], "{:,.0f}"),
    ("Biomass, MgC", lambda m: m["green"]["biomass_mgc"], "{:,.0f}"),
]


def report(result: dict, city: str, backend: str) -> str:
    a, b = result["start"], result["end"]
    lines = [f"# Agentic design run: {city}", "",
             f"Back-end: {backend}. Rounds: {len(result['rounds'])}. Agent cost reported by Claude Code: "
             f"${result['cost_usd']:.2f}. Numbers: our own model on toolkit data (tools/designer.py, tools/scorecard.py); "
             "the score proxy is our own weighting, not the judges' score, and leaves Flair out.", "",
             "## Start against end", "", "| | Start (plan on main) | After the loop |", "|---|---|---|"]
    for name, get, fmt in ROWS:
        try:
            lines.append(f"| {name} | {fmt.format(get(a['metrics']))} | {fmt.format(get(b['metrics']))} |")
        except (KeyError, TypeError):
            continue
    for k in ("hazard", "smart", "sustainable", "stays_penalty", "total"):
        lines.append(f"| Score proxy: {k} | {a['proxy'][k]:.2f} | {b['proxy'][k]:.2f} |")
    lines += ["", "## Rounds", ""]
    for r in result["rounds"]:
        lines += [f"### Round {r['round']}: kept {r['kept'] or 'nothing'}", "",
                  "| Agent | Proposal | Checker | Proxy change |", "|---|---|---|---|"]
        for e in r["entries"]:
            verdict = "passed" if e["ok"] else "refused: " + "; ".join(e["refused_because"])
            summary = (e["summary"] or "").replace("|", "/")
            lines.append(f"| {e['role']} | {summary} | {verdict.replace('|', '/')} | {e['delta_proxy']:+.3f} |")
        lines.append("")
    lines += ["## Final plan settings", "", "```json", json.dumps({k: v for k, v in result["state"].items() if k != "projects"},
                                                                  indent=1), "```", ""]
    added = [p for p in result["state"]["projects"] if not p["by"].startswith("siting")]
    lines += [f"Projects added by agents: {len(added)}", ""]
    for p in added:
        lines.append(f"- {p['id']} {p['kind']} (cell {p['cell']}), by {p['by']}: {p['why']} [{', '.join(p['principles'])}]")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--city", default="seattle")
    ap.add_argument("--style", default="compact_sponge", help="the style the loop starts from")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--roles", default=",".join(ROLES), help="comma-separated specialists")
    ap.add_argument("--model", default="sonnet", help="model of the specialists")
    ap.add_argument("--integrator-model", default="opus")
    ap.add_argument("--mock", action="store_true", help="deterministic agents, no Claude calls")
    ap.add_argument("--write", action="store_true", help="write agentic/runs/<city>-<time>/")
    args = ap.parse_args(argv)

    from harness import CityHarness

    t0 = time.time()
    harness = CityHarness(args.city, args.style)
    print(f"loaded {args.city} in {time.time() - t0:.0f} s")
    roles = [r for r in args.roles.split(",") if r]
    if args.mock:
        agents = {r: agents_mod.MockAgent(r) for r in roles}
        integrator, backend = agents_mod.MockAgent("integrator"), "mock agents"
    else:
        agents = {r: agents_mod.ClaudeAgent(r, args.model) for r in roles}
        integrator = agents_mod.ClaudeAgent("integrator", args.integrator_model)
        backend = f"claude -p, specialists {args.model}, integrator {args.integrator_model}"
    result = loop.run(harness, agents, integrator, args.rounds)
    text = report(result, args.city, backend)
    print(text)
    if args.write:
        out = HERE / "runs" / f"{args.city}-{time.strftime('%Y%m%d-%H%M%S')}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "trace.json").write_text(json.dumps(result["rounds"], indent=1, default=str) + "\n")
        (out / "state.json").write_text(json.dumps(result["state"], indent=1) + "\n")
        (out / "report.md").write_text(text)
        print(f"wrote {out.relative_to(HERE.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
