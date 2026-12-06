# Resilient city: one entry point for the checks and the data explorer.
# `make check` is the gate before every push ([CHK-1] in CLAUDE.md).

.PHONY: check audit test-tools test-agent test-agentic agentic test-landuse test-hazard-ml lint log-check twin-install twin-data twin-tiles twin-test twin-build dev scenes render film model3d model3d-imagery model3d-still

check: lint test-tools test-agent test-agentic test-landuse test-hazard-ml twin-data log-check receipt-index-check twin-test twin-build
	@echo "make check: all steps passed"

lint:
	uvx ruff check tools response_agent agentic

test-tools:
	uv run python -m unittest discover -s tools

# The agentic design loop (#i115): fake city, mock agents, no data and no Claude calls.
test-agentic:
	uv run python -m unittest discover -s agentic

# Run it for real: make agentic CITY=seattle ROUNDS=2 (headless Claude Code agents; MOCK=1 for offline agents)
agentic:
	uv run python agentic/run.py --city $(or $(CITY),seattle) --rounds $(or $(ROUNDS),2) $(if $(MOCK),--mock) --write

# The response agent has its own environment (LightGBM, PyTorch); its tests need no data and no weights.
test-agent:
	cd response_agent && uv run python -m unittest

test-landuse:
	uv run --project bonus_model python -m unittest discover -s bonus_model/landuse -p 'test_*.py'

test-hazard-ml:
	uvx ruff check hazard_ml
	uv run --project response_agent python -m unittest discover -s hazard_ml/live -p 'test_*.py'
	uv run --project response_agent python -m unittest discover -s hazard_ml/heat -p 'test_*.py'
	uv run --project response_agent python -m unittest discover -s hazard_ml/timeseries -p 'test_*.py'
	uv run --project bonus_model python -m unittest discover -s hazard_ml/flood -p 'test_*.py'
	uv run --project bonus_model python -m unittest discover -s hazard_ml/damage -p 'test_*.py'
	uv run --project bonus_model python -m unittest discover -s hazard_ml/flood_scale -p 'test_*.py'
	uv run --project bonus_model python -m unittest discover -s hazard_ml/damage_scale -p 'test_*.py'
	uv run --project response_agent python -m unittest discover -s hazard_ml/timeseries_scale -p 'test_*.py'
	uv run --project response_agent python -m unittest hazard_ml.extreme_water.test_events hazard_ml.extreme_water.audit.adversarial_checks hazard_ml.extreme_water.audit.causality_checks

