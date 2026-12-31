// node poses.test.mjs: every part of a built-in model must hang on exactly one joint, and poses may only name real joints.
import assert from 'node:assert';
import { existsSync, readFileSync } from 'node:fs';
import { POSES, RIGS } from './poses.mjs';

const FILES = { badak: ['badak_robot.glb', 'badak_sayap.glb', 'badak_ksatria.glb'], burungHantu: ['owl_robot.glb'], wing: ['blender/wing_zero_ew_sdex.glb'] };

assert.deepEqual(Object.keys(FILES), Object.keys(RIGS));
for (const [id, { bones, poses }] of Object.entries(RIGS)) {
  const names = Object.keys(bones);
  names.forEach((name, i) => assert(!bones[name].parent || names.indexOf(bones[name].parent) < i, `${id}: ${name} comes before its parent`));
  for (const [pose, turns] of Object.entries(poses)) {
    assert(POSES[pose], `${id}: unknown pose ${pose}`);
    for (const bone of Object.keys(turns)) assert(bone === 'lift' || bones[bone], `${id}: ${pose} turns the unknown joint ${bone}`);
  }
  for (const file of FILES[id]) {
    if (!existsSync(new URL(file, import.meta.url))) { console.log(`skipped, not here: ${file}`); continue; }      // the owner's own models are not in the repository
    const glb = readFileSync(new URL(file, import.meta.url)), { nodes } = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)));
    for (const { name } of nodes.filter(n => n.mesh !== undefined)) {
      const seen = name.replace(/[[\].:/]/g, '').replaceAll('_', ' ');      // as GLTFLoader and the page change it
      const on = names.filter(bone => bones[bone].parts.test(seen));
      assert.equal(on.length, 1, `${file}: "${name}" hangs on ${on.join(' and ') || 'no joint'}`);
    }
  }
}
console.log('ok');
