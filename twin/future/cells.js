// Coordinates in the published model are east/north metres. The cells are
// slightly rotated and narrower east-west because the source grid is angular.
export function findCell(cells, x, y) {
  return cells.find((c) => {
    const dx = x - c.x,
      dy = y - c.y;
    if (Math.abs(dx) > 65 || Math.abs(dy) > 65) return false;
    const a = Math.cos(c.angle),
      b = Math.sin(c.angle);
    return Math.abs(a * dx + b * dy) <= c.width / 2 && Math.abs(-b * dx + a * dy) <= c.depth / 2;
  });
}
export function corners(c) {
  const a = Math.cos(c.angle),
    b = Math.sin(c.angle);
  return [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ].map(([i, j]) => {
    const x = (i * c.width) / 2,
      y = (j * c.depth) / 2;
    return [c.x + a * x - b * y, c.y + b * x + a * y];
  });
}
export const net = (c) => Math.round(((c.coastResidents ?? c.after) - c.before) * 1000) / 1000;
