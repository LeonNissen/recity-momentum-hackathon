# Optional recorder cinema look (#i224)

Felix selected the separate path-traced version at 11:58 PT on 6 December. This browser experiment is archived for teammates; no full cinema movie was captured. All four own Modal apps were verified stopped with zero tasks, with $0.10643615 provisional own metering and $88.34528976 workspace metering / $0 billed at the stop audit. Reporting can lag

Open `/future.html?path=seattle-pitch-2min&presentation=1&autoplay=0&recordDetail=all&look=cinema` against an existing browser package. Both `recordDetail=all` and `look=cinema` are required. The regular viewer retains its original rendering path

`twin/future/cinema.js` supplies GTAO with deterministic spatial noise, warm/cool grading, bloom, vignette, reflective ripple water, fixed-distance haze, filtered textures and biased soft sun shadows. Water time follows the recorder's absolute movie clock. The cinema renderer uses conventional depth because the installed three.js r187 GTAO reconstructs conventional perspective depth; the default viewer keeps logarithmic depth. This is a visual/material pass, with no new buildings, mesh edits, population changes or city export

## Proofs and limits

Four actual L40S / NVIDIA WebGL captures loaded all 45 detail tiles and captured 3840×2160 PNGs. The comparisons below use the existing movie's same global frame on the left and the cinema proof on the right

| Stop | Frame | Comparison |
|---|---:|---|
| Opening at 0:05 | 150 | [Original / cinema](cinema-proofs/opening.jpg) |
| Skyline at 0:06 | 180 | [Original / cinema](cinema-proofs/skyline.jpg) |
| Cascade towers at 0:40 | 1200 | [Original / cinema](cinema-proofs/cascade.jpg) |
| Harbour at 1:11.67 | 2150 | [Original / cinema](cinema-proofs/harbour.jpg) |

These are the inspected v2 proof look. Fine lawn stripes were substantially reduced. Shadow-off diagnostics still retain some ground/street lines, so a single shadow-acne root cause was **not verified**. The v2 wide water has visible periodic highlights and the proof is dark. The archived source additionally lifts exposure/fill, reduces AO and ripple strength, filters distant ripples, removes water vertex-colour darkening and enables fog on the mountain backdrop. These final adjustments passed build and repository checks, but their cloud proof was cancelled before any frames rendered. They are unreviewed visually; no full-route temporal-stability or final movie claim is made

Local evidence remains under `runs/flythrough/pitch-cinema/`: proof-v2 native images and per-batch receipts, shadow on/off diagnostics, immutable built archives, stopped-app states and billing rows. Downloads retains `flythrough-shader-proof-{opening,skyline,cascade,harbour}.jpg`. The local collector raced the main downloader and raised FileExistsError after capture; all four successful remote receipts and all six proof/diagnostic images were independently recovered. No image was accepted from a failed remote capture

## Reuse

The separate `cinema_app.py` / `cinema_worker.py` snapshot reuses the #i222 browser-farm method with the cinema URL. It retains NVIDIA hardware validation, native 4K PNG dimension checks, 2× supersampling, 30fps/Lanczos 1080p encoding, bounded function timeouts, zero automatic retries, immutable job prefixes, a $45 aggregate function-compute bound for sibling job folders and a $235 workspace reserve check. No deployment or account setting is involved

From the repo root, build against an existing public browser package; do not regenerate the city. Follow the [browser farm cold-start guide](README.md#cold-start-for-a-teammates-agent) for public-cache restoration

```bash
cd twin && npm run build && cd ..
uv run python film/modal_render/browser_hq_pack.py --dist twin/dist --output runs/cinema-reuse/twin.tar.gz
uv run --with modal modal run film/modal_render/cinema_app.py --archive runs/cinema-reuse/twin.tar.gz --out runs/cinema-reuse/proof --proof --gpu L40S --max-cost 3
```

The proof renders frames 150, 180, 1200 and 2150, plus opening shadow diagnostics. Inspect them before any full capture. The archived worker is specific to this 112-second moving route plus eight-second hold; it is not a generic route recorder. The reserve watcher used in this cancelled run is local evidence, not an automatically installed service

Validation: `make -o twin-data -o twin/node_modules check` passed (752 Python tests, three skipped; 173 frontend tests, zero failures; 4,901 receipt values, zero errors; 1,102 indexed records, zero stale files; production build). Regeneration was explicitly skipped to preserve the supplied browser model and honour the no-export instruction. The capture planner additionally verified 60 disjoint ranges covering exactly 3,600 frames and a $26.244 maximum specified function-compute allocation; that full capture was never submitted

API reference: installed three.js 0.187.0 addon source and official [EffectComposer](https://threejs.org/docs/pages/EffectComposer.html), [GTAOPass](https://threejs.org/docs/pages/GTAOPass.html), [UnrealBloomPass](https://threejs.org/docs/pages/UnrealBloomPass.html) documentation. Context7 was attempted first and returned its monthly-quota error
