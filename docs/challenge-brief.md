# Challenge brief

"Build Hard or Die Trying: Utopia vs the Earth", the PangeAI challenge at MomenTUM.

**Website as of 6 December 2026:** freshly re-read without signing in. No wording, scoring, hand-in requirement or number changed in the brief or its seven-slide deck against our 5 December capture. Served versions remain [brief `_v6-d8eb67d3`](https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/) and [deck `_v9-a0306c32`](https://show.pangeai.com/utopia-vs-the-earth/_v9-a0306c32/#1), website data version **2026-11-30c**. [Dated capture and comparison proof](raw/pangeai-challenge-site-2026-12-06.md); [current Luma capture](raw/luma-event-page-2026-12-06.md)

For the exact current wording of every scoring and hand-in requirement, its checked repository answer, checklist corrections and gaps ranked by points at risk, read [Scoring requirements check, 6 December](research/scoring-requirements-check.md). Organiser chat below is preserved; no new website statement supersedes it

Sources: the written challenge website, read on 5 December 2026 (full text: [raw/pangeai-challenge-site.md](raw/pangeai-challenge-site.md), data version 2026-11-30c), and the Luma event page. Points marked "as heard" come only from the spoken briefing and are not in writing.

## The task

You have total control over one real city: unlimited money, no committees. Turn it into the place everyone wants to live, and prove that every project survives the real Earth.

1. **Pick a city** anywhere on Earth with at least 100,000 people and at least two real hazards in PangeAI's data
2. **Read its Earth:** floods, quakes, landslides, fire, heat, sun and wind, all from the PangeAI toolkit
3. **Design the utopia:** every project goes where the numbers allow it
4. **Build its digital twin:** a 3D city you can fly through and click; every project opens to its numbers
5. **The Earth's turn:** switch on each worst case and show what still stands

## The locks

A project that breaks a lock scores nothing.

| Lock | Rule |
|---|---|
| Everyone stays | The population is fixed. Nobody is moved out; today's population is all housed in our city |
| Worst case only | Each hazard at the worst the data holds (table below) |
| 100,000 people | At least that many residents and at least two real hazards in the data |

A hazard counts toward the lock when at least 10,000 residents, or 5% of the city if that is fewer, live in its zone. Nested zones count once: quake shaking and liquefaction are one hazard. The `check_city` tool gives the pass or fail. The lock is checked on today's city only ("The limits are on input", Marek Miltner, see Organiser statements): a plan may empty a zone.

## The worst cases

| Hazard | Worst case | Layer |
|---|---|---|
| River flood | 1-in-500-year flood | `flood_river`, 90 m |
| Storm tide | 1-in-1000-year tide | `storm_tide_rp1000`, combined in `flood_coast`, 30 m |
| Sea level | 2100 | `sea_level_2100`, combined in `flood_coast` |
| Heat | 2041 to 2060, high-emissions scenario | `hot_days`, about 28 km |
| Quake and liquefaction | The quake and liquefaction maps | `quake_pga` 5 km, `liquefaction` 1 km |
| Landslide | The landslide map | `landslide`, 1 km |

Wildfire is also a hazard layer (`wildfire`, 10 m) but is not on the deck's worst-case slide.

## The minimum utopia

"Our utopia is the minimum": these four are required, and what goes beyond them scores under Flair.

- **Hazard-proof:** prepared for every worst case
- **Smart:** the city runs on what its place gives it
  - Sun, wind and the grid, sized for the hottest projected cooling demand
  - Transit and roads where people actually live
  - Shade, trees and water where the heat lands
  - Shelters and routes out on safe ground, close to the people who need them
- **Sustainable:** clean power where sun and wind are strongest, and land kept green
- **Everyone stays:** houses everyone who already lives there

## Scoring

100 points plus up to 10 bonus.

| Criterion | Points | How it is measured |
|---|---|---|
| Hazard-proof | 30 | Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. PangeAI re-runs it with their tools |
| Smart | 15 | Each system (power, transport, shade, shelters) cites the numbers that place it. They re-check five |
| Sustainable | 15 | Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon) |
| Flair | 40 | Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks |
| Bonus: own model | +10 | A model we train that spots what already stands in a hazard zone from satellite images alone (buildings, building sites, parks, liveable areas). They check 10 of its finds by eye against the imagery and their hazard layers |

