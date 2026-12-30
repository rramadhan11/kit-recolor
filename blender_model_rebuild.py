"""Rebuild the SDEX Wing Zero EW coloring model directly as Blender objects.

Run in Blender's Python Console (Shift+F4):
exec(compile(open(r'/Users/rizky/Documents/ChatGPT/Web_Gundam_Coloring/blender_model_rebuild.py').read(), 'blender_model_rebuild.py', 'exec'))
"""
import bpy, bmesh, math
from mathutils import Vector
from pathlib import Path

ROOT=Path('/Users/rizky/Documents/ChatGPT/Web_Gundam_Coloring')
BLEND=ROOT/'wing_zero_sd.blend'; GLB=ROOT/'wing_zero_sd.glb'
OBJ=ROOT/'wing_zero_sd.obj'; PREVIEW=ROOT/'wing_zero_blender_preview.png'

# Clean previous scene and make purpose-named collections.
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for coll in list(bpy.data.collections):
    if coll.name!='Collection': bpy.data.collections.remove(coll)
scene=bpy.context.scene
parts=bpy.data.collections.new('Wing Zero — individually colorable armor')
scene.collection.children.link(parts)
studio=bpy.data.collections.new('Studio')
scene.collection.children.link(studio)

COLORS={
 'armor_white':(0.91,0.93,0.95,1), 'armor_blue':(0.035,0.15,0.48,1),
 'armor_red':(0.78,0.025,0.055,1), 'accent_yellow':(1.0,0.63,0.015,1),
 'inner_dark':(0.035,0.055,0.09,1), 'joint_gray':(0.19,0.24,0.31,1),
 'eye_green':(0.03,0.8,0.28,1), 'weapon_gray':(0.035,0.12,0.30,1),
}
MATS={}
for name,color in COLORS.items():
    m=bpy.data.materials.new(name); m.diffuse_color=color; m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=color
    p.inputs['Roughness'].default_value=.34; p.inputs['Metallic'].default_value=.035
    MATS[name]=m

def add_obj(name, verts, faces, mat, bevel=0):
    me=bpy.data.meshes.new(name+' mesh'); me.from_pydata(verts,[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me)
    if bm.faces: bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); parts.objects.link(ob); ob.data.materials.append(MATS[mat])
    ob['recolorable']=True
    if bevel:
        mod=ob.modifiers.new('Molded armor edges','BEVEL'); mod.width=bevel; mod.segments=2; mod.limit_method='ANGLE'; mod.angle_limit=math.radians(24); mod.harden_normals=True
        wn=ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); wn.keep_sharp=True
    return ob

def box(name,center,size,mat,bevel=.045):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center); ob=bpy.context.object; ob.name=name
    ob.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    parts.objects.link(ob); ob.data.materials.append(MATS[mat]); ob['recolorable']=True
    if bevel:
        mod=ob.modifiers.new('Molded armor edges','BEVEL'); mod.width=min(bevel,min(size)*.16); mod.segments=3; mod.limit_method='ANGLE'; mod.angle_limit=math.radians(24); mod.harden_normals=True
        wn=ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL'); wn.keep_sharp=True
    return ob

def sphere(name,center,scale,mat,segments=20,rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,radius=1,location=center)
    ob=bpy.context.object; ob.name=name; ob.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    parts.objects.link(ob); ob.data.materials.append(MATS[mat]); ob['recolorable']=True
    for p in ob.data.polygons: p.use_smooth=True
    return ob

def panel(name,points,depth,mat,ycenter=0,bevel=.025):
    # Outline points are (x,z); front is toward negative Y.
    n=len(points); yf=ycenter-depth/2; yb=ycenter+depth/2
    v=[(x,yf,z) for x,z in points]+[(x,yb,z) for x,z in points]
    f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    for i in range(n): f.append((i,(i+1)%n,(i+1)%n+n,i+n))
    return add_obj(name,v,f,mat,bevel)

