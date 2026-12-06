# Autocity: pick a place, the harness improves it, the twin shows it

A web page where you name a city. A background run fetches the city's data from the PangeAI toolkit, solves the team's four city styles, lets an agent tune the solver, writes the plan with receipts, and builds the city in 3D, today and proposed, in the same viewer as Seattle 2080.

```bash
make autocity      # API on 127.0.0.1:5274 and the twin on :5273
```

Then open **http://localhost:5273/**: Autocity is the home page; the map explorer is at `/explorer.html` (#i171).

## How a run works

The work is split between Claude Code and the Python harness. Claude Code holds the toolkit sign-in, which is OAuth through a Claude session with no key ([pangeai-mcp.md](../../docs/research/pangeai-mcp.md)), and makes the judgement calls. The harness computes everything that can be computed.

| Stage | Who | What |
|---|---|---|
| locate | agent (`claude -p`, only `find_place`) | Boundary candidates for the name. The page draws them and you pick one |
| fetch | agent (`check_city`, `export_grid`, `export_features`) | `check_city`, the four 100 m layer sets Seattle used, eight feature kinds, split exports followed into their children. Then the 3D context, as `cli.py context` lists it: a 200 m box 0.4° by 0.3° around the city, and the city at 20 m in strips under the cell limit. A registered city fetches only the context it lacks |
| register | harness (`cli.py register`) | Collects the finished, downloaded calls of the boundary from `data/calls/`. Refuses when a layer is missing. Writes `data/autocity/<key>.json` |
| baseline | harness (`cli.py evaluate`) | All four styles of `tools/styles.json` under the team's default rules |
| improve | agent (only `cli.py evaluate` / `accept` for this city) | Tries settings (`receive_outside`, `margin_cells`, `edge_m`, per-style caps), at most `AUTOCITY_MAX_TRIALS` runs. Accepts one into `data/autocity/rules/<key>.json` with its reason. If it accepts nothing, the harness accepts the best trial |
| finalize | harness (`cli.py finalize`) | `designer.py --write --log`, `calllog prune`, `calllog check` on the styles, `build_twin_data.py --city <key>` (this city only; the other cities' entries in `cities.json` stay). Picks the valid style that leaves the fewest residents in the zones, writes its whole-city shapes (`shapes.py --write`) and builds the 3D model (`model3d/future_any.py --city`) |

**The home page** opens the Seattle proposal edge to edge. The translucent header holds the city menu, Today / Proposed and City plan. Choose **Improve another city** in the menu to open `/new`. The generator starts with one input ("Tacoma, US": the text after the last comma is the country, `parsePlace`), no map. The first search opens the map above the input, with the boundaries the agent found as cards between map and input and **Improve this city** beside them. Finished cities appear as chips under the input.

**While it runs** (#i172) a card over the map lists the five stages of a run (fetch, register, baseline, improve, finalize) before they start. The running stage spins with its elapsed time and a count of agent calls, and one line under the stages says what is happening now. That line is the job's `activity`: each agent tool call from the `stream-json` stream turned into words by `jobs.describe` (for example "Exporting the slope, land_cover grid at 100 m"), and each harness step by `HARNESS_DOING`. Every event and tool call is still there, folded under "Details".

**When it finishes** (#i173) the same page turns into the result without a reload, and the link changes to `/<key>` (older `/?result=<key>` links still work), which also works after the API restarts (`GET /api/cities/<key>/result`, `cli.result`). The map fills the window with the 3D model of today and the proposal (`/future.html?city=<key>`, embedded). The floating **City plan** panel shows residents moved, the drop in residents in worst-case zones, the average move, one bar per hazard (today → proposed), the rules the agent accepted with its reason, how far they beat the default rules (the first trial without rules in `trials.jsonl`), and all four styles. The panel opens over the map without changing the camera. Layers and Hazards start closed in Autocity. The standalone viewer retains its own controls. If the embedded viewer fails to start (it then shows a still image), the page reloads it once by itself (`retryOnce`); a first start can fail for a transient reason such as Vite still bundling a dependency. A finished run without a valid style shows the table of styles and the map explorer link instead. The embedded 3D model is `/future.html?city=<key>`: today and proposed at the same camera, the population change, a click on a cell, four camera stops placed from the plan (densest new district, largest new-homes cluster, largest restored land, whole city). The map explorer link is `/explorer.html?city=<key>&style=<style>&view=plan`. New homes are varied districts between the kept streets, sized by floor area (`model3d/future_districts.py`). Oakland, 5 December: 141,492 footprints, 828 new-homes cells, 8,318 restored; 19 s to build, 344 MB proposal and 116 MB today. How the 3D build treats a city that is not Seattle: [docs/model3d.md](../../docs/model3d.md), "Any city".

- **Receipts.** Every toolkit call is logged by `calllog.py hook`. It is switched on for these agent sessions only, through `claude --settings`; `.claude/settings.json` is unchanged. The hook writes the agent's session id as `writer`, and that is how the harness finds the calls. Plan numbers are `own` records of `designer.py`; their sources include the rules file
- **Valid.** A style is valid when no hazard row rises (residents or built m²) and its blocks stay within the style's height limit. The agent may set only the keys listed above, within the bounds of `autocity_registry.validate_rules`
- **Nothing is committed.** Calls, files, the city and its styles land in the repo tree like any other city. A human decides whether a city goes to `main`. A city from this page is flair: the scored hand-in is Seattle
- **Countries.** The designer needs `floor_m2_per_person` and `electricity_kwh_per_capita` for the country (`tools/energy_constants.json`). Today that means the US and Japan; other candidates are shown and blocked with the reason. Boundaries over 2,500 km² are blocked too, because the building export refuses them
- **One improvement at a time.** Design chains write the same log and twin files

## Coverage

A cell where the toolkit has no value for a hazard is "not modelled", never safe ([city-safe-ground.md](../../docs/research/city-safe-ground.md)), so it takes no new homes. Where a whole hazard is missing, the solver has no room. Tacoma, 5 December: `flood_coast` is not modelled on 95% of its cells (`check_city`: nearest storm-tide station 39.4 km, limit 25 km), leaving 131 ha of room and 0 residents moved. Hamburg and Portland are the same at 100%. The run then stops after the baseline with that reason, before the improvement agent spends anything. Whether such a hazard may count as absent is a team decision, not open to the agent.

## Containment

Each agent runs with `--setting-sources ""` (none of the user's or project's allow rules), `--tools` limited to what its stage needs, only `.mcp.json`'s toolkit server, and `--permission-mode dontAsk`, which denies every call the stage's allowlist does not name. The improvement agent can run only `cli.py evaluate` and `accept` for its own city and read three files. A probe on 5 December: an allowed `echo` ran, `ls /` was denied.

## Cost and limits

Each agent stage has a dollar cap and a turn cap (`tools/autocity/jobs.py`). Environment variables override them: `AUTOCITY_BUDGET_LOCATE` (default $1), `AUTOCITY_BUDGET_FETCH` ($4), `AUTOCITY_BUDGET_IMPROVE` ($6), `AUTOCITY_MAX_TRIALS` (6), `AUTOCITY_MODEL`. The page shows what the agents have spent so far. The API listens on 127.0.0.1 only.

Job status, every event and each agent's full transcript (`<stage>.jsonl`) are kept in `runs/autocity/jobs/<id>/`; every evaluated trial is in `runs/autocity/<key>/trials.jsonl`. Both are git-ignored.

## Files

| Path | What |
|---|---|
| `tools/autocity/server.py` | HTTP API, standard library (`GET /api/cities/<key>/result` for the result view) |
| `tools/autocity/jobs.py` | Job runner, agent sessions, stage order |
| `tools/autocity/prompts.py` | What each agent is told |
| `tools/autocity/cli.py` | Harness commands, one JSON object per call |
| `tools/autocity_registry.py` | Reads `data/autocity/` for `citybench`, `energy`, `designer`, `build_twin_data` |
| `tools/test_autocity.py`, `twin/src/autocity.test.js` | Tests (run by `make check`) |
| `twin/index.html`, `twin/src/autocity*.{js,css}` | The page, served at `/` (`twin/autocity.html` only forwards old links) |

## Harness by hand

```bash
uv run python tools/autocity/cli.py evaluate --city seattle --rules '{"caps": {"compact_sponge": 200}}'   # writes nothing
uv run python tools/autocity/cli.py register --ref <16 hex> --name "Tacoma" --country US
uv run python tools/autocity/cli.py finalize --city tacoma
uv run python tools/autocity/cli.py context --bbox -122.36 37.63 -122.11 37.89     # 3D context calls not logged yet
uv run python tools/autocity/cli.py model3d --city oakland --style compact          # only the 3D model
```
