"""Triple crossing title scene: three tracks at three levels, one locomotive on each.
Stage 1: gray-box at real dimensions for composition approval.
Units: metres. Blender: x right, y forward (away from camera), z up. Rail top of each track = its level.
Usage: python triple.py -- OUT.png [cycles]
"""
import bpy, math, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/triple.png"
CYCLES = "cycles" in sys.argv
FT, IN = 0.3048, 0.0254

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
_m = {}


def mat(name, rgb, rough=0.6, metal=0.0):
    if name not in _m:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        _m[name] = m
    return _m[name]


def box(name, size, loc, m, parent=None, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.rotation_euler.z = rot_z
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cyl(name, r, depth, loc, m, parent=None, axis="x"):
    rot = {"x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=24)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


exec(open("/home/claude/cabdesign/exteriors.py").read())
TEX = "/home/claude/rail-road-game/godot/textures/"


def stained(name, rgb, rgb2, scale=1.2, rough=0.85, metal=0.0, streak=True, bump=0.2):
    """Weathered surface: two-tone blotches, vertical rain streaks, bumpy."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = type("o", (), {"outputs": {"Object": geo.outputs["Position"]}})
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    f = nz.outputs["Fac"]
    if streak:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.bands_direction = "X"
        wv.inputs["Scale"].default_value = 3.0
        wv.inputs["Distortion"].default_value = 9.0
        wv.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.inputs["Factor"].default_value = 0.35
        nt.links.new(nz.outputs["Fac"], mx.inputs[2])
        nt.links.new(wv.outputs["Fac"], mx.inputs[3])
        f = mx.outputs[0]
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35
    cr.color_ramp.elements[0].color = (*rgb, 1)
    cr.color_ramp.elements[1].position = 0.75
    cr.color_ramp.elements[1].color = (*rgb2, 1)
    nt.links.new(f, cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 40.0
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def textured(name, img, scale, rough=0.95, bump=0.4, tint=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = type("o", (), {"outputs": {"Object": geo.outputs["Position"]}})
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(TEX + img)
    im.projection = "BOX"
    im.projection_blend = 0.3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
    if tint:
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs[7].default_value = (*tint, 1)
        nt.links.new(im.outputs["Color"], mul.inputs[6])
        nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    else:
        nt.links.new(im.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nt.links.new(im.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


CONC = stained("concrete", (0.42, 0.4, 0.37), (0.24, 0.23, 0.21), 0.6, 0.9)
STEEL = stained("girder_rust", (0.16, 0.08, 0.045), (0.07, 0.045, 0.035), 1.5, 0.75, 0.35)
STEEL_G = stained("viaduct_steel", (0.14, 0.15, 0.15), (0.11, 0.07, 0.045), 1.0, 0.7, 0.45)
BALLAST = textured("ballast", "ballast.png", 0.9, 1.0, 0.8, (0.85, 0.82, 0.78))
TIE = stained("tie_wood", (0.07, 0.05, 0.035), (0.13, 0.1, 0.075), 3.0, 0.9, 0.0, False, 0.6)
RAIL = mat("rail", (0.18, 0.12, 0.08), 0.6, 0.6)
GROUND = textured("ground", "ballast.png", 0.35, 1.0, 0.6, (0.24, 0.2, 0.15))
BLACK = mat("black", (0.03, 0.03, 0.03), 0.6)
TRUCK = mat("truck", (0.08, 0.08, 0.08), 0.7, 0.3)
YEL = mat("safety_yellow", (0.85, 0.65, 0.05), 0.5)
GLASS = mat("glass", (0.08, 0.1, 0.12), 0.05, 0.0)

# three fictional liveries (placeholders until the paint schemes are chosen)
LIV = {
    "sd70ace": (mat("livA_body", (0.38, 0.06, 0.06), 0.45), mat("livA_band", (0.85, 0.75, 0.5), 0.45)),
    "es44ac": (mat("livB_body", (0.08, 0.22, 0.14), 0.45), mat("livB_band", (0.9, 0.7, 0.15), 0.45)),
    "gp38": (mat("livC_body", (0.1, 0.12, 0.2), 0.45), mat("livC_band", (0.85, 0.85, 0.82), 0.45)),
}

# ---------------------------------------------------------------- locomotives (gray-box, real dimensions)
# Each: length over couplers, truck centres, axles per truck, deck height, nose / cab / hood heights
GSPEC = {
    "sd70ace": dict(L=74.25 * FT, tc=60.08 * FT, axles=3, wb=13.5 * FT, deck=72.5 * IN, w=10.25 * FT,
                    nose_len=1.55, nose_top=3.25, nose_w=2.95, cab_len=2.67, cab_top=183 * IN, hood_top=4.45,
                    hood_w=2.4, rad_len=6.5, rad_w=2.95, rad_top=4.6),
    "es44ac": dict(L=73.17 * FT, tc=53.0 * FT, axles=3, wb=13.17 * FT, deck=72.0 * IN, w=10.25 * FT,
                   nose_len=1.55, nose_top=3.3, nose_w=2.95, cab_len=2.55, cab_top=4.66, hood_top=4.5,
                   hood_w=2.5, rad_len=4.2, rad_w=3.1, rad_top=4.7, wings=True),
    "gp38": dict(L=59.17 * FT, tc=34.0 * FT, axles=2, wb=9.0 * FT, deck=61 * IN, w=10.0 * FT,
                 nose_len=2.95, nose_top=3.35, nose_w=1.75, cab_len=2.1, cab_top=4.5, hood_top=3.85,
                 hood_w=1.8, rad_len=3.0, rad_w=1.8, rad_top=3.9),
}


def locomotive(kind, at, heading_deg):
    """Front of the locomotive faces along +local Y, rotated by heading about Z, centred at `at` (rail top)."""
    s = GSPEC[kind]
    body, band = LIV[kind]
    e = bpy.data.objects.new(kind, None)
    scene.collection.objects.link(e)
    e.location = at
    e.rotation_euler.z = math.radians(heading_deg)
    L = s["L"]
    d = s["deck"]
    yf = L / 2 - 0.45                      # front of the deck (pilot)
    # underframe, deck, pilots
    box(kind + "_frame", (s["w"] - 0.2, L - 0.6, 0.35), (0, 0, d - 0.22), BLACK, e)
    box(kind + "_deck", (s["w"], L - 0.9, 0.08), (0, 0, d), band, e)
    for sy in (1, -1):
        box(kind + "_pilot%d" % sy, (s["w"] - 0.3, 0.5, 0.9), (0, sy * (L / 2 - 0.5), d - 0.55), body, e)
        box(kind + "_coupler%d" % sy, (0.3, 0.6, 0.3), (0, sy * (L / 2 - 0.1), 0.9), BLACK, e)
    # trucks, wheels, fuel tank
    for sy in (1, -1):
        tcy = sy * s["tc"] / 2
        box(kind + "_truck%d" % sy, (2.4, s["wb"] + 1.2, 0.65), (0, tcy, 0.75), TRUCK, e)
        n = s["axles"]
        for k in range(n):
            ay = tcy + (k - (n - 1) / 2) * (s["wb"] / (n - 1))
            for sx in (1, -1):
                cyl(kind + "_wheel", 0.53, 0.14, (sx * 0.75, ay, 0.53), STEEL_G, e)
    tank_len = s["tc"] - s["wb"] - 2.4
    box(kind + "_tank", (2.6, tank_len, 1.0), (0, 0, d - 0.85), BLACK, e)
    # short hood (nose)
    cab_front = yf - 0.7 - s["nose_len"]
    box(kind + "_nose", (s["nose_w"], s["nose_len"], s["nose_top"] - d), (0, cab_front + s["nose_len"] / 2, (s["nose_top"] + d) / 2), body, e)
    # cab with windows
    cw = s["w"] - 0.15
    cb = cab_front - s["cab_len"]
    box(kind + "_cab", (cw, s["cab_len"], s["cab_top"] - d), (0, cb + s["cab_len"] / 2, (s["cab_top"] + d) / 2), body, e)
    box(kind + "_cabroof", (cw + 0.06, s["cab_len"] + 0.1, 0.08), (0, cb + s["cab_len"] / 2, s["cab_top"]), body, e)
    for sx in (1, -1):
        box(kind + "_wsh%d" % sx, (cw / 2 - 0.35, 0.05, 0.55), (sx * cw / 4, cab_front + 0.01, s["cab_top"] - 0.75), GLASS, e)
        box(kind + "_sidewin%d" % sx, (0.05, s["cab_len"] * 0.7, 0.6), (sx * (cw / 2 + 0.01), cb + s["cab_len"] * 0.5, s["cab_top"] - 0.8), GLASS, e)
    # long hood + radiator section at the rear
    hood_front = cb - 0.1
    hood_rear = -L / 2 + 0.75
    rad_front = hood_rear + s["rad_len"]
    box(kind + "_hood", (s["hood_w"], rad_front - hood_front, s["hood_top"] - d), (0, (rad_front + hood_front) / 2, (s["hood_top"] + d) / 2), body, e)
    box(kind + "_rad", (s["rad_w"], s["rad_len"], s["rad_top"] - d), (0, hood_rear + s["rad_len"] / 2, (s["rad_top"] + d) / 2), body, e)
    if s.get("wings"):
        for sx in (1, -1):   # GE radiator wings flaring out at the top of the rear hood
            box(kind + "_wing%d" % sx, (0.35, s["rad_len"] - 0.4, 0.9), (sx * (s["rad_w"] / 2 + 0.12), hood_rear + s["rad_len"] / 2, s["rad_top"] - 0.5), body, e)
    # stripe along the body
    for sx in (1, -1):
        box(kind + "_stripe%d" % sx, (0.02, rad_front - hood_front, 0.18), (sx * (s["hood_w"] / 2 + 0.01), (rad_front + hood_front) / 2, d + 0.65), band, e)
    # handrails (top rail) along the deck
    for sx in (1, -1):
        box(kind + "_rail%d" % sx, (0.04, L - 2.2, 0.04), (sx * (s["w"] / 2 - 0.05), 0, d + 0.95), YEL, e)
    return e


# ---------------------------------------------------------------- track and structures
def track(name, start, end, z, ballast=True):
    """Straight track from start to end (x, y) at rail-top height z."""
    a, b = Vector((*start, 0)), Vector((*end, 0))
    dv = b - a
    L = dv.length
    ang = math.atan2(dv.y, dv.x) - math.pi / 2
    mid = (a + b) / 2
    if ballast:
        box(name + "_ballast", (4.2, L, 0.5), (mid.x, mid.y, z - 0.47), BALLAST, rot_z=ang)
    n = int(L / 0.6)
    bpy.ops.mesh.primitive_cube_add(size=1)
    t = bpy.context.object
    t.name = name + "_ties"
    t.scale = (2.6, 0.22, 0.16)
    t.data.materials.append(TIE)
    arr = t.modifiers.new("arr", "ARRAY")
    arr.count = n
    arr.relative_offset_displace = (0, 0.6 / 0.22, 0)
    t.rotation_euler.z = ang
    t.location = a + Vector((0, 0, z - 0.2)) + Vector((-math.sin(ang), math.cos(ang), 0)) * 0.11
    for sx in (-0.72, 0.72):
        off = Vector((math.cos(ang), math.sin(ang), 0)) * sx
        box(name + "_rail", (0.075, L, 0.17), (mid.x + off.x, mid.y + off.y, z - 0.085), RAIL, rot_z=ang)
        box(name + "_railhead", (0.07, L, 0.012), (mid.x + off.x, mid.y + off.y, z), mat("railhead", (0.7, 0.68, 0.65), 0.25, 1.0), rot_z=ang)


# level 1: at grade in a cut, running toward the camera
Z1 = 0.0
track("low", (0, -60), (0, 80), Z1)
box("ground", (300, 300, 1), (0, 0, -1.0), GROUND)
box("cut_wall_l", (0.8, 140, 4.0), (-4.4, 10, 1.5), CONC)                 # retaining wall on the left
box("cut_bank_l", (14, 140, 4.0), (-11.8, 10, 1.5), GROUND)

# level 2: deck girder bridge crossing over the low track
Z2 = 7.4
ANG2 = math.radians(14)              # bridge runs across, rising slightly toward the right in the picture


def along(ang, x, y0=0.0):
    return Vector((math.cos(ang) * x, y0 + math.sin(ang) * x, 0))


mid2 = Vector((0, 14, 0))
for k in range(-1, 2):
    p = mid2 + along(ANG2, k * 18)
    box("bridge2_girder", (19, 1.0, 1.6), (p.x, p.y - 2.0, Z2 - 1.3), STEEL, rot_z=ANG2)
    box("bridge2_girder", (19, 1.0, 1.6), (p.x, p.y + 2.0, Z2 - 1.3), STEEL, rot_z=ANG2)
    box("bridge2_deck", (19, 5.2, 0.5), (p.x, p.y, Z2 - 0.5), CONC, rot_z=ANG2)
for k in range(-1, 2):
    for sy in (-1, 1):
        for j in range(12):
            q = mid2 + along(ANG2, k * 18 - 8.6 + j * 1.6) + Vector((-math.sin(ANG2), math.cos(ANG2), 0)) * sy * 2.55
            box("stiffener", (0.12, 0.1, 1.5), (q.x, q.y, Z2 - 1.3), STEEL, rot_z=ANG2)
        q = mid2 + along(ANG2, k * 18) + Vector((-math.sin(ANG2), math.cos(ANG2), 0)) * sy * 2.52
        box("flange_top", (19, 0.45, 0.06), (q.x, q.y, Z2 - 0.52), STEEL, rot_z=ANG2)
        box("flange_bot", (19, 0.45, 0.06), (q.x, q.y, Z2 - 2.08), STEEL, rot_z=ANG2)
for x in (-9.5, 9.5):
    p = mid2 + along(ANG2, x)
    box("bridge2_pier", (1.4, 5.5, Z2 - 1.8), (p.x, p.y, (Z2 - 1.8) / 2 - 0.5), CONC, rot_z=ANG2)
a2 = mid2 + along(ANG2, -40)
b2 = mid2 + along(ANG2, 40)
track("mid", (a2.x, a2.y), (b2.x, b2.y), Z2, ballast=True)
for sx in (-1, 1):   # walkway railing on the bridge
    for k in range(-1, 2):
        p = mid2 + along(ANG2, k * 18) + Vector((-math.sin(ANG2), math.cos(ANG2), 0)) * sx * 2.6
        box("bridge2_handrail", (19, 0.06, 0.06), (p.x, p.y, Z2 + 1.0), STEEL_G, rot_z=ANG2)

# level 3: high steel viaduct on bents, behind and above
Z3 = 13.0
ANG3 = math.radians(98)               # runs alongside the low track, drifting slightly apart toward the camera
mid3 = Vector((9.5, 14, 0))
for k in range(-2, 3):
    p = mid3 + along(ANG3, k * 16)
    box("via_girder", (16.2, 0.8, 1.9), (p.x, p.y - 1.9, Z3 - 1.5), STEEL_G, rot_z=ANG3)
    box("via_girder", (16.2, 0.8, 1.9), (p.x, p.y + 1.9, Z3 - 1.5), STEEL_G, rot_z=ANG3)
    box("via_deck", (16.2, 4.8, 0.45), (p.x, p.y, Z3 - 0.45), CONC, rot_z=ANG3)
    q = mid3 + along(ANG3, k * 16 + 8)
    for sy in (-1.9, 1.9):
        box("via_column", (0.7, 0.7, Z3 - 2.4), (q.x, q.y + sy, (Z3 - 2.4) / 2 - 0.5), STEEL_G, rot_z=ANG3)
    box("via_cap", (0.8, 5.0, 0.6), (q.x, q.y, Z3 - 2.6), STEEL_G, rot_z=ANG3)
    for zz in (3.0, 7.5):
        nrm = Vector((-math.sin(ANG3), math.cos(ANG3), 0))
        for sgn in (1, -1):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(q.x, q.y, zz))
            br = bpy.context.object
            br.scale = (0.12, 5.2, 0.14)
            br.rotation_euler = (sgn * math.radians(40), 0, ANG3 + math.pi / 2)
            br.data.materials.append(STEEL_G)
    box("via_tie", (0.25, 3.8, 0.25), (q.x, q.y, 5.2), STEEL_G, rot_z=ANG3 + math.pi / 2)
a3 = mid3 + along(ANG3, -50)
b3 = mid3 + along(ANG3, 50)
track("high", (a3.x, a3.y), (b3.x, b3.y), Z3, ballast=True)

# ---------------------------------------------------------------- the three locomotives
# low: GP38-2 coming toward the camera; mid: SD70ACe heading left; high: ES44AC heading left
def place(kind, liv, at, heading):
    e = build_loco(kind, LIVERIES[liv])
    e.location = at
    e.rotation_euler.z = math.radians(heading)
    return e


place("gp38", "c", (0, -9.0, Z1), 180)
p2 = mid2 + along(ANG2, -2.0)
place("sd70ace", "a", (p2.x, p2.y, Z2), math.degrees(ANG2) + 90)
p3 = mid3 + along(ANG3, 10.0)
place("es44ac", "b", (p3.x, p3.y, Z3), math.degrees(ANG3) + 90)
HOP = paint("hopper_gray", (0.42, 0.4, 0.37), 0.5, 0.8)
HM = base_mats()


def hopper(at, rot):
    e = bpy.data.objects.new("hopper", None)
    scene.collection.objects.link(e)
    e.location = at
    e.rotation_euler.z = rot
    L = 16.0
    B("hop_body", (3.1, L - 1.4, 2.6), (0, 0, 2.95), HOP, e, 0.05)
    B("hop_roof", (2.6, L - 1.6, 0.25), (0, 0, 4.35), HOP, e, 0.08)
    for k in range(-6, 7):
        for sx in (1, -1):
            B("hop_rib", (0.06, 0.12, 2.5), (sx * 1.58, k * 1.15, 2.95), HOP, e, 0.01)
    for k in (-1, 0, 1):
        P("hop_bay", [(k * 4.3 - 1.6, 1.65), (k * 4.3 + 1.6, 1.65), (k * 4.3 + 0.4, 0.75), (k * 4.3 - 0.4, 0.75)], -1.4, 1.4, HOP, e, 0.02)
    for sg in (1, -1):
        truck(e, HM, "hop_truck", sg * 6.0, 2, 1.73, "gp38")
        B("hop_end", (2.9, 0.5, 0.4), (0, sg * (L / 2 - 0.4), 1.2), HM["frame"], e, 0.02)


# a few hoppers trailing behind the high and mid units
for k in range(1, 4):
    for (mid, ang, z, off) in ((mid3, ANG3, Z3, 10.0), (mid2, ANG2, Z2, -2.0)):
        p = mid + along(ang, off + 11.4 + 2.5 + (k - 1) * 16.5 + 8.2)
        hopper((p.x, p.y, z), ang + math.pi / 2)

import random
random.seed(7)
BRICK = []
for k, (c1, c2) in enumerate((((0.32, 0.09, 0.05), (0.22, 0.07, 0.04)), ((0.45, 0.4, 0.32), (0.34, 0.3, 0.24)), ((0.26, 0.15, 0.1), (0.17, 0.1, 0.07)))):
    m = bpy.data.materials.new("facade%d" % k)
    m.use_nodes = True
    nt = m.node_tree
    bb = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = type("o", (), {"outputs": {"Object": geo.outputs["Position"]}})
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (0.015, 0.02, 0.03, 1)     # mortar = windows
    br.inputs["Scale"].default_value = 0.3
    br.inputs["Mortar Size"].default_value = 0.35
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 0.8
    br.offset = 0.0
    sx_ = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sx_.inputs[0])
    ad_ = nt.nodes.new("ShaderNodeMath")
    nt.links.new(sx_.outputs["X"], ad_.inputs[0])
    nt.links.new(sx_.outputs["Y"], ad_.inputs[1])
    cb_ = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(ad_.outputs[0], cb_.inputs["X"])
    nt.links.new(sx_.outputs["Z"], cb_.inputs["Y"])
    nt.links.new(cb_.outputs[0], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bb.inputs["Base Color"])
    bb.inputs["Roughness"].default_value = 0.8
    BRICK.append(m)
# Richmond layout (camera looks west): downtown skyline far off ahead and to the right (west/northwest),
# low brick warehouses close on the right (north), floodwall and trees on the river side (left, south)
HAZE = []
for k, c in enumerate(((0.52, 0.56, 0.62), (0.46, 0.5, 0.57), (0.58, 0.6, 0.63))):
    m = bpy.data.materials.new("distant%d" % k)
    m.use_nodes = True
    nt = m.node_tree
    bb = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*c, 1)
    br.inputs["Color2"].default_value = (c[0] * 0.93, c[1] * 0.93, c[2] * 0.95, 1)
    br.inputs["Mortar"].default_value = (c[0] * 0.7, c[1] * 0.72, c[2] * 0.78, 1)
    br.inputs["Scale"].default_value = 0.28
    br.inputs["Mortar Size"].default_value = 0.4
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 0.9
    sx_ = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sx_.inputs[0])
    ad_ = nt.nodes.new("ShaderNodeMath")
    nt.links.new(sx_.outputs["X"], ad_.inputs[0])
    nt.links.new(sx_.outputs["Y"], ad_.inputs[1])
    cb_ = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(ad_.outputs[0], cb_.inputs["X"])
    nt.links.new(sx_.outputs["Z"], cb_.inputs["Y"])
    nt.links.new(cb_.outputs[0], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bb.inputs["Base Color"])
    bb.inputs["Roughness"].default_value = 0.5
    HAZE.append(m)
for i in range(22):     # downtown towers, 350-700 m away, ahead and right
    x = random.uniform(-40, 260)
    y = random.uniform(380, 700)
    h = random.uniform(35, 125) * (1.0 if x > 20 else 0.6)
    w = random.uniform(18, 38)
    box("tower", (w, random.uniform(18, 34), h), (x, y, h / 2 - 0.5), random.choice(HAZE))
for i in range(14):     # brick warehouses on the right (north side), 3-6 storeys
    x = random.uniform(40, 120)
    y = random.uniform(10, 200)
    h = random.uniform(9, 18)
    box("warehouse", (random.uniform(16, 30), random.uniform(18, 36), h), (x, y, h / 2 - 0.5), random.choice(BRICK))
# floodwall along the river side, with a line of trees beyond it on the left
box("floodwall", (1.0, 220, 4.5), (-24, 30, 1.75), CONC)
TREE = stained("tree_leaves", (0.03, 0.06, 0.02), (0.08, 0.12, 0.04), 3.0, 0.9, 0.0, False, 1.0)
for i in range(70):
    x = random.uniform(-80, -27)
    y = random.uniform(-40, 260)
    r = random.uniform(2.5, 5)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, r * 1.1 + 1))
    o = bpy.context.object
    o.data.materials.append(TREE)
    d = o.modifiers.new("d", "DISPLACE")
    d.strength = r * 0.35
    d.texture = bpy.data.textures.get("leafnz") or bpy.data.textures.new("leafnz", "CLOUDS")
    d.texture.noise_scale = 1.2
POLE = stained("pole_wood", (0.12, 0.09, 0.06), (0.2, 0.16, 0.12), 2.0, 0.9, 0.0, False, 0.4)
for k in range(5):
    y = -14 + k * 18
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=12, location=(-7.2, y, 5.5))
    bpy.context.object.data.materials.append(POLE)
    box("crossarm", (2.4, 0.12, 0.12), (-7.2, y, 10.8), POLE)
for k in range(1, 5):
    cu = bpy.data.curves.new("wire", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.012
    sp = cu.splines.new("POLY")
    sp.points.add(2)
    y0 = -32 + k * 18
    for i, (yy, sag) in enumerate(((y0, 0.0), (y0 + 9, -0.45), (y0 + 18, 0.0))):
        sp.points[i].co = (-6.4, yy, 10.85 + sag, 1)
    o = bpy.data.objects.new("wire", cu)
    scene.collection.objects.link(o)
    o.data.materials.append(mat("wire", (0.02, 0.02, 0.02), 0.5))
SCRUB = stained("scrub", (0.08, 0.1, 0.03), (0.16, 0.15, 0.05), 3.0, 0.9, 0.0, False, 0.8)
for i in range(60):
    x = random.choice((random.uniform(-16, -5.5), random.uniform(3.2, 30)))
    y = random.uniform(-40, 70)
    if 3.2 < x < 15 and -40 < y < 60 and random.random() < 0.5:
        continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(0.4, 1.6), location=(x, y, random.uniform(-0.3, 0.3)))
    o = bpy.context.object
    o.scale.z = random.uniform(0.4, 0.9)
    o.data.materials.append(SCRUB)
    d = o.modifiers.new("d", "DISPLACE")
    d.strength = 0.4
    d.texture = bpy.data.textures.new("n", "CLOUDS")
# gravel apron along the low track, cinders between
box("apron", (12, 140, 0.2), (0, 10, -0.55), BALLAST)

# ---------------------------------------------------------------- light, sky, camera
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexSky")
try:
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(32)
    sky.sun_rotation = math.radians(215)
    sky.air_density = 1.0
    sky.dust_density = 0.6
except Exception:
    pass
world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.22
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 2.5
sun.angle = math.radians(1.5)
sun.color = (1.0, 0.88, 0.72)
so = bpy.data.objects.new("sun", sun)
scene.collection.objects.link(so)
so.rotation_euler = (math.radians(58), 0, math.radians(-35))

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 28
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
cam.location = (-6.8, -34.0, 11.5)
look = Vector((2.5, 6.0, 5.6))
d = look - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
if CYCLES:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(__import__("os").environ.get("SAMPLES", "64"))
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU"
    scene.render.resolution_percentage = int(__import__("os").environ.get("PCT", "100"))
else:
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
scene.view_settings.view_transform = "AgX" if "AgX" in [v.identifier for v in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.render.filepath = OUT
import os
if os.environ.get("NORENDER"):
    dg = bpy.context.evaluated_depsgraph_get()
    for pt in ((15, 10), (25, 0), (-12, 0), (8, -10)):
        hit = scene.ray_cast(dg, (pt[0], pt[1], 60), (0, 0, -1))
        print("RAY", pt, hit[0], hit[4].name if hit[4] else None, hit[4].active_material.name if hit[4] and hit[4].active_material else None, round(hit[1].z, 2) if hit[0] else None)
    from mathutils import Vector as V
    for o in scene.objects:
        if o.type == "MESH":
            bb = [o.matrix_world @ V(c) for c in o.bound_box]
            mn = [min(v[i] for v in bb) for i in range(3)]; mx = [max(v[i] for v in bb) for i in range(3)]
            if mn[1] < -15 and mx[1] > -25 and mx[2] > 1.0:
                print("HIT", o.name, [round(x,1) for x in mn], [round(x,1) for x in mx])
    sys.exit(0)
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)

