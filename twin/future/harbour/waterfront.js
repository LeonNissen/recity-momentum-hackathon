import { ivory, steel, glass, red, timber, pale, dark, green, gold } from './geometry.js';
import { ferry, launch } from './vessels.js';

export function tree(f, x, y, z, h = 7) {
  f.shape('post', x, y, z, 0.32, 0.32, h * 0.62, 0x795846, 1800);
  for (const s of [-1, 1])
    f.shape(
      'rock',
      x + s * h * 0.09,
      y,
      z + h * (s > 0 ? 0.38 : 0.46),
      h * 0.53,
      h * 0.51,
      h * 0.62,
      s > 0 ? 0x73865a : 0x516e4b,
      1800,
    );
}
function cafe(f, x, y) {
  const c = [ivory, red, gold, 0x557d81][Math.floor(f.random() * 4)];
  f.shape('post', x, y, 0, 0.09, 0.09, 2.6, steel, 900);
  f.shape('drum', x, y, 0.78, 1.35, 1.35, 0.1, pale, 900);
  f.shape('cone', x, y, 2.25, 3.1, 3.1, 0.55, c, 1800);
  for (const s of [-1, 1]) f.box(x + s, y, 0, 0.46, 0.48, 0.55, timber, 900);
}
export function boardwalk(f, l, w, h = 3) {
  f.box(0, 0, h - 0.62, l, w, 0.62, timber);
  f.contact(0, -0.8, l + 3, w + 3, 0.06, 'box');
  for (const s of [-1, 1]) {
    f.box(0, (s * w) / 2, h, l, 0.14, 0.98, steel, 900);
    for (let x = -l / 2 + 1; x < l / 2; x += 6)
      f.shape('post', x, s * (w / 2 - 0.35), -1, 0.7, 0.7, h + 1, dark, 3500);
  }
}
function wheel(f) {
  // 42 individually suspended, upright cabins between two triangulated rings.
  const at = (i, r, y) => [r * Math.cos((i * Math.PI) / 21), y, 31 + r * Math.sin((i * Math.PI) / 21)];
  f.box(0, 0, -1, 40, 17, 4, 0x967258);
  f.beam([0, -6, 31], [0, 6, 31], 2.8, ivory);
  for (const s of [-1, 1]) {
    for (const u of [-15, 15]) f.beam([u, s * 7, 3], [0, s * 4, 31], 1.1, ivory);
    for (let i = 0; i < 42; i++) {
      const a = at(i, 25, s * 3),
        b = at(i + 1, 25, s * 3),
        v = at(i + 0.5, 23, s * 3);
      f.beam(a, b, 0.39, ivory);
      f.beam(at(i - 0.5, 23, s * 3), v, 0.23, ivory, 3500);
      f.beam(a, v, 0.17, ivory, 1800);
      f.beam(v, b, 0.17, ivory, 1800);
      f.beam([0, s * 3, 31], a, 0.135, ivory, 3500);
      if (s < 0) continue;
      f.beam(a, at(i, 25, -3), 0.3, ivory);
      const [x, , z] = a;
      f.box(x, 0, z - 1, 0.17, 0.18, 1, steel);
      f.shape('drum', x, 0, z - 2.9, 2.38, 2.38, 0.65, ivory);
      f.shape('drum', x, 0, z - 2.25, 2.32, 2.32, 1.35, glass);
      f.shape('drum', x, 0, z - 0.9, 2.49, 2.49, 0.19, ivory);
    }
  }
}
function visitors(f, n, l, w) {
  for (let i = 0; i < n; i++) {
    const x = (f.random() - 0.5) * l,
      y = (f.random() - 0.5) * w,
      h = 1.45 + 0.4 * f.random();
    f.box(x, y, 0, 0.32, 0.28, h * 0.47, dark, 900);
    f.box(x, y, h * 0.47, 0.43, 0.32, h * 0.4, [red, green, ivory, gold, steel][i % 5], 900);
    f.shape('rock', x, y, h * 0.87, 0.28, 0.28, 0.29, 0xb98c70, 900);
  }
}
function pier(f, l, w) {
  // A darker fascia, plank joints, and a staggered line of edge fenders.
  for (let i = -l / 2 + 1; i < l / 2; i += 1.45) {
    const fraction = Math.min(1, (i + l / 2) / (0.18 * l));
    f.box(i, (w * (1 - fraction)) / 2, 3, 0.033, w * fraction, 0.013, 0x846446, 900);
  }
  f.beam([-l / 2, w / 2, 2.4], [-0.32 * l, -w / 2, 2.4], 0.42, dark, 0, 0.68);
  for (let i = 0; i < 11; i++)
    f.box(-l * (0.5 - 0.018 * i), w * (0.49 - 0.098 * i), 0.45, 0.65, 0.65, 2.4, dark, 1800);

  f.shape('pier', 0, 0, 2.15, l, w, 0.85, timber);
  f.shape('pier', 0, -1, 0.047, l + 4, w + 4, 0.01, 0x143740, 0, 0, true);
  for (const s of [-1, 1]) {
    const west = s === 1 ? -l / 2 : -0.32 * l;
    f.box((west + l / 2) / 2, (s * w) / 2, 2.8, l / 2 - west, 0.27, 0.3, pale);
    for (let x = west + 1; x < l / 2; x += 5) {
      f.shape('post', x, s * (w / 2 - 0.42), -1, 0.82, 0.82, 3.3, dark, 3500);
      if (Math.round(x - west) % 15 === 1) f.box(x, (s * w) / 2, 3, 0.36, 0.36, 0.54, steel, 900);
    }
  }
  for (let i = 0; i < 11; i++)
    f.shape('post', -l * (0.5 - 0.018 * i) + 0.45, w * (0.49 - 0.098 * i), -1, 0.85, 0.85, 3.4, dark, 3500);
}
function historic(f, x, y, l, w, z) {
  // Cap the measured warehouse shell. Retain its walls and the proposal's replacement massing.
  const t = f.child(x, y, 0, 0, 'today');
  t.shape('roof', 0, 0, z - 0.35, l + 1, w + 1, 4.4, 0x67787b);
  t.box(0, 0, z + 3.8, l * 0.85, 2, 1.2, glass);
  t.box(0, 0, z + 5, l * 0.85, 2.5, 0.22, pale);
  for (let i = -l * 0.44; i < l * 0.47; i += 7) {
    for (const s of [-1, 1]) {
      t.box(i, s * (w / 2 + 0.14), 4.2, 5, 0.33, 4.6, glass, 1800);
      t.box(i, s * (w / 2 + 0.42), 8.9, 5.4, 1.6, 0.23, red, 1800);
      t.box(i + 2.9, s * (w / 2 + 0.14), 3, 0.27, 0.38, z - 3, timber, 1800);
    }
  }
}
function publicPiers(frame) {
  // Pier 62's open event deck and the floating landing along its south edge.
  const deck = frame(-214, 104, 0, 'today', 2.8);
  pier(deck, 130, 36);
  visitors(deck.child(0, 0, 3), 45, 86, 25);
  deck.box(39, 0, -3, 53, 35, 5.15, steel);
  deck.beam([60, 0, 2.8], [93, 0, 5.4], 11, pale, 0, 0.5);
  for (let i = 0; i < 6; i++) cafe(deck.child(-32 + i * 8, 10, 3), 0, 0);
  boardwalk(frame(-248, 99, 0, 'plan'), 45, 27, 3.8);
  boardwalk(frame(-189, 99, 0, 'plan'), 79, 5, 3.8);
  visitors(frame(-248, 99, 0, 'plan', 3.8), 13, 34, 20);
  boardwalk(frame(-196, 81), 88, 4, 0.95);
  frame(-165, 0, 0, 'today').beam([0, 88, 5.8], [0, 81, 1], 3, steel, 0, 0.23);
  frame(-237, 0, 0, 'plan').beam([0, 89, 3.8], [0, 81, 1], 3, steel, 0, 0.23);
  for (let i = 0; i < 9; i++) {
    const f = frame(-245 + i * 11, 117, 0, 'today', 2.8);
    f.box(0, 0, 3, 4, 0.6, 0.48, pale, 1800);
    f.box(0, 1, 3, 0.11, 0.11, 5, steel, 900);
    f.shape('ball', 0, 1, 8, 0.42, 0.42, 0.42, ivory, 900);
  }
  // Keep a notch of open water beside the aquarium. A smaller raised
  // lookout remains on the bay side of the restored promenade in Proposed.
  const park = frame(-27, -85, 15, 'today');
  boardwalk(park, 79, 69);
  visitors(park.child(0, -29, 3), 19, 66, 6);
  park.beam([35, 0, 2.8], [64, 0, 4], 11, pale, 0, 0.5);
  for (let i = 0; i < 14; i++) park.box(-35 + i * 5, 29, 3, 4, 1, 0.48, pale, 1800);
  park.shape('drum', -9, 3, 3, 34, 32, 0.32, 0x80955e);
  for (let i = 0; i < 8; i++) tree(park, -28 + i * 7, -20, 3, 6 + (i % 3));
  for (let i = 0; i < 5; i++) cafe(park, 17, -12 + i * 6);
  // Jellyfish play tower, skirt and slide.
  park.shape('post', -10, 6, 3, 3, 3, 7, 0x508289);
  park.shape('ball', -10, 6, 9, 9, 9, 5, 0x7ba6ad);
  park.beam([-10, 6, 9], [2, 7, 3.5], 1.3, 0xdca34e);
  for (let i = 0; i < 9; i++) park.box(-15 + i, 15, 3, 0.14, 0.14, 4 + (i % 3), steel, 900);
  const garden = frame(-40, -86, 15, 'plan');
  boardwalk(garden, 54, 8, 3.6);
  garden.beam([27, 0, 3.4], [73, 0, 4.2], 4, timber, 0, 0.42);
  boardwalk(garden.child(-25, 0), 12, 19, 3.6);
  for (let i = 0; i < 4; i++) {
    garden.box(-19 + i * 10, 2, 3.6, 6, 2, 0.5, 0x768f61);
    tree(garden, -19 + i * 10, 2, 4, 5);
  }
}
function overlook(frame) {
  // The new Pavilion and switchback occupy today's upland site only.
  const f = frame(-28, 51, -40, 'today');
  f.shape('drum', 0, 0, 3, 60, 31, 13, glass);
  for (let i = 0; i < 64; i++) {
    const a = (i * Math.PI) / 32,
      x = 30 * Math.cos(a),
      y = 15.5 * Math.sin(a);
    f.box(x, y, 8 + 2 * Math.sin(a * 2), 0.85, 0.9, 8 - 2 * Math.sin(a * 2), timber, 1800);
  }
  f.shape('drum', 0, 0, 16, 63, 33, 1, pale);
  f.shape('drum', 0, 0, 17, 47, 25, 0.38, 0x819262);
  f.beam([0, 8, 16.6], [-32, 58, 25], 12, pale, 0, 1.3);
  for (let i = 0; i < 6; i++) tree(f, -17 + i * 6, 5, 17.3, 4);
  for (let i = 0; i < 38; i++) f.box(-14 - i * 0.87, -6, 3, 1, 9, 14 * (1 - i / 38), pale, 1800);
  for (let i = 0; i < 7; i++) f.box(14 + i * 1.7, -10, 3, 2, 13, 14 - i * 1.65, timber);
}
function colman(frame) {
  const f = frame(0, 0);
  f.box(253, -583, -1, 103, 139, 4, 0x99978b);
  for (const y of [-540, -582, -624]) {
    f.box(173, y, 2.3, 58, 13, 0.7, steel);
    f.beam([144, y, 3], [126, y, 3.1], 12, pale, 0, 0.52);
    for (const s of [-1, 1]) {
      f.box(145, y + s * 8, -1, 2, 2, 14, green);
      f.box(171, y + s * 8, -1, 54, 1, 4, steel);
      f.box(106, y + s * 16, -1, 8, 4, 5, dark);
      f.box(106, y + s * 16, 4, 8, 4, 0.45, gold);
      f.beam([145, y + s * 8, 12], [127, y + s * 6, 3], 0.19, steel, 1800);
    }
    f.box(145, y - 8, 11, 2, 18, 1, green);
  }
  const hall = frame(226, -563, 0, 'today');
  hall.box(0, 0, 16.9, 49, 86, 0.75, 0x657679);
  for (let i = -34; i <= 34; i += 8) hall.box(0, i, 17.65, 40, 2, 0.35, 0xa6c2c3, 1800);
  ferry(frame(56, -624));
  ferry(frame(-530, -482, 165), true);
  launch(frame(167, -438, 177), 'taxi');
  boardwalk(frame(211, -438), 49, 5, 1.25);
}
export function downtown({ frame }) {
  for (const args of [
    [179, -377, 131, 55, 183, -380, 118, 46, 13.5],
    [145, -307, 99, 35, 156, -307, 71, 28, 14.6],
    [70, -236, 157, 47, 84, -235, 125, 32, 15.7],
    [25, -166, 177, 55, 41, -166, 132, 41, 14.5],
    [-86, -17, 175, 37, -76, -18, 147, 22, 14],
  ]) {
    const [x, y, l, w, ...shed] = args;
    pier(frame(x, y), l, w);
    historic(frame(0, 0), ...shed);
    // Keep ferry operations and the wheel apron clear. Give each public deck
    // a planted edge, a long unbroken route and seating facing the Sound.
    const garden = frame(x, y, 0, 'plan');
    garden.box(l * .08, 0, 3.015, l * .81, 6, .055, 0xdacaa8);
    for (let u = -l * .19; u < l * .35; u += 26) {
      const v = w * .29;
      garden.box(u, v, 3.02, 19, 7.5, .58, 0xb7ad93);
      garden.box(u, v, 3.60, 18.5, 7, .2, 0x7d9951);
      tree(garden, u - 5, v, 3.79, 7);
      tree(garden, u + 4, v, 3.79, 6);
      garden.box(u, v - 4, 3.05, 7, .7, .43, timber, 1800);
    }
    if (w > 40 && y !== -166) {
      const v = -w * .28;
      for (const u of [-12, -4, 4, 12]) {
        for (const side of [-1, 1]) garden.box(u, v + side * 3, 3, .28, .28, 4, steel);
        garden.box(u, v, 7, .35, 7, .35, timber);
      }
      for (let u = -13; u <= 13; u += .85) garden.box(u, v, 7.35, .46, 7.6, .12, pale);
      for (const side of [-1, 1]) garden.box(0, v + side * 3, 7.15, 27, .25, .2, timber);
    }
  }
  wheel(frame(-45, -156, -65));
  // Pile-supported apron around the wheel, including the boarding house.
  const apron = frame(-45, -156, -65);
  apron.box(0, 0, 2.1, 49, 25, 0.91, timber);
  apron.box(0, -14, -1, 24, 4.5, 4, 0x655848);
  for (let x = -11; x <= 11; x += 2) apron.shape('post', x, -16, -1, 0.87, 0.87, 4.2, dark, 1800);
  for (const s of [-1, 1])
    for (let x = -24; x <= 24; x += 4) apron.shape('post', x, s * 12, -1, 0.8, 0.8, 3.65, dark, 1800);
  apron.box(0, -9, 3, 11, 4, 2.65, glass);
  apron.box(0, -9, 5.65, 12, 5, 0.22, ivory);
  visitors(apron.child(0, -10, 3), 24, 38, 3);
  // Aquarium on Pier 59, with the low glazed marine exhibit and roof lantern.
  const aquarium = frame(-96, 21, 0, 'today');
  aquarium.box(0, 0, -1, 63, 66, 4, timber);
  aquarium.shape('drum', 1, 3, 15.1, 26, 26, 1.5, steel);
  aquarium.shape('cone', 1, 3, 16.6, 25, 25, 5, 0x7598a2);
  for (let i = 0; i < 18; i++) {
    const a = (i * Math.PI) / 9;
    aquarium.beam([1, 3, 21.6], [1 + 12.5 * Math.cos(a), 3 + 12.5 * Math.sin(a), 16.7], 0.27, ivory, 1800);
  }
  visitors(frame(-72, -32, 0, 'shared', 3), 23, 110, 3);
  visitors(frame(39, -190, 0, 'shared', 3), 25, 104, 3);
  for (const [x, y] of [
    [23, -220],
    [-127, -32],
    [143, -356],
    [-10, -190],
  ])
    for (let i = 0; i < 5; i++) cafe(frame(x + i * 6, y, 0, 'shared', 3), 0, 0);
  publicPiers(frame);
  overlook(frame);
  colman(frame);
  // Trace the diagonal seawall between the square pier heads. Keep it
  // in Today so the new tidal edges remain visible in the proposal.
  const edge = [
    [-332, 205],
    [-154, 67],
    [-15, -31],
    [75, -143],
    [151, -258],
    [240, -402],
    [302, -492],
  ];
  for (let i = 1; i < edge.length; i++) {
    const [x, y] = edge[i - 1],
      [a, b] = edge[i],
      l = Math.hypot(a - x, b - y);
    const wall = frame((a + x) / 2, (y + b) / 2, (Math.atan2(b - y, a - x) * 180) / Math.PI, 'today');
    wall.box(0, 0, -1, l, 9, 5.1, 0xa99983);
    wall.box(0, -4, 4.1, l, 0.28, 0.84, steel, 1800);
    for (let j = -l / 2 + 1; j < l / 2; j += 3) {
      wall.shape('rock', j, -5, -0.6, 3.7, 2.4, 1.6, 0x72756e, 1800, j);
      if (Math.floor(j) % 3 === 0) wall.box(j, -4, -1, 0.4, 0.4, 5.7, dark, 1800);
    }
  }
  const walk = frame(104, -151, -57, 'today');
  walk.box(0, 0, -1, 565, 12, 5.1, pale);
  visitors(walk.child(0, 0, 4.1), 110, 520, 6);
  for (let i = -270; i < 275; i += 11) {
    tree(walk, i, 3, 4.1, 6 + (i % 3));
    walk.box(i, -4, 4.1, 2, 0.6, 0.45, timber, 900);
    walk.box(i + 4, -4, 4.1, 0.16, 0.16, 4.4, steel, 1800);
    walk.box(i + 4, -4, 8.5, 0.8, 0.45, 0.16, ivory, 1800);
  }
}
