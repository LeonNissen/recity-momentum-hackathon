// Projector-sized 3D view of the same committed evidence as the explorer (#i211).
import { explanation, format, LABELS } from '../src/plan-explanation.js';

export const WHY_STOPS = {
  landslide: { cell: 'r121c125', label: 'Restored slope', offset: [180, -280, 300], aim: 8 },
  receiving: { cell: 'r144c142', label: 'Receiving block', offset: [180, -260, 340], aim: 25 },
  heritage: { cell: 'r149c139', label: 'Kept heritage', offset: [150, -240, 260], aim: 12 },
};

export function whyContent(data, cell) {
  const e = explanation(data, cell);
  const empty = cell.today <= .01 && cell.after <= .01;
  const title = e.emptied ? cell.held ? 'Buildings stay, homes move' : 'Homes leave the slope' : e.receiving ? 'Homes grow here' : cell.held ? 'Keep the historic fabric' : empty ? 'No homes are added' : 'Homes stay here';
  const heading = e.emptied && !e.exposed.includes('landslide') ? 'Homes leave mapped danger' : title;
  const why = e.emptied && e.exposed.length
    ? `The adopted rule moves residents out of every cell touched by ${e.exposed.map(h => LABELS[h].toLowerCase()).join(', ')}${cell.held ? ', while the historic buildings stay standing' : ''}.`
    : e.receiving ? `The plan adds homes on built-up ground outside the five mapped zones, under the ${data.rules.maxFloors}-floor planning cap.`
      : cell.held ? empty ? 'The heritage rule retains these buildings and prevents extra homes; the saved plan shows no residents here.' : 'The heritage rule keeps these buildings and prevents extra homes; this cell’s residents stay outside the five mapped zones.'
        : empty ? 'The saved plan shows no residents here and adds no homes; a more specific optimiser reason was not recorded.'
        : 'The saved plan keeps residents here; a more specific optimiser reason was not recorded.';
  const hazards = data.hazards.map((id, i) => {
    const share = cell.zoneShares[i];
    const classes = data.classBands[id];
    const dominant = cell.layerClasses[i].map((value, j) => ({value, j})).filter(v => v.value !== null && v.value > 0).sort((a, b) => b.value - a.value)[0];
    const value = id === 'flood_river' ? cell.layerValues[i] === null ? '' : `${format(cell.layerValues[i], 2)} m` : id === 'flood_coast' ? ''
      : dominant ? classes[dominant.j].split(':').slice(1).join(':').replace('non-WUI dense built-up', 'built-up').replace(/, (forest\/shrubland\/wetland|grassland)/, '') : '';
    return { id, label: LABELS[id], share, value,
      status: share === null ? 'Not modelled' : share > 0 ? `In · ${format(share * 100, 1)}%` : 'Out',
      band: id === 'flood_coast' ? id : `${id}:in_zone` };
  });
  const flows = e.flows.slice(0, 2).map(f => {
    const other = e.receiving ? f.origin_district : f.destination_district;
    return { ...f, other, label: other === cell.district ? 'Within the same district' : `${e.receiving ? 'From' : 'To'} district ${other}` };
  });
  return { ...e, title: heading, why, hazards, flows, allFlows: e.flows,
    flowTitle: e.receiving ? 'Where this district receives people from' : e.emptied ? 'Where this district moves' : 'Residents stay here',
    land: cell.held ? 'Historic buildings retained' : e.restored ? cell.measure || cell.kind : e.receiving ? 'Homes on already built-up land' : 'No mapped land-use change' };
}

export function whyPose(cell, stop) {
  return { target: [cell.x, cell.y, cell.z + stop.aim], eye: [cell.x + stop.offset[0], cell.y + stop.offset[1], cell.z + stop.offset[2]] };
}
