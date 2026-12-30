"""
SDEX Wing Gundam Zero EW — procedural Blender model (stylized fan build).

Modelled after the owner's built (unpainted) kit photos plus Bandai SDEX #004
product shots. Pose: wings spread, Twin Buster Rifle in the right hand.

Run headless (builds, renders previews, saves .blend + .glb):
    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
        -P wing_zero_ew_sdex.py -- <output_dir> [view names...]

Or open Blender > Scripting tab > open this file > Run Script
(builds the model in the current scene only, no render/save).

Units: 1 Blender unit ~ 1 cm. Model faces -Y. Model's left = +X (".L").
Every part is a separate object parented to pivot empties, so you can pose
it by rotating: Head, Torso, Hips, Shoulder.L/R, Elbow.L/R, Leg.L/R,
WingArm.L/R, Wing_Main.L/R, TwinBusterRifle.
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HEADLESS = bpy.app.background
OUT = os.path.abspath(argv[0]) if argv else os.path.dirname(os.path.abspath(__file__))

SIDES = ((1, "L"), (-1, "R"))

# Pose (degrees, XYZ euler) applied to pivots after the rest build.
POSE = {
    "Shoulder.R": (-18, 20, 0),
    "Elbow.R": (-38, 0, 0),
    "Shoulder.L": (-6, -16, 0),
    "Elbow.L": (-42, 0, 0),
    "Head": (3, 0, 0),
}
# Wing spread: rotation of each main wing about the front axis (0 = folded down).
WING_SPREAD = 0
WING_SWEEP = 18
WING_FOLD = 15  # outward lean of the folded wing's long axis
WING_SCALE = 0.85
# Twin Buster Rifle aim: horizontal heading + muzzle height above the base.
RIFLE_HEADING = (-0.55, -0.85)
RIFLE_MUZZLE_Z = 0.5
RIFLE_SCALE = 0.85


# --------------------------------------------------------------------------
# scene reset
# --------------------------------------------------------------------------
def reset_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                 bpy.data.cameras, bpy.data.worlds):
        for d in list(coll):
            coll.remove(d)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


reset_scene()
SCENE = bpy.context.scene
COL = bpy.data.collections.new("WingZeroEW_SDEX")
SCENE.collection.children.link(COL)


# --------------------------------------------------------------------------
# materials (linear RGB, picked from the unpainted kit photos)
# --------------------------------------------------------------------------
def make_mat(name, rgb, rough=0.5, metal=0.0, emit=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1.0)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if "Coat Weight" in p.inputs:
        p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*rgb, 1.0)
        p.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, 1.0)
    return m


class M:
    white = make_mat("WZ_White", (0.78, 0.8, 0.83))
    light = make_mat("WZ_LightGray", (0.6, 0.62, 0.65))
    wing = make_mat("WZ_WingWhite", (0.7, 0.72, 0.75))
    blue = make_mat("WZ_Blue", (0.012, 0.04, 0.36), rough=0.42, coat=0.1)
    navy = make_mat("WZ_Navy", (0.008, 0.012, 0.07), rough=0.45)
    red = make_mat("WZ_Red", (0.72, 0.016, 0.02), rough=0.42, coat=0.1)
    yellow = make_mat("WZ_Yellow", (0.92, 0.5, 0.006), rough=0.42, coat=0.1)
    gray = make_mat("WZ_Gray", (0.15, 0.155, 0.17))
    dark = make_mat("WZ_Dark", (0.02, 0.02, 0.025))
    eye = make_mat("WZ_Eye", (0.012, 0.42, 0.05), rough=0.15, emit=1.0)
    base = make_mat("Display_Base", (0.03, 0.03, 0.035), rough=0.3)
    base_top = make_mat("Display_BaseTop", (0.1, 0.11, 0.12), rough=0.45)


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------
def attach(ob, parent, local=False):
    if parent is None:
        return
    ob.parent = parent
    if not local:
        bpy.context.view_layer.update()
        ob.matrix_parent_inverse = parent.matrix_world.inverted()


def place(ob, loc, rot, parent, local):
    ob.location = loc
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    attach(ob, parent, local)


def mesh_obj(name, verts, faces, mat, bevel, seg, harden=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = seg
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(30)
        mod.harden_normals = harden
        mod.use_clamp_overlap = True
    return ob


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, local=False, size=0.4):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = size
    COL.objects.link(e)
    place(e, loc, rot, parent, local)
    return e


def tbox(name, size, mat, loc, top=None, top_off=(0, 0), rot=(0, 0, 0),
         bevel=0.06, seg=3, parent=None, local=False):
    """Box (w, d, h) centred on loc; `top` gives a tapered top (w, d)."""
    w, d, h = size
    tw, td = top if top else (w, d)
    ox, oy = top_off
    v = [(-w / 2, -d / 2, -h / 2), (w / 2, -d / 2, -h / 2),
         (w / 2, d / 2, -h / 2), (-w / 2, d / 2, -h / 2),
         (-tw / 2 + ox, -td / 2 + oy, h / 2), (tw / 2 + ox, -td / 2 + oy, h / 2),
         (tw / 2 + ox, td / 2 + oy, h / 2), (-tw / 2 + ox, td / 2 + oy, h / 2)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, mat, bevel, seg)
    place(ob, loc, rot, parent, local)
    return ob


def loft(name, sections, mat, loc=(0, 0, 0), chamfer=0.22, bevel=0.06, seg=3,
         rot=(0, 0, 0), parent=None, local=False):
    """Stack of chamfered rectangles, bottom→top: (z, w, d, y_off[, x_off])."""
    verts = []
    for sec in sections:
        z, w, d, yo = sec[:4]
        xo = sec[4] if len(sec) > 4 else 0.0
        c = chamfer * min(w, d)
        hw, hd = w / 2, d / 2
        ring = [(hw - c, -hd), (hw, -hd + c), (hw, hd - c), (hw - c, hd),
                (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd)]
        verts += [(x + xo, y + yo, z) for x, y in ring]
    n, m = 8, len(sections)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
             for i in range(m - 1) for j in range(n)]
    faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
    ob = mesh_obj(name, verts, faces, mat, bevel, seg)
    place(ob, loc, rot, parent, local)
    return ob


def cyl(name, r, depth, mat, loc, rot=(0, 0, 0), r2=None, n=24,
        bevel=0.03, seg=2, parent=None, local=False):
    """Cylinder/cone along local Z. r = bottom radius, r2 = top radius."""
    r2 = r if r2 is None else r2
    v = []
    for rad, z in ((r, -depth / 2), (r2, depth / 2)):
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((rad * math.cos(a), rad * math.sin(a), z))
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh_obj(name, v, f, mat, bevel, seg)
    place(ob, loc, rot, parent, local)
    return ob


def poly(name, pts, thick, mat, loc=(0, 0, 0), rot=(0, 0, 0),
         bevel=0.03, seg=2, parent=None, local=False):
    """2D outline in the XZ plane, extruded `thick` along Y."""
    n = len(pts)
    v = [(x, -thick / 2, z) for x, z in pts] + [(x, thick / 2, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh_obj(name, v, f, mat, bevel, seg)
    place(ob, loc, rot, parent, local)
    return ob


def sphere(name, r, mat, loc, parent=None, local=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    place(ob, loc, (0, 0, 0), parent, local)
    return ob


def bar(name, a, b, w, d, mat, bevel=0.06, parent=None):
    """Box spanning world points a→b (rest pose)."""
    a, b = Vector(a), Vector(b)
    v = b - a
    ob = tbox(name, (w, d, v.length), mat, tuple((a + b) / 2), bevel=bevel)
    ob.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    attach(ob, parent)
    return ob


def mirror_x(pts, s):
    return [(s * x, z) for x, z in pts]


def rot2d(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def blade(L, h):
    """Flat spike pointing +X from (0, 0), height h at the root."""
    return [(0.0, -h / 2), (L * 0.72, -h * 0.32), (L, 0.04), (L * 0.68, h / 2), (0.0, h / 2)]


# --------------------------------------------------------------------------
# pivots
# --------------------------------------------------------------------------
ROOT = empty("WingZeroEW_Root", (0, 0, 0), size=1.0)
HIPS = empty("Hips", (0, 0, 3.55), parent=ROOT)
TORSO = empty("Torso", (0, 0, 3.9), parent=HIPS)
HEAD = empty("Head", (0, 0, 5.35), parent=TORSO)
BACKPACK = empty("Backpack", (0, 0.75, 4.7), parent=TORSO)


# --------------------------------------------------------------------------
# display base (hexagon)
# --------------------------------------------------------------------------
cyl("DisplayBase", 4.6, 0.3, M.base, (0, -0.6, -0.27), n=6, bevel=0.06)
cyl("DisplayBaseTop", 4.25, 0.12, M.base_top, (0, -0.6, -0.06), n=6, bevel=0.03)


# --------------------------------------------------------------------------
# legs: slim white legs, big boots (white cuff + instep, red sides and toe)
# --------------------------------------------------------------------------
for s, side in SIDES:
    leg = empty(f"Leg.{side}", (s * 0.62, 0, 3.35), parent=HIPS)
    kw = dict(parent=leg)
    sphere(f"HipJoint.{side}", 0.3, M.gray, (s * 0.55, 0, 3.35), **kw)
    loft(f"Thigh.{side}", [(2.45, 0.76, 0.8, 0.02), (2.95, 0.86, 0.9, 0.0),
                           (3.4, 0.8, 0.84, 0.0)],
         M.white, loc=(s * 0.64, 0, 0), chamfer=0.28, bevel=0.06, **kw)
    tbox(f"ThighLine.{side}", (0.05, 0.05, 0.45), M.light, (s * 0.52, -0.45, 2.95),
         bevel=0.0, **kw)
    tbox(f"KneeJoint.{side}", (0.64, 0.62, 0.3), M.gray, (s * 0.67, 0.05, 2.32), bevel=0.05, **kw)
    tbox(f"KneeArmor.{side}", (0.7, 0.3, 0.62), M.white, (s * 0.67, -0.43, 2.32),
         top=(0.56, 0.26), rot=(-8, 0, 0), bevel=0.07, **kw)
    loft(f"LowerLeg.{side}", [(0.8, 0.84, 0.94, 0.05), (1.55, 0.88, 0.96, 0.03),
                              (2.25, 0.78, 0.86, 0.0)],
         M.white, loc=(s * 0.68, 0, 0), chamfer=0.26, bevel=0.06, **kw)
    tbox(f"ShinLine.{side}", (0.05, 0.05, 0.5), M.light, (s * 0.8, -0.5, 1.7),
         rot=(-4, 0, 0), bevel=0.0, **kw)
    tbox(f"ShinPanel.{side}", (0.4, 0.06, 0.3), M.light, (s * 0.6, -0.5, 1.3), bevel=0.01, **kw)
    # boot: red shell lofted heel→toe (local Z forward, local Y up after the X turn)
    x = s * 0.72
    loft(f"Boot.{side}", [(-0.85, 1.16, 0.62, 0.31), (0.0, 1.3, 0.8, 0.4),
                          (0.85, 1.22, 0.6, 0.3), (1.65, 0.82, 0.32, 0.16)],
         M.red, loc=(x, -0.25, 0), rot=(90, 0, 0), chamfer=0.25, bevel=0.07, **kw)
    loft(f"BootCuff.{side}", [(0.55, 1.22, 1.32, 0.05), (1.08, 1.28, 1.38, 0.08)],
         M.white, loc=(x, 0, 0), chamfer=0.3, bevel=0.06, **kw)
    tbox(f"BootCuffHole.{side}", (0.86, 0.96, 0.04), M.dark, (x, 0.08, 1.09), bevel=0.0, **kw)
    tbox(f"BootInstep.{side}", (1.08, 1.45, 0.3), M.white, (x, -1.0, 0.7),
         top=(0.86, 1.2), rot=(-20, 0, 0), bevel=0.07, **kw)
    tbox(f"BootRidge.{side}", (0.3, 1.2, 0.14), M.white, (x, -1.0, 0.88),
         rot=(-20, 0, 0), bevel=0.04, **kw)
    tbox(f"Sole.{side}", (1.2, 2.55, 0.08), M.gray, (x, -0.55, 0.04), bevel=0.03, **kw)


# --------------------------------------------------------------------------
# waist / skirts
# --------------------------------------------------------------------------
H_ = dict(parent=HIPS)
loft("WaistCore", [(3.3, 1.2, 0.95, 0.05), (3.95, 1.45, 1.05, 0.05)], M.navy, bevel=0.05, **H_)
tbox("CrotchFlap", (0.46, 0.18, 0.8), M.blue, (0, -0.6, 3.45), top=(0.56, 0.18),
     rot=(-6, 0, 0), bevel=0.04, **H_)
tbox("CrotchFlapInner", (0.3, 0.05, 0.08), M.navy, (0, -0.71, 3.2), bevel=0.01, **H_)
tbox("RearSkirt", (1.5, 0.2, 0.8), M.navy, (0, 0.62, 3.45), top=(1.6, 0.2),
     rot=(14, 0, 0), bevel=0.05, **H_)
for s, side in SIDES:
    skirt = [(0.3, 0.0), (1.15, 0.0), (1.32, -0.38), (1.08, -0.92), (0.32, -0.78)]
    poly(f"FrontSkirt.{side}", mirror_x(skirt, s), 0.2, M.blue, (0, -0.62, 3.92),
         rot=(-18, 0, -s * 6), bevel=0.05, **H_)
    tbox(f"FrontSkirtLine.{side}", (0.45, 0.05, 0.05), M.navy, (s * 0.75, -0.82, 3.45),
         rot=(-18, 0, -s * 14), bevel=0.0, **H_)
    tbox(f"FrontSkirtLineV.{side}", (0.05, 0.05, 0.4), M.navy, (s * 0.95, -0.76, 3.68),
         rot=(-18, 0, 0), bevel=0.0, **H_)
    side_skirt = [(1.0, 0.0), (1.36, 0.02), (1.85, -0.95), (1.18, -0.55)]
    poly(f"SideSkirt.{side}", mirror_x(side_skirt, s), 0.8, M.blue, (0, 0.05, 3.9),
         bevel=0.06, **H_)


# --------------------------------------------------------------------------
# torso: faceted blue chest narrower than the head, round sensor, upper blocks
# --------------------------------------------------------------------------
T_ = dict(parent=TORSO)
tbox("Abdomen", (1.0, 0.8, 0.4), M.navy, (0, 0.05, 4.05), bevel=0.05, **T_)
loft("Chest", [(4.12, 1.4, 1.05, 0.06), (4.7, 2.0, 1.32, 0.0), (5.25, 2.1, 1.28, 0.05)],
     M.blue, chamfer=0.24, bevel=0.07, **T_)
cyl("ChestSensorFrame", 0.42, 0.12, M.blue, (0, -0.64, 4.82), rot=(90, 0, 30), n=6,
    bevel=0.04, **T_)
sphere("ChestSensor", 0.25, M.blue, (0, -0.66, 4.82), **T_)
poly("ChestLowerV", [(-0.55, 0.0), (0.55, 0.0), (0.0, -0.42)], 0.1, M.navy,
     (0, -0.6, 4.45), bevel=0.01, **T_)
for s, side in SIDES:
    tbox(f"ChestBlock.{side}", (0.62, 0.95, 0.52), M.blue, (s * 0.7, -0.18, 5.25),
         top=(0.56, 0.85), bevel=0.07, **T_)
    tbox(f"ChestBlockSlot.{side}", (0.22, 0.06, 0.18), M.navy, (s * 0.7, -0.67, 5.28),
         bevel=0.0, **T_)
    tbox(f"ChestSideVent.{side}", (0.06, 0.5, 0.3), M.navy, (s * 1.05, -0.05, 4.7),
         bevel=0.0, **T_)
cyl("Neck", 0.3, 0.5, M.gray, (0, 0.1, 5.4), **T_)


# --------------------------------------------------------------------------
# arms: round white shoulders with swept spikes, blue forearms, white fists
# --------------------------------------------------------------------------
for s, side in SIDES:
    sh = empty(f"Shoulder.{side}", (s * 1.25, 0, 5.0), parent=TORSO)
    kw = dict(parent=sh)
    sphere(f"ShoulderJoint.{side}", 0.28, M.gray, (s * 1.2, 0, 4.95), **kw)
    loft(f"ShoulderArmor.{side}", [(4.6, 0.9, 1.0, 0.0, s * 1.62),
                                   (5.05, 1.12, 1.16, 0.0, s * 1.66),
                                   (5.45, 0.88, 0.98, 0.0, s * 1.62)],
         M.white, chamfer=0.36, bevel=0.1, seg=3, **kw)
    cyl(f"ShoulderHatch.{side}", 0.32, 0.08, M.white, (s * 1.66, -0.6, 5.05),
        rot=(90, 0, 0), bevel=0.025, **kw)
    tbox(f"ShoulderHatchLine.{side}", (0.42, 0.03, 0.04), M.light, (s * 1.66, -0.65, 5.05),
         rot=(0, s * 30, 0), bevel=0.0, **kw)
    for i, (L, h, dz, tilt) in enumerate(((1.6, 0.34, 0.26, 10), (1.3, 0.3, 0.0, 0),
                                          (1.0, 0.26, -0.24, -10))):
        pts = [rot2d(q, math.radians(tilt)) for q in blade(L, h)]
        poly(f"ShoulderSpike{i}.{side}", mirror_x(pts, s), 0.12, M.white,
             (s * 1.95, 0.25 + i * 0.04, 5.05 + dz), rot=(0, 0, s * 40), bevel=0.03, **kw)
    cyl(f"UpperArm.{side}", 0.22, 0.6, M.light, (s * 1.55, 0, 4.45), **kw)

    el = empty(f"Elbow.{side}", (s * 1.55, 0, 4.15), parent=sh)
    kw = dict(parent=el)
    sphere(f"ElbowJoint.{side}", 0.24, M.gray, (s * 1.55, 0, 4.15), **kw)
    loft(f"Forearm.{side}", [(3.25, 0.82, 0.9, 0.0, s * 1.58), (3.75, 0.86, 0.92, 0.0, s * 1.6),
                             (4.12, 0.66, 0.74, 0.0, s * 1.58)],
         M.blue, chamfer=0.25, bevel=0.06, **kw)
    fin = [(0.0, 0.0), (0.0, 0.32), (0.6, 0.62), (0.32, 0.08)]
    poly(f"ForearmFin.{side}", mirror_x(fin, s), 0.42, M.blue, (s * 1.98, 0.08, 3.62),
         bevel=0.04, **kw)
    tbox(f"ForearmLine.{side}", (0.05, 0.05, 0.45), M.navy, (s * 1.5, -0.47, 3.6),
         bevel=0.0, **kw)
    tbox(f"Fist.{side}", (0.56, 0.62, 0.55), M.white, (s * 1.6, -0.02, 2.95), bevel=0.12, **kw)
    tbox(f"FistLine.{side}", (0.5, 0.05, 0.04), M.light, (s * 1.6, -0.34, 2.9), bevel=0.0, **kw)


# --------------------------------------------------------------------------
# head: wide white helmet, yellow fin block, 4-blade V-fin, red chin
# --------------------------------------------------------------------------
Hd = dict(parent=HEAD)
loft("HelmetDome", [(6.35, 2.2, 2.1, 0.12), (6.95, 2.35, 2.25, 0.12),
                    (7.4, 2.15, 2.1, 0.15), (7.72, 1.5, 1.6, 0.2)],
     M.white, chamfer=0.35, bevel=0.14, seg=4, **Hd)
loft("HelmetBack", [(5.5, 1.8, 1.4, 0.45), (6.4, 2.15, 1.75, 0.4)], M.white,
     chamfer=0.28, bevel=0.1, **Hd)
tbox("Face", (1.25, 0.6, 0.9), M.dark, (0, -0.62, 6.05), bevel=0.03, **Hd)
tbox("FacePlate", (0.7, 0.2, 0.6), M.white, (0, -0.96, 5.88), top=(1.2, 0.2), bevel=0.04, **Hd)
for s, side in SIDES:
    tbox(f"MouthLine.{side}", (0.04, 0.04, 0.26), M.light, (s * 0.09, -1.07, 5.95),
         rot=(0, -s * 40, 0), bevel=0.0, **Hd)
poly("Chin", [(-0.17, 0.0), (0.17, 0.0), (0.12, -0.3), (0.0, -0.4), (-0.12, -0.3)], 0.3,
     M.red, (0, -1.0, 5.7), rot=(15, 0, 0), bevel=0.04, **Hd)
tbox("FinBlock", (0.5, 0.36, 0.8), M.yellow, (0, -1.05, 6.78), top=(0.42, 0.3),
     rot=(-15, 0, 0), bevel=0.05, **Hd)
tbox("FinBlockSlot", (0.2, 0.08, 0.32), M.white, (0, -1.2, 6.98), rot=(-15, 0, 0),
     bevel=0.02, **Hd)
tbox("Crest", (0.42, 1.4, 0.5), M.white, (0, -0.45, 7.5), top=(0.36, 1.2),
     rot=(-18, 0, 0), bevel=0.08, **Hd)
tbox("CrestInset", (0.22, 0.06, 0.32), M.yellow, (0, -1.1, 7.3), rot=(-18, 0, 0),
     bevel=0.02, **Hd)
for s, side in SIDES:
    tbox(f"CheekGuard.{side}", (0.5, 1.3, 0.95), M.white, (s * 0.88, -0.35, 5.95),
         top=(0.45, 1.45), top_off=(0, -0.05), bevel=0.07, **Hd)
    for k, z in enumerate((5.82, 5.98)):
        tbox(f"CheekVent{k}.{side}", (0.3, 0.05, 0.06), M.dark, (s * 0.9, -1.06, z),
             bevel=0.0, **Hd)
    # swept side plate, drawn as a side profile (local x = world y) and extruded across X
    side_plate = [(-0.8, -0.65), (-0.6, 0.0), (0.25, 0.75), (1.05, 1.15), (0.9, 0.3),
                  (0.75, -0.6)]
    poly(f"HeadSidePlate.{side}", side_plate, 0.32, M.white, (s * 1.24, 0.0, 6.9),
         rot=(0, 0, 90), bevel=0.06, **Hd)
    tbox(f"HeadSideLine.{side}", (0.05, 0.9, 0.05), M.light, (s * 1.41, 0.15, 7.15),
         rot=(-35, 0, 0), bevel=0.0, **Hd)
    eye = [(0.08, -0.06), (0.1, 0.1), (0.5, 0.16), (0.56, 0.02), (0.36, -0.08)]
    poly(f"Eye.{side}", mirror_x(eye, s), 0.05, M.eye, (0, -0.93, 6.3), bevel=0.0, **Hd)
    for fname, theta, L, base, y in (("VFinInner", 18, 2.2, (0.16, 0.2), -1.14),
                                     ("VFinOuter", 55, 2.4, (0.24, -0.07), -1.1)):
        outline = [(-0.17, 0.0), (0.17, 0.0), (0.06, L), (-0.06, L - 0.2)]
        pts = []
        for q in outline:
            rx, rz = rot2d(q, -math.radians(theta))
            pts.append((s * (rx + base[0]), rz + base[1]))
        poly(f"{fname}.{side}", pts, 0.12, M.yellow, (0, y, 6.75), rot=(-25, 0, 0),
             bevel=0.03, **Hd)


# --------------------------------------------------------------------------
# backpack, segmented wing arms, two-piece wings
# --------------------------------------------------------------------------
B_ = dict(parent=BACKPACK)
tbox("BackpackCore", (1.25, 0.6, 1.05), M.navy, (0, 0.85, 4.75), top=(1.1, 0.55),
     bevel=0.08, **B_)
for s, side in SIDES:
    tbox(f"WingBinderBase.{side}", (0.5, 0.55, 0.75), M.blue, (s * 0.55, 1.02, 5.0),
         bevel=0.07, **B_)
    cyl(f"Thruster.{side}", 0.2, 0.36, M.gray, (s * 0.32, 0.95, 4.05), r2=0.13, **B_)


def rot2d_all(pts, deg):
    return [rot2d(p, math.radians(deg)) for p in pts]


def wing_uv(pts, s, anchor=(0.0, 0.0), theta=0.0):
    """Map wing-plane points (u along the wing, v toward the leading edge) to root-local XZ.

    In the folded pose the wing's long axis hangs down, leaning WING_FOLD degrees outward.
    """
    fold = math.radians(WING_FOLD)
    du = (math.sin(fold), -math.cos(fold))
    dv = (math.cos(fold), math.sin(fold))
    out = []
    for p in pts:
        u, v = rot2d(p, math.radians(theta))
        u, v = u + anchor[0], v + anchor[1]
        out.append((s * (u * du[0] + v * dv[0]), u * du[1] + v * dv[1]))
    return out


def feather_uv(L, w, rounded=False):
    """Feather lying along +u from its root at (0, 0)."""
    r = w / 2
    if rounded:
        tip = [(L - r + r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
               for a in (-60, -30, 0, 30, 60)]
        return [(0.0, -r), (L * 0.55, -r)] + tip + [(L * 0.55, r), (0.0, r)]
    return [(0.0, -r), (L * 0.7, -r * 0.85), (L, 0.0), (L * 0.78, r * 0.85), (0.0, r)]


def build_wing_panel(s, name, kw, outline, thick, y0, anchor, theta,
                     coverts, fingers, spikes, lines):
    """One molded wing piece: solid blade, raised covert rows, splayed tip feathers,
    leading-edge spikes and engraved feather lines (all in the panel's own uv)."""
    def to_xz(pts):
        return wing_uv(pts, s, anchor, theta)

    half = thick / 2
    poly(f"{name}_Blade", to_xz(outline), thick, M.white, (0, y0, 0), bevel=0.05, **kw)
    # covert columns: root-most column sits on top, both faces
    for c, (u0, vs, L, w) in enumerate(coverts):
        lift = 0.02 + 0.025 * (len(coverts) - 1 - c)
        for k, v in enumerate(vs):
            pts = [(u0 + pu, v + pv) for pu, pv in rot2d_all(feather_uv(L, w, True), -6)]
            for face in (-1, 1):
                poly(f"{name}_Covert{c}{k}{'F' if face < 0 else 'B'}", to_xz(pts), 0.06,
                     M.white, (0, y0 + face * (half + lift + 0.005 * (k % 2)), 0),
                     bevel=0.02, **kw)
    for k, (u, v, ang, L, w) in enumerate(fingers + spikes):
        pts = [(u + pu, v + pv) for pu, pv in rot2d_all(feather_uv(L, w), ang)]
        poly(f"{name}_Feather{k}", to_xz(pts), 0.12, M.white,
             (0, y0 + (0.04 if k % 2 else -0.04), 0), bevel=0.03, **kw)
    for k, (u, v, ang, L) in enumerate(lines):
        pts = [(u + pu, v + pv) for pu, pv in rot2d_all(
            [(0, -0.018), (L, -0.018), (L, 0.018), (0, 0.018)], ang)]
        for face in (-1, 1):
            poly(f"{name}_Line{k}{'F' if face < 0 else 'B'}", to_xz(pts), 0.012, M.light,
                 (0, y0 + face * (half + 0.006), 0), bevel=0.0, **kw)


def build_wing(s, side, root):
    kw = dict(parent=root, local=True)
    # main wing: wide blade, 3 covert columns, 5 splayed tip feathers, 3 leading-edge spikes
    build_wing_panel(
        s, f"Wing_Main.{side}", kw,
        outline=[(-0.35, 0.15), (-0.15, 0.6), (0.4, 0.88), (1.4, 0.92), (2.6, 0.78),
                 (3.7, 0.55), (4.4, 0.32), (4.7, 0.05), (4.4, -0.3), (3.3, -0.55),
                 (2.0, -0.78), (0.9, -0.9), (0.2, -0.82), (-0.25, -0.4)],
        thick=0.24, y0=0.0, anchor=(0.0, 0.0), theta=0.0,
        coverts=[(-0.15, (0.6, 0.2, -0.2, -0.6), 1.0, 0.44),
                 (0.55, (0.55, 0.15, -0.25, -0.65), 1.2, 0.44),
                 (1.35, (0.45, 0.05, -0.35), 1.4, 0.44)],
        fingers=[(4.0, 0.3, 8, 2.0, 0.34), (4.15, 0.1, -2, 2.4, 0.34),
                 (4.15, -0.12, -12, 2.2, 0.34), (4.0, -0.32, -22, 1.9, 0.32),
                 (3.8, -0.48, -32, 1.6, 0.3)],
        spikes=[(2.3, 0.6, 50, 1.0, 0.3), (2.95, 0.5, 48, 1.15, 0.3),
                (3.6, 0.38, 46, 1.3, 0.3)],
        lines=[(2.2, 0.4, -4, 1.9), (2.2, 0.05, -4, 2.0), (2.2, -0.3, -4, 1.8)])
    # secondary wing: slimmer blade tucked on the inner side, toward the body
    build_wing_panel(
        s, f"Wing_Second.{side}", kw,
        outline=[(-0.2, 0.1), (0.3, 0.38), (1.6, 0.42), (3.2, 0.3), (4.3, 0.12),
                 (4.7, -0.02), (4.2, -0.2), (3.0, -0.36), (1.4, -0.4), (0.2, -0.32),
                 (-0.2, -0.1)],
        thick=0.18, y0=-0.34, anchor=(0.4, -0.75), theta=-10,
        coverts=[(0.0, (0.2, -0.15), 0.95, 0.38)],
        fingers=[(4.0, 0.12, 4, 1.3, 0.28), (4.0, -0.08, -8, 1.5, 0.28),
                 (3.8, -0.25, -20, 1.2, 0.26)],
        spikes=[],
        lines=[(1.5, 0.12, -2, 2.3), (1.5, -0.15, -2, 2.3)])
    bx, bz = wing_uv([(0.25, 0.1)], s)[0]
    cyl(f"Wing_Boss.{side}", 0.24, 0.74, M.white, (bx, 0, bz), rot=(90, 0, 0), **kw)
    cyl(f"Wing_BossHole.{side}", 0.11, 0.78, M.gray, (bx, 0, bz), rot=(90, 0, 0), bevel=0.0,
        **kw)


for s, side in SIDES:
    # chunky segmented arm: backpack → two hinges → ball joint at the wing root
    joints = [(s * 0.55, 1.1, 5.15), (s * 0.95, 1.22, 5.95), (s * 1.5, 1.35, 6.75),
              (s * 2.0, 1.45, 7.7)]
    arm = empty(f"WingArm.{side}", joints[0], parent=BACKPACK)
    for i, (p, q) in enumerate(zip(joints[:-1], joints[1:])):
        w, d = 0.42 - 0.03 * i, 0.46 - 0.03 * i
        bar(f"WingArmSeg{i}.{side}", p, q, w, d, M.blue, parent=arm)
        pv, qv = Vector(p), Vector(q)
        bar(f"WingArmSlot{i}.{side}", pv.lerp(qv, 0.25), pv.lerp(qv, 0.75), w + 0.04, d * 0.38,
            M.navy, bevel=0.0, parent=arm)
    for i, p in enumerate(joints[:-1]):
        cyl(f"WingArmHinge{i}.{side}", 0.25, 0.54, M.blue, p, rot=(0, 90, 0), parent=arm)
        cyl(f"WingArmPin{i}.{side}", 0.1, 0.58, M.white, p, rot=(0, 90, 0), bevel=0.01,
            parent=arm)
    sphere(f"WingArmBall.{side}", 0.2, M.blue, joints[-1], parent=arm)
    root = empty(f"Wing_Main.{side}", (joints[-1][0] + s * 0.1, joints[-1][1] + 0.12,
                                       joints[-1][2] + 0.1),
                 rot=(0, -s * WING_SPREAD, s * WING_SWEEP), parent=arm)
    root.scale = (WING_SCALE,) * 3
    build_wing(s, side, root)


# --------------------------------------------------------------------------
# Twin Buster Rifle (blue, as molded): twin barrels, U-bracket with ball pegs
# --------------------------------------------------------------------------
RIFLE = empty("TwinBusterRifle", (0, 0, 0))
RIFLE.scale = (RIFLE_SCALE,) * 3
R_ = dict(parent=RIFLE, local=True)
cyl("TBR_GripPeg", 0.11, 0.55, M.blue, (0, 0, 0.12), **R_)
tbox("TBR_Rear", (0.62, 1.5, 0.62), M.blue, (0, 0.75, 0.55), top=(0.5, 1.3), bevel=0.06, **R_)
tbox("TBR_RearStep", (0.5, 0.5, 0.15), M.blue, (0, 0.5, 0.92), bevel=0.03, **R_)
cyl("TBR_RearPeg", 0.08, 0.45, M.blue, (0, 1.68, 0.45), rot=(90, 0, 0), **R_)
cyl("TBR_SidePeg", 0.09, 1.0, M.blue, (0, 0.2, 0.5), rot=(0, 90, 0), **R_)
tbox("TBR_Sight", (0.18, 0.55, 0.15), M.blue, (0, -1.0, 0.88), bevel=0.03, **R_)
for sx in (1, -1):
    tbox(f"TBR_Body{sx:+d}", (0.32, 2.4, 0.5), M.blue, (sx * 0.16, -1.2, 0.55), bevel=0.05, **R_)
    tbox(f"TBR_Shroud{sx:+d}", (0.08, 0.9, 0.55), M.blue, (sx * 0.36, -1.9, 0.55),
         rot=(25, 0, 0), bevel=0.02, **R_)
    tbox(f"TBR_BracketSide{sx:+d}", (0.12, 0.4, 0.6), M.blue, (sx * 0.6, -2.6, 0.55),
         bevel=0.03, **R_)
    sphere(f"TBR_BracketBall{sx:+d}", 0.13, M.blue, (sx * 0.75, -2.6, 0.55), **R_)
    cyl(f"TBR_Barrel{sx:+d}", 0.12, 3.2, M.blue, (sx * 0.14, -4.0, 0.62), rot=(90, 0, 0), **R_)
    cyl(f"TBR_Muzzle{sx:+d}", 0.095, 0.35, M.blue, (sx * 0.14, -5.75, 0.62), rot=(90, 0, 0), **R_)
for k, y in enumerate((-0.45, -0.62, -0.79)):
    tbox(f"TBR_Rib{k}", (0.72, 0.08, 0.56), M.blue, (0, y, 0.55), bevel=0.015, **R_)
tbox("TBR_BracketBar", (1.2, 0.35, 0.18), M.blue, (0, -2.6, 0.3), bevel=0.03, **R_)
for k, y in enumerate((-3.35, -4.5)):
    tbox(f"TBR_Collar{k}", (0.58, 0.2, 0.32), M.blue, (0, y, 0.62), bevel=0.03, **R_)


# --------------------------------------------------------------------------
# pose
# --------------------------------------------------------------------------
for name, rot in POSE.items():
    ob = bpy.data.objects.get(name)
    if ob:
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
bpy.context.view_layer.update()

# aim the rifle from the right fist toward the ground in front
hand = bpy.data.objects["Fist.R"].matrix_world.translation.copy()
forward_len = 5.9 * RIFLE_SCALE
dz = max(-0.95, min(0.2, (RIFLE_MUZZLE_Z - hand.z) / forward_len))
hx, hy = RIFLE_HEADING
k = math.sqrt(1 - dz * dz) / math.hypot(hx, hy)
d = Vector((hx * k, hy * k, dz))
y_axis = -d
z_axis = (Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(y_axis) * y_axis).normalized()
x_axis = y_axis.cross(z_axis)
rot_m = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
RIFLE.parent = bpy.data.objects["Elbow.R"]
RIFLE.matrix_world = (Matrix.Translation(hand) @ rot_m
                      @ Matrix.Diagonal((RIFLE_SCALE,) * 3 + (1,)))
bpy.context.view_layer.update()


# --------------------------------------------------------------------------
# studio: world, lights, camera
# --------------------------------------------------------------------------
def look_at(ob, target):
    dvec = Vector(target) - ob.location
    ob.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()


world = bpy.data.worlds.new("Studio")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1.0)
bg.inputs[1].default_value = 0.75
SCENE.world = world

