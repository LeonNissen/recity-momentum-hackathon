# Film storyboard: the 60 seconds

Ticket #i4, 5 December 2026. The plan for the one-minute film, the look it has, and what of it is already rendered. **No city is decided** (#i2): everything here runs for any toolkit city by a parameter. San Francisco and Kōchi appear as examples only, because both have whole-city buildings on disk.

How the clips are made: [`twin/README.md`](../twin/README.md), section "Render a film clip". One command per city: `make film CITY=<id>`.

## What the film has to earn

| From the brief ([challenge-brief.md](challenge-brief.md)) | What the film does about it |
|---|---|
| Flair, 40 of 110 points: "creativity, looks, the flythrough, and the utopia features added beyond the minimum" | A designed look instead of the explorer's, a camera that flies a curve through several points, a worst case that comes in over time |
| The film is a hand-in part: "one minute of the twin in action, made with PangeAI's `demoreel` plugin" | Clips are rendered from the twin itself, 1920x1080, and go into demoreel as footage. demoreel adds intro, titles, captions, team card, outro and music |
| "At judging we fly them through the twin for 3 minutes and finish with the worst cases switched on" | The same shots play in the twin; the hazard shots are the "worst cases switched on" |
| "One made-up number zeroes that category" | The only numbers in a frame are `check_city` answers, printed with their receipt |

From the interview with PangeAI's agent ([research/geoffrey-interview.md](research/geoffrey-interview.md), statements of the product agent, not the judges' confirmed procedure):

- It ranked the film first of six Flair items. Risk "only if the film shows systems 'working' in ways unsupported by the model"
- A flood animation is "high-risk because it can look more scientific than it is". It trusts one that is labelled as our own animation and names its inputs; it distrusts one that looks like an official PangeAI output
- Assumed building heights are fine "if it is clearly labelled as approximate massing"

So three rules hold for every frame, and the code enforces them:

1. A number on screen is a toolkit number with its `call_id` next to it
2. Whatever moves is labelled with what is data and what is ours (the line at the bottom of the text block)
3. The last frame of a hazard shot is the toolkit's worst case exactly as exported; nothing is added to it

## The look

Built in `twin/src/filmscene.js`, shots with `"look": "film"`.

| Element | Choice | Why |
|---|---|---|
| Ground | The Sentinel-2 scene of the city, full in the arrival shot, dimmed to 30% under a hazard | Real picture of the real place first; then the hazard has to be the brightest thing in the frame |
| Sea and rivers | The base map's water in one dark blue, drawn above the ground pictures | A clean coastline: neither the satellite clip nor a hazard grid spills into the sea |
| Buildings | The toolkit's footprints as a pale model, slightly warmer with height, lit from one side | Reads as an architect's model; colour is kept free for the hazard |
| Roads, railways | The toolkit's own lines, thin and amber or pale blue. The base map's roads and names are off | Everything drawn is toolkit data; names would jump between frames |
| Hazard | One colour per hazard on the ground and on every building standing in it: blue for river flood, teal for coast, violet for liquefaction, orange for landslide, red for wildfire | One glance tells which buildings are in the zone |
| Text block | Top left: city, hazard, worst case, residents in the zone with the receipt, and the line that says what is ours | Captions from demoreel sit lower; the receipt in the frame is our signature |
| Horizon | Fog into the ground colour | No hard edge where the satellite clip ends |

## A hazard that changes over time

The toolkit gives one picture per worst case, not a film. What moves is a way of revealing that picture. Four ways, in `twin/src/hazardfilm.js`; a hazard uses the best one its data allows:

| Way | Used for | What is data | What is ours, and printed on screen |
|---|---|---|---|
| `stages` | River flood | The depth grids of the 10, 100 and 500-year flood (`flood_river_rp10`, `flood_river_rp100`, `flood_river`). The water stands exactly on each grid when the bar reaches its tick | The blend between two grids and the seconds it takes |
| `order` | Storm tide and sea level | The zone (`flood_coast`) and the elevation grid | That the zone fills from the lowest ground up |
| `classes` | Liquefaction, landslide | The zone and its classes | Nothing moves in time: the most severe class is shown first. "No time is implied" |
| `fade` | Wildfire, and any hazard without the bands above | The zone | Nothing: it fades in as one picture |

No rainfall, no flow, no speed of a wave is shown anywhere: the data has none. A real simulation with time steps is #i26, and a storm replayed hour by hour is #i38; both can replace a reveal once they exist.

## The minute

demoreel's frame is fixed: intro 3 s, titles, product clips, result, team, outro 5 s; between 55 and 62 s in all. Product clips are 4 to 7 s each with a caption of at most seven words. Our part is six clips of 5 s. Organisers, 5 December 18:44: "go for it - PangeAI logo and intro still needed but otherwise, you're good to go on video flair" ([raw/organiser-chat-1205.md](raw/organiser-chat-1205.md)); the question it answers is not in our paste, so whether this frees us from demoreel's frame is a hypothesis, but the PangeAI logo and intro stay either way. Organisers, 19:08: "The video is a recording of that twin, so add things to the twin, not just the video": every added feature shown must exist in the twin, with its justification in the code or the film.

