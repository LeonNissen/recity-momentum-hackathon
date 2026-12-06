# History of the candidate cities: disasters, rebuilding, growth into the hazard zones

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i13, 5 December 2026. **Desk research only.** No number here comes from the PangeAI toolkit, so none of it is "our number" for a project card. Figures come from web search summaries of the sources listed at the end, not from reading the pages in full; where sources disagree, both values are given. "From memory" marks what no source in this session confirmed. Candidates and their hazards: [city-candidates.md](city-candidates.md). What the cities do today: [city-adaptation.md](city-adaptation.md).

## How Felix's sentence was read

Felix, 5 December, dictated: "wir sollten auch historie von den städten mit einbeziehen." He did not say what the history is for. Our reading (interpretation, not confirmed by him): history is a fourth input to the city choice next to hazards, adaptation and cost, and it is material for the design. Per city this doc answers four questions:

1. What did the hazard already do here, and how does that compare with the worst case in PangeAI's layers?
2. How did the city rebuild, and did it work? These are design moves with a proven record
3. How did the city grow into its hazard zones? This explains today's exposure
4. What of it is a story for the fly-through (Flair, 40 points) or a cited reason for where a system sits (Smart, 15 points)?

If he meant something else (for example the history of the city as culture and identity for the film, or historic maps as data for the twin), sections 1 to 3 still serve; section 4 would grow.

## What history can and cannot do for the score

| Criterion | What history gives | Limit |
|---|---|---|
| Hazard-proof, 30 | Nothing directly. PangeAI counts residents and buildings in each zone of its own layers | A historic flood line is not the yardstick. It can only explain why the zone is where it is |
| Smart, 15 | A second, independent reason for a placement: "the shelter sits above the 1976 water level and outside `flood_coast`" | The cited number must still be a toolkit number with a `call_id`. History is the supporting line, never the receipt |
| Sustainable, 15 | A target for what the land was: marsh, cove, tidal flat. Restoring it is "land kept green or carbon-rich" | Measured against today's land cover, not against 1850 |
| Flair, 40 | The story of the fly-through: the Earth has already taken its turn here once, and this is what it did | Each added feature must pass the same checks |

Two facts from [pangeai-mcp.md](pangeai-mcp.md) decide how well history fits the toolkit:

- `flood_coast` does **not model defences**. The worst case therefore shows a flood city as if its dikes were gone, which is the historic disaster replayed at a higher water level
- The toolkit has **no tsunami layer and no layer for ground that sinks or rises in a quake**. The defining events of Lisbon (1755), Kōchi (1946) and Wellington (1855) are only partly visible in the data. Saying so "counts toward proof" (brief)

The brief allows numbers from our own data "when the log shows the source and the step". A historic figure shown in the twin (a death toll, a water level) therefore needs a log line with its source, and must be labelled as history, not as a toolkit result.

## Hamburg

### What happened

| Event | What it did | Source |
|---|---|---|
| Great Fire, 5 to 8 May 1842 | 51 dead, about 20,000 homeless, about 1,700 houses and over 100 warehouses destroyed; a quarter to a third of the inner city | Wikipedia; Deutschlandmuseum |
| Cholera, 1892 | Epidemic from August 1892. Death toll not confirmed in this session (about 8,600 from memory) | hamburg.de, germanhistorydocs |
| Storm flood, night of 16 to 17 February 1962 | 315 dead in Hamburg, about 200 of them in Wilhelmsburg (one source). +5.70 m NN at the St. Pauli gauge at 3:07. Dikes broke at about sixty places. A sixth to a fifth of the city's area flooded (two sources differ); 60,000 homeless | hamburg.de chronicle; Bundeswehr; Arcadia; city-candidates.md |
| Storm flood, 3 January 1976 | +6.45 m NHN at St. Pauli, the highest level ever measured there and 0.75 m above 1962. Nobody died in Hamburg; the raised dikes held, narrowly | hamburg.de; taz; wetteronline |

