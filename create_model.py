"""Create a stylized, web-coloring-friendly SDEX Wing Zero EW prototype.

Exports Wavefront OBJ with named objects/materials so a web viewer can expose
each armor region as a separate recolorable mesh. Coordinates use Z-up.
"""
from pathlib import Path
import math

OUT = Path(__file__).parent
verts, faces = [], []
groups = []

PALETTE = {
    "armor_white": (0.88, 0.91, 0.94),
    "armor_blue": (0.055, 0.20, 0.68),
    "armor_red": (0.78, 0.055, 0.07),
    "accent_yellow": (1.0, 0.70, 0.035),
    "inner_dark": (0.075, 0.095, 0.13),
    "joint_gray": (0.30, 0.34, 0.39),
    "eye_green": (0.15, 0.9, 0.47),
    "weapon_gray": (0.10, 0.24, 0.47),
}

def mesh(name, material, v, f):
    offset = len(verts)
    verts.extend(v)
    faces.extend([tuple(i + offset for i in face) for face in f])
    groups.append((name, material, len(faces) - len(f), len(faces)))

def box(name, mat, center, size, chamfer=0.0):
    x, y, z = center; sx, sy, sz = [d / 2 for d in size]
    if chamfer:
        c = min(chamfer, sx * .45, sy * .45, sz * .45)
        # clipped rectangular prism, with softly faceted mechanical edges
        ring = [(-sx+c,-sy), (sx-c,-sy), (sx,-sy+c), (sx,sy-c),
                (sx-c,sy), (-sx+c,sy), (-sx,sy-c), (-sx,-sy+c)]
        v = [(x+a,y+b,z+zz) for zz in (-sz, sz) for a,b in ring]
        f = [tuple(range(8)), tuple(range(15,7,-1))]
        for i in range(8): f.append((i,(i+1)%8,(i+1)%8+8,i+8))
    else:
        v = [(x+a,y+b,z+c) for a,b,c in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]]
        f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh(name, mat, v, f)

def prism(name, mat, points, depth):
    # Extrude an X/Z outline along Y. Front faces point toward -Y.
    n = len(points); yf, yb = -depth/2, depth/2
    v = [(x,yf,z) for x,z in points] + [(x,yb,z) for x,z in points]
    f = [tuple(range(n)), tuple(range(2*n-1,n-1,-1))]
    for i in range(n): f.append((i,(i+1)%n,(i+1)%n+n,i+n))
    mesh(name, mat, v, f)

def ellipsoid(name, mat, center, radii, segments=10, rings=6):
    cx,cy,cz=center; rx,ry,rz=radii
    v=[]
    for j in range(rings+1):
        phi=math.pi*j/rings
        for i in range(segments):
            theta=2*math.pi*i/segments
            v.append((cx+rx*math.sin(phi)*math.cos(theta),cy+ry*math.sin(phi)*math.sin(theta),cz+rz*math.cos(phi)))
    f=[]
    for j in range(rings):
        for i in range(segments):
            a=j*segments+i; b=j*segments+(i+1)%segments
            f.append((a,b,b+segments,a+segments))
    mesh(name,mat,v,f)

def feather(name, start, end, width, mat="armor_white", depth=.12, bend=0.0):
    """Low-poly raised feather plate swept along a gently curved centerline."""
    x0,y0,z0=start; x1,y1,z1=end
    steps=7
    front=[]; back=[]
    for i in range(steps):
        t=i/(steps-1)
        x=x0+(x1-x0)*t + bend*math.sin(math.pi*t)
        y=y0+(y1-y0)*t
        z=z0+(z1-z0)*t + .06*math.sin(math.pi*t)
        dx=x1-x0; dz=z1-z0
        norm=max(math.hypot(dx,dz),1e-6)
        px=-dz/norm; pz=dx/norm
        taper=max(.035, math.sin(math.pi*t)**.72)
        w=width*taper
        crown=depth*(.15+.85*math.sin(math.pi*t))
        for across in (-1,0,1):
            front.append((x+px*w*across,y-crown*(1-abs(across)*.68),z+pz*w*across))
            back.append((x+px*w*across,y+depth*.42,z+pz*w*across))
    v=front+back; n=steps*3; f=[]
    for i in range(steps-1):
        a=i*3; b=(i+1)*3
        f.extend([(a,a+1,b+1,b),(a+1,a+2,b+2,b+1)])
        f.extend([(n+a,n+b,n+b+1,n+a+1),(n+a+1,n+b+1,n+b+2,n+a+2)])
        f.extend([(a,b,n+b,n+a),(a+2,n+a+2,n+b+2,b+2)])
    f.extend([(0,n,n+1,1),(1,n+1,n+2,2),
              ((steps-1)*3,(steps-1)*3+1,n+(steps-1)*3+1,n+(steps-1)*3),
              ((steps-1)*3+1,(steps-1)*3+2,n+(steps-1)*3+2,n+(steps-1)*3+1)])
    mesh(name,mat,v,f)

