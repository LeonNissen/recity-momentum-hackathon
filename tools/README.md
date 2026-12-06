# Tool-call log with receipts (`calllog`)

The brief: judges re-run five random numbers from our tool-call log, and one made-up number zeroes that category. Flair features have to pass the same checks. So every number we show anywhere (twin, film captions, README, pitch) must be traceable to a logged call. `tools/calllog.py` writes that log and checks it. Python standard library only.

## Where things live

| Path | What |
|---|---|
| `data/calls/<id>.json` | One file per toolkit call (or per own-data number). One file per call means two agents never edit the same file |
| `data/toolkit/<id>/<file>` | Files downloaded from a call's links, saved before the links expire (about 5 minutes) |
| `tools/calllog.py` | The tool |
| `tools/test_calllog.py` | Its tests |
| `tools/audit.py`, `tools/test_audit.py` | Self-audit: re-run five random shown numbers like the judges (section below) |
| `data/audit/` | Each audit's draw and report |

All of it is committed. The log is part of what we hand in.

## A record

```json
{
  "kind": "toolkit",
  "id": "20261205T231200Z-check_city-3fa9c1",
  "time_utc": "20261205T231200Z",
  "tool": "check_city",
  "arguments": {"boundary_ref": "0123456789abcdef"},
  "status": "finished",
  "call_id": "e4ed8844b6adfe00",
  "data_version": "2026-12-02b",
  "response": {"ok": true, "call_id": "…", "payload": {"…": "the full answer, unchanged"}},
  "numbers": [
    {"key": "hamburg.flood_coast.residents", "value": 325400, "unit": "residents", "pointer": "/payload/hazards/0/residents_in_zone"}
  ],
  "files": [
    {"path": "data/toolkit/<id>/grid.tif", "sha256": "…", "bytes": 1234, "source_url": "…"}
  ],
  "writer": "<session or person>",
  "note": ""
}
```

- `status` is `finished` only when the answer carries a `call_id`, is not `pending` and is not `ok: false`. A "call again" answer is logged as `unfinished` and can never back a number
- A number is never typed in. It is named by a **key** and a **JSON pointer** into the stored response, and the tool copies the value from there
- A later call that uses the same key replaces the earlier one
- Records recovered from a Claude Code session transcript carry an optional `provenance` field (`"recovered from session transcript, <session id>, <timestamp>"`, written by `calllog.py add --provenance` or `log_session_calls.py --provenance-session`) alongside the verbatim `arguments` and `response`

## How a number is used

Wherever a number is shown, it is an object that carries its key:

```json
{"value": 325400, "unit": "residents", "receipt": "hamburg.flood_coast.residents"}
```

`calllog check --used <file.json>` walks any JSON file, finds every object with a `receipt`, and fails when the key is not in the log or the value differs from the logged one. The twin's data files follow this shape, so the check covers everything the twin can display. Keys read `<city>.<topic>.<what>`, lower case, dots between parts.

## Commands

Run from anywhere inside the repo.

```bash
# Log a call: arguments as sent, the full answer, the numbers it backs, the links to save
uv run python tools/calllog.py add --tool check_city \
  --args '{"boundary_ref": "0123456789abcdef"}' \
  --response @/path/to/answer.json \
  --number 'hamburg.residents=/payload/residents_2025::residents' \
  --save 'https://…/grid.tif'

# Give a key to a value in a call that is already logged
uv run python tools/calllog.py name <record id> --number 'hamburg.residents=/payload/residents_2025::residents'

# A number from our own data: the brief wants the source and the step
uv run python tools/calllog.py own --step "sum of roof area over buildings.geojson, flat roofs only" \
  --source data/toolkit/<id>/buildings.geojson --number 'hamburg.roofs.flat_m2=1840000::m2'

uv run python tools/calllog.py get hamburg.residents      # value, call_id, record
uv run python tools/calllog.py check                      # the whole log
uv run python tools/calllog.py check --used twin/data.json
uv run python tools/calllog.py export > call-log.jsonl    # one line per call, for the hand-in
```

`add` exits with 2 when the call is unfinished, so a script notices.

`check` fails on: a finished record without `call_id`, a number that no longer matches its response, a downloaded or source file that is missing or changed, a failed download, a file over 95 MB (GitHub rejects 100 MB), and any used number without a matching receipt. It prints the counts.

## For agents

1. Call the toolkit tool
2. Save the complete answer to a file and log it with `add` straight away, before anything else: download links die after about 5 minutes
3. Name the numbers you will use (`--number` on `add`, or `name` later)
4. Commit the files under `data/calls/` and `data/toolkit/` with your change
5. Run `check` before pushing

A "call again" answer is logged too; repeat the call with the same arguments and log the finished answer.

### Automatic logging (proposed, not switched on)

