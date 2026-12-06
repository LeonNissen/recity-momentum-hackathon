# PangeAI challenge website: fresh capture, 6 December 2026

Website as of 6 December, captured without signing in. The two original entry URLs were fetched afresh with curl (HTTP 302 then 200), then rendered in the shared Chrome DevTools browser, in this session's own background tabs. All created tabs were closed. The public hackathon sign-up was also read in a fresh isolated browser context; no forms were filled or submitted, and no sign-in was performed. A first shared-profile read redirected to onboarding and yielded no content; it is not used as public evidence

| Source | Served URL | Browser capture (UTC; PT = UTC−8) |
|---|---|---|
| Brief/toolkit | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/ | 2026-12-06T08:12:03.346Z |
| Deck, seven sections | https://show.pangeai.com/utopia-vs-the-earth/_v9-a0306c32/#1 | 2026-12-06T08:12:05.773Z |
| Sign-up, public isolated context | https://app.pangeai.com/hackathon?code=tum-hackathon-2026 | 2026-12-06T08:13:19.093Z |

Data version printed by the brief: **2026-11-30c**. The deck states no separate data version. This is the website version, not the newer live MCP data version recorded in existing repository receipts

## Comparison proof

The brief is identical line by line to the `Brief and toolkit` fenced text in [the 5 December capture](pangeai-challenge-site.md), after removing only outer whitespace. The seven slide paragraphs are identical after collapsing whitespace because the old record flattened each section into one paragraph. No wording, punctuation or number changed

- Brief: 550 lines, 18770 characters, SHA-256 `3b86e177dd0f374d33f30cf008357c1f1c7b0373e728e80c7011d417e711fe6d` for both old and new
- Slide 1: old/new collapsed-text SHA-256 `0258510e8fe486f8cecb40d506a7cff79ef9fbab35d88a487bf154bf2558142e`
- Slide 2: old/new collapsed-text SHA-256 `944bd14c460782ef59b1e160032c8daa254d609fba9edfb48faea6ade05400e7`
- Slide 3: old/new collapsed-text SHA-256 `4a7d227db0f7c3ba44e9575dce222a355fa14ae3844586ebdd68598f89bd00bf`
- Slide 4: old/new collapsed-text SHA-256 `6ad4253eebbe318017010292e6c34efb5c3f0ca87e31088d2cc96d6b8c37b1bf`
- Slide 5: old/new collapsed-text SHA-256 `dc7d40daf11a179c686e302a7acbccac6a7321021dcd465207e2ae4dc9cdca1e`
- Slide 6: old/new collapsed-text SHA-256 `37df01fc823174efcebeebac7190641fd205c58bc4fa7209bb5d754a4f305dfb`
- Slide 7: old/new collapsed-text SHA-256 `086793d2c477abbdc434d7b2844c6773996e25d10b252a8f9ad4b6c4b40bb379`

## Links followed and scope

Every brief link concerning rules, judging, hand-in and film is an in-page anchor; its full target text is below. The only external hyperlink in the brief is the hackathon sign-up. The deck links back to the brief. Neither page links to Luma; the independently identified matching event was nevertheless recaptured at https://luma.com/0qlwf7ti (see [new Luma capture](luma-event-page-2026-12-06.md)). No separate public submission/rubric/film rules URL appears in either page

| Anchor text | Resolved target |
|---|---|
| (logo/hidden action) | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#top |
| Challenge | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#challenge |
| Get set up | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#setup |
| Judging | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#judging |
| Toolkit | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#guide |
| Hand in | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#enter |
| The minimum utopia | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#minimum |
| The locks | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#locks |
| How it works | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#how |
| The 8 tools | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#tools |
| The data | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#data |
| Rules of thumb | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#rules |
| When a tool says no | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#no |
| Make your film | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#video |
| Sign up for the hackathon | https://app.pangeai.com/hackathon?code=tum-hackathon-2026 |
| Contents | https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/#contents |
| show.pangeai.com/hackathon-brief | https://show.pangeai.com/hackathon-brief/ |
| participation agreement | https://pangeai.notion.site/Hackathon-Participation-Agreement-and-Consent-42b58bd654ef81e8b71be54e0de0172e |
| Sign in | https://app.pangeai.com/login |
| Terms of Service | https://pangeai.notion.site/terms-of-service |
| Privacy Policy | https://pangeai.notion.site/privacy-policy |
| Help Center | https://intercom.help/pangeai/en |

