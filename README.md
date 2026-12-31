# Kit Color Lab

Two browser tools for trying out paint schemes: one paints on photos of your own kit, the other paints on a 3D model.

## Run

From this folder, start a local static server:

```sh
python3 -m http.server 8765
```

Then open <http://127.0.0.1:8765/>. The 3D page imports Three.js from jsDelivr, so the browser needs an internet connection.

To put both pages on the VPS (<https://kit-recolor.gemps.my.id>, without the Wing Zero model), run `deploy/deploy.sh`; see `deploy/README.md`.

## Paint your own kit photo

`paint.html` recolors photos of your own kit: front, side and back views, a brush, a pen for panel lines, matte and glossy finishes (brushed on, or on all paint at once), undo, and PNG export. `-` and `+` change the tool size, Cmd/Ctrl + scroll zooms at the cursor, hold Space and drag to pan, hold Shift for a straight pen line. Photos and paint stay in the browser (IndexedDB) and are never uploaded. The color math is in `recolor.js`; check it with `node recolor.test.js`.

## Look

`style.css` is shared by both pages and draws a hangar console: graphite plates with cut-off corners, keys that go down when pressed, and the palette as a model-kit runner. The console itself is neutral gray; its only light (`--lit`) is a brighter version of the chosen paint (`--c`, set by `refresh()` in each page), while the bar above the color name shows the paint exactly. On the 3D page the plates float over the scene and `centre()` moves the middle of the picture into the space they leave free. Browsers without `corner-shape` get rounded corners. `robot-plain.webp` and `robot-painted.webp`, shown before a photo is chosen, are pictures of the "Badak ksatria" model. `logo.svg` is the tab icon and, through its `k` group, the mark in the header, where the painted plate takes the chosen paint; `logo.png` is the same mark for browsers and home screens that need a picture. Lettering is DIN, which ships with macOS, iOS and Windows; other systems fall back to a narrow sans.

## Paint a 3D model

`index.html` paints on a model with a round brush. Drag on the model to paint and beside it (or with Space held) to turn it, scroll or pinch to zoom in on what is under the cursor or between the fingers.

- The brush colors what the ring covers on screen and nothing behind it, on every part or only on the part where the stroke starts.
- "Isi bagian" fills a whole part; so does clicking its name in the list. "Hapus" brings back the model's own color.
- 20 undo steps. Paint is saved in the browser (IndexedDB) per model file, so opening the same GLB again brings its paint back.
- "Buka file GLB" opens a model of your own: textures, vertex colors and rigged models (in the pose of the file) work, Draco and Meshopt compression do not. The limit is 250,000 triangles.

How it works: models rarely have UVs that can be painted on, so `atlas.mjs` gives every triangle its own patch in a texture (check it with `node atlas.test.mjs`), and `paint3d.mjs` paints those textures on the GPU.

"Pose" puts the model in another pose (shooting, hovering, landing) and "Latar" changes the surroundings (studio, hangar, above the clouds, moon). Both only change what is on screen, not the GLB, so paint stays where it is. `poses.mjs` says which part hangs on which joint and how far each pose turns it; check it with `node poses.test.mjs`. Models from your own GLB file have no joints and therefore no poses. `scenes.mjs` draws the surroundings in code; they do not light the model, so colors look the same in each of them.

The rhino robots and the owl robot in the menu are the owner's own designs. Their files (`badak_robot.glb`, `badak_ksatria.glb`, `owl_robot.glb`) are not in this repository, so in a fresh copy those entries say that the model could not be loaded; "Wing Zero EW" and "Buka file GLB" work. The Wing Gundam Zero EW (`blender/wing_zero_ew_sdex.glb`) is a visual rebuild from the owner's kit photos and the product gallery, not an engineering-accurate scan of the Bandai kit.

## Blender assets

The Wing Zero model is rebuilt as native Blender objects with per-part bevels and material slots, then exported to GLB for the web viewer:

- `wing_zero_sd.blend` — editable Blender scene with named model objects, studio lights, and camera.
- `wing_zero_sd.glb` — first version of the model, no longer used by the page; it still opens with "Buka file GLB".
- `wing_zero_blender_preview.png` — Blender render preview.
- `blender_model_rebuild.py` — Blender Python script that creates the new geometry, scene, render, and exports.
- `blender_refine_scene.py` — earlier Blender refinement pass retained for reference.
