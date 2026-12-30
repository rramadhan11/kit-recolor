// Recolors a photo using only its brightness, so any plastic can become any paint color.
// The canvas "color" blend keeps the photo's own lightness, which is why white and black
// never worked. Here brightness is measured relative to `ref`, the part's normal brightness.
const Recolor = (() => {
  const LINEAR = Float32Array.from({ length: 256 }, (_, i) => {
    const v = i / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  const SRGB = Uint8ClampedArray.from({ length: 4097 }, (_, i) => {
    const v = i / 4096;
    return 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
  });
  // Real paint is never pure black or pure white; without these limits shadows or highlights vanish.
  const DARKEST = 0.015, LIGHTEST = 0.85;
  // Brighter than this times `ref` is glare on the plastic: it stays white, whatever the paint.
  const GLARE = 1.4;
  // Keeps noise in near-black areas from being amplified.
  const REF_MIN = 0.01;
  const HUES = 36;

  function luminance(rgba) {
    const lum = new Float32Array(rgba.length / 4);
    for (let i = 0, p = 0; i < lum.length; i++, p += 4)
      lum[i] = 0.2126 * LINEAR[rgba[p]] + 0.7152 * LINEAR[rgba[p + 1]] + 0.0722 * LINEAR[rgba[p + 2]];
    return lum;
  }

  const toGray = y => SRGB[Math.round(Math.min(1, y) * 4096)];

  // The brightness below which gray plastic counts as dark: Otsu finds the two groups (on a log
  // scale), the emptiest level between them is the limit. Groups close together are only light and
  // shadow on one plastic, then nothing counts as dark.
  function darkLimit(grays) {
    const LOW = Math.log(0.002), count = new Float64Array(256);
    let total = 0, sum = 0;
    for (const y of grays) {
      const i = Math.round(255 * (1 - Math.log(Math.max(0.002, y)) / LOW));
      count[i]++; total++; sum += i;
    }
    let below = 0, sumBelow = 0, best = 0, dark = 0, light = 0;
    for (let i = 0; i < 255; i++) {
      below += count[i]; sumBelow += count[i] * i;
      if (!below || below === total) continue;
      const lo = sumBelow / below, hi = (sum - sumBelow) / (total - below), score = below * (total - below) * (hi - lo) ** 2;
      if (score > best) { best = score; dark = lo; light = hi; }
    }
    if ((light - dark) * -LOW / 255 < Math.log(8)) return 0;
    const around = i => {
      let n = 0;
      for (let d = -8; d <= 8; d++) n += (9 - Math.abs(d)) * (count[i + d] ?? 0);
      return n;
    };
    let limit = Math.ceil(dark);
    for (let i = limit; i <= light; i++) if (around(i) < around(limit)) limit = i;
    return Math.exp(LOW * (1 - limit / 255));
  }

  // The kind of plastic at each pixel: by hue, which shadow does not change, or dark/light when gray.
  function plastics(rgba, lum) {
    const kind = new Int16Array(lum.length), count = new Float64Array(HUES);
    for (let i = 0, p = 0; i < kind.length; i++, p += 4) {
      const r = LINEAR[rgba[p]], g = LINEAR[rgba[p + 1]], b = LINEAR[rgba[p + 2]];
      const max = Math.max(r, g, b), range = max - Math.min(r, g, b);
      if (max < 0.005 || range < max * 0.5) { kind[i] = -1; continue; }
      const sixth = max === r ? (g - b) / range + 6 : max === g ? (b - r) / range + 2 : (r - g) / range + 4;
      kind[i] = Math.floor(sixth / 6 * HUES) % HUES;
      count[kind[i]]++;
    }
    // Hues next to each other are one plastic: walk each one up to its peak.
    const at = i => (i + HUES) % HUES;
    const smooth = count.map((n, i) => 3 * n + 2 * (count[at(i - 1)] + count[at(i + 1)]) + count[at(i - 2)] + count[at(i + 2)]);
    const peak = Array.from(smooth, (_, i) => {
      for (;;) {
        const next = smooth[at(i - 1)] > smooth[at(i + 1)] ? at(i - 1) : at(i + 1);
        if (smooth[next] <= smooth[i]) return i;
        i = next;
      }
    });
    // Near-white is mostly background and would hide the gap.
    const limit = darkLimit(lum.filter((y, i) => kind[i] < 0 && y < 0.9));
    return kind.map((k, i) => k >= 0 ? peak[k] : lum[i] > limit ? HUES : HUES + 1);
  }

  // Mean over a (2r+1) square, cut off at the photo edge. Each pass blurs rows and swaps x and y.
  function boxMean(src, w, h, r) {
    const pass = (from, w, h) => {
      const to = new Float32Array(from.length);
      for (let y = 0; y < h; y++) {
        const row = y * w;
        let sum = 0, n = 0;
        for (let x = 0; x < Math.min(r, w); x++) { sum += from[row + x]; n++; }
        for (let x = 0; x < w; x++) {
          if (x + r < w) { sum += from[row + x + r]; n++; }
          if (x > r) { sum -= from[row + x - r - 1]; n--; }
          to[x * h + y] = sum / n;
        }
      }
      return to;
    };
    return pass(pass(src, w, h), h, w);
  }

  // `ref` for every pixel: how bright the same plastic nearby is where the light hits it. It depends
  // only on the photo, so a paint looks the same wherever a stroke starts.
  // shortcut: two gray plastics less than 8x apart count as one, add a manual picker if that misfires.
  function refMap(rgba, lum, w, h) {
    const side = Math.max(w, h), kind = plastics(rgba, lum), len = lum.length;
    const spot = Math.max(2, Math.round(side / 220)), area = Math.round(side / 17);   // a spot is wider than a panel line
    const ref = new Float32Array(len), weight = new Float32Array(len), mask = new Float32Array(len), light = new Float32Array(len);
    for (const k of new Set(kind)) {
      for (let i = 0; i < len; i++) { mask[i] = kind[i] === k ? 1 : 0; light[i] = mask[i] * Math.max(REF_MIN, lum[i]); }
      const share = boxMean(mask, w, h, spot), near = boxMean(mask, w, h, area), mean = boxMean(light, w, h, area);
      // The mean includes shadows. Raise it so three quarters of the plastic is darker, which leaves
      // the lit faces at the chosen color and only real glare above it.
      const ratios = [];
      for (let i = 0; i < len; i += 7) if (mask[i]) ratios.push(lum[i] * near[i] / mean[i]);
      const lit = Float32Array.from(ratios).sort()[Math.floor(ratios.length * 0.75)] || 1;
      for (let i = 0; i < len; i++) {
        if (near[i] < 1e-5) continue;
        const s = share[i] ** 4;      // the plastic that fills most of the spot decides
        ref[i] += s * lit * mean[i] / near[i];
        weight[i] += s;
      }
    }
    for (let i = 0; i < len; i++) ref[i] = Math.max(REF_MIN, ref[i] / weight[i]);
    return ref;
  }

  // The color to store for a chosen paint, as [r, g, b] in 0..255.
  const paintable = hex => [1, 3, 5].map(i =>
    toGray(Math.min(LIGHTEST, Math.max(DARKEST, LINEAR[parseInt(hex.slice(i, i + 2), 16)]))));

  // finish: -1 matte, 0 as painted, 1 glossy. Matte evens out light and shadow and trades glare
  // for a faint haze. Glossy deepens shadows and adds a sheen to whatever faces the light, so it
  // shows even in evenly lit photos; the sheen is weaker on dark plastic, where light varies more.
  function shadeAt(s, finish) {
    const t = Math.min(s, GLARE);
    const goal = finish < 0
      ? (t < 1 ? t * (1.7 - 0.7 * t) : 1 + (t - 1) * 0.15)
      : (t < 1 ? t * t : 1 + (t - 1) * 1.4);
    return t + (goal - t) * Math.abs(finish);
  }
  function glareAt(y, ref, finish) {
    const plain = Math.max(0, y - ref * GLARE) * 0.6;
    const sheen = Math.sqrt(ref) * Math.max(0, Math.min(y / ref, GLARE) - 1.03);
    const goal = finish < 0 ? 0.025 : sheen + Math.max(0, y - ref * GLARE) * 0.9;
    return plain + (goal - plain) * Math.abs(finish);
  }

  // Draws one w x h area at (x, y) of a photo `stride` wide; lum and ref cover the whole photo.
  // The layers are RGBA of that area: color = paint, coat = finish (black matte, white glossy).
  function render(lum, ref, stride, x, y, w, h, color, coat, out) {
    for (let j = 0, p = 0; j < h; j++)
      for (let i = 0; i < w; i++, p += 4) {
        const painted = color[p + 3] / 255, coated = coat[p + 3] / 255;
        if (!painted && !coated) continue;
        const at = (y + j) * stride + x + i, light = lum[at], r = ref[at];
        const finish = (coat[p] / 127.5 - 1) * coated;
        // Bare plastic is its own paint. The floor keeps bright edges beside a dark part from turning dark.
        const bare = Math.max(r, light / GLARE);
        const under = toGray(bare * shadeAt(light / bare, finish) + (coated && glareAt(light, bare, finish)));
        const shade = shadeAt(light / r, finish), glare = glareAt(light, r, finish);
        for (let c = 0; c < 3; c++)
          out[p + c] = under + (toGray(LINEAR[color[p + c]] * shade + glare) - under) * painted;
        out[p + 3] = 255;
      }
    return out;
  }

  return { luminance, toGray, refMap, paintable, render };
})();
if (typeof module !== 'undefined') module.exports = Recolor;