| # | Seconds | Beat | Picture | Caption (draft) | State |
|---|---|---|---|---|---|
| | 0 to 3 | Intro | PangeAI intro | | demoreel |
| | 3 to 7 | Hook | Title | "What if the *worst case* came tomorrow?" | text only |
| | 7 to 11 | Problem | Title | A `check_city` number of the chosen city: residents in its largest worst-case zone today | needs #i2 |
| | 11 to 14 | Name | Title | Project name | needs the team |
| 1 | 14 to 19 | Arrival | From high above on the satellite scene down to where most people live; the model city rises out of the picture | "One real city, read from *data*" | **rendered** for both example cities (`01-arrival`) |
| 2 | 19 to 24 | The Earth's turn, water | The camera flies to where most people of the flood zone live; the water comes in through the 10, 100 and 500-year depths; buildings turn blue as it reaches them; then the count with its receipt | "The *500-year* flood" | **rendered** where the city has a flood that passes the lock (Kōchi: `02-flood-river`) |
| 3 | 24 to 29 | The Earth's turn, ground | Second hazard of the city, same grammar, its own colour | "The ground *gives way*" | **rendered** (Kōchi: `03-liquefaction`; San Francisco: `02-landslide`) |
| 4 | 29 to 34 | The design | The worst case stays on. Homes in the zone empty, new homes rise on safe ground; per-hazard counts today and after | "*Everyone stays.* Nobody in the water" | needs #i2 and the re-housing plan as building features (#i16) and its counts (#i15) |
| 5 | 34 to 39 | The city acts | A storm replayed hour by hour: forecast, orders, shelters opening, substations switched off | "It *sees* the storm coming" | #i38 builds the replay; a shot plays it through `window.explorer.replay` |
| 6 | 39 to 44 | The Earth's turn, again | Pull-back over the whole city with every worst case on, now on the design | "Worst case on. *Still standing*" | the pull-back is **rendered** on today's city (`04-scale`); the design version needs clip 4 |
| | 44 to 48 | Result | Title: per hazard, residents in the zone today and after | numbers from `results/exposure.csv`, each with a receipt | needs #i15, #i16 |
| | 48 to 52 | Team | Team card | | demoreel |
| | 52 to 57 | Outro | "Created with PangeAI" | | demoreel |

Clips 1, 2, 3 and 6 need no design and no decision: they exist today for any city (`make film CITY=<id>`). Clips 4 and 5 and the result title are where the film shows that the design works; they are the half that scores Hazard-proof and Smart in the viewer's eye, and they wait on the city.

The camera targets are not hand-picked. `twin/storyboard.mjs` reads the city's grids and puts the camera where residents times the zone share is densest (a block of 1.1 km), so a new city gets a first film without anyone knowing the place. Once the city is chosen, any key in a shot file can be moved by hand.

## The two examples

Rendered on 5 December on a MacBook with an Apple M5 Pro, 1920x1080, 30 frames per second, 6 seconds a shot. Every number is from the `render.json` and `film.json` the run wrote.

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

What the examples show about the two cities as film subjects (an observation for #i2, not a recommendation):

| | San Francisco | Kōchi |
|---|---|---|
| Buildings with a height in the data (`twin/README.md`) | 96% of 162,986: a real skyline | 0% of 120,451: every building is drawn as a 4 m slab, labelled "approximate massing". A height source would have to be added (the JRC height grid did not export, PLATEAU is outside the toolkit) |
| Hazard with real steps in time | None. River flood has 43 residents in its zone, coast 2,292: neither passes the lock | River flood: 190,122 residents, three return periods on disk |
| Hazards the film plays | Landslide (318,480 residents), wildfire (86,158): both zone maps without steps in time | River flood (190,122), liquefaction (190,798), wildfire (228,003) |
| What it looks like | Strong city, quiet hazards: an orange square of 1 km cells on a detailed skyline | Strong hazards, flat city: the plain goes under water, but the buildings have no height |

## What is not in the film yet

- The design (clip 4) and the replay (clip 5): see the table
- Music: Felix picks. demoreel offers its library, a generated score (needs an ElevenLabs key and a yes) or an own track
- Final frame rate: demoreel works at 60 frames per second. Render the final clips with `FILM_ARGS="--fps 60"` (twice the time), or let demoreel convert
- Terrain is flat: hills do not rise. A landslide zone on a flat map is the weakest picture of the set
- Building heights where the data has none (see the table above)
- The explorer's click-for-numbers is not part of a film frame; it is shown in the live fly-through

## For Felix to decide

1. **The city** (#i2). The film favours a city with building heights and a flood that passes the lock; of the four on disk none has both
2. **Music**: library track, generated score, or an own track
3. **Project name, team names, the hook line** for the title cards
4. **Whether the text block with the receipt stays in the clips**, or demoreel's captions carry all text. Recommendation: keep it; the receipt in the frame is what separates this film from a rendering
