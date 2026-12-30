// Run: node recolor.test.js
const assert = require('node:assert');
const { luminance, refMap, paintable, render } = require('./recolor.js');

// Dark blue plastic: shadow, normal, glare.
const lum = luminance(new Uint8ClampedArray([12, 20, 60, 255, 30, 55, 165, 255, 235, 240, 250, 255]));
const ref = new Float32Array(3).fill(lum[1]);
const layer = (rgb, alpha, n = 3) => Uint8ClampedArray.from({ length: n * 4 }, (_, i) => i % 4 < 3 ? rgb[i % 4] : alpha);
const gray = v => [v, v, v];
// finish: null, 'matte' or 'glossy'; hex null = bare plastic
const paint = (hex, finish = null, at = ref) => {
  const px = render(lum, at, 3, 0, 0, 3, 1, layer(hex ? paintable(hex) : gray(0), hex ? 255 : 0),
    layer(gray(finish === 'glossy' ? 255 : 0), finish ? 255 : 0), new Uint8ClampedArray(12));
  return [0, 4, 8].map(i => [...px.slice(i, i + 3)]);
};

const [whiteShadow, white] = paint('#ffffff');
assert(Math.min(...white) > 225, 'white over dark plastic must look white');
assert(whiteShadow[0] < white[0] - 40, 'white keeps its shadows');

const [blackShadow, black, blackGlare] = paint('#000000');
assert(Math.max(...black) < 45, 'black must look black');
assert(blackShadow[0] < black[0] && blackGlare[0] > black[0] + 60, 'black keeps shading and glare');

paint('#397be5')[1].forEach((v, c) =>
  assert(Math.abs(v - [0x39, 0x7b, 0xe5][c]) <= 2, 'at normal brightness you get the chosen color'));

const [red, matte, glossy] = [null, 'matte', 'glossy'].map(f => paint('#d02030', f).map(px => px[1]));
assert(matte[0] > red[0] && glossy[0] <= red[0], 'matte lifts shadows, glossy deepens them');
assert(matte[2] < red[2] - 60 && glossy[2] > red[2], 'matte drops glare, glossy adds it');

assert.deepStrictEqual(paint(null), [0, 0, 0].map(() => [0, 0, 0]), 'untouched plastic is left alone');
assert(paint(null, 'matte', new Float32Array(3).fill(0.01))[2][0] > 180, 'a coat must not darken bright edges beside a dark part');

// A photo of four plastics side by side, 60 px each, with a 2 px panel line across.
const W = 240, H = 80, LINE = 40;
const picture = plastic => {
  const rgba = new Uint8ClampedArray(W * H * 4);
  for (let y = 0, p = 0; y < H; y++)
    for (let x = 0; x < W; x++, p += 4)
      rgba.set([...plastic(x, y).map(v => y === LINE || y === LINE + 1 ? v * 0.2 : v), 255], p);
  const lum = luminance(rgba), ref = refMap(rgba, lum, W, H);
  const orange = render(lum, ref, W, 0, 0, W, H, layer(paintable('#ff8b36'), 255, W * H), layer(gray(0), 0, W * H), new Uint8ClampedArray(W * H * 4));
  return { ref, at: (x, y) => [...orange.slice((y * W + x) * 4, (y * W + x) * 4 + 3)] };
};
const four = picture(x => [[225, 228, 232], [25, 45, 130], [45, 44, 48], [205, 30, 40]][Math.floor(x / 60)]);
for (const x of [30, 90, 150, 210]) {
  four.at(x, 20).forEach((v, c) => assert(Math.abs(v - paintable('#ff8b36')[c]) <= 8, 'one paint, one color on every plastic'));
  assert(four.at(x, LINE)[0] < 160, 'panel lines stay dark');
}
const shaded = picture((x, y) => gray(230 - x * 0.5));      // white plastic turning into shadow
for (let x = 5; x < W - 5; x += 5) assert(shaded.at(x, 20)[0] <= shaded.at(x - 5, 20)[0] + 3, 'a shadow stays a shadow');
assert([...picture(() => gray(0)).ref, ...picture(() => gray(255)).ref].every(v => v > 0 && v < 1.1), 'flat photos are safe');
console.log('ok');