### How the city rebuilt, and whether it worked

- **After 1842:** William Lindley's reconstruction plan, with sewers and a water supply. The city declined to pay for sand filters on the river water; fifty years later came the cholera. Reconstruction "took more than 40 years" (Wikipedia). Lesson: the half-built system failed at its missing part
- **After 1892:** the Senate decided to clear and rebuild large parts of the old town; the Gängeviertel made way for the Kontorhaus district from 1912
- **After 1962:** dikes raised from about 5.70 m to at least 7.20 m above NN, "just finished" when 1976 came. **This is the proven move of the whole candidate list:** a higher flood than the deadly one, fourteen years later, and no deaths in the city
- **Since:** design water level raised again to +8.10 m NHN (Senate, autumn 2012), a 103 km public protection line, 20 to 30 million euros a year, programme to run until 2050. A 2026 study (Hereon) says the 1962 flood would reach about 6.50 m today
- **Wilhelmsburg after 1962:** residents defended the island as a place to live against plans to hand its western half to the port (bpb, district newsletter). Nobody was moved; the dike was raised

### How the city grew into the zone

- Wilhelmsburg is an island made by people: diking began in 1333 and joined many small Elbe islands into one. It lies at sea level, partly below (Museum Elbinsel Wilhelmsburg). Dairy farms first, workers' housing next to the port later
- The Speicherstadt was built from 1883 on the Kehrwieder and Wandrahm quarters for the free port: 20,000 to 24,000 residents had to leave, about 1,100 houses were demolished (hamburg.de marketing pages; two figures). Hamburg has moved a whole quarter for the port before
- HafenCity lies outside the main dike line on raised ground (see city-adaptation.md)

### History against the worst case

The lock's worst case is a 1-in-1000-year storm tide on 2100 sea level, with no defences modelled. That is 1962 without the dikes and with more water. The live `flood_coast` call will show whether its zone covers the 1962 flood area (Wilhelmsburg, the marsh districts); that comparison is the single strongest picture Hamburg offers. **Not checked:** whether a georeferenced map of the 1962 flood extent is openly available.

## San Francisco

### What happened

| Event | What it did | Source |
|---|---|---|
| Earthquake and fire, 18 April 1906 | More than 3,000 dead (USGS; the old figure of 700 is called three to four times too low). About 28,000 buildings destroyed; 2,831 acres burned over three days, almost 5 square miles | USGS; EBSCO |
| Loma Prieta, 17 October 1989 | 63 dead in the region. In the Marina District 35 buildings destroyed; broken gas lines started fires and broken water mains hindered the firefighters | Wikipedia; California Geological Survey |

### How the city rebuilt, and whether it worked

- **After 1906, water:** the mains had failed, so the city built its own firefighting water system (reservoirs, pump stations, fireboats, cisterns; built from 1908, called complete in 1913). Over 150 cisterns, 172 by another count, marked by brick circles in the street. It is still in service as the Emergency Firefighting Water System
- **After 1906, ground: the lesson was not learned.** USGS: damage in 1906 "was greatest on artificially filled ground, marshy ground and areas of incoherent sands", rock sites suffered least, and this did little to shape redevelopment. The Marina was filled for the 1915 Panama-Pacific Exposition with sand pumped over rubble from 1906. In 1989 most of the Marina's liquefaction lay inside that hydraulic fill
- **After 1989:** the damaged double-deck Embarcadero Freeway was not repaired. The Board of Supervisors voted 6 to 5 to demolish it; demolition began on 27 February 1991. A boulevard replaced it and the Ferry Building came back to life. **Proven move:** taking a structure out of the hazard strip made the city better, not poorer

### How the city grew into the zone

- Yerba Buena Cove was filled between the start of the Gold Rush and 1860; downtown stands on it, with abandoned ships in the fill
- Mission Bay: two-thirds enclosed by 1867; a steam shovel spent a dozen years filling 450 acres
- After 1906, "tens of millions of cubic meters" of fill went to the bay margins, the Marina and Treasure Island included (USGS)
- New bay fill has needed a permit since 1965 (BCDC)