Rules that decide the score:

- Judges get only the GitHub repo and what it links to. If it is not there, it is not judged
- They re-run five random numbers from our tool-call log. **One made-up number zeroes that category**
- Numbers from our own data count when the log shows the source and the step. The toolkit is the yardstick; if our data disagrees, show both and say why
- The twin has to open and play the worst cases to be judged at all
- At judging we fly them through the twin for 3 minutes and finish with the worst cases switched on
- Everything is judged inside our city boundary
- Claude may be used freely; we must be able to say why a project sits where it does
- Saying where the plan hits the data's limits (28 km heat grid, 1 km liquefaction and landslide classes, no traffic or sensor data) "counts toward proof"

## What we hand in

One GitHub repo with a README that points to each part. The organisers will say how to send them the link.

| Part | What |
|---|---|
| Code | Everything in the repo |
| Data | The data files we made or used, our city boundary, our tool-call log, and the numbers behind each project, every one with its receipt (`call_id`) |
| Digital twin | 3D, fly-through, clickable; every project opens to its numbers; every worst case switches on |
| Plan shapes | The whole plan saved with `save_shapes`, `residents` and `built_m2` on every home shape; the ref(s) in the README, the same shapes as GeoJSON committed in the repo, and our team and PangeAI organisation name in the README so the judges find our calls (organisers, 19:48, see Organiser statements) |
| Film | One minute of the twin in action, made with PangeAI's `demoreel` plugin. Committed as a zipped MP4, or a YouTube link in the README |

## Setup and toolkit

Sign up with the hackathon link, then add `https://mcp.pangeai.com/mcp` as a custom connector to Claude and accept the sign-in. The toolkit is 8 tools over 40 global data layers (35 live). Tools, limits, layers and the film plugin: [research/pangeai-mcp.md](research/pangeai-mcp.md).

## Prizes (Luma page)

| Place | Prize |
|---|---|
| 1st | $1,000 plus Mac minis |
| 2nd | $500 |
| 3rd | $250 |
| Overall winner, on top | $2,000 plus $3k OpenAI credits |

## Hackathon rules