The install command names the public film plugin repository, so its README was also read: [PangeAI-Inc/demoreel](https://github.com/PangeAI-Inc/demoreel), HEAD `1bd9ac85cd2761cb328175e3b32bed874f004e0d`. That README describes a music library and optional paid generated music, whereas the unchanged brief says to bring a track and that it will not pick or make music. This is a documentation discrepancy, not a verified change to the judging requirements; no plugin README was preserved in the 5 December baseline. No paid service was invoked

## Brief and toolkit, verbatim rendered text

```text
Challenge
Get set up
Judging
Toolkit
Hand in
A hackathon at the TUM.ai Summit (MomenTUM)
Build Hard
or Die Trying

Utopia vs the Earth

You have total control over a city.
The Earth has other plans.

Unlimited money, zero committees. Pick a city anywhere on Earth and turn it into the place everyone wants to live. Every project has to survive the real Earth, and you have to prove it.

You hand in one GitHub repo: code, data, digital twin and a one-minute film. Judges get only what is in the repo or linked from it.

Read the brief
Get set up
Where
Antler HQ
On this page
The brief
The challenge
The minimum utopia
The locks
Get set up
How you are judged
What you hand in
one GitHub repo: code, data, twin, film
The toolkit
How it works
The 8 tools
The data
Rules of thumb
When a tool says no
Make your film
Think SimCity, except the planet has a veto.

Your team gets its own Claude, wired into the PangeAI toolkit of global Earth data.

1
Pick a city
Anywhere on Earth, with at least 100,000 people and at least two real hazards in our data.
2
Read its Earth
Floods, quakes, landslides, fire, heat, sun and wind, all from the toolkit.
3
Design the utopia
Every project goes where the numbers allow it.
4
Build its digital twin
A 3D city you can fly through and click.
5
The Earth's turn
Switch on each worst case and show what still stands.
Our utopia is the minimum

What counts as safe is set by the Earth's data. Your team does not get a say.

01
Hazard-proof

What can happen, will happen. Is your city prepared for every possible situation?

02
Smart

The city runs on what its place gives it.

Sun, wind and the grid, sized for the hottest projected cooling demand.
Transit and roads where people actually live.
Shade, trees and water where the heat lands.
Shelters and routes out on safe ground, close to the people who need them.
03
Sustainable

Clean power where the sun and wind are strongest, and land kept green.

04
Everyone stays

The population is fixed. Your utopia houses everyone who already lives there.

The locks
No wriggling out

Break a lock and that project scores nothing.

Everyone stays

Nobody is moved out. Today's population, all housed in your city.

Worst case only

Each hazard at the worst our data holds: the 1-in-500-year river flood, the 1-in-1000-year storm tide, 2100 sea level, 2041-2060 heat on the high-emissions scenario, and the quake, landslide and liquefaction maps.

100,000 people

At least that many, and at least two real hazards in our data. Pick a city that fights back.

The whole planet, ready to query

Your team's own Claude, connected to the PangeAI toolkit: global hazard, climate, people, infrastructure and land data. Any city works.

1
Sign up with the hackathon link

Use Google, Microsoft or email. The normal PangeAI sign-up will not let you in.

Sign up for the hackathon
2
Connect your agent

In Claude, or the agent of your choice, add a custom connector and paste this URL. It sends you to PangeAI to sign in: click Accept, and the toolkit is in your chat. To check, ask Claude which data layers it can use.

https://mcp.pangeai.com/mcp
Copy

Every tool and data layer, with its limits, and how to make your film, is further down this page.

Go to the toolkit
How you are judged
100
points
+10
bonus for your own model
30
15
15
40
+10
Hazard-proof
Smart
Sustainable
Flair
Bonus
30
Hazard-proof

Fewer people and buildings in harm's way than today's city in each worst case, hazard by hazard. We re-run it with our tools.

15
Smart

Each system (power, transport, shade, shelters) cites the numbers that place it. We re-check five.

15
Sustainable

Clean power sited on the solar and wind atlases, and land kept green or carbon-rich against today (land cover, biomass, soil carbon).

40
Flair

Creativity, looks, the flythrough, and the utopia features added beyond the minimum, each passing the same checks.

Judges get only your GitHub repo and what it links to. If it is not there, it is not judged.

We re-run five random numbers from your call log. One made-up number zeroes that category.

A project that breaks a lock scores nothing.

Your twin has to open and play the worst cases to be judged.

At judging you fly us through your twin for 3 minutes. Finish with the worst cases switched on.

Numbers from your own data count when your log shows the source and the step.

Use Claude as much as you like. Be ready to say why a project sits where it does.

+10
Bonus for your own model

Train a model that spots what already stands in a hazard zone from satellite images alone: buildings, building sites, parks, liveable areas. The zone can be today's, a possible one, or a worst case.

Bring your own imagery, or pull a free 10 m scene with our scene finder. We check 10 of its finds by eye against the imagery and our hazard layers. Up to 10 points on top of the 100.

What you hand in

One GitHub repo. Judges get only what is in it or linked from it, and everything is judged inside your city boundary.

01
Your code

Your team's GitHub repo

Everything goes in one GitHub repo, with a README that points to each part. The organisers will tell you how to send them the link.

02
Your data

Same GitHub repo

Commit the data files you made or used, plus your city boundary and your tool-call log. The numbers behind each project go here too, every one with its receipt.

03
Your digital twin

Same GitHub repo

A 3D city you can fly through and click. Every project opens to its numbers, and every worst case switches on. At judging you fly us through it for 3 minutes and finish with the worst cases on.

04
Your film

Same GitHub repo

A one-minute film of your twin in action, made with demoreel (see Make your film). Commit it to the repo as a zipped MP4, or put a YouTube link in the README.

Before you hand in, check your repo has
Your code
Your data, city boundary and tool-call log
Your digital twin
Your film: a zipped MP4, or a YouTube link in the README
A README that points to each of these

If it is not in the repo or linked from it, the judges do not see it.

The toolkit
Every tool, every layer

8 tools and 40 data layers inside your Claude. 35 layers are live; 5 are coming.

How it works

You ask Claude in plain words. It picks the tool and fills in the inputs.

Ask Claude

Claude calls one of the 8 tools for you. Each call gets up to 45 seconds.

Get an answer with a receipt

Every finished answer carries a receipt. Keep it with the number it backs.

receipt (call_id)
"Call again" means still working

A big job stops at 45 seconds and says "call again with the same arguments". Do that; the tool carries on where it stopped. No receipt until it finishes.

Save files straight away

Maps and feature files come as download links that expire about 5 minutes after the reply.

GeoTIFF · GeoJSON
Refs. find_place and save_shapes give you a ref, a short key for a saved boundary or set of shapes. The other tools take it as input.
Areas for the two export tools are a box, a point with a radius up to 50 km, or a ref.
The 8 tools

In the order a team tends to use them.

01
find_place

Turns a place name into a saved city boundary.

ASK
"Find the boundary of Lagos and save it."
YOU GET
A ref for the boundary, its area in km2 and a small outline.
LIMITS
One match per call. Wrong place? Ask again with the country or admin level (2 country, 4 state or region, 5 to 10 districts and cities).
Warns when the area is over 10,000 km2, the check_city limit.
02
save_shapes

Saves your own points, lines and polygons, such as a city core or project sites.

ASK
"Save our urban core and the 12 shelter sites as one set."
YOU GET
One ref, the number of features and their total area.
LIMITS
1 to 50 features and 2,000 vertices per call. Add more to the same set with append_to; it returns a new ref.
residents and built_m2 on a feature must be numbers of 0 or more. Each id once.
03
check_city

Scores your city boundary against the locks.

ASK
"Check our boundary against the locks."
YOU GET
Residents in 2025; one row per hazard with residents and buildings in its zone; pass or fail on the residents and hazard locks; green cover and carbon today; coastal flood inputs.
LIMITS
Boundary up to 10,000 km2 and 64 grid tiles.
Passes with 100,000 residents and 2 hazards. Nested zones count once (quake shaking and liquefaction count as one).
A big city may reply "call again".
04
read_sites

Reads data values and hazard exposure at each of your sites, and the distance to nearby features.

ASK
"For our shelter sites, read river flood depth, slope and the distance to the nearest substation."
YOU GET
Per site, a value for each layer, residents and buildings in each hazard zone, and whether it sits outside your boundary.
LIMITS
Up to 50 sites and 10 layers per call. The next call carries on from next_offset.
Each polygon up to 10,000 km2; all sites together up to 64 grid tiles.
Distances to railways, substations, power lines, power plants, waterways and protected areas.
05
export_grid

Makes a GeoTIFF map file of up to 10 layers over an area, for your twin or your own analysis.

ASK
"Export river flood depth and population over our boundary at 100 m."
YOU GET
A GeoTIFF link: one band per layer, one per class for class layers, plus an in-zone band for hazards.
LIMITS
Cell size 10 to 1000 m, snapped to 10, 20, 50, 100, 200, 500 or 1000.
Up to 1,000,000 cells (16,000,000 across all bands) and 64 grid tiles.
Grid layers only. Buildings, roads and other features go through export_features.
06
export_features

Makes a GeoJSON file of buildings, roads, railways, substations, power lines, power plants, waterways or protected areas.

ASK
"Export every building in our boundary as GeoJSON."
YOU GET
A GeoJSON link and the feature count.
LIMITS
Area up to 2,500 km2 and up to 150,000 features.
Too big comes back split into 4 smaller areas. Export each one.
A big export keeps building after the reply. Call again in about 10 seconds.
07
find_scenes

Finds the clearest Sentinel-2 satellite scene at a point, for the bonus model.

ASK
"Find the clearest Sentinel-2 scene over central Lagos in 2024."
YOU GET
A link to the 10 m colour image, its date and its footprint.
LIMITS
A date range of up to 10 years, starting no later than today.
Under 60 % cloud. The whole scene comes back; clip it yourself.
A plain image URL, not one of the 5-minute download links.
08
list_layers

Shows every data layer, its unit and resolution, and whether it is live.

ASK
"List the hazard layers and when a place counts as in each zone."
YOU GET
One row per layer: unit, resolution, years, the zone rule for hazards, and live or coming.
LIMITS
Filter by theme: hazard, people, land, energy, climate, infrastructure or imagery.
The data

40 layers in 7 themes. Resolution is at the equator. Ask for any of them in plain words; the short name under each is what the tools call it.

Heat and cooling are about 28 km, so they set the city's climate, not one street's. Liquefaction and landslide are 1 km classes. There is no live traffic or sensor data. Say where your plan hits these limits; it counts toward proof.

Hazard
11 layers, all live
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
River flood, 1 in 500
flood_river
	Flood depth in the 1-in-500-year river flood	m, 90 m	JRC global river flood hazard v2.1
River flood, 1 in 100
flood_river_rp100
	Flood depth in the 1-in-100-year river flood	m, 90 m	JRC global river flood hazard v2.1
River flood, 1 in 10
flood_river_rp10
	Flood depth in the 1-in-10-year river flood	m, 90 m	JRC global river flood hazard v2.1
Coastal flood
flood_coast
	Flood depth from storm tide plus sea-level rise, 2100	m, 30 m	Built from Copernicus GLO-30 DEM, COAST-RP and IPCC AR6
Sea-level rise
sea_level_2100
	How far the sea rises by 2100	m	IPCC AR6 projections (Garner et al.)
Storm tide
storm_tide_rp1000
	The 1-in-1000-year storm tide	m	COAST-RP (4TU.ResearchData)
Earthquake shaking
quake_pga
	Peak ground acceleration, 475-year return period	g, 5 km	GEM Global Seismic Hazard Map 2023
Liquefaction
liquefaction
	How likely the ground is to liquefy	class, 1 km	Zorn and Koks
Landslide
landslide
	How likely the ground is to slide	class, 1 km	NASA (Stanley and Kirschbaum)
Wildfire
wildfire
	Where homes meet wildland (2020) and recent burns (2017 to 2024)	class, 10 m	Global WUI 2020 (Schug et al.); NASA MODIS
Scorching days
hot_days
	Days a year above 35 C, 2041 to 2060	days a year, about 28 km	NASA NEX-GDDP-CMIP6
People
4 layers, 2 live, 2 coming
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Population
population
	Residents in 2025	people per hectare, 100 m	JRC GHSL
Built-up surface
built_surface
	Built-up surface in 2025	m2 per hectare, 100 m	JRC GHSL
Night lightsCOMING
night_lights
	Night lights, 2024	500 m	Colorado School of Mines EOG (VIIRS)
Travel timeCOMING
travel_time
	Travel time to services		
Land
8 layers, 7 live, 1 coming
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Land cover
land_cover
	Land cover type, 2021	class, 10 m	ESA WorldCover 2021
Tree height
tree_height
	Tree canopy height, 2020	m, 10 m	ETH Zurich
Greenness
greenness
	How green the land is (NDVI), 2024	NDVI, 250 m	NASA MODIS
Surface water
water_occurrence
	Share of months with water, 1984 to 2021	%, 30 m	JRC Global Surface Water
Elevation
elevation
	Ground height	m, 30 m	Copernicus DEM GLO-30
Slope
slope
	Ground slope	degrees, 30 m	From Copernicus DEM GLO-30
Biomass carbon
biomass
	Carbon in living plants above ground, 2010	Mg C (tonnes of carbon) per hectare, 300 m	NASA ORNL DAAC (Spawn and Gibbs)
Soil carbonCOMING
soil_carbon
	Carbon in the soil	250 m	OpenLandMap
Energy
4 layers, all live
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Solar yield
solar_pvout
	Power a solar panel makes, long-term average	kWh per kWp a day, 1 km	Global Solar Atlas 2.0
Sunshine
solar_ghi
	Sunshine on flat ground (GHI), long-term average	kWh per m2 a day, 250 m	Global Solar Atlas 2.0
Wind speed
wind_speed_100m
	Wind speed 100 m up, long-term average	m/s, 1 km	Global Wind Atlas 3
Wind power
wind_power_100m
	Wind power density 100 m up, long-term average	W/m2, 1 km	Global Wind Atlas 3
Climate
3 layers, 1 live, 2 coming
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Cooling demand
cooling_degree_days
	Cooling degree days, 2041 to 2060	degree days a year (base 18 C), about 28 km	NASA NEX-GDDP-CMIP6
Street heatCOMING
street_heat
	Heat at street level		
Air qualityCOMING
air_quality
	Air quality		
Infrastructure
9 layers, all live
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Buildings
buildings
	Building footprints, with height	features	Overture Maps, OpenStreetMap
Building height
building_height_100m
	Building height on a 100 m grid, 2018	m, 100 m	JRC GHSL
Roads
roads
	Roads	features	Overture Maps, OpenStreetMap
Railways
railways
	Railways	features	Overture Maps, OpenStreetMap
Substations
substations
	Electricity substations	features	Overture Maps, OpenStreetMap
Power lines
power_lines
	Power lines, with voltage	kV	Overture Maps, OpenStreetMap
Power plants
power_plants
	Power plants, with capacity	MW	WRI Global Power Plant Database
Waterways
waterways
	Rivers and canals	features	Overture Maps, OpenStreetMap
Protected areas
protected_areas
	Protected areas	features	Overture Maps, OpenStreetMap
Imagery
1 layer, live
LAYER	WHAT IT MEASURES	UNIT, RESOLUTION	SOURCE
Satellite scenes
scene
	True-colour Sentinel-2 images from 2017 on, through find_scenes	RGB, 10 m	Copernicus Sentinel-2 via Earth Search
Rules of thumb
Keep every receipt (call_id). Judges re-run five random numbers from your call log. Only finished answers have one.
One made-up number zeroes that category. Numbers from your own data count when your log shows the source and the step.
Download files at once. Links expire about 5 minutes after the reply.
"Call again" means it is still working. Same inputs; it carries on from where it stopped. Asking sooner does not speed it up.
When a tool says no, it says why and what to try. An area too large for export_features comes back split into 4 smaller areas.
Residents in a zone come from the 2025 population layer at 100 m, counting only the part of each cell inside both your shape and the hazard zone.
A hazard counts toward the lock when at least 10,000 residents, or 5 % of the city if that is fewer, live in its zone.
The toolkit is the yardstick. If your own data disagrees, show both and say why.
When a tool says no
WHAT IT SAYS	WHY	WHAT TO DO
Area too large	Over 10,000 km2 or 64 grid tiles for check_city and read_sites; over 64 tiles for export_grid; over 2,500 km2 for export_features.	Save just the urban core with save_shapes. For export_features, export each of the 4 smaller areas it gives back.
Place not found	No match, no boundary at that admin level, or the match is outside the country you gave.	Try another spelling, country or admin level.
Too many features	More than 150,000 features in the area.	Export each of the smaller areas it gives back.
Too many cells	More than 1,000,000 cells, or 16,000,000 across all bands.	Use the cell size and band count it says will fit.
Unknown layer, or not available	A misspelt name, or one of the 5 coming layers.	Use the name it suggests, or check list_layers for what is live.
Busy or timeout	No free slot right now, or a data read ran out of time.	Wait the seconds it gives, then call again.
Make your film

demoreel is a Claude Code plugin from PangeAI. It turns your project into a one-minute film: PangeAI intro, your project in action, your team, PangeAI outro.

Install it

In a terminal, once per machine.

claude plugin install demoreel --marketplace PangeAI-Inc/demoreel
Ask Claude

Inside your project's folder, say "make a video of our hackathon project".

Agree the storyboard

It drafts the beats and timings first, then records your app in action and cuts the clean seconds.

Get the film

One 60-second MP4, 1920x1080, with captions and your music.

MP4
It asks for your project name and team, one sentence on what it does, where it runs (URL or repo) and one music track of 60 seconds or longer. Bring the track; it will not pick or make music for you.
It needs ffmpeg, Node.js with npx and Python 3. Tested on macOS.
Hand it in in your team's GitHub repo: commit the MP4 zipped, or upload it to YouTube and put the link in the repo's README. Judges get only what is in the repo or linked from it.
Start early. A 3D twin records slowly: in our test, 9 seconds of footage took about 10 minutes, with no progress shown. Let it finish.
Rewrite every caption. The starter text is a placeholder. Claim only numbers you can back with a receipt.
Record with internet on. A twin that loads its map library from the web will not record offline.

Data version 2026-11-30c

Contents
Build Hard or Die Trying: Utopia vs the Earth, a PangeAI hackathon
```

## Slide deck, all seven sections

The section DOM text is flattened only as in the prior capture; hidden mobile “Swipe up” labels are retained, as in that capture

### Slide 1

Earth General Intelligence. Swipe up

### Slide 2

A hackathon at the TUM.ai Summit (MomenTUM) Build Hardor Die Trying Utopia vs the Earth You have total control over a city.The Earth has other plans. Swipe up

### Slide 3

01Pick any city on Earth.100,000+ people, two real hazards 02Design the place everyone wants to live.Everyone stays. Nobody moves out. 03Build it as a 3D twin you can fly through.Every project opens to its numbers. 04Then the Earth does its worst.Worst case only The challenge A lock. Break one and that project scores nothing.

### Slide 4

The Earth's turn Every hazard at its worst Trigger the worst case River flood1-in-500-year flood Storm tide1-in-1000-year tide Sea level2100 Heat2041-2060, high emissions Quake + liquefactionThe quake and liquefaction maps LandslideThe landslide map Your twin switches each one on. Show us what still stands.

### Slide 5

How you win Our utopia is the minimum. Scored out of 100. 30Hazard-proofReady for every worst case. 15SmartRuns on what its place gives it. 15SustainableClean power, land kept green. 40FlairCreativity, looks, the flythrough, and everything beyond the minimum. +10Your own modelSpots what stands in a hazard zone. At judging, fly us through your twin for 3 minutes. 04[ How you win ]Build Hard or Die Trying | PangeAI

### Slide 6

Your film One ask. A one-minute film. 01Install demoreelA Claude Code plugin from PangeAI. 02Ask your Claude“Make a video of our hackathon project.” 03Get the filmIt records your twin in action and cuts a 60-second film with captions and your music. REC 00:37 / 01:00 Now showingYour twin in action PangeAI introYour twin in actionYour teamPangeAI outro Hand it in inside your GitHub repo: a zipped MP4, or a YouTube link in the README. How to install it is on the brief page.

### Slide 7

Scan for the brief and toolkit show.pangeai.com/hackathon-brief You hand in one GitHub repo. Judges get only what is in it or linked from it. Build Hard or Die Trying

## Public sign-up, verbatim

```text
Join the TUM Hackathon

Create your PangeAI account for the TUM Hackathon 2026

I agree to the participation agreement
Sign in with Google
Sign in with Microsoft

Use your work or school account

OR
Full Name
Email
Password
Confirm Password
Sign up
Already have an account? Sign in
English

By using PangeAI you agree to the Terms of Service, and acknowledge PangeAI's Privacy Policy. Need help? See our Help Center.

Cerro Guachiscota, Camarones, Chile
```

## Linked agreement, public browser read

URL: https://pangeai.notion.site/Hackathon-Participation-Agreement-and-Consent-42b58bd654ef81e8b71be54e0de0172e

Captured: 2026-12-06T08:15:27.610Z. Scrolled through the public page; repeated UI and duplicate lines from overlapping virtualised viewports omitted. This is linked service/participation text, not an additional scored rubric; there is no old full-text capture to date changes

```text
Hackathon Participation Agreement and Consent
Thank you for taking part in a hackathon hosted or co-hosted by PangeAI ("Company"). By creating an account, using the platform or the hackathon tools, or selecting "I agree", you confirm that you have read, understood and agree to the terms below.
1. Participation
Taking part is voluntary. You agree to behave respectfully and to follow all applicable laws. The Company may remove any participant whose conduct is disruptive, unlawful or abusive, or who gets in the way of other participants.
2. Platform access
For the hackathon you get a free PangeAI account with access to the platform and any tools the Company provides for the event. This access is temporary and ends on a date the Company announces. After that date you can no longer sign in or use the tools. The Company may change, limit or withdraw access at any time.
3. Your projects
You keep ownership of everything you create during the hackathon: projects, code, analyses, maps, visualisations, videos and other materials ("Projects").
You give the Company a non-exclusive, worldwide, royalty-free, perpetual licence to use, reproduce, edit, publish and display your Projects for marketing, promotion, public relations and showcasing the hackathon, in any format and through any media channel. This includes any videos, demos or presentations of your Projects.
You confirm that you have the right to share what you submit and that it does not infringe anyone else's rights.
4. Name, photos and video
You consent to the Company using your name, university, team name and project title, and your participation in the hackathon, in marketing materials, social media, presentations and case studies.
Photos, video, screen recordings and audio may be captured during the hackathon. You allow the Company to use, edit, publish and display them, including your likeness, image and voice, for marketing, promotional, educational and public relations purposes. You waive any right to approve the final materials, and you will not be paid for their use.
5. Data and confidentiality
Do not upload confidential, proprietary, regulated or personal information. Use the datasets the Company provides only under the licences stated in the event materials. The Company is not responsible for information you choose to disclose.
6. Company property
The platform, tools, datasets, software, documentation and branding provided by the Company remain the property of the Company or its licensors. Nothing in this Agreement transfers them to you.
7. Acceptable use
You agree not to:
upload unlawful, defamatory, infringing or harmful content;
interfere with or disrupt the platform, or work around its usage limits;
reverse engineer, copy or misuse platform functionality;
share your account, or use the platform for unlawful purposes.
The Company may suspend or end your access if you break these terms.
8. Privacy
Personal information you give when you register and take part may be processed to run the hackathon, contact you afterwards, improve the product and for other legitimate business purposes. This follows applicable privacy laws and the Company's Privacy Policy.
9. Disclaimer
The hackathon, the platform and all materials are provided "as is" and "as available". The Company makes no warranties, express or implied, about the accuracy, completeness, reliability or fitness for a particular purpose of any information, outputs or materials.
10. Limitation of liability
To the maximum extent permitted by law, the Company is not liable for any indirect, incidental, consequential, special, exemplary or punitive damages arising from your participation or your use of the platform.
11. Governing law
This Agreement is governed by the laws of Delaware, without regard to conflict-of-law principles. Disputes fall under the exclusive jurisdiction of the courts located in Delaware.
12. Acceptance
By selecting "I agree" and continuing, I confirm that:
I have read and understood this Agreement and agree to its terms;
I consent to the use of my Projects as described above;
I consent to the use of my name, university and project as described above;
I consent to photos, recording and publication of media as described above.
```

## Linked terms, public browser read

URL: https://pangeai.notion.site/terms-of-service

Captured: 2026-12-06T08:19:04.019Z. Scrolled through the public page; repeated UI and duplicate lines from overlapping virtualised viewports omitted. This is linked service/participation text, not an additional scored rubric; there is no old full-text capture to date changes

```text
Terms of Service
Last updated: 18 February 2026
1. Agreement to Terms
These Terms of Use constitute a legally binding agreement made between you, whether personally or on behalf of an entity ("you") and PangeAI Inc. ("we", "us", or "our"), concerning your access to and use of the website as well as any other media form, media channel, mobile website, or mobile application related, linked, or otherwise connected thereto (collectively, the "Site").
We are registered in California, United States, and have our registered office at 447 Sutter Street, San Francisco, CA 94108, USA.
You agree that by accessing the Site, you have read, understood, and agree to be bound by all of these Terms of Use. If you do not agree with all of these Terms of Use, you are expressly prohibited from using the Site and you must discontinue use immediately.
Supplemental terms and conditions or documents that may be posted on the Site from time to time are hereby expressly incorporated herein by reference. We reserve the right, in our sole discretion, to make changes or modifications to these Terms of Use at any time and for any reason. We will alert you about any changes by updating the “Last updated” date of these Terms of Use, and you waive any right to receive specific notice of each such change.
The information provided on the Site is not intended for distribution to or use by any person or entity in any jurisdiction or country where such distribution or use would be contrary to law or regulation or which would subject us to any registration requirement within such jurisdiction or country.
The Site is not tailored to comply with industry-specific regulations (Health Insurance Portability and Accountability Act (HIPAA), Federal Information Security Management Act (FISMA), etc.), so if your interactions would be subject to such laws, you may not use this Site. You may not use the Site in a way that would violate the Gramm-Leach-Bliley Act (GLBA).
The Site is intended for users who are at least 18 years old. Persons under the age of 18 are not permitted to use or register for the Site.
2. Intellectual Property Rights
Unless otherwise indicated, the Site is our proprietary property and all source code, databases, functionality, software, website designs, audio, video, text, photographs, and graphics on the Site (collectively, the "Content") and the trademarks, service marks, and logos contained therein (the "Marks") are owned or controlled by us or licensed to us, and are protected by copyright and trademark laws and various other intellectual property rights and unfair competition laws of the United States, international copyright laws, and international conventions.
The Content and the Marks are provided on the Site “AS IS” for your information and personal use only. Except as expressly provided in these Terms of Use, no part of the Site and no Content or Marks may be copied, reproduced, aggregated, republished, uploaded, posted, publicly displayed, encoded, translated, transmitted, distributed, sold, licensed, or otherwise exploited for any commercial purpose whatsoever, without our express prior written permission.
Provided that you are eligible to use the Site, you are granted a limited license to access and use the Site and to download or print a copy of any portion of the Content to which you have properly gained access solely for your personal, non-commercial use. We reserve all rights not expressly granted to you in and to the Site, the Content, and the Marks.
3. User Representations
By using the Site, you represent and warrant that:
you have the legal capacity and you agree to comply with these Terms of Use;
you are not a minor in the jurisdiction in which you reside;
you will not access the Site through automated or non-human means, whether through a bot, script, or otherwise;
you will not use the Site for any illegal or unauthorized purpose; and
your use of the Site will not violate any applicable law or regulation.
If you provide any information that is untrue, inaccurate, not current, or incomplete, we have the right to suspend or terminate your account and refuse any and all current or future use of the Site (or any portion thereof).
4. Fees and Payment
We accept the following forms of payment: credit and debit cards through Stripe and also local transfers: ACH and wire in the United States and local IBAN BIC/SWIFT transfers in the EU.
You may be required to purchase or pay a fee to access some of our services. You agree to provide current, complete, and accurate purchase and account information for all purchases made via the Site. You further agree to promptly update account and payment information, including email address, payment method, and payment card expiration date, so that we can complete your transactions and contact you as needed.
We bill you through an online billing account for purchases made via the Site. Sales tax will be added to the price of purchases as deemed required by us. We may change prices at any time. All payments shall be in U.S. dollars.
You agree to pay all charges or fees at the prices then in effect for your purchases, and you authorize us to charge your chosen payment provider for any such amounts upon making your purchase. If your purchase is subject to recurring charges, then you consent to our charging your payment method on a recurring basis without requiring your prior approval for each recurring charge, until you notify us of your cancellation.
We reserve the right to correct any errors or mistakes in pricing, even if we have already requested or received payment. We also reserve the right to refuse any order placed through the Site.
5. Cancellation
You can cancel your subscription at any time by logging into your account or contacting us using the contact information provided below. Your cancellation will take effect at the end of the current paid term.
If you are unsatisfied with our services, please email privacy@pangeai.com or call +1 628 488 2806.
6. Prohibited Activities
You may not access or use the Site for any purpose other than that for which we make the Site available. The Site may not be used in connection with any commercial endeavors except those that are specifically endorsed or approved by us.
As a user of the Site, you agree not to:
Systematically retrieve data or other content from the Site to create or compile, directly or indirectly, a collection, compilation, database, or directory without written permission from us.
Trick, defraud, or mislead us and other users, especially in any attempt to learn sensitive account information such as user passwords.
Circumvent, disable, or otherwise interfere with security-related features of the Site, including features that prevent or restrict the use or copying of any Content or enforce limitations on the use of the Site and/or the Content contained therein.
Disparage, tarnish, or otherwise harm, in our opinion, us and/or the Site.
Use any information obtained from the Site in order to harass, abuse, or harm another person.
Make improper use of our support services or submit false reports of abuse or misconduct.
Use the Site in a manner inconsistent with any applicable laws or regulations.
Engage in unauthorized framing of or linking to the Site.
Upload or transmit (or attempt to upload or to transmit) viruses, Trojan horses, or other material, including excessive use of capital letters and spamming (continuous posting of repetitive text), that interferes with any party’s uninterrupted use and enjoyment of the Site or modifies, impairs, disrupts, alters, or interferes with the use, features, functions, operation, or maintenance of the Site.
Engage in any automated use of the system, such as using scripts to send comments or messages, or using any data mining, robots, or similar data gathering and extraction tools.
Delete the copyright or other proprietary rights notice from any Content.
Attempt to impersonate another user or person or use the username of another user.
Upload or transmit (or attempt to upload or to transmit) any material that acts as a passive or active information collection or transmission mechanism, including without limitation, clear graphics interchange formats ("gifs"), 1×1 pixels, web bugs, cookies, or other similar devices.
Interfere with, disrupt, or create an undue burden on the Site or the networks or services connected to the Site.
Harass, annoy, intimidate, or threaten any of our employees or agents engaged in providing any portion of the Site to you.
Attempt to bypass any measures of the Site designed to prevent or restrict access to the Site, or any portion of the Site.
Copy or adapt the Site’s software, including but not limited to Flash, PHP, HTML, JavaScript, or other code.
Except as permitted by applicable law, decipher, decompile, disassemble, or reverse engineer any of the software comprising or in any way making up a part of the Site.
Except as may be the result of standard search engine or internet browser usage, use, launch, develop, or distribute any automated system, including without limitation, any spider, robot, cheat utility, scraper, or offline reader that accesses the Site.
Use a buying agent or purchasing agent to make purchases on the Site.
Make any unauthorized use of the Site, including collecting usernames and/or email addresses of users by electronic or other means for the purpose of sending unsolicited email, or creating user accounts by automated means or under false pretenses.
Use the Site as part of any effort to compete with us or otherwise use the Site and/or the Content for any revenue-generating endeavor or commercial enterprise.
7. User Generated Contributions
The Site does not offer users to submit or post content. We may provide you with the opportunity to create, submit, post, display, transmit, perform, publish, distribute, or broadcast content and materials to us or on the Site, including but not limited to text, writings, video, audio, photographs, graphics, comments, suggestions, or personal information or other material (collectively, "Contributions"). Contributions may be viewable by other users of the Site and through third-party websites. As such, any Contributions you transmit may be treated in accordance with the Site Privacy Policy.
When you create or make available any Contributions, you thereby represent and warrant that:
The creation, distribution, transmission, public display, or performance, and the accessing, downloading, or copying of your Contributions do not and will not infringe the proprietary rights, including but not limited to the copyright, patent, trademark, trade secret, or moral rights of any third party.
You are the creator and owner of or have the necessary licenses, rights, consents, releases, and permissions to use and to authorize us, the Site, and other users of the Site to use your Contributions in any manner contemplated by the Site and these Terms of Use.
You have the written consent, release, and/or permission of each and every identifiable individual person in your Contributions to use the name or likeness of each and every such identifiable individual person to enable inclusion and use of your Contributions in any manner contemplated by the Site and these Terms of Use.
Your Contributions are not false, inaccurate, or misleading.
Your Contributions are not unsolicited or unauthorized advertising, promotional materials, pyramid schemes, chain letters, spam, mass mailings, or other forms of solicitation.
Your Contributions are not obscene, lewd, lascivious, filthy, violent, harassing, libelous, slanderous, or otherwise objectionable (as determined by us).
Your Contributions do not ridicule, mock, disparage, intimidate, or abuse anyone.
Your Contributions are not used to harass or threaten (in the legal sense of those terms) any other person and to promote violence against a specific person or class of people.
Your Contributions do not violate any applicable law, regulation, or rule.
Your Contributions do not violate the privacy or publicity rights of any third party.
Your Contributions do not violate any applicable law concerning child pornography, or otherwise intended to protect the health or well-being of minors.
Your Contributions do not include any offensive comments that are connected to race, national origin, gender, sexual preference, or physical handicap.
Your Contributions do not otherwise violate, or link to material that violates, any provision of these Terms of Use, or any applicable law or regulation.
Any use of the Site in violation of the foregoing violates these Terms of Use and may result in, among other things, termination or suspension of your rights to use the Site.
8. Contribution License
You and the Site agree that we may access, store, process, and use any information and personal data that you provide following the terms of the Privacy Policy and your choices (including settings).
By submitting suggestions or other feedback regarding the Site, you agree that we can use and share such feedback for any purpose without compensation to you.
We do not assert any ownership over your Contributions. You retain full ownership of all of your Contributions and any intellectual property rights or other proprietary rights associated with your Contributions. We are not liable for any statements or representations in your Contributions provided by you in any area on the Site. You are solely responsible for your Contributions to the Site and you expressly agree to exonerate us from any and all responsibility and to refrain from any legal action against us regarding your Contributions.
9. Submissions
You acknowledge and agree that any questions, comments, suggestions, ideas, feedback, or other information regarding the Site ("Submissions") provided by you to us are non-confidential and shall become our sole property. We shall own exclusive rights, including all intellectual property rights, and shall be entitled to the unrestricted use and dissemination of these Submissions for any lawful purpose, commercial or otherwise, without acknowledgment or compensation to you.
You hereby waive all moral rights to any such Submissions, and you hereby warrant that any such Submissions are original with you or that you have the right to submit such Submissions. You agree there shall be no recourse against us for any alleged or actual infringement or misappropriation of any proprietary right in your Submissions.
10. U.S. Government Rights
Our services are “commercial items” as defined in Federal Acquisition Regulation ("FAR") 2.101. If our services are acquired by or on behalf of any agency not within the Department of Defense ("DOD"), our services are subject to the terms of these Terms of Use in accordance with FAR 12.212 (for computer software) and FAR 12.211 (for technical data). If our services are acquired by or on behalf of any agency within the Department of Defense, our services are subject to the terms of these Terms of Use in accordance with Defense Federal Acquisition Regulation ("DFARS") 227.7202-3. In addition, DFARS 252.227-7015 applies to technical data acquired by the DOD.
This U.S. Government Rights clause is in lieu of, and supersedes, any other FAR, DFARS, or other clause or provision that addresses government rights in computer software or technical data under these Terms of Use.
11. Site Management
We reserve the right, but not the obligation, to:
monitor the Site for violations of these Terms of Use;
take appropriate legal action against anyone who, in our sole discretion, violates the law or these Terms of Use, including without limitation, reporting such user to law enforcement authorities;
in our sole discretion and without limitation, refuse, restrict access to, limit the availability of, or disable (to the extent technologically feasible) any of your Contributions or any portion thereof;
in our sole discretion and without limitation, notice, or liability, remove from the Site or otherwise disable all files and content that are excessive in size or are in any way burdensome to our systems; and
otherwise manage the Site in a manner designed to protect our rights and property and to facilitate the proper functioning of the Site.
12. Term and Termination
These Terms of Use shall remain in full force and effect while you use the Site. Without limiting any other provision of these Terms of Use, we reserve the right to, in our sole discretion and without notice or liability, deny access to and use of the Site (including blocking certain IP addresses), to any person for any reason or for no reason, including without limitation for breach of any representation, warranty, or covenant contained in these Terms of Use or of any applicable law or regulation.
We may terminate your use or participation in the Site or delete any content or information that you posted at any time, without warning, in our sole discretion.
If we terminate or suspend your account for any reason, you are prohibited from registering and creating a new account under your name, a fake or borrowed name, or the name of any third party, even if you may be acting on behalf of the third party. In addition to terminating or suspending your account, we reserve the right to take appropriate legal action.
13. Modifications and Interruptions
We reserve the right to change, modify, or remove the contents of the Site at any time or for any reason at our sole discretion without notice. However, we have no obligation to update any information on our Site. We also reserve the right to modify or discontinue all or part of the Site without notice at any time.
We cannot guarantee the Site will be available at all times. We may experience hardware, software, or other problems or need to perform maintenance related to the Site, resulting in interruptions, delays, or errors. You agree that we have no liability whatsoever for any loss, damage, or inconvenience caused by your inability to access or use the Site during any downtime or discontinuance of the Site.
Nothing in these Terms of Use will be construed to obligate us to maintain and support the Site or to supply any corrections, updates, or releases in connection therewith.
14. Governing Law
These Terms shall be governed by and defined following the laws of California, United States of America.
You irrevocably consent that the courts of California, United States of America shall have exclusive jurisdiction to resolve any dispute which may arise in connection with these terms.
15. Dispute Resolution (Informal Negotiations and Binding Arbitration)
To expedite resolution and control the cost of any dispute, controversy, or claim related to these Terms of Use (each "Dispute" and collectively, the "Disputes") brought by either you or us (individually, a "Party" and collectively, the "Parties"), the Parties agree to first attempt to negotiate any Dispute (except those Disputes expressly provided below) informally for at least 30 days before initiating arbitration.
Such informal negotiations commence upon written notice from one Party to the other Party.
Binding Arbitration
If the Parties are unable to resolve a Dispute through informal negotiations, the Dispute (except those Disputes expressly excluded below) will be finally and exclusively resolved by binding arbitration. You understand that without this provision, you would have the right to sue in court and have a jury trial.
The arbitration shall be commenced and conducted under the Commercial Arbitration Rules of the American Arbitration Association ("AAA") and, where appropriate, the AAA’s Supplementary Procedures for Consumer Related Disputes ("AAA Consumer Rules"), both of which are available at www.adr.org.
Your arbitration fees and your share of arbitrator compensation shall be governed by the AAA Consumer Rules and, where appropriate, limited by the AAA Consumer Rules. The arbitration may be conducted in person, through the submission of documents, by phone, or online.
The arbitrator will make a decision in writing, but need not provide a statement of reasons unless requested by either Party. The arbitrator must follow applicable law, and any award may be challenged if the arbitrator fails to do so.
Except where otherwise required by the applicable AAA rules or applicable law, the arbitration will take place in California, United States of America.
Except as otherwise provided herein, the Parties may litigate in court to compel arbitration, stay proceedings pending arbitration, or to confirm, modify, vacate, or enter judgment on the award entered by the arbitrator.
If for any reason, a Dispute proceeds in court rather than arbitration, the Dispute shall be commenced or prosecuted in the state and federal courts located in California, United States of America, and the Parties hereby consent to, and waive all defenses of lack of personal jurisdiction, and forum non conveniens with respect to venue and jurisdiction in such state and federal courts.
Application of the United Nations Convention on Contracts for the International Sale of Goods and the Uniform Computer Information Transaction Act (UCITA) are excluded from these Terms of Use.
If this provision is found to be illegal or unenforceable, then neither Party will elect to arbitrate any Dispute falling within that portion of this provision found to be illegal or unenforceable and such Dispute shall be decided by a court of competent jurisdiction within the courts listed for jurisdiction above.
Restrictions
The Parties agree that any arbitration shall be limited to the Dispute between the Parties individually. To the full extent permitted by law:
no arbitration shall be joined with any other proceeding;
there is no right or authority for any Dispute to be arbitrated on a class-action basis or to utilize class action procedures; and
there is no right or authority for any Dispute to be brought in a purported representative capacity on behalf of the general public or any other persons.
Exceptions to Informal Negotiations and Arbitration
The Parties agree that the following Disputes are not subject to the above provisions concerning informal negotiations and binding arbitration:
any Disputes seeking to enforce or protect, or concerning the validity of, any of the intellectual property rights of a Party;
any Dispute related to, or arising from, allegations of theft, piracy, invasion of privacy, or unauthorized use; and
any claim for injunctive relief.
16. Corrections
There may be information on the Site that contains typographical errors, inaccuracies, or omissions, including descriptions, pricing, availability, and various other information. We reserve the right to correct any errors, inaccuracies, or omissions and to change or update the information on the Site at any time, without prior notice.
17. Disclaimer
The Site is provided on an “as-is” and “as-available” basis. You agree that your use of the Site and our services will be at your sole risk.
To the fullest extent permitted by law, we disclaim all warranties, express or implied, in connection with the Site and your use thereof, including, without limitation, the implied warranties of merchantability, fitness for a particular purpose, and non-infringement.
We make no warranties or representations about the accuracy or completeness of the Site’s content or the content of any websites linked to the Site and we will assume no liability or responsibility for any:
errors, mistakes, or inaccuracies of content and materials;
personal injury or property damage of any nature whatsoever resulting from your access to and use of the Site;
any unauthorized access to or use of our secure servers and/or any and all personal information and/or financial information stored therein;
any interruption or cessation of transmission to or from the Site;
any bugs, viruses, Trojan horses, or the like which may be transmitted to or through the Site by any third party; and/or
any errors or omissions in any content and materials or for any loss or damage of any kind incurred as a result of the use of any content posted, transmitted, or otherwise made available via the Site.
We do not warrant, endorse, guarantee, or assume responsibility for any product or service advertised or offered by a third party through the Site, any hyperlinked website, or any website or mobile application featured in any banner or other advertising.
18. Limitations of Liability
In no event will we or our directors, employees, or agents be liable to you or any third party for any direct, indirect, consequential, exemplary, incidental, special, or punitive damages, including lost profit, lost revenue, loss of data, or other damages arising from your use of the Site, even if we have been advised of the possibility of such damages.
19. Indemnification
You agree to defend, indemnify, and hold us harmless, including our subsidiaries, affiliates, and all of our respective officers, agents, partners, and employees, from and against any loss, damage, liability, claim, or demand, including reasonable attorneys’ fees and expenses, made by any third party due to or arising out of:
use of the Site;
breach of these Terms of Use;
any breach of your representations and warranties set forth in these Terms of Use;
your violation of the rights of a third party, including but not limited to intellectual property rights; or
any overt harmful act toward any other user of the Site with whom you connected via the Site.
Notwithstanding the foregoing, we reserve the right, at your expense, to assume the exclusive defense and control of any matter for which you are required to indemnify us, and you agree to cooperate, at your expense, with our defense of such claims.
We will use reasonable efforts to notify you of any such claim, action, or proceeding which is subject to this indemnification upon becoming aware of it.
20. User Data
We will maintain certain data that you transmit to the Site for the purpose of managing the performance of the Site, as well as data relating to your use of the Site. Although we perform regular routine backups of data, you are solely responsible for all data that you transmit or that relates to any activity you have undertaken using the Site.
You agree that we shall have no liability to you for any loss or corruption of any such data, and you hereby waive any right of action against us arising from any such loss or corruption of such data.
21. Electronic Communications, Transactions, and Signatures
Visiting the Site, sending us emails, and completing online forms constitute electronic communications. You consent to receive electronic communications, and you agree that all agreements, notices, disclosures, and other communications we provide to you electronically, via email and on the Site, satisfy any legal requirement that such communication be in writing.
You hereby agree to the use of electronic signatures, contracts, orders, and other records, and to electronic delivery of notices, policies, and records of transactions initiated or completed by us or via the Site. You hereby waive any rights or requirements under any statutes, regulations, rules, ordinances, or other laws in any jurisdiction which require an original signature or delivery or retention of non-electronic records.
22. Miscellaneous
These Terms of Use and any policies or operating rules posted by us on the Site or in respect to the Site constitute the entire agreement and understanding between you and us.
Our failure to exercise or enforce any right or provision of these Terms of Use shall not operate as a waiver of such right or provision. These Terms of Use operate to the fullest extent permissible by law.
We may assign any or all of our rights and obligations to others at any time. We shall not be responsible or liable for any loss, damage, delay, or failure to act caused by any cause beyond our reasonable control.
If any provision or part of a provision of these Terms of Use is determined to be unlawful, void, or unenforceable, that provision or part of the provision is deemed severable from these Terms of Use and does not affect the validity and enforceability of any remaining provisions.
There is no joint venture, partnership, employment, or agency relationship created between you and us as a result of these Terms of Use or use of the Site.
You agree that these Terms of Use will not be construed against us by virtue of having drafted them.
You hereby waive any and all defenses you may have based on the electronic form of these Terms of Use and the lack of signing by the parties hereto to execute these Terms of Use.
23. Contact Us
In order to resolve a complaint regarding the Site or to receive further information regarding use of the Site, please contact us at:
PangeAI Inc.
447 Sutter Street, San Francisco, CA 94108, USA
Phone: +1 628 488 2806
Email: privacy@pangeai.com
```

## Linked privacy, public browser read

URL: https://pangeai.notion.site/privacy-policy

Captured: 2026-12-06T08:19:13.754Z. Scrolled through the public page; repeated UI and duplicate lines from overlapping virtualised viewports omitted. This is linked service/participation text, not an additional scored rubric; there is no old full-text capture to date changes

```text
Privacy Policy
Effective date: 1 January 2026
Introduction
PangeAI Inc. ("PangeAI") provides geospatial intelligence powered by autonomous agents. PangeAI turns natural language queries into geospatial outputs, and no GIS knowledge is required.
PangeAI understands that personal privacy matters. This Privacy Notice describes PangeAI’s policies and practices regarding the collection and use of personal data, and it explains applicable privacy rights.
Information privacy is an ongoing responsibility. PangeAI may update this Privacy Notice from time to time as personal data practices evolve.
Data protection officer
PangeAI is headquartered in Sunnyvale, California, United States.
PangeAI has appointed an internal Data Protection Officer (DPO). If you have questions, concerns, or would like to exercise privacy rights, contact the DPO:
Name: Marek Miltner
Company: PangeAI
Address: 447 Sutter Street, San Francisco, CA 94108, USA
Email: dpo@pangeai.com
Phone: +1 628 488 2806
How we collect and use your personal information
PangeAI collects personal information about website visitors and customers. With a few exceptions, this information is generally limited to:
Name
Job title
Employer name
Work address
Work email
Work phone number
PangeAI uses this information to provide prospects and customers with services.
PangeAI does not sell personal information. PangeAI only shares personal information with third parties that facilitate delivery of PangeAI services.
From time to time, PangeAI receives personal information about individuals from third parties. Typically, information collected from third parties will include additional details about an employer or industry. PangeAI may also collect personal data from third party websites (for example, LinkedIn).
Use of the PangeAI website
Like many websites, PangeAI’s website collects certain information automatically and stores it in log files. This information may include:
Internet protocol (IP) addresses
Region or general location where a computer or device is accessing the internet
Browser type
Operating system
Usage information about use of the PangeAI website, including a history of the pages viewed
PangeAI uses this information to help design and improve the website for users’ needs. PangeAI may also use IP addresses to help diagnose server problems, administer the website, analyze trends, track visitor movements, and gather broad demographic information that assists in identifying visitor preferences.
PangeAI has a legitimate interest in understanding how members, customers, and potential customers use its website. This helps PangeAI provide more relevant products and services, communicate value to sponsors and corporate members, and staff appropriately to meet member and customer needs.
Cookies and tracking technologies
PangeAI provides a comprehensive <COOKIE_NOTICE> that describes the cookies and tracking technologies used on the PangeAI website and explains how users can accept or reject them.
To view the notice, click <COOKIE_NOTICE>.
Sharing information with third parties
Personal information PangeAI collects is stored in one or more databases hosted by third parties located in the United States. These third parties do not use, and do not have access to, personal information for any purpose other than cloud storage and retrieval.
On occasion, PangeAI engages third parties to send information, including information about products, services, and events.
A list of PangeAI’s third party subprocessors can be found at: trust.pangeai.com
PangeAI does not otherwise reveal personal data to non-PangeAI persons or businesses for their independent use unless:
You request or authorize it.
It is in connection with PangeAI-hosted and PangeAI co-sponsored conferences (as described above).
The information is provided to comply with the law (for example, to comply with a search warrant, subpoena, or court order), enforce an agreement, or protect the rights, property, or safety of PangeAI, employees, or others.
The information is provided to agents, vendors, or service providers who perform functions on PangeAI’s behalf.
It is necessary to address emergencies or acts of God.
It is necessary to address disputes or claims, or is provided to persons demonstrating legal authority to act on your behalf.
PangeAI may also gather aggregated data about its services and website visitors and disclose results of such aggregated (but not personally identifiable) information to partners, service providers, advertisers, and other third parties for marketing or promotional purposes.
The PangeAI website may connect with third party services such as Facebook, LinkedIn, and Twitter. If you choose to share information from the PangeAI website through those services, review the privacy policy of that service. If you are a member of a third party service, those connections may allow that service to connect a visit to the PangeAI website to personal data held by that service.
Transferring personal data to the United States
PangeAI is headquartered in the United States, and information collected may be processed in the United States.
By using PangeAI’s services, you acknowledge that personal information will be processed in the United States. The United States has not sought, nor received, a finding of “adequacy” from the European Union under Article 45 of the GDPR.
Pursuant to Article 46 of the GDPR, PangeAI provides appropriate safeguards by entering binding standard data protection clauses enforceable by data subjects in the EEA and the UK. These clauses have been enhanced based on guidance of the European Data Protection Board and will be updated when new draft model clauses are approved.
Depending on the circumstances, PangeAI may also collect and transfer personal data to the United States:
With consent
To perform a contract
To fulfill a compelling legitimate interest of PangeAI in a manner that does not outweigh rights and freedoms
PangeAI endeavors to apply suitable safeguards to protect privacy and security of personal data, and to use it only consistent with the relationship with PangeAI and the practices described in this Privacy Statement.
PangeAI also enters into data processing agreements and model clauses with vendors whenever feasible and appropriate.
Since it was founded, PangeAI has received zero government requests for information.
For more information, contact: privacy@pangeai.com
Data subject rights
The European Union’s General Data Protection Regulation (GDPR) and other countries’ privacy laws provide certain rights for data subjects.
Data subject rights under GDPR include:
Right to be informed
Right of access
Right to rectification
Right to erasure
Right to restrict processing
Right of data portability
Right to object
Rights related to automated decision making, including profiling
This Privacy Notice is intended to provide information about what personal data PangeAI collects and how it is used.
To confirm whether PangeAI is processing personal data, or to request access to personal data PangeAI may have, contact PangeAI.
You may also request information about the purpose of processing, categories of personal data concerned, who else outside PangeAI might have received data, the source of the information (if you did not provide it directly), and how long it will be stored.
You have a right to correct (rectify) personal data maintained by PangeAI if it is inaccurate. You may request that PangeAI erase data or cease processing it, subject to certain exceptions. You may also request that PangeAI cease using data for direct marketing purposes.
In many countries, there is a right to lodge a complaint with the appropriate data protection authority if there are concerns about how PangeAI processes personal data.
When technically feasible, PangeAI will, at your request, provide personal data to you.
Reasonable access to personal data will be provided at no cost. If access cannot be provided within a reasonable time frame, PangeAI will provide a date when the information will be provided. If access is denied, PangeAI will provide an explanation of the reason.
For questions or complaints concerning processing of personal data, email: privacy@pangeai.com
If you are located in the European Union, you may also have recourse to the European Data Protection Supervisor or your nation’s data protection authority.
Data storage and retention
Personal data is stored by PangeAI on its servers and on the servers of cloud-based database management services engaged by PangeAI, located in the United States.
PangeAI retains service data for the duration of the customer’s business relationship with PangeAI and for a period of time thereafter:
To analyze data for PangeAI’s own operations
For historical and archiving purposes associated with PangeAI’s services
PangeAI retains prospect data until it no longer has business value and is purged from PangeAI systems.
All personal data that PangeAI controls may be deleted upon verified request from data subjects or authorized agents.
For more information on where and how long personal data is stored, or for more information on rights of erasure and portability, contact: privacy@pangeai.com
Children’s data
PangeAI does not knowingly solicit or receive information from children.
Questions, concerns, or complaints
If you have questions, concerns, complaints, or would like to exercise rights, contact:
PangeAI Inc.
447 Sutter Street, San Francisco, CA 94108, USA
privacy@pangeai.com
```