def feather(name,start,end,width,mat='armor_white',thick=.075,bend=0):
    x0,y0,z0=start; x1,y1,z1=end; steps=9; front=[]; back=[]
    for i in range(steps):
        t=i/(steps-1); x=x0+(x1-x0)*t+bend*math.sin(math.pi*t); y=y0+(y1-y0)*t
        z=z0+(z1-z0)*t+.045*math.sin(math.pi*t); dx=x1-x0; dz=z1-z0; length=max(math.hypot(dx,dz),1e-6)
        px=-dz/length; pz=dx/length; taper=max(.025,math.sin(math.pi*t)**.65); w=width*taper
        crown=thick*(.2+.8*math.sin(math.pi*t))
        for a in (-1,0,1):
            front.append((x+px*w*a,y-crown*(1-.55*abs(a)),z+pz*w*a))
            back.append((x+px*w*a,y+thick*.45,z+pz*w*a))
    v=front+back; n=steps*3; f=[]
    for i in range(steps-1):
        a=i*3; b=(i+1)*3
        f.extend([(a,a+1,b+1,b),(a+1,a+2,b+2,b+1),
                  (n+a,n+b,n+b+1,n+a+1),(n+a+1,n+b+1,n+b+2,n+a+2),
                  (a,b,n+b,n+a),(a+2,n+a+2,n+b+2,b+2)])
    f.extend([(0,n,n+1,1),(1,n+1,n+2,2),
       ((steps-1)*3,(steps-1)*3+1,n+(steps-1)*3+1,n+(steps-1)*3),
       ((steps-1)*3+1,(steps-1)*3+2,n+(steps-1)*3+2,n+(steps-1)*3+1)])
    return add_obj(name,v,f,mat,.008)

def cyl(name,center,radius,depth,mat,axis='Y',vertices=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=center)
    ob=bpy.context.object; ob.name=name
    if axis=='Y': ob.rotation_euler[0]=math.pi/2
    elif axis=='X': ob.rotation_euler[1]=math.pi/2
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    parts.objects.link(ob); ob.data.materials.append(MATS[mat]); ob['recolorable']=True
    bevel=ob.modifiers.new('Soft molded edge','BEVEL'); bevel.width=min(.018,radius*.18); bevel.segments=2
    for p in ob.data.polygons:
        if len(p.vertices)==4: p.use_smooth=True
    return ob

# Backpack and joint structure behind the torso.
box('backpack_main',(0,.37,4.52),(1.42,.68,1.12),'armor_blue',.11)
box('backpack_center_recess',(0,.73,4.55),(.66,.18,.66),'inner_dark',.05)
box('backpack_top_shell',(0,.58,5.03),(.94,.35,.24),'armor_white',.055)
for s,side in [(-1,'L'),(1,'R')]:
    sphere(f'wing_mount_{side}',(s*.72,.42,4.75),(.30,.34,.31),'joint_gray')
    cyl(f'wing_hinge_{side}',(s*.86,.35,4.80),.19,.22,'armor_blue','Y')
    # Sturdy navy arms rise behind the head and connect to the outer wings.
    panel(f'wing_support_{side}',[(s*.56,4.55),(s*.72,4.72),(s*1.32,5.42),(s*1.46,5.34),(s*.97,4.48)],.22,'armor_blue',.48,.035)
    sphere(f'wing_hinge_cap_{side}',(s*.83,.16,4.83),(.12,.06,.12),'joint_gray')
    # Fan wings: long feather blades spread laterally in a shallow upward arc.
    tips=[(3.78,4.61),(4.25,4.76),(4.52,4.95),(4.58,5.15),(4.35,5.32),(4.00,5.44)]
    for i,(tx,tz) in enumerate(tips,1):
        feather(f'wing_{side}_outer_feather_{i}',(s*.84,.29,4.83),(s*tx,.20,tz),.17+.012*i,'armor_white',.075,s*.05)
    feather(f'wing_{side}_upper_quill',(s*.73,.19,4.94),(s*2.52,.10,5.42),.38,'armor_white',.10,s*.10)
    feather(f'wing_{side}_lower_quill',(s*.77,.23,4.72),(s*2.46,.10,4.24),.39,'armor_white',.10,-s*.06)
    # The long inner feathers hang alongside the legs, matching the folded wing.
    feather(f'wing_{side}_inner_long_1',(s*.73,.33,4.68),(s*1.12,.11,1.45),.27,'armor_white',.10,s*.10)
    feather(f'wing_{side}_inner_long_2',(s*.91,.38,4.71),(s*1.52,.15,2.06),.24,'armor_white',.095,s*.07)
    feather(f'wing_{side}_inner_long_3',(s*1.08,.40,4.77),(s*1.86,.18,2.72),.20,'armor_white',.085,s*.05)
    # Narrow sculpted ridges create the feather groove detail from the photos.
    for j,(tx,tz) in enumerate(tips[1:5],1):
        feather(f'wing_{side}_ridge_{j}',(s*1.25,.085,4.89),(s*(tx-.18),.055,tz+.025),.018,'joint_gray',.015,0)

