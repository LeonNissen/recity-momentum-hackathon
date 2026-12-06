# Coverage protocol: what the PangeAI toolkit holds for one city

Used on 5 December 2026 to fill the coverage matrix in `docs/research/pangeai-mcp-playground.md`. One run per city, all through the `pangeai` MCP tools. Inputs: the city's boundary ref (from `find_place`) and a centre point `[lon, lat]`.

## Calls

1. **Raster layers, city-wide statistics.** `read_sites` with `sites_ref` = boundary ref, three calls of 10 layers:
   - `flood_river, flood_river_rp100, flood_river_rp10, flood_coast, sea_level_2100, storm_tide_rp1000, quake_pga, liquefaction, landslide, wildfire`
   - `hot_days, cooling_degree_days, population, built_surface, land_cover, tree_height, greenness, water_occurrence, elevation, slope`
   - `biomass, solar_pvout, solar_ghi, wind_speed_100m, wind_power_100m, building_height_100m, night_lights, travel_time, soil_carbon, street_heat`

   A reply with `call_id: null` and a `pending` list is not finished: wait `retry_after_s` seconds and call again with exactly the same arguments, up to 10 times (`building_height_100m` waits on an Earth Engine export of a few minutes). If the third batch never finishes, call it once more without `building_height_100m` and record that layer as "did not finish".
2. **Feature counts, whole city.** `export_features` with `area: {"shapes_ref": <boundary ref>}` for each of `substations, power_plants, power_lines, railways, protected_areas, waterways, roads, buildings`. Record `payload.count`. Pending: call again after `retry_after_s`, up to 8 times. A refusal (too many features, children areas) is a result: record its message and the number of children, do not export the children. Do not download these files.
3. **Buildings sample.** `export_features` with `area: {"point": <centre>, "buffer_km": 2}`, `kind: "buildings"`. Download the file at once (the link dies after 5 minutes) into the scratchpad, never into the repo, and count: features, features with a height property greater than 0, features with a floor-count property. Report the property names found.
4. **Satellite scene.** `find_scenes` at the centre, `start` 2025-01-01, `end` 2026-12-05. Record the scene date.

## Logging

Every finished call (one with a `call_id`) is logged: save the complete tool answer as returned to a file in the scratchpad, then

```bash
uv run python tools/calllog.py add --tool <tool> --args '<arguments as sent, JSON>' --response @<file> --note "coverage protocol, <city>"
```

Unfinished "call again" answers need no log entry.

## Result file

`data/coverage/<city_slug>.json`:

```json
{
  "city": "Kōchi",
  "boundary_ref": "373614c6f34c6fc9",
  "centre": [133.5311, 33.5597],
  "layers": {
    "flood_river": {"state": "data", "stat": {"mean": 1.2, "max": 9.9}, "residents_in_zone": 190122, "call_id": "…", "note": ""}
  },
  "features": {"substations": {"count": 12, "call_id": "…", "note": ""}},
  "buildings_sample": {"count": 0, "with_height": 0, "with_floors": 0, "height_property": "", "call_id": "…"},
  "scene": {"date": "2025-03-23", "call_id": "…"},
  "surprises": ["…"]
}
```

`state` is one of: `data` (values returned), `zero` (returned, everything 0 or one trivial class), `null` (returned null: copy the `reason`), `not_available` (layer not live), `did_not_finish`. For class layers put the class shares in `stat`. Copy numbers from the answer, never estimate.

Quirk seen on 5 December: for a polygon, `population`'s `mean` field holds the total residents in the polygon, not a mean.