`calllog.py hook` is a Claude Code `PostToolUse` hook. It logs every `mcp__pangeai__*` call on its own and downloads the links in the answer's `files`, so steps 1, 2 and 4's download part need no discipline. It never fails the tool call; on a problem it prints `calllog: NOT LOGGED (...)`. Switching it on means this entry in `.claude/settings.json`, which is a human's decision ([AUTO-2]):

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "mcp__pangeai__.*",
        "hooks": [{"type": "command", "command": "uv run python \"$CLAUDE_PROJECT_DIR/tools/calllog.py\" hook"}]
      }
    ]
  }
}
```

## City benchmark (`citybench`)

`tools/citybench.py` counts, for every candidate city, residents and built m² per hazard zone, residents in the union of the zones and the ground clear of every zone, from the logged 100 m grids. It needs `numpy` and `rasterio` (in `pyproject.toml`). A new city is one entry in `CITIES` with the `call_id`s of its grids. Results and method: [docs/research/city-safe-ground.md](../docs/research/city-safe-ground.md).

```bash
uv run python tools/citybench.py                # tables on the screen
uv run python tools/citybench.py --write --log  # data/citybench/ and receipts for our own numbers
```

## Re-housing solver (`rehousing`)

`tools/rehousing.py` moves residents between 100 m cells so fewer live in each worst-case zone: everyone stays, no hazard row goes up (residents and, with the default rules v2, built m²), residents near rail do not fall, moves are kept short, new homes only on built-up or open ground under a density cap and outside the flood zones. A linear program (scipy HiGHS) on the grids `citybench` loads; any city in its `CITIES` works. A city without a logged railway file runs with the rail rule idle. Method, the Kōchi and the Seattle result: [docs/research/rehousing-solver.md](../docs/research/rehousing-solver.md).

```bash
uv run python tools/rehousing.py                              # Kōchi, caps 100 to 300
uv run python tools/rehousing.py --cap 200 --receive-outside flood_river
uv run python tools/rehousing.py --write --log                # data/rehousing/ and receipts
uv run python tools/rehousing.py --city seattle --write --log  # the team's city
uv run python tools/rehousing.py --rules v1                    # #i16's first rules, residents only
```

## Energy sizing (`energy`)

`tools/energy.py` sizes the power system of one city from its 100 m grids: cooling demand under the projected cooling degree days, rooftop solar on the built surface, solar fields and wind only on open ground that is clear of every hazard zone, not protected, not steep and without trees or mapped biomass, and the battery that keeps cooling on through a grid cut. Any city in `citybench.CITIES` whose country has constants works. Every constant is in `tools/energy_constants.json` with its source or the label `assumption`. Method, constants and two example cities: [docs/research/energy-sizing.md](../docs/research/energy-sizing.md).

```bash
uv run python tools/energy.py --city san_francisco               # tables on the screen
uv run python tools/energy.py --city kochi --write --log         # data/energy/ and receipts
uv run --with pypsa --with highspy python tools/experiments/energy_pypsa_check.py kochi   # battery size against PyPSA
```

Output per city in `data/energy/`: `<city>.json` (numbers as `{value, unit, receipt}`, intermediate values under `detail`), `<city>-fields.geojson` (one polygon per solar field with the numbers that place it), `<city>.md`.

## Exposure counter (`exposure`)

`tools/exposure.py` counts residents, buildings and built m² in each worst-case zone, one row per hazard, for today's city and for a design: the Hazard-proof yardstick, run locally. The city is a parameter (any key of `citybench.CITIES`). Today's residents and built m² are compared with `check_city` (tolerance 0.1%); buildings come from the logged `export_features` footprints and are our own number. A design is a plan grid of `rehousing` or a GeoJSON of every building with `residents` per feature. Exit code 1 when a row goes up, when residents are lost, or when today's count differs from `check_city` without a known reason. Method, rules and two example cities: [docs/research/exposure-counter.md](../docs/research/exposure-counter.md).

```bash
uv run python tools/exposure.py --city all                                   # today's table, 11 cities
uv run python tools/exposure.py --city seattle --design-grid data/rehousing/seattle-plan-v2.tif --name rehousing-v2-cap150   # the team's city
uv run python tools/exposure.py --city san_francisco --design-grid data/rehousing/san_francisco-plan.tif --name rehousing-cap150
uv run python tools/exposure.py --city kochi --write-buildings /tmp/today.geojson   # today's city in the design schema
uv run python tools/exposure.py --city kochi --design my-design.geojson --write --log
```

A new city with footprints: add the `call_id`s of its whole-city `export_features(kind=buildings)` calls to `BUILDINGS`.

`tools/building_flags.py` (#i48) gives each footprint an in-or-out answer per hazard, from 10 m zone grids (flood and wildfire) and the 100 m cell under the centre (liquefaction, landslide). About 30 seconds for Seattle's 300,581 footprints:

```bash
uv run python tools/building_flags.py --city seattle                 # table on the screen
uv run python tools/building_flags.py --city seattle --write --log   # data/exposure/seattle-buildings.json, seattle-building-flags.csv, receipts
```

A new city: export its zone layers at the finest `cell_m` in bbox strips of under 1,000,000 cells and add the `call_id`s to `FINE`. Method and numbers: [docs/research/exposure-counter.md](../docs/research/exposure-counter.md).

## Design scorecard (`scorecard`)

`tools/scorecard.py` scores today's city and each re-housing plan in one table: residents and built m² per zone, `energy.py` run on the plan, cooling saved by rooftop panels shading roofs, land given back, green and rail within reach. Constants with sources in `tools/scorecard_constants.json`. Method: [docs/research/scorecard.md](../docs/research/scorecard.md).

```bash
uv run python tools/scorecard.py                 # Kōchi: today and caps 100 to 300
uv run python tools/scorecard.py --write --log   # data/scorecard/ and receipts
```

## Designer loop (`designer`)

`tools/designer.py` runs every style of `tools/styles.json` (density cap, storeys, trees kept, what emptied land becomes) through `rehousing.py` with an edge rule (new homes within 300 m of today's town) and through `scorecard.py`, and writes a comparison, a map and a GeoJSON per style for the twin. A style's density cap is lowered where the country's floor area per person would push its blocks over its height limit. A new style is one JSON entry. Seattle: `--city seattle`, result in [docs/research/seattle-design.md](../docs/research/seattle-design.md). Method and comparison: [docs/research/styles.md](../docs/research/styles.md).

```bash
uv run python tools/designer.py                          # Kōchi, all styles
uv run python tools/designer.py --write --maps --log     # data/styles/, docs/research/img/styles-kochi.png, receipts
```

### Buildings after the plan of a style (`buildings_after`)

`tools/buildings_after.py` (#i99) counts per hazard which of today's buildings leave with their residents, which stay, which stay on cells without residents after the plan (including vacated heritage), and what the plan builds new, by cell share and per footprint. Part of `make design`. Method: [docs/research/exposure-counter.md](../docs/research/exposure-counter.md), "After the adopted plan". These are residential-cell labels, not measured building uses or workers

```bash
uv run python tools/buildings_after.py --city seattle --style compact_sponge                 # tables on the screen
uv run python tools/buildings_after.py --city seattle --style compact_sponge --write --log   # data/exposure/seattle--compact_sponge-buildings.json, .md, receipts
uv run python tools/building_uses.py   # planning-use ledger and per-hazard/class counts, not actual use or conversion
```

`tools/experiments/bonus_finds_check.py` checks the bonus model's Seattle finds against footprints and canopy height (#i49); result in `data/bonus/seattle-finds-check.md`.

## Land carbon (`landcarbon`)

`tools/landcarbon.py` (#i96) counts, per style, the land cover under the plan's cells from the `land_cover` class shares of the 100 m grids: what the new-home cells hold today, what the homes are built on by class (the solver offers only built-up and open ground, so tree cover cleared is 0 by rule), and what the freed built surface becomes. Biomass lost is an upper bound: a cell's biomass times the vegetated open ground built on over the cell's vegetated ground. Planting (the style's reserve, 30% canopy on new parks, none on wetland, at the city's own biomass per hectare of tree cover) is a labelled assumption and never part of an "after" figure. Soil carbon is not computed: `check_city` returns none; the tool reports the hectares sealed and unsealed. It stops if its biomass sum is more than 0.1% off `check_city`'s. `tools/results.py` reads its receipts (`<city>.landcarbon.<style>.*`), so run it before the results page. Method and limits: [docs/research/land-carbon.md](../docs/research/land-carbon.md).

```bash
uv run python tools/landcarbon.py --city seattle                 # all styles, table on the screen
uv run python tools/landcarbon.py --city seattle --write --log   # data/landcarbon/seattle.json and .md, receipts
uv run python tools/landcarbon_commitments.py --city seattle --style compact_sponge --write --log
```

`landcarbon_commitments.py` (#i128) supplements this baseline without rewriting it: soil organic carbon today/after/change is **our assumption**, using one UNCCD 2023 source for class stocks, applied to current cover and the existing sealing/unsealing hectares. It maps the original canopy allocation per planted planning cell as a committed design growing by 2050 (our establishment/growth assumption), kept out of current biomass. Writes `data/landcarbon/commitments/<city>-<style>.json` and `data/landcarbon/<city>-<style>-planting.geojson`; its own receipt hashes both, the published-coefficient input, grids and code. Replay must match every saved style feature. `tools/results.py` reads the separate `<city>.landcarbon_commitments.<style>.*` receipts; run this supplement before regenerating results. Source mappings, timing limits and exact rerun are in [land-carbon.md](../docs/research/land-carbon.md#soil-carbon-our-sourced-proxy)

## Why each measure (`rationale`)

`tools/stress.py --city <key> --write --log` counts every style's plan one tier beyond the worst case (one cell around the flood and wildfire zones, the next liquefaction and landslide class down) and solves it again with the margins barred for new homes (`rehousing.evaluate(also_barred=...)`, `rehousing.edge_margin`); writes `docs/design/<city>/stress-test.md` and `data/stress/<city>.json`. The rule is a shared setting of `tools/styles.json`: `margin_cells`, 0 by default and 1 for Seattle. Settings of one city sit under `by_city` in the same file and are laid over the shared ones by `designer.rules_of_city`; `designer.plan_settings` hands them to the solver, so designer, heritage, rationale and stress all solve with the same rules. `receive_outside` (the zones that take no new homes) works the same way: both floods by default, all five zones for Seattle.

`tools/rationale.py` turns a style's plan into decisions with what, why, source, numbers today, in the plan and without the rule (the plan solved again with one rule switched off: `rehousing.RULES` `v2_no_rail` and `v2_no_built`, no edge, no flood rule), a film caption and a camera position; titles and captions follow the city's numbers (the zone most residents leave). Writes `docs/design/<city>/<style>.md` and `data/design/<city>/<style>.json`; `make log-check` verifies every number of the JSON. Rerun it whenever a city's plan changes. See [docs/design/README.md](../docs/design/README.md).

```bash
uv run python tools/rationale.py --write --log           # Kōchi, all styles
```

## Heritage rule (`heritage`)

`tools/heritage.py` (#i76) keeps the buildings of historic districts standing; their residents move like everyone else in a zone. The districts are own data, `data/heritage/<city>-districts.geojson` (Seattle: the city's eight historic and special review districts, source and licence inside the file). A cell belongs to a district at 20% cover; `rehousing.evaluate(held=...)` keeps the buildings of those cells and adds no new homes there, while residents may leave (a resident who leaves takes no built m² along, so the cell's built m² stays in its zones: `rehousing.built_after(held=...)`, `designer.built_of_plan`, and `buildings_after.py` counts those buildings as staying), and `designer.plan_settings` passes the mask **whenever the districts file exists**, so designer, rationale and stress all solve with it. Remove or rename the file to switch the rule off. The tool solves each style with and without the rule and writes `data/heritage/<city>.json` and `docs/design/<city>/heritage.md` (measure per district, cells whose buildings are saved, the built m² it costs per hazard row; a cell counts as emptied when more than half of its built m² is removed); `tools/rationale.py` reads the JSON for the decision "Historic districts stay standing", so run heritage before rationale (`make design` does).

```bash
uv run python tools/heritage.py --city seattle --write --log
```

A changed plan changes the new-home cells: send the server check again and rerun `tools/results.py`.

## Protect those who stay (`protect`)

`tools/protect.py` (#i65) measures what a plan owes the residents it leaves in a zone. **Refuge reach**: per ground hazard (river flood, coastal flood, landslide, liquefaction) the residents still in the zone and the share within 400 m, straight line, of a land cell outside all four zones (the stand-in for a shelter until #i17 sites them). **Wildfire edge**: the ring of wild vegetation (tree cover, shrubland, grassland on half the cell or more, under one resident) touching a settled wildfire-zone cell, its area and the residents beside it: where a fuel break and defensible space go. `tools/rationale.py` turns both into the decision "Those who stay: safe ground in reach" with receipts. None of it changes a hazard row: the toolkit's maps do not count in-place measures.

```bash
uv run python tools/protect.py --city seattle                           # all styles: today against the plan
uv run python tools/protect.py --city kochi --styles compact_sponge
```

## Server check of a plan (`server_check`)

`tools/server_check.py` (#i63) answers "does the toolkit itself agree that the new homes stand outside the zones?". It picks new-home cells of one style by a fixed rule (the 10 with the most residents, 10 more by a draw with seed 63) and turns the logged `read_sites` answers for exactly those polygons into `docs/design/<city>/server-check.md` (one `call_id` per cell) and `data/server-check/<city>-<style>.json`. `tools/rationale.py` cites the file in "no one moved into new danger" when it exists for the style, so run the check first, then the rationale. The `read_sites` calls are made in an agent session, the tool only reads the log; it fails when a cell has no logged answer.

```bash
uv run python tools/server_check.py --city seattle --style compact_sponge --sites   # the 20 polygons to send to read_sites
# call read_sites (layers flood_river, flood_coast, landslide, liquefaction, wildfire; about 8 polygons per reply, carry on with offset), log the session
uv run python tools/server_check.py --city seattle --style compact_sponge           # write the table
uv run python tools/rationale.py --city seattle --write --log                       # the citation
```

**When the plan changes, the cells change: send the new sites again.** The tool matches polygons exactly and reports the cells without an answer.

## Self-audit: the judges' re-run, done first (`audit`)

`tools/audit.py` (#i85) repeats what the judges do: draw five numbers at random from what we show (the `{value, receipt}` objects in `twin/public/data/cities.json` and `data/design/*/*.json`, the files `make log-check` covers) and re-run them. `make log-check` proves each shown number has a receipt; the audit repeats the call behind it.

- **Toolkit number**: the tool lists the call (tool and arguments as logged). The session makes it over MCP and logs it with `log_session_calls.py` or `calllog.py add` without `--number`, so no receipt is replaced. `report` takes the newest finished call with the same tool and arguments logged after the draw and compares the value at the logged pointer, relative tolerance 1e-6. Verdict `matches`, `differs` (both values and both `data_version`s) or `not repeated`. A repeat that comes back with the logged `call_id` is the server's cached answer, and the report says so.
- **Own number**: traced, not re-run: `traced` when the step is stated, every source file is unchanged (sha256) and every source under `data/toolkit/` belongs to a finished toolkit call; otherwise `broken`.
- A shown value unlike its logged one is `differs`; a key not in the log is `no receipt`.

The seed is recorded in the draw, so a draw can be repeated. A fair draw over Seattle lands almost always on own numbers (about 1,300 shown, 21 from the toolkit); `POOL=toolkit` draws only toolkit numbers so the live re-run is exercised. Reports go to `data/audit/<stamp>.md` and `.json`; `report` exits 1 when any item is not `matches` or `traced`.

```bash
make audit                                     # or: make audit CITY=seattle POOL=toolkit
# repeat the listed calls over MCP, then log them:
uv run python tools/log_session_calls.py ~/.claude/projects/<project>/<session id>.jsonl --writer "<session>"
uv run python tools/audit.py report data/audit/<stamp>-draw.json
```

## Grader-guide arguments (`arguments`)

`tools/arguments.py` (#i215) derives the numbers in the README's "Known limits, and our answer" table: installed rooftop-solar yield, moves per year, shelter places against today's river-flood residents, phasing reductions. Each is arithmetic over numbers that already have receipts (`results/numbers.json`, `data/energy/seattle.json`, `data/phasing/seattle.json`); its formula and input keys are written to `data/arguments/seattle-compact_sponge.json`. It changes no plan and no scored count.

```bash
uv run python tools/arguments.py --write --log     # rewrite the file and log an own record
```

Rerun after `results/numbers.json`, energy or phasing changed; `tools/test_arguments.py` fails while the committed file is stale.

## Submission page (`results`)

`tools/results.py` (#i37) builds what a reviewer reads first: the block between the `results` markers at the top of the root `README.md`, `results/exposure.csv` (one row per hazard, today and after, with the `check_city` call id and a receipt key per number), `results/numbers.json` (every number of the block as `{value, unit, receipt}`) and `results/projects.geojson` (the shown style's cells). It computes nothing: each number is looked up in the call log by its key, and a missing key stops the run. `tools/test_results.py` fails when the README block or the CSV differ from what the tool writes now, so **after the plan, the style or the log changed, run it again** (after `designer.py`, `landcarbon.py`, `rationale.py`, `energy.py` and the simulations, which log the numbers).

```bash
uv run python tools/results.py --city seattle --style compact_sponge            # print the block
uv run python tools/results.py --city seattle --style compact_sponge --write    # README.md and results/
```

Never edit the block by hand. Texts of the block (limits, reasons) live in `readme_block()`.

The collector reads sponge control/storage/full counts from their `seattle.sim.sponge_*` receipts and the saved reference from shapes metadata (#i158). Its next write includes `sponge` and `shapes` in `results/numbers.json`; an unsaved reference stays null. The saved output schema and its new integration assertion await the reserved #i134 replay/output handoff; code tests already cover changed receipt values and both saved/unsaved metadata

## Design chain (`make design`)

Ticket #i66. One command reruns the design of one city after a changed plan, a changed rule or a changed city:

```bash
make design CITY=seattle
make design CITY=kochi DESIGN_NAME=rehousing-v2-cap150   # the name of the plan in data/exposure/ (this is the default)
```

In this order, each with `--write --log`: `rehousing.py` (solver), `scorecard.py`, `designer.py --maps` (styles), `heritage.py` when the city has district polygons, `landcarbon.py` (baseline land account), `landcarbon_commitments.py` for `STYLE` (sourced soil proxy and mapped planting, both our assumptions), `buildings_after.py` for `STYLE` (default compact sponge), `rationale.py`, `energy.py`, `exposure.py` on `data/rehousing/<city>-plan-v2.tif`, `stress.py`. Then `calllog.py prune` and `make check`.

- **`calllog.py prune`** deletes own records that the rerun replaced: a source file changed or is gone, and every key of the record has a newer own record. Without it `make check` fails with "file changed since it was logged" on the old record. A stale record with a key nobody logged again is kept, so the check still reports it. `--dry-run` lists without deleting.
- **Not in the chain:** the shapes hand-in (`make shapes`, after `results.py` for the style: see "Shapes hand-in"), the server check (`server_check.py`), because it needs `read_sites` calls made in a session, and the per-hazard simulations of `tools/hazards/`, which have their own commands.
- **What a rerun changes:** on 5 December `make design CITY=kochi` rewrote `data/rehousing/kochi-v2.json` and `data/scorecard/kochi-v2.json` with 92 numbers different from the files on `main`, all in the last digits (largest relative difference 4.4e-14), plus four fields the solver has gained since the files were written. Sums over cells are not bit-stable between runs; no number changes at the precision anything prints.

### Seattle replay on 5 December (#i105)

From a clean copy of `afe9ec47`, run `make design CITY=seattle`, then `uv run python tools/results.py --write` for the submission page. The design command alone writes 32 tracked files. The results command writes the README and three files under `results/`. All 36 matched the original Git blobs byte for byte, including the plan raster, style maps, heritage comparison and all 13,004 project cells. The built-in gate checked 2,892 used numbers with zero errors. Python ran 351 tests with three skips, and all 57 twin tests passed.

The only file additions were 26 timestamped own receipts from ten tools. Removing only `id` and `time_utc` from each JSON object gave an exact match to an existing receipt for every record, including source hashes, units and all 921 distinct number keys and values. Prune removed zero because the source hashes still match. We excluded the duplicate files from the push. Follow-up on duplicate receipts (#i107)

## Escape routes of the new blocks (`escape`)

`tools/escape.py` (#i78) tests the new-home cells of every style: two road-disjoint ways out on the toolkit's car roads (no bridge between the cell and the rest of the network) and a refuge, safe ground as in `protect.py`, within 400 m on the walking graph. It prints the share of arriving residents that pass, with today's city as comparison, and writes the failing cells as a mask a solver rule can bar. Results and limits: [docs/research/escape-routes.md](../docs/research/escape-routes.md).

```bash
uv run --with networkx python tools/escape.py --city seattle                 # table on the screen, about 12 s
uv run --with networkx python tools/escape.py --city seattle --write --log   # data/escape/ and receipts
```

networkx is not in `pyproject.toml`; `--with` fetches it. The city needs an entry in `tools/hazards/cities.json`.

## Shelter and stop siting (`siting`)

`tools/siting.py` (#i17) places shelters on buildable ground outside all five zones and stops on the passenger rail lines, by greedy maximal coverage of a style's plan on the 100 m grid, and counts a tree-cover proxy for shade. A few seconds per city:

```bash
uv run python tools/siting.py --city seattle                  # tables on the screen, compact sponge plan
uv run python tools/siting.py --city seattle --write --log    # data/siting/seattle.json, -shelters.geojson, -stops.geojson, receipts
```

Reaches, target and spacing are constants at the top of the file, all labelled assumptions. Method, results and limits: [docs/research/siting.md](../docs/research/siting.md).

## Shapes hand-in (`shapes`)

`tools/shapes.py` writes a style's plan as the shapes the organisers re-run (#i95): the whole city, one shape per 100 m cell that holds residents or buildings after the plan, each with `residents`, `built_m2` (footprint), the cell id `r<row>c<col>`, `floors` on the cells that receive residents, a `kind` and the cell's share in each zone. Emptied cells are left out, as the organisers ruled; a building without residents stays in with `residents = 0`. Why cells and not districts: the re-run counts a shape's residents "scaled by how much of each district is in the zone", so a shape that straddles a zone edge smears its residents over it.

```bash
uv run python tools/shapes.py --city seattle --style compact_sponge --write --log   # data/shapes/seattle-compact_sponge.geojson, receipts
uv run python tools/shapes.py --city seattle --style compact_sponge --check          # the checks, each with its numbers
make shapes CITY=seattle STYLE=compact_sponge                                         # both, after tools/results.py for the style
```

Rerun it whenever the plan changes (the style, a solver rule, the heritage rule); `tools/results.py` for the style comes first, because the checks read `results/exposure.csv`. `tools/test_shapes.py` runs the checks on every file in `data/shapes/` inside `make check`, so a file that is no longer the plan on `main` fails the gate and names this command. The checks: each id once and on the city grid; residents sum to `check_city`'s residents; `built_m2` sums to the total the file states; no negative value; no shape without residents and buildings; every cell of the style's GeoJSON carries the plan's residents (no old residents on emptied cells); residents and built m² per hazard, counted on the shapes with the grid's zone shares, equal `results/exposure.csv` and do not rise against today.

**Saving to the server.** `save_shapes` takes 50 features and 2,000 vertices per call and the sign-in is OAuth, so a script cannot send the file; the calls go through a Claude Code session. `--save-plan <dir>` writes them as `call-NNN.json`, each the `features` argument of one call: send the first, then each next one with `append_to` set to the ref the call before returned, and record the last ref with `--ref <ref>`. By default cells whose share is exactly 0 or 1 in every zone are merged, per combination of zones, into MultiPolygons of rectangles; such a shape is intended to lie wholly in or wholly out of each zone, so the scaled count matches cell by cell on the local grid. Cells with a share between 0 and 1 stay single. `--per-cell` writes every cell as its own feature (Seattle compact sponge: 440 calls instead of 89).

**What the server does with a saved shape** (tried on 5 December, 6 cells, `save_shapes` receipt `510c16f4ad15774a`, `read_sites` receipt `1713e93aa85bcf3d`): `read_sites` returns the same `zone_share` per cell as our grid (0.4, 0.4, 0.3, 0.2, 0.2 for landslide, 0.1 for liquefaction). Its `residents_in_zone` and `built_m2_in_zone` are today's population and built surface under the polygon times that share, not our `residents` and `built_m2` attributes, which it only echoes: a new-home cell with 178.5 residents in the plan and 40.4 today came back with 12.1 in the landslide zone (40.4 × 0.3). So the toolkit cannot re-count a plan; the count on the attributes is the organisers' own re-run ("Geoffrey uses your residents attribute", 17:55 PT), and our check reproduces it as attribute times share.

**Footprint.** `built_m2` after the plan is `designer.built_of_plan` (#i98): the buildings that stay, plus on a receiving cell at most the footprint of the style's blocks (buildable ground × (1 − green reserve) × residential share × site coverage), and never more than the cell's area or what the cell carries today. The check fails on a shape above that. The solver's own, larger figure (`rehousing.built_after`) only guards its "no built m² row rises" rule.

### Saved shape set `bf2c887a917aec3a`: revised plan (#i184)

The #i134 plan (zero residents in all five scored zones) superseded `100a3899a9ca918e`, so it was saved again on 6 December, 09:34–10:32 PT, from `data/shapes/seattle-compact_sponge.geojson` as `tools/shapes.py --save-plan` writes it: **75** chained `save_shapes` calls (`20261206T173401Z-save_shapes-c0d0ca`, `call_id` `7108bf6e90944569`, through `20261206T183242Z-save_shapes-d70b17`, `call_id` `69f6db5bce67f4f7`), every `append_to` the ref of the call before, and **5** `read_sites` read-backs (`de4ec64384c09fd3`, `db4925715d6eaf9d`, `6bc598725cc6ba9e` at offsets 2440, 2450, 2460; `8544f39c475a6f48` at 0; `863fa322749a3f34` at 1220; `boundary_ref` `c5eb1ec14f218590`). All 80 records are in `data/calls/`, logged live with `calllog.py add` (no hook, no recovery). The ref is recorded in the GeoJSON metadata with `--ref`.

| Part of saved set `bf2c887a917aec3a` | Calls | Saved features | Residents sent | Built m² sent | Server notes |
|---|---:|---:|---:|---:|---|
| Single cells (zone share between 0 and 1) | 1–49 | 2,440 | 0.0 | 3,587,628.0 | 0 caveats; cumulative server area 16.465 km² |
| Merged MultiPolygons (0 or 1 in every zone) | 50–75 | 26 | 709,946.186 | 36,206,965.4 | 21 of 26 repaired (`crossed itself`); 15 of 26 `outside_boundary: true` |
| **Total** | **75** | **2,466** | **709,946.186** | **39,794,593.4** | Server area **143.053 km²** |

- **Payload check:** the features were copied into each call by hand (a script cannot send them, see above), so each call's server area increment was compared with the spherical area of its plan file: 74 of 75 calls fall between `1.002818` and `1.002862` (the same ellipsoid-vs-sphere factor as on 5 December). Call 51 (`zones-00000-2`, a repaired feature outside every zone) returns `1.000502`, as the same feature did on 5 December (`1.000557`). Hypothesis — not yet verified: the server's self-intersection repair drops a small area there. It holds 0 scored-zone residents either way
- **Read-back:** 48 of 2,466 features read back: all 26 merged features, which carry all `709,946.186` residents and `36,206,965.4` of `39,794,593.4 m²`, plus 22 single cells. All 48 ids came back; echoed `residents` sum `709,946.186` and `built_m2` sum `36,257,951.3` equal the local values of the same 48 features, **0** differences. The 2,418 single cells not read back hold 0 residents and `3,536,642.1 m²`
- **Per hazard, attribute × server `zone_share` on the 26 merged features against the local 0/1 share:** residents river flood **`+4.1`** (`zones-00000-3`, `162,990.5` residents, `wholly_in_zones = []`, server share `0.0000250`), coastal flood, liquefaction, landslide, wildfire **`0.0`**; the local count is `0` in all five. Built m²: river flood `2,312,950.9` vs `2,313,045.6` (`-94.7`), coastal flood `267,903.5` vs `266,346.6` (`+1,556.9`), liquefaction `2,506,681.8` vs `2,506,681.8` (`0.0`), landslide `976,376.8` vs `978,131.1` (`-1,754.3`), wildfire `101,695.9` vs `101,701.5` (`-5.6`). The differences come from 7 merged features whose server share is near but not exactly 0 or 1 (e.g. `zones-10100-1` river `0.99949`, `zones-01100-1` coastal `0.9988`), the same pattern as on 5 December
- **`outside_boundary`:** 15 of 26 merged features (all `709,946.186` residents) and 1 of the 22 read single cells came back `true` against Seattle's boundary `c5eb1ec14f218590`. Hypothesis — not yet verified, as before: a MultiPolygon whose edge cells overhang the boundary polygon is flagged as a whole
- `read_sites`'s own `residents_in_zone` still counts today's population under each polygon, not our attributes; the organisers' re-run uses the `residents` attribute (see above)

### Saved shape set `100a3899a9ca918e`: structure, repairs and server read-back (#i142)

All **94** PangeAI calls from the 5 December upload and verification of ref `100a3899a9ca918e` (#i95, commit `4d3804f1`) are committed in `data/calls/` with their verbatim `arguments` and `response` plus `"provenance": "recovered from session transcript, 0f99b52c-2b8b-4b4f-b872-5986a9b1ad07/<subagent>, <timestamp>"`: **89 of 89** `save_shapes` calls (`20261206T054537Z-save_shapes-1ca45a`, `call_id` `561fe522e09dbb3d`, through `20261206T065414Z-save_shapes-d2fbc4`, `call_id` `24fb30a50dc7b10a`) and **5 of 5** `read_sites` read-backs (`2a4a31304c06fcb7`, `2514f33159d8687e`, `a7773926f14285e8`, `e8bf69a8bbe7f486`, `718778cf35c7ce6b`), **0 missing**. Every `append_to` → `ref` link is unbroken across all 89 calls, and all 89 `features` payloads match `tools/shapes.py --save-plan` on `data/shapes/seattle-compact_sponge.geojson` exactly. A later plan revision supersedes ref `100a3899a9ca918e` and requires a new save; these 94 records remain the truthful history of what was saved on 5 December.

| Part of saved set `100a3899a9ca918e` | Calls | Saved features | Local 100 m cells | Residents sent | Built m² sent | Server notes from recovered responses |
|---|---:|---:|---:|---:|---:|---|
| Single-cell features (partial zone share) | 1–63 | 3,147 | 3,147 | 18,496.1 | 4,821,707.5 | 0 caveats; cumulative server area 21.235 km² |
| Merged MultiPolygons (0 or 1 in every zone) | 64–89 | 26 | 18,843 | 691,450.1 | 36,059,752.1 | 21 of 26 repaired; 15 of 26 `outside_boundary: true` |
| **Total saved set** | **89** | **3,173** | **21,990** | **709,946.2** | **40,881,459.6** | Server area **148.222 km²** vs 147.868 km² spherical sum |

- **Upload batching and size cap:** the 89 calls ran in 9 subagents (batches of 10, 10, 10, 10, 10, 10, 3, 13, 13 calls, 21:45–22:54 PT on 5 December), each batch chained from the previous ref. A merged feature of 400 rectangles is ~49 kB of JSON, so `MAX_RECTANGLES = 120` caps each merged feature at ~15 kB
- **21 geometry repairs (of 26 merged features):** in calls 64–89, **21 of 26** `save_shapes` responses carried the caveat `"Feature <id> crossed itself; it was repaired and only its polygon parts kept."` because adjacent rectangles in a GeoJSON MultiPolygon share an edge. The 5 unrepaired merged features (`zones-00111-1`, `zones-01110-1`, `zones-10011-1`, `zones-10100-2`, `zones-11010-1`, calls 75, 79, 82, 84, 87) each hold only 1 or 2 rectangles. Comparing `read_sites` `area_m2` against the spherical area of the sent rectangles: 25 of 26 merged features sit between `1.002788` and `1.002858` (mean `1.002833`; hypothesis — not yet verified: ellipsoid vs spherical area). One repaired feature, `zones-00000-2` (4,194 cells, 120 rectangles, `196,149.1` residents, outside all five zones), returns `28,196,513.8 m²` vs `28,180,815.9 m²` spherical (`ratio = 1.000557`), about `64,125 m²` (~9.5 cells) below the `1.002833 × sent` baseline — unexplained, and its server `zone_share` is `0` in all five scored zones
- **15 `outside_boundary: true` flags (of 26 merged features):** the 3 `read_sites` calls covering all 26 merged features (`2514f33159d8687e`, `a7773926f14285e8`, `e8bf69a8bbe7f486`, offsets `3147`, `3157`, `3167`) passed `boundary_ref = "c5eb1ec14f218590"`. **15 of 26** merged features (`18,348` cells, `691,450.1` residents) came back `outside_boundary: true`; **11 of 26** (`495` cells, `0` residents) came back `outside_boundary: false`. Hypothesis — not yet verified: any MultiPolygon whose boundary cells overhang Seattle's boundary polygon slightly is flagged `outside_boundary: true` as a whole. The other 2 read-back calls (`2a4a31304c06fcb7` at offset `0` and `718778cf35c7ce6b` at offset `1500`) read 22 single-cell sites without `boundary_ref`, so `outside_boundary` was `null`
- **Read-back attribute and `zone_share` check (48 of 3,173 features):** the 5 `read_sites` calls read 48 features (22 single cells + all 26 merged features, carrying `691,769.0` of `709,946.2` residents and `36,113,275.9 m²` of `40,881,459.6 m²` built footprint). All 48 IDs appeared at their sent offsets with `0` differences in echoed `residents` or `built_m2`. Across all 26 merged features, 9 feature-hazard pairs returned a server `zone_share` slightly different from 0 or 1: `zones-00000-3` (`156,602.6` residents, `wholly_in_zones = []`) returned `flood_river` `zone_share = 0.00002496` (`+3.9` attribute-weighted residents), and the other 8 differences occur on `residents = 0` buildings-only shapes. Net attribute-weighted deltas across the 26 merged features against 0/1: river flood `+3.9` residents / `-96.8 m²`, coastal flood `0.0` / `+1,556.9 m²`, liquefaction `0.0` / `0.0 m²`, landslide `0.0` / `-1,754.3 m²`, wildfire `0.0` / `-5.6 m²`. The remaining 3,125 single-cell features were not read back (`read_sites` returns ~10 sites per call), and `read_sites`'s own exposure totals still count today's population rather than our plan attributes

## Tests

```bash
uv run python -m unittest discover -s tools -v
```

## Not yet proven

- Real calls have gone through `add` (5 December, sessions momentum-resilient-city-05 and -39, 44 calls in one of them): the answer envelope and the links under `files[].download_url` are as assumed. Still not proven: the `hook` command, because the exact form in which Claude Code hands an MCP answer to a hook has not been seen live
- Downloads: the toolkit's file host refuses urllib's default User-Agent with HTTP 403 (seen on the first real `export_grid`, 5 December); `download()` sends `curl/8` instead
- Large exports: a GeoJSON of 150,000 buildings may pass 95 MB. `check` reports it; the fix (split the area or compress) is not built

## Flair building sites (`flair_sites`)

`tools/flair_sites.py` checks the candidate sites of the Flair building concepts ([docs/research/flair-buildings.md](../docs/research/flair-buildings.md)) against the five worst-case zones on the 100 m grid and a style's plan. A site is a point, line, polygon, heritage district or a set of cells derived from the plan, listed in `data/flair/<city>-sites.json` with its use and the hazards its design answers. A few seconds per city:

```bash
uv run python tools/flair_sites.py --city seattle                  # table on the screen, compact sponge plan
uv run python tools/flair_sites.py --city seattle --write --log    # data/flair/seattle.json and .md, receipts
```

The verdict rules are in the module docstring and tested in `tools/test_flair_sites.py`.

## Revised Seattle plan (#i134)

`make revised-plan` runs `tools/regenerate_seattle.py`: all shown-plan generators in dependency order, including scenarios, capacity, phasing, sponge streets and research refresh. Each subprocess is checked; a failed stage stops the chain. Logs go to ignored `runs/revision-regeneration/`; `--from <stage>` resumes after correcting a failure. Run `make check` afterwards. No server, model-source edits or toolkit upload is started

`tools/plan_revision.py --snapshot <commit>` preserves the previous plan once in `data/variants/seattle-before-zero-built-up/plan.tar.gz` with a SHA-256 manifest; without that argument it generates the before/after table. `tools/refresh_plan_docs.py` consumes generated files to refresh owned research and the newest decision. The previous residual-exposure alternatives stay historical diagnostics

The revised plan is saved as ref `bf2c887a917aec3a` (#i184, section above). Do not present the previous save `100a3899a9ca918e` as validating the revised plan; the earlier 20 server sites remain historical evidence of the previous plan
