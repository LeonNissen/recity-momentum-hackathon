import { ivory, steel, glass, red, dark, gold, cargo } from './geometry.js';
import { freighter, launch } from './vessels.js';
import { boardwalk } from './waterfront.js';

// Local +X points out over the berth. The tilted boom pivots at the seaward rail.
function gantry(f, color, raised) {
  const tip = raised ? [26, 112] : [67, 54];
  for (const s of [-1, 1]) {
    const y = s * 7;
    for (const x of [-31, 0]) {
      f.box(x, y, 0, 3.4, 10, 3, dark);
      f.box(x, y, 3, 3, 8, 2.6, color);
      f.beam([x, y, 5], [x === 0 ? -3 : -26, y, 54], 2.35, color);
      f.beam([x, y, 8], [x, -y, 33], 0.74, color, 3500);
    }
    f.beam([-29, y, 31], [-1, y, 31], 1.55, color);
    f.beam([-29, y, 31], [-3, y, 53], 1.1, color);
    f.beam([-1, y, 31], [-26, y, 53], 1.1, color);
    f.beam([-3, y, 54], [-9, y, 91], 1.65, color);
    f.beam([-26, y, 54], [-9, y, 91], 1.4, color);
    f.beam([-9, y, 91], [-47, y, 55], 0.44, steel);
    f.beam([-9, y, 91], [tip[0], y * 0.55, tip[1]], 0.45, steel);
    f.beam([-9, y, 91], [tip[0] * 0.54, y * 0.75, 54 + (tip[1] - 54) * 0.54], 0.37, steel);
    f.box(-25, y, 53, 52, 1.35, 3, color);
    for (const h of [0, 2.6]) f.beam([0, y, 54 + h], [tip[0], y * 0.55, tip[1] + h], 1, color);
    const at = (i, h) => [(tip[0] * i) / 14, y * (1 - (0.45 * i) / 14), 54 + ((tip[1] - 54) * i) / 14 + h];
    for (let i = 0; i < 14; i++) {
      f.beam(at(i, (i % 2) * 2.6), at(i + 1, ((i + 1) % 2) * 2.6), 0.36, color, 3500);
      if (!(i % 2)) f.beam(at(i, 0), [at(i, 0)[0], -at(i, 0)[1], at(i, 0)[2]], 0.55, color, 3500);
    }
  }
  f.box(-9, 0, 90, 2, 16, 2, color);
  f.box(-27, 0, 55, 14, 16, 8, ivory);
  f.box(-45, 0, 50, 9, 15, 5, steel);
  f.box(0, 0, 52, 3, 16, 2, color);
  const x = raised ? -8 : 24;
  f.box(x, 0, 51, 6, 13, 2.5, steel);
  f.box(x, -6, 48, 4, 3, 3, glass);
  for (const s of [-1, 1]) f.box(x, s * 5, 32, 0.14, 0.14, 19, dark, 3500);
  f.box(x, 0, 31, 2.5, 12, 1, gold);
}
function train(f, l) {
  f.box(0, 0, -4, l, 8, 4, 0x777874);
  for (const s of [-1, 1]) f.box(0, s * 0.73, 0, l, 0.16, 0.16, steel);
  for (let x = -l / 2; x < l / 2; x += 1.7) f.box(x, 0, 0, 0.24, 2.7, 0.09, dark, 900);
  for (let i = 0; i < Math.floor(l / 16) - 2; i++) {
    const x = l / 2 - 12 - i * 16;
    f.box(x, 0, 0.46, 15, 3, 0.88, dark);
    if (!i) {
      f.box(x, 0, 1.34, 15, 3, 3, gold);
      f.box(x + 4, 0, 4.34, 4, 3, 1, glass);
      continue;
    }
    f.box(x, 0, 1.34, 12.2, 2.5, 2.6, cargo[i % cargo.length]);
    if (i % 4) f.box(x, 0, 3.94, 12.2, 2.5, 2.6, cargo[(i + 2) % cargo.length]);
  }
}
function truck(f) {
  f.box(0, 0, 0.36, 15, 2.5, 0.74, dark, 1800);
  f.box(6, 0, 1.1, 3, 2.5, 2.8, ivory, 1800);
  f.box(6.8, 0, 2.5, 1.5, 2.55, 0.8, glass, 1800);
  f.box(-1.6, 0, 1.1, 11.4, 2.45, 2.6, cargo[Math.floor(f.random() * 10)], 1800);
}
function yard(f, length, rows) {
  f.box(0, 0, -5, rows * 21 + 16, length, 5, 0x93918a);
  for (let i = 0; i < rows; i++) {
    const x = (i - (rows - 1) / 2) * 21;
    f.box(x + 7, 0, 0, 0.15, length, 0.04, 0xe0c999, 1800);
    for (let j = 0; j < Math.floor((length - 10) / 14); j++) {
      const y = 12 - length / 2 + j * 14;
      if (j % 9 === 8 || f.random() < 0.11) continue;
      const high = 1 + Math.floor(f.random() * 4);
      for (let r = -1; r <= 1; r++) {
        const h = Math.max(1, high - (f.random() < 0.33 ? 1 : 0));
        for (let k = 0; k < h; k++) {
          const u = x + r * 2.65,
            color = cargo[Math.floor(f.random() * cargo.length)];
          f.box(u, y, k * 2.62, 2.46, 12.16, 2.57, color);
          if (k === h - 1)
            f.box(
              u,
              y,
              k * 2.62 + 2.57,
              2.13,
              11.85,
              0.045,
              0x000000 | (((color & 0xfefefe) >>> 1) + 0x484644),
              900,
            );
        }
      }
    }
    for (let j = 0; j < 3; j++) truck(f.child(x + 9, (j - 1) * length * 0.28 + f.random() * 23, 0, 90));
  }
}
function berth(f, length, cranes, color) {
  f.box(-23, 0, -1, 54, length, 5.45, 0x99988e);
  f.contact(3, 0, 9, length, 0.045, 'box');
  for (const x of [-34, -3]) f.box(x, 0, 4.45, 0.34, length, 0.12, steel, 3500);
  for (let i = -length / 2 + 5; i < length / 2; i += 18) {
    f.box(4, i, 0.25, 1.1, 2.6, 3.7, dark, 3500);
    f.box(2, i, 4.45, 0.7, 0.7, 0.7, gold, 1800);
  }
  cranes.forEach(([y, up]) => gantry(f.child(-3, y, 4.57), color, up));
}
function shed(f, l, w) {
  f.box(0, 0, -1, l, w, 12, 0xb2aea0);
  f.shape('roof', 0, 0, 11, l + 1, w + 1, 3, steel);
  for (let i = -l * 0.44; i < l * 0.46; i += 9) {
    f.box(i, -w / 2, 1, 5, 0.4, 5, glass, 1800);
    f.box(i, -w / 2 - 0.6, 6, 6, 2, 0.28, red, 1800);
  }
}
function viaduct(frame) {
  // Haunched concrete spans above the existing low crossings. Ends meet
  // the model's approach roads, leaving the two navigation channels open.
  const f = frame(-650, -3999, 1.9);
  const deck = [
    [-1030, 5],
    [-790, 22],
    [-550, 40],
    [-410, 48],
    [-305, 50],
    [-60, 50],
    [95, 44],
    [310, 36],
    [520, 26],
    [850, 5],
  ];
  for (let i = 1; i < deck.length; i++) {
    const [x, z] = deck[i - 1],
      [u, h] = deck[i];
    f.beam([x, 0, z], [u, 0, h], 26, 0x737979, 0, 2);
    for (const y of [-13, 0, 13]) f.beam([x, y, z + 1], [u, y, h + 1], 0.7, ivory, 3500, 1);
    if (i === deck.length - 1 || i === 5) continue;
    for (const y of [-8, 8]) {
      f.box(u, y, -1, 6, 5, h, 0xa5a69d);
      for (const s of [-1, 1]) f.beam([u, y, h - 10], [u + s * 34, y, h - 1.8], 5, 0xa5a69d, 0, 3);
    }
  }
}
export function port({ frame }) {
  // T5, T18 and T30 face opposite sides of the two waterways.
  // The terrain includes an older, wider apron south of the notch at T5.
  // Follow that edge so the occupied berth stays afloat in both scenarios.
  berth(
    frame(-1499, -2828),
    296,
    [
      [60, 1],
      [-68, 1],
    ],
    0x397c80,
  );
  berth(
    frame(-1420, -3269),
    586,
    [
      [-36, 1],
      [51, 0],
      [129, 0],
      [202, 0],
    ],
    0x397c80,
  );
  frame(-1499, -3269).box(0, 0, -1, 59, 586, 5.42, 0x94948b);
  berth(
    frame(-282, -2840),
    1480,
    [
      [-503, 1],
      [-363, 1],
      [-185, 0],
      [-97, 0],
      [2, 0],
      [154, 1],
      [412, 0],
      [487, 0],
      [570, 1],
    ],
    red,
  );
  berth(
    frame(-42, -2600, 180),
    720,
    [
      [-201, 1],
      [-72, 0],
      [38, 1],
      [127, 1],
    ],
    0xa85841,
  );
  berth(
    frame(54, -1370, 166),
    623,
    [
      [-65, 1],
      [14, 1],
    ],
    0x9a5c46,
  );
  for (const [x, y, l, r, a = 0] of [
    [-1640, -2920, 430, 8],
    [-1655, -3380, 408, 9],
    [-1900, -3000, 565, 5],
    [-462, -2330, 410, 6],
    [-475, -2790, 423, 7],
    [-475, -3255, 425, 6],
    [-473, -3525, 102, 5],
    [80, -2600, 578, 4],
    [202, -1427, 309, 3, -14],
  ]) {
    yard(frame(x, y, a, 'shared', 4.5), l, r);
  }
  train(frame(-1812, -3220, 90, 'shared', 4.5), 565);
  train(frame(-600, -2920, 90, 'shared', 4.4), 460);
  shed(frame(-1690, -3644), 117, 39);
  shed(frame(-498, -3665), 115, 41);
  // Surveyed tanks are already solid buildings. Fit rims and floating lids
  // to their measured Today roofs, leaving repurposed plan structures alone.
  for (const [x, y, d, z] of [
    [-793, -2746, 37, 20.1],
    [-641, -2885, 36, 25],
    [-644, -2806, 31, 15.3],
    [-883, -2699, 36, 16],
    [-702, -2976, 36, 15.6],
    [-836, -2673, 31, 15.9],
    [-791, -2664, 41, 23.3],
    [-695, -2894, 36, 15.9],
    [-883, -2753, 36, 16.2],
    [-603, -2691, 36, 11.2],
    [-793, -2801, 37, 20.7],
    [-647, -2975, 36, 15.5],
    [-591, -2975, 36, 15.7],
    [-695, -2809, 36, 16.2],
    [-1025, -2913, 46, 14.2],
  ]) {
    const f = frame(x, y, 0, 'today');
    f.shape('drum', 0, 0, z - 0.5, d, d, 1, ivory);
    f.shape('drum', 0, 0, z + 0.5, d - 2, d - 2, 0.22, steel);
    f.box(0, 0, z + 0.72, d, 1, 0.23, ivory, 3500);
  }
  freighter(frame(-1390, -3140, 90));
  freighter(frame(-252, -2930, 90));
  freighter(frame(-252, -2390, 90), 208);
  freighter(frame(-1805, -1350, 142), 219, true);
  for (const [x, y, a] of [
    [-156, -2510, 80],
    [-1335, -3470, 115],
    [-328, -4520, 258],
    [-219, -5310, 288],
    [-1030, -2150, 90],
  ])
    launch(frame(x, y, a), 'tug', true);
  for (let i = 0; i < 3; i++) {
    boardwalk(frame(-1150 + i * 92, -2197, 90), 218, 6, 2);
    for (let j = 0; j <= i + 1; j++)
      launch(frame(-1161 + i * 92, -2103 - j * 38 - i * 7, 90), j === 0 ? 'tug' : 'fish');
  }
  for (const [x, y, a] of [
    [-300, -5040, 110],
    [-196, -5410, 103],
    [87, -6020, 110],
  ]) {
    const f = frame(x, y, a);
    f.shape('ferry', 0, 0, -1, 58, 14, 3, 0x614639);
    f.box(0, 0, 2, 49, 12, 1, steel);
  }
  // Diagonal trailer rows at the southern end of Harbor Island.
  for (let i = 0; i < 6; i++) {
    const f = frame(-735 - i * 20, -3540 + i * 42, 31, 'shared', 4.3);
    for (let j = -6; j <= 6; j++)
      if (f.random() > 0.2) {
        f.box(j * 15, 0, -4.3, 14, 18, 4.3, 0x82817b);
        truck(f.child(j * 15, 0, 0, 90));
      }
  }
  viaduct(frame);
}
