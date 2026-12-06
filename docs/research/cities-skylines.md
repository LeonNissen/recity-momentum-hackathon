# Cities: Skylines: what to take from it

Web research, 5 December 2026. Question from the team: can we use Cities: Skylines to build the 3D twin or as a benchmark, and what can we learn from how the game models disasters? Points marked "not verified" could not be checked against a primary source.

## Recommendation

1. **Do not automate the game.** Cities: Skylines 2 is Windows-only; on a Mac it only runs through a Wine wrapper. The one bridge that can actually build a city (for Cities: Skylines 1) ships Windows scripts and needs a C# build. That eats the weekend.
2. **Take the mechanics as a design checklist:** shelter coverage, evacuation routes, early-warning lead time, response units, redundancy.
3. **Borrow the visual language for the film:** top-down city, hazard overlays, shelter-radius circles, evacuation arrows, a before and after of the hazard switch.
4. **If an agent should place infrastructure, use our own grid model** with a real hazard layer (for example a flood depth raster) and score it. Micropolis is the open-source fallback.
5. The game's numbers are abstractions. The real city has to rest on real hazard data.

## How the games model disasters

### Cities: Skylines 1, Natural Disasters DLC

Hazards: earthquake, thunderstorm, tsunami, forest fire, tornado, sinkhole, meteor ([Steam](https://store.steampowered.com/app/515191)).

Mechanics ([review](https://wccftech.com/review/cities-skylines-natural-disasters-review/)):

- Effects cascade: a meteor off the coast causes a tsunami; a dammed river floods upstream
- Shelters house displaced residents; people walk there or shelters send buses, which traffic slows
- Broadcast towers tell residents to evacuate
- Disaster response units clear rubble so buildings can be rebuilt
- Helicopters bypass congested roads

Building stats from a fan wiki, may be out of date ([source](https://wiki.biligame.com/csl/%E7%81%BE%E9%9A%BE%E6%95%91%E6%8F%B4%E6%9C%8D%E5%8A%A1)):

| Building | Capacity or effect |
|---|---|
| Small shelter | 1,000 people, 5 evacuation buses |
| Large shelter | 10,000 people, 10 evacuation buses |
| Weather radar | Forecast lead time 4 days at 50% budget, 14 at 100%, 18 at 150% |
| Earthquake sensor | Range 500 m at 50% budget, 2,000 m at 100%, 2,500 m at 150% |
| Tsunami buoy | Sensitivity 40 m at 50% budget, 10 m at 100% |
| Disaster response unit | 10 rescue trucks, 3 rescue helicopters |

Shelters stocking food, water and batteries: not verified (search snippet only).

### Cities: Skylines 2

Only three disasters: forest fire, hail storm, tornado ([Paradox](https://www.paradoxinteractive.com/games/cities-skylines-ii/features/climate-seasons)). No official flood disaster found.

- Firewatch towers cut fire probability and response time
- Fire helicopters cover areas without road access
- Large shelters send evacuation buses that prioritise schools, clinics and hospitals
- An early disaster warning system alerts citizens earlier
- Traffic accidents slow emergency response

## Design rules worth carrying over

| Rule | Game abstraction or real practice |
|---|---|
| Shelters within quick reach of residents, sized for the population nearby | Real practice; the fixed capacities are game numbers |
| Several evacuation routes, because congestion slows rescue | Real practice |
| Early warning buys lead time | Real practice; lead time scaling with budget is a game abstraction |
| Air access for areas roads cannot reach | Real practice |
| Hospitals, fire and rescue in place before the event, prioritised in evacuation | Real practice |
| Do not build where water collects | Real practice |

The "real practice" column is general knowledge, not sourced in this research.

## Can an agent drive the game today?

| Option | What it does | Last push | Setup | macOS |
|---|---|---|---|---|
| [mayor-modder/Cities2-MCP](https://github.com/mayor-modder/Cities2-MCP) | MCP and agent skills for wiki search, the in-game encyclopedia and mod scaffolding. Does not control a running city. 13 stars, Python. Probably the repo the team saw | 2026-11-11 | about 1 h | not stated |
| [Sunwood-ai-labs/cities-skylines1-agent-skill](https://github.com/Sunwood-ai-labs/cities-skylines1-agent-skill) | Mod plus skill with a localhost HTTP bridge: reads state, builds roads, sets zones, places buildings, saves. 10 stars, C# | 2026-11-17 | 3 to 6 h (estimate) | Windows scripts only; the game itself has a Mac build, bridge on Mac not verified |
| [CitiesSkylinesModding/agents-plugins](https://github.com/CitiesSkylinesModding/agents-plugins) | Attaches to a running Cities: Skylines 2 through the Mono debugger; reads and writes game state, takes screenshots. 10 stars | 2026-12-03 | 4+ h | Windows or Linux only |

No reinforcement-learning environment or benchmark built on Cities: Skylines was found.

## Open alternatives

| Tool | What it models | Hazards |
|---|---|---|
| Micropolis ([C](https://github.com/SimHacker/micropolis), [JS](https://github.com/graememcc/micropolisJS)) | Open-source SimCity: zones, power, traffic, crime. Has an RL wrapper ([gym-city](https://arxiv.org/pdf/2002.03896)) | Fire, flood, earthquake (from memory, not verified) |
| [CityFlow](https://github.com/cityflow-project/CityFlow) | Traffic, multi-agent RL | None |
| [CityLearn](https://github.com/citylearn-project/CityLearn) | Building energy and demand response, RL | None |
| [CityBench](https://arxiv.org/html/2406.13945v3) | LLMs on urban tasks, on a city simulator | None found |
| [CityPlanner](https://arxiv.org/pdf/2609.09578) | Planning agent evaluated on OpenStreetMap tiles | None found |
| [USTBench](https://arxiv.org/html/2505.17572v1) | LLMs as urban agents in an interactive city | None found |
