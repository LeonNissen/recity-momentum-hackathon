# Receipt hand-in audit 6 December

Receipts are stored **per call**, not once for Seattle: the audited snapshot has **1,023 JSON records** in `data/calls/`, including 662 finished toolkit calls, 137 unfinished attempts and 224 own calculations. There are 4,754 distinct named quantities and 234 downloaded-file entries

Judges now have [one complete JSONL log](../../data/receipt-log/log.jsonl), a [human-readable index](../../data/receipt-log/INDEX.md) and a [count/hash manifest](../../data/receipt-log/manifest.json). These are generated views of the unchanged original receipts. The brief requires **one GitHub repository with links to code, data, boundary, call log, twin and film**; it does not prescribe a separate receipt-file upload. The plan must additionally exist in PangeAI through `save_shapes`, with its current reference and the team/organisation names in the README

## What is stored

| Record | Stored evidence | Receipt meaning |
|---|---|---|
| Finished toolkit call | `time_utc`, `tool`, `arguments`, `status`, `call_id`, `data_version`, `response`, registered numbers with JSON pointers, output-file paths/hashes, writer/note/provenance | All 662 have native `call_id`; stored responses contain the registered quantities. Some historical responses are explicitly abridged, rather than a complete raw transport transcript |
| Unfinished toolkit attempt | Arguments, time and pending/error response | All 137 lack a usable native receipt; they must not back a published number |
| Own computation | Local `id`, time, `step`, input paths/SHA-256 hashes, named values and writer | All 224 have inputs and a stated step; they have no native PangeAI `call_id`. The brief accepts own data when the log contains its source and step. Only one existing step literally embeds `uv run`; the replay below supplies executable commands for the sampled computations |

The tools are `export_features` 241, `own` 224, `export_grid` 166, `check_city` 109, `find_place` 102, `save_shapes` 91, `read_sites` 44, `find_scenes` 43 and `list_layers` 3. These are records/attempts, not unique successful server calls: repeated cached answers may share a `call_id`

The log includes screening and prototype cities as well as Seattle. Its `index.city` labels follow explicit place names, city-key namespaces, citybench/Autocity mappings, boundary/result refs, historical saved refs and linked references. `seattle_us` is a separate Autocity boundary/run, not the scored `seattle` plan. Multi-city and `unassigned` are explicit labels; no location is guessed from coordinates. Unassigned entries remain a labelling limitation, not silently Seattle. `index.feeds`, `used_in`, original-file links and hashes show registered consumers and evidence; they do not certify every incidental prose/UI use

## Requirements against evidence

