// The whole-city buildings as PMTiles vector tiles (#i14), drawn by MapLibre itself as a
// fill-extrusion layer. The GeoJSON sets stay on deck.gl; this path exists because the whole
// city as one GeoJSON is too heavy to host (Seattle: 110 MB against 27 MB of tiles, of which
// a view loads only the tiles it shows).
//
// The style expressions mirror buildingHeight() of raster.js: the height in the data first,
// then floors times METRES_PER_FLOOR, then the placeholder.
import { HEIGHT_RAMP, HEIGHT_SOURCE } from './catalogue.js';
import { METRES_PER_FLOOR, PLACEHOLDER_HEIGHT } from './raster.js';

export const TILE_LAYER = 'tile-buildings';
const sourceId = (cityId) => `tile-buildings-${cityId}`;
const rgb = (color) => `rgb(${color.join(',')})`;

/** Drawn height of a building in metres, as a MapLibre expression. */
export function heightExpression() {
  return [
    'case',
    ['has', 'height_m'], ['get', 'height_m'],
    ['has', 'num_floors'], ['*', ['get', 'num_floors'], METRES_PER_FLOOR],
    PLACEHOLDER_HEIGHT,
  ];
}

/** Fill colour as a MapLibre expression: by where the height comes from, or by the drawn height. */
export function colorExpression(mode) {
  if (mode === 'height') {
    const last = HEIGHT_RAMP.length - 1;
    const stops = HEIGHT_RAMP.flatMap((color, index) => [(60 * index) / last, rgb(color)]);
    return [
      'case',
      ['any', ['has', 'height_m'], ['has', 'num_floors']],
      ['interpolate', ['linear'], heightExpression(), ...stops],
      rgb(HEIGHT_SOURCE.none.color),
    ];
  }
  return [
    'case',
    ['has', 'height_m'], rgb(HEIGHT_SOURCE.height.color),
    ['has', 'num_floors'], rgb(HEIGHT_SOURCE.floors.color),
    rgb(HEIGHT_SOURCE.none.color),
  ];
}

/**
 * Puts the tile buildings of one city on the map, or takes them off (tiles = null).
 * `url` is the address of the .pmtiles file; the pmtiles protocol must be registered.
 */
export function syncTileBuildings(map, { cityId, tiles, url, colorMode, hide = null }) {
  const wanted = tiles ? sourceId(cityId) : null;
  const layer = map.getLayer(TILE_LAYER);
  if (layer && layer.source !== wanted) map.removeLayer(TILE_LAYER);
  for (const id of Object.keys(map.getStyle().sources)) {
    if (id.startsWith('tile-buildings-') && id !== wanted) map.removeSource(id);
  }
  if (!wanted) return;
  if (!map.getSource(wanted)) map.addSource(wanted, { type: 'vector', url: `pmtiles://${url}` });
  if (!map.getLayer(TILE_LAYER)) {
    map.addLayer({
      id: TILE_LAYER,
      type: 'fill-extrusion',
      source: wanted,
      'source-layer': tiles.layer,
      paint: {
        'fill-extrusion-height': heightExpression(),
        'fill-extrusion-color': colorExpression(colorMode),
        'fill-extrusion-opacity': 1,
      },
    });
  } else {
    map.setPaintProperty(TILE_LAYER, 'fill-extrusion-color', colorExpression(colorMode));
  }
  // `hide` names a property; buildings that carry it are not drawn (the plan view of a city style).
  const filter = hide ? ['!', ['has', hide]] : null;
  if (JSON.stringify(map.getFilter(TILE_LAYER) ?? null) !== JSON.stringify(filter)) map.setFilter(TILE_LAYER, filter);
}

/** The building under a screen point, as the properties the detail panel shows; null if none. */
export function pickTileBuilding(map, point) {
  if (!map.getLayer(TILE_LAYER)) return null;
  const [hit] = map.queryRenderedFeatures(point, { layers: [TILE_LAYER] });
  if (!hit) return null;
  const { n: _n, ...properties } = hit.properties;
  return properties;
}
