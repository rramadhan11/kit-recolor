// Paints on any three.js model with a round brush: what the ring covers on screen gets the colour, nothing behind it.
// Every part of the model gets textures of its own (see atlas.mjs), drawn on the GPU.
import * as THREE from 'three';
import { corners, density, flatten, onPlane, pack, split, weights } from './atlas.mjs?v=1';

const BUDGET = 32e6;             // texels for the whole model, 4 bytes each
const PATCH = 1e6;               // texels per texture; undo and saving work per texture, so keep it small
const MAX_TRIANGLES = 250000;
const UNDO_LIMIT = 20, UNDO_TEXELS = 64e6;

const pixel = v => Object.assign(new THREE.DataTexture(new Uint8Array([v, v, v, 255]), 1, 1), { needsUpdate: true });
const NONE = pixel(0), ALL = pixel(255);

// What the camera sees: world position per screen pixel, and which part it is, negative for the back of a surface.
const seenMaterial = id => new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: { id: { value: id } },
  vertexShader: `varying vec3 vPos;
    void main() { vec4 p = modelMatrix * vec4(position, 1.0); vPos = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }`,
  fragmentShader: `uniform float id; varying vec3 vPos; void main() { gl_FragColor = vec4(vPos, gl_FrontFacing ? id : -id); }`,
});

// One straight piece of a stroke, from a to b in screen pixels. Pieces of a stroke are merged with MAX, so
// overlapping them does not harden a soft edge.
const strokeMaterial = new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, side: THREE.DoubleSide,
  blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  uniforms: {
    toClip: { value: new THREE.Matrix4() }, eye: { value: new THREE.Vector3() }, screen: { value: new THREE.Vector2() },
    a: { value: new THREE.Vector2() }, b: { value: new THREE.Vector2() },
    radius: { value: 1 }, soft: { value: 0 }, pixelSize: { value: 0 }, texel: { value: 0 }, seen: { value: null },
  },
  vertexShader: `attribute vec2 cell; varying vec3 vPos; varying vec3 vNormal;
    void main() { vPos = (modelMatrix * vec4(position, 1.0)).xyz; vNormal = mat3(modelMatrix) * normal; gl_Position = vec4(cell * 2.0 - 1.0, 0.0, 1.0); }`,
  fragmentShader: `
    uniform mat4 toClip; uniform vec3 eye; uniform vec2 screen, a, b; uniform float radius, soft, pixelSize, texel; uniform sampler2D seen;
    varying vec3 vPos; varying vec3 vNormal;
    void main() {
      vec4 clip = toClip * vec4(vPos, 1.0);
      if (clip.w <= 0.0) discard;
      vec2 p = (clip.xy / clip.w * 0.5 + 0.5) * screen, along = b - a;
      float d = distance(p, a + along * clamp(dot(p - a, along) / max(dot(along, along), 1e-6), 0.0, 1.0));
      if (d >= radius) discard;
      vec3 toEye = eye - vPos;
      float far = length(toEye), side = sign(dot(vNormal, toEye)), facing = abs(dot(vNormal, toEye)) / far;
      // Neighbouring pixels count too, or outlines would keep an unpainted fringe. Only pixels of the same side do,
      // or paint would go through thin plates.
      float slack = 1.5 * texel + pixelSize * far * 1.5 / max(facing, 0.15);
      bool visible = false;
      for (int i = 0; i < 5; i++) {
        vec2 o = i == 0 ? vec2(0.0) : i == 1 ? vec2(1.0, 0.0) : i == 2 ? vec2(-1.0, 0.0) : i == 3 ? vec2(0.0, 1.0) : vec2(0.0, -1.0);
        vec4 s = texture2D(seen, (p + o) / screen);
        visible = visible || (s.a * side > 0.5 && far - distance(eye, s.xyz) < slack);
      }
      if (!visible) discard;
      gl_FragColor = vec4(clamp((radius - d) / max(radius * soft, 1.0), 0.0, 1.0));
    }`,
});