# Legs: chunky SD thighs, exposed blue inner frame, layered white shin armor.
for s,side in [(-1,'L'),(1,'R')]:
    x=s*.59
    sphere(f'hip_joint_{side}',(x,0,2.62),(.34,.36,.32),'inner_dark')
    box(f'thigh_frame_{side}',(x,0,2.27),(.61,.58,.72),'armor_blue',.10)
    panel(f'thigh_front_armor_{side}',[(x-s*.30,2.61),(x+s*.22,2.62),(x+s*.30,2.20),(x,2.08),(x-s*.27,2.18)],.15,'armor_white',-.34,.04)
    sphere(f'knee_joint_{side}',(x,-.02,1.89),(.28,.30,.25),'inner_dark')
    panel(f'knee_shell_{side}',[(x-s*.26,2.05),(x+s*.25,2.05),(x+s*.22,1.82),(x,1.73),(x-s*.22,1.83)],.20,'armor_blue',-.32,.035)
    box(f'shin_frame_{side}',(x,0,1.27),(.62,.56,.89),'joint_gray',.085)
    panel(f'shin_armor_{side}',[(x-s*.28,1.73),(x+s*.28,1.73),(x+s*.23,.83),(x+s*.12,.68),(x-s*.20,.68),(x-s*.29,.88)],.16,'armor_white',-.34,.045)
    panel(f'shin_blue_inset_{side}',[(x-s*.12,1.47),(x+s*.12,1.47),(x+s*.13,.98),(x-s*.12,.98)],.045,'armor_blue',-.445,.015)
    box(f'ankle_joint_{side}',(x,-.015,.57),(.39,.40,.26),'joint_gray',.05)
    box(f'ankle_guard_{side}',(x,-.22,.64),(.55,.16,.33),'armor_white',.045)
    # Broad SD feet with red toe caps and white ankle cuff.
    box(f'foot_main_{side}',(x,-.20,.31),(.83,1.02,.50),'armor_white',.09)
    panel(f'foot_red_toe_{side}',[(x-.38,.46),(x+.38,.46),(x+.35,.17),(x+.24,.10),(x-.26,.10),(x-.38,.20)],.10,'armor_red',-.76,.035)
    box(f'foot_sole_{side}',(x,-.19,.075),(.78,.94,.13),'inner_dark',.025)

# Waist and skirt armor.
box('waist_inner_frame',(0,0,2.93),(1.28,.67,.45),'inner_dark',.08)
box('waist_center_armor',(0,-.37,2.94),(.63,.18,.43),'armor_blue',.055)
for s,side in [(-1,'L'),(1,'R')]:
    panel(f'front_skirt_{side}',[(s*.18,3.16),(s*.72,3.14),(s*.78,2.58),(s*.52,2.48),(s*.22,2.61)],.19,'armor_blue',-.39,.045)
    panel(f'side_skirt_{side}',[(s*.56,3.17),(s*.99,3.12),(s*1.06,2.67),(s*.74,2.57)],.42,'armor_white',.0,.045)
    panel(f'side_skirt_blue_panel_{side}',[(s*.71,3.04),(s*.91,3.02),(s*.94,2.76),(s*.76,2.70)],.06,'armor_blue',-.23,.02)
panel('front_skirt_center', [(-.25,3.06),(.25,3.06),(.31,2.65),(0,2.56),(-.31,2.65)],.18,'armor_white',-.42,.035)

# Compact torso with blue chest block, white angular side panels, vents, collar.
box('torso_core',(0,0,4.00),(1.50,.80,1.55),'armor_blue',.12)
panel('chest_main_plate',[(-.68,4.68),(.68,4.68),(.78,4.03),(.56,3.72),(-.56,3.72),(-.78,4.03)],.20,'armor_blue',-.50,.06)
for s,side in [(-1,'L'),(1,'R')]:
    panel(f'chest_white_flank_{side}',[(s*.47,4.59),(s*.70,4.60),(s*.75,4.28),(s*.56,4.14)],.10,'armor_white',-.615,.025)
    box(f'chest_yellow_vent_{side}',(s*.36,-.64,4.20),(.23,.075,.16),'accent_yellow',.025)
    box(f'chest_lower_vent_{side}',(s*.34,-.625,3.98),(.20,.07,.085),'inner_dark',.015)