TARGET = (0, 0.3, 5.0)
for name, loc, size, power in (("Key", (-10, -12, 14), 9, 4200),
                               ("Fill", (12, -8, 7), 11, 1800),
                               ("Rim", (3, 13, 12), 7, 2000),
                               ("Top", (0, 0, 18), 8, 1100)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    lo = bpy.data.objects.new(name, ld)
    SCENE.collection.objects.link(lo)
    lo.location = loc
    look_at(lo, TARGET)

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 85
cam = bpy.data.objects.new("Camera", cam_data)
SCENE.collection.objects.link(cam)
SCENE.camera = cam


def model_points():
    pts = []
    for ob in COL.objects:
        if ob.type == 'MESH':
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return pts


def frame_camera(az, el, margin=0.92):
    pts = model_points()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    target = (lo + hi) / 2
    azr, elr = math.radians(az), math.radians(el)
    back = Vector((math.sin(azr) * math.cos(elr), -math.cos(azr) * math.cos(elr), math.sin(elr)))
    f = -back
    r = f.cross(Vector((0, 0, 1))).normalized()
    u = r.cross(f).normalized()
    rx, ry = SCENE.render.resolution_x, SCENE.render.resolution_y
    tan_h = (cam_data.sensor_width / 2) / cam_data.lens
    if ry > rx:
        tan_h *= rx / ry
    tan_v = tan_h * ry / rx
    tan_h *= margin
    tan_v *= margin
    dist = 0.0
    for p in pts:
        q = p - target
        dist = max(dist, abs(q.dot(r)) / tan_h - q.dot(f), abs(q.dot(u)) / tan_v - q.dot(f))
    cam.location = target + back * dist
    cam.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler()


SCENE.render.resolution_x = 1800
SCENE.render.resolution_y = 1200
SCENE.render.resolution_percentage = 100
SCENE.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy'):
    try:
        SCENE.view_settings.look = look
        break
    except TypeError:
        pass
SCENE.view_settings.exposure = 0.75
for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        SCENE.render.engine = engine
        break
    except TypeError:
        pass
SCENE.eevee.taa_render_samples = 64

VIEWS = {"three_quarter": (-28, 14), "front": (0, 6), "side": (-90, 4),
         "back": (180, 10), "low_hero": (22, -2)}

frame_camera(*VIEWS["three_quarter"])

if HEADLESS:
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    only = [a for a in argv[1:] if a in VIEWS]
    for name, (az, el) in VIEWS.items():
        if only and name not in only:
            continue
        frame_camera(az, el)
        SCENE.render.filepath = os.path.join(OUT, "renders", f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", SCENE.render.filepath)
    frame_camera(*VIEWS["three_quarter"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "wing_zero_ew_sdex.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "wing_zero_ew_sdex.glb"),
                              export_format='GLB', export_apply=True,
                              export_cameras=False, export_lights=False)
    print("SAVED", OUT)
