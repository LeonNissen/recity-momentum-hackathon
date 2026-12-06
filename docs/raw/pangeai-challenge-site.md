# PangeAI challenge website: full text

Read in the browser on 5 December 2026, both pages public without sign-in. Text is copied as rendered (tables flattened to lines). Data version stated on the page: 2026-11-30c.

| Page | URL |
|---|---|
| Brief and toolkit | https://show.pangeai.com/hackathon-brief/ (served as `https://show.pangeai.com/hackathon-brief/_v6-d8eb67d3/`) |
| Slide deck, 7 slides | https://show.pangeai.com/utopia-vs-the-earth/_v9-a0306c32/#1 |
| Hackathon sign-up | https://app.pangeai.com/hackathon?code=tum-hackathon-2026 |
| MCP server (custom connector) | https://mcp.pangeai.com/mcp |
| Film plugin | `claude plugin install demoreel --marketplace PangeAI-Inc/demoreel` |

## Brief and toolkit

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

## Slide deck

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
