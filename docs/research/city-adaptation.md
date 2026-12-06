# How candidate cities face their hazards, and what we can borrow

> Written before the Seattle decision of 5 December: current Seattle numbers are in [docs/research/seattle-design.md](seattle-design.md) and [README.md](../../README.md)

Ticket #i11, 5 December 2026. **Desk research only.** No number here comes from the PangeAI toolkit, so none of it may appear in the twin, the film or a project card as our number. Figures come from web search summaries of the sources listed at the end, not from reading the pages in full; "from memory" marks what no source in this session confirmed. The candidates and their hazards are in [city-candidates.md](city-candidates.md); this doc adds what each city does about them and which moves from elsewhere fit our scoring.

## What the jury rewards, and what that means for a measure

From [challenge-brief.md](../challenge-brief.md):

| Criterion | Points | A measure scores here when it ... |
|---|---|---|
| Hazard-proof | 30 | leaves fewer residents and buildings in each worst-case zone than today, hazard by hazard, as PangeAI re-runs it |
| Smart | 15 | places power, transit, shade or shelters by numbers it cites (five are re-checked) |
| Sustainable | 15 | sites clean power on the solar and wind atlases, and keeps land green or carbon-rich against today |
| Flair | 40 | looks good in the flythrough and adds features beyond the minimum, each passing the same checks |
| Bonus | +10 | (own satellite model; not touched here) |

Locks: nobody leaves the city, worst case only, at least two real hazards.

**The open question that sorts every measure below** (hypothesis from city-candidates.md, not verified): PangeAI counts people and buildings by *location* inside each hazard layer. If that holds, then:

- **Moves that score Hazard-proof:** take homes out of a zone and rebuild them on safe ground inside the boundary
- **Moves that may score nothing there:** dikes, seawalls, raised ground, retrofits. The hazard rasters are fixed files; a wall we draw does not change `flood_coast`. They still earn Flair and are worth showing, but the brief does not say they count. A human should ask the organisers (already listed in city-candidates.md)
- **Heat** cannot be moved: one value per about 28 km cell. Shade and trees score under Smart ("shade where the heat lands") and Sustainable (green cover), not Hazard-proof. Saying so out loud "counts toward proof"

## The candidate cities

### Hamburg: storm tide, sea level, river flood

**What the city does:**
- **Raised ground, not walls (HafenCity).** Streets and entrances sit on an artificial terrace about 7.8 to 8.5 m above sea level (sources differ, one says 8 to 9 m). The promenades are built to flood; buildings near the water are waterproofed. A city-wide protection level of +8.3 m is cited. The 2022 storm Zeynep surge of 3.75 m did no serious damage there
- **Collective flood-protection associations.** Residential blocks run their own flood gates and test them each year
- **Green roofs (Gründachstrategie, 2014) and RISA (rainwater, 2030).** Target: 100 ha of green roof and 70% of new and suitable renovated flat roofs. About 168 ha in the metro area by one count, 138 ha in a 2018 city dataset
- City officials say the street levels protect HafenCity for this century, and that sea level rise will speed up after 2100

**What we could do (fit to scoring):**
- Move homes from the marsh districts in the `flood_coast` zone up to the Geest ridges north and south of the Elbe (from memory: the higher ground). **Hazard-proof**
- Turn the emptied marsh into tidal wetland and a floodable park on the HafenCity promenade model. **Sustainable** (green, carbon) and **Flair** (the worst-case switch shows water filling a park, not homes)
- Wind on the open marsh and the harbour. **Sustainable** and **Smart**, sited on the wind atlas
- Green roofs on every new block on the ridges. **Sustainable**, and **Smart** under "shade where the heat lands", though the heat layer is too coarse to show a change

### San Francisco: quake and liquefaction, coastal flood

