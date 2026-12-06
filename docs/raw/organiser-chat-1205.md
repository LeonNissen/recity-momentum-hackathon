# Organiser chat, PangeAI challenge channel (Discord), 3 to 5 December 2026

The PangeAI challenge channel on the hackathon Discord, pasted by Leon on 5 December in four batches (up to 17:55, 18:16 to 18:52, 18:54 to 19:23, 19:48 to 20:21). Times are as Discord showed them (local time, PT); "Yesterday" in the paste is 4 December, all undated messages are 5 December. The log below is verbatim, link previews included; only blank lines were added between messages.

Who is who: posters marked "(PangeAI)" and **Marek Miltner** are the organisers (Marek is with PangeAI, per his 12:40 post). **brittanyperera** answers most scoring questions. Everyone else is a participant from another team. Only organiser answers count as rules; participant questions are context.

The scoring answers are already digested, with our reading of each, in [challenge-brief.md](../challenge-brief.md), section "Organiser statements". This file is the source; cite it when you quote the chat.

## Index: question → answer

| Time | Topic | Organiser answer, short | Effect on us |
|---|---|---|---|
| 12:33 | Where is the brief | https://show.pangeai.com/hackathon-brief/ | Full text in [pangeai-challenge-site.md](pangeai-challenge-site.md) |
| 13:18 | Pro plan for participants? | Free plan has all Pro features for hackathon attendees, even if the app does not say so | No upgrade needed ([credits.md](../credits.md)) |
| 13:20 | Slides | https://show.pangeai.com/utopia-vs-the-earth/ | Same deck as in [pangeai-challenge-site.md](pangeai-challenge-site.md) |
| 13:41 | How to get credits | No credit system; PangeAI/Geoffrey usage is unlimited during the hackathon | No rationing of toolkit calls |
| 15:03 | MCP tools | 8 MCP tools made for the hackathon, only via MCP, not in the app | [research/pangeai-mcp.md](../research/pangeai-mcp.md) |
| 15:08 | Real city or blank slate? | Improve resilience of existing cities/places, but you may change almost anything | Work on a real city |
| 15:32 | How is safety judged from a video? | They also get the GitHub repo; their agent Geoffrey assesses it | The repo must be agent-readable |
| 15:33 | Forecasts / warning time? | Assume all hazards of the location are "cranked up to 11" | Worst case, not a forecast |
| 15:36 | Does the two-hazard lock apply to the plan? | "The limits are on input": today's city only | A plan may empty a zone |
| 15:42 | Warning time before a flood? | Your call: cite or build a warning source for a lockdown window; for flash floods the infrastructure must hold | Warning systems are a design choice |
| 17:10 | Hazard covering 100 % of residents (quake) | Quake is scored through liquefaction; neutral only if `check_city` flags `city_wide` with nothing finer (heat) | Liquefaction row must fall |
| 17:10 | `built_m2` in `save_shapes` | Footprint, same as GHSL; floors as an extra property | Footprint in `built_m2` |
| 17:29 | Bonus model: aerial photos allowed? | Any aerial photos work, not only satellites | Orthophotos are fine |
| 17:29 | Bonus model: how are finds checked? | 10 drawn at random from everything found in the zone, 1 point per correct find; method must be in the repo | Report only sure finds (#i49) |
| 17:36 | Imperfect bonus model | No deduction for an imperfect model; "potentially" points for building and testing one | Backtests and limits count |
| 17:55 | Residents counted from? | Our `residents` attribute, scaled by the share of each district inside the zone | Hand in districts with residents |
| 17:55 | Do firebreaks change the wildfire zone? | No, zone fixed (WUI 2020 + 2017-24 burns); can be argued separately, vegetation clearing may cost Sustainable | Only moving out lowers the wildfire count |
| 18:21 | Save the whole city or only changed areas? | Whole city, unchanged areas included: they sum `residents` over our shapes to check everyone is still housed. Emptied areas can be left out | Hand in every district, not only the changed ones |
| 18:21 | How is Hazard-proof graded? | Hazard by hazard: points for each hazard with fewer people and buildings in the zone than today, none where it stays the same; more exposure anywhere else lowers the score | Every hazard must fall, none may rise |
| 18:22, 18:44 | A question not in the paste (about the film; "asking our design guy") | "go for it - PangeAI logo and intro still needed but otherwise, you're good to go on video flair" | Free film style, but keep the PangeAI logo and intro. The question itself is unknown (hypothesis: own film style instead of the demoreel plugin) |
| 18:52 | Can we change which tiles flood? | No: flood zones are fixed from the data; control where people and buildings go. Defences do not change re-run numbers but can be argued with data (e.g. a barrier taller than the toolkit's worst-case water level) | Same as the wildfire answer: only moving out counts, defences are argued separately |
| 18:54 | What is Flair? | Not an upgrade mechanic: our spin on the challenge, creativity, going beyond the minimum, presentation, out-of-the-box ideas | Flair is judged, not computed |
| 19:08 | Can we add new things (Flair, redesign), and with which tool? | Yes, urban redesign is encouraged; the toolkit does not build it (it reads data, `save_shapes` stores shapes, `read_sites` checks where they sit). Claude may build them into the 3D twin, with justification in code or video: makes sense, no crazy hazard exposure, adds benefit or is a cool addition. The video is a recording of the twin, so add things to the twin, not only to the video | Every added feature lives in the twin with a stated reason and its exposure |
| 19:23, 19:48 | Save the final plan with `save_shapes`? Where does the ref go? | Yes, the whole plan with `save_shapes`, `residents` and `built_m2` on each home shape. Ref(s) in the README, the shapes' GeoJSON committed in the repo, plus our team/org name so they can find our calls | README carries ref(s), GeoJSON path and team/org name |
| 20:17 | Who answers from now on | brittanyperera signs off; another PangeAI engineer joins about 45 min later and stays for the rest of the hack | — |

## Log, verbatim

Marek Miltner — 12/3/26, 2:42 AM
🌎 Earth General Intelligence 🚀🚀🚀 

Tomáš Bedrník (PangeAI) — Yesterday at 9:34 AM
EGI lessgooo 💪

dome — 12:22 PM
Where do we find the link to the challenge again? I wasn’t able to scan it during the presentation

brittanyperera (PangeAI) — 12:33 PM
https://show.pangeai.com/hackathon-brief/
PangeAI
Build Hard or Die Trying: brief and toolkit
A presentation shared with you by PangeAI.
Build Hard or Die Trying: brief and toolkit
I’m Brittany from PangeAI btw- here if you have any questions or need any help

Marek Miltner — 12:40 PM
The whole PangeAI team is rooting for you guys and we'll be available for the whole 24h for any questions 🚀🤙🎉🌎

Jan Kraus (PangeAI) — 12:56 PM
If you guys have any issues with connecting to our tools, let us know! We are ready to help. 🫡 Reach out with anything.

Shehryar Hassan — 1:14 PM
Will the Pro plan be given to us?

Tomáš Bedrník (PangeAI) — 1:18 PM
Free plan has all the Pro features for the hackathon attendees even if it doesn't say so in the app 🙌

Yassine Souissi — 1:18 PM
Can you send the slides?

Tomáš Bedrník (PangeAI) — 1:20 PM
https://show.pangeai.com/utopia-vs-the-earth/
PangeAI
Build Hard or Die Trying
A presentation shared with you by PangeAI.
Build Hard or Die Trying

brittanyperera (PangeAI) — 1:29 PM
and full brief attached further up if needed

Form [WCCL],  — 1:36 PM
How do we get the credits?
 [WCCL], 

Marek Miltner — 1:41 PM
There's no credits system - within the hackathon, usage of PangeAI/Geoffrey is unlimited 

brittanyperera (PangeAI) — 2:52 PM
Good luck all teams on the PangeAI project! Build hard everyone

Tomáš Bedrník (PangeAI) — 3:03 PM
As a reminder we've prepared 8 great MCP tools specifically designed to help you within the hackathon. Those tools are not available in our app, just through the MCP. More info in the brief
PangeAI
Build Hard or Die Trying: brief and toolkit
A presentation shared with you by PangeAI.
Build Hard or Die Trying: brief and toolkit

Max.gsnr — 3:03 PM
are we supposed to provide improvement ideas for a specific city or should we take the location of a vulnerable city and build a utopia in that place as if the actual vulnerable city didnt exist

Marek Miltner — 3:08 PM
The idea is more about improving resilience of existing cities/places but you are free to change and adapt pretty much anything

ChefLothar — 3:30 PM
How do you guys for example test wether the city is safe against hazards if we only give you a video in the end?

Luca — 3:31 PM
do we get a prediction of whats gonna happen? So do we know that a flood arrives? Can we build a city that needs preparation time?

Marek Miltner — 3:32 PM
Well we also get the github + that's what our Geo agent Geoffrey (pun intended hah) is exceptional at assessing

Marek Miltner — 3:33 PM
Not sure if I'm answering the right question (pls clarify if not), but you should assume all present hazards tied to the selected location are cranked up to 11

Luca — 3:34 PM
For example our city is running as usual. Then our weather ppl are telling us we will have floods in 2 days. Do we get this information in advance so that our city can go in lockdown flood for example?

Asheral — 3:35 PM
Quick question about the hazard lock (at least 2 hazards with ≥10,000 residents, or 5%, in the zone):

Does the lock only apply to today's city, i.e. when picking the city, or also to our plan?

Example: if we fully clear the flood zone, 0 people live there in our utopia. That's great for hazard-proof, but the hazard would then technically fall below the threshold. Does the lock use today's baseline from check_city, or do 2 hazards still need to be above the threshold in the finished plan?

Marek Miltner — 3:36 PM
Question from @Asheral :
Hi! Quick question about the hazard lock (at least 2 hazards with ≥10,000 residents, or 5%, in the zone):

Does the lock only apply to today's city, i.e. when picking the city, or also to our plan?

Example: if we fully clear the flood zone, 0 people live there in our utopia. That's great for hazard-proof, but the hazard would then technically fall below the threshold. Does the lock use today's baseline from check_city, or do 2 hazards still need to be above the threshold in the finished plan?

Thanks!

--- 
The limits are on input. Basically: take a location fulfilling requirements -> assume worst scenario -> create adaptation

brittanyperera (PangeAI) — 3:42 PM
The attention to detail is excellent ☺️. It's your utopia so it's your call- as in, if you know that flood warnings are already available in the city or you build a weather station/facility that gives you said warnings, then there's your time window for a lockdown. But also, if it's somewhere susceptible to flash floods with little to no warning, ideally you're infrastructure would be prepared for that

Fxx1400 — 4:56 PM
Two quick scoring questions:

If a hazard zone covers 100 % of a city's residents (e.g. earthquake shaking ≥ 0.1 g at 5 km resolution), nobody can be moved out of it inside the boundary. Is that hazard scored as neutral?
For save_shapes: should built_m2 be the building footprint (like the GHSL baseline in check_city) or the total floor area?

brittanyperera (PangeAI) — 5:10 PM
Not for quake. We score it through liquefaction, and you can still keep people out of those zones (but let me know if that's not the case for your location). It's only neutral if check_city flags it city_wide and there's nothing finer to compare, like heat.

Footprint would be the same as the GHSL number. If you want to show floors add them as another property is my recommendation

Asheral — 5:20 PM
Two quick questions about the +10 bonus model:

The brief says the model spots things "from satellite images alone". Do aerial orthophotos count as satellite imagery or does it have to be actual satellite data like Sentinel-2?

How do you pick the 10 finds you check: at random from everything the model outputs, or from a sample we provide? And is it one point per correct find? That decides whether we should report fewer but very sure finds, or as many as possible.

brittanyperera (PangeAI) — 5:29 PM
any aerial photos work just fine - the points are based on whether a team is able to gain analysis from imagery alone, so dont worry about it being satellites specifically
first 
We pick 10 at random from everything it finds in the zone 1 point per correct find. will also want to see how it was done in the github repo

lmk if this is clear

brittanyperera (PangeAI) — 5:36 PM
a functioning vision model is understandably hard to accomplish in a short amount of time, so an attempt at a good vision model is better than none. no points will be deducted if you submit something that isn't quite perfect. potentially points up for grabs for producing and testing it out in the first place, depending on how difficult this ends up being in the time-frame

Fxx1400 — 5:48 PM
Thanks for the answers so far! Two follow-ups:

When we save planned districts with save_shapes, does Geoffrey count residents in a hazard zone from our residents attribute, or from the 2025 population layer?
Is the wildfire zone fixed to the WUI 2020 map in the toolkit, or can firebreaks / non-flammable buffers in our plan change it in Geoffrey's re-run?

brittanyperera (PangeAI) — 5:55 PM
no worries at all! happy to help 🙂 

Geoffrey uses your residents attribute, scaled by how much of each district is in the zone 

The wildfire zone in the re-run is fixed (WUI 2020 + 2017-24 burns), so firebreaks won't change that number by default. But you can still make the case for them separately with your own data and your working, and we'll weigh it in. Just factor in that clearing vegetation could hit your Sustainable score and biodiversity, so worth weighing the trade off

Fxx1400 — 6:16 PM
Quick question on how Geoffrey compares a plan to today:

1) Should save_shapes cover the whole city (incl. unchanged areas with their residents), or only the areas a team changes? If only changed ones: does an emptied area need to be saved as a shape with residents = 0?

2) Is Hazard-proof graded by how many fewer people/buildings are in each zone, or is "fewer than today in every hazard" enough for full points?

brittanyperera (PangeAI) — 6:21 PM
Save the whole city, unchanged bits included, since we check everyone's still housed by adding up residents across your shapes. Emptied areas you can just leave out 

Hazard-proof is scored hazard by hazard: you get points for each one where fewer people and buildings are in the zone than today no points for where it stays the same, and if your changes make any hazard exposure greater elsewhere, that would impact you're score too.

brittanyperera (PangeAI) — 6:22 PM
asking our design guy on this one, will let you know asap

brittanyperera (PangeAI) — 6:44 PM
go for it - PangeAI logo and intro still needed but otherwise, you're good to go on video flair

Asheral — 6:44 PM
How do we do this? When there's a flood, are we just able to swap tiles or can we actually influence which tiles are effected?

Same goes for the flair, how / in what manner / using which tools can we "improve" a tile?

brittanyperera (PangeAI) — 6:52 PM
No tiles to swap- conditions are just that he flood zones are fixed from the data, so what you can either control is where people and buildings go and keep them out of the zones. 

OR you could get flood defences involved- they won't change the re-run numbers since the zones are fixed but you can make the case with data: eg build a barrier show it's taller than the worst-case water level in the toolkit, or some defence that could change where water goes. this is just guidance/suggestion btw, you're free to get creative with it

brittanyperera (PangeAI) — 6:54 PM
and flair isnt an upgrade mechanic,  just your spin on the challenge: creativity, going above the bare minimum, presentation, cool out-of-the-box ideas

Asheral — 7:02 PM
Thank you! But how can we implement this? If the only built-in tool is able to change the position of buildings/people, can we implement e.g. flair just by urban redesign or can we add new stuff?

If we can add new stuff, is there a tool for it or can we just tell Claude to add it to the video?

brittanyperera (PangeAI) — 7:08 PM
don't feel too restricted by what you cant do - as long as you stick to the locks and meet the overall goals, you're good.

You can add new stuff (urban redesign is encouraged) the toolkit just doesn't build it for you. Its tools read the data and save your shapes as shapes with save_shapes, check where they sit with read_sites. feel free to get claude to build them into the 3d twin, but should show justification either in the code or the video that it makes sense, doesnt cause crazy hazard exposure and either adds benefit or is just a cool addition to your utopia.

it's super fine for Claude to build them into your 3D twin. The video is a recording of that twin, so add things to the twin, not just the video

Ali — 7:23 PM
Quick question on submitting the plan: should the final plan be saved with save_shapes (whole city, residents + built_m2 per shape) so Geoffrey can re-score it? If yes, where do we put the shapes ref for judging, in the GitHub README or somewhere else? Thanks!

brittanyperera (PangeAI) — 7:48 PM
Yes, save the whole plan with save_shapes, residents + built_m2 on each home shape 
Put the ref(s) in your README, with the GeoJSON of the shapes committed in the repo too plus your team/org name so we can find your calls

brittanyperera (PangeAI) — 8:17 PM
I'll be signing off now, but there'll be another PangeAI engineer on the session in around 45 minutes and then for the rest of the hack for any more questions 🙂 good luck everyone! Excited to see the results

Fxx1400 — 8:21 PM
Thanks for your help!
