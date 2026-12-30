"""Open the recolorable OBJ in Blender, refine shading/edges, and export assets.

Run inside Blender's Python Console (Shift+F4):
exec(compile(open(r'/Users/rizky/Documents/ChatGPT/Web_Gundam_Coloring/blender_refine_scene.py').read(), 'blender_refine_scene.py', 'exec'))
"""
import bpy
import math
from mathutils import Vector
from pathlib import Path

ROOT = Path('/Users/rizky/Documents/ChatGPT/Web_Gundam_Coloring')
OBJ_PATH = ROOT / 'wing_zero_sd.obj'
GLB_PATH = ROOT / 'wing_zero_sd.glb'
BLEND_PATH = ROOT / 'wing_zero_sd.blend'
PREVIEW_PATH = ROOT / 'wing_zero_blender_preview.png'

# Start a clean, named authoring scene.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for collection in list(bpy.data.collections):
    if collection.name != 'Collection':
        bpy.data.collections.remove(collection)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.render.resolution_x = 1200
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
scene.world.color = (0.055, 0.07, 0.10)

# Import the named OBJ objects as editable Blender meshes and preserve their
# separate identities for web coloring.
bpy.ops.wm.obj_import(filepath=str(OBJ_PATH), forward_axis='NEGATIVE_Y', up_axis='Z')
model_collection = bpy.data.collections.new('Wing Zero — Recolorable Parts')
scene.collection.children.link(model_collection)
for obj in list(scene.objects):
    if obj.type == 'MESH':
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        model_collection.objects.link(obj)
        obj['recolorable'] = True
        obj['source'] = 'SDEX Wing Gundam Zero EW reference sculpt'
        obj.data.name = obj.name + ' mesh'
        lower = obj.name.lower()
        # Slight edge highlights make hard armor catch light like molded kit parts.
        if any(tag in lower for tag in ('feather', 'cover', 'layer', 'v_fin', 'crest')):
            width = 0.009
        else:
            dims = [max(float(d), 1e-4) for d in obj.dimensions]
            width = min(0.028, min(dims) * 0.10)
        if width > 0.001:
            bevel = obj.modifiers.new('Molded edge highlights', 'BEVEL')
            bevel.width = width
            bevel.segments = 2
            bevel.limit_method = 'ANGLE'
            bevel.angle_limit = math.radians(28)
            bevel.harden_normals = True
        if not any(tag in lower for tag in ('feather', 'cover', 'layer', 'v_fin')):
            normal = obj.modifiers.new('Weighted armor normals', 'WEIGHTED_NORMAL')
            normal.keep_sharp = True
            normal.weight = 35
        if any(tag in lower for tag in ('hinge_cap', 'shoulder_joint', 'shoulder_round', 'hand_', 'wrist_', 'elbow_', 'ear_piece', 'helmet')):
            for polygon in obj.data.polygons:
                polygon.use_smooth = True

# Tweak material roughness for painted plastic. MTL material names remain
# attached to the separate meshes so the web editor can recolor each part.
for material in bpy.data.materials:
    if material.name in {'armor_white','armor_blue','armor_red','accent_yellow','weapon_gray'}:
        material.diffuse_color = (*material.diffuse_color[:3], 1.0)
    if material.use_nodes:
        principled = material.node_tree.nodes.get('Principled BSDF')
        if principled:
            principled.inputs['Roughness'].default_value = 0.34
            principled.inputs['Metallic'].default_value = 0.04

# A simple studio setup for opening the .blend and rendering a useful preview.
studio = bpy.data.collections.new('Studio — render only')
scene.collection.children.link(studio)
ground_mat = bpy.data.materials.new('Studio slate')
ground_mat.diffuse_color = (0.035, 0.055, 0.085, 1)
ground_mat.use_nodes = True
ground_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.035,0.055,0.085,1)
ground_mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .82
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.035))
ground = bpy.context.object
ground.name = 'Studio floor'
ground.data.materials.append(ground_mat)
for collection in list(ground.users_collection): collection.objects.unlink(ground)
studio.objects.link(ground)

def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z','Y').to_euler()

bpy.ops.object.camera_add(location=(5.1,10.7,5.4))
camera = bpy.context.object
camera.name = 'Studio camera'
camera.data.lens = 54
point_at(camera,(0,0,2.0))
scene.camera = camera
for collection in list(camera.users_collection): collection.objects.unlink(camera)
studio.objects.link(camera)

def area_light(name, location, energy, color, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy; data.color = color; data.shape = 'DISK'; data.size = size
    obj = bpy.data.objects.new(name,data); studio.objects.link(obj); obj.location=location
    point_at(obj,(0,0,2.0)); return obj

area_light('Key softbox',(-4,-5,8),950,(.78,.87,1.0),5)
area_light('Front fill',(4,-4,5),700,(1.0,.84,.65),4)
area_light('Wing rim',(1,4,6),1250,(.40,.63,1.0),3)
scene.render.filepath = str(PREVIEW_PATH)

# Save an editable Blender scene with camera, studio lights, named mesh parts,
# and export a web-ready GLB containing only the recolorable model.
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
for obj in model_collection.objects: obj.select_set(True)
bpy.context.view_layer.objects.active = next(iter(model_collection.objects))
bpy.ops.export_scene.gltf(filepath=str(GLB_PATH), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_materials='EXPORT')
print(f'Blender asset scene saved: {BLEND_PATH}')
print(f'Web model exported: {GLB_PATH}; selectable parts: {len(model_collection.objects)}')
print(f'Render preview saved: {PREVIEW_PATH}')
