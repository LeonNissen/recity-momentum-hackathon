# Camera paths

The 2080 viewer's **Fly-through** panel authors and plays version 1 paths. The existing explorer shots, including `seattle-path.json`, use the older geographic `keys`/`cues` format. They stay separate: do not import an explorer shot into the 2080 editor

Open `/future.html?path=seattle-pitch-2080&presentation=1` for the unattended three-act pitch (174 seconds plus loading before playback), or `/future.html?path=seattle-film-2080` for the separate 60-second recording setup. Names are filenames here without `.json`. `&autoplay=0` loads paused; `&t=48` begins midway; `&clean=1` hides controls outside presentation mode. Presentation starts automatically with controls hidden and follows elapsed wall time through rendering and scenario changes. The pitch follows [pitch-draft.md](../../docs/pitch-draft.md) and holds all five scored source-zone edges plus the declared worst-case own physical river scenario at the end; the toolkit RP500 map is shown separately

`/future.html?path=seattle-landslide-runout` is a separate 29-second study of the data-ranked Pigeon Point slope in the high-mobility sensitivity: the physical model's 240-second clock plays in 20 path seconds, then the same footprint meets the current plan. It leaves runout on. It is an own Voellmy experiment with assumed release and friction; the browser displays terrain-draped thickness images, while the film receives physical height/velocity/scarp/soil arrays. [Inputs and limitations](../../tools/hazards/README.md#physical-landslide-runout-i137)

## Two-minute continuous route: visible inventory (#i209)

