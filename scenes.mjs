// The surroundings of the model. They are drawn by code and carry their own light and shade in their colours, so the lamp
// on the model, and with it the look of the paint, is the same everywhere.
import * as THREE from 'three';

export const SCENES = { studio: 'Studio', hangar: 'Hanggar', sky: 'Di atas awan', moon: 'Bulan' };

const DIN = '"DIN Alternate",Bahnschrift,"Roboto Condensed","Arial Narrow",sans-serif';
const random = seed => () => { seed = Math.imul(seed ^ seed >>> 15, seed | 1); seed ^= seed + Math.imul(seed ^ seed >>> 7, seed | 61); return ((seed ^ seed >>> 14) >>> 0) / 2 ** 32; };
const mix = (a, b, t) => a + (b - a) * t;
const ramp = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Collects boxes and draws them as one mesh. Light comes from above; `haze` fades what is far from the middle. */
function kit(haze = null) {
  const position = [], color = [], c = new THREE.Color(), v = new THREE.Vector3(), far = haze && new THREE.Color(haze[0]);
  const SIDES = [[[1, 0, 0], .72], [[-1, 0, 0], .72], [[0, 1, 0], 1], [[0, -1, 0], .42], [[0, 0, 1], .86], [[0, 0, -1], .6]];
  return {
    /** A box around (x, y, z), turned about Z by tilt degrees. glow: a lamp, without shade. */
    box(x, y, z, w, h, d, hex, { tilt = 0, glow = false } = {}) {
      const turn = tilt * Math.PI / 180;
      for (const [[nx, ny, nz], light] of SIDES) {
        const n = new THREE.Vector3(nx, ny, nz), a = new THREE.Vector3(ny || nz, nx, 0), b = n.clone().cross(a);
        for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) {
          v.copy(n).addScaledVector(a, p).addScaledVector(b, q).multiply({ x: w / 2, y: h / 2, z: d / 2 });
          v.set(v.x * Math.cos(turn) - v.y * Math.sin(turn) + x, v.x * Math.sin(turn) + v.y * Math.cos(turn) + y, v.z + z);
          position.push(...v);
          c.set(hex);
          if (!glow) c.multiplyScalar(light * mix(.62, 1, ramp(0, 3.5, v.y)));
          if (far && !glow) c.lerp(far, haze[1]);
          color.push(c.r, c.g, c.b);
        }
      }
    },
    mesh() {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
      return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }));
    },
  };
}

/** A square texture drawn on a canvas. */
function drawn(size, draw) {
  const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size });
  draw(canvas.getContext('2d'), size);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}
function speckle(ctx, size, count, seed, strength) {
  const next = random(seed);
  for (let i = 0; i < count; i++) {
    ctx.fillStyle = `rgba(${next() < .5 ? '0,0,0' : '255,255,255'},${next() * strength})`;
    ctx.beginPath();
    ctx.arc(next() * size, next() * size, next() ** 3 * size * .02 + 1, 0, 7);
    ctx.fill();
  }
}
function hazardRing(ctx, x, y, r, wide, count = 72) {
  ctx.lineWidth = wide;
  for (let i = 0; i < count; i++) {
    ctx.strokeStyle = i % 2 ? '#26282a' : '#d9a520';
    ctx.beginPath();
    ctx.arc(x, y, r, i / count * Math.PI * 2, (i + 1.04) / count * Math.PI * 2);
    ctx.stroke();
  }
}
const flat = (geometry, material, y = 0) => { const m = new THREE.Mesh(geometry, material); m.rotation.x = -Math.PI / 2; m.position.y = y; return m; };
const shade = (radius, opacity) => { const m = flat(new THREE.CircleGeometry(radius, 64), new THREE.ShadowMaterial({ opacity }), .004); m.receiveShadow = true; return m; };

function studio(group) {
  const grid = new THREE.GridHelper(10, 20, 0x6f767a, 0x8d9498);
  Object.assign(grid.material, { transparent: true, opacity: .4 });
  group.add(flat(new THREE.CircleGeometry(5.3, 64), new THREE.MeshBasicMaterial({ color: 0x8d9498, transparent: true, opacity: .35 }), -.01), shade(5.3, .3), grid);
}

