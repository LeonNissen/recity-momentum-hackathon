"""The prompts of the autocity agents. Each stage gets only its task; the harness does the rest."""

from __future__ import annotations

import json

SYSTEM = (
    "You are one stage of the autocity harness of the resilient-city repo, running headless. Do exactly the task "
    "below with the tools you were given, then stop. Do not edit files, do not run git, do not ask questions: nobody "
    "is there to answer. Every PangeAI toolkit call you make is logged automatically with its receipt; never type a "
    "number into a reply as if it came from the toolkit."
)


def locate(name: str, country: str | None, admin_level: int | None) -> str:
    args = {"name": name} | ({"country": country} if country else {}) | ({"admin_level": admin_level} if admin_level else {})
    return (
        f"Call mcp__pangeai__find_place once with exactly these arguments: {json.dumps(args, ensure_ascii=False)}.\n"
        "If the answer says to call again, repeat the same call (at most 3 times). If it finds nothing and no "
        "country was given, you may try once more with the most likely country. Then reply with one line: the "
        "display name and ref of each candidate, or NONE."
    )


def fetch(ref: str, grid_sets: list[list[str]], kinds: list[str], context: list[dict], core: bool = True) -> str:
    area = json.dumps({"shapes_ref": ref})
    grids = "\n".join(f"   {i + 1}. layers {json.dumps(layers)}" for i, layers in enumerate(grid_sets))
    steps = (f"""1. mcp__pangeai__check_city with boundary_ref "{ref}".
2. mcp__pangeai__export_grid with area {area} and cell_m 100, once for each layer set:
{grids}
3. mcp__pangeai__export_features with area {area}, once for each kind: {", ".join(kinds)}.
""" if core else "The city's own data is already logged; only the 3D context below is missing.\n")
    if context:
        steps += "4. mcp__pangeai__export_grid once with each of these argument sets, exactly as written (the land around " \
                 "the city and its 20 m terrain, for the 3D model):\n" + "\n".join(f"   - {json.dumps(c)}" for c in context) + "\n"
    return f"""Fetch the toolkit data of the city boundary {ref}. Every call is logged and its files are downloaded by a hook.

{steps}
Rules for every call:
- An answer that says to call again (pending, still building): wait first with the Bash command `sleep 15`, then
  repeat the identical call; at most 8 times. A large buildings export can take a minute or two.
- An export_features answer that is refused as too large and lists `children` areas: call the same kind once for each
  child, with the child as area ({{"shapes_ref": "<child ref>"}}). Children of children the same way.
- An answer with ok false for another reason: note it and go on; do not retry more than twice.
- Make the calls one after another; use no tool besides these and `sleep`.

When all calls are done, reply with a short list: each call, finished or failed, and why it failed."""


def improve(key: str, name: str, baseline: dict, max_trials: int, unmodelled: dict | None = None) -> str:
    base = json.dumps(baseline, ensure_ascii=False, default=float)
    gaps = json.dumps({h: round(s, 3) for h, s in (unmodelled or {}).items()})
    cmd = "uv run python tools/autocity/cli.py"
    return f"""Improve the resilience plan of {name} (city key {key}).

The harness has solved four city styles with the team's default rules. Result (JSON):
{base}

Each style moves residents out of worst-case hazard zones (flood_river, flood_coast, liquefaction, landslide, wildfire)
into new blocks on safe built-up or open ground. "total" is residents left in the five zones; lower is better.
A style is "valid" only if no hazard row rises (largest_rise <= 0) and its blocks stay under its height limit.
Share of the city's cells where the toolkit does not model a hazard (such cells never take new homes, a fixed rule):
{gaps}

Settings you may change, as JSON {{"shared": {{...}}, "caps": {{"<style>": <residents per ha>}}}}:
- shared.receive_outside: zones whose cells may not receive new homes. Must contain flood_river and flood_coast;
  may add liquefaction, landslide, wildfire. More zones: safer new homes, less ground to build on.
- shared.margin_cells: 0, 1 or 2 cells (100 m each) kept free of new homes around flood and wildfire zones.
- shared.edge_m: 100 to 1000; new homes only this close to today's town.
- caps.<style>: 20 to 600 residents per ha of new-homes ground. A higher cap means fewer new hectares and taller
  blocks; the harness lowers it again where the blocks would pass the style's height limit.

Tools:
- `{cmd} evaluate --city {key} --rules '<json>'` solves all four styles with your settings and prints the same JSON as
  above (add `--styles a,b` to solve fewer, faster). Each run takes a while; use at most {max_trials} runs.
- `{cmd} accept --city {key} --rules '<json>' --why '<one or two sentences>'` makes a setting final. Call it exactly
  once, at the end, with the best setting you found (the baseline is `{{}}`).
- You may read tools/styles.json and docs/research/rehousing-solver.md to understand the rules.

Goal, in this order: the fewest residents left in the zones in the best valid style; then new homes outside more zones;
then fewer residents moved and shorter moves. Never accept a setting whose best style is not valid. Think about which
single change is most promising before each run, and stop early when two runs in a row bring no gain.
Finish with three lines: the setting accepted, its best style with residents left today -> after, and why."""