# Wing backpack: visible blue support arms, broad layered outer wings, and
# the two long folded feathers that hang beside the legs in the reference.
box("backpack_core", "armor_blue", (0,.30,2.94), (.68,.42,.58), .10)
box("backpack_center_plate", "inner_dark", (0,.53,2.98), (.40,.16,.42), .05)
for side,lab in [(-1,"L"),(1,"R")]:
    box(f"wing_mount_{lab}","joint_gray",(side*.42,.22,3.04),(.27,.30,.30),.05)
    # Raised navy support arm, visible above the shoulder in the rear view.
    prism(f"wing_support_{lab}","armor_blue",[(side*.40,3.00),(side*.56,3.09),(side*1.12,3.55),(side*1.20,3.49),(side*.72,2.94)],.20)
    box(f"wing_hinge_{lab}","joint_gray",(side*.59,.12,3.16),(.22,.28,.22),.06)
    # Broad layered fan: narrow pointed tips form a feathered silhouette.
    wing_tips=[(2.35,3.00),(2.46,3.15),(2.38,3.31),(2.20,3.43),(1.97,3.49)]
    for k,(tx,tz) in enumerate(wing_tips,1):
        feather(f"wing_{lab}_outer_feather_{k}",(side*.60,.05,3.12),(side*tx,.02,tz),.16+.015*k,"armor_white",.12,side*.05)
    feather(f"wing_{lab}_upper_cover",(side*.50,-.01,3.16),(side*1.58,-.02,3.24),.32,"armor_white",.16,side*.08)
    feather(f"wing_{lab}_lower_cover",(side*.56,-.005,3.02),(side*1.50,-.02,2.83),.30,"armor_white",.15,-side*.04)
    # Large inner drooping blade and layered smaller vanes.
    feather(f"wing_{lab}_long_inner_feather",(side*.55,.02,3.02),(side*1.05,-.01,1.62),.28,"armor_white",.16,side*.10)
    feather(f"wing_{lab}_inner_layer_1",(side*.70,.06,3.00),(side*1.12,.02,2.12),.19,"armor_white",.12,side*.04)
    feather(f"wing_{lab}_inner_layer_2",(side*.84,.08,3.02),(side*1.34,.03,2.37),.16,"armor_white",.11,side*.04)
    # Small molded hinge disks at the wing roots.
    ellipsoid(f"wing_hinge_cap_{lab}","joint_gray",(side*.60,-.105,3.13),(.11,.06,.11),12,7)

# Legs and feet, built from discrete armor shells.
for s,lab in [(-1,"L"),(1,"R")]:
    x=s*.34
    box(f"hip_{lab}","inner_dark",(x,0,1.52),(.42,.40,.40),.06)
    box(f"thigh_{lab}","armor_blue",(x,-.015,1.27),(.45,.45,.54),.07)
    prism(f"thigh_white_armor_{lab}","armor_white",[(x-s*.20,1.49),(x+s*.20,1.47),(x+s*.22,1.23),(x,1.15),(x-s*.20,1.25)],.47)
    box(f"knee_{lab}","armor_white",(x,-.265,1.04),(.31,.10,.23),.04)
    box(f"shin_{lab}","armor_white",(x,-.01,.75),(.49,.48,.62),.07)
    box(f"shin_blue_panel_{lab}","armor_blue",(x,-.267,.75),(.27,.06,.33),.035)
    box(f"ankle_{lab}","inner_dark",(x,-.015,.43),(.32,.36,.20),.035)
    box(f"foot_{lab}","armor_white",(x,-.17,.26),(.61,.78,.34),.07)
    box(f"toe_{lab}","armor_red",(x,-.52,.20),(.53,.23,.20),.045)
    box(f"ankle_guard_{lab}","armor_white",(x,-.23,.48),(.42,.13,.25),.035)