function hangar(group) {
  const HALF = 14, LONG = 56, HIGH = 14.5, STEEL = 0x8b9093, DARK = 0x4a4e51, PALE = 0xb9bdbf, YELLOW = 0xd9a520, LAMP = 0xfdfcf4;
  const floor = (half, paint) => new THREE.MeshBasicMaterial({ toneMapped: false, map: drawn(2048, (ctx, size) => {
    const unit = size / (half * 2), mid = size / 2;
    ctx.fillStyle = '#83888b'; ctx.fillRect(0, 0, size, size);
    speckle(ctx, size, 5000, 7, .035);
    ctx.lineWidth = .04 * unit;
    for (let at = 0; at <= half * 2; at += 4) for (const [x, y, w, h] of [[at * unit, 0, 0, size], [0, at * unit, size, 0]]) {      // slabs
      ctx.strokeStyle = '#5f6467'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w, y + h); ctx.stroke();
    }
    ctx.fillStyle = '#d9a520';      // the lane to the door
    for (const x of [-5.4, 5.2]) ctx.fillRect(mid + x * unit, 0, .2 * unit, size);
    paint?.(ctx, mid, unit);
    const light = ctx.createRadialGradient(mid, mid, 0, mid, mid, HALF * 1.3 * unit);
    light.addColorStop(0, 'rgba(255,255,255,.16)'); light.addColorStop(.45, 'rgba(255,255,255,0)'); light.addColorStop(1, 'rgba(0,0,0,.5)');
    ctx.fillStyle = light; ctx.fillRect(0, 0, size, size);
  }) });
  const stand = floor(HALF, (ctx, mid, unit) => {
    ctx.fillStyle = '#777c7f'; ctx.beginPath(); ctx.arc(mid, mid, 6.1 * unit, 0, 7); ctx.fill();
    hazardRing(ctx, mid, mid, 6.1 * unit, .38 * unit);
    ctx.strokeStyle = '#5f6467'; ctx.lineWidth = 3;
    for (const r of [2.4, 4.4]) { ctx.beginPath(); ctx.arc(mid, mid, r * unit, 0, 7); ctx.stroke(); }
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; ctx.beginPath(); ctx.moveTo(mid + Math.cos(a) * 2.4 * unit, mid + Math.sin(a) * 2.4 * unit); ctx.lineTo(mid + Math.cos(a) * 5.9 * unit, mid + Math.sin(a) * 5.9 * unit); ctx.stroke(); }
    ctx.fillStyle = '#e4e6e6'; ctx.font = `700 ${.8 * unit}px ${DIN}`; ctx.textAlign = 'center';
    ctx.fillText('HANGGAR 03', mid, mid + 7.4 * unit);
  });
  // Floor, walls and roof go on past the corners: a camera that has backed out through a hidden wall still sees a hall.
  group.add(flat(new THREE.PlaneGeometry(HALF * 2, HALF * 2), stand), flat(new THREE.PlaneGeometry(LONG * 2, LONG * 2), floor(LONG), -.03), shade(HALF, .38));

  const next = random(11);
  /** One wall, seen from inside: it stands at z = 0 and its fittings come forward. */
  function wall(turn, fit) {
    const k = kit(['#9aa0a3', .16]);
    k.box(0, HIGH / 2, -.1, LONG * 2, HIGH, .2, 0x7a7f82);
    for (let x = -LONG + .7; x < LONG; x += 1.4) k.box(x, HIGH / 2, .06, .12, HIGH, .12, STEEL);                  // cladding
    for (const y of [.35, 3.4, 9.8, 13.9]) k.box(0, y, .14, LONG * 2, .3, .22, DARK);
    for (const x of [7, HALF - .4, 21, 28, 35, 42, 49].flatMap(x => [-x, x])) {                                                              // columns
      k.box(x, HIGH / 2, .5, .16, HIGH, .9, PALE);
      for (const z of [.08, .95]) k.box(x, HIGH / 2, z, .7, HIGH, .12, STEEL);
      for (let i = 0; i < 6; i++) k.box(x, .16 + i * .3, 1.02, .72, .15, .04, i % 2 ? 0x26282a : YELLOW);
    }
    for (let x = -52.5; x <= 52.5; x += 7) k.box(x, 11.8, .1, 5.2, 1.5, .1, LAMP, { glow: true });                // high windows
    for (let x = -52.5; x <= 52.5; x += 7) for (let i = -2; i <= 2; i++) k.box(x + i * 1.04, 11.8, .18, .08, 1.6, .08, DARK);
    fit(k);
    const side = new THREE.Group().add(k.mesh());
    side.rotation.y = turn;
    side.position.set(-Math.sin(turn) * HALF, 0, -Math.cos(turn) * HALF);
    side.userData.hide = eye => -Math.sin(turn) * eye.x - Math.cos(turn) * eye.z > HALF - 3.6;                      // it would stand in the way
    group.add(side);
  }
  const rail = (k, x, y, z, w) => {
    for (const up of [.5, 1]) k.box(x, y + up, z, w, .06, .06, YELLOW);
    for (let i = 0; i <= Math.round(w / 1.2); i++) k.box(x - w / 2 + i * w / Math.round(w / 1.2), y + .5, z, .06, 1, .06, YELLOW);
  };
  const crates = (k, x) => {
    for (const [dx, y, z, w, h, hex] of [[0, 0, 1.7, 1.7, 1.2, 0x7d6a45], [1.7, 0, 1.5, 1.3, 1, 0x5d6b5a], [.2, 1.2, 1.7, 1.2, .9, 0x5d6b5a], [-1.7, 0, 1.8, 1.2, 1.5, 0x8b4038]]) {
      k.box(x + dx, y + h / 2, z, w, h, w * .85, hex);
      for (const e of [-1, 1]) k.box(x + dx + e * w * .42, y + h / 2, z, .08, h + .03, w * .88, DARK);
    }
  };
  // the gate, with a walkway over it
  wall(0, k => {
    for (const s of [-1, 1]) {
      k.box(s * 2.66, 4.4, .5, 5.2, 8.6, .3, PALE);
      for (const y of [.5, 3.1, 5.7, 8.4]) k.box(s * 2.66, y, .72, 5.2, .24, .2, STEEL);
      for (const x of [.25, 2.66, 5.1]) k.box(s * x, 4.4, .72, .22, 8.6, .2, STEEL);
      for (const y of [1.8, 7.05]) for (const x of [1.45, 3.88]) k.box(s * x, y, .66, .12, 3.3, .1, STEEL, { tilt: s * (y < 4 ? 43 : -43) });
      for (let i = 0; i < 9; i++) k.box(s * (.42 + i * .56), .28, .86, .28, .5, .04, i % 2 ? 0x26282a : YELLOW);
      k.box(s * 5.75, 4.6, .8, .6, 9.2, 1, DARK);
      k.box(s * 5.75, 7.6, 1.35, .3, .5, .14, 0xe2583a, { glow: true });
    }
    k.box(0, 9.1, .9, 12.2, .7, 1.3, DARK);
    k.box(0, 9.55, 1.7, 26.4, .14, 2.4, STEEL);
    rail(k, 0, 9.6, 2.85, 26.4);
    for (const x of [-10.2, 10.2]) crates(k, x);
  });
  // both sides: a service gantry with walkways, ladder, lamps and pipes
  for (const turn of [Math.PI / 2, -Math.PI / 2]) wall(turn, k => {
    for (const y of [4.6, 8.6]) {
      k.box(0, y, 1.9, 13.2, .16, 2.4, STEEL);
      k.box(0, y - .2, 3.05, 13.2, .26, .1, DARK);
      rail(k, 0, y + .06, 3.05, 13.2);
      for (let x = -5; x <= 5; x += 2.5) k.box(x, y - .16, 1.9, 1.5, .06, .3, LAMP, { glow: true });
    }
    for (const x of [-6.4, -2.2, 2.2, 6.4]) for (const z of [.9, 2.95]) k.box(x, 4.6, z, .26, 9.2, .26, DARK);
    for (const x of [-4.3, 4.3]) for (const y of [2.3, 6.6]) k.box(x, y, 2.95, .1, 5.7, .1, STEEL, { tilt: x < 0 ? 46 : -46 });
    for (let y = .3; y < 9; y += .4) k.box(0, y, 3.2, .7, .06, .06, YELLOW);
    for (const x of [-.36, .36]) k.box(x, 4.7, 3.2, .07, 9.4, .07, YELLOW);
    for (const [y, r, hex] of [[5.9, .3, 0x8b4038], [6.4, .22, PALE], [10.6, .4, STEEL]]) k.box(0, y, .4, LONG * 2, r, r, hex);
    for (let x = -5.2; x < 6; x += 2.6 + next()) k.box(x, .8, 1.2, 1.3, 1.6, .8, [0x5d6b5a, DARK, PALE][Math.floor(next() * 3)]);
    for (const x of [-10.4, 10.4]) crates(k, x);
  });
  wall(Math.PI, k => { for (const x of [-9, 0, 9]) crates(k, x); });

  const roof = kit(['#9aa0a3', .1]);
  roof.box(0, HIGH + .1, 0, LONG * 2, .2, LONG * 2, 0x9ca1a4);
  for (let z = -50.4; z < 51; z += 5.6) {
    for (const y of [HIGH - .2, HIGH - 1.4]) roof.box(0, y, z, LONG * 2, .2, .3, STEEL);
    for (let x = -LONG + .7, i = 0; x < LONG; x += 1.4, i++) roof.box(x, HIGH - .8, z, .1, 1.7, .1, STEEL, { tilt: i % 2 ? 48 : -48 });
  }
  for (let z = -47.6; z < 48; z += 5.6) for (let x = -47.6; x < 48; x += 5.6) roof.box(x, HIGH - .5, z, 3.4, .12, .8, LAMP, { glow: true });
  const top = roof.mesh();
  top.userData.hide = eye => eye.y > HIGH - 1.6;
  group.add(top);
  return { background: 0x9aa0a3 };
}