// The old paint with the new colour, or the model's own colour, over it where the mask says so.
const mixMaterial = new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.NoBlending,
  uniforms: {
    before: { value: NONE }, mask: { value: ALL }, map: { value: ALL }, base: { value: new THREE.Color() },
    paint: { value: new THREE.Color() }, own: { value: false },
  },
  vertexShader: `attribute vec2 cell; attribute vec3 tint; attribute vec2 mapUv; varying vec2 vCell; varying vec3 vTint; varying vec2 vMapUv;
    void main() { vCell = cell; vTint = tint; vMapUv = mapUv; gl_Position = vec4(cell * 2.0 - 1.0, 0.0, 1.0); }`,
  fragmentShader: `
    uniform sampler2D before, mask, map; uniform vec3 base, paint; uniform bool own;
    varying vec2 vCell; varying vec3 vTint; varying vec2 vMapUv;
    void main() {
      vec4 model = texture2D(map, vMapUv) * vec4(base * clamp(vTint, 0.0, 1.0), 1.0);
      gl_FragColor = vec4(mix(texture2D(before, vCell).rgb, own ? model.rgb : paint, texture2D(mask, vCell).r), model.a);
    }`,
});

// With antialiasing, a pixel on an edge would look up the paint just outside its triangle; centroid keeps it inside.
function insideOnly(shader) {
  for (const [stage, chunk] of [['vertexShader', 'uv_pars_vertex'], ['fragmentShader', 'uv_pars_fragment']])
    shader[stage] = shader[stage].replace(`#include <${chunk}>`, THREE.ShaderChunk[chunk].replace('varying vec2 vMapUv', 'centroid varying vec2 vMapUv'));
}

const attribute = (list, size) => new THREE.BufferAttribute(Float32Array.from(list), size);

/** World position and local position of every triangle corner. A rigged model is taken in the pose of its file. */
function soup(mesh, at, count) {
  const local = new Float32Array(count * 3), world = new Float32Array(count * 3), v = new THREE.Vector3();
  for (let i = 0; i < count; i++) {
    mesh.getVertexPosition(at(i), v).toArray(local, i * 3);
    v.applyMatrix4(mesh.matrixWorld).toArray(world, i * 3);
  }
  return { local, world };
}

