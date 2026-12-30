# Gundam Color Lab prototype

Local browser demo for recoloring a Blender-built SDEX Wing Gundam Zero EW model. The current rebuild exposes 149 independently selectable mesh parts.

## Run

From this folder, start a local static server:

```sh
python3 -m http.server 8765
```

Then open <http://127.0.0.1:8765/>. The viewer imports Three.js from jsDelivr, so the browser needs an internet connection. Keep `index.html`, `style.css` and `wing_zero_sd.glb` together.

To put the paint tool on the VPS (<https://kit-recolor.gemps.my.id>, without the 3D viewer), run `deploy/deploy.sh`; see `deploy/README.md`.

## Paint your own kit photo

`paint.html` recolors photos of your own kit: front, side and back views, a brush, a pen for panel lines, matte and glossy finishes (brushed on, or on all paint at once), undo, and PNG export. `-` and `+` change the tool size, Cmd/Ctrl + scroll zooms at the cursor, hold Space and drag to pan, hold Shift for a straight pen line. Photos and paint stay in the browser (IndexedDB) and are never uploaded. The color math is in `recolor.js`; check it with `node recolor.test.js`.

## Look

`style.css` is shared by both pages. The interface is neutral gray so the paint is the only color on screen, and the palette is drawn as a model-kit runner. Lettering is DIN, which ships with macOS, iOS and Windows; other systems fall back to a narrow sans.

## Interactions

- Drag to orbit and scroll to zoom.
- Click a model part or choose it from the part list.
- Apply a palette swatch or choose a custom color.
- Reset colors or return the camera to its starting view.

The model uses individually selectable armor, weapon, head, and wing meshes. It is a visual rebuild from the owner's kit photos and the product gallery, not an engineering-accurate scan of the Bandai kit.

## Blender assets

The model is rebuilt as native Blender objects with per-part bevels and material slots, then exported to GLB for the web viewer:

- `wing_zero_sd.blend` — editable Blender scene with named model objects, studio lights, and camera.
- `wing_zero_sd.glb` — web viewer model; each mesh remains independently recolorable.
- `wing_zero_blender_preview.png` — Blender render preview.
- `blender_model_rebuild.py` — Blender Python script that creates the new geometry, scene, render, and exports.
- `blender_refine_scene.py` — earlier Blender refinement pass retained for reference.