**What the city does:**
- **Waterfront Resilience Program (Port of SF).** 7.5 miles of waterfront; the 100-year-old Embarcadero seawall needs work for quakes, flooding and sea level rise. The draft plan stages coastal defences for 1.5 and then 3.5 feet of sea level rise, with a monitoring plan deciding when the next stage is due. Framework: Strengthen, Adapt, Envision
- **Mandatory soft-story retrofit (2013).** Wood-frame buildings of 5+ units and 3+ storeys must be strengthened. A 2022 study found older, larger buildings on expensive land and lower-rent neighbourhoods retrofit less. The ordinance targets the structure, not the soil, so it does not address liquefaction
- About 37,200 residents in the 100-year-flood zone with 66 inches of sea level rise (2020 city assessment, see city-candidates.md)

**What we could do:**
- Move homes out of the liquefaction and coastal zones (Mission Bay, the Embarcadero fill, Bayview flats, from memory) up onto the hills, which are rock. **Hazard-proof** for both locks, if liquefaction counts at its 1 km class resolution
- Keep the staged seawall and show its stages in the twin, labelled as a defence that may not count. **Flair**
- Christchurch-style shoreline park on the vacated fill (below). **Sustainable**, **Flair**
- Shaking (`quake_pga`, 5 km) is probably one zone for the whole city: no design leaves it. Say so

### Lisbon: quake, coastal flood on the Tagus, flash floods

**What the city does:**
- **Drainage Master Plan (2008, approved 2015, in force 2016).** About €250 million (Euronews). Two tunnels: Monsanto to Santa Apolónia, about 5 km, taking up to 175 m³/s to the Tagus; and Chelas to Beato, about 1 km. Plus infiltration basins and permeable ground ("sponge city"). The 1967 flash flood killed about 700 people
- **Pombaline buildings.** After 1755 the Baixa was rebuilt with a timber frame (the gaiola) meant to resist quakes. No current retrofit programme was found in this session
- Lisbon researchers project rainfall of 120 mm in 24 h becoming five times more frequent

**What we could do:**
- Move homes from the low Baixa and the riverside strip in `flood_coast` up to the hills. **Hazard-proof**
- Sponge parks and infiltration in the valleys the tunnels drain. **Sustainable**, **Flair**. Note: flash flooding is not one of the toolkit's worst-case layers, so this does not score as a hazard
- Solar on every roof (strong sun, from memory). **Sustainable**, **Smart**

### Wellington: quake, landslide, coastal flood

**What the city does:**
- **Earthquake-prone buildings.** 598 in June 2022; 228 owners had to finish strengthening by 2027. About 20% are heritage, helped by a Heritage Resilience and Regeneration Fund
- **Planning, not walls, for sea level.** The District Plan and Regional Policy Statement discourage new building in high-hazard areas, sea level rise inundation included. A 2016 proposal for a targeted rate for sea walls or raising homes was found; whether it passed was not confirmed
- The resilience strategy names sea level rise, earthquake, liquefaction and tsunami. No landslide-specific plan was found in this session

**What we could do:**
- Move homes off the steepest slopes (landslide 1 km classes) and off the low reclaimed waterfront. **Hazard-proof**, coarsely for landslide
- Reforest the vacated slopes: holds the soil, adds biomass and carbon. **Sustainable**, **Flair**
- Wind (very strong, from memory). **Sustainable**, **Smart**

### Kōchi: Nankai Trough quake, tsunami, subsidence, river flood

**What the city does:**
- **Kōchi Prefecture Nankai Trough plan**, now in Phase 6 (FY2025 to 2027), with damage estimates being reassessed. Kōchi city has its own third-phase disaster prevention plan (revised December 2025; only the cover was found)
- **Tsunami evacuation towers** along the prefecture's coast: a target of 115 by 2015. A 2025 report found some below revised wave heights (one in Tōyō town, outside the city, at 7.1 m against 7.9 m)
- **History that matters for the twin:** the ground around Kōchi sank about 1 m in both 1854 and 1946. In 1946 the sinking, broken levees and the tsunami flooded downtown Kōchi for a long time; the prefecture counted 679 dead or missing

**What we could do:**
- Move homes out of the low delta to the hills north of the city. **Hazard-proof** for river flood and storm tide
- Evacuation towers and shelters on safe ground near those who cannot move fast. **Smart** ("shelters and routes out on safe ground"). Towers show well in the twin: **Flair**
- Gap: the toolkit has no layer for land that sinks in a quake, so the 1946 kind of flooding cannot be shown with receipts. Name it as a limit of the data

