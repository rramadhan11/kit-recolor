// Run: node atlas.test.mjs
import assert from 'node:assert';
import { corners, density, flatten, onPlane, pack, split, weights } from './atlas.mjs';

// Big, small, needle-thin and collapsed triangles, repeatable.
let seed = 7;
const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const list = [];
for (let i = 0; i < 4000; i++) {
  const at = [random() * 8, random() * 8, random() * 8], size = i % 50 ? 0.15 : 3;
  for (let k = 0; k < 3; k++) for (let c = 0; c < 3; c++) list.push(at[c] + (random() - 0.5) * size * (i % 7 || c === 0 ? 1 : 0.001));
}
list.push(1, 1, 1, 1, 1, 1, 1, 1, 1, /* one point */ 0, 0, 0, 1, 0, 0, 2, 0, 0 /* one line */);
const pos = Float32Array.from(list), tris = flatten(pos), BUDGET = 2e6;
const scale = density(tris, BUDGET), groups = split(tris, scale, 3e5);

assert.deepStrictEqual(groups.flat().map(t => t.index).sort((a, b) => a - b), tris.map(t => t.index), 'no triangle is lost or doubled');
assert(groups.length > 4, 'a big model is cut into groups');

let used = 0, needed = 0;
for (const group of groups) {
  const { cells, width, height } = pack(group, scale);
  used += width * height;
  needed += cells.reduce((sum, c) => sum + c.w * c.h, 0);
  const taken = new Uint8Array(width * height);
  group.forEach((tri, i) => {
    const cell = cells[i];
    assert(cell.x + cell.w <= width && cell.y + cell.h <= height, 'cells stay inside the texture');
    for (let y = cell.y; y < cell.y + cell.h; y++) for (let x = cell.x; x < cell.x + cell.w; x++)
      assert(!taken[y * width + x]++, 'cells do not overlap');

    const flat = corners(tri, cell, scale), file = [0, 3, 6].map(k => [...pos.subarray(tri.index * 9 + k, tri.index * 9 + k + 3)]);
    flat.forEach(([x, y], k) => {
      assert(x >= cell.x + 1 - 1e-6 && x <= cell.x + cell.w - 1 + 1e-6 && y >= cell.y + 1 - 1e-6 && y <= cell.y + cell.h - 1 + 1e-6, 'one spare texel around');
      const [u, v] = onPlane(scale, x - cell.x, y - cell.y);
      tri.origin.forEach((o, c) => assert(Math.abs(o + tri.x[c] * u + tri.y[c] * v - file[k][c]) < 1e-5, 'a corner paints where it is on the model'));
      if (tri.h > 1e-4) weights(tri, u, v).forEach((w, n) => assert(Math.abs(w - (n === k)) < 1e-3, 'a corner has its own weight'));
    });
  });
}
assert(Math.abs(needed / BUDGET - 1) < 0.05, `cells add up to the budget: ${needed}`);
assert(used < needed * 1.5, `little is wasted between the shelves: ${used}`);
assert.throws(() => density(tris, 1000), /too many/);
console.log('ok');