# Every number the explorer shows must have a receipt in the call log.
log-check: twin-data
	uv run python tools/calllog.py check --used twin/public/data/cities.json $(foreach f,$(wildcard data/design/*/*.json),--used $(f))

.PHONY: receipt-index receipt-index-check
receipt-index:
	uv run python tools/receipt_index.py --write

receipt-index-check:
	uv run python tools/receipt_index.py --check

# Self-audit (#i85): draw 5 shown numbers at random like the judges and list the toolkit calls to repeat.
# Not part of `check`: the repeat needs an agent session with the toolkit. Then `tools/audit.py report <draw>`.
audit: twin-data
	uv run python tools/audit.py draw --city $(or $(CITY),seattle) $(if $(POOL),--pool $(POOL))

twin/node_modules: twin/package-lock.json
	cd twin && npm ci
	@touch twin/node_modules

twin-install: twin/node_modules

# Rebuild twin/public/data/ (git-ignored) from data/calls/ and data/toolkit/.
twin-data: twin-install
	uv run python tools/build_twin_data.py
	uv run python tools/model3d/future.py
	cd twin && node future/compress.mjs
	uv run python tools/model3d/future_hazards.py
	mkdir -p twin/public/data/waterfront-2080
	cd twin && node future/waterfront-2080/build.mjs
	uv run python tools/build_satellite_review.py
	uv run python tools/build_landuse_review.py
	uv run python tools/build_landuse_review.py --dataset bonus_model/landuse/data-expanded --metrics bonus_model/landuse/results/parallel/final/metrics.json --selection bonus_model/landuse/results/parallel/selection.json --output twin/public/landuse-v2
	uv run python tools/build_hazard_ml_review.py

# Bake the whole-city buildings into PMTiles again (twin/README.md, "Whole city as tiles"). Needs tippecanoe
# (brew install tippecanoe). `make twin-data` already bakes what is missing or stale where tippecanoe is installed.
twin-tiles:
	uv run python tools/build_twin_tiles.py
	uv run python tools/build_twin_data.py

# Clip the Sentinel-2 scene of each city into data/scenes/ (needs internet; the clips are committed).
scenes:
	uv run python tools/fetch_scenes.py

twin-test: twin-install
	cd twin && npm test

twin-build: twin-install twin-data
	cd twin && npm run build

# Portable prebuilt judge edition, no upload. Override STATIC_OUT for a fresh output folder.
STATIC_OUT ?= runs/twin-static
.PHONY: twin-static
twin-static: twin-install twin-data
	uv run python tools/build_twin_static.py --output $(STATIC_OUT)

# The data explorer on http://localhost:5273
dev: twin-install twin-data
	cd twin && npm run dev

# One shot of the explorer as a video file, frame by frame (twin/README.md, "Render a film clip").
# Output: runs/render/<time>-<shot>/ (git-ignored). Needs Google Chrome and ffmpeg.
SHOT ?= shots/test-san-francisco.json
render: twin-install twin-data
	cd twin && node render.mjs $(SHOT)

# The film shots of one city, written from its grids and rendered: arrival, one shot per hazard, pull-back.
# The city is a parameter and has no default (no city is decided): make film CITY=kochi
# Output: runs/film/<time>-<city>/ with shots/, one clip per shot, film.mp4 and sheet.jpg (git-ignored).
# FILM_ARGS takes the options of twin/storyboard.mjs, for example FILM_ARGS="--fps 60 --only flood_coast,landslide"
# The recorded camera path of a city (twin/shots/<city>-path.json) instead: FILM_ARGS="--path --seconds 60 --style compact_sponge"
FILM_ARGS ?=
film: twin-install twin-data
	@test -n "$(CITY)" || (echo "make film CITY=<id>   one of the cities in twin/public/data/cities.json"; exit 2)
	cd twin && node storyboard.mjs --city $(CITY) --render $(FILM_ARGS)

# The editable 3D model of Seattle (docs/model3d.md): arrays from data/toolkit/, then a Blender file.
# Output: runs/model3d/seattle/seattle.blend (git-ignored, about 400 MB). bpy comes from PyPI, no Blender install.
BPY = uv run --no-project --python 3.11 --with "bpy==4.5.*" python
SHOT ?= downtown_dusk
.PHONY: future-export
future-export: twin-install
	uv run python tools/model3d/future.py --film
	uv run python tools/model3d/check_future.py
	uv run python tools/model3d/check_ring.py
	uv run python tools/model3d/check_spatial.py
	cd twin && node future/compress.mjs
	cd twin && npm run future:portable
	$(BPY) tools/model3d/future_blend.py

# Path-traced stills of the proposal with the Ring City layer (docs/research/ring-city.md): make ring-still RING_SHOT=sky
RING_SHOT ?= commons
.PHONY: ring-still
ring-still:
	$(BPY) tools/model3d/ring_render.py --shot $(RING_SHOT) $(ARGS)

model3d:
	uv run python tools/model3d/prep.py
	$(BPY) tools/model3d/scene.py

# Aerial photo for ground and roofs (needs internet, about 7 minutes); run `make model3d` again afterwards.
model3d-imagery:
	uv run --with pillow python tools/model3d/fetch_imagery.py

# One frame of a shot on this machine: make model3d-still SHOT=downtown_dusk
model3d-still:
	$(BPY) tools/model3d/render.py --shot $(SHOT) $(ARGS)

# The whole design chain of one city in order, written and logged, then the gate (tools/README.md, "Design chain").
# Solver, scorecard, styles with maps, rationale, energy, exposure of the plan, stress test. Each rerun logs its
# numbers again; `calllog prune` then deletes the own records the rerun replaced, or `make check` fails on them.
# No default city: make design CITY=seattle
DESIGN_NAME ?= rehousing-v2-cap150
.PHONY: design
design:
	@test -n "$(CITY)" || (echo "make design CITY=<key>   a key of citybench.CITIES, for example seattle or kochi"; exit 2)
	uv run python tools/rehousing.py --city $(CITY) --write --log
	uv run python tools/scorecard.py --city $(CITY) --write --log
	uv run python tools/designer.py --city $(CITY) --write --maps --log
	@if [ -f data/heritage/$(CITY)-districts.geojson ]; then uv run python tools/heritage.py --city $(CITY) --write --log; fi
	uv run python tools/landcarbon.py --city $(CITY) --write --log
	uv run python tools/landcarbon_commitments.py --city $(CITY) --style $(STYLE) --write --log
	uv run python tools/buildings_after.py --city $(CITY) --style $(STYLE) --write --log
	uv run python tools/rationale.py --city $(CITY) --write --log
	uv run python tools/energy.py --city $(CITY) --write --log
	uv run python tools/exposure.py --city $(CITY) --design-grid data/rehousing/$(CITY)-plan-v2.tif --name $(DESIGN_NAME) --write --log
	uv run python tools/stress.py --city $(CITY) --write --log
	uv run python tools/calllog.py prune
	$(MAKE) check

# The plan of one style as the whole-city shapes for the hand-in, one shape per 100 m cell, with its checks
# (tools/README.md, "Shapes hand-in"). Run tools/results.py for the style first: the checks read results/exposure.csv.
STYLE ?= compact_sponge
.PHONY: revised-plan
revised-plan:
	uv run python tools/regenerate_seattle.py

.PHONY: shapes
shapes:
	@test -n "$(CITY)" || (echo "make shapes CITY=<key> [STYLE=<style>]   for example CITY=seattle STYLE=compact_sponge"; exit 2)
	uv run python tools/shapes.py --city $(CITY) --style $(STYLE) --write --check --log
	uv run python tools/calllog.py prune

# Autocity (tools/autocity/README.md): the API on :5274 and the twin on :5273, then open /.
# The API starts headless Claude Code agents that spend credits; caps in tools/autocity/jobs.py (AUTOCITY_BUDGET_*).
.PHONY: autocity
autocity: twin-install
	@trap 'kill 0' EXIT; uv run python -m tools.autocity.server & (cd twin && npm run dev)