### History against the worst case

The made land is where both lock hazards meet: it liquefies (`liquefaction`, 1 km classes) and it is the low ground behind the seawall (`flood_coast`). The 1850s shoreline is close to a hand-drawn version of both zones, and two earthquakes have tested it. This is the tightest fit between history and PangeAI's layers of all five cities, at fine resolution for the flood and coarse for the liquefaction.

## Lisbon

### What happened

| Event | What it did | Source |
|---|---|---|
| Earthquake, 26 January 1531 | Quake and tsunami; 10,000 to 30,000 dead by contemporary reports | Wikipedia; FAPESP |
| Earthquake, tsunami and fire, 1 November 1755 | 30,000 to 40,000 dead in Lisbon (range 12,000 to 40,000 across sources). Magnitude estimated 7.7 to 9.0; no instruments existed. Tsunami 6 m at Lisbon (Britannica), 9 m by another source. The low Baixa was flooded; 85% of buildings destroyed (city-candidates.md) | Britannica; Wikipedia; EBSCO |
| Flash flood, 1967 | About 700 dead | city-adaptation.md |

### How the city rebuilt, and whether it worked

- **Baixa Pombalina:** Pombal replaced the medieval lanes with straight streets and large squares, and the new blocks got the *gaiola*, an internal timber cage inspired by shipbuilding. A Portuguese study calls it a European anti-seismic system that "may have been the origin of seismic engineering in Europe". The story that it was tested with marching troops was not confirmed in this session
- **Did it work?** Not proven: no quake of that size has struck since. What is recorded is that the hills on rock shook less and stood above the wave (secondary account)
- The rebuilt Baixa stayed on the same low ground that the tsunami had flooded. Rebuilt stronger, not higher

### How the city grew into the zone

- The riverfront is "a consolidated strip of land shaped by successive landfills" (Portus). The Aterro da Boavista (plan of 1856 to 1858) carries Avenida 24 de Julho; the eastern docklands were remade for Expo '98 as Parque das Nações
- Dates and areas of the single landfills were not found in this session

### History against the worst case

`quake_pga` at 5 km is one zone for the city, so the 1755 quake cannot be answered by moving anyone. The tsunami has no layer at all. What the toolkit does show is `flood_coast` on the Baixa and the landfill strip, which is roughly where the 1755 wave went. Lisbon has the best-known story of the five and the weakest hold on it in the data.

## Wellington

### What happened

| Event | What it did | Source |
|---|---|---|
| Marlborough earthquake, 16 October 1848 | Magnitude 7.4 (GeoNet). Almost every brick or stone building in Wellington damaged; 3 dead | Wikipedia; Te Ara |
| Wairarapa earthquake, 23 January 1855 | Magnitude 8.1 to 8.2. One death in Wellington, 4 to 9 in all. The harbour bed rose about 1.5 m and left the jetties dry; up to 6.4 m of uplift at Turakirae Head | GeoNet; Christchurch City Libraries; NZ History |
| Kaikōura earthquake, 14 November 2016 | Magnitude 7.8, far from the city. Severe liquefaction of the port's reclaimed land; fill settled and spread towards the sea; wharves and buildings damaged. Worst in the Thorndon reclamation and in ground reclaimed in the 1970s; improved ground performed well | NZSEE Bulletin |

### How the city rebuilt, and whether it worked

- **After 1848:** settlers rebuilt in timber. **It worked:** in the much stronger quake of 1855 "the wooden buildings built after the 1848 earthquake had stood up to the shaking better" (Te Ara). Seven years between the lesson and the test, the fastest proof on this list. The timber Government Buildings (1876) continue the line
- **After 1855:** the raised seabed was used as building land

### How the city grew into the zone

