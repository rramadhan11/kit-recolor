// Gives every triangle of a model its own flat patch in a texture, true to shape and at one scale, so any model
// can be painted even without UVs. Each patch sits in a cell one texel larger on every side; the painter fills the
// whole cell by continuing the triangle's plane, so texture filtering never picks up a neighbour.
const PAD = 2;
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = v => { const l = Math.hypot(...v); return l > 1e-12 ? v.map(c => c / l) : null; };
const across = v => unit(cross(v, Math.abs(v[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]));

/** pos: xyz of three corners per triangle. Lays each one down with its longest edge on the x axis. */
export function flatten(pos) {
  return Array.from({ length: pos.length / 9 }, (_, index) => {
    const p = [0, 3, 6].map(k => [...pos.subarray(index * 9 + k, index * 9 + k + 3)]);
    const edge = [0, 1, 2].map(k => Math.hypot(...sub(p[(k + 1) % 3], p[k])));
    const first = edge.indexOf(Math.max(...edge));
    const [a, b, c] = [0, 1, 2].map(k => p[(first + k) % 3]);
    const x = unit(sub(b, a)) ?? [1, 0, 0], ac = sub(c, a), top = dot(ac, x);
    const up = ac.map((v, k) => v - x[k] * top), y = unit(up) ?? across(x);
    // corner k of the file is corner (k - first) here: a (0, 0), b (w, 0), c (top, h)
    return { index, first, origin: a, x, y, w: edge[first], h: Math.hypot(...up), top };
  });
}

/** Texels per unit, so that all triangles together use about `budget` texels. */
export function density(tris, budget) {
  const pad = PAD + 0.5;        // rounding up costs half a texel on average
  let area = 0, rim = 0, longest = 1e-9;
  for (const { w, h } of tris) { area += w * h; rim += pad * (w + h); longest = Math.max(longest, w); }
  const left = budget - pad * pad * tris.length;
  if (left <= 0) throw new Error('too many triangles');
  return Math.min(2 * left / (rim + Math.sqrt(rim * rim + 4 * area * left)), 4000 / longest);
}

/** Halves the triangles by position until each group needs at most `limit` texels. */
export function split(tris, scale, limit) {
  const need = tris.reduce((sum, t) => sum + (t.w * scale + PAD) * (t.h * scale + PAD), 0);
  if (need <= limit || tris.length < 2) return [tris];
  const low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
  for (const { origin } of tris) for (let k = 0; k < 3; k++) {
    low[k] = Math.min(low[k], origin[k]); high[k] = Math.max(high[k], origin[k]);
  }
  const size = sub(high, low), axis = size.indexOf(Math.max(...size));
  const sorted = tris.toSorted((a, b) => a.origin[axis] - b.origin[axis]), half = tris.length >> 1;
  return [...split(sorted.slice(0, half), scale, limit), ...split(sorted.slice(half), scale, limit)];
}

/** Places the cells on shelves, tallest first. cells[i] belongs to tris[i]. */
export function pack(tris, scale) {
  const cells = tris.map(t => ({ x: 0, y: 0, w: Math.ceil(t.w * scale) + PAD, h: Math.ceil(t.h * scale) + PAD }));
  const width = Math.max(Math.ceil(Math.sqrt(cells.reduce((sum, c) => sum + c.w * c.h, 0))), cells.reduce((m, c) => Math.max(m, c.w), 0));
  let x = 0, y = 0, shelf = 0;
  for (const c of cells.toSorted((a, b) => b.h - a.h || b.w - a.w)) {
    if (x + c.w > width) { x = 0; y += shelf; shelf = 0; }
    shelf ||= c.h;
    c.x = x; c.y = y; x += c.w;
  }
  return { cells, width, height: y + shelf };
}

/** Position on the triangle's plane, in units, of a texel position inside its cell. */
export const onPlane = (scale, x, y) => [(x - PAD / 2) / scale, (y - PAD / 2) / scale];
/** Texture position of the triangle's own corners, in texels, in file order. */
export function corners(tri, cell, scale) {
  const flat = [[0, 0], [tri.w, 0], [tri.top, tri.h]];
  return [0, 1, 2].map(k => flat[(k - tri.first + 3) % 3]).map(([u, v]) => [cell.x + PAD / 2 + u * scale, cell.y + PAD / 2 + v * scale]);
}
/** How much each corner counts, in file order, at a point of the plane. Also valid outside the triangle. */
export function weights(tri, u, v) {
  const c = tri.h > 1e-12 ? v / tri.h : 0, b = tri.w > 1e-12 ? (u - tri.top * c) / tri.w : 0, own = [1 - b - c, b, c];
  return [0, 1, 2].map(k => own[(k - tri.first + 3) % 3]);
}