const NOISE = `
  float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float noise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
      mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }
  float fbm(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= 0.5; } return s; }`;

function sky(group, renderer) {
  // The clouds are drawn once, into a cube around the camera.
  const target = new THREE.WebGLCubeRenderTarget(1536, { colorSpace: THREE.SRGBColorSpace });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, toneMapped: false,
    vertexShader: 'varying vec3 dir; void main() { dir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 dir; ${NOISE}
      const vec3 sun = normalize(vec3(-0.55, 0.42, -0.72));
      void main() {
        vec3 d = normalize(dir);
        float glow = max(dot(d, sun), 0.0);
        vec3 haze = mix(vec3(0.42, 0.62, 0.80), vec3(1.0, 0.86, 0.66), pow(glow, 4.0) * 0.7);
        vec3 col = mix(haze, vec3(0.05, 0.19, 0.48), pow(max(d.y, 0.0), 0.42));
        col += vec3(1.0, 0.86, 0.62) * (pow(glow, 900.0) * 6.0 + pow(glow, 40.0) * 0.28);
        if (d.y > 0.0) {                                   // thin clouds high up
          vec3 p = vec3(d.x, 0.0, d.z) / (d.y + 0.12) * vec3(1.1, 1.0, 2.6);
          col = mix(col, vec3(1.0), smoothstep(0.5, 0.85, fbm(p + 3.0)) * 0.5 * smoothstep(0.02, 0.3, d.y));
        }
        // banks on the horizon, then the sea of clouds below
        float top = (fbm(vec3(d.x, 0.0, d.z) * 3.2 + 11.0) - 0.40) * 0.40 + (fbm(d * 13.0) - 0.5) * 0.09;
        float bank = smoothstep(-0.012, 0.012, top - d.y);
        float lit = fbm(d * 9.0 + sun * 0.35) - fbm(d * 9.0);
        vec3 cloud = mix(vec3(0.52, 0.62, 0.74), vec3(1.0, 0.98, 0.95), clamp(0.62 - lit * 2.4 + (d.y - top) * 2.2, 0.0, 1.0));
        col = mix(col, mix(cloud, haze, 0.25), bank * step(-0.02, d.y + 0.3));
        if (d.y < 0.0) {
          vec3 p = vec3(d.x, 0.0, d.z) / (0.05 - d.y);
          float a = fbm(p * 0.8), b = fbm(p * 0.8 + sun * 0.22);
          vec3 sea = mix(vec3(0.47, 0.58, 0.72), vec3(1.0, 0.985, 0.96), clamp(0.55 + (a - b) * 3.2 + (a - 0.5) * 1.1, 0.0, 1.0));
          col = mix(col, mix(haze, sea, smoothstep(0.0, 0.16, -d.y)), smoothstep(0.0, 0.07, -d.y));
        }
        gl_FragColor = vec4(col, 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  new THREE.CubeCamera(.1, 100, target).update(renderer, new THREE.Scene().add(dome));
  dome.geometry.dispose(); dome.material.dispose();

  const RADIUS = 7.6, deck = drawn(2048, (ctx, size) => {
    const mid = size / 2, unit = mid / RADIUS;
    ctx.fillStyle = '#7d8386'; ctx.fillRect(0, 0, size, size);
    speckle(ctx, size, 3500, 5, .035);
    ctx.strokeStyle = '#5b6063'; ctx.lineWidth = 4;
    for (let i = -7; i <= 7; i += 2) { ctx.strokeRect(-9, mid + i * unit, size + 18, 2 * unit); ctx.strokeRect(mid + i * unit, -9, 2 * unit, size + 18); }
    hazardRing(ctx, mid, mid, 7.2 * unit, .36 * unit, 96);
    ctx.strokeStyle = '#e8eaea'; ctx.lineWidth = .16 * unit;
    ctx.beginPath(); ctx.arc(mid, mid, 5.4 * unit, 0, 7); ctx.stroke();
    ctx.fillStyle = '#e8eaea'; ctx.font = `700 ${1.1 * unit}px ${DIN}`; ctx.textAlign = 'center';
    ctx.fillText('LANDASAN 03', mid, mid + 4.6 * unit);
  });
  const pad = new THREE.Group(), under = kit();
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(RADIUS, RADIUS - .5, .7, 96, 1, true), new THREE.MeshBasicMaterial({ color: 0x5c6265, toneMapped: false }));
  rim.position.y = -.35;
  for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2; under.box(Math.cos(a) * 7.45, .06, Math.sin(a) * 7.45, .14, .12, .14, i % 2 ? 0xfdfcf4 : 0xe2583a, { glow: true }); }
  pad.add(flat(new THREE.CircleGeometry(RADIUS, 96), new THREE.MeshBasicMaterial({ map: deck, toneMapped: false })), rim, under.mesh(), shade(RADIUS, .4));
  pad.userData.hide = eye => eye.y < 0;          // leaves the soles free
  group.add(pad);
  return { background: target.texture, dispose: () => target.dispose() };
}