- Lambton Quay was the high-water line; the 1855 uplift and later fill put it about 250 m inland. 14 plaques mark the old shoreline
- Official reclamation from 1852; over 155 ha added between 1852 and 1973 (Te Ara). Land raised in 1855 plus reclamation "forms much of modern Wellington's CBD" (NZ History)
- The 2016 damage sat on the youngest fill

### History against the worst case

Same pattern as San Francisco at smaller scale: the old shoreline separates rock from fill, and the fill is both the liquefaction ground and the low coast. Uplift, the event that made the city centre, has no layer.

## Kōchi

### What happened

| Event | What it did | Source |
|---|---|---|
| Hōei earthquake 1707, Ansei Nankai 1854 | The ground around Kōchi sank about 1 m in 1854 (HERP, via city-adaptation.md). Nothing found in this session on the castle town in 1707 | HERP |
| Shōwa Nankai earthquake, 21 December 1946 | Ground sank up to 1 m near the city; levees failed; the plain flooded and stayed flooded. Tsunami 4 to 6 m on the Kōchi coast. 679 dead or missing in the prefecture; 1,362 to 1,443 nationally | GSI; JSCE; HERP; Wikipedia |
| Typhoon No. 10, 21 August 1970 | The worst damage to the city in a hundred years (NIED lecture): tide of 3.5 m at Katsurahama, 2.4 m above the predicted level. Prefecture: 12 dead, 1 missing | NIED; JMA Kōchi |
| Kōchi heavy rain, 24 to 25 September 1998 | 628.5 mm in one day in the city. The Kokubu and Funairi rivers flooded wide parts of it. Prefecture: 8 dead or missing, 9,446 buildings flooded above floor level (the fire agency counts 9 dead and 8,631) | JMA; prefecture record |

### How the city rebuilt, and whether it worked

- Levees and pumps after each event; the prefecture now plans explicitly for "long-term inundation" of the city after the next Nankai quake, because the 1946 mechanism will repeat (prefecture documents)
- Evacuation towers along the coast, some below the revised wave heights (city-adaptation.md)
- No rebuilding move with a proven test was found. The record is the opposite of Hamburg's: the same ground has flooded by quake (1946), by storm tide (1970) and by rain (1998)

### How the city grew into the zone

- Yamauchi Kazutoyo chose the site in 1601 and moved the seat from Urado on the coast. The castle was first called Kawanakayama, "the hill between the rivers"; the town runs east to west between the Enokuchi and the Kagami rivers (Wikipedia, MLIT)
- The city was founded in its hazard zone and never left it. Safe ground inside the boundary is limited (city-candidates.md)

### History against the worst case

Three different hazards on one delta is the best fit to "at least two real hazards". The weak point: the 1946 flood came from sinking ground, and the toolkit has no such layer, so the city's defining event cannot be shown with a receipt.

## What the five histories have in common

1. **The made land is the hazard zone.** San Francisco's coves, Wellington's reclamation, Lisbon's aterros, Hamburg's diked marsh, Kōchi's delta. In every city the line between old ground and new ground is close to the line PangeAI's layers draw. A twin that shows the historic shoreline next to the hazard zone explains the exposure in one picture
2. **Rebuilding in place is the rule, moving is the exception.** Lisbon rebuilt the Baixa where the wave had been, San Francisco filled the Marina with the rubble of 1906, Wilhelmsburg stayed. Our design does what none of them did: it moves the homes, inside the city. That contrast is a pitch line
3. **Three proven moves, each with its test:** Hamburg's dikes (1962 to 1976), Wellington's timber (1848 to 1855), San Francisco's freeway removal (1989 to 1991). And one documented failure to learn: San Francisco's fill (1906 to 1989)
4. **The lesson arrives fast and fades fast.** Wellington acted within seven years, Hamburg within fourteen; San Francisco forgot within nine

## Does history change the ranking?

**No change of order: Hamburg, San Francisco, Lisbon; Wellington and Kōchi in reserve.** History moves the distances:

