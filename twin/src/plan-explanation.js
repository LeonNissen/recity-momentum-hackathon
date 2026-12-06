// Saved evidence only. No household matching and no inferred per-cell LP attribution (#i206).
export const PLAN_SOURCE = 'data/rehousing/seattle-plan-compact_sponge.tif';
export const STYLE_SOURCE = 'data/styles/seattle-compact_sponge.geojson';
export const OD_SOURCE = 'data/relocation-proof/od.csv';
export const LABELS = { flood_river: 'River flood', flood_coast: 'Coastal flood', liquefaction: 'Liquefaction', landslide: 'Landslide', wildfire: 'Wildfire edge' };

export function evidenceIndex(data) {
  return new Map(data.cells.map(row => [row[0], Object.fromEntries(data.fields.map((key, i) => [key, row[i]]))]));
}

export function cellIdAt(data, lon, lat) {
  const [a, b, x, d, e, y] = data.transform;
  const determinant = a * e - b * d;
  const col = Math.floor((e * (lon - x) - b * (lat - y)) / determinant);
  const row = Math.floor((-d * (lon - x) + a * (lat - y)) / determinant);
  return `r${row}c${col}`;
}

export function cellCentre(data, cell) {
  const [a, b, x, d, e, y] = data.transform;
  return [x + a * (cell.col + .5) + b * (cell.row + .5), y + d * (cell.col + .5) + e * (cell.row + .5)];
}

// The model JSON rounds to three decimals; a real allocation change must remain visible.
export function modelPopulationDiffers(cell, shown) {
  return Boolean(shown && (Math.abs(shown.before - cell.today) > .1 || Math.abs(shown.after - cell.after) > .1));
}

export function explanation(data, cell) {
  const change = cell.after - cell.today;
  const exposed = data.hazards.filter((_, i) => cell.zoneShares[i] !== null && cell.zoneShares[i] > 0);
  const receiving = change > .01;
  const emptied = cell.today > .01 && cell.after <= .01;
  const restored = !['kept', 'new homes'].includes(cell.kind);
  const decision = emptied ? 'Emptied of residents' : receiving ? 'Receives residents' : change < -.01 ? 'Fewer residents' : 'Residents kept';
  const land = cell.held ? 'Historic buildings kept standing' : restored ? `Restored to green · ${cell.measure || cell.kind}` : receiving ? 'New homes on existing built-up ground' : 'No mapped land-use intervention';
  const rules = [];
  if (emptied && exposed.length && data.rules.emptyHazardZones) rules.push({
    text: `This cell touches ${exposed.map(h => LABELS[h].toLowerCase()).join(', ')}. The adopted hard rule empties every cell touching any scored zone.`,
    source: 'tools/rehousing.py', field: 'solve_full: empty_hazard_zones; tools/styles.json: Seattle compact_sponge',
  });
  else if (receiving) rules.push({
    text: 'The saved plan puts additional homes here. Receiving ground is restricted to the built-up share, outside all five mapped zones and their required margins.',
    source: 'tools/styles.json', field: '_shared.by_city.seattle and receiving_classes',
  });
  else rules.push({text: 'The saved plan keeps this population. The data does not identify which constraint, or tie between equally good solutions, made this particular cell stay.', source: PLAN_SOURCE, field: 'population_today / population_plan'});
  rules.push({text: 'Across the city: reduce mapped hazard exposure first, then move the fewest residents, then minimise district-to-district travel. These are global priorities; a cell-specific ranking or binding-constraint trace was not saved.', source: 'tools/rehousing.py', field: 'solve_full; _shorten_moves'});
  if (cell.held) rules.push({text: 'Heritage rule: buildings stay and no new homes arrive. Residents still leave if the cell touches a scored zone; kept buildings do not mean occupied buildings.', source: 'tools/heritage.py', field: 'kept_cells; data/heritage/seattle-districts.geojson'});
  if (cell.margin) rules.push({text: `This cell is in the no-new-homes mask around a flood or wildfire zone (${data.rules.marginCells}-cell margin, including the zone itself). This prevents arrivals; it does not by itself force departures.`, source: 'tools/rehousing.py', field: 'edge_margin; tools/styles.json: margin_cells'});
  rules.push({text: `Density cap: at most ${data.rules.maxFloors} floors, with land reserved for open space and services. This is a planning capacity rule, not an approved building design.`, source: 'tools/styles.json', field: 'compact_sponge.max_floors; designer.fit_height_limit'});
  rules.push({text: `Town edge: receiving ground must be within ${data.rules.edgeM} m of an already settled cell. Here: ${format(cell.townDistanceM)} m by the solver grid-distance convention.`, source: 'tools/rehousing.py', field: 'city_inputs.to_settled_m; evaluate.edge_m'});
  if (cell.nearRail) rules.push({text: `This cell is within the modelled ${data.rules.railReachM} m rail catchment. The rule preserves total residents near rail across the city; it does not require this cell to keep its residents.`, source: 'tools/rehousing.py', field: 'RAIL_REACH_M; solve_full.keep'});
  const flowKey = receiving ? 'destination_district' : 'origin_district';
  const flows = change > .01 || change < -.01 ? data.flows.filter(f => f[flowKey] === cell.district).sort((a, b) => b.residents - a.residents) : [];
  return { cell, decision, land, rules, exposed, receiving, emptied, restored, flows, flowKey,
    capacity: data.receiving[cell.id], restoration: data.restored[cell.id] };
}

export function format(value, places = 1) {
  return value === null || value === undefined ? 'not modelled' : value.toLocaleString('en-US', { maximumFractionDigits: places });
}
