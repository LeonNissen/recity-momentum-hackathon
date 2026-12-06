// What each toolkit layer is called in the app, how it is drawn, and its zone rule.
// Zone rules and worst cases are PangeAI's, from `list_layers` (docs/research/pangeai-mcp.md).

const BLUES = [[20, 40, 90], [40, 110, 200], [90, 190, 250], [220, 245, 255]];
const TEALS = [[10, 50, 70], [20, 140, 150], [120, 230, 210], [235, 255, 245]];
const REDS = [[70, 15, 25], [190, 40, 40], [250, 130, 60], [255, 235, 160]];
const PURPLES = [[45, 20, 80], [130, 60, 190], [215, 140, 245], [250, 225, 255]];
const BROWNS = [[60, 35, 15], [160, 95, 35], [230, 170, 80], [255, 235, 190]];
const FIRE = [[80, 20, 0], [220, 80, 10], [255, 170, 40], [255, 245, 170]];
const MAGMA = [[30, 15, 70], [140, 40, 130], [240, 100, 90], [255, 230, 150]];
const GREYS = [[40, 45, 55], [120, 130, 145], [200, 205, 215], [250, 250, 252]];
const SUN = [[70, 40, 10], [210, 130, 20], [255, 210, 60], [255, 255, 200]];
const WIND = [[15, 40, 60], [30, 120, 160], [110, 210, 220], [235, 255, 255]];
const GREENS = [[20, 45, 25], [40, 130, 60], [140, 210, 100], [240, 255, 190]];
const TERRAIN = [[30, 80, 60], [130, 160, 80], [200, 180, 130], [245, 240, 235]];

// One colour per class, mild to severe.
const FIVE_CLASSES = [[70, 90, 110], [110, 150, 120], [235, 200, 80], [240, 130, 50], [215, 45, 45]];
const WILDFIRE_CLASSES = [
  [50, 90, 150], // water
  [240, 90, 40], // WUI intermix, forest
  [250, 150, 40], // WUI interface, forest
  [245, 200, 70], // WUI intermix, grassland
  [250, 225, 130], // WUI interface, grassland
  [40, 110, 60], // wildland, forest
  [130, 170, 90], // wildland, grassland
  [120, 120, 135], // dense built-up
  [80, 85, 95], // other land cover
];

export const GROUPS = [
  {
    title: 'The six worst cases of the brief',
    layers: [
      {
        id: 'flood_river', label: 'River flood', ramp: BLUES, hideZero: true,
        worst: '1-in-500-year river flood',
        rule: 'In the zone: depth over 0 and not permanent water. Catchments under 500 km² are not modelled.',
      },
      {
        id: 'flood_coast', label: 'Storm tide and sea level', ramp: TEALS, hideZero: true,
        worst: '1-in-1000-year storm tide on 2100 sea level',
        rule: 'In the zone: below the coastal flood level and connected to the sea. Defences are not modelled. The band is already the share of each cell in the zone.',
      },
      {
        id: 'quake_pga', label: 'Quake shaking', ramp: REDS,
        worst: '475-year shaking',
        rule: 'Shaking alone is not a zone. It counts together with liquefaction, at 0.1 g or more. Cells are 5 km.',
      },
      {
        id: 'liquefaction', label: 'Liquefaction', ramp: PURPLES, hideZero: true, classColors: FIVE_CLASSES,
        worst: 'the map, where shaking reaches 0.1 g',
        rule: 'In the zone: class high or very high, and shaking of at least 0.1 g. Cells are 1 km.',
      },
      {
        id: 'landslide', label: 'Landslide', ramp: BROWNS, hideZero: true, classColors: FIVE_CLASSES,
        worst: 'the map',
        rule: 'In the zone: class moderate or above. Cells are 1 km.',
      },
      {
        id: 'hot_days', label: 'Heat', ramp: REDS,
        worst: 'days above 35 °C a year, 2041 to 2060',
        rule: 'In the zone at 30 days or more. Cells are about 28 km, so the whole city is in or out.',
      },
    ],
  },
  {
    title: 'Also counted by the server',
    layers: [
      {
        id: 'wildfire', label: 'Wildfire', ramp: FIRE, hideZero: true, classColors: WILDFIRE_CLASSES,
        worst: 'homes at the wildland edge (2020) and burns 2017 to 2024',
        rule: 'In the zone: one of the four wildland-urban-interface classes, or burned in any year 2017 to 2024.',
      },
    ],
  },
  {
    title: 'People and buildings',
    layers: [
      { id: 'population', label: 'Residents 2025', ramp: MAGMA, hideZero: true },
      { id: 'built_surface', label: 'Built surface 2025', ramp: GREYS, hideZero: true },
    ],
  },
  {
    title: 'Sun, wind, cooling',
    layers: [
      { id: 'solar_pvout', label: 'Solar panel yield', ramp: SUN },
      { id: 'solar_ghi', label: 'Sunshine on flat ground', ramp: SUN },
      { id: 'wind_speed_100m', label: 'Wind speed at 100 m', ramp: WIND },
      { id: 'wind_power_100m', label: 'Wind power at 100 m', ramp: WIND },
      { id: 'cooling_degree_days', label: 'Cooling degree days 2041 to 2060', ramp: REDS },
    ],
  },
  {
    title: 'Land',
    layers: [
      { id: 'elevation', label: 'Elevation', ramp: TERRAIN },
      { id: 'slope', label: 'Slope', ramp: BROWNS },
      { id: 'tree_height', label: 'Tree height 2020', ramp: GREENS, hideZero: true },
      { id: 'greenness', label: 'Greenness 2024', ramp: GREENS },
      { id: 'biomass', label: 'Carbon in plants 2010', ramp: GREENS, hideZero: true },
    ],
  },
];