## Precedents worth borrowing

| City | Move | What is reported | Fits |
|---|---|---|---|
| **Christchurch** | After the 2010 to 2011 quakes the state bought out the liquefied eastern suburbs ("red zone"), cleared them by 2015, and handed them to the city as the 602 ha Ōtākaro Avon River Corridor: stopbanks, ecology, trails, play spaces | Called one of the largest cases of managed retreat anywhere (Kōtuitui, 2024) | **The core pattern for us:** zone emptied, people rehoused on safe ground, land turned green. Hazard-proof plus Sustainable plus Flair. Our lock adds: everyone rehoused *inside* the city |
| **Copenhagen** | Cloudburst plan after the 2011 flood: about 300 projects over twenty years, about $1.3 billion; "sponge parks" and squares that fill with water (Karen Blixens Plads) | Less than half done against a 2032 target; "cloudburst roads" stalled on pipes and cables underneath | Floodable public space instead of walls. Flair, Sustainable |
| **Rotterdam** | Water squares that hold storm water; underground storage doubling as car parks | €100 million public and private | Same; strong visuals for the worst-case switch |
| **HafenCity, Hamburg** | Raised ground, floodable promenades | See Hamburg above | Living with water instead of shutting it out |
| **Medellín** | Green corridors (trees and plants along roads and streams), started 2016 | City says 2 °C less heat island since 2018; other reports say 3.5 to 4.5 °C lower air temperature and 10 °C lower surface temperature in the corridors. No peer-reviewed attribution found | "Shade, trees and water where the heat lands" (Smart) and green cover (Sustainable). Cite as "reported by the city", not as fact |
| **Tokyo** | Super levees: broad, gently sloped levees with housing built on top (from memory; the search found only a report heading) | Not checked | Raise homes and the levee together. Same open question as all defences |
| **Japanese coast** | Tsunami evacuation towers and buildings | Some found below revised heights (2025) | Shelters on safe ground (Smart) |

## Patterns for our design

1. **Move, then green the zone.** Christchurch is the template: the hazard zone becomes park, wetland or forest, and its people get new homes on safe ground inside the boundary. Scores in three categories at once, assuming the location hypothesis holds
2. **Let water in where nobody lives.** Copenhagen, Rotterdam, HafenCity: when the worst case is switched on, the twin shows parks and squares filling while homes stay dry. That is the Flair moment of the 3-minute flythrough
3. **Defences are a second layer, labelled honestly.** Show seawalls, levees and retrofits, but do not claim them in the Hazard-proof numbers until the organisers say they count
4. **Heat is answered with shade, not relocation.** Corridors and green roofs cited against the heat layer, with the 28 km grid named as the limit
5. **Shelters go on safe ground, near the slowest.** Evacuation towers and routes are what the minimum utopia's Smart list asks for

## What the live toolkit has to confirm

- For the chosen city: which districts each worst-case layer covers, and how many residents live in them (`check_city`, `export_features`), so "move homes from X to Y" is backed by a `call_id`
- That safe ground inside the boundary has room for everyone moved (land cover, slope)
- The zone rule per hazard in `list_layers`, which settles the location hypothesis

## Sources