function moon(group) {
  const next = random(23), sun = new THREE.Vector3(-.62, .42, .5).normalize(), v = new THREE.Vector3();
  const craters = Array.from({ length: 150 }, () => { const a = next() * Math.PI * 2, far = 11 + next() ** 1.5 * 110; return { x: Math.cos(a) * far, z: Math.sin(a) * far, r: (.5 + next() ** 3 * 7) * (.6 + far / 60) }; });
  const waves = Array.from({ length: 14 }, (_, i) => { const a = next() * Math.PI * 2, f = .05 * 1.42 ** i; return { x: Math.cos(a) * f, z: Math.sin(a) * f, at: next() * 7, high: .55 / 1.5 ** i }; });
  const height = (x, z) => {
    const far = Math.hypot(x, z);
    let y = waves.reduce((sum, w) => sum + Math.sin(x * w.x + z * w.z + w.at) * w.high, 0) * ramp(7, 26, far);
    for (const c of craters) {
      const t = Math.hypot(x - c.x, z - c.z) / c.r;
      if (t < 1.9) y += c.r * (t < 1 ? .3 * t * t - .22 : .08 * (1 - ramp(1, 1.9, t))) * ramp(7.5, 11, far);
    }
    const ridge = Math.sin(Math.atan2(z, x) * 5 + 1) * .5 + Math.sin(Math.atan2(z, x) * 11 + 4) * .3 + Math.sin(Math.atan2(z, x) * 23) * .2;
    return y + ramp(70, 130, far) * (9 + ridge * 7);          // mountains, beyond where the camera can go
  };
  const RINGS = 150, AROUND = 220, position = [], color = [], uv = [], index = [];
  const light = (n, tone) => tone * (.05 + .95 * Math.max(0, n.dot(sun)));
  for (let i = 0; i <= RINGS; i++) for (let j = 0; j <= AROUND; j++) {
    const far = 150 * (i / RINGS) ** 2.2, a = j / AROUND * Math.PI * 2, x = Math.cos(a) * far, z = Math.sin(a) * far, e = .05 + far * .012;
    const y = height(x, z), l = light(v.set(y - height(x + e, z), e, y - height(x, z + e)).normalize(), .62);
    position.push(x, y, z); color.push(l, l * .985, l * .96); uv.push(x / 7, z / 7);
    if (i < RINGS && j < AROUND) { const p = i * (AROUND + 1) + j, q = p + AROUND + 1; index.push(p, p + 1, q, p + 1, q + 1, q); }
  }
  const ground = new THREE.BufferGeometry().setIndex(index);
  for (const [name, list, size] of [['position', position, 3], ['color', color, 3], ['uv', uv, 2]]) ground.setAttribute(name, new THREE.Float32BufferAttribute(list, size));
  const dust = drawn(1024, (ctx, size) => { ctx.fillStyle = '#d8d8d8'; ctx.fillRect(0, 0, size, size); speckle(ctx, size, 9000, 3, .1); });
  dust.wrapS = dust.wrapT = THREE.RepeatWrapping;
  group.add(new THREE.Mesh(ground, new THREE.MeshBasicMaterial({ vertexColors: true, map: dust, toneMapped: false })), shade(8, .6));

  const rock = new THREE.IcosahedronGeometry(1, 2), at = rock.attributes.position;
  for (let i = 0; i < at.count; i++) { v.fromBufferAttribute(at, i); v.multiplyScalar(.75 + .25 * Math.sin(v.x * 5 + 1) * Math.sin(v.y * 4) + .16 * Math.sin(v.z * 9)); at.setXYZ(i, v.x, v.y * .7, v.z); }
  rock.computeVertexNormals();
  const tones = [];
  for (let i = 0; i < at.count; i++) { const l = light(v.fromBufferAttribute(rock.attributes.normal, i), .6); tones.push(l, l * .985, l * .96); }
  rock.setAttribute('color', new THREE.Float32BufferAttribute(tones, 3));
  const rocks = new THREE.InstancedMesh(rock, new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }), 170), m = new THREE.Object3D();
  for (let i = 0; i < rocks.count; i++) {
    const a = next() * Math.PI * 2, far = 8.5 + next() ** 1.7 * 60, r = .06 + next() ** 4 * .7;
    m.position.set(Math.cos(a) * far, 0, Math.sin(a) * far); m.position.y = height(m.position.x, m.position.z) + r * .2;
    m.scale.setScalar(r); m.updateMatrix(); rocks.setMatrixAt(i, m.matrix);
  }
  group.add(rocks);

  const stars = [], tints = [];
  for (let i = 0; i < 2600; i++) { const y = next() * 1.1 - .1, a = next() * Math.PI * 2, r = Math.sqrt(1 - Math.min(1, y * y)), l = .25 + next() ** 5 * .75; stars.push(Math.cos(a) * r * 240, y * 240, Math.sin(a) * r * 240); tints.push(l, l, l * (.9 + next() * .1)); }
  const field = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(stars, 3)).setAttribute('color', new THREE.Float32BufferAttribute(tints, 3));
  group.add(new THREE.Points(field, new THREE.PointsMaterial({ size: 2.2, sizeAttenuation: false, vertexColors: true, toneMapped: false })));
  const earth = new THREE.Mesh(new THREE.SphereGeometry(13, 64, 48), new THREE.ShaderMaterial({
    toneMapped: false, uniforms: { sun: { value: sun } },
    vertexShader: 'varying vec3 n, p, w; void main() { n = position / 13.0; vec4 q = modelMatrix * vec4(position, 1.0); w = q.xyz; p = n; gl_Position = projectionMatrix * viewMatrix * q; }',
    fragmentShader: `uniform vec3 sun; varying vec3 n, p, w; ${NOISE}
      void main() {
        float land = smoothstep(0.5, 0.54, fbm(p * 2.1 + 4.0)), cloud = smoothstep(0.48, 0.74, fbm(p * vec3(2.6, 5.0, 2.6) + 9.0));
        vec3 col = mix(vec3(0.015, 0.09, 0.26), mix(vec3(0.07, 0.17, 0.05), vec3(0.32, 0.24, 0.12), fbm(p * 5.0)), land);
        col = mix(col, vec3(0.92), max(cloud, smoothstep(0.8, 0.9, abs(p.y)) * 0.9));
        float day = smoothstep(-0.12, 0.35, dot(n, sun)), edge = 1.0 - max(dot(n, normalize(cameraPosition - w)), 0.0);
        gl_FragColor = vec4(col * day + vec3(0.18, 0.42, 0.85) * pow(edge, 3.0) * day, 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  earth.position.set(-14, 31, -205);
  group.add(earth);
  return { background: 0x030304 };
}

const BUILD = { studio, hangar, sky, moon };

/** Shows one of SCENES at a time around the model. */
export function createBackdrop(scene, renderer) {
  let group = null, dispose = null;
  return {
    show(id) {
      group?.traverse(o => { o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose(); o.dispose?.(); });
      group?.removeFromParent();
      dispose?.();
      group = new THREE.Group();
      const made = BUILD[id](group, renderer) ?? {};
      dispose = made.dispose;
      scene.background = made.background === undefined ? null : made.background.isTexture ? made.background : new THREE.Color(made.background);
      scene.add(group);
    },
    /** Takes away what stands between the camera and the model. */
    look(eye) { for (const part of group.children) if (part.userData.hide) part.visible = !part.userData.hide(eye); },
  };
}