# Waist and torso.
box("waist_frame","inner_dark",(0,0,1.76),(.76,.48,.36),.06)
box("front_skirt_center","armor_blue",(0,-.30,1.59),(.42,.15,.32),.045)
for s,lab in [(-1,"L"),(1,"R")]:
    prism(f"front_skirt_{lab}","armor_blue",[(s*.18,1.77),(s*.51,1.77),(s*.55,1.44),(s*.36,1.38),(s*.20,1.48)],.18)
    box(f"side_skirt_{lab}","armor_white",(s*.48,.0,1.61),(.25,.42,.36),.05)
    box(f"side_skirt_blue_inset_{lab}","armor_blue",(s*.51,-.222,1.61),(.11,.045,.19),.025)
box("torso_core","inner_dark",(0,0,2.22),(.88,.56,.82),.09)
box("chest_armor","armor_blue",(0,-.31,2.39),(.92,.20,.57),.09)
for s,lab in [(-1,"L"),(1,"R")]:
    prism(f"chest_white_panel_{lab}","armor_white",[(s*.08,2.63),(s*.40,2.62),(s*.34,2.42),(s*.10,2.40)],.07)
    box(f"chest_yellow_vent_{lab}","accent_yellow",(s*.29,-.465,2.34),(.13,.045,.13),.018)
    box(f"chest_vent_dark_{lab}","inner_dark",(s*.29,-.493,2.23),(.12,.03,.08),.01)
box("abdomen_red","armor_red",(0,-.32,1.99),(.27,.14,.18),.035)
box("abdomen_blue","armor_blue",(0,-.31,2.10),(.44,.12,.20),.03)
box("collar","armor_white",(0,-.30,2.74),(.58,.18,.19),.045)
box("neck_gold_detail","accent_yellow",(0,-.402,2.78),(.17,.035,.08),.015)

# Shoulders, arms and hands.
for s,lab in [(-1,"L"),(1,"R")]:
    ellipsoid(f"shoulder_joint_{lab}","joint_gray",(s*.69,.0,2.62),(.27,.29,.27),12,8)
    ellipsoid(f"shoulder_armor_{lab}","armor_white",(s*.77,-.005,2.65),(.43,.40,.34),14,9)
    prism(f"shoulder_front_panel_{lab}","armor_white",[(s*.48,2.72),(s*.71,2.88),(s*1.01,2.77),(s*.99,2.59),(s*.78,2.50),(s*.52,2.58)],.12)
    ellipsoid(f"shoulder_round_detail_{lab}","joint_gray",(s*.77,-.414,2.66),(.13,.035,.13),12,8)
    ellipsoid(f"shoulder_round_cap_{lab}","armor_white",(s*.77,-.448,2.66),(.075,.028,.075),12,8)
    box(f"upper_arm_{lab}","armor_blue",(s*.76,0,2.26),(.35,.42,.53),.07)
    box(f"upper_arm_side_panel_{lab}","armor_blue",(s*.76,-.225,2.26),(.25,.055,.32),.02)
    ellipsoid(f"elbow_{lab}","joint_gray",(s*.76,0,1.98),(.18,.20,.16),10,7)
    box(f"forearm_{lab}","armor_blue",(s*.76,-.005,1.74),(.42,.45,.47),.07)
    prism(f"forearm_white_guard_{lab}","armor_white",[(s*.59,1.90),(s*.88,1.90),(s*.94,1.72),(s*.83,1.57),(s*.61,1.62)],.10)
    box(f"forearm_white_trim_{lab}","armor_white",(s*.76,-.263,1.60),(.24,.055,.11),.02)
    hand_y=-.25 if s<0 else -.055
    ellipsoid(f"wrist_{lab}","joint_gray",(s*.76,hand_y+.05,1.48),(.17,.19,.12),10,7)
    ellipsoid(f"hand_{lab}","armor_white",(s*.76,hand_y,1.37),(.18,.19,.16),10,7)
    # Simple separate finger plates keep the hands readable at SD scale.
    for finger in range(3):
        xx=s*.76+(finger-1)*.075
        box(f"hand_{lab}_finger_{finger+1}","armor_white",(xx,hand_y-.15,1.34),(.055,.13,.09),.018)