- Hamburg: [deutschland.de on HafenCity](https://www.deutschland.de/en/topic/life/hamburger-hafencity-four-facts-flooding-concept), [PreventionWeb case study](https://www.preventionweb.net/resource/case-study/managing-flooding-hamburgs-hafencity), [Yale e360](https://e360.yale.edu/features/a_tale_of_two_northern_european_cities_meeting_the_challenges_of_sea_level_rise), [Bloomberg](https://www.bloomberg.com/news/features/2021-12-18/how-hamburg-learned-to-live-with-rising-water), [UKIM paper](https://repository.ukim.mk/bitstream/20.500.12188/34732/1/UPRUN%20paper_Sanja_Avramoska.pdf), [Climate-ADAPT green roof strategy](https://climate-adapt.eea.europa.eu/en/metadata/case-studies/four-pillars-to-hamburg2019s-green-roof-strategy-financial-incentive-dialogue-regulation-and-science), [hamburg.de Gründachstrategie](https://www.hamburg.de/politik-und-verwaltung/behoerden/bukea/themen/hamburgs-gruen/gruendach-und-gruene-fassaden/fragen-und-antworten/hamburger-gruendachstrategie)
- San Francisco: [Port of SF Waterfront Resilience Program](https://sfport.com/wrp), [Embarcadero resilience](https://www.sfport.com/wrp/embarcadero-seawall-resilience), [DBI soft-story program](https://sfdbi.org/SOFTSTORY), [NIST-indexed uptake study](https://www.nist.gov/node/1841271), [Structure magazine](https://www.structuremag.org/article/the-san-francisco-soft-story-ordinance/)
- Lisbon: [Euronews, sponge city](https://www.euronews.com/green/2025/09/24/permeable-soils-and-giant-tunnels-lisbon-is-becoming-a-sponge-city), [EU Green Forum, drainage master plan](https://green-forum.ec.europa.eu/green-business/green-public-procurement/good-practice-library/building-flood-resilience-lisbon-drainage-master-plan_en), [EIB project](https://www.eib.org/fr/projects/all/20160412?lang=en)
- Wellington: [earthquake resilience](https://wellington.govt.nz/services/rates-and-property/earthquake-prone-buildings/improving-earthquake-resilience), [heritage strengthening](https://wellington.govt.nz/arts-and-culture/heritage/seismic-strengthening), [adaptation](https://wellington.govt.nz/climate-change-sustainability-environment/climate-change/what-were-doing-about-climate-change/adaptation), [resilience strategy goal 2](https://wellington.govt.nz:443/-/media/wellington-city/about-wellington/resilient-wellington/files/strategy/8-j001767-100-resilience-strategy-web-goal2.pdf), [2016 disaster plan, The Post](https://www.pressreader.com/new-zealand/the-post-1022/20160930/281616714858952)
- Kōchi: [prefecture Nankai Trough measures (English)](https://kochi-foreigntalent.pref.kochi.lg.jp/wp-content/uploads/2025/10/南海トラフ地震対策_英語版.pdf), [The Star on evacuation towers](https://www.thestar.com.my/aseanplus/aseanplus-news/2025/12/23/nankai-trough-earthquake-not-all-evacuation-towers-in-japan-ready-for-major-tsunami), [HERP on 1946 subsidence](https://www.hp1039.jishin.go.jp/eqchreng/8-2-1.htm), [JSCE levee paper](https://www.jstage.jst.go.jp/article/jscejseee/69/4/69_I_1034/_article/-char/en), [prefecture 1946 record](https://www.pref.kochi.lg.jp/_files/00018913/nankai.pdf)
- Precedents: [Christchurch red zone, CCC](https://ccc.govt.nz/parks-and-gardens/explore-parks/residential-red-zone), [Ōtākaro Avon corridor history](https://ccc.govt.nz/parks-and-gardens/regenerationareas/otakaro-avon-river-corridor/history-and-background), [Kōtuitui 2024](https://doaj.org/article/32273332c8c84f3b9e3aa0f66125d3c3), [Yale e360 on Copenhagen](https://e360.yale.edu/features/copenhagen-sponge-cities), [NPR on Copenhagen](https://www.npr.org/2025/06/13/nx-s1-5340710/copenhagen-climate-change-solutions-flooding), [EEA delta cities report](https://climate-adapt.eea.europa.eu/en/metadata/publications/climate-change-adaptation-in-delta-cities/11303447/@@download/file), [Medellín, WEF](https://www.weforum.org/stories/2021/08/colombias-medellin-plants-green-corridors-to-beat-rising-heat/), [Medellín, PreventionWeb](https://www.preventionweb.net/news/colombia-green-corridors-help-reduce-heat-risk-medellin), [Medellín, NIES case study](https://ap-plat-ccca.nies.go.jp/adaptation-database/list/case-study?id=1231)