| City | Effect of history | Why |
|---|---|---|
| Hamburg | Strengthens first place | The worst case is its own 1962 flood replayed without dikes: a real event, 315 dead, inside living memory, in a district that still exists. It also has the only flood defence on the list that passed a harder test. Both lock hazards stay movable. One open point: the dikes that are Hamburg's pride are not in `flood_coast`, so the twin must say that the worst case assumes they fail |
| San Francisco | Closes most of the gap in Flair, none in Hazard-proof | The old shoreline is the hazard map, tested twice, and the jury lives on it. The quake zone still cannot be left |
| Lisbon | Best story, weakest data fit | 1755 is the most famous urban disaster in Europe, but neither the quake nor the wave can be answered with a measured reduction |
| Wellington | Unchanged, reserve | Strong small stories (timber, uplift), same structure as San Francisco with less recognition |
| Kōchi | Slightly down | The richest hazard history, but its core mechanism is missing from the toolkit, and no proven rebuilding move was found |

What would overturn this: organisers saying that defences count (then Hamburg's dikes and Lisbon's gaiola become scoring moves), or live `check_city` numbers that fail a lock.

## Three history-based features per top city

Each is a proposal. The placement numbers have to come from the toolkit; the history is the reason given beside them.

### Hamburg

1. **The 1962 switch.** The fly-through's worst-case finale starts with the historic flood (5.70 m, where the dikes broke), then 1976 (6.45 m), then the toolkit's worst case. Three water levels, one slider. Flair; and it explains honestly why the layer ignores the dikes
2. **Wilhelmsburg given back to the tide.** The homes of the diked island move to the Geest inside the city; the island becomes tidal marsh and park, as it was before 1333, with a memorial where most of the 315 died. Hazard-proof (location), Sustainable (green, carbon), Flair. This is the move the city debated after 1962 and did not make
3. **Shelters above the record.** Shelters and evacuation routes placed outside `flood_coast` and above the 2012 design level of 8.10 m NHN, each card showing the toolkit elevation and the three historic water levels beside it. Smart

### San Francisco

1. **The 1850s shoreline in the twin.** A line through downtown, Mission Bay and the Marina; everything bayward is made land. Homes move behind it onto rock, the fill becomes shoreline park and marsh. Hazard-proof for the coastal flood, coarsely for liquefaction; Sustainable; Flair
2. **Cistern commons.** The 1908 cistern network extended into a grid of neighbourhood shelters with water and power on safe ground, sited by population and by distance to the liquefaction zone. Smart ("shelters close to the people who need them"), with a 118-year-old precedent in the same streets
3. **The Embarcadero move, repeated.** What 1989 did to one freeway by accident, the design does on purpose along the fill: take the structures out of the strip and give the edge back to the public and the water. Flair, and a precedent every local juror knows

### Lisbon

1. **Gaiola 2.0.** New housing on the hills in engineered timber, the 1755 cage in today's material; stores carbon as well. Sustainable, Flair. Honest label: retrofits and structure do not count under the location hypothesis
2. **The wave line.** The 1755 inundation of the Baixa shown next to `flood_coast`; Praça do Comércio and the landfill strip become floodable squares and gardens. Flair, Sustainable; names the missing tsunami layer as a data limit
3. **Pombal's grid as the way out.** The straight Baixa streets signed and widened as evacuation routes to shelters on the hills, sited with slope and elevation. Smart

## Open points

- A georeferenced 1962 flood extent for Hamburg and the 1850s shoreline for San Francisco as open data: not searched. Without them features 1 are drawings, not data
- Hamburg cholera deaths 1892, Wilhelmsburg's share of the 1962 dead (one source), Lisbon landfill dates, Kōchi in 1707: not confirmed
- Whether Felix meant this reading of "history"

## Sources

Figures were read from search summaries of these pages, not from the pages themselves.