export const LAYERS = Object.fromEntries(GROUPS.flatMap((group) => group.layers).map((layer) => [layer.id, layer]));

// The hazards check_city counts, in the order the brief lists its worst cases.
export const HAZARD_ORDER = ['flood_river', 'flood_coast', 'quake_pga', 'liquefaction', 'landslide', 'hot_days', 'wildfire'];

export const HEIGHT_SOURCE = {
  height: { label: 'Height in the data', color: [70, 200, 150] },
  floors: { label: 'Floor count only', color: [240, 190, 70] },
  none: { label: 'No height, no floors', color: [125, 130, 145] },
};

export const HEIGHT_RAMP = [[60, 70, 110], [90, 150, 220], [250, 200, 90], [250, 90, 70]];

// The feature kinds of `export_features` besides buildings, in drawing order (bottom to top).
// Colours are ours. `on` is what a city opens with: the power grid and the railways.
export const FEATURES = [
  { id: 'protected_areas', label: 'Protected areas', shape: 'area', color: [70, 200, 120], on: false },
  { id: 'waterways', label: 'Waterways', shape: 'line', color: [80, 170, 255], on: false },
  { id: 'roads', label: 'Roads', shape: 'line', color: [205, 210, 220], on: false },
  { id: 'railways', label: 'Railways', shape: 'line', color: [255, 120, 185], on: true },
  { id: 'power_lines', label: 'Power lines', shape: 'line', color: [255, 190, 60], on: true },
  { id: 'substations', label: 'Substations', shape: 'point', color: [255, 235, 90], on: true },
  { id: 'power_plants', label: 'Power plants', shape: 'point', color: [120, 240, 255], on: true },
];

// Power lines by the toolkit's `voltage_class`.
export const VOLTAGE = {
  gte_550: { label: '550 kV and above', color: [255, 60, 120], width: 3.4 },
  '330_550': { label: '330 to 550 kV', color: [255, 80, 70], width: 3 },
  '220_330': { label: '220 to 330 kV', color: [255, 115, 55], width: 2.6 },
  '100_220': { label: '100 to 220 kV', color: [255, 150, 50], width: 2.2 },
  lt_100: { label: 'under 100 kV', color: [255, 215, 80], width: 1.5 },
  unknown: { label: 'voltage not given', color: [150, 155, 170], width: 1 },
};

// Roads by rank (set in tools/build_twin_data.py): width in pixels and brightness.
export const ROAD_RANKS = [
  { label: 'motorway, trunk, primary', width: 2.6, alpha: 255 },
  { label: 'secondary, tertiary', width: 1.7, alpha: 220 },
  { label: 'residential', width: 1, alpha: 150 },
  { label: 'service, paths, footways', width: 0.6, alpha: 90 },
];