box('abdomen_blue',(0,-.20,3.51),(.78,.30,.42),'armor_blue',.06)
box('abdomen_red_core',(0,-.38,3.47),(.38,.09,.23),'armor_red',.04)
panel('collar_white',[(-.48,4.73),(.48,4.73),(.37,4.91),(-.37,4.91)],.14,'armor_white',-.45,.03)
box('neck_gold_detail',(0,-.54,4.78),(.23,.08,.10),'accent_yellow',.02)

# Shoulders and articulated blue arms; the white shoulder plates have distinct
# circular molded details and pointed outer silhouette.
for s,side in [(-1,'L'),(1,'R')]:
    x=s*1.32
    sphere(f'shoulder_joint_{side}',(x,.00,4.69),(.38,.38,.36),'joint_gray')
    sphere(f'shoulder_armor_{side}',(s*1.42,-.02,4.61),(.64,.47,.49),'armor_white',24,16)
    panel(f'shoulder_outer_plate_{side}',[(s*.93,4.84),(s*1.54,5.08),(s*1.98,4.88),(s*1.80,4.43),(s*1.31,4.39),(s*.98,4.55)],.17,'armor_white',-.37,.035)
    cyl(f'shoulder_round_inset_{side}',(s*1.42,-.49,4.63),.20,.075,'joint_gray','Y')
    cyl(f'shoulder_round_cap_{side}',(s*1.42,-.545,4.63),.115,.04,'armor_white','Y')
    box(f'upper_arm_{side}',(s*1.42,0,3.89),(.57,.61,.92),'armor_blue',.085)
    sphere(f'elbow_joint_{side}',(s*1.42,-.01,3.39),(.28,.31,.23),'joint_gray')
    box(f'forearm_{side}',(s*1.42,-.02,3.07),(.65,.64,.72),'armor_blue',.09)
    panel(f'forearm_white_guard_{side}',[(s*1.13,3.34),(s*1.70,3.34),(s*1.77,3.10),(s*1.61,2.90),(s*1.23,2.94)],.15,'armor_white',-.39,.03)
    box(f'wrist_joint_{side}',(s*1.42,-.10,2.66),(.35,.35,.22),'joint_gray',.04)
    hand_y=-.37 if s<0 else -.12
    sphere(f'hand_{side}',(s*1.42,hand_y,2.46),(.24,.25,.22),'armor_white',16,10)
    for finger in range(4):
        xx=s*1.42+(finger-1.5)*.10
        box(f'hand_{side}_finger_{finger+1}',(xx,hand_y-.18,2.35),(.075,.17,.11),'armor_white',.025)
    box(f'hand_{side}_thumb',(s*1.42-s*.22,hand_y-.03,2.45),(.12,.15,.16),'armor_white',.025)

# Oversized SD helmet and face, bright green eyes, red chin, four gold crest fins.
sphere('helmet_shell',(0,-.015,5.62),(.77,.64,.82),'armor_white',24,16)
panel('helmet_forehead',[(-.50,5.93),(.50,5.93),(.44,5.55),(0,5.39),(-.44,5.55)],.23,'armor_white',-.53,.04)
box('face_dark',(0,-.62,5.49),(.70,.11,.52),'inner_dark',.035)
for s,side in [(-1,'L'),(1,'R')]:
    box(f'eye_{side}',(s*.18,-.695,5.56),(.22,.06,.10),'eye_green',.018)
    panel(f'cheek_guard_{side}',[(s*.28,5.57),(s*.54,5.61),(s*.57,5.27),(s*.34,5.18)],.14,'armor_white',-.54,.025)
    box(f'cheek_vent_{side}',(s*.39,-.64,5.29),(.10,.05,.17),'armor_blue',.018)
    cyl(f'ear_disk_{side}',(s*.72,-.04,5.50),.18,.16,'armor_blue','Y')