Wording comes from the [challenge brief](../challenge-brief.md#what-we-hand-in), its [exact-wording check](scoring-requirements-check.md), [requirements audit](requirements-audit.md) and organiser chat preserved there

| Requirement wording | State | Evidence | Gap / action |
|---|---|---|---|
| “The data files we made or used, our city boundary, our tool-call log” | Tracked exports, per-call records, consolidated log and standalone boundary preview | `data/toolkit/`, `data/calls/`, [log index](../../data/receipt-log/INDEX.md) | Preview is not independently verified as the exact server boundary; source ref remains authoritative |
| “The numbers behind each project … every one with its receipt” | All 147 receipt-aware result quantities match the log; generated README hazard table/CSV match their generator | `results/numbers.json`, `results/exposure.csv`, `tools/test_results.py` | Forecast/model claims and raw per-cell panel values have the log gaps listed below |
| “We re-run five random numbers from your call log” | 25 random stored-receipt checks, plus actual own-computation replay | [25-row sample](../../data/audit/receipts-20261206/sample.md), [machine report](../../data/audit/receipts-20261206/sample.json) | No new external toolkit run was made; cached response resolution is not a fresh organiser rescore |
| “One made-up number zeroes that category” | No mismatched value in the sample or 114 displayed own values replayed | Sample and forecast supplements | Reproducibility does not prove physical assumptions, engineering safety or every prose claim |
| “Numbers from your own data count when your log shows the source and the step” | Existing 224 own records have both; sampled sources have unchanged hashes and upstream toolkit calls | `tools/calllog.py`, sample commands | Forecast experiment-native reports are not registered as own call-log receipts |
| Whole plan through `save_shapes`, `residents` + `built_m2` per home, refs and GeoJSON in README | Current local GeoJSON; historical upload chain recovered | [Shapes status](../../README.md#shapes-hand-in), `data/shapes/seattle-compact_sponge.geojson` | `100a3899a9ca918e` is explicitly stale/historical. Revised save/read-back belongs to #i184; do not substitute the historical ref |
| “plus your team/org name so we can find your calls” | README says identities pending | `README.md`; film placeholders below | Felix supplies exact registered spellings and confirms the owning organisation |
| One GitHub repo and README pointing to each part | Log and audit links added; existing code/twin/shapes pointers retained | Root README | Final film link, judge access and portal submission remain human release gates |

The [standalone boundary preview](../../data/receipt-log/seattle-boundary-preview.geojson) copies `/response/payload/candidates/0/preview` from `data/calls/20261206T015539Z-find_place-17fcdb.json`, native call `628e91e1a3a9bde0`, boundary ref `c5eb1ec14f218590`. It is labelled **preview** in both the original answer and extracted feature. If exact geometry is required, a toolkit-enabled session must retrieve an `export_features` boundary for that ref, provided the toolkit supports that export; otherwise obtain the authoritative geometry from PangeAI. No approximate boundary is presented as verified full geometry

## Judge test and every miss

The uniform sample uses seed **202612061045** over **147** receipt-backed keys in `results/numbers.json`: **25 match, 0 misses**. Two toolkit values were independently resolved from their stored response pointers; 22 own computations were rerun from committed inputs; one own aggregate was recounted from its hashed per-footprint ledger. Every row names its original receipt, value and reproduction command in the [sample table](../../data/audit/receipts-20261206/sample.md)

The broader replay computed 501 own keys, comparing **114 displayed own values**, with **0 mismatches**. The remaining **17 displayed own values** were traced through receipts and input hashes but not numerically rerun in this supplement; they are enumerated in `sample.json → broader_replay.own_shown_not_rederived` (grid cases, evacuation, sponge experiments and footprint aggregates). All 16 toolkit-backed result values have stored response lineage. The full 147-value receipt check has 0 errors

Existing audit commands were also exercised:

```sh
uv run python tools/audit.py draw --n 25 --seed 202612061045 --city seattle --used results/numbers.json
uv run python tools/audit.py report data/audit/20261206T184205Z-draw.json
uv run --with networkx python tools/receipt_replay.py
```

`audit.py report` honestly reports **23 traced, 2 not repeated**: it checks own input hashes and steps without rerunning computations, and requires new MCP calls for toolkit repeats. The separate `receipt_replay.py` performs the local recomputations; its 25/25 result must not be described as 25 fresh toolkit calls

The source audit also checked all **54,619** explanation cells against population rasters and toolkit hazard bands, **133** district flows, **2,859** receiving budgets and **23** source hashes through 13 existing semantic tests, with 0 failures. Detailed scope and claim inventory: [visible-claims.json](../../data/audit/receipts-20261206/visible-claims.json)

Integration check after rebasing: the local primary cache's model `084dcc7bb5f275867bd0bb498c6b2fd1415dc52c7ec194a0e798cb9fe0954c44` has 54,619 scored-cell rows. All cached `before` and `after` populations match the committed plan raster within 0.001 residents, with 0 mismatching rows; `r135c175` is now 0→0. This specific [cached-artifact check](../../data/audit/receipts-20261206/cache-check.json) supersedes the older #i208 example for that cache only, without asserting browser acceptance or changing the owner's ticket

| Miss / gap | Exact extent | Evidence / disposition |
|---|---|---|
| Rain-court distance wording | Pitch called the rain court 135 m from S01. F03 candidate→S01 is 134.906 m; roof centre after `[17,-15]` offset→S01 is 152.518 m | `future_court.py` computes distance before offset. Corrected pitch to “The F03 candidate point is 135 metres from S01”; geometry unchanged |
| Forecast own receipts absent | Eight pitch number-card rows: splits/training; six MAEs; parameter/trial counts; 26,208 origins; historical warnings/false alarms/hours; follow-up warnings; severity counts; threshold/protocol constants | No own receipt hashes any `hazard_ml/` input. Native metrics/protocols/CSV reports exist; this is a log gap, not a proved fabricated number. [Exact claims and source files](../../data/audit/receipts-20261206/visible-claims.json), [forecast gaps](../../data/audit/receipts-20261206/forecast-gaps.json) |
| Six forecast MAEs | Chronos 1.881/2.866/4.496 cm, LightGBM 2.040/3.965/4.746 cm | Independently recomputed from 2,424 prediction rows per model: **6/6 match**. Still no own call-log receipt; warning algorithms were not rerun here |
| Newly integrated live forecast panel | Three forecast levels/ranges, 49 plotted observations, 2.078 m threshold and 2,912 development pairs per horizon | `hazard_ml/live/latest.json` has source URLs, checkpoint/data hashes and timestamps; `fixtures/receipt.json` preserves recorded NOAA requests. Eight recorded-response tests pass in the final gate, but these are experiment-native receipts, not common `data/calls/` own entries. Included in #i219 |
| Cell/OD/budget per-value indexing | Why/explorer panels use raw arrays and source pointers, not individual `{value,receipt}` entries | Semantic comparisons pass for all cells/flows/budgets; strict per-value own-key indexing is incomplete. Upstream toolkit bands carry native call IDs |
| Authored landmark counts | Two Cascade garden bridges; seven Rain Grove collectors; candidate-distance calculation | Inspectable authored geometry/code and source sites, not own logged numerical entries; illustrative design, not engineering performance |
| Local-only audit shortcut | Pitch cites ignored `runs/pitch-prep/check_pitch.py` | That exact command is not available to judges. The committed replay here provides the receipt/MAE checks it actually covers, not a replacement for every old scratch check |

No missing number was assigned an invented receipt; no receipt content was edited. Published data with a source report is distinguished from a number with a registered call-log receipt

## Reproduction and gate

```sh
make receipt-index
make receipt-index-check
uv run python tools/calllog.py check --used results/numbers.json
PYTHONPATH=tools uv run python -m unittest tools.test_plan_explanations tools.test_results
uv run --with networkx python tools/receipt_replay.py
```

After adding/removing/replacing receipts or changing registered consumers, run `make receipt-index` and commit all generated files. The generator hashes original receipt bytes and preserves each complete stored record inside `log.jsonl`; it never changes `data/calls/`. Its tests cover lossless preservation, unknown labels, explicit ref/source and saved-chain attribution, and freshness across different Python hash seeds

Final gate counts and the checked commit are recorded in the completion entry for #i216. The gate uses `make -o twin-data -o twin-install check` with an existing `cities.json` cache and installed frontend dependencies. It runs lint, Python/frontend tests, receipt checks, the new freshness gate and the frontend production build; it deliberately does not rebuild city geometry, reinstall dependencies or establish browser/runtime acceptance. The initial gate caught a nondeterministic index-evidence order; sorted graph traversal fixes it and cross-process tests cover it

The integrated gate completed **750 Python tests (3 skipped), 173 frontend tests (0 failures), 4,901 displayed receipt-value checks (0 errors), 1,023 indexed records (0 stale generated files)** and a 1,854-module production build. Context7's documentation lookup returned a monthly-quota error; it supplied no fresh NumPy API documentation. The replay uses existing repository computation paths, and its numerical checks ran successfully

## Only Felix and the toolkit owner can finish these gates

Felix supplies the exact registered **team name** and **PangeAI organisation name** in the README. Current placeholder locations are `film/edit.json:3` (`[TEAM NAME]`) and `:4` (`[PANGEAI ORGANISATION]`), expanded in the team card at `:17`; the follow-up instruction is `film/README.md:546` and the release checklist at `docs/hand-in-checklist.md:19,47`. Historical names are not confirmation of the registration

Felix confirms roster/track, judge repo access, accepted film and submission. No submission, publication, visibility change or external message occurred in this audit. The **#i184 toolkit owner** completes revised `save_shapes` and `read_sites`, archives their actual receipts and supplies the current reference. No additional `check_city` or `read_sites` call is needed to explain the verified local sample; fresh toolkit replay remains separate if desired