- Teams of up to 3
- One track per team; combining two tracks is possible (as heard, also in Felix's notes: "You can do 2 tracks at the same time")
- There is also a meme prize (as heard)
- Team is created and the solution submitted on the hackathon website, signed in with the same email as on Luma
- Track winners pitch again for the overall prize (as heard)
- Pitch: 3 minutes plus 2 minutes (as heard). The written brief says the 3 minutes are the fly-through of the twin
- Hacking ends Sunday 13:00 PT

## People

- Johanna von der Leyen, co-founder and CEO of PangeAI, is on the jury
- An organizer said PangeAI has an internal team that evaluates the submissions (as heard). The written brief fits: "We re-run it with our tools"

## Organiser statements

From the organiser chat on 5 December, pasted by Felix, quoted as written. The whole chat, verbatim with a question-to-answer index: [raw/organiser-chat-1205.md](raw/organiser-chat-1205.md).

- Tomáš Bedrník (PangeAI), 13:18, asked whether participants get the Pro plan: "Free plan has all the Pro features for the hackathon attendees even if it doesn't say so in the app"
- Marek Miltner (PangeAI), 13:41, asked how to get credits: "There's no credits system - within the hackathon, usage of PangeAI/Geoffrey is unlimited"

- Tomáš Bedrník (PangeAI), 15:03: "As a reminder we've prepared 8 great MCP tools specifically designed to help you within the hackathon. Those tools are not available in our app, just through the MCP. More info in the brief"
- Max.gsnr (a participant), 15:03, asked: "are we supposed to provide improvement ideas for a specific city or should we take the location of a vulnerable city and build a utopia in that place as if the actual vulnerable city didnt exist"
- Marek Miltner (PangeAI), 15:08, answered: "The idea is more about improving resilience of existing cities/places but you are free to change and adapt pretty much anything"
- ChefLothar (a participant), 15:30, asked: "How do you guys for example test wether the city is safe against hazards if we only give you a video in the end?"
- Luca (a participant), 15:31, asked: "do we get a prediction of whats gonna happen? So do we know that a flood arrives? Can we build a city that needs preparation time?"
- Marek Miltner (PangeAI), 15:32, answered: "Well we also get the github + that's what our Geo agent Geoffrey (pun intended hah) is exceptional at assessing"
- Marek Miltner (PangeAI), 15:33: "Not sure if I'm answering the right question (pls clarify if not), but you should assume all present hazards tied to the selected location are cranked up to 11"
- Luca (a participant), 15:34, asked: "For example our city is running as usual. Then our weather ppl are telling us we will have floods in 2 days. Do we get this information in advance so that our city can go in lockdown flood for example?"
- Asheral (a participant), 15:35, asked: "Quick question about the hazard lock (at least 2 hazards with ≥10,000 residents, or 5%, in the zone): Does the lock only apply to today's city, i.e. when picking the city, or also to our plan? Example: if we fully clear the flood zone, 0 people live there in our utopia. That's great for hazard-proof, but the hazard would then technically fall below the threshold. Does the lock use today's baseline from check_city, or do 2 hazards still need to be above the threshold in the finished plan?"
- Marek Miltner (PangeAI), 15:36, answered Asheral: "The limits are on input. Basically: take a location fulfilling requirements -> assume worst scenario -> create adaptation"
- brittanyperera (PangeAI), 15:42, answered Luca: "The attention to detail is excellent. It's your utopia so it's your call- as in, if you know that flood warnings are already available in the city or you build a weather station/facility that gives you said warnings, then there's your time window for a lockdown. But also, if it's somewhere susceptible to flash floods with little to no warning, ideally you're infrastructure would be prepared for that"
- Fxx1400 (a participant), 16:56, asked: "Two quick scoring questions: If a hazard zone covers 100 % of a city's residents (e.g. earthquake shaking ≥ 0.1 g at 5 km resolution), nobody can be moved out of it inside the boundary. Is that hazard scored as neutral? For save_shapes: should built_m2 be the building footprint (like the GHSL baseline in check_city) or the total floor area?"
- brittanyperera (PangeAI), 17:10, answered: "Not for quake. We score it through liquefaction, and you can still keep people out of those zones (but let me know if that's not the case for your location). It's only neutral if check_city flags it city_wide and there's nothing finer to compare, like heat. Footprint would be the same as the GHSL number. If you want to show floors add them as another property is my recommendation"
- Asheral (a participant), 17:20, asked: "Two quick questions about the +10 bonus model: The brief says the model spots things 'from satellite images alone'. Do aerial orthophotos count as satellite imagery or does it have to be actual satellite data like Sentinel-2? How do you pick the 10 finds you check: at random from everything the model outputs, or from a sample we provide? And is it one point per correct find? That decides whether we should report fewer but very sure finds, or as many as possible."
- brittanyperera (PangeAI), 17:29, answered: "any aerial photos work just fine - the points are based on whether a team is able to gain analysis from imagery alone, so dont worry about it being satellites specifically" and "We pick 10 at random from everything it finds in the zone 1 point per correct find. will also want to see how it was done in the github repo"
- brittanyperera (PangeAI), 17:36: "a functioning vision model is understandably hard to accomplish in a short amount of time, so an attempt at a good vision model is better than none. no points will be deducted if you submit something that isn't quite perfect. potentially points up for grabs for producing and testing it out in the first place, depending on how difficult this ends up being in the time-frame"
- Fxx1400 (a participant), 17:48, asked: "When we save planned districts with save_shapes, does Geoffrey count residents in a hazard zone from our residents attribute, or from the 2025 population layer? Is the wildfire zone fixed to the WUI 2020 map in the toolkit, or can firebreaks / non-flammable buffers in our plan change it in Geoffrey's re-run?"
- brittanyperera (PangeAI), 17:55, answered: "Geoffrey uses your residents attribute, scaled by how much of each district is in the zone" and "The wildfire zone in the re-run is fixed (WUI 2020 + 2017-24 burns), so firebreaks won't change that number by default. But you can still make the case for them separately with your own data and your working, and we'll weigh it in. Just factor in that clearing vegetation could hit your Sustainable score and biodiversity, so worth weighing the trade off"
- Fxx1400 (a participant), 18:16, asked whether `save_shapes` must cover the whole city or only changed areas (and whether an emptied area needs a shape with residents = 0), and whether Hazard-proof is graded by how many fewer people and buildings are in each zone or "fewer than today in every hazard" is enough
- brittanyperera (PangeAI), 18:21, answered: "Save the whole city, unchanged bits included, since we check everyone's still housed by adding up residents across your shapes. Emptied areas you can just leave out" and "Hazard-proof is scored hazard by hazard: you get points for each one where fewer people and buildings are in the zone than today no points for where it stays the same, and if your changes make any hazard exposure greater elsewhere, that would impact you're score too."
- brittanyperera (PangeAI), 18:22 and 18:44, to a question not in the paste: "asking our design guy on this one, will let you know asap", then "go for it - PangeAI logo and intro still needed but otherwise, you're good to go on video flair"
- Asheral (a participant), 18:44, asked whether a team can only swap tiles in a flood or influence which tiles are affected, and how a tile can be "improved" for Flair
- brittanyperera (PangeAI), 18:52, answered: "No tiles to swap- conditions are just that he flood zones are fixed from the data, so what you can either control is where people and buildings go and keep them out of the zones." and "OR you could get flood defences involved- they won't change the re-run numbers since the zones are fixed but you can make the case with data: eg build a barrier show it's taller than the worst-case water level in the toolkit, or some defence that could change where water goes. this is just guidance/suggestion btw, you're free to get creative with it"
- brittanyperera (PangeAI), 18:54: "and flair isnt an upgrade mechanic,  just your spin on the challenge: creativity, going above the bare minimum, presentation, cool out-of-the-box ideas"
- Asheral (a participant), 19:02, asked whether Flair can only be urban redesign or new things can be added, and whether there is a tool for it or Claude can add it to the video
- brittanyperera (PangeAI), 19:08, answered: "don't feel too restricted by what you cant do - as long as you stick to the locks and meet the overall goals, you're good." and "You can add new stuff (urban redesign is encouraged) the toolkit just doesn't build it for you. Its tools read the data and save your shapes as shapes with save_shapes, check where they sit with read_sites. feel free to get claude to build them into the 3d twin, but should show justification either in the code or the video that it makes sense, doesnt cause crazy hazard exposure and either adds benefit or is just a cool addition to your utopia." and "it's super fine for Claude to build them into your 3D twin. The video is a recording of that twin, so add things to the twin, not just the video"
- Ali (a participant), 19:23, asked whether the final plan should be saved with `save_shapes` (whole city, `residents` and `built_m2` per shape) for Geoffrey to re-score, and where the shapes ref goes for judging, the README or elsewhere
- brittanyperera (PangeAI), 19:48, answered: "Yes, save the whole plan with save_shapes, residents + built_m2 on each home shape" and "Put the ref(s) in your README, with the GeoJSON of the shapes committed in the repo too plus your team/org name so we can find your calls"
- brittanyperera (PangeAI), 20:17: signing off; "there'll be another PangeAI engineer on the session in around 45 minutes and then for the rest of the hack for any more questions"

Settled by 15:36: the two-hazard lock is checked on today's city, the input. A plan that clears a zone to 0 residents does not break it. Settled by 15:42: warning time is ours to design, when we cite an existing warning source or build one (a weather station, a forecast facility); where a hazard comes without warning, the infrastructure itself has to hold.

Settled by 17:10: quake is scored through liquefaction, so the liquefaction row must fall; a hazard is neutral only when `check_city` flags it `city_wide` with nothing finer to compare (heat). `built_m2` in `save_shapes` is the footprint, floors go in a separate property. Settled by 17:29: the bonus is 10 finds drawn at random from everything the model reports in the zone, 1 point per correct find, so every reported find must be one we are sure of, and the method must be readable in the repo. Our reading: a short list of high-confidence finds scores better than a long one (#i49). Settled by 17:36: an imperfect model loses no points, and building and testing one may earn points on its own, so the backtests and the stated limits in the model card count; "potentially" is their word, not a promise. Settled by 17:55: the re-run counts the `residents` attribute of our saved districts, scaled by the share of each district inside the zone, so the design must be handed in as `save_shapes` districts with residents, and a district that straddles a zone edge counts in part. The wildfire zone is fixed in the re-run; a firebreak does not change the count, it can only be argued separately with own data, and clearing vegetation may cost Sustainable points. Our reading: for wildfire, only moving out of the zone lowers the scored number; this is the first organiser statement on a defence in place, and it says "weighed in", not counted.

Settled by 18:21: the `save_shapes` hand-in covers the whole city, unchanged districts included, because the judges sum `residents` over our shapes to check everyone is still housed; an emptied area is simply left out. Hazard-proof is scored per hazard: a hazard earns points only if fewer people and buildings sit in its zone than today, none if unchanged, and a rise in any hazard's exposure costs points. Our reading: the "fewer people **and** buildings" wording means `built_m2` in each zone must fall too, not only residents, and a move that empties one zone into another must not raise the second. Settled by 18:52: flood zones are fixed in the re-run like the wildfire zone; defences do not change the numbers but may be argued with data, for example a barrier taller than the toolkit's worst-case water level. At 18:44 the organisers allowed own film styling ("video flair") as long as the PangeAI logo and intro stay; the question it answers is not in the paste, so what exactly was allowed is a hypothesis.

Settled by 18:54 and 19:08: Flair is not a mechanic the toolkit scores but the judges' view of creativity, going beyond the minimum, presentation and new ideas. New things (parks, barriers, buildings, systems) may be added; the toolkit does not build them, it only reads data, stores shapes (`save_shapes`) and checks where they sit (`read_sites`). Claude may build them into the 3D twin, and each needs a justification in the code or the film: it makes sense, it does not add hazard exposure, it adds a benefit or is simply a good addition. The film is a recording of the twin, so anything shown in the film must exist in the twin. Settled by 19:48: the hand-in is the whole plan saved with `save_shapes`, `residents` and `built_m2` on every home shape; the README carries the ref(s), the GeoJSON of the same shapes is committed in the repo, and the README names our team and PangeAI organisation so the judges can find our tool calls.

Our reading of 15:32 and 15:33: the repository is assessed by PangeAI's own agent, Geoffrey, so what counts is what an agent can read and re-run from the repo (files, numbers, receipts), not only the film. Every hazard the data holds for the city is taken at its worst case, with no warning time promised. Whether we can reach Geoffrey ourselves and what it checks: [research/pangeai-mcp-playground.md](research/pangeai-mcp-playground.md).

Checked against the live server: it lists 20 tools; the 8 of the brief are all there, the other 12 belong to the PangeAI product ([research/pangeai-mcp.md](research/pangeai-mcp.md)). Our reading of Marek's answer: rework the existing city rather than a blank slate, which fits the score being measured against today's city. It does not answer the two questions below about defences and boroughs.

## Open questions

| Question | Who is asked |
|---|---|
| How the repo link is sent to the organisers | Organisers; the brief says they will tell us |
| Whether our track assignment is confirmed (ranking submitted around 13:35 PT) | Felix, on the hackathon website |
| Whether a private repo is accepted or it must be public for the judges | Organisers, to be asked by a human |
| Whether a defence in place (a dike, a retrofit) counts towards Hazard-proof, or only where people and buildings are. PangeAI's product agent first scored it, then said it does not count under a fixed-zone overlay ([research/geoffrey-interview.md](research/geoffrey-interview.md)); not the judges' word | Organisers, to be asked by a human |
| Whether a borough of a larger city may be the "city" | Organisers, to be asked by a human |