panel('face_plate',[(-.33,5.40),(.33,5.40),(.27,5.16),(0,5.10),(-.27,5.16)],.09,'armor_white',-.70,.02)
panel('chin_red', [(-.13,5.18),(.13,5.18),(.10,5.08),(0,5.05),(-.10,5.08)],.10,'armor_red',-.76,.015)
panel('forehead_gem',[(-.12,5.86),(.12,5.86),(.10,6.09),(0,6.16),(-.10,6.09)],.12,'accent_yellow',-.60,.02)
for s,side in [(-1,'L'),(1,'R')]:
    panel(f'v_fin_outer_{side}',[(s*.06,5.93),(s*.20,5.98),(s*1.04,6.88),(s*.94,6.94),(s*.39,6.30)],.10,'accent_yellow',-.10,.012)
    panel(f'v_fin_inner_{side}',[(s*.08,5.95),(s*.19,5.99),(s*.41,6.56),(s*.34,6.61),(s*.12,6.23)],.08,'accent_yellow',-.16,.01)
    panel(f'helmet_side_fin_{side}',[(s*.47,5.91),(s*.70,5.98),(s*.84,5.69),(s*.64,5.42),(s*.46,5.54)],.10,'armor_white',-.18,.025)

# Twin buster rifle grasped in the right hand; twin barrels extend forward.
box('rifle_receiver',(-1.46,-.76,2.70),(.35,.48,.46),'weapon_gray',.045)
box('rifle_top_scope',(-1.46,-.82,3.00),(.18,.28,.15),'weapon_gray',.025)
box('rifle_stock',(-1.46,-.27,2.67),(.29,.38,.30),'weapon_gray',.035)
box('rifle_grip',(-1.46,-.53,2.39),(.16,.17,.27),'inner_dark',.025)
box('rifle_crossguard',(-1.46,-.79,2.67),(.55,.14,.13),'weapon_gray',.025)
for s,side in [(-1,'L'),(1,'R')]:
    box(f'rifle_barrel_{side}',(-1.46+s*.095,-1.39,2.79),(.085,.92,.09),'weapon_gray',.018)
    box(f'rifle_muzzle_{side}',(-1.46+s*.095,-1.87,2.79),(.12,.12,.12),'inner_dark',.02)

# Studio setup and outputs.
scene.render.engine='CYCLES'; scene.cycles.samples=24
scene.render.resolution_x=1200; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'; scene.render.image_settings.file_format='PNG'
scene.world.color=(.05,.065,.09)
floor_mat=bpy.data.materials.new('Studio background'); floor_mat.diffuse_color=(.035,.05,.075,1); floor_mat.use_nodes=True
floor_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.035,.05,.075,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01)); floor=bpy.context.object; floor.name='Studio floor'; floor.data.materials.append(floor_mat)
for c in list(floor.users_collection): c.objects.unlink(floor)
studio.objects.link(floor)

def point(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,color,size):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.color=color; data.shape='DISK'; data.size=size
    ob=bpy.data.objects.new(name,data); studio.objects.link(ob); ob.location=loc; point(ob,(0,0,3.5))
area('Key softbox',(-4,-6,9),1100,(.78,.87,1),5)
area('Warm fill',(4,-5,5),750,(1,.83,.65),4)
area('Wing rim',(1,4,7),1300,(.45,.64,1),3)
bpy.ops.object.camera_add(location=(5.5,-15.5,8.1)); cam=bpy.context.object; cam.name='Front studio camera'; cam.data.lens=56; point(cam,(0,0,3.5)); scene.camera=cam
for c in list(cam.users_collection): c.objects.unlink(cam)
studio.objects.link(cam)
scene.render.filepath=str(PREVIEW)

# Save native scene, render preview, and export only independently recolorable meshes.
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in parts.objects: ob.select_set(True)
bpy.context.view_layer.objects.active=next(iter(parts.objects))
bpy.ops.export_scene.gltf(filepath=str(GLB),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_materials='EXPORT')
bpy.ops.wm.obj_export(filepath=str(OBJ),export_selected_objects=True,forward_axis='NEGATIVE_Y',up_axis='Z')
print('Rebuilt directly in Blender from product photos and user reference photos.')
print(f'Native Blender scene: {BLEND}')
print(f'Web GLB: {GLB} | recolorable objects: {len(parts.objects)}')
print(f'OBJ interchange: {OBJ}')
print(f'Blender render preview: {PREVIEW}')