export function createPainter(renderer, camera) {
  const flatCamera = new THREE.Camera(), size = new THREE.Vector2(), v = new THREE.Vector3(), one = new Float32Array(4);
  const seen = new THREE.WebGLRenderTarget(1, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  let root = null, parts = [], patches = [], texel = 0, stale = true, stroke = null, undo = [];

  function draw(object, eye, target, clear) {
    const auto = renderer.autoClear;
    renderer.autoClear = clear;
    renderer.setRenderTarget(target);
    renderer.render(object, eye);
    renderer.setRenderTarget(null);
    renderer.autoClear = auto;
  }
  const show = patch => { patch.view.material.map = patch.target.texture; };

  /** Puts a new texture on the patch and returns the one it replaces. */
  function mix(patch, { before = patch.target?.texture ?? NONE, mask = ALL, color = null, target = null }) {
    const u = mixMaterial.uniforms, { map, base } = patch.source;
    u.before.value = before; u.mask.value = mask; u.map.value = map ?? ALL; u.base.value = base;
    u.own.value = !color;
    if (color) u.paint.value.set(color);
    patch.sheet.material = mixMaterial;
    const old = patch.target;
    patch.target = target ?? new THREE.WebGLRenderTarget(patch.width, patch.height, { colorSpace: THREE.SRGBColorSpace, depthBuffer: false });
    patch.target.texture.channel = 3;       // read with uv3, from buildPatch
    draw(patch.sheet, flatCamera, patch.target, true);
    show(patch);
    return old;
  }

  function buildPatch(mesh, group, corner, cornerAt, scale) {
    const { cells, width, height } = pack(group, scale), geometry = mesh.geometry, { map } = mesh.material;
    // ---- what is shown: the same triangles, with the texture position of each corner in uv3 ----
    const viewGeometry = new THREE.BufferGeometry(), order = group.flatMap(t => [0, 1, 2].map(k => t.index * 3 + k));
    viewGeometry.setAttribute('position', attribute(order.flatMap(i => [...corner.local.subarray(i * 3, i * 3 + 3)]), 3));
    for (const [name, from] of Object.entries(geometry.attributes)) {
      if (['position', 'skinIndex', 'skinWeight'].includes(name)) continue;
      const out = new Float32Array(order.length * from.itemSize);
      order.forEach((i, n) => { for (let c = 0; c < from.itemSize; c++) out[n * from.itemSize + c] = from.getComponent(cornerAt(i), c); });
      viewGeometry.setAttribute(name, new THREE.BufferAttribute(out, from.itemSize));
    }
    const normal = viewGeometry.attributes.normal;
    if (mesh.isSkinnedMesh && normal) order.forEach((i, n) => {
      // turn the normal with the bones: move its tip along with its foot
      const foot = new THREE.Vector3().fromBufferAttribute(geometry.attributes.position, cornerAt(i));
      v.fromBufferAttribute(normal, n).add(foot);
      mesh.applyBoneTransform(cornerAt(i), v).sub(mesh.applyBoneTransform(cornerAt(i), foot)).normalize();
      normal.setXYZ(n, v.x, v.y, v.z);
    });
    viewGeometry.setAttribute('uv3', attribute(group.flatMap((t, i) => corners(t, cells[i], scale).flatMap(([x, y]) => [x / width, y / height])), 2));

    // ---- what is painted: one rectangle per triangle, filling its cell ----
    const mapUv = map && geometry.attributes[map.channel ? 'uv' + map.channel : 'uv'];
    if (map?.matrixAutoUpdate) map.updateMatrix();
    const uv = new THREE.Vector2(), position = [], cell = [], normals = [], tints = [], uvs = [], index = [];
    group.forEach((t, i) => {
      const { x, y, w, h } = cells[i], first = i * 4;
      const face = [t.x[1] * t.y[2] - t.x[2] * t.y[1], t.x[2] * t.y[0] - t.x[0] * t.y[2], t.x[0] * t.y[1] - t.x[1] * t.y[0]];
      const tint = [0, 1, 2].map(k => mesh.material.vertexColors ? [0, 1, 2].map(c => geometry.attributes.color.getComponent(cornerAt(t.index * 3 + k), c)) : [1, 1, 1]);
      const place = [0, 1, 2].map(k => mapUv ? uv.fromBufferAttribute(mapUv, cornerAt(t.index * 3 + k)).applyMatrix3(map.matrix).toArray() : [0, 0]);
      for (const [px, py] of [[0, 0], [w, 0], [w, h], [0, h]]) {
        const [a, b] = onPlane(scale, px, py), share = weights(t, a, b), blend = (list, c) => share.reduce((sum, s, k) => sum + s * list[k][c], 0);
        for (let c = 0; c < 3; c++) { position.push(t.origin[c] + t.x[c] * a + t.y[c] * b); normals.push(face[c]); tints.push(blend(tint, c)); }
        cell.push((x + px) / width, (y + py) / height);
        uvs.push(blend(place, 0), blend(place, 1));
      }
      index.push(first, first + 1, first + 2, first, first + 2, first + 3);
    });
    const sheetGeometry = new THREE.BufferGeometry().setIndex(index);
    for (const [name, list, items] of [['position', position, 3], ['normal', normals, 3], ['tint', tints, 3], ['cell', cell, 2], ['mapUv', uvs, 2]])
      sheetGeometry.setAttribute(name, attribute(list, items));
    sheetGeometry.computeBoundingSphere();

    const material = mesh.material.clone();
    material.side = THREE.DoubleSide;
    material.vertexColors = false;
    material.color.set(0xffffff);
    material.onBeforeCompile = insideOnly;
    const view = new THREE.Mesh(viewGeometry, material), sheet = new THREE.Mesh(sheetGeometry, mixMaterial);
    sheet.frustumCulled = false;
    sheet.matrixAutoUpdate = false;
    return { view, sheet, width, height, target: null, source: { map, base: mesh.material.color }, sphere: sheetGeometry.boundingSphere };
  }

  function dispose() {
    clearUndo();
    for (const p of patches) {
      for (const value of [p.source.map, ...Object.values(p.view.material)]) if (value?.isTexture) value.dispose();
      p.target.dispose(); p.view.geometry.dispose(); p.sheet.geometry.dispose(); p.view.material.dispose(); p.seen.dispose();
    }
    root?.removeFromParent();
    root = null; parts = []; patches = []; stale = true;
  }

  /** Prepares a model for painting. Its meshes are replaced by paintable copies. Returns the parts. */
  function load(model) {
    model.updateMatrixWorld(true);
    const meshes = [];
    model.traverse(o => { if (o.isMesh) meshes.push(o); });
    const work = meshes.map(mesh => {
      const { index, attributes } = mesh.geometry, cornerAt = index ? i => index.getX(i) : i => i;
      const count = Math.floor((index ?? attributes.position).count / 3) * 3;
      return { mesh, cornerAt, count };
    });
    const triangles = work.reduce((sum, { count }) => sum + count / 3, 0);
    if (!triangles) throw new Error('no triangles');
    if (triangles > MAX_TRIANGLES) throw new Error('too many triangles');
    dispose();
    for (const w of work) { w.corner = soup(w.mesh, w.cornerAt, w.count); w.tris = flatten(w.corner.world); }
    const scale = density(work.flatMap(w => w.tris), BUDGET);
    texel = 1 / scale;
    root = model;
    parts = work.filter(w => w.count).map(({ mesh, cornerAt, corner, tris }, i) => {
      const part = { name: mesh.name || `bagian ${i + 1}`, patches: split(tris, scale, PATCH).map(group => buildPatch(mesh, group, corner, cornerAt, scale)) };
      const seenId = mesh.matrixWorld.determinant() < 0 ? -i - 1 : i + 1;      // three.js swaps front and back of mirrored meshes
      const holder = part.holder = new THREE.Group();
      holder.matrixAutoUpdate = false;
      holder.matrix.copy(mesh.matrix);
      for (const patch of part.patches) {
        Object.assign(patch, { part, seen: seenMaterial(seenId), index: patches.length });
        patches.push(patch);
        holder.add(patch.view);
        mix(patch, {});
      }
      for (const child of [...mesh.children]) holder.add(child);
      mesh.parent.add(holder);
      mesh.removeFromParent();
      return part;
    });
    model.updateMatrixWorld(true);
    for (const part of parts) {
      part.home = part.holder.matrixWorld.clone();
      part.holder.matrixWorldAutoUpdate = false;      // from here on, pose() places it
    }
    return parts;
  }

  /** Moves the parts from where they were loaded: place(part) returns the world matrix of the move, without scaling. */
  function pose(place) {
    for (const part of parts) {
      const move = place(part);
      part.holder.matrixWorld.multiplyMatrices(move, part.home);
      part.holder.matrixWorldNeedsUpdate = true;
      for (const { sheet } of part.patches) { sheet.matrix.copy(move); sheet.matrixWorldNeedsUpdate = true; }
    }
    root.updateMatrixWorld();
    stale = true;
  }

  function look() {
    renderer.getSize(size);
    if (!stale || !root) return;
    seen.setSize(size.x, size.y);
    const shown = patches.map(p => p.view.material);
    for (const p of patches) p.view.material = p.seen;
    draw(root, camera, seen, true);
    patches.forEach((p, i) => { p.view.material = shown[i]; });
    stale = false;
  }

  /** The part under a point of the canvas, or null. */
  function pick(x, y) {
    look();
    if (!root || x < 0 || y < 0 || x >= size.x || y >= size.y) return null;
    renderer.readRenderTargetPixels(seen, Math.floor(x), Math.floor(size.y - 1 - y), 1, 1, one);
    return parts[Math.abs(Math.round(one[3])) - 1] ?? null;
  }

  /** Where the model's surface is under a point of the canvas, or null. */
  const point = (x, y) => pick(x, y) && new THREE.Vector3().fromArray(one);

  // ---- undo: a step keeps the textures that were replaced ----
  function drop(step) { for (const { target } of step) target.dispose(); }
  function clearUndo() { undo.forEach(drop); undo = []; }
  function remember(step) {
    undo.push(step);
    const texels = () => undo.flat().reduce((sum, { patch }) => sum + patch.width * patch.height, 0);
    while (undo.length > UNDO_LIMIT || (undo.length > 1 && texels() > UNDO_TEXELS)) drop(undo.shift());
    return step.map(({ patch }) => patch);
  }
  function putBack(step) {
    for (const { patch, target } of step) { patch.target.dispose(); patch.target = target; show(patch); }
    return step.map(({ patch }) => patch);
  }

  // ---- strokes ----
  /** color null erases back to the model's own colour. only: a part, or null for all parts. */
  function begin({ color, radius, soft, only }) {
    look();
    const u = strokeMaterial.uniforms;
    u.toClip.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    u.eye.value.setFromMatrixPosition(camera.matrixWorld);
    u.screen.value.copy(size);
    u.pixelSize.value = 2 / camera.projectionMatrix.elements[5] / size.y;     // of the view, one unit away
    u.radius.value = radius; u.soft.value = soft; u.texel.value = texel; u.seen.value = seen.texture;
    stroke = { color, radius, only, touched: new Map() };
  }
  function reaches({ sheet, sphere: { center, radius } }, a, b) {
    v.copy(center).applyMatrix4(sheet.matrix).applyMatrix4(camera.matrixWorldInverse);
    const depth = -v.z, unit = 1 / strokeMaterial.uniforms.pixelSize.value;
    if (depth <= radius) return depth > -radius;
    const [,,,,,,,, right, up] = camera.projectionMatrix.elements;      // the view need not be centred on the canvas
    const x = size.x / 2 * (1 - right) + v.x / depth * unit, y = size.y / 2 * (1 - up) + v.y / depth * unit;
    const across = radius * unit * (1 + Math.hypot(v.x, v.y) / depth) / (depth - radius);
    const dx = b.x - a.x, dy = b.y - a.y, t = Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / Math.max(dx * dx + dy * dy, 1e-6)));
    return Math.hypot(x - a.x - dx * t, y - a.y - dy * t) < across + stroke.radius;
  }
  /** points: [{x, y}, ...] on the canvas; the first one is where the previous call ended. */
  function line(points) {
    const u = strokeMaterial.uniforms, changed = new Set();
    for (let i = Math.min(1, points.length - 1); i < points.length; i++) {
      const [a, b] = [points[Math.max(0, i - 1)], points[i]].map(p => ({ x: p.x, y: size.y - p.y }));
      u.a.value.copy(a); u.b.value.copy(b);
      for (const patch of patches) {
        if ((stroke.only && patch.part !== stroke.only) || !reaches(patch, a, b)) continue;
        let touch = stroke.touched.get(patch);
        if (!touch) stroke.touched.set(patch, touch = {
          before: patch.target, target: null,
          mask: new THREE.WebGLRenderTarget(patch.width, patch.height, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false }),
          fresh: true,
        });
        patch.sheet.material = strokeMaterial;
        draw(patch.sheet, flatCamera, touch.mask, touch.fresh);
        touch.fresh = false;
        changed.add(patch);
      }
    }
    for (const patch of changed) {
      const touch = stroke.touched.get(patch);
      mix(patch, { before: touch.before.texture, mask: touch.mask.texture, color: stroke.color, target: touch.target });
      touch.target = patch.target;
    }
  }
  function finish() {
    const step = [...stroke.touched].map(([patch, { before, mask }]) => { mask.dispose(); return { patch, target: before }; });
    stroke = null;
    return step;
  }

  return {
    load, pose, pick, point, begin, line,
    /** These return the patches that changed. */
    end: () => remember(finish()),
    cancel: () => putBack(finish()),
    fill: (some, color) => remember(some.flatMap(part => part.patches).map(patch => ({ patch, target: mix(patch, { color }) }))),
    undo: () => undo.length ? putBack(undo.pop()) : [],
    canUndo: () => undo.length > 0,
    /** The camera or the canvas changed. */
    moved: () => { stale = true; },
    read({ target, width, height }) {
      const gl = renderer.getContext(), pixels = renderer.readRenderTargetPixelsAsync(target, 0, 0, width, height, new Uint8Array(width * height * 4));
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);      // three.js leaves it bound while it waits, and pick() would read nothing
      return pixels;
    },
    write(patch, pixels) {
      const texture = new THREE.DataTexture(pixels, patch.width, patch.height);
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.needsUpdate = true;
      mix(patch, { before: texture, mask: NONE }).dispose();
      texture.dispose();
    },
  };
}
