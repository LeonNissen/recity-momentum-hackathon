import { ivory, glass, steel, dark, red, green, gold, cargo, pale } from './geometry.js';
function wake({ beam, random }, l, w) {
  for (const s of [-1, 1])
    for (let i = 0; i < 22; i++) {
      const t = i / 22,
        x = -l * (0.35 + t * 0.94),
        y = s * (w * 0.43 + t * l * 0.25 + random() * 1.8);
      beam(
        [x, y, 0.09],
        [x - l * 0.037, y + s * l * 0.009, 0.09],
        (0.3 + random()) * (1 - t * 0.8),
        i % 3 ? 0x729da2 : 0xa4bfc0,
        3500,
        0.045,
      );
    }
}
function hull(f, l, w, h, color, moving = false, double = false) {
  const type = double ? 'ferry' : 'hull';
  f.contact(-0.012 * l, -0.07 * w, l * 1.04, w * 1.19, 0.055, type);
  f.shape(type, 0, 0, -0.55, l, w, h + 0.55, color);
  f.shape(type, 0, 0, h, l * 0.997, w * 0.99, 0.14, pale, 3500);
  if (moving) wake(f, l, w);
}
export function ferry(f, moving = false) {
  hull(f, 139, 26, 3, green, moving, true);
  for (const s of [-1, 1]) {
    f.box(0, s * 12, 3, 103, 1.2, 4.2, ivory);
    for (let i = -48; i <= 48; i += 5) f.box(i, s * 12.65, 4, 3.8, 0.14, 2.35, dark, 1800);
    f.box(s * 50, 0, 12, 13, 14, 3.2, ivory);
    f.box(s * 50, 0, 14, 14, 15, 1.45, glass);
    f.box(s * 50, 0, 15.5, 15, 16, 0.5, green);
    f.box(s * 48, 0, 16, 0.38, 0.38, 7, ivory);
    f.box(s * 48, 0, 20, 0.4, 5, 0.24, steel, 1800);
    f.box(s * 15, 0, 14, 5, 4, 5, green);
    f.box(s * 15, 0, 19, 5, 4, 1.6, dark);
  }
  f.shape('ferry', 0, 0, 7, 127, 26, 1, ivory);
  f.box(0, 0, 8, 111, 23, 4.2, ivory);
  f.box(0, 0, 9, 111.2, 23.2, 1.65, glass);
  f.box(0, 0, 12, 116, 25, 0.55, green);
  f.box(0, 0, 12.55, 83, 15, 1.8, ivory);
  for (let i = -45; i <= 45; i += 4)
    for (const s of [-1, 1]) f.box(i, s * 11.65, 9, 0.26, 0.2, 1.7, ivory, 1800);
}
export function cruise(f, l = 290) {
  hull(f, l, 35, 10, 0x283e52);
  for (let i = 0; i < 9; i++) {
    const len = l * (0.94 - 0.013 * i - 0.035 * Math.max(0, i - 5)),
      x = -l * 0.018;
    f.shape('ferry', x, 0, 10 + 3 * i, len, 34, 3, ivory);
    f.shape('ferry', x, 0, 11 + 3 * i, len + 0.12, 34.2, 1.34, i < 2 ? steel : glass);
    if (i > 1)
      for (let u = -len * 0.37; u < len * 0.37; u += 5)
        for (const s of [-1, 1]) f.box(x + u, s * 17.15, 11 + 3 * i, 0.24, 0.16, 1.4, ivory, 900);
  }
  for (const s of [-1, 1])
    for (let i = -6; i <= 6; i++) f.shape('ferry', i * 13, s * 17.4, 14, 10, 2.6, 2.8, 0xcb6934, 3500);
  f.box(l * 0.27, 0, 33, 12, 43, 2.3, glass);
  f.box(l * 0.27, 0, 35.3, 13, 44, 0.55, ivory);
  f.box(-l * 0.16, 0, 37, 20, 15, 10, 0x354c60);
  f.box(-l * 0.16, 0, 47, 20, 15, 2, red);
  f.shape('drum', 0, 0, 37, 29, 16, 0.38, 0x599fa9);
  for (const x of [-0.27, 0.16, 0.22]) f.shape('ball', x * l, 0, 36, 7, 7, 8, ivory);
}
export function freighter(f, l = 268, bulk = false) {
  hull(f, l, 37, 12, 0x334753);
  f.shape('hull', 0, 0, 0, l + 0.1, 37.1, 2.2, red);
  f.box(-0.35 * l, 0, 12, 22, 27, 17, ivory);
  f.box(-0.35 * l, 0, 29, 13, 38, 2.4, glass);
  f.box(-0.35 * l, 0, 31.4, 14, 38, 0.6, ivory);
  f.box(-0.42 * l, 0, 12, 8, 9, 21, red);
  f.box(-0.42 * l, 0, 33, 8, 9, 2, dark);
  f.box(0.42 * l, 0, 12, 0.6, 0.6, 12, ivory);
  if (bulk) {
    for (let i = -2; i <= 2; i++) {
      f.box(i * l * 0.135, 0, 12, l * 0.117, 26, 2, 0x975948);
      f.beam([i * l * 0.135, 0, 14], [i * l * 0.135 + 16, 0, 33], 1.6, pale);
    }
    return;
  }
  for (let i = -Math.floor((l * 0.28) / 13); i <= Math.floor((l * 0.33) / 13); i++)
    for (let j = -5; j <= 5; j++) {
      const h = 2 + Math.floor(f.random() * 3);
      for (let k = 0; k < h; k++)
        f.box(
          i * 13,
          j * 2.65,
          12 + k * 2.62,
          12.1,
          2.46,
          2.57,
          cargo[Math.floor(f.random() * cargo.length)],
        );
    }
}
export function launch(f, kind = 'tug', moving = false) {
  const taxi = kind === 'taxi',
    fish = kind === 'fish',
    l = taxi ? 31 : fish ? 24 : 19,
    w = taxi ? 9 : 7;
  hull(f, l, w, 2.2, taxi ? 0x2d6784 : fish ? 0x645e55 : dark, moving);
  f.box(2, 0, 2.2, l * 0.55, w * 0.74, 3, ivory);
  f.box(2, 0, 3.3, l * 0.56, w * 0.76, 1.3, glass);
  f.box(2, 0, 5.2, l * 0.6, w * 0.81, 0.35, taxi ? gold : red);
  f.box(4, 0, 5.55, 5, 4, 2, ivory);
  f.box(4, 0, 6.5, 5.2, 4.2, 1, glass);
  f.box(4, 0, 7.5, 5.4, 4.4, 0.28, ivory);
  f.box(3, 0, 7.8, 0.18, 0.18, 4, steel, 1800);
  if (fish) for (const s of [-1, 1]) f.beam([-8, s * 2, 2], [-6, 0, 10], 0.27, steel);
  if (kind === 'tug')
    for (const s of [-1, 1])
      for (let i = -6; i <= 6; i += 3) f.shape('ball', i, s * 3.4, 1, 1.5, 0.8, 1.5, dark, 900);
}
export function yacht(f, l, sail = true, underway = false) {
  const w = l * 0.29;
  hull(f, l, w, 1.05, f.random() < 0.21 ? 0x344f65 : ivory, underway);
  f.box(0, 0, 1.05, l * 0.42, w * 0.72, 0.58, glass, 3500);
  f.box(0, 0, 1.63, l * 0.43, w * 0.74, 0.16, ivory, 3500);
  if (!sail) {
    f.box(-1, 0, 1.8, l * 0.21, w * 0.58, 1.3, ivory, 1800);
    return;
  }
  const h = l * 1.37;
  f.box(0.4, 0, 1, 0.14, 0.14, h, steel, 3500);
  f.box(-l * 0.16, 0, 2.4, l * 0.37, 0.24, 0.25, 0x526476, 1800);
  for (const s of [-1, 1]) f.beam([0.4, 0, h], [0, s * w * 0.46, 1], 0.037, steel, 900);
  if (underway) {
    // Stacked narrow sail panels taper toward the mast.
    for (let i = 0; i < 25; i++) {
      const d = l * 0.39 * (1 - i / 25);
      f.box(0.4 - d / 2, 0, 2.7 + (i * (h - 2)) / 25, d, 0.09, (h - 2) / 25, ivory);
    }
  }
}