- Hamburg: [hamburg.de flood chronicle](https://www.hamburg.de/politik-und-verwaltung/behoerden/bukea/themen/wasser/hochwasser/chronik-barrierefrei-176634), [hamburg.de flood protection](https://www.hamburg.de/politik-und-verwaltung/behoerden/bukea/themen/wasser/hochwasser/hochwasserschutz-176712), [hamburg.de storm flood questions](https://www.hamburg.de/politik-und-verwaltung/behoerden/behoerde-fuer-inneres-und-sport/themen/katastrophenschutz/sturmflut-fragen-und-anworten-94034), [Bundeswehr on 1962](https://www.bundeswehr.de/de/meldungen/1962-erster-hochwasser-katastropheneinsatz-bundeswehr-5350166), [Arcadia, Great Flood 1962](https://www.environmentandsociety.org/arcadia/great-flood-1962-hamburg), [Wikipedia, North Sea flood of 1962](https://en.wikipedia.org/wiki/North_Sea_flood_of_1962), [taz on dike heights](https://taz.de/Trutz-Blanker-Hans-Flutschutz-aber-wie/!1628195), [wetteronline on 1976](https://www.wetteronline.de/extremwetter/jahrhundertflut-im-nordwesten-orkantief-capella-wuetet-1976-01-03-cs), [wissen.de on the Hereon study](https://wissen.de/artikel/warum-die-sturmflut-von-1962-hamburg-heute-fast-einen-meter-hoeher), [Wikipedia, Great fire of Hamburg](https://en.wikipedia.org/wiki/Great_fire_of_Hamburg), [Deutschlandmuseum, 1842](https://www.deutschlandmuseum.de/en/history/calendar/1842-05-06-fire-in-hamburg), [Wikipedia, William Lindley](https://en.wikipedia.org/wiki/William_Lindley), [Speicherstadt chronicle](https://marketing.hamburg.de/chronicle-speicherstadt.html), [Speicherstadt facts](https://marketing.hamburg.de/fact-sheet-unesco-world-heritage-speicherstadt-und-kontorhausdistrict-with-chilehaus.html), [Gängeviertel, germanhistorydocs](https://germanhistorydocs.org/en/wilhelmine-germany-and-the-first-world-war-1890-1918/gaengeviertel-in-hamburg-c-1900.pdf), [bpb, Sprung über die Elbe](https://www.bpb.de/themen/europaeische-geschichte/geschichte-im-fluss/160366/hamburgs-sprung-ueber-die-elbe/), [Wikipedia, Museum Elbinsel Wilhelmsburg](https://en.wikipedia.org/wiki/Museum_Elbinsel_Wilhelmsburg)
- San Francisco: [USGS 1906 casualties](https://earthquake.usgs.gov/earthquakes/events/1906calif/18april/casualties.php), [USGS 1906 soil and damage](https://earthquake.usgs.gov/earthquakes/events/1906calif/18april/soil.php), [EBSCO, San Francisco earthquake](https://www.ebsco.com/research-starters/politics-and-government/san-francisco-earthquake), [California Geological Survey, Marina poster](https://conservation.ca.gov/cgs/Documents/Melange/Marina%20Poster.pdf), [USGS, Marina District](https://pubs.usgs.gov/publication/70197854), [Wikipedia, Marina District](https://en.wikipedia.org/wiki/Marina_District,_San_Francisco), [Wikipedia, Auxiliary Water Supply System](https://en.wikipedia.org/wiki/San_Francisco_Fire_Department_Auxiliary_Water_Supply_System), [SF Public Works on the system](https://sfpublicworks.org/node/2062), [Atlas Obscura, cistern circles](https://www.atlasobscura.com/places/1908-cistern-circles), [Wikipedia, Yerba Buena Cove](https://en.wikipedia.org/wiki/Yerba_Buena_Cove), [UCSF, history of Mission Bay](https://www.ucsf.edu/news/2007/11/104460/walking-water-history-mission-bay), [FoundSF, filling the bay](https://foundsf.org/Filling_The_Bay_Along_San_Francisco’s_Southern_Waterfront), [USGS report on bay fills](https://earthquake.usgs.gov/cfusion/external_grants/reports/07HQGR0078.pdf), [BCDC history](https://www.bcdc.ca.gov/what-we-do/our-story/), [Wikipedia, State Route 480](https://en.wikipedia.org/wiki/California_State_Route_480), [FHWA, 27 February 1991](https://www.fhwa.dot.gov/byday/fhbd0227.htm), [CNU, Embarcadero Freeway removal](https://www.cnu.org/what-we-do/build-great-places/embarcadero-freeway-removal)
- Lisbon: [Britannica, Lisbon earthquake of 1755](https://www.britannica.com/event/Lisbon-earthquake-of-1755), [EBSCO, Lisbon earthquake](https://www.ebsco.com/research-starters/earth-and-atmospheric-sciences/lisbon-earthquake), [Wikipedia, Gaiola](https://en.wikipedia.org/wiki/Gaiola_(construction)), [UCP study on the Pombaline cage](https://ciencia.ucp.pt/pt/publications/the-pombaline-cage-gaiola-pombalina-an-european-anti-seismic-syst/), [FAPESP on 1531](https://revistapesquisa.fapesp.br/en/evil-upon-the-earth/), [Portus, the port and its riverfront](https://portusonline.org/the-port-and-its-riverfront-in-the-city-of-lisbon/), [Museu de Lisboa, Parque das Nações](https://www.museudelisboa.pt/en/collections/model/general-plan-of-parque-das-nacoes)
- Wellington: [GeoNet, 1855](https://www.geonet.org.nz/earthquake/story/2178057), [GeoNet, 1848](https://geonet.org.nz/earthquake/story/2177819), [Te Ara, historic earthquakes](https://teara.govt.nz/en/historic-earthquakes/page-2), [NZ History, 1855](https://nzhistory.govt.nz/massive-earthquake-hits-wellington), [Christchurch City Libraries](https://my.christchurchcitylibraries.com/wellington-earthquake/), [Wikipedia, 1848 Marlborough earthquake](https://en.wikipedia.org/wiki/1848_Marlborough_earthquake), [Wikipedia, Reclamation of Wellington Harbour](https://en.wikipedia.org/wiki/Reclamation_of_Wellington_Harbour), [Wikipedia, Lambton Quay](https://en.wikipedia.org/wiki/Lambton_Quay), [NZSEE Bulletin, CentrePort 2016](https://bulletin.nzsee.org.nz/article/view/73)
- Kōchi: [GSI on the Nankai earthquake](https://www.gsi.go.jp/sikoku/nannkai80.html), [HERP on 1946](https://www.hp1039.jishin.go.jp/eqchreng/8-2-1.htm), [JSCE levee paper](https://www.jstage.jst.go.jp/article/jscejseee/69/4/69_I_1034/_article/-char/en), [prefecture 1946 record](https://www.pref.kochi.lg.jp/_files/00018913/nankai.pdf), [prefecture long-term inundation plan](https://www.pref.kochi.lg.jp/doc/kochicity24chokishinsui/file_contents/000_gaiyo.pdf), [Wikipedia, 1946 Nankai earthquake](https://en.wikipedia.org/wiki/1946_Nankai_earthquake), [JMA Kōchi, Typhoon No. 10 of 1970](https://www.data.jma.go.jp/kochi/kako_saigai/19700820/19700820.html), [NIED lecture on Kōchi](https://dil.bosai.go.jp/workshop/06kouza_kankyo/pdf/16_kochi.pdf), [JMA Kōchi, 1998 heavy rain](https://www.data.jma.go.jp/kochi/kako_saigai/19980924/19980924.html), [Wikipedia, Kōchi Castle](https://en.wikipedia.org/wiki/K%C5%8Dchi_Castle)