# Head: broad SD helmet, face, eyes, cheek vents, crest and V-fin.
box("neck","joint_gray",(0,0,2.84),(.32,.34,.24),.04)
ellipsoid("helmet","armor_white",(0,-.005,3.21),(.43,.36,.43),16,10)
box("helmet_forehead","armor_white",(0,-.286,3.36),(.47,.18,.25),.06)
box("helmet_crown","armor_white",(0,.005,3.55),(.39,.40,.16),.07)
box("face_dark","inner_dark",(0,-.337,3.16),(.39,.105,.27),.025)
prism("face_plate","armor_white",[(-.19,3.20),(.19,3.20),(.16,3.03),(0,3.00),(-.16,3.03)],.07)
for s,lab in [(-1,"L"),(1,"R")]:
    box(f"eye_{lab}","eye_green",(s*.10,-.411,3.17),(.13,.032,.055),.015)
    box(f"eye_frame_{lab}","armor_blue",(s*.10,-.432,3.21),(.17,.028,.030),.008)
    ellipsoid(f"cheek_guard_{lab}","armor_white",(s*.31,-.29,3.08),(.12,.17,.20),10,7)
    box(f"cheek_vent_{lab}","armor_blue",(s*.31,-.426,3.04),(.075,.035,.12),.015)
    ellipsoid(f"ear_piece_{lab}","joint_gray",(s*.40,-.01,3.19),(.08,.12,.16),10,7)
box("chin","armor_red",(0,-.423,3.00),(.17,.075,.10),.025)
prism("forehead_gem","accent_yellow",[(-.09,3.36),(.09,3.36),(.07,3.48),(0,3.53),(-.07,3.48)],.08)
for s,lab in [(-1,"L"),(1,"R")]:
    # Tall outer horns and the shorter inner pair recreate the four-pronged SD crest.
    prism(f"v_fin_{lab}","accent_yellow",[(s*.03,3.42),(s*.13,3.44),(s*.62,3.95),(s*.55,4.00),(s*.20,3.66)],.07)
    prism(f"v_fin_inner_{lab}","accent_yellow",[(s*.07,3.43),(s*.15,3.45),(s*.30,3.90),(s*.24,3.94),(s*.12,3.67)],.065)
    prism(f"helmet_side_fin_{lab}","armor_white",[(s*.31,3.44),(s*.43,3.48),(s*.50,3.28),(s*.38,3.16),(s*.28,3.27)],.10)

# Twin buster rifle, held beside the body's right hand. Twin long muzzles and
# the stepped central body echo the long navy weapon seen in the side photos.
box("rifle_receiver","weapon_gray",(-.78,-.25,1.66),(.27,.48,.42),.045)
box("rifle_scope","weapon_gray",(-.78,-.30,1.94),(.15,.22,.14),.025)
for s,lab in [(-1,"L"),(1,"R")]:
    box(f"rifle_barrel_{lab}","weapon_gray",(-.78+s*.075,-.70,1.79),(.065,.66,.075),.018)
    box(f"rifle_muzzle_{lab}","inner_dark",(-.78+s*.075,-1.04,1.79),(.09,.12,.10),.018)
box("rifle_stock","weapon_gray",(-.78,.11,1.64),(.23,.30,.30),.035)
box("rifle_grip","inner_dark",(-.78,-.25,1.40),(.12,.17,.20),.02)
box("rifle_crossguard","weapon_gray",(-.78,-.30,1.67),(.43,.12,.12),.02)

def export():
    mtl = OUT / "wing_zero_sd.mtl"
    obj = OUT / "wing_zero_sd.obj"
    with mtl.open("w") as f:
        f.write("# Recolorable material slots for the stylized SDEX sample\n")
        for name,rgb in PALETTE.items():
            f.write(f"newmtl {name}\nKd {rgb[0]} {rgb[1]} {rgb[2]}\nKa 0.08 0.08 0.08\nKs 0.12 0.12 0.12\nNs 24\nd 1.0\n\n")
    with obj.open("w") as f:
        f.write("# Stylized Wing Gundam Zero EW SD prototype; Z-up; units are arbitrary\n")
        f.write("mtllib wing_zero_sd.mtl\n")
        for x,y,z in verts: f.write(f"v {x:.5f} {y:.5f} {z:.5f}\n")
        current = None
        for name,mat,start,end in groups:
            f.write(f"o {name}\n")
            if mat != current: f.write(f"usemtl {mat}\n"); current = mat
            for face in faces[start:end]: f.write("f " + " ".join(str(i+1) for i in face) + "\n")
    return obj,mtl

if __name__ == "__main__":
    obj,mtl=export()
    print(f"Created {obj} ({len(groups)} selectable parts, {len(verts)} vertices)")
    print(f"Created {mtl} ({len(PALETTE)} recolorable material slots)")
