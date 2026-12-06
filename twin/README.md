# Data explorer (`twin/`)

## Click to explain the Seattle plan (#i206)

**The primary view is the real `/future.html` model used in the pitch and film (#i211).** Click a building, block or ground to open its native **Why this place?** panel. The decision headline, two large residents-today/after numbers, five short hazard rows, one sentence why and district moves fit on a projector view. **Sources and planning rules** folds away the exact source files/bands, capacity and constraint details, and the limits of causal attribution. Close with **×** or Escape

Direct camera-plus-panel links: [restored landslide slope `r121c125`](http://localhost:5273/future.html?why=landslide&clean=1) (**80.4 → 0** residents, moderate landslide class covering the cell); [receiving block `r144c142`](http://localhost:5273/future.html?why=receiving&clean=1) (**20.5 → 190**); [kept historic building `r149c139`](http://localhost:5273/future.html?why=heritage&clean=1) (**161.4 → 161.4**). These open the actual 3D city at the selected cell and show the panel immediately. The three buttons inside the panel change between the examples without reloading. `?why=r<row>c<col>` also opens another model cell; omit `clean=1` for the normal controls. Building forms remain illustrative and can differ from scored planning capacity

During `/future.html?path=seattle-pitch-2080&presentation=1` (or another authored path), press **Space** to pause, then click the city. The why panel remains visible in the clean presentation picture; its own section is independent of the hidden technical panels. **Space** resumes the same route and closes the why panel. This adds no path state or geometry and changes no playback timing. **H** still restores the normal controls. The older 2D explorer retains the same saved evidence as a secondary technical view

The committed [`data/plan-explanations/seattle.json`](../data/plan-explanations/seattle.json) is built with `uv run python tools/plan_explanations.py`. This reads the saved four-band `data/rehousing/seattle-plan-compact_sponge.tif`, toolkit rasters, the style GeoJSON, rationale and `data/relocation-proof/` audit. It does **not** rerun the optimiser or export a model. The source hashes fail `tools/test_plan_explanations.py` if inputs change; rebuild the evidence after an adopted-plan revision. The frontend bundles this file as an asset, so it works in dev and production without a new API. Refresh an old 2D explorer cache separately with `uv run python tools/build_twin_data.py --city seattle`; this does not run the 3D exporter. If the existing 3D population disagrees at a clicked cell, a prominent warning identifies the scored card as authoritative; cached model alignment is tracked as #i208

Limits: the hard zero-zone rule establishes why an exposed cell is emptied. The saved data has no per-cell binding-constraint or tie-breaking trace; the card says so for other choices and distinguishes global priorities (hazard objective, fewest movers, shortest district travel) from proven cell causes. Move rows are **district totals**, never an assignment of the clicked cell's residents. District-centroid distance counts internal moves as zero; it is neither household travel nor a walking route. Unknown hazard values remain unmodelled, and restoration is a proposed use with the audit's site-assessment limits

Verification: `node twin/check-why-3d.mjs http://127.0.0.1:5286 /absolute/path/to/runs/why-3d` opens all three 3D camera links, closes their cards and performs actual pointer clicks on the city. It checks sourced counts, five hazard rows, folded sources, projector typography, visible move destinations and Space pause/click/resume in presentation mode; screenshots and a JSON report are saved locally. `node twin/check-plan-explanation.mjs` remains the 2D regression plus native 3D panel check. `make -o twin-data -o twin-install check` uses an already generated public-data cache and installed dependencies, running the repository gate without the model-export recipe; use this form when model regeneration is explicitly excluded

## Editable 2080 fly-through (#i127)

**Estimated zone edges** starts at **Hide lines**. Pick one hazard to highlight its approximate boundary in pink, or **All zones** for the five colored outlines. Changing this selector pauses a running fly-through and keeps the camera in place. Resuming playback restores the recorded edges. The separate hazard simulations have their own controls.

Open `/future.html?path=seattle-pitch-2080&presentation=1` for the unattended three-act pitch (#i152): 0–48 s **Earth attacks**, 48–110 s **The city moves, but barely**, 110–174 s **Worst case on**. Presentation mode hides controls, starts automatically, follows wall time through render/scenario waits and leaves all five source-zone edges plus the current worst river case on (toolkit RP500, or the validated own hydraulic case). The toolkit RP500 map is shown separately in acts one and three. Six seconds of headroom keep the live run below 180 s. `&autoplay=0` loads paused; `&t=48` starts midway. **N** or **Speaker paced** still provides a separate manual beat mode. `/future.html?path=seattle-film-2080` remains the separate 60-second camera setup

Measured on the adopted plan and freshly rebuilt model in Chrome 158.0.8127.108: **175.80s at 1×**, 0 page/HTTP errors. The separate navigation-to-ready observation was 3.56s (cache state uncontrolled; an earlier run took 37.66s to load and 175.00s to play). For a live clock, preload with `&autoplay=0`, then Space; default presentation URLs remain unattended autoplay. Latest verification and three representative stills: `runs/flythrough/three-act-rebuilt/report.json` and `act-{1,2,3}-detail.png`

Open **Views → Fly-through editor** or press **F**. Named path links open the editor automatically. The **Fly-through** panel captures the current normal-navigation camera with **K**, edits timing, captions, field of view, Today/Proposed, layer and marker choices, and simulation state. Reorder, delete, play from any keyframe, pause, scrub, change speed or loop with a smooth return. **N** runs to the next keyframe and waits; **Space** plays/pauses; **H** hides the viewer controls; **Esc** stops. Dragging, scrolling or flying manually pauses the route

Save drafts by name in this browser, or use **Export / save file** and choose `twin/shots/<slug>.json`. Browsers without a file picker download the file; copy it there. Import restores and validates a file. Version 1 JSON files under `shots/` become named paths after the viewer reloads (rebuild for production). [The format and path guide](shots/README.md) documents coordinates, hold/travel semantics, states, sources and limits. The explorer's older geographic paths remain separate

The route drives the viewer's existing camera and render hooks and tolerates streamed tiles arriving while it moves. Today geometry loads before a phase cue proceeds. Positions use a bounded cubic spline, shortest heading/tilt turns and terrain clearance; arbitrary authored routes still need visual checks for buildings. Flood images are depth/source-map overlays draped over approximate cell heights, not surveyed water surfaces. Physical arrival and closed-lock coastal scenarios use assumed forcing and separate Today/retention-plan water fields; the scored toolkit RP500 river map appears independently. The final physical river holds its declared fully forced worst-case frame, not the first resident-exposure peak. Source-edge cues for landslide/liquefaction/fire do not simulate motion or failure; heat has no dynamic simulation here

The pitch scoreboard imports committed `results/numbers.json` at build time: all five scored zones, residents and weighted buildings today → plan, with the exact receipt IDs on every count. `src/flythrough-shots.test.js` cross-checks these against `results/exposure.csv`; rebuild after a plan revision. Rows overlap and must not be summed. The simultaneous zone edges reconstruct toolkit cell shares; they are not coupled physical failures or a safety certification. The source-map overlay remains separate from new physical hazard simulations

Physical river/coast selections require their committed manifest's `inputs.style_sha256` to match the displayed model's style GeoJSON hash. After a plan revision, stale physical fields are replaced with toolkit RP500 river / scored coastal zone edges and an explicit current-plan-rerun caption. Once the physical manifests are refreshed and rebuilt, the requested physical cases play again without editing the shots. The scoreboard always keeps the fixed toolkit-zone counts

Act two shows resident-weighted groups of lights from current model origin/receiving-cell totals. Nearest-capacity pairing and elevated arcs are **illustrative**, not the solver's district transport, household observations or street routes. The displayed mean comes separately from the solver receipt; within-district moves counted as zero can understate real travel. A model/result mover mismatch suppresses lights with a rebuild notice. No remaining-building use labels are inferred from residential relocation: per-building assignments must exist before they can be shown. [Pitch narration and caveats](../docs/pitch-draft.md)

`node future/check-pitch.mjs http://127.0.0.1:5294 /absolute/path/runs/flythrough/three-act` measures unattended 1× presentation playback, verifies all three acts, all final zones and receipt cells, and captures one screenshot per act plus final and move detail. It owns one background tab in the separate Chrome debugging profile on port 9333 and closes it. `check-flythrough.mjs` retains editor/import/loop checks and the older full-route run

A local web app to look at what the PangeAI toolkit delivers for each candidate city (#i22, infrastructure and satellite layers #i28). The explorer includes a separate before-and-after view of Seattle. **The city is Seattle** ([decisions.md](../docs/decisions.md), #i58): the app opens on Seattle in 3D; the other cities stay as tabs and in the "Compare cities" table, in alphabetical order.

## Start it

```bash
make dev        # installs the packages, rebuilds the data files, starts the server
```

Then open **http://localhost:5273/explorer.html** for the data explorer; `/` is Autocity (#i171), and old `/?city=…` links are forwarded to the explorer. Needs Node.js and `uv`. The base map (OpenFreeMap) loads from the web, so it needs internet; the toolkit data is local.

## Hosting

`make twin-static` rebuilds the data and produces **`runs/twin-static/`**, a prebuilt static site with relative URLs. Upload the folder contents to a static host, including when the URL has a prefix such as `/momentum/`. The core entry pages are included: `index.html` (Autocity), `explorer.html`, `future.html`, `satellite.html`, `landuse.html`, `ml.html`, `autocity.html`. The landed original waterfront and landmark library are included as `waterfront-2080.html` and `waterfront-landmark.html` too. Autocity becomes a saved-city catalog: starting agents still requires the local API. No account, key or backend is needed for the included evidence and models

Local check from the repository root:

```bash
uv run python -m http.server 8000 --bind 127.0.0.1 --directory runs/twin-static
```

Open `http://127.0.0.1:8000/future.html?path=seattle-pitch-2080` for the pitch, ending on the 500-year river case. Open `http://127.0.0.1:8000/?city=seattle` for all seven hazard source layers and the river/coast worst-step selectors; **Arrival of the river flood** plays the illustrated flood wave. Today and Proposed stream their own tile packages. Heat, shaking and zone edges remain source-map evidence, not physical failure animations. `?path=seattle-film-2080` is the shorter camera route

The static explorer uses its bundled satellite image on a local background by default. Add `&basemap=online` to the explorer URL to use OpenFreeMap street context (internet required). The model, satellite crops, ML galleries, hazard rasters and simulations are packaged locally. `file://` double-clicking is unsupported: serve the folder over HTTP. On hosts without HTTP Range, including Python's basic server, the PMTiles adapter downloads each selected city's archive once and slices it in memory; a proper Range host transfers only requested chunks. No service worker, redirects, SPA fallback, Google key or Node runtime is required

The build also writes **`runs/twin-static-lite/`** and **`runs/twin-static-judge.zip`**. Lite retains all six pages, both complete streamed city packages and all galleries. It omits monolithic model downloads, replaces the full export audit with the same inspection metadata used by the streamed viewer, and uses PMTiles instead of duplicate whole-city building GeoJSONs. The 2 km sample remains available. Use the default streamed route in lite; `?full=1` and Browser GLB downloads belong to the full package

### Judge download and exact README text

The ZIP is prebuilt locally; **it is not yet uploaded or linked for judges**. After Felix chooses and authorizes a release/download destination, add its actual download link beside these lines in the root README:

> Download **twin-static-judge.zip**, unzip it, then run this command inside the extracted `twin-static-judge` folder: `python3 -m http.server 8000 --bind 127.0.0.1`
>
> Open **http://127.0.0.1:8000/future.html?path=seattle-pitch-2080** for the Seattle 2080 pitch and **http://127.0.0.1:8000/?city=seattle** to inspect and play the worst cases. Requires Python 3 and a browser with WebGL2; no build, Node, uv, API key or account. The default backdrop, 3D model and evidence are included; the optional online street basemap requires internet. Stop the server with Ctrl+C

Or, after downloading the ZIP, run one shell command:

```bash
unzip twin-static-judge.zip && cd twin-static-judge && python3 -m http.server 8000 --bind 127.0.0.1
```

### Sizes and host fit

Every file's exact uncompressed bytes and limit flags are in `assets.csv` inside each folder; `inventory.json` gives totals and every file over a limit. `runs/twin-static-inventory.json` also records ZIP bytes/SHA-256 and both editions. The tracked [build receipt](../docs/twin-static-inventory.json) is a dated snapshot: rerun after any model or plan update. Payload totals exclude the two inventory files themselves. Including those inventories, the full folder is 2,459,179,850 bytes / 13,710 files, and lite is 1,318,819,882 bytes / 13,703 files; their individual sizes are recorded in the receipt

| Edition, verified build snapshot | Payload bytes | Files | Notes |
|---|---:|---:|---|
| Full static folder | 2,458,267,952 | 13,708 | Complete browser GLB downloads included; raw/film GLBs excluded |
| Lite static folder | 1,317,909,390 | 13,701 | Same default streamed models and evidence |
| Judge ZIP | 629,017,785 | — | Compressed lite folder, below the release-asset limit |

The largest streamed detail tile is `data/seattle/browser-ece2d7e2c541/tile--1_-3-detail.glb`, **23,440,628 bytes**: already below 25 MiB. Do not split the monolithic GLB into arbitrary byte chunks: the existing spatial overview/detail packages are the working split, with shared textures and camera-driven detail loading. Gzip/transport compression alone does not bypass a host's uncompressed file limit

| Host | What fits and what needs changing | Human/account requirement |
|---|---|---|
| GitHub Pages | Neither complete edition fits the **1 GB site limit**. Full also has four files over Git's **100 MiB** limit: Hamburg/Seattle `buildings_city.geojson`, `seattle-2080-browser.glb`, `seattle-today-browser.glb`. Lite has no file over 100 MiB but still needs external data hosting or a smaller evidence subset | Public repo on GitHub Free, or an eligible paid plan for a private source repo. Repo was verified PRIVATE during this task; no visibility change made. A Pages website can expose content even when its source repo is private |
| Cloudflare Pages alone | Full exceeds **25 MiB** on eleven files; lite on four: Hamburg `buildings_city.pmtiles` (54,010,143) and `roads.geojson` (39,015,865), Seattle `buildings_city.pmtiles` (39,322,748) and `roads.geojson` (30,603,541). The full inventory adds the four Git-limit files plus San Francisco/Kōchi building GeoJSONs and `seattle-plan.json`. All stream tiles fit. Lite's file count fits Wrangler's free-plan 20,000-file limit; dashboard drag-and-drop's 1,000-file limit does not | Cloudflare account; public Pages project. No source-repo visibility change needed for prebuilt upload |
| **Cloudflare Pages + R2 — recommended** | `tools/prepare_twin_cloudflare.py` separates all `data/` into R2 and rewrites only generated asset roots. Verified split: Pages 203,014,187 bytes / 12,876 files; R2 1,114,895,527 bytes. Every Pages file is below 25 MiB. PMTiles stays intact and uses Range; GLB tiles remain ordinary objects | Felix chooses the account, public bucket/domain and project, confirms any billing enrollment and authorizes publishing. Set bucket CORS before browser use. Prefer a custom domain for judged traffic; `r2.dev` is rate limited and intended for development |
| Netlify | Use prebuilt **lite** through CLI/file-digest API, not browser drag-and-drop. Its directory counts fit the documented 54,000-per-directory limit; its total count fits the ZIP API's 25,000-file extraction limit. Current cited docs do not establish a reliable universal per-file/site byte ceiling: account transfer/credit limits and actual acceptance remain unverified. No remote trial was made | Netlify account, chosen site and publication approval; no repository visibility change necessary. Confirm the account's limits before upload |
| GitHub Release download | Judge ZIP is below **2 GiB per asset**. Upload the prebuilt ZIP, not GitHub's automatic source archive (which omits ignored generated assets). No embedded hosting: judges run the one command above | Felix publishes the release/asset and makes it readable to judges; a private repo's release still requires access |

Limits verified 6 December against [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), [Git file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github), [release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases), [Cloudflare Pages limits](https://developers.cloudflare.com/pages/platform/limits/), [direct upload](https://developers.cloudflare.com/pages/get-started/direct-upload/), [Netlify deploy infrastructure](https://docs.netlify.com/deploy/deploy-overview/) and [Netlify ZIP API](https://docs.netlify.com/api-and-cli-guides/api-guides/get-started-with-api/#zip-file-method). MiB means 1,048,576 bytes; the inventory uses the providers' binary per-file thresholds rather than rounding to decimal MB

### Prepared route, only after Felix's hosting go

1. Felix signs into his chosen Cloudflare account, chooses a Pages project name and R2 bucket, and approves public access and any billing enrollment. Repo visibility can stay private. R2 Standard currently includes 10 GB-month storage and free egress; operations and usage beyond the allowance can be billed ([pricing](https://developers.cloudflare.com/r2/pricing/))
2. Felix supplies the public R2 base URL. Prepare files locally; this command uploads nothing:

   ```bash
   uv run python tools/prepare_twin_cloudflare.py --data-origin https://REPLACE_WITH_PUBLIC_BUCKET_DOMAIN/data/
   ```

3. The result is `runs/twin-static-cloudflare/pages/` and `runs/twin-static-cloudflare/r2/data/`. Use an already configured S3-compatible uploader, for example `rclone copy runs/twin-static-cloudflare/r2 R2REMOTE:BUCKET`, retaining the `data/` prefix. Account credentials are configured by Felix; do not put them in the repo. Public bucket setup and uploading are publishing actions, separate from preparation ([upload methods](https://developers.cloudflare.com/r2/objects/upload-objects/), [public access](https://developers.cloudflare.com/r2/buckets/public-buckets/))
4. In the R2 dashboard's CORS JSON editor, paste generated `r2-cors.json`, replacing its Pages origin. Allow GET/HEAD, the Range request header and exposed ETag/Content-Range/Content-Length/**Content-Encoding**. The latter is needed to distinguish an automatically decoded gzip response across origins. Serve `.gz` plan archives as binary gzip files **without** `Content-Encoding: gzip`, or as correctly gzip-encoded JSON; the viewer handles both. Do not double-encode or rewrite object paths. This template uses the dashboard format; Wrangler's CORS format is different ([CORS guide](https://developers.cloudflare.com/r2/buckets/cors/))
5. With Felix's explicit publish approval and authenticated CLI, create the chosen project and run `npx wrangler pages deploy runs/twin-static-cloudflare/pages --project-name CHOSEN_PROJECT`. Use Wrangler, not dashboard drag-and-drop, for this file count. No command in `make twin-static` authenticates, uploads or publishes
6. Check the actual public root and pitch URL with the browser checker below, inspect the worst cases, then Felix adds the live URL and optional release ZIP URL to README/hand-in. No live URL is asserted before that check

### Repeat the browser evidence

With the separate debugging Chrome already listening on port 9333, serve the built folder and run:

```bash
node twin/static/check.mjs http://127.0.0.1:8000/ runs/static-browser
```

Set `STATIC_OFFLINE=1` before the command to block external requests; the default static edition is checked this way. Append `4` after the output directory for a complete 4× path run (the authored-speed check uses the default `1`).

It owns and closes a background tab, disables HTTP cache per navigation, measures encoded transfer chunks with Chrome's network protocol (including in-flight bodies and reconciled completed-response overhead), opens all eight pages, checks seven hazard rasters, worst river/coast steps and complete wave playback, loads both city streams, and runs the pitch at its authored speed to its final 500-year case. Pass a sub-path URL to check deployment prefixes. It writes screenshots and `report.json` locally; [tracked browser receipts](../docs/twin-static-browser.json) record the measured build and limits of the check. Reported loopback timings are not a promise for remote hosting or slower hardware

### Measured cold local loads

6 December, Chrome 158.0.8127.108, 1440 × 900, HTTP cache disabled, external requests blocked, unthrottled loopback. Two background validation tabs shared the Mac; these are observed startup times, not a remote-host or foreground-performance promise

| Page | Usable / first frame (s) | Encoded bytes received by then |
|---|---:|---:|
| autocity.html | 0.234 | 752,649 |
| satellite.html | 0.296 | 301,094 |
| landuse.html | 0.387 | 1,422,302 |
| ml.html | 0.455 | 11,349,134 |
| waterfront-2080.html | 0.469 | 26,839,908 |
| waterfront-landmark.html | 1.156 | 1,575,344 |
| index.html · Seattle | 3.980 | 49,285,381 |
| future.html | 3.440 | 11,437,990 |

Full Proposed overview: 13.925 s / 106,929,616 bytes, then nearby detail and Today streamed successfully. Both final 4× route runs reached all 180 authored seconds and retained the 500-year river case; observed background wall times were 142.3 s and 162.8 s. The direct documented URL also started playback without a Play click. All sixteen final page checks had zero local HTTP failures and zero uncaught browser errors. The earlier authored-speed route check and all method limits are preserved in the receipt; a live spoken rehearsal remains separate

## Autocity and deep links

`make autocity`, then **http://localhost:5273/** (the Seattle map, also at `/seattle`). Choose **Improve another city** from the city menu or open `/new`. Name a city, and a background run fetches its data, improves the plan and opens the result in 3D ([tools/autocity/README.md](../tools/autocity/README.md), #i122). The explorer opens any city by link: `/explorer.html?city=<id>&style=<style>&view=plan|today`. A city the run built in 3D opens in the Seattle 2080 viewer at `/future.html?city=<id>`.

## Seattle 2080

![Seattle Center, downtown and Mount Rainier in the Compact Sponge scenario](future/preview.jpg)

Open [Seattle 2080](http://localhost:5273/future.html) after `make dev`. Switch between **Today** and **Proposed** at the same camera position. Choose **Whole city → Show population change** for cells gaining residents in amber and losing residents in blue. Click a cell for its before and after counts. **New homes** and **Wetlands** take you to example sites. The overlay shows the sign of net change, with no inferred household routes.

Open [Cascade towers](http://localhost:5273/future.html#cascade), [the planted balconies](http://localhost:5273/future.html#cascade-gardens), [the roof terrace](http://localhost:5273/future.html#cascade-roof) or [the skyline from the bay](http://localhost:5273/future.html#waterfront-towers). The two linked towers stand on downtown podiums. Most rebuilt towers at least 100 m tall use one of three related profiles. The Cascade towers view shows the count for the current plan. Narrow parcels and a sample of conventional towers retain their previous designs.

The Seattle exporter fits the shafts above existing street walls after the population and spatial calculations. The original parcel ledger remains the planning reference. The rendered volumes and gardens are illustrative and do not establish housing capacity, structural feasibility or carbon savings. The browser and film GLBs include the geometry and baked textures. The interactive viewer also shares one downtown reflection across the glass. The city audit checks placement against water, Proposed-only layers, textures and film triangle counts.

Open [Rain Grove](http://localhost:5273/future.html#rain-grove) or select **Rain Grove** in the camera bar. This switches to Proposed and frames the seven timber collectors in SoDo. Switch to Today to compare the same site. Press **H** to hide the controls for filming.

Hold **W/S** to fly forward or backward along the map and **A/D** to move sideways. Hold Cmd, Ctrl or Shift and drag to turn. **E** climbs, **Q** descends and **Shift** triples your speed. Movement slows near the ground. Release the keys or press **Esc** to stop. After using a form field, click the map to resume. The camera clears local terrain but can pass through buildings.

**Proposed rebuilds the whole inhabited city**, with seven architectural families following existing street-facing parcels. Heritage buildings stay. Greater population gains raise illustrative heights; per-cell residents, scored floors/footprint and carbon remain the plan's unchanged quantities. The [model guide](../docs/research/seattle-2080-model.md) gives the formula and measured geometry differences. **Estimated zone edges** reconstructs five hazard grids without changing submitted population or exposure. The comparison slider retains two earlier receiving-cell studies; **Waterfront** opens its camera on the current live rebuild.

### Hazard severity while flying (#i124, #i125)

The **Hazards** panel sits on the right (bottom bar **Hazards · Z**, **Z** shows and hides it; it moves left while the fly-through editor is open). Each hazard has its own switch, no dropdown, and several can run at once. A switched-on hazard shows a 0–10 slider; **[** and **]** step the hazard you touched last between its computed runs while you fly with WASD, and the slider snaps onto a run near it. Everything is drawn the same in Today and Proposed, so the same event meets both cities. The caption names the level and, only where a computed run backs it, the numbers today and in the new city, the scenario on screen in bold. Between two runs the picture blends and the numbers are the last run's below, marked *between*; below the first run there are no numbers (*drawn*). The panel says it shows our scenarios, not the score: the judges count the toolkit's fixed worst-case zones.

- **Sea level and storm tide:** 0–10 is linear from 0 to 3.517 m (sea-level rise 2100 plus the 1-in-1000-year storm tide), over the eight levels of `tools/hazards/coast_flood.py`. One plane at the level, masked per 20 m cell by the first level that floods it in the same bathtub (same sea, same connectivity), so at a computed level the drawn water is the model's; open sea and lakes fade out away from land. At +3.52 m the model joins Lake Union and Lake Washington across the Locks; the caption flags it (#i123).
- **River flood:** 0 dry, 3 the toolkit's 1-in-10-year depth map, 7 the 1-in-100, 10 the 1-in-500, blended between. The water lies on the scene's own terrain vertices at ground plus toolkit depth, in the same blue as the sea.
- **Earthquake:** the toolkit's liquefaction classes light up from very high down: 3 very high (28,804 residents today), 6 high and up, which is the toolkit's liquefaction zone (81,020 today, 654 in the new city; 56 days to inspect every building today, 0 in the new city, from the response agent's quake run), 10 moderate and up. The 475-year shaking is one value for the whole city (0.28–0.36 g on 5 km cells), so the camera shake on every change is illustrative. The classes are 1 km susceptibility cells, which is why the ground lights in squares.
- **Landslide:** 1–10 walk the 15 days of the recorded storm of 22 December 1996 to 5 January 1997 from the landslide guardian replay: each day's rain, 3- and 15-day sums, the order to the 65 slopes (rings and beams in the order's colour) and the landslides recorded that day (187 on 1 January 1997); rain falls in the view as recorded that day. The toolkit's landslide zone is tinted and its scored residents and buildings are listed while the hazard is on.

`tools/model3d/future_hazards.py` writes `seattle-hazards.json` and `.bin` (about 14 MB, fetched when a hazard is first switched on) during `make twin-data`, copying every number from `data/hazards/seattle/{coast_flood,river_flood,ground,compare}.json` and `response_agent/results/seattle/{quake,landslide_replay}.json`, `slopes.geojson` with receipts, and stopping if `compare.json` disagrees. The notch logic is `future/severity.js` (tests in `src/severity.test.js`), the 3D `future/hazards.js`. Frames are only requested while the camera shakes or rain falls, and never while the tab is hidden. With the dev server running, `node future/check-hazards.mjs http://localhost:5273/future.html [folder]` drives the switches, sliders and keys in Chrome, checks the numbers and that the picture changes, and saves screenshots; it closes its browser when interrupted. Grid loss follows in #i143, wildfire and cloudburst in #i126.

**Lakeside** frames the east-side receiving blocks and restored channels. **Ring City** adds the optional transport and public buildings from the [Ring City study](../docs/research/ring-city.md). It starts from the same 22 stop locations, fits Sky Rail platforms and additional transfer stations, and compares nearby population using the displayed entrances. Open `future.html#sky-rail` for a train or `future.html#ring-city` for the proposed underground connections. Switching to Today hides this proposal layer.

### Navigate the 3D map

The bottom bar keeps **Whole city** and the north compass in reach. Open **Views** for the other saved cameras or **Map controls** for gestures, keys and scrolling preferences. Escape or a click outside closes either panel.

Drag to move the ground under the pointer. Near the horizon the map gradually switches to a bounded pan so a small drag cannot send the camera across the city. Hold **Cmd**, **Ctrl** or **Shift** while dragging to turn and tilt about the picked point. Right-drag also works. Click a cell to inspect it. The arrow keys pan, and the compass turns the current view north. Camera buttons and planning sites still jump to their saved views.

Use the mouse wheel, pinch or double-click to zoom at the pointer. Slide two fingers on a trackpad to pan. Browsers can send identical wheel events for a smooth mouse and a trackpad. Under **Map controls**, select **Trackpad** or **Mouse** if automatic detection guesses wrong. Ctrl or Cmd with scroll zooms in either mode. Browser or OS gestures intercepted before the page receives them cannot be handled here. Touchscreens support one-finger pan and two-finger pinch and turn.

Run `node future/check-navigation.mjs http://localhost:5273/future.html` from `twin/` with Playwright Firefox installed. Append `chrome` for Chrome. The check measures projected site positions through real browser drags and wheel events and simulates the Ctrl+wheel event used for trackpad pinch. Physical device behaviour can vary.

### Proposed building heights

The [height rules and camera comparisons](../docs/research/seattle-2080-model.md#building-proportions) show how usable floor width, setbacks and slope limit each building. The generator lowers 57,487 buildings and adds one or two floors on 13,120 wider inland sites. It replaces 2.91 million m² of estimated capacity with 3.15 million m² of gross floor area. The viewer reports this citywide balance. Population counts remain on the waterfront grid. The optional Ring City network refits to the buildings and connects all 26 stations, with 18 elevated platforms. Rebuild with `make twin-data` and verify the exported roofs and transfers with `uv run python tools/model3d/check_future.py`.

### Proposed building footprints

These figures describe the parcel revision at `77543daf`, before the height adjustments.

The [parcel repairs and checks](../docs/research/seattle-2080-model.md#building-overlap-repairs) resolve all 534 intersecting pairs from the waterfront revision. That export has 172,048 rebuilt masses. The 368 extra storeys for these repairs are tracked separately from the waterfront additions. The viewer keeps the original scored allocation and the waterfront population grid. The refitted network has 26 stations, including 19 elevated platforms. The regenerated waterfront has 14,545 trees and 190.86 km of shared paths.

### Proposed shoreline and housing balance

The gallery and figures in this section describe the shoreline revision at `6f700dcd`, before the parcel repairs above.

Open the [shoreline comparison](../docs/research/seattle-shoreline/index.html) locally to switch between the existing city, the proposal at `bb112a98` and the revised waterfront. The gallery includes 23 matching cameras and uses the same aerial imagery throughout. The revised views also include the Cascade architecture from `ea8c250d`. Each view links to the same camera on the local twin's default port.

The Seattle exporter uses the [City of Seattle Shoreline survey](https://services.arcgis.com/ZOyb2t4B0UYuYNYH/ArcGIS/rest/services/Shoreline/FeatureServer) for the Sound, Duwamish, Ship Canal and major lakes. The checked-in polygons in `data/model3d/seattle-coast.json` use local UTM metres. The file records the city credit, query, origin and input digest. To refresh it, download that query and pass the response path to `uv run python tools/model3d/prepare_coast.py`. Check the open ends on the far eastern shore if the survey changes. Those closures are context outside Seattle. Lake elevations remain illustrative scene levels.

`future_coast.py` cuts the proposed terrain at the vector edge, closes exposed banks and uses one continuous Sound surface. Natural edges are rounded at a six-metre scale. The port, downtown quays and engineered canal retain survey corners. Surveyed islands survive. The original terrain, water, buildings, streets and canopy remain available in Today. Their division between shared meshes and the Today delta changes, so rebuild and distribute both files together.

The final placement check applies to every replacement, infill and fallback footprint. The minimum reserve is 35 m downtown, 55 m on ordinary shores and 80 m in selected estuary, lake and habitat areas. Dry historic fabric and working port structures can remain. The source footprints lack use labels. Within mapped working yards, dry buildings of at least 180 m² and at most 23 m high are treated as likely sheds. The separate harbour layer supplies terminals, piers and maritime equipment. These are design assumptions and require local verification.

The green corridor includes a 5.6 m shared walking and cycling path, tree groups, low floodable shelves and shallow seasonal depressions. The route bends around working yards and smaller obstacles. Rail lines, buildings and wetlands can interrupt individual sections. The exporter links isolated sections to fitted streets with clear, dry connections of up to 100 m. It drops sections where no connection fits. Reported kilometres include these links. Gross corridor area includes crossings and retained uses. Public access is a design intention. The swale estimate counts terrain samples with more than a quarter of the design depression weight. Neither flood storage nor legal access has been certified.

The exporter allocates a cell's planned residents to its original proposed masses in proportion to volume. For existing buildings retained by the source plan, volume is estimated from footprint area and height. It transfers the displaced share, accounting to 0.001 resident, to extra storeys on occupied inland buildings. Receiving cells must have eligible land outside protected grassland and zero mapped share in all five hazard zones. Buildings are screened at least 350 m inland by centre, with rail proximity preferred, a maximum of eight model levels after extension and up to two additional floors. The calculation uses 80% residential floor area and the plan's 62.4 m² per person. A shortfall stops the build.

The 6 December local export covers 220.26 km of mapped edges in the terrain frame, including lake, river and neighbouring context shores. It reserves 1,129.43 ha gross, adds 190.86 km of shared path sections (including five street connections totalling 165 m) and 14,544 waterfront trees, and grades an estimated 31.65 ha of seasonal depressions. The network retires 130.09 km more road and path links than the street network at `bb112a98`. The graph check reports zero new dead ends.

The gate excludes 2,583 proposed masses, including 50 infill candidates. It retains 110 likely working sheds as original structures. The proposal has 172,329 generated masses. The model transfers capacity for 5,555.884 residents from 280 cells to 573 inland cells. One added level on each of 1,966 buildings supplies 434,258.85 m² gross. The city total remains about 709,946 people. Fractional counts are model allocations. Recompute these figures from the export when inputs change.

The optional Ring City layer fits its approaches to the revised terrain. This export connects 26 stations, including 18 elevated platforms. All 22 named planning stations remain in the network. Both proposals have four additional stops. Their locations can shift as the route fits the new geometry. The earlier proposal has 19 elevated platforms. Where the original sampling would lose a terminal platform, the fitter checks intermediate locations and keeps a longer service only if it also serves every previously fitted named stop. Its straight-line station reach uses the revised resident allocation. Run `uv run python tools/model3d/check_ring.py` for passenger connections and train clearances and `uv run python tools/model3d/check_spatial.py` for path access and projected conflicts. The latter also checks inherited parcels and connectivity across the rendered street network.

The viewer and change overlay use `coastResidents`. The original `after` field and competition scores refer to Compact Sponge before waterfront transfers. Simulations can refer to earlier allocations. Station and shelter reach in the viewer uses the revised allocation. The two relocation counts can overlap. Do not add them. The export records the transfer by cell in `summary.coast`, the sources removed or retained and the extra storeys by building in `architecture`. The survey digest contributes to the physical model ID.

Rebuild with `uv run python tools/model3d/future.py --input runs/model3d/seattle-2080/input` and `npm --prefix twin run future:compress`. Omit the input option to prepare a fresh city. Regenerate inputs prepared before the Compact Sponge revision in `bb112a98`. Run `uv run python tools/model3d/check_future.py` to check footprints, housing and exported roofs. Compare the two full export directories with `uv run python tools/model3d/compare_existing.py BEFORE AFTER` to verify the oriented triangle positions and vertex colours in Today, independent of tile order. Run `uv run python tools/model3d/check_coast.py` to intersect exported terrain faces with water at 1 cm tolerance and check waterfront wall bases against terrain and foundation geometry at 5 cm tolerance. The camera review below covers both sides of the city. The Elliott Trail view checks the removal of the old straight embankment. Smith Cove and Bell Harbor have pile-supported approaches to the new shore path. Recheck their landing elevations whenever the survey or terrain changes.

All 172,329 generated footprints cleared the reserve. The exported roof projection differed from the reconstructed footprint union by 878 m² across 19.55 million m² (0.0045%, within the 0.01% check tolerance). In the local export, all 4,869,978 ground triangles cleared the basin interiors. Of 158,884 sampled perimeter points on 7,178 waterfront buildings, 838 needed foundation support. None had an unsupported gap over 5 cm. This check covers ordinary retained and generated building walls. The separately authored pier, equipment and vessel meshes need visual review. With the same optional aerial imagery as the reference export at `bb112a98`, all 15,348,860 Existing triangles matched in position, orientation and vertex colour across 17 layers. All 6,470 mapped grassland cells have zero overlap with rebuilt footprints. All 766 infill footprints connect to walks. The subsequent parcel repairs resolve the 17,083 m² of projected overlap between rebuilt and retained buildings.

### Elliott Bay waterfront

Open the [central piers](http://localhost:5273/future.html#camera=-525,-440,273,25,-63,14), [Terminal 18](http://localhost:5273/future.html#camera=-86,-2745,123,-295,-2920,24), [Smith Cove](http://localhost:5273/future.html#camera=-3980,1520,335,-3720,2410,7) or [Duwamish crossings](http://localhost:5273/future.html#camera=230,-4900,480,-565,-3610,10). Switch between Today and Proposed at the same camera. Today shows the large marina, Pier 91 berth and upland Ocean Pavilion. Proposed keeps the restored shoreline visible with smaller floating and elevated landings. The Great Wheel replaces the survey block visually. Its source record stays in the parcel ledger.

The layout follows the project's 2023 USDA NAIP aerials and 2025 Copernicus Sentinel regional image, checked against the [Northwest Seaport Alliance terminal maps](https://www.nwseaportalliance.com/cargo-operations/cameras-truck-turn-times/terminal-reference-maps), [Waterfront Park](https://waterfrontparkseattle.org/the-park/), [Colman Dock](https://wsdot.wa.gov/construction-planning/search-projects/ferries-seattle-multimodal-terminal-colman-dock-project) and [Pier 91](https://www.portseattle.org/places/smith-cove-cruise-terminal-pier-91). The October 2023 aerial predates several park openings. Buildings, bridge approaches, ship traffic, crane positions and planting are illustrative. The occupied Terminal 5 quay follows the wider apron in the terrain model. Water shading uses the existing depth colours and sky environment. Wakes are static. These details carry no capacity, navigation or flood assumptions.

Run `make twin-install` before invoking the Seattle Python exporter directly. It uses Node and Three from the twin to bake the same metre-based geometry into the shared, Today and Proposed GLB layers. Film inherits the baked geometry. Streaming skips those baked meshes and reconstructs them as spatial batches with distance limits. Contact decals and the water shader are browser finishes. Older browser packages get the same details and a local display correction for the former wheel mesh. Rebuild to update downloads.

Run `uv run python tools/model3d/check_future.py` on the export. From the twin directory, `HARBOUR_FLIGHT=1 node future/harbour-review.mjs http://localhost:5273 ../runs/harbour` captures 23 fixed cameras in each scenario, waits for both streams and records draw counts and keyboard flight timings. Run against both revisions in separate output directories for matched comparisons.

### Seattle summer rendering

The Seattle viewer applies metre-scaled roof finishes and street textures to the existing meshes in both scenarios. Nearby 160 m blocks add instanced parapets, mechanical equipment, skylights, solar panels, terrace planting, façade trim, balconies, pavement, parking and trees. Placement is illustrative. The original plan, picking geometry, height data and downloadable GLBs stay unchanged. The portable HTML includes the renderer. External Google imagery keeps its own appearance.

The viewer derives roof boundaries from connected cap triangles and checks equipment clearance against edges, holes and existing features. Ground samples guide entrances and parking. These checks cannot establish actual parcel use or guarantee clearance from every object. Contact shading approximates local occlusion. The small details load within about 860 m and leave memory as the camera moves away.

From the twin directory, run `npm test` and `npm run build`. With the local viewer running and Chrome installed, run `node future/check-summer.mjs http://127.0.0.1:5273 ../runs/summer stream` for matched views and a short flight timing sample in both scenarios. Omit the last argument to exercise the full model. The test substitutes camera presets only.

### Surface detail and aerial imagery

The model embeds physically based facade, roof, street, water and solar materials. Smaller four-sided buildings can receive hipped roofs within their recorded height. The canopy uses intersecting foliage silhouettes for both oblique and overhead views.

For real ground and retained roof colour, run `uv run python tools/model3d/fetch_imagery.py --input runs/model3d/seattle-2080/input --layers city,centre` after preparing the model, then rebuild with `uv run python tools/model3d/future.py --input runs/model3d/seattle-2080/input`. The exporter embeds the 2023 USDA NAIP photographs with their geographic registration. The proposed landscape uses its own materials. Omit `--layers city,centre` and rerun full preparation to include the infrared shoreline refinement. The regional terrain always includes modified Copernicus Sentinel data (2025). Toggle **Aerial and satellite imagery** for a neutral comparison.

The HTTP viewer also offers **Google Maps imagery**. Enter a browser-restricted Map Tiles API key in that panel, or configure `VITE_GOOGLE_MAP_TILES_KEY` in a local Vite environment file. Streaming begins when you select **Show Google imagery**. In Proposed mode the project draws its design in changed cells and streams present-day context around them. The live layer displays Google's per-view attribution. A local tangent-plane and geoid-height approximation aligns the imagery to the project. The offline viewer and GLB carry the project's own surfaces and public aerial imagery. [Google Photorealistic 3D Tiles](https://developers.google.com/maps/documentation/tile/3d-tiles)

### How the model follows the project

* The [main Seattle model](../docs/model3d.md) supplies the projected terrain, shoreline, mountains, buildings, street and rail geometry, tree positions and building removal mask. The default build runs its preparation script in a separate directory. To reuse an existing full Compact Sponge preparation, including its optional refined shoreline, run `uv run python tools/model3d/future.py --input runs/model3d/seattle/input` from the repo root
* The [whole-city shapes](../data/shapes/seattle-compact_sponge.geojson) supply planned population, total building footprint and storeys. The baseline covers every solver cell, including places absent from the final shapes. The [style layer](../data/styles/seattle-compact_sponge.geojson) supplies the actual intervention, including marsh, canal, pond, orchard and forest treatments. The [scorecard](../data/styles/seattle.json) supplies unrounded city totals
* The build checks population conservation, net arrivals, historic district holds, the main scene's replacement mask, the physical floor area ledger and street access. A digest connects all three GLBs to the same plan as the inspection table
* In the adopted zero-zone, built-up-only Compact Sponge scenario, 240,211.6 residents move. The 2,859 receiving cells house 320,044.3 people including those already there; receiving ground is 1,011.8 ha and the solver floor limit is eight ([`data/relocation-proof/summary.json`](../data/relocation-proof/summary.json), `distance` and `receiving_land`). Its raw-grid totals differ slightly from rounded presentation shapes. All 11,259 restoration cells have zero residents after the plan (same file, `freed_land`); retained historic buildings still count. The older 6430d4d3 model snapshot in the placement guide is historical; rebuild current browser assets before presenting
* Open **Planning sites** to explore shelter, stop, grid, slope, dock and Flair references. **Rain court** shows an optional architectural study near F03. The current shelter S01 is 135 m away. See the [model and placement guide](../docs/research/seattle-2080-model.md) for the shared data contract, checks and film workflow
* The solver specifies cells, not demolition orders or lots. As in the main scene, a footprint is replaced when its centre falls in a redesigned cell. This can remove existing high-rises. The generator reserves transport, retained structures and water before fitting housing. It preserves total planned residential floor area across receiving cells. Individual layouts, heights, planting, crossings and water features are illustrative. The solver still evaluates its original cells. See the placement guide for review flags and limitations
* The viewer uses vertex colours, a sample of the existing trees, hand-modelled Space Needle and Great Wheel silhouettes and the main model’s terrain with regional satellite colour and optional aerial photography. Coordinates share its local UTM 10N origin. Blender uses east, north, up and glTF uses east, up, south

### Build and inspect

`make twin-data` generates the proposal GLB, the additional present-day geometry and the cell table. For just these files run `npm run future` in `twin/`. Browser packaging writes `seattle-browser.json` and `seattle-today-stream.json`: a regional backdrop, spatial tiles with overview and nearby detail, shared WebP textures and a compressed inspection table. The first frame opens the local skyline tile; remaining neighbourhoods arrive from the camera outward. Nearby detail loads after navigation settles and keeps at most twelve distant detail tiles resident, plus any needed by the current view. Today has its own tiles, loaded on first switch. **Browser GLB** downloads the complete portable browser model.

The browser packer (`future/browser-pack.mjs`, called by `future/compress.mjs`) uses meshopt geometry compression and 16-bit positions/UVs. Overview meshes simplify distant surfaces and omit decorative reveals, screens, frames and solar equipment; nearby tiles preserve their source layers and repeating facade textures. Browser textures are shared 512px WebP maps (2048px regional imagery). The film GLB, Blender scene, full source geometry and their names/groups stay unchanged. Browser build output excludes full raw/film GLBs and obsolete tile packages; local export files remain available in `public/data/seattle/`.

To repeat browser measurements against Felix's DevTools Chrome on port 9333, run `node future/benchmark-browser.mjs http://localhost:5378/future.html ../runs/browser-after.json 50` from `twin/`. The script creates and closes its own background tab, disables HTTP cache, uses a 50 Mbps / 20 ms profile when the last argument is supplied, measures actual transferred bytes at first frame and complete overview coverage, then nearby detail and a six-second orbit. Omit `50` for local loopback. Add `?full=1` to the URL for the monolithic control. The export audit table is omitted only from the compressed browser metadata; every inspection cell and scored summary stays intact. The full audit remains in `seattle-plan.json`.

`make future-export` writes an editable Blender file, the proposal GLB, a cell table and a self-contained offline HTML viewer under `runs/seattle-2080/`. In Blender leave **Shared** visible and switch both viewport and render visibility between **Today** and **Proposed**. The cell table is also embedded in the Text Editor. The original main scene remains separate.

For a local demo run `make twin-build` then `npm run preview` in `twin/`. With Playwright Firefox installed, run `node future/check-load.mjs http://localhost:5273` from `twin/` to check the still-image fallback, retry, scenario switch, population overlay and reload.

## Visual review of the satellite model

The related **Functional categories** link opens `/landuse.html`: the validation-selected ConvNeXt-Tiny experiment's 568 fresh held-out fMoW crop predictions (#i55), with a selector for the initial 300-image ResNet-18 experiment (#i50). It shows real high-resolution images, human-reviewed source categories and annotation boxes, predictions, model scores and errors. Filters support reference category, predicted category, match/error and the optional validation-derived reporting cutoff. Every prediction remains visible by default. The new result includes the original checkpoint scored on the same fresh sites; the two menu entries use different test cohorts. This is not the Sentinel-2 map model; class definitions and measured limitations are in `bonus_model/landuse/README.md`. `tools/build_landuse_review.py` verifies frozen selection/dataset/checkpoint hashes and complete test membership, then rebuilds assets during `make twin-data`.

**Disaster ML** opens `/ml.html` (#i61, #i75). Water/load/solar show interactive measured and predicted lines with an aligned **prediction-minus-measurement error plot**. Controls select initial versus fresh **January–October 2026** cohort, target, **1/6/24 h** horizon, UTC start date and 2/7/30-day/full-period span. Toggle individual models, step earlier/later or jump to the peak measured week; pointer/keyboard inspection gives exact forecast origin, target, measurement, prediction and error. Lines use saved held-out rows without smoothing and leave long missing-data gaps open. Full-cohort MAE is labelled separately from the visible window; cohorts stay separate.

The new time-series comparison includes four full 119.5M Chronos-2 fine-tunes and fixed pretrained comparators: the **1.5B Chronos-3 model is zero-shot, not trained here**. Fine-tuned Chronos-2 water MAE is **1.881/2.866/4.496 cm** versus refit LightGBM **2.040/3.965/4.746** at 1/6/24 h on 2,424 identical fresh origins. Energy remains BPA-regional, not Seattle City Light. [Time-series protocol and every comparison](../hazard_ml/timeseries_scale/README.md).

Image experiment selectors retain all original **15** radar triplets and **1,074** damage pairs, adding all **233** fresh STURM radar comparisons and **4,145** fresh xBD before/after regions, with reference/error filters and pagination. The larger radar model loses (.2723 water IoU versus the original .5199); keep the original prototype. Swin damage macro F1 improves to .3258 versus old post-only .2712, but any-damage precision is only .2155; the selected checkpoint is **head-only warmup**, and images come from new tiles of previously studied event families. [Radar details](../hazard_ml/flood_scale/README.md), [damage details](../hazard_ml/damage_scale/README.md). These external benchmarks establish no Seattle image-model transfer. All **485** heat-map test centroids and the original negative heat result remain visible with reference/prediction/error colouring.

`tools/build_hazard_ml_review.py` verifies full test membership and copies saved review assets during `make twin-data`; curve rendering is in `src/forecast-plots.js`. [The suite README](../hazard_ml/README.md) retains original evidence, source/QC/licence limitations, frozen selections, checkpoints and provisional metering. Forecasts are retrospective experiments, not operational flood warnings or structural-safety assessments.

**Extreme water** in `/ml.html` (#i108) compares real gauge-threshold warning decisions. Select the **historical 2022–2024 replay** (local training 2016–2019, selection 2020, margin calibration 2021) or separately labelled **post-hoc 2026 forecasts**, then threshold, 1/6/24 h horizon, median/development-upper policy and event. Figures show observed water, saved forecasts, threshold and warning timing; click for full size, or choose **Observed peak / Whole episode** (long episodes have a peak-focus figure). There are **36 event/horizon plot entries**, with all **207** model/horizon/threshold/policy reports retained. The optional data file is `/hazard-ml/extreme-water/data.json`; its absence leaves the other five tabs usable.

Tables distinguish exact-target pairs, event detection, advance warning, false episodes, false-positive target pairs and warning-hours; readiness uses assumed 1/3/6/12/24-hour preparation durations. Event counts stay **n/N**, and missing sampled exceedances remain **not evaluable**. Historical data have **26,208 origins per horizon**, nine complete covered minor episodes, two moderate, no NOS-major episodes. At six hours the calibrated models advance-warn **5/9 Chronos-2 versus 8/9 LightGBM**, with 10 versus 19 false-positive target pairs. At 24 hours both medians advance-warn **0/9**; the record-hour forecasts underestimate the observed 2.570 m target by about **57 / 51 cm**. The one-hour 2026 target grid misses all above-threshold hours despite a real hourly reference episode. Rolling-window maxima and forecasts for the exact observed peak hour are separate columns; gaps and nearest tied-peak timing remain explicit. [Full experiment and caveats](../hazard_ml/extreme_water/README.md).

These are current NOS thresholds applied retrospectively, not historical issued NWS warnings or a live inference service. NWS levels differ, hourly data miss six-minute peaks, foundation-pretraining overlap is unknown and no flooded-area, evacuated-resident or avoided-damage claim follows from the preparation proxy. The response-agent integration is unchanged.

Open **http://localhost:5273/satellite.html**, or choose **Satellite model** in the explorer header (#i43). All 8 model cities and 3 scene years are available as aligned real RGB imagery, original held-out U-Net output and ESA WorldCover 2021 reference. Zoom and scrolling are linked across the three panels; a reveal slider overlays prediction on the actual image. Known failure presets and 10 hazard-zone finds per city make errors and selected examples inspectable. Finds always state their own scene date, which can differ from the selected year. The reference is model-derived and the reported accuracy is agreement with it, not independent ground truth.

`make twin-data` rebuilds these local assets with `tools/build_satellite_review.py` into git-ignored `twin/public/satellite/`. No network or new model training is required. The generator checks geographic alignment, prediction coverage and the scored-cell count before exporting. The original model results and clips remain the source of truth. `npm run build` includes both HTML entry points.

## What the toolkit gives us

Data through 8 MCP tools, no ready 3D model ([research/pangeai-mcp.md](../docs/research/pangeai-mcp.md)). The app shows the four kinds:

| From | What | In the app |
|---|---|---|
| `check_city`, `find_place` | Residents, boundary area, residents and built surface in each hazard zone, which hazards pass the lock, green land, carbon | Comparison table, the city panel on the right |
| `export_features` | Building footprints as GeoJSON, with `height_m` and `num_floors` where they exist | Buildings in 3D |
| `export_features` | Roads, railways, waterways, protected areas, substations, power lines (voltage), power plants (capacity, fuel) as GeoJSON | The "Infrastructure" switches |
| `find_scenes` | A link to the least cloudy Sentinel-2 true-colour scene at a point, 10 m | The "Satellite" switch |
| `export_grid` | Rasters as GeoTIFF at 100 m: hazards, residents, built surface, sun, wind, land | The layer list on the left |

## What it shows

- **Compare cities:** one column per city. Residents, boundary, hazards passing the lock, residents in each worst-case zone with a bar for the share of the city, the server's "not modelled" notes, how many buildings carry a height, whole-city buildings where exported, the count of every infrastructure kind with its receipt, the date of the satellite scene, which raster bands hold no data
- **A city:** the map with one raster layer at a time and the buildings in 3D
  - Layers: the six worst cases of the brief (river flood, storm tide and sea level, quake shaking, liquefaction, landslide, heat), wildfire, residents, built surface, solar yield and sunshine, wind speed and power, cooling degree days, elevation, slope, tree height, greenness, plant carbon
  - Per layer up to three views: the value, the classes (liquefaction, landslide, wildfire) and "in the zone", the band the server counts with
  - Buildings coloured by where their height comes from, by height, or by the active layer under them
  - **Infrastructure**, one switch per kind, all inside the `find_place` boundary: protected areas, waterways, roads (width by class), railways (tunnels paler), power lines (colour and width by voltage class), substations, power plants (circle area follows the MW). A city opens with the power grid and the railways on
  - **Satellite:** the Sentinel-2 scene as a picture under the layers, with its date
  - **Design, a city style (#i56):** the city under one of the styles of `tools/designer.py` (`data/styles/<city>-<style>.geojson`; Kōchi and Seattle, four styles each). New-homes cells of 100 m stand as blocks at their `height_m`, orange to red by storeys; emptied cells lie flat, blue wetland, light green park, dark green forest. A click on a cell shows its residents, storeys or freed built surface; the right panel shows the style's residents per hazard zone against today, copied from `data/styles/<city>.json`. With the river flood layer on, the water lies over the wetland cells. Off by default: which style the twin shows is the team's choice. Our own design model, marked as such; today's buildings stay drawn under it
  - **Before and after, and the fly-through (#i97):** with a style chosen, two buttons (and the key B) switch between *today* (the city as it is) and *plan* (the style, without the buildings it replaces). `make twin-data` writes `s_<style>` on every building whose centre lies in a cell the style changes (1 emptied, 2 new homes); the plan view filters on it, in the tiles and in the GeoJSON sets, and the panel says how many buildings that takes away (our count, in `replaced_by_style` of `cities.json`). No style is on by default: which one the twin opens with is the team's decision. The **Fly-through** button plays the city's recorded camera path (`twin/shots/<city>-path.json`, Seattle: 3 minutes, 11 stops) in real time: downtown, the river flood in the Duwamish valley, the same valley in the plan, new homes, the evacuation, the grid loss today and with microgrids. Its cues switch the simulations and the plan view; a second press, a drag or the wheel stops it. The plan stops show a design only when a style is chosen. `make film` renders the same file ("Render a film clip")
  - **The shown style:** a city whose recorded path names a style (`show.style` in `twin/shots/<city>-path.json`; Seattle: compact sponge, decision of 5 December in `docs/decisions.md`) opens with that style chosen, and the Fly-through and `make film ... --path` show it at the plan stops. *today's city, no design* in the Design list switches it off; `--style <id>` renders another.
  - **Quake and siting (#i101):** two more entries of the Simulations list. *Quake* (`response_agent/results/<city>/quake.json`, #i81): six steps, three quake types in a typical and a best case; the panel gives the warning and the usable seconds, which automated actions finish, the train speed when the shaking starts, the inspection queue today against the plan, and the barge docks, which are drawn on the map. *Shelters and rail stops* (`data/siting/<city>.json`, #i17, #i102): every site as a point, shelters added for residents who stay in a zone in their own colour, the coverage numbers in the panel. Steps, not a time slider; nothing is computed in the twin.
  - **River flood arriving (#i111):** the entry *River flood arriving, frame by frame* of the Simulations list, for a city with `data/hazards/<city>/flood_wave.json` (Seattle: the Duwamish valley). 61 pictures on the slider with play; the line under it counts the residents in water today and in the new city for the frame, and the today/plan switch of the design shows what the same water meets. The panel says it on every frame: our own illustration of the arrival, the last frame is the toolkit's 1-in-100-year map, the timing is assumed. All pictures are fetched once when the entry is chosen
  - **Physical landslide runout (#i137):** *Landslide runout on real terrain* plays the selected central run from `data/hazards/<city>/landslide_runout.json`, copied by `make twin-data` as `sims.runout`. Slider/play show thickness overlays, model seconds, maximum thickness/speed and residents/buildings reached today versus the loaded plan. Retained-building counts are equivalents from kept shares. These model footprints do not replace scored susceptibility-zone counts or establish safety. Release/friction assumptions and conservation/sensitivity checks remain in the manifest and [hazard methods](../tools/hazards/README.md). The 2080 path editor offers the independent simulation `runout`; `landslide` remains the susceptibility source map. The overlay is draped to analytical-cell terrain height, rather than a moving 3D soil mesh; the state stack supplies the film's height fields
  - **Landslide guardian (#i100):** the sixth entry of the Simulations list, for a city with `response_agent/results/<city>/landslide_replay.json` (Seattle, #i80): the rain of 22 December 1996 to 5 January 1997 day by day on a slider with play. The 68 inhabited slopes are circles (area follows the residents) in the colour of the day's order: none, advisory, watch, evacuate. The panel gives the day's rain, the 3-day and 15-day sums, the margin over the threshold, the proposed order with slopes and residents, and the landslides recorded that day (187 on 1 January 1997). The rule reads city-wide rain, so all slopes change on the same day. Our model; a replay, not a forecast. It is a cue in Seattle's camera path and a shot of its own: `make render SHOT=shots/guardian-seattle.json` (test render 5 December: 70 frames, 0 incomplete, 0.72 s per second of film)
  - **Simulations, our hazard runs (#i94):** the outputs of `tools/hazards/` for Seattle (`data/hazards/seattle/`), one at a time from a list. River flood: the toolkit's depth maps for 1 in 10, 100 and 500 years as steps (11,872 residents in water at the last). Sea rising: eight still-water levels up to 3.52 m, our bathtub model. Cloudburst: where 22.6 mm in one hour collects, one box of the city. Grid loss: every 100 m cell violet (dark), orange (critical supply only) or pale yellow (power on) for eight cases, today against the design with seven microgrids (worst double loss: 188,778 dark today, 0 with microgrids, 188,778 on critical supply). Evacuation: 1,974 cars as moving trails to 3 or 8 shelters, with play and a time slider. The right panel shows the run's numbers, copied from its JSON with its receipt record; nothing is computed in the app. Marked as our model, or as toolkit maps in our order for the river steps. The count of cars at the end of their path comes from paths with a point every 20 s and runs slightly ahead of the run's own arrival curve
  - **Power, rooftop solar and substations (#i46):** the energy sizing of `tools/energy.py` for Kōchi, San Francisco and Seattle. Rooftop solar per 100 m cell in yellow (built surface times usable roof share times kWp per m², full colour at the 99th percentile), the substations as points, red where their cell touches the river or coastal flood zone (Seattle 4 of 30), solar fields where the sizing found any (Seattle none). A click on a substation shows the flag; the right panel lists rooftop MWp, yield, cooling demand, battery size and power, each with its receipt key `<city>.energy.*`. `make twin-data` recomputes the per-cell values and stops if their sum or the flooded count differs from `data/energy/<city>.json`. The battery has a size but no site. Our model on toolkit grids, marked as such
  - **What our model sees:** the land class our own model (`bonus_model/`, #i19) reads from the Sentinel-2 scene, per 10 m cell: green, built, bare, water. Three scene years per city (2018, 2021, 2025) to switch between. Marked as our model's output, not PangeAI data; the map flies to the tile, which is about 8 by 10 km and not the whole city. Seattle is the exception (#i73): the model ran over 9 tiles that cover the city box, the app opens on the 2021 scene (the 2025 scene calls 39% of the water green, model card), and the 69 screened finds lie on top as black squares; a click on one shows its satellite chip, class, confidence, hazard zones and the three receipts
  - **Which buildings:** a city opens on the whole city, as vector tiles where they are baked (see "Whole city as tiles"), else as GeoJSON; the 2 km sample stays in the list
  - **Response agent replay** (San Francisco and Kōchi today, any city with an exported replay): one storm hour by hour on a time slider, see "Replay of the response agent"
  - Hover: the value of the active layer. Click a building or an infrastructure feature: its fields. Click anywhere: the value of every layer in that cell
  - Right panel: the `check_city` numbers per hazard with their receipt (`call_id`, click to copy), the height coverage of the buildings on the map, a table of the infrastructure (count, length, voltage coverage, capacity, receipts), the satellite scene, and statistics and a histogram of the active band

## Replay of the response agent

The switch "Replay a storm, hour by hour" in the left panel plays what `response_agent/` computed (#i25, #i38): a real storm of the years the forecast never saw, with its surge raised to the city's worst-case level, and the orders one rule gave from the forecast of each hour. It is a replay for decision support, not a live forecast; the bar says so, with the date of the storm and the gauge. The examples are San Francisco and the Kōchi centre box; no city is decided, and a city gets the switch as soon as its replay is exported.

**On the map**

| What | How it is drawn |
|---|---|
| Water | blue where a cell's flood level is at or under the water level of the hour, denser where deeper. Our bathtub model on the toolkit's elevation: the water goes in and out with the tide |
| Evacuation zones | bands of the flood level, half a metre each. Faint while standing by, amber from the hour the zone is ordered out, green after the all clear |
| Shelters | a green circle from the hour the zone they serve is ordered; area follows the capacity, a red ring means more residents assigned than it holds |
| Substations | yellow while on, dark with an orange ring from the hour they are switched off, blue once the water is there |
| Road groups | red from the hour they are ordered closed |

Click a shelter or a substation for its numbers and, once ordered, the rule that fired.

**The bar under the map:** play and pause (2.5 replay hours a second), the slider in quarter hours, the clock in UTC. The chart shows the level at the gauge up to now, the forecast and the upper forecast for the next 24 hours as they were made at that hour, what the water then did (dotted), the worst-case level, and one dot per order at the hour it was given and the level it protects against. Beside it the running totals, and the list of orders, newest first, each with its rule in numbers ("upper forecast reaches 2.34 m in 3 h; the asset floods at 2.30 m; the action needs 2.05 h plus 2 h slack"). The outcome of an order (in time, late, false alarm) appears only from the hour it can be known: when the water arrived, or at the end.

**Three kinds of numbers,** as in `response_agent/README.md`, marked on every figure of the bar: `toolkit` (elevation, residents, roads, buildings, substations, with receipts in the right panel), `forecast` (our model, with its backtest error in the right panel), `assumption` (the plan and the scenario, listed in the right panel), and `gauge` for the measured level. The outcome table in the right panel shows the 22 numbers of the replay that are in the call log (`<city>.replay.…`), each logged with source and step; `make check` verifies them like every other number.

**How it gets in**

```bash
cd response_agent
uv run python run.py <city>            # the replay itself: results/<city>/timeline.json
uv run python export_twin.py <city>    # results/<city>/twin/: replay.json, flood_level.png, roads.geojson (committed)
cd ..
uv run python tools/build_replay_data.py --log --writer <name>   # the replay's numbers into data/calls/
make twin-data                         # copies the files to twin/public/data/<city>/replay/
```

`export_twin.py` rebuilds the plan and stops when it is not the plan of `timeline.json`. `make twin-data` stops when a replay number is missing in the call log or differs from it, so the app cannot show a newer replay under an older receipt.

**In a film frame.** `?film` keeps the bar as a caption without controls. `await window.explorer.replay.show('<city>', <hour>)` puts the replay on the map at a fractional hour and resolves when the layers are set; `replay.hours('<city>')` gives the length. Checked on 5 December with the film hooks of `main.js` and one `replay.show` per frame: 60 frames at 1920x1080 of the Kōchi replay from hour 40 to 84 over the whole-city Sentinel-2 scene and 28,935 buildings, 0 of 60 incomplete, 19.7 s for load and frames (not timed apart), 8.2 MB as H.264. That was a script outside the repo; calling `replay.show` from `render.mjs` for a shot with a start and an end hour belongs to the film work (#i4).

**Measured:** setting another hour takes 2 ms in the page (Kōchi, 634 by 445 cells, Chrome on an Apple M5 Pro, one call). Files per city: `flood_level.png` 35 to 40 KB, `replay.json` 122 to 314 KB, `roads.geojson` 1.2 MB (San Francisco, 4,365 segments) and 2.3 MB (Kōchi, 10,180).

**Limits**

- One storm per city, the largest of the test years. The ten-storm comparison of forecasts is in `response_agent/results/<city>/events.json` and not in the app
- The water in Kōchi's eastern plain shows rows of dry cells: they are in the flood level computed from the toolkit's elevation (row means between 0.6 and 2.5 m in neighbouring rows), not made by the export; the cell counts of source and picture agree (43,756 against 47,109 after the stretch to Web Mercator, factor 1.077 both)
- Levels are stored in steps of 0.1 m, so the water advances contour by contour
- Residents in flooded cells is the value of the hour that has begun; between two hours the map moves, the number does not
- Hamburg and Lisbon have no replay: no `flood_coast` data for Hamburg, a gap in Lisbon's gauge (`response_agent/README.md`, Limits)
- The orders are the rules' (`rules.py`). The agent layer's choices (`agent.json`) are not on the map; it has not been run with a model (#i40)

## What is on disk today

Exports of 5 December, data version 2026-12-02b. Building counts are ours, counted in the exported file by `tools/build_twin_data.py`.

| | Hamburg | Kōchi | Lisbon | San Francisco | Seattle |
|---|---|---|---|---|---|
| Buildings, 2 km around the centre | 5,713 | 28,935 | 19,446 | 14,552 | 6,185 |
| Receipt | `8622e36f85041748` | `13f8e4242836fb3d` | `6db502ae0cd5f982` | `8d0a9c434459bdd3` | `5485e78d3dcbe0c2` |
| With `height_m` | 960 (16.8%) | 6 (0.0%) | 573 (2.9%) | 13,891 (95.5%) | 4,571 (73.9%) |
| With a height or a floor count | 3,466 (60.7%) | 69 (0.2%) | 4,930 (25.4%) | 14,074 (96.7%) | 4,656 (75.3%) |
| Raster bands at 100 m | 41 | 44 (also `water_occurrence`, the 10 and 100 year river floods, from #i23) | 41 | 41 | 41 hazard, people, sun, wind and land bands, 55 with land cover, the 10 and 100 year river floods and `water_occurrence` (`965543ae744133ee`) |
| Raster area | a box around the city | the boundary | the boundary | the boundary | the boundary |
| Hazard grid receipt | `c252bb972d12d565` | `04bdc27411b7ec2c` | `cb6729a7886f1084` | `402e63887ce85145` | `8057e9fd01d762ba` |
| Sun, wind, land grid receipt | `eddcbec2b2a72c38` | `976a2feec34e3c28` | `13b32c9946aa3def` | `bed675c8b833e697` | `9ea99f75ea2cd102` |
| Bands without any data | `flood_coast` | none | none | none | none |
| Whole-city buildings | 415,503 in 6 parts, 38% with `height_m` (#i30) | 120,451, 0% with `height_m` (#i30) | 59,135, 16% with `height_m`, `bbc9d38530bb3598` | 162,986 in 4 parts, 96% with `height_m` | 300,581 in 4 parts, 67% with `height_m` (#i58) |
| Roads | 174,594 in 6 parts, 15,207 km | 37,885, 3,687 km | 43,315, 3,382 km | 53,920, 4,565 km | 130,568, 9,811 km |
| Railways | 3,443, 1,654 km | 91, 76 km | 598, 547 km | 457, 259 km | 911, 616 km |
| Waterways | 445, 382 km | 348, 256 km | 1 | 4, 10 km | 18, 44 km |
| Protected areas | 64 | 0 | 17 | 16 | 20 |
| Substations (with a voltage) | 391 (63) | 12 (4) | 70 (40) | 86 (13) | 30 (9) |
| Power lines (with a voltage) | 615 (566), 413 km | 75 (46), 155 km | 192 (192), 156 km | 389 (187), 243 km | 264 (95), 205 km |
| Power plants | 7, 2,026 MW | 1, 30 MW | 0 | 7, 25.6 MW | 2, 19.6 MW |
| Sentinel-2 scene, receipt | 2025-03-21, `d7d12ec2d04f0a58` | 2025-03-23, `e8e496f5853b1a0e` | 2026-09-13, `7362181562204e2a` | 2025-03-24, `a45292624bd51966` | 2025-06-08, `ff825e141d2139b1` |

Infrastructure rows: features inside the `find_place` boundary, exported on 5 December, one receipt per export (in the app and in `cities.json`). Counts are ours, counted in the files; they equal the `count` each export answered with. Lengths are ours (great-circle). Hamburg's boundary is the state with Neuwerk island, so its protected areas include the Wadden Sea park. San Francisco's includes the Farallon Islands and the bay. Power plants come from the WRI database of 2021 and can be out of date; the server itself warns that 0 does not mean no plants.

Check on the data: for the three cities exported by boundary, residents times the "in the zone" band, summed over our grid, gives exactly the `check_city` count for every hazard (for example Kōchi river flood 190,122). The panel shows it as "grid recount".

## Render a film clip

For the one-minute film (#i4) the explorer can be rendered to a video file, frame by frame (#i35, a test; San Francisco is the test subject Felix named, not a city decision).

```bash
make render                                   # the test shot: 1 second of San Francisco
make render SHOT=shots/<name>.json            # another shot
cd twin && node render.mjs shots/<name>.json --seconds 5 --fps 30 --out <folder>
```

Needs Google Chrome and `ffmpeg` on the machine, and internet for the base map. The result is `runs/render/<time>-<shot>/<shot>.mp4` with its frames as PNG and a `render.json` holding the measured times. `runs/` and `*.mp4` are git-ignored, and every run writes a new folder.

**How it works.** `render.mjs` starts the app on port 5290, opens it with `?film` in the installed Chrome without a window (through `playwright-core`, no browser download), and for each frame sets the camera, waits until the base map has every tile and every layer has its data, draws, and takes a screenshot. `ffmpeg` joins the frames (H.264, `yuv420p`, `-crf 16`). A frame depends on its number only, never on the clock, so a slow machine gives the same film, only later. `?film` shows the map alone, full window, with no fades and with smoothed edges.

**A shot** is a JSON file (`twin/shots/` by hand, or written by `storyboard.mjs`): `city`, `seconds`, `fps`, `width`, `height`, `show` (the same switches as the left panel: `buildingSet`, `buildingColor`, `showScene`, `showRaster`, `layerId`, `mode`, `features`), `from` and `to` (centre, zoom, pitch, bearing; the camera moves in a straight line between them, `"ease": "inout"` starts and ends at rest) and `labels` (base-map names, off by default because they jump between frames).

**Measured** on 5 December, MacBook with an Apple M5 Pro, Chrome without a window drawing through Metal (the graphics chip, not software), test shot: 1920x1080, 30 frames per second, 1 second, whole San Francisco (162,986 buildings coloured by height) on the Sentinel-2 scene, the camera turning 6 degrees over the financial district. Two runs:

| | Run 1 | Run 2 |
|---|---|---|
| Loading the city until the first frame is complete | 1.57 s | 0.87 s |
| 30 frames, drawn and saved | 6.56 s | 6.23 s |
| of that, drawing one frame (median, worst) | 11 ms, 20 ms | 12 ms, 19 ms |
| of that, one screenshot as PNG (median) | 194 ms | 188 ms |
| Encoding with ffmpeg | 1.06 s | 1.01 s |
| Whole run, with starting the app and Chrome | 11.96 s | 9.18 s |
| **Per second of film** (frames plus encoding) | **7.6 s** | **7.2 s** |
| Clip | 4.5 MB (4,514,981 bytes), H.264, 30 frames | the same bytes |
| Frames on disk | 55 MB of PNG | |

- **Frames dropped: 0 of 30.** No frame was captured before the map had finished loading (`incomplete_frames` is empty; the script ends with an error if one is)
- **Nothing pops in:** the picture change from one frame to the next stays between 11.6 and 12.1 (mean brightness of the difference, on a scale of 0 to 255) over all 29 steps, with no jump
- **Repeatable:** all 30 frames of the second run are byte for byte the frames of the first
- So 60 seconds at 30 frames per second would take about 7.5 minutes and about 3.3 GB of PNG frames, if the cost per frame stays the same. That is a projection from one second over one district, not a measurement. The screenshot is 94% of a frame's time, not the drawing

**What the explorer-look test clip showed** (#i35), and what #i4 did about it: base-map roads lay black over the satellite picture, every tower was the same red, the satellite clip ended in a dark band, the camera made one straight move and nothing changed over time. The film look below answers each of them.

### The film: look, camera path, a hazard over time (#i4)

A city with a recorded path (`twin/shots/<city>-path.json`: camera keys with a time and a name, and cues that switch a simulation or the plan view at a time) renders it with `--path`; `--seconds` shortens it with every key and cue kept in place, `--style` names the design its plan stops show. The file is a shot, so `make render SHOT=shots/seattle-path.json` works too. Test render 5 December: 12 s at 5 frames a second, 60 frames, 0 incomplete, 1.31 s per second of film (Apple M5 Pro).

A shot with `"replay": { "from": 0, "to": 85 }` plays the response agent's storm replay between two hours, one hour value per frame, with the caption bar (#i44): `make render SHOT=shots/replay-kochi.json` and `shots/replay-san-francisco.json` (12 s each; example cities, not a city decision; Seattle has no replay exported). Test render 5 December: Kōchi at 5 frames a second, 60 frames at 1920x1080, 0 incomplete, 0.79 s per second of film (Apple M5 Pro).

```bash
make film CITY=kochi                 # any city id of cities.json; none is the default, no city is decided
make film CITY=san_francisco FILM_ARGS="--fps 60 --seconds 5 --only landslide,liquefaction"
make film CITY=seattle FILM_ARGS="--path --seconds 60 --style compact_sponge"   # the recorded path (#i97) instead of the written shots
cd twin && node storyboard.mjs --city lisbon          # writes the shots only, to look at or edit
```

`storyboard.mjs` writes the shots of one city from its grids and, with `--render`, renders them: the arrival over today's city, one shot per hazard in which the worst case comes in, and a pull-back. Output in `runs/film/<time>-<city>/`: `shots/*.json`, one folder per clip, `film.mp4` (the clips in order), `sheet.jpg` (six frames per shot, to check at a glance) and `film.json` with the measured numbers. The plan for the whole minute, what each clip is for and what is still missing: [docs/film-storyboard.md](../docs/film-storyboard.md).

- **Which hazards:** only hazards that pass the brief's lock and have a band on disk; one per family (water, ground, fire), the one with the most residents in its zone, water first. `--only a,b` overrides
- **Where the camera goes:** to the 1.1 km block where residents times the zone share is densest, computed from the `population` band and the hazard's zone band. Not hand-picked, so a new city works at once; move any key in the shot file by hand afterwards
- **The look** (`src/filmscene.js`, shots with `"look": "film"`): the Sentinel-2 scene as ground, the sea in one dark blue above it, toolkit buildings as a pale lit model, toolkit roads and railways as thin lines, the base map's own roads and names off, fog at the horizon. A shot without `"look"` is drawn as the explorer shows it
- **The text block** in the frame names the city, the hazard, its worst case, the `check_city` count of residents in the zone with its receipt, and one line saying what in the animation is ours. The count appears when the hazard has reached the worst case, not while it rises. `"hud": false` in a shot switches the block off

**A shot file** now takes, besides `from` and `to`:

| Field | What |
|---|---|
| `keys` | Camera keys (`center`, `zoom`, `pitch`, `bearing`, optional `t` in seconds). The camera flies a smooth curve through all of them (Catmull-Rom); two keys give a straight line. Bearings never turn the long way round |
| `ease` | `linear`, `inout` (starts and ends at rest) or `out`; bends time over the whole path, not its shape |
| `hazard` | `{ "layer": "flood_river" }`: the hazard the shot plays |
| `tracks` | Values over time as `[seconds, value]` pairs or one number: `hazard` (0 nothing, 1 the toolkit's worst case), `scene` (opacity of the satellite picture), `hud` (opacity of the text block) |

**How a hazard moves** (`src/hazardfilm.js`). The toolkit gives one picture per worst case, so what moves is a way of revealing it, and each way prints on screen what is ours:

| Way | Hazard | Data | Ours |
|---|---|---|---|
| `stages` | River flood | Depth grids of the 10, 100 and 500-year flood; the water stands exactly on each when the bar reaches its tick | The blend between two grids, and the timing |
| `order` | Storm tide and sea level | The zone and the elevation grid | That the zone fills from the lowest ground up |
| `classes` | Liquefaction, landslide | The zone and its classes | Nothing in time: the most severe class is shown first |
| `fade` | Wildfire, or a hazard missing the bands above | The zone | Nothing |

At `hazard` 1 the picture is the exported zone or depth grid, cell for cell (tested). Buildings take the hazard's colour by the cell under their centre. No flow, rain or wave speed is simulated; that is #i26, and #i38 replays a storm by the hour.

**Measured** on 5 December, same machine, 1920x1080, 30 frames per second, 6 seconds a shot:

| | San Francisco | Kōchi |
|---|---|---|
| Shots | `01-arrival`, `02-landslide`, `03-wildfire`, `04-scale` | `01-arrival`, `02-flood-river`, `03-liquefaction`, `04-scale` |
| Buildings on the map | 162,986 | 120,451 |
| Frames | 720 (4 x 180) | 720 (4 x 180) |
| Frames captured before the map had finished | 0 of 720 | 0 of 720 |
| Render time per second of film, by shot | 6.13, 6.74, 10.07, 7.91 s | 8.43, 9.64, 10.05, 9.61 s |
| Frames plus encoding, all four shots | 185.1 s for 24 s of film | 226.3 s for 24 s of film |
| `film.mp4`, 24 s | 163.2 MB | 165.2 MB |

Both runs were rendered twice (before and after a change to the text block and the building tint); each of the four runs had 0 incomplete frames of 720. At 60 frames per second the time doubles; that is not measured. The clips are master files (H.264, `-crf 16`) and too large to commit: about 7 MB per second.

- demoreel takes these clips as footage in its `rec/` folder and works at 60 frames per second: render the final clips with `FILM_ARGS="--fps 60"` (twice the time), or let it convert
- Kōchi's buildings carry no height (0.0% with `height_m`), so they are drawn as 4 m slabs. San Francisco has 96%
- Terrain is flat, so a landslide zone has no slope under it
- Only numbers with a receipt may appear in a film frame (see "How the data gets in")
- The design, before against after, is not in any shot: it needs the city (#i2) and the re-housing plan as building features (#i16)

## How many buildings the browser holds (measured)

The 2 km sample was a choice to keep the first exports small, not a browser limit. Measured on 5 December in Chrome on a MacBook with an Apple M5 Pro, map canvas 980 by 814 points at 2x, plain GeoJSON through deck.gl, with `window.explorer.measure()` (60 frames, the camera turns 2 degrees per frame, one pixel is read back after each so the GPU has to finish; the number is the time to draw a frame, not a screen refresh rate):

| On the map | Median frame | Frames a second it could draw |
|---|---|---|
| San Francisco, 2 km sample, 14,552 buildings | 4.1 ms | 244 |
| Lisbon, whole city, 59,135 buildings, all infrastructure | 6.4 ms | 156 |
| San Francisco, whole city, 162,986 buildings | 7.5 ms | 133 |
| the same plus 53,920 roads, all other infrastructure and the satellite scene | 10 to 11 ms | 90 to 100 |
| Hamburg, 174,594 roads plus the building sample | 10.7 ms | 93 |

Slowest single frame in these runs: 30 ms. So a whole city of 160,000 buildings renders smoothly on this machine. What costs is getting it there: San Francisco's whole-city file is 73 MB of GeoJSON (0.24 s to fetch from the local disk, 0.23 s to parse; over the web it is a 73 MB download), and the page held about 1 GB of memory with every city's files loaded. That, and a weaker laptop or a projector machine, is what tiling (PMTiles, #i14) is for. Not measured: Hamburg's 415,503 buildings, other machines, the time deck.gl needs to build the geometry on first draw.

Seattle's whole city, 300,581 buildings (#i14), same day and machine, canvas 2,600 by 1,628 device pixels, `window.explorer.measure(60)`:

| View | Tiles: median frame (worst) | Buildings on screen | GeoJSON through deck.gl: median frame |
|---|---|---|---|
| Street, zoom 14.2, pitch 55 | 6.1 ms (7.5) | 8,724 | 7.8 ms |
| Whole city, zoom 10.4, flat | 2.5 ms (5.2) | 162,739 | 7.2 ms |
| Oblique, zoom 12.5, pitch 60 | 5.1 ms (8.8) | 175,004 | 7.5 ms |

Both draw 300,000 buildings well above 100 frames a second here; the slowest GeoJSON frame was 9.0 ms. The difference is the load: the tiles fetched 16.7 MB in 64 range requests across the three views, the GeoJSON is one 110 MB file.

## Whole city as tiles

`tools/build_twin_tiles.py` bakes `buildings_city.geojson` of a city into `buildings_city.pmtiles` with tippecanoe (zoom 9 to 15, layer `buildings`, fields `height_m`, `num_floors`, `height_source`) and writes `buildings_city.tiles.json` beside it (count, bytes, the call). `make twin-data` does this itself where tippecanoe is installed (`brew install tippecanoe`) and a bake is missing or older than the GeoJSON; `make twin-tiles` forces a new bake. Without tippecanoe everything still works and the city opens on the GeoJSON. The app reads the archive with the `pmtiles` protocol by HTTP range requests and draws it as a MapLibre `fill-extrusion` layer (`twin/src/tilebuildings.js`).

Baked on 5 December (tippecanoe 2.79.0, 2 to 14 s each):

| City | Buildings | GeoJSON | PMTiles |
|---|---|---|---|
| Hamburg | 415,503 | 119.2 MB | 54.0 MB |
| Kōchi | 120,451 | 29.7 MB | 10.8 MB |
| Lisbon | 59,135 | 16.9 MB | 7.0 MB |
| San Francisco | 162,986 | 72.9 MB | 20.4 MB |
| Seattle | 300,581 | 109.7 MB | 37.7 MB |

Every archive is under GitHub's 100 MB file limit; the GeoJSON of Hamburg and Seattle is not. The limits of GitHub Pages as a host were not checked.

Limits:

- **No tile size or feature limit.** With tippecanoe's default 500 KB limit Seattle kept 34,187 buildings at zoom 10 and 207,213 at zoom 13 and the city looked empty from afar. Without it a footprint is missing from a zoom only where it is smaller than one tile unit there: 166,089 at zoom 10, 287,311 at zoom 12, 300,567 at zoom 14, 300,580 at zoom 15
- **One Seattle footprint is in no tile**: a sliver 0.1 m wide. The bake reports it and fails only above 1 missing in 10,000
- **Tiles cannot take a layer's colour** ("colour buildings by the active layer" needs every footprint in memory). Choose "whole city · GeoJSON" for that; the building key says so
- A click on a tile building shows the same fields as before

## What is missing

- **Whole-city tiles are built on each machine**, not committed: `twin/public/data/` is git-ignored, so a machine without tippecanoe shows the GeoJSON (17 to 119 MB a city). For a hosted twin the archives (7 to 54 MB) have to be published with the build. Frame time for Hamburg's 415,503 buildings is not measured
- **`building_height_100m` (JRC height grid) is not in the app.** Every export that included it stayed at "waiting on an Earth Engine export" for over 10 minutes; the grids were fetched again without it. It is the fallback height for Kōchi, Lisbon and Hamburg, so it is worth another try
- **Hamburg's rasters are a box** (9.73 to 10.33 east, 53.39 to 53.74 north), because the boundary `find_place` returns is the state with Neuwerk island and is over the cell limit at 100 m. Sums over that grid are therefore larger than the `check_city` numbers and no recount is shown
- **No city outline:** the logged `find_place` answers do not keep the outline
- Not exported: `land_cover`; the 10 and 100 year river floods and `water_occurrence` exist for Kōchi only and are not in the layer list
- **One satellite scene per city, one date, a box around the built-up city** (our choice of box, in `CITIES` of `tools/build_twin_data.py`). No second date for a before and after, no clouds check beyond the server's "least cloudy". The picture is brightened for the screen (gamma 0.7); the clip in `data/scenes/` keeps the scene's values. The base map's roads and labels are drawn over it
- **The model overlay covers one tile per city**, about 8 by 10 km (Seattle: 9 tiles, the city box of 17.8 by 28.4 km), and shows the class only. Its confidence and its "probability built" band are in the prediction files but not on the map; neither is a difference between two years. The accuracy shown per scene (0.79 to 0.93 for these four cities, 0.858 over all 24 held-out tiles and years) is the model's own backtest from `bonus_model/results/metrics.json`, agreement with the label layer and not with ground truth (`bonus_model/MODEL_CARD.md`). Seattle's numbers are pooled over its 9 tiles from `bonus_model/results/seattle/metrics.json`: 0.825 (2018), 0.833 (2021), 0.679 (2025). The finds are the model's own and not checked by eye here (#i49, #i42)
- Infrastructure counts carry the receipt of their export but are not registered as numbers in the call log (`calllog name`), so `make check` does not verify them yet
- No distance or network analysis: the power grid is drawn, not connected (which substation feeds which district is #i24)
- Terrain is flat; elevation is a layer, not relief
- Something changes over time in the response agent's replay and in film shots (a hazard that comes in). A design is shown as one of four styles with a today/plan switch (#i56, #i97). No hosting: the app runs locally. Seattle has a recorded camera path, played live and rendered by `make film`; other cities have film shots only ("Render a film clip")

## How the data gets in

```
toolkit call in a Claude Code session
  -> tools/log_session_calls.py   reads the session transcript, writes data/calls/, downloads to data/toolkit/
  -> tools/build_twin_data.py     writes twin/public/data/ (git-ignored)
  -> the app
```

1. **Call** `export_grid`, `export_features` or `find_scenes` in a Claude Code session. A big export answers "call again"; repeat with the same arguments. An export over 150,000 features is refused with `children`: call each child ref; the refused call must be logged too, it tells the build which city the parts belong to
2. **Log** it at once, the download link dies after about 5 minutes:
   `uv run python tools/log_session_calls.py ~/.claude/projects/<project>/<session id>.jsonl --writer <name>`
   The script takes every toolkit call of that session from the transcript, unchanged, logs it with `calllog` and downloads the files. A call is logged once
3. **Satellite only:** `make scenes` reads the window over each city from the scene `find_scenes` named (a public file, no expiry) and commits it as `data/scenes/<city>.tif` with a `.json` beside it (receipt, date, link). Needs internet once; the build does not
4. **Build** with `make twin-data` (also bakes the whole-city building tiles where tippecanoe is installed). The newest export per city, kind, area and band wins; among grids the one that covers more ground wins over a newer, smaller one, so a fine box never hides the whole-city grid. Each raster band becomes a float32 file on a Web Mercator grid, buildings and each infrastructure kind a slim GeoJSON (only the fields the app shows, coordinates to 1 m), the scene a JPEG on Web Mercator, and `cities.json` holds the numbers
5. `make check` verifies that every toolkit number in `cities.json` has its receipt in the log

A new city: add it to `CITIES` in `tools/build_twin_data.py` (id, centre, boundary ref from `find_place`), log `find_place` and `check_city` with number keys `<id>.…` as the existing records do, export, build.

Numbers in the app are of two kinds. Toolkit numbers carry a receipt and are checked. Numbers we compute (percentages, counts in a file, grid statistics) are marked in orange in the app; none of them is registered with `calllog own` yet, so none may go into the film or the pitch as it stands.

## What we learned about the exports

- The download link sits in `files[].download_url` of the answer. The file server answers Python's default HTTP client with 403 and accepts `curl`; `log_session_calls.py` sets the client name
- At most 2 slow calls run at once per account; a third answers `busy`, try again after 10 seconds
- A grid is EPSG:4326, float32, empty cells are NaN, band names are in the TIFF band descriptions
- 9 hazard and people layers give 31 bands: a class layer has one share band per class (liquefaction and landslide 5, wildfire 9), each hazard read from a raster gets an `:in_zone` band, and `flood_coast` itself is already the share in the zone
- The answer's `payload.bands` gives unit and aggregation per band
- `export_features` over a `find_place` boundary answers within seconds for every kind but buildings and roads of a big city. The split is not always 4: Hamburg's roads came back as 3 children, one of which split into 4 again
- Feature fields as delivered: roads `class`, `name`; railways `class`, `is_bridge`, `is_tunnel`; waterways `class`, `is_intermittent`; power lines `voltage_class` (`lt_100`, `100_220`, `220_330`, `330_550`, `unknown`), `voltage_kv_max`, `operator`; substations `voltage` as text in volts ("60000;10000"), mostly empty; power plants `capacity_mw`, `primary_fuel`, `commissioning_year`
- `find_scenes` answers at once with one scene, its date and footprint. The scene is a cloud-optimised GeoTIFF in UTM; rasterio reads a city window over HTTP in a few seconds
- The raw downloads are heavy in git: these exports added about 210 MB to `data/toolkit/`, the largest file 77 MB (`calllog check` fails above 95 MB)

## Stack

Vite, MapLibre GL JS 6 with deck.gl 9 through `@deck.gl/maplibre` in interleaved mode, whole-city buildings as PMTiles (`pmtiles` 4, baked with tippecanoe), plain JavaScript modules. Python with `uv`, rasterio and numpy for the data step. Reason and scope: [decisions.md](../docs/decisions.md).

| Path | What |
|---|---|
| `twin/src/main.js` | The app: state, map, panels |
| `twin/src/tilebuildings.js` | The whole-city buildings from PMTiles: source, extrusion layer, click. Tested in `tilebuildings.test.js` |
| `tools/build_twin_tiles.py` | Bakes the PMTiles archive per city |
| `twin/src/raster.js` | Pure helpers: sampling a band, colours, building height. Tested in `raster.test.js` |
| `twin/src/replay.js` | The replay at a given hour: level, orders, totals, the water and zone picture. Tested in `replay.test.js` |
| `twin/src/replayview.js` | The replay's map layers, the bar under the map, the block in the right panel |
| `tools/build_replay_data.py` | Replay files into the app, replay numbers into the call log |
| `twin/src/film.js` | The camera on its path and the value of every track at a given frame. Tested in `film.test.js` |
| `twin/src/filmscene.js`, `film.css` | The film look: base-map colours, layers, the hazard of a frame, the text block |
| `twin/src/hazardfilm.js` | Pure: the four ways a hazard is revealed and what each says on screen. Tested in `hazardfilm.test.js` |
| `twin/src/storyboard.js`, `twin/storyboard.mjs` | Shots of a city from its grids (pure, tested in `storyboard.test.js`), and the command that writes and renders them |
| `twin/render.mjs` | Renders a shot in `twin/shots/` to a video file |
| `twin/src/catalogue.js` | The layers: names, colours, PangeAI's zone rules; the infrastructure kinds and voltage classes |
| `tools/build_twin_data.py` | Exports to app files |
| `data/hazards/` | The simulations of `tools/hazards/`; `make twin-data` copies overlays, grid cells and car paths to `<city>/sim/` and lists them as `sims` in `cities.json` |
| `response_agent/results/<city>/` | The landslide guardian's replay and slopes and the quake response; `make twin-data` copies them to `<city>/sim/` as the simulations `guardian` and `quake` |
| `data/siting/<city>.json` | Shelters and rail stops; `make twin-data` writes `<city>/sim/siting_points.json` and the simulation `siting` |
| `twin/src/simview.js` | The simulations on the map: layers, controls, panel text. Pure parts tested in `simview.test.js` |
| `data/energy/` | The sizing of `tools/energy.py`; `make twin-data` writes `energy_rooftop.png` and `energy_substations.geojson` from it |
| `data/styles/` | The styles of `tools/designer.py`; `make twin-data` copies each to `style_<style>.geojson` and lists it in `cities.json` |
| `bonus_model/results/pred/` | The model's predictions; `make twin-data` turns each into `model_<year>.png` |
| `bonus_model/results/<city>/` | A run over a whole city (Seattle): its tiles become one `model_<year>.png`, its finds `model_finds.geojson` with chips in `finds/` |
| `tools/fetch_scenes.py` | Clips the Sentinel-2 scene of each city into `data/scenes/` (`make scenes`) |
| `tools/log_session_calls.py` | Session transcript to call log |
| `tools/test_twin_tools.py` | Tests for both tools |

Drawn building height: `height_m` where it exists, else floors times 3 m, else a 4 m slab. The 3 m is our assumption and only a drawing aid.