Current pitch delivery (#i222), finished 6 December 11:54 PT: `/Users/felix/Downloads/seattle-flythrough-2min-hq.mp4`. All 3,600 frames were rendered at native 3840×2160 on NVIDIA L40S with all 45 original detail tiles retained at every distance, then Lanczos-filtered to 1920×1080 / 30 fps / exactly 120 seconds / silent H.264. All 60 ranges join without frame gaps; full decode has zero errors. All 129 native stop/boundary proofs and 19 decoded movie stops were inspected. SHA-256 `aa23cd2c9a43e39e909fed9cb0f84bead4da90751012287a4a7eb56d6c4533f6`, 592,283,412 bytes. Evidence: `runs/flythrough/pitch-hq/verified-cloud/{delivery,verification,probe}.json`, `decoded-stops/contact-*.jpg`, native `contacts/page-*.jpg`, `proof-integrity.json`, and `modal-audit.json`. Six apps started for this HQ attempt are stopped with zero tasks; $14.07735 provisional attributed metering includes failed attempts, not a final bill

The original `/Users/felix/Downloads/seattle-flythrough-2min.mp4` is preserved byte-for-byte (SHA `5af10d1f74c3f4dac42ccfd07fa78ac36bd4d5e73bac54355f50d5708c0bf390`). That earlier local frame capture waited for nearby detail but retained distant coarse tiles; its old “full-detail” description did not cover the far field. The HQ file fixes that distinction without changing a mesh, material or route. The H100/H200 full attempt was stopped after context-switch faults and slow readback; it supplied no final movie ranges. [Teammate reproduction and exact capture flags](../../film/modal_render/README.md#cold-start-for-a-teammates-agent)

`/future.html?path=seattle-pitch-2min&presentation=1` plays the separate 112-second tour, leaving eight seconds below the two-minute ceiling. `&autoplay=0` supports preloading before the preceding film ends. Its camera northing decreases throughout the route; there are no cuts, interior holds or additions to the player. Existing bounded Hermite interpolation and smoother easing provide the fast travel and slower local passes. No model code, material or city export changes are required

Coordinates below are model-local east/north/up metres. This inventory was checked against the completed current browser package `browser-58734a753741`, model `084dcc7bb5f275867bd0bb498c6b2fd1415dc52c7ec194a0e798cb9fe0954c44`, matching full-plan and Ring metadata, generator sources read-only, and real browser screenshots. A design note alone was not enough to include a feature

| Visible element | Where the route looks | Evidence and scope |
|---|---|---|
| Mountains, skyline and water | Opening eye `[-1800,9200,1200]`, looking south toward `[1600,1500,120]` | Regional Cascades terrain and city silhouette; Rainier visible in the inspected opening |
| SkyTrain and Ring City | North platform around `[2021,6561,101]`; camera descends to 160–170 m absolute height | Matching `seattle-ring-city.json` lines/stations and GLB, `future/rail.js`; animated four-car shuttles, fitted guideway, platforms and halls are architectural proposals |
| Receiving neighbourhoods, roof PV and green roofs | Around `[2700,2700,150]`, including receiving cells `r114c171`, `r114c172`, `r115c171`, `r115c172` | Current exported cell rows have more residents after than before; terrace, courtyard and panel geometry visible. Roof arrays are illustrative, not per-panel placement evidence |
| Cascade landmark towers | Pair around `[619,1275]` and `[758,1286]`; camera passes west of them at 235–310 m absolute height with a wider lens | `tools/model3d/future_cascade.py` and `future/cascade/`; two planted bridges and rebuilt high-rises visible from below their tops |
| Commons, resilience hall and S01 | Commons focus `[1527,691,124]`; S01 planning site `[1482,412,105]` | Matching Ring `views.commons`; ribbed vault and tower visible, shelter references switch on for this pass. Site reach and capacity are separate analytical evidence |
| Rain court | `[1634,398,111]` | `data/model3d/seattle-study.json`, exported study metadata and visible folded roof; unscored design study |
| Heritage district fabric, port and shoreline | Waterfront eye `[-450,-750,360]`, focus `[450,-1000,55]` | Retained south-downtown blocks, harbour cranes, industrial sheds and shoreline visible; heritage source `data/heritage/seattle-districts.geojson` |
| Rain Grove and sponge ponds | `[1204,-2698,38]`, camera 70–75 m absolute height | `tools/model3d/future_grove.py`; seven timber collectors, loop walk, connected ponds and planting visibly present |
| Restored slopes, swales and wetland valley | Focus `[-1000,-4170,120]` during the western climb | `future_landscape.py`, `future_water.py`, `future_coast.py` and model cells; green slopes, pond chains and seasonal depressions are visible design geometry, not certified hydraulic works |
| Five scored source zones | City pullback, 94–112 s | Individual river RP500, coastal, landslide, liquefaction and wildfire boundaries; all five reconstructed edges together from 109 s. Source maps, not simultaneous physical failures; retained buildings remain visible |
| Floating solar | **Absent** | No floating-PV geometry or checked array placement ledger found; excluded from the route. See existing integration request 1; actual roof PV is shown instead |

The initial private cache clone caught an in-progress package replacement: an older browser manifest and newer Ring assets cannot be mixed. Final checks use the completed matching package above and the adopted style SHA `0287c9ea82e50ef9c5dbb66a6598958c146211b3bcfe113b2b82891c5e61adde`. All screenshots/receipts stay under `runs/flythrough/pitch-2min/`; the [spoken cues](../../docs/pitch-script.md#current-pitch--film-plus-continuous-two-minute-flight-i209) cite the current analytical files separately

Verification on the current package: unattended production Chrome at 1× completed in **111.6735 wall seconds** for the 112-second authored path, with **0 page errors, 0 console errors and 0 failed assets**. Seventeen timed stop screenshots plus two-second connecting-leg samples are in `runs/flythrough/pitch-2min/playback/`; every stop and all four leg contact sheets were inspected. The actual camera matched the spline within **0.000807 m** over 489 telemetry samples, with no northward backtracks or terrain lifts. A separate 60 Hz centreline check covered 6,720 segments against 25,089,573 browser/Ring triangles and found **0 intersections**; it excludes animated trains and procedural harbour dressing, which were visually checked. This is camera clearance evidence, not engineering clearance

**Live detail limitation:** normal continuous motion prevents the streamer's 450 ms idle gate from requesting many normal-building detail tiles. The real 1× flight therefore shows coarse neighbourhood massing around its complete landmarks; #i214 still tracks a bounded interactive solution. The HQ recorder's explicit `&recordDetail=all` lifts distance/resident/idle detail limits and facade culling only in that recording document, with an exact movie-time train clock and duplicate paused timestamps skipped. Normal interactive limits remain. This is a heavy offline recording mode, not a claim that live unattended streaming is fixed

## Author and save

Use the normal map and WASD navigation to compose a view, then **Add keyframe** or **K** to capture it. Select a frame to edit its caption, timing and visible state; move it up or down or delete it. Start playback from the selected frame. Scrub to inspect any moment, change speed or enable loop. **Speaker paced** or **N** selects a separate mode that advances one frame at a time and waits

**Space** plays or pauses, **N** advances the presentation, **F** hides the path panel, and **H** hides the viewer chrome. Use F and H for a clean recording; captions and source caveats remain readable. Shortcuts leave focused input fields and open dialogs alone

**Save draft** retains a named path in this browser's local storage. **Import** accepts a local JSON file and validates it before replacing the editor path. **Export / save file** opens a save picker when the browser supports it: choose `twin/shots/<name>.json` to save into the repository. Otherwise it downloads the complete path; copy that file into `twin/shots/`. Commit it and reload the viewer to expose its URL name. Keep the filename to lowercase letters, digits and hyphens. Browser drafts are local to that browser profile; an exported file is the portable way to recover an editing session

## Version 1 format

Named URLs prefer committed shot files over same-named browser drafts. Use a distinct draft name when sharing a local edit by URL

```json
{
  "version": 1,
  "name": "My Seattle route",
  "city": "seattle",
  "coordinates": "local-enu",
  "keyframes": [
    {
      "name": "Waterfront",
      "position": [-800, -280, 700],
      "target": [240, 720, 65],
      "fov": 45,
      "duration": 8,
      "hold": 2,
      "easing": "smoother",
      "caption": "Illustrative proposal, with the river worst case visible",
      "state": {
        "phase": "plan",
        "layers": {"moves": false, "zones": true, "ring": false, "photos": true, "court": true},
        "hazard": "flood_river",
        "markers": "",
        "simulation": {"id": "river", "time": 1, "playing": false},
        "weather": "sunny"
      }
    },
    {
      "name": "Last frame",
      "position": [950, -5650, 1540],
      "target": [1270, -5380, 12],
      "fov": 45,
      "duration": 0,
      "hold": 5,
      "easing": "smoother",
      "caption": "Keep the worst case on through questions",
      "state": {"phase": "plan", "simulation": {"id": "river", "time": 1, "playing": true}}
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `version`, `city`, `coordinates` | `1`, city key, `local-enu`. Seattle coordinates use the model's UTM 10N origin, not longitude/latitude |
| `name` | Path title; each keyframe also has its own title |
| `position` | `[east, north, up]` in metres, relative to the exported model origin. Three.js maps this to `[east, up, -north]` |
| `target` | Camera focus in the same coordinates. Alternatively give `heading` clockwise from north and `tilt` down from horizontal, in degrees |
| `fov` | Vertical field of view in degrees |
| `hold` | Seconds at this frame before departing |
| `duration` | Seconds travelling **from this frame to the next**. The last frame has `duration: 0`; its hold supplies the final screen time |
| `easing` | `linear`, `smooth` or `smoother`; applied to travel and rotation |
| `caption` | Optional plain text, never executable HTML |
| `act` | Optional pitch act: `1`, `2`, `3`; default `0` hides the pitch scoreboard |
| `state.phase` | `today` or `plan` (Proposed). Required geometry may load before a state change completes |
| `state.layers` | `moves`: population-change overlay; `zones`: selected estimated boundary; `ring`: optional Ring City; `photos`: imagery; `court`: Rain court study |
| `state.hazard` | Boundary choice: empty string, `flood_river`, `flood_coast`, `landslide`, `liquefaction` or `wildfire`. Reconstructed boundaries are approximate source-map context |
| `state.markers` | Empty string, `shelter`, `stop`, `grid`, `slope`, `dock` or `flair` planning references |
| `state.simulation.id` | `off`, `river`, `coast`, `wave`, `runout`, `quake`, `landslide`, `heat`, `wildfire` or `grid`. `runout` plays our assumed-release physical landslide model; `landslide` remains the susceptibility source map. The source and display limits are shown with the selection |
| `state.simulation.time` | Normalised progress, `0` to `1`. `1` selects the last/worst available map for stepped water cases |
| `state.simulation.playing` | Advance simulation progress from this frame's starting time as path time advances. Pause and scrub remain deterministic |
| `state.weather` | `sunny` or `storm`: an illustrative visual treatment, not a forecast |
| `state.allHazards` | Show all five reconstructed worst-case source-zone edges together; not a coupled failure simulation |
| `state.moveLights` | Show resident-weighted light groups from the current plan's origin/receiving-cell marginals; pairings and arcs illustrative |

Discrete visible state and caption take effect **on arrival** and remain active until the next frame arrives. A frame's travel therefore carries its own state; the next frame's state does not begin at the start of the move. Each bundled frame states its complete visible state so scrubbing and starting midway do not depend on previous cues. Defaults fill omitted fields on import

Duration is the sum of all holds plus travel durations except the last. Playback stops at the end without resetting the camera or visible state. Loop adds a three-second smooth return to the first camera; pausing and speed changes preserve that return's current pose. Leave loop off for a pitch that must retain the final worst case. A playing simulation advances from its keyframe's normalised starting point to the end at a default rate of one full sequence per 20 path seconds

Position interpolation is bounded between neighbouring keyframe positions. Orientation follows the shortest turn without roll. A terrain clearance check in the viewer lifts an unsafe camera; it does not validate building clearance or flying through arbitrary structures. Use high transit cameras and short local close-ups, and inspect every authored route on the final exported model. Streamed tiles may appear as they arrive; preloading a path cannot guarantee all distant detail or external imagery is ready

## Ready paths and evidence

| Path | Timeline and limits |
|---|---|
| `seattle-pitch-2min.json` | Separate 112-second continuous north-to-south tour after the one-minute film: moving SkyTrain, receiving roofs, low Cascade pass, Commons, rain court, heritage/harbour, Rain Grove, restored slopes, five successive worst-case zones, then all five together. Eight seconds final-view headroom; no cuts, interior holds or player changes. [Sourced talk cues](../../docs/pitch-script.md#current-pitch--film-plus-continuous-two-minute-flight-i209) |
| `seattle-pitch-2080.json` | 0–48 Earth attacks over Today (physical arrival, toolkit RP500, slopes); 48–110 short cell-to-cell moves and receiving neighbourhoods; 110–174 worst case on (closed-lock physical coast, toolkit RP500, fully forced physical river), ending with all five scored source-zone edges held |
| `seattle-film-2080.json` | 0–12 sunshine; 12–22 storm; 22–35 arriving water; 35–43 near-overtopping narrative; 43–50 explicit 500-year map; 50–55 restored slopes and residual risk; 55–60 river held on |
| `seattle-fire-quake-scenarios.json` | 76 seconds: wildfire Today/Proposed with assumed planting, then Seattle Fault loss proxy Today/Proposed; high shaking sensitivity held on at the end. Quake frames are intensity comparisons, never seconds of wave propagation. Separate inspection route, not a replacement for the required toolkit worst-case maps |

The pitch scoreboard is displayed inside the fly-through: `results/numbers.json` is imported at build time, with resident/building receipt IDs on each count. `src/flythrough-shots.test.js` verifies exact values and receipts against `results/exposure.csv`. New plan results require a rebuild. Rows overlap. Page switches and satellite-chip inspection remain outside this timed run

Both routes play the own **physical river model**, compared with the toolkit's **500-year** map, and finish on the declared worst-case frame at full forcing. This is separate from the first frame that reaches peak resident exposure. The toolkit scored river map is shown separately during the route. The pitch's coast uses the own hydraulic storm-tide model with closed Ballard Locks. The explorer and fly-through switch between the separate today and retention-plan water fields. Forcing, storage and roughness are assumptions; timing is model output, not a forecast. These depth overlays are draped over the city; film water-surface height fields are in the simulation NPZ, and no surveyed freeboard or defence performance is certified

Those physical selections are conditional on an exact current-style hash match. If a plan revision lands before the physical rerun, playback uses toolkit RP500 river and the coastal source-zone edges with a visible rerun notice. It never presents the previous plan's retention water as the current plan. Act clocks and the five-zone scoreboard are unchanged

Move lights use current model cell marginals, an illustrative nearest-capacity pairing and equal resident-weight samples. They do not reproduce the LP district flows or household routes. The solver mean shown above them has its own receipt and counts internal-district moves as zero. A stale model/result mover total suppresses lights rather than inventing a current allocation. No retained-building use is inferred: per-building assignment evidence from #i134 is required before such labels can appear

`node future/check-pitch.mjs <local-base-url> <absolute-runs-directory>` verifies a full unattended presentation at 1× and writes a measured duration, receipt cells, one screenshot per act and final-state evidence. It uses one background tab in the separate DevTools browser at port 9333 and closes its tab afterward

Children walking to school, calibrated storm timing and certified defences are absent. Physical runout is available as an optional `runout` selection with assumed release/friction; the bundled routes retain their source-zone slope cue until explicitly reauthored. Its terrain-draped thickness overlay is not moving 3D soil. “The city holds” and “nearly overtopping” describe the intended storyline, not measured engineering performance. Residual residents and exposed industry remain acknowledged
