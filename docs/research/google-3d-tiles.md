# Google's photorealistic 3D city as the mesh for our shots (#i103)

Felix, 5 December about 20:45 PT, after the four shots of #i62: "es gibt doch so nice 3d modelle einfach google maps ist so nice. wir können auch lokal bisschen ausprobieren". He means Google's Photorealistic 3D Tiles (Map Tiles API): a textured photogrammetry mesh with real facades and roofs, in place of our extruded boxes.

State, 5 December 23:00 PT: read the terms and the paths, nothing built, no key exists. Quotes were read from Google's pages on 5 December through a fetch tool that shortens long passages; the Google Maps Platform Terms of Service (section 3.2.3) and the Service Specific Terms were not read.

## Verdict

| Use | Verdict | Why |
|---|---|---|
| Tiles downloaded into Blender, rendered with Cycles (locally or on Modal) | **Not allowed by the policy page** | Storing tiles, offline use and building content from them are each named as forbidden, quotes below |
| Tiles streamed live in the twin (deck.gl), our blocks, flood and data drawn on top, the screen recorded | **The intended use; the recording is a grey zone** | Live display with attribution and own overlays is allowed. The only video rule on the page is for promotional videos: 30 seconds at most |
| Any use from a Google Cloud project with a billing address in the European Economic Area | **Blocked for new projects** | The API answers 403 for these tiles, quote below |

So the Blender path with Google's mesh is off. The Google mesh can only come in through the twin, and only if the key's project is not an EEA one.

## What Google's pages say

Source for all but the last row: <https://developers.google.com/maps/documentation/tile/policies>

| Topic | Quote | Section |
|---|---|---|
| Storing | "you must not pre-fetch, index, store, or cache any Content except under the limited conditions stated in the terms." | Pre-fetching, caching, or storage of content |
| Offline | "You may not use Map Tiles API for any non-visualization use cases, such as:" ... "Offline uses, including for any of the above" | same |
| Export | "Don't export, extract, or scrape Google Maps Content for use outside the Services." | Data storage, caching, and scraping |
| Derived content | "Don't create content based on Google Maps Content." with the example "build 3D or terrain models" | Derived content restrictions |
| Own objects on top | "You may overlay your own 3D objects on Photorealistic 3D Tiles as long as the 3D objects aren't" extracted, traced or derived from the tiles (end of the sentence paraphrased) | Geodata overlays with Photorealistic 3D Tiles |
| Video | "The promotional video must be no more than 30 seconds in length." It must be about the capabilities of the application, be marked "for promotional purposes only", carry the attribution, and not be resold. Nothing on the page covers other recordings | Video creation featuring Map Tiles API |
| Attribution | "Attribution should take the form of the Google Maps logo whenever possible." and "You must aggregate, sort, and display in a line, all attributions for displayed tiles; usually along the bottom of the rendering." The string is in each tile's glTF `asset.copyright` | Display Google Maps attribution; Photorealistic 3D Tiles |
| EEA | "Photorealistic 3D tiles are not available." and "The Map Tiles API will throw a `403` HTTP error when you request these types of tiles from EEA projects." Applies to projects created after 8 July 2025 that are linked to an account with an EEA billing address, and to older ones no longer in the "Unmodified State" (term not looked up) | <https://developers.google.com/maps/comms/eea/map-tiles> |

Our redesign blocks, flood surface and data layers come from the toolkit exports and the plan, not from Google's mesh, so they meet the overlay rule.

## The twin path

The twin runs deck.gl 9.4 on MapLibre (`twin/package.json`). deck.gl's `Tile3DLayer` reads Google's tileset from `https://tile.googleapis.com/v1/3dtiles/root.json`, the key sent as the header `X-GOOG-API-KEY`; other deck.gl layers stack on top. Not built or tested here; as read from the deck.gl and Google docs through a research agent, API shape to be checked against Context7 before coding.

- The organisers want the video to be a recording of the twin, so this path serves the hand-in directly
- Today's buildings in the twin would be hidden where Google's mesh shows; the mesh cannot be edited, so emptied cells cannot be shown as emptied, only covered by our parks and blocks
- Attribution line and Google Maps logo must be in frame in every recording
- A story film longer than 30 seconds of Google's mesh is outside the one video rule we found

## The key, steps for Felix

Not done; creating a key and a billing account is Felix's ([AUTO-2]). Source: <https://developers.google.com/maps/documentation/tile/get-api-key>

1. Google Cloud console, a project with billing enabled (needs a card). If the billing address is in the EEA and the project is new, stop: the tiles answer 403
2. APIs and services, enable **Map Tiles API**
3. Keys and credentials, **Create credentials**, **API key**
4. Restrict the key: API restriction to Map Tiles API only; application restriction by HTTP referrer (`http://localhost:*` for the local twin)
5. Put it in `.env` as `GOOGLE_MAPS_API_KEY=...` ([SEC-1]: never in git, a ticket or a doc)

Cost as read from the pricing page (not checked against a bill): 1,000 root tileset requests a month free, then $6 per 1,000; one root request covers at least three hours of tile requests. Quota: 10,000 root requests a day.

## Without Google

The box model of #i62 stays the carrier for the redesign and the fallback for the film; making it look better is #i103 (roofs, facades, trees). An open textured city mesh of Seattle was not searched for yet.
