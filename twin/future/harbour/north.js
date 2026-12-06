import { steel, red, timber, dark } from './geometry.js';
import { boardwalk, tree } from './waterfront.js';
import { cruise, launch, yacht, ferry } from './vessels.js';

function riprap(frame, points, phase = 'shared', width = 5, walk = false) {
  for (let i = 1; i < points.length; i++) {
    const [x, y] = points[i - 1],
      [a, b] = points[i],
      l = Math.hypot(a - x, b - y);
    const f = frame((x + a) / 2, (y + b) / 2, (Math.atan2(b - y, a - x) * 180) / Math.PI, phase);
    f.box(0, 0, -1, l, width, 2.1, 0x717979);
    if (walk) f.box(0, 0, 1.1, l, width * 0.6, 0.26, 0xc8b796);
    for (let u = -l / 2; u < l / 2; u += 2.6)
      for (const s of [-1, 1]) {
        const d = 2 + f.random() * 3;
        f.shape(
          'rock',
          u,
          s * width * (0.35 + f.random() * 0.24),
          -0.65,
          d,
          d * 0.8,
          d * 0.54,
          [0x656c67, 0x77746b, 0x929187][Math.floor(3 * f.random())],
          1800,
          360 * f.random(),
        );
      }
  }
}
function float(f, l, w = 2.6) {
  f.box(0, 0, 0.29, l, w, 0.49, timber);
  f.contact(0, -0.35, l + 1, w + 1);
  for (let x = -l / 2 + 2; x < l / 2; x += 19)
    f.shape('post', x, w * 0.44, -0.5, 0.35, 0.35, 2.65, dark, 1800);
}
function slips(f, n, reserve = 0) {
  float(f, n * 9 + 4);
  for (const s of [-1, 1]) {
    for (let i = 0; i <= n - reserve; i++) {
      const x = (i - n / 2) * 9;
      float(f.child(x, 7 * s, 0, 90), 12, 0.88);
      if (i < n - reserve && f.random() < 0.74) {
        const l = 8 + f.random() * 6;
        yacht(
          f.child(x + 4.5, s * (l / 2 + 2), 0, s * 90 + (f.random() > 0.5 ? 180 : 0)),
          l,
          f.random() < 0.7,
        );
      }
    }
  }
}
// Tie elevated pier decks into the surveyed bank's inland path. The
// sloping section bears on piles until the deck meets the planted grade.
function landing(f, length, width, start, end) {
  f.beam([0, 0, start - 0.2], [length, 0, end - 0.2], width, timber, 0, 0.4);
  for (const side of [-1, 1]) {
    const y = side * (width / 2 - 0.2);
    f.beam([0, y, start + 0.95], [length, y, end + 0.95], 0.12, steel, 900);
    for (let x = 1; x < length; x += 5) {
      const h = start + ((end - start) * x) / length;
      f.shape('post', x, y, -1, 0.38, 0.38, h + 1.95, dark);
    }
  }
}
function marina({ frame }) {
  // The source raster fills the marina basin as a flat apron. Water covers
  // that apron only in Today. The restored marsh stays exposed in the plan.
  const basin = frame(-3752, 2372, 0, 'today');
  basin.shape('basin', 0, -39, -0.3, 652, 334, 1.64, 0x568584);
  const water = basin.child(0, 0, 1.35);
  float(water.child(0, 120), 620, 4);
  // The surveyed fuel building belongs on a supported float at the end of E dock.
  boardwalk(frame(-3763, 2246, 90, 'today'), 33, 14, 2.25);
  boardwalk(frame(-3761, 2272, 90, 'today'), 24, 3, 2.25);
  for (let i = 0; i < 6; i++) boardwalk(frame(-4039 + i * 112, 2502, 90, 'today'), 20, 3, 2.2);
  for (let i = 0; i < 11; i++) {
    const n = i === 5 ? 23 : 21 + (i % 4);
    slips(water.child(-287 + i * 56, 119 - (n * 9 + 4) / 2, 0, 90), n, i >= 4 && i <= 6 ? 2 : 0);
  }
  riprap(
    frame,
    [
      [-4075, 2240],
      [-3580, 2163],
      [-3428, 2198],
    ],
    'shared',
    7,
  );
  // The outer floating landing follows the seaward edge of the tidal gardens.
  const refuge = frame(-3810, 2154, -9, 'plan');
  slips(refuge, 17);
  boardwalk(refuge.child(0, 160.5, 0, 90), 300, 4, 2.8);
  refuge.beam([0, 12, 2.8], [0, 0, 0.77], 2.5, steel, 0, 0.24);
  landing(refuge.child(0, 310.4, 0, 90), 28, 4, 2.8, 1.88);
  const smith = frame(-3098, 2385, 0, 'today');
  smith.box(0, 0, -1, 104, 597, 4, 0xa9a89c);
  cruise(frame(-3178, 2247, 90, 'today'), 279);
  boardwalk(frame(-3172, 2360), 39, 5, 3);
}
function bell({ frame }) {
  cruise(frame(-601, 335, 140), 281);
  boardwalk(frame(-584, 355, 140, 'plan'), 261, 6, 3.5);
  const access = frame(-652, 454, 50, 'plan');
  boardwalk(access.child(15, 0), 96, 5, 3.5);
  landing(access.child(62.9, 0), 20, 5, 3.5, 3.46);
  const quay = frame(-582, 362, 140, 'today');
  quay.box(0, 0, -1, 288, 18, 4, 0xa4a79e);
  const b = frame(-407, 259, -39);
  float(b.child(0, 0), 148, 3.2);
  for (let i = 0; i < 4; i++) {
    const arm = b.child(-55 + i * 36, 21, 0, 90);
    float(arm, 40);
    for (let j = 0; j < 4; j++) yacht(arm.child(-14 + j * 9, 9, 0, 90), 12 + (j % 2) * 2, j % 3 !== 0);
  }
  riprap(
    frame,
    [
      [-480, 303],
      [-356, 193],
      [-322, 194],
    ],
    'shared',
    3,
  );
  for (const [x, y, l, w] of [
    [-742, 549, 200, 53],
    [-942, 689, 185, 51],
    [-1057, 790, 199, 45],
  ]) {
    const f = frame(x, y);
    f.shape('pier', 0, 0, -1, l, w, 4, timber);
    for (let i = -l * 0.31; i < l / 2; i += 6) f.shape('post', i, -w * 0.5, -1, 0.72, 0.72, 4, dark, 1800);
  }
}
function park({ frame }) {
  // Folded red steel planes and the Z-shaped path over the rail corridor.
  const f = frame(-1056, 1028);
  const path = [
    [-133, -78, 2],
    [-32, -25, 10],
    [-82, 14, 13],
    [61, 63, 22],
  ];
  for (let i = 1; i < path.length; i++) {
    const [x, y, z] = path[i - 1],
      [a, b, h] = path[i];
    f.beam([x, y, z - 2.8], [a, b, h - 2.8], 32, i === 2 ? 0x77884e : 0x829961, 0, 5);
    for (const side of [-1, 1]) {
      const len = Math.hypot(a - x, b - y),
        dx = (-(b - y) / len) * side,
        dy = ((a - x) / len) * side;
      for (let j = 0; j < 4; j++) {
        const d = 17 + j * 3;
        f.beam(
          [x + dx * d, y + dy * d, z - 3 - j * 0.85],
          [a + dx * d, b + dy * d, h - 3 - j * 0.85],
          4,
          [0x809858, 0x738e50, 0x758d57, 0x627d51][j],
          0,
          5,
        );
      }
      for (let j = 0; j < 23; j++) {
        const t = j / 23,
          u = x + (a - x) * t + dx * (12 + f.random() * 4),
          v = y + (b - y) * t + dy * (12 + f.random() * 4),
          k = z + (h - z) * t;
        f.shape(
          'rock',
          u,
          v,
          k - 0.9,
          3 + f.random() * 4,
          4,
          1 + f.random() * 2,
          j % 3 ? 0x557144 : 0x94a563,
          1800,
        );
        if (j % 5 === 0) tree(f, u, v, k - 0.4, 5 + f.random() * 3);
      }
    }
    for (let j = 0; j < 8; j++) {
      const t = j / 8,
        u = x + (a - x) * t,
        v = y + (b - y) * t,
        k = z + (h - z) * t;
      f.box(u, v, -1, 4, 6, k, 0x99978b);
      if (i !== 2) tree(f, u - 3, v + 10, k - 0.45, 5 + (j % 4));
    }
  }
  for (let i = 1; i < path.length; i++) f.beam(path[i - 1], path[i], 9, 0xd2c3a0, 0, 0.78);
  for (const s of [-1, 1]) {
    f.beam([-37, -25, 10], [-37 + s * 8, -25 + s * 3, 19], 3.7, red, 0, 0.38);
    f.beam([-37, -25, 10], [-37 + s * 4, -25 - s * 5, 16], 2.8, red, 0, 0.35);
  }
  boardwalk(frame(-1189, 950), 25, 16, 2);
  riprap(
    frame,
    [
      [-2120, 1815],
      [-1820, 1582],
      [-1460, 1287],
      [-1210, 1040],
      [-1020, 842],
    ],
    // The proposed trail follows the surveyed bank in the terrain mesh.
    'today',
    8,
    true,
  );
}
export function north(kit) {
  const { frame } = kit;
  marina(kit);
  bell(kit);
  park(kit);
  // Duwamish Head, Hamilton Viewpoint shoreline and Seacrest water taxi.
  riprap(
    frame,
    [
      [-3870, -1740],
      [-3610, -1484],
      [-3370, -1370],
      [-3190, -1402],
      [-3030, -1505],
      [-2980, -1820],
      [-2920, -2004],
      [-2730, -2220],
      [-2520, -2430],
    ],
    'today',
    8,
    true,
  );
  boardwalk(frame(-2899, -2012, -17), 75, 6, 2.4);
  boardwalk(frame(-2865, -2022, 72), 39, 5, 1.4);
  launch(frame(-2856, -2022, 72), 'taxi');
  launch(frame(-2110, -1590, 37), 'taxi', true);
  ferry(frame(-2820, 394, 18), true);
  for (const [x, y, a] of [
    [-3550, 1510, 28],
    [-3420, 1480, 74],
    [-2200, 672, 110],
    [-1340, -64, 255],
    [-2575, -880, 140],
    [-3890, 1910, 39],
  ])
    yacht(frame(x, y, a), 13, true, true);
}
