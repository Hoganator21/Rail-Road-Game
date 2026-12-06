"""Diesel Shop bay: an old, well-kept engine house with the locomotive pulled in over the pit.
python dieselshop.py -- KIND OUT_PREFIX [shot,shot,...]   (SAMPLES / PCT env vars)
Shots: hero, wheel, high, side, cab
Frame: rail top z=0, locomotive centred at y=0 facing +Y, x lateral."""
import bpy, math, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
kind, out = a[0], a[1]
shots = a[2].split(",") if len(a) > 2 else ["hero", "wheel", "high", "side"]
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open("/home/claude/cabdesign/exteriors.py").read())
scene = bpy.context.scene
loco = build_loco(kind, LIVERIES["s8"])
L = SPEC[kind]["L"]

BX = 9.5          # half width of the bay (inside walls)
Y0, Y1 = -26.0, 24.0
H = 11.0          # eaves height


def wpos(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return tc.outputs["Object"] if False else nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]


def concrete(name, c0, c1, stains=0.6, rough=(0.55, 0.85), scale=0.35, oil=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    p = wpos(nt)
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 10
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 9.0; n2.inputs["Detail"].default_value = 6
    nt.links.new(p, n1.inputs["Vector"]); nt.links.new(p, n2.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "FLOAT"; mix.inputs[0].default_value = 0.35
    nt.links.new(n1.outputs["Fac"], mix.inputs[2]); nt.links.new(n2.outputs["Fac"], mix.inputs[3])
    nt.links.new(mix.outputs[0], cr.inputs["Fac"])
    col = cr.outputs["Color"]
    rgh = nt.nodes.new("ShaderNodeMapRange"); rgh.inputs["To Min"].default_value = rough[0]; rgh.inputs["To Max"].default_value = rough[1]
    nt.links.new(n2.outputs["Fac"], rgh.inputs["Value"])
    r_out = rgh.outputs["Result"]
    if oil:
        # dark glossy oil and fuel stains, heavier near the track
        v = nt.nodes.new("ShaderNodeTexNoise"); v.inputs["Scale"].default_value = 0.9; v.inputs["Detail"].default_value = 4
        nt.links.new(p, v.inputs["Vector"])
        sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(p, sx.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(sx.outputs["X"], ab.inputs[0])
        near = nt.nodes.new("ShaderNodeMapRange"); near.inputs["From Min"].default_value = 1.0; near.inputs["From Max"].default_value = 4.0
        near.inputs["To Min"].default_value = 0.0; near.inputs["To Max"].default_value = 0.22
        nt.links.new(ab.outputs[0], near.inputs["Value"])
        add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
        nt.links.new(v.outputs["Fac"], add.inputs[0]); nt.links.new(near.outputs["Result"], add.inputs[1])
        st = nt.nodes.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.42 * stains + 0.2; st.inputs["From Max"].default_value = 0.30 * stains + 0.2
        nt.links.new(add.outputs[0], st.inputs["Value"])
        mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"
        mc.inputs[7].default_value = (c0[0] * 0.35, c0[1] * 0.33, c0[2] * 0.3, 1)
        nt.links.new(st.outputs["Result"], mc.inputs[0]); nt.links.new(col, mc.inputs[6])
        col = mc.outputs[2]
        mr = nt.nodes.new("ShaderNodeMix"); mr.data_type = "FLOAT"; mr.inputs[3].default_value = 0.22
        nt.links.new(st.outputs["Result"], mr.inputs[0]); nt.links.new(r_out, mr.inputs[2])
        r_out = mr.outputs[0]
    nt.links.new(col, b.inputs["Base Color"]); nt.links.new(r_out, b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def brick(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    p = wpos(nt)
    # map (x+y, z) so the bricks run along either wall
    sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(p, sx.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(sx.outputs["X"], ad.inputs[0]); nt.links.new(sx.outputs["Y"], ad.inputs[1])
    cv = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(ad.outputs[0], cv.inputs["X"]); nt.links.new(sx.outputs["Z"], cv.inputs["Y"])
    bt = nt.nodes.new("ShaderNodeTexBrick")
    bt.inputs["Scale"].default_value = 1.0
    bt.inputs["Brick Width"].default_value = 0.22; bt.inputs["Row Height"].default_value = 0.075
    bt.inputs["Mortar Size"].default_value = 0.008
    bt.inputs["Color1"].default_value = (0.24, 0.085, 0.05, 1); bt.inputs["Color2"].default_value = (0.16, 0.06, 0.04, 1)
    bt.inputs["Mortar"].default_value = (0.3, 0.27, 0.23, 1)
    nt.links.new(cv.outputs[0], bt.inputs["Vector"])
    # soot and grime rising from the floor
    gz = nt.nodes.new("ShaderNodeMapRange"); gz.inputs["From Min"].default_value = 0.0; gz.inputs["From Max"].default_value = 1.6
    gz.inputs["To Min"].default_value = 0.55; gz.inputs["To Max"].default_value = 0.0
    nt.links.new(sx.outputs["Z"], gz.inputs["Value"])
    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"; mc.inputs[7].default_value = (0.04, 0.035, 0.03, 1)
    nt.links.new(gz.outputs["Result"], mc.inputs[0]); nt.links.new(bt.outputs["Color"], mc.inputs[6])
    nt.links.new(mc.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.invert = True
    nt.links.new(bt.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def corrugated(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    p = wpos(nt)
    sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(p, sx.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(sx.outputs["X"], ad.inputs[0]); nt.links.new(sx.outputs["Y"], ad.inputs[1])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.0
    wv.wave_profile = "SIN"
    cv = nt.nodes.new("ShaderNodeCombineXYZ"); mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 2.6
    nt.links.new(ad.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], cv.inputs["X"])
    nt.links.new(cv.outputs[0], wv.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.8; nz.inputs["Detail"].default_value = 8
    nt.links.new(p, nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.4; cr.color_ramp.elements[0].color = (*rgb, 1)
    cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (0.2, 0.11, 0.06, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6; b.inputs["Metallic"].default_value = 0.5
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nt.links.new(wv.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (x1 - x0, y1 - y0, z1 - z0)
    bpy.ops.object.transform_apply(scale=True)
    if rot:
        o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    o.data.materials.append(mat)
    return o


def cyl(name, r, z0, z1, x, y, mat, verts=20, axis="z"):
    if axis == "z":
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=z1 - z0, vertices=verts, location=(x, y, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def tube(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, pt in enumerate(pts):
        sp.points[i].co = (*pt, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def text(body, loc, size, mat, rot=(math.radians(90), 0, 0), align="CENTER", font=LETTER_FONT):
    bpy.ops.object.text_add(location=loc)
    t = bpy.context.object
    t.data.body = body
    t.data.font = bpy.data.fonts.load(font, check_existing=True)
    t.data.size = size
    t.data.align_x = align; t.data.align_y = "CENTER"
    t.data.extrude = 0.003
    t.rotation_euler = rot
    t.data.materials.append(mat)
    return t


# ---------------------------------------------------------------- materials
floor = concrete("floor", (0.17, 0.162, 0.15), (0.27, 0.255, 0.235), stains=0.9)
pitc = concrete("pit", (0.16, 0.155, 0.145), (0.25, 0.24, 0.22), stains=1.0, scale=0.8)
wallc = concrete("wallconc", (0.2, 0.195, 0.185), (0.3, 0.29, 0.27), stains=0.3, oil=False)
bricks = brick("brick")
tin = corrugated("tin", (0.32, 0.33, 0.31))
roofm = corrugated("roof", (0.2, 0.2, 0.19))
steel_green = paint("shop_green", (0.17, 0.24, 0.2), 0.55, 0.75, 0.05)       # faded engine-house green
yel = paint("worn_yellow", (0.8, 0.58, 0.05), 0.5, 0.85, 0.05)
yel_floor = plain("floor_yellow", (0.62, 0.46, 0.06), 0.6)
white_floor = plain("floor_white", (0.62, 0.6, 0.55), 0.65)
redbox = paint("toolbox_red", (0.5, 0.04, 0.03), 0.25, 0.2, 0.6)
blue = paint("blue_flag", (0.03, 0.12, 0.5), 0.45, 0.2, 0.1)
drum_b = paint("drum_blue", (0.05, 0.12, 0.3), 0.45, 0.6, 0.1)
drum_k = paint("drum_black", (0.03, 0.03, 0.03), 0.5, 0.6, 0.1)
pallet_y = paint("spill_pallet", (0.75, 0.55, 0.03), 0.6, 0.5, 0.0)
blk = plain("black2", (0.02, 0.02, 0.02), 0.6)
chrome = plain("chrome2", (0.8, 0.8, 0.78), 0.18, 1.0)
wood = plain("wood_bench", (0.26, 0.16, 0.09), 0.75)
glass = plain("window_glass", (0.35, 0.34, 0.28), 0.5, trans=0.35)
lampm = plain("highbay_lamp", (1.0, 0.86, 0.66), 0.4, emit=25.0)
signm = plain("sign_white", (0.88, 0.86, 0.8), 0.5)
rail = plain("rail_head", (0.5, 0.48, 0.45), 0.3, 1.0)

# ---------------------------------------------------------------- floor, pit and rails
PIT = 0.6
box("floorL", -BX, -PIT, Y0, Y1, -0.4, 0.0, floor)
box("floorR", PIT, BX, Y0, Y1, -0.4, 0.0, floor)
box("pitfloor", -PIT, PIT, Y0 + 3, Y1 - 3, -1.6, -1.5, pitc)
box("pitend_a", -PIT, PIT, Y0, Y0 + 3, -0.4, 0.0, floor)
box("pitend_b", -PIT, PIT, Y1 - 3, Y1, -0.4, 0.0, floor)
for sx in (-1, 1):
    box("pitwall", sx * PIT - 0.02, sx * PIT + 0.02, Y0 + 3, Y1 - 3, -1.6, -0.4, pitc)
    # rails: on the pit edges, head just proud of the floor
    box("rail", sx * 0.7175 - 0.037, sx * 0.7175 + 0.037, Y0, Y1, -0.16, 0.0, rail)
    # yellow pit-edge safety stripe and white walkway lines
    box("pitstripe", sx * 1.0 - 0.08, sx * 1.0 + 0.08, Y0 + 3, Y1 - 3, 0.0, 0.002, yel_floor)
    box("walkline", sx * 5.2 - 0.05, sx * 5.2 + 0.05, Y0, Y1, 0.0, 0.002, white_floor)
# pit lights, recessed in the pit walls
for y in range(int(Y0 + 6), int(Y1 - 4), 4):
    for sx in (-1, 1):
        box("pitlamp", sx * (PIT - 0.04), sx * (PIT - 0.02), y - 0.2, y + 0.2, -0.95, -0.85, plain("pitlamp", (1, 0.9, 0.75), 0.4, emit=8.0))

# ---------------------------------------------------------------- building
for sx in (-1, 1):
    box("wall_brick", sx * BX, sx * (BX + 0.4), Y0, Y1, 0.0, 3.2, bricks)
    box("wall_cap", sx * (BX - 0.04), sx * (BX + 0.45), Y0, Y1, 3.2, 3.32, wallc)
    # upper wall: tin panels with a row of clerestory windows
    box("wall_tin_lo", sx * BX, sx * (BX + 0.2), Y0, Y1, 3.32, 6.4, tin)
    box("wall_tin_hi", sx * BX, sx * (BX + 0.2), Y0, Y1, 8.6, H, tin)
    y = Y0
    while y < Y1 - 0.1:
        box("mullion", sx * BX, sx * (BX + 0.2), y, y + 0.5, 6.4, 8.6, tin)
        box("window", sx * (BX + 0.08), sx * (BX + 0.1), y + 0.5, min(y + 6.0, Y1), 6.4, 8.6, glass)
        y += 6.0
# back wall with the big open door (daylight yard beyond), front wall behind the camera
box("backwall_a", -BX - 0.4, -2.6, Y0 - 0.4, Y0, 0.0, H, wallc)
box("backwall_b", 2.6, BX + 0.4, Y0 - 0.4, Y0, 0.0, H, wallc)
box("backwall_top", -2.6, 2.6, Y0 - 0.4, Y0, 6.2, H, wallc)
box("door_header", -2.8, 2.8, Y0 - 0.05, Y0 + 0.1, 6.0, 6.4, steel_green)
box("door_roll", -2.6, 2.6, Y0 - 0.3, Y0 + 0.05, 6.0, 6.2, tin)
box("frontwall", -BX - 0.4, BX + 0.4, Y1, Y1 + 0.4, 0.0, H, wallc)
# roof
box("roof", -BX - 0.6, BX + 0.6, Y0 - 0.6, Y1 + 0.6, H + 1.6, H + 1.75, roofm)
# columns, trusses, crane runway
for y in range(int(Y0), int(Y1) + 1, 6):
    for sx in (-1, 1):
        x = sx * (BX - 0.25)
        box("col_web", x - 0.02, x + 0.02, y - 0.2, y + 0.2, 0.0, H + 1.6, steel_green)
        box("col_fl1", x - 0.2, x + 0.2, y - 0.2, y - 0.17, 0.0, H + 1.6, steel_green)
        box("col_fl2", x - 0.2, x + 0.2, y + 0.17, y + 0.2, 0.0, H + 1.6, steel_green)
        # yellow-and-black guard post at the column foot
        box("guard", x - 0.3 * sx, x - 0.1 * sx, y - 0.25, y + 0.25, 0.0, 1.0, yel, 0.02)
    box("truss_bot", -BX, BX, y - 0.08, y + 0.08, H + 0.3, H + 0.45, steel_green)
    box("truss_top", -BX, BX, y - 0.08, y + 0.08, H + 1.4, H + 1.55, steel_green)
    for i in range(11):
        xx = -BX + i * (2 * BX / 10)
        box("truss_v", xx - 0.04, xx + 0.04, y - 0.05, y + 0.05, H + 0.45, H + 1.4, steel_green)
for sx in (-1, 1):
    box("runway", sx * (BX - 0.85), sx * (BX - 0.45), Y0, Y1, 8.6, 9.0, steel_green)
# overhead bridge crane, parked over the long hood
CY = -6.0
box("crane_g1", -BX + 0.4, BX - 0.4, CY - 0.75, CY - 0.45, 9.0, 9.9, yel)
box("crane_g2", -BX + 0.4, BX - 0.4, CY + 0.45, CY + 0.75, 9.0, 9.9, yel)
box("crane_trolley", -1.0, 1.0, CY - 0.9, CY + 0.9, 9.9, 10.5, yel, 0.03)
box("crane_hoist", -0.4, 0.4, CY - 0.35, CY + 0.35, 8.4, 9.0, blk, 0.03)
tube("crane_rope", [(0, CY, 8.4), (0, CY, 7.0)], 0.012, chrome)
box("crane_block", -0.18, 0.18, CY - 0.12, CY + 0.12, 6.6, 7.0, yel, 0.02)
text("10 TON", (0, CY - 0.77, 9.45), 0.42, plain("crane_txt", (0.03, 0.03, 0.03), 0.6), rot=(math.radians(90), 0, math.radians(180)))
# high-bay pendant lamps (and their light)
for y in range(int(Y0) + 3, int(Y1), 6):
    for x in (-4.5, 4.5):
        tube("lamp_cord", [(x, y, H + 0.3), (x, y, 9.3)], 0.01, blk)
        bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.12, depth=0.45, vertices=24, location=(x, y, 9.1))
        sh = bpy.context.object; sh.data.materials.append(steel_green); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_circle_add(radius=0.36, fill_type="NGON", location=(x, y, 8.87))
        bpy.context.object.data.materials.append(lampm)
        Ld = bpy.data.lights.new("hb", "SPOT"); Ld.energy = 650; Ld.spot_size = math.radians(85); Ld.spot_blend = 0.75
        Ld.color = (1.0, 0.86, 0.7); Ld.shadow_soft_size = 0.35
        lo = bpy.data.objects.new("hb", Ld); scene.collection.objects.link(lo); lo.location = (x, y, 8.8)

# ---------------------------------------------------------------- work platform (engineer side)
PX0, PX1, PZ = -3.55, -1.95, SPEC[kind]["deck"] - 0.05
deckm = grimy_metal("plat_grate", (0.12, 0.12, 0.115), 0.6, 0.7, 0.35)
box("platform", PX1 - (PX1 - PX0), PX1, -14, 14, PZ - 0.08, PZ, deckm)
box("platform_toe", PX1 - 0.02, PX1, -14, 14, PZ, PZ + 0.1, yel)
for y in range(-14, 15, 4):
    box("plat_leg", PX0 + 0.05, PX0 + 0.15, y - 0.05, y + 0.05, 0.0, PZ - 0.08, steel_green)
    box("plat_leg", PX1 - 0.15, PX1 - 0.05, y - 0.05, y + 0.05, 0.0, PZ - 0.08, steel_green)
# guard rail on the outer edge, worn yellow, plus the stairs at the front
for y in range(-14, 15, 2):
    tube("post", [(PX0 + 0.05, y, PZ), (PX0 + 0.05, y, PZ + 1.07)], 0.024, yel)
tube("toprail", [(PX0 + 0.05, -14, PZ + 1.07), (PX0 + 0.05, 14, PZ + 1.07)], 0.026, yel)
tube("midrail", [(PX0 + 0.05, -14, PZ + 0.55), (PX0 + 0.05, 14, PZ + 0.55)], 0.022, yel)
for i in range(9):
    z = PZ - (i + 1) * (PZ / 9.0)
    yy = 14 + 0.26 * (i + 1)
    box("stair", PX0 + 0.05, PX1 - 0.05, yy - 0.14, yy + 0.14, z - 0.04, z, deckm)
for sx in (PX0 + 0.05, PX1 - 0.05):
    tube("stair_rail", [(sx, 14, PZ + 1.0), (sx, 14 + 0.26 * 9, 0.95)], 0.024, yel)
    box("stringer", sx - 0.03, sx + 0.03, 14, 14 + 0.26 * 9.5, 0.0, PZ, steel_green, rot=None)

# ---------------------------------------------------------------- tidy props
# blue flag on the rail in front of the engine: men at work, do not couple
FY = L / 2 + 3.2
tube("bf_pole", [(0.95, FY, 0.0), (0.95, FY, 1.35)], 0.02, chrome)
box("bf_sign", 0.68, 1.22, FY - 0.01, FY + 0.01, 0.95, 1.35, blue)
text("STOP", (0.95, FY + 0.016, 1.2), 0.13, signm, rot=(math.radians(90), 0, math.radians(180)))
text("MEN AT WORK", (0.95, FY + 0.016, 1.04), 0.06, signm, rot=(math.radians(90), 0, math.radians(180)))
box("bf_base", 0.8, 1.1, FY - 0.15, FY + 0.15, 0.0, 0.06, blue)
# rolling tool chest, closed and squared up against the column
TX, TY = BX - 1.0, 9.0
box("chest", TX - 0.35, TX + 0.35, TY - 0.8, TY + 0.8, 0.12, 1.1, redbox, 0.02)
for k in range(6):
    z = 0.22 + k * 0.15
    box("drawer_line", TX - 0.355, TX - 0.35, TY - 0.78, TY + 0.78, z, z + 0.008, blk)
    box("handle", TX - 0.375, TX - 0.36, TY - 0.5, TY + 0.5, z + 0.07, z + 0.09, chrome)
box("chest_top", TX - 0.37, TX + 0.37, TY - 0.82, TY + 0.82, 1.1, 1.14, blk, 0.01)
for dy in (-0.7, 0.7):
    cyl("caster", 0.05, 0.0, 0.12, TX, TY + dy, blk)
# drums on a yellow spill pallet, labels lined up
DX, DY = BX - 1.1, 1.8
box("spill_pallet", DX - 0.65, DX + 0.65, DY - 1.3, DY + 1.3, 0.0, 0.16, pallet_y, 0.02)
for i, (ox, oy) in enumerate([(-0.31, -0.62), (0.31, -0.62), (-0.31, 0.62), (0.31, 0.62)]):
    d = cyl("drum", 0.29, 0.16, 1.05, DX + ox, DY + oy, drum_b if i < 2 else drum_k, 32)
    for z in (0.45, 0.75):
        cyl("drum_hoop", 0.297, 0.16 + z, 0.18 + z, DX + ox, DY + oy, drum_b if i < 2 else drum_k, 32)
# workbench with a vise and a pegboard of outlined tools on the far wall
WX, WY = -BX + 0.5, 8.0
box("bench_top", WX - 0.4, WX + 0.4, WY - 1.5, WY + 1.5, 0.88, 0.95, wood, 0.01)
box("bench_shelf", WX - 0.38, WX + 0.38, WY - 1.45, WY + 1.45, 0.2, 0.24, steel_green)
for dy in (-1.4, 1.4):
    for dx in (-0.33, 0.33):
        box("bench_leg", WX + dx - 0.03, WX + dx + 0.03, WY + dy - 0.03, WY + dy + 0.03, 0.0, 0.88, steel_green)
box("vise", WX - 0.12, WX + 0.12, WY + 0.9, WY + 1.15, 0.95, 1.12, steel_green, 0.01)
box("pegboard", -BX + 0.02, -BX + 0.05, WY - 1.4, WY + 1.4, 1.15, 2.3, plain("pegboard", (0.55, 0.45, 0.3), 0.8))
for i in range(9):
    y = WY - 1.2 + i * 0.3
    box("tool", -BX + 0.05, -BX + 0.08, y - 0.03, y + 0.03, 1.35 + (i % 3) * 0.25, 1.7 + (i % 3) * 0.25, blk if i % 2 else chrome)
# fire extinguisher on a column
cyl("extinguisher", 0.09, 0.9, 1.45, BX - 0.55, 15.0, plain("ext_red", (0.6, 0.03, 0.02), 0.35))
box("ext_sign", BX - 0.48, BX - 0.45, 14.8, 15.2, 1.8, 2.2, plain("ext_sign", (0.6, 0.03, 0.02), 0.5))
# shop signs
box("safety_board", -BX + 0.02, -BX + 0.05, -4.0, 0.0, 3.6, 5.0, signm)
text("SAFETY FIRST", (-BX + 0.06, -2.0, 4.6), 0.38, plain("sign_green", (0.05, 0.3, 0.12), 0.5), rot=(math.radians(90), 0, math.radians(-90)))
text("DAYS WITHOUT A LOST-TIME INJURY: 412", (-BX + 0.06, -2.0, 4.05), 0.14, blk, rot=(math.radians(90), 0, math.radians(-90)))
text("S8 RICHMOND DIESEL SHOP", (0.0, Y0 + 0.06, 7.3), 0.6, plain("shop_name", (0.86, 0.66, 0.22), 0.5), rot=(math.radians(90), 0, 0))
# air hose reel on a column, hose coiled neatly
cyl("reel", 0.3, 1.5, 1.62, -BX + 0.6, -12.0, yel)
# wheel chocks and a bucket of rags... no, just chocks: it's a tidy shop
for sx in (1, -1):
    box("chock", sx * 0.72 - 0.05, sx * 0.72 + 0.05, L / 2 - 1.05, L / 2 - 0.75, 0.0, 0.12, yel, 0.02)

# ---------------------------------------------------------------- daylight beyond the door and through the windows
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
nt = w.node_tree
sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(-60)
nt.links.new(sky.outputs["Color"], nt.nodes["Background"].inputs["Color"])
nt.nodes["Background"].inputs["Strength"].default_value = 0.05
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 1.6; sun.angle = math.radians(1.0); sun.color = (1.0, 0.9, 0.78)
so = bpy.data.objects.new("sun", sun); scene.collection.objects.link(so)
so.rotation_euler = (math.radians(58), 0, math.radians(-118))
# outside yard: ballast, a string of hoppers and the sand tower silhouette, seen through the door
box("yard", -60, 60, -120, Y0 - 0.4, -0.4, -0.01, concrete("ballast", (0.3, 0.29, 0.27), (0.42, 0.4, 0.37), oil=False, scale=2.0))
for i in range(4):
    box("hopper", 4.0, 7.2, Y0 - 30 - i * 16.5, Y0 - 16 - i * 16.5, 0.9, 4.4, paint("hopper%d" % i, (0.25, 0.12, 0.07), 0.6, 0.8, 0.0))
box("sandtower", -14, -10, -70, -66, 0.0, 18, steel_green)
def area(name, loc, size, energy, color, target):
    Ld = bpy.data.lights.new(name, "AREA"); Ld.energy = energy; Ld.size = size; Ld.color = color
    o = bpy.data.objects.new(name, Ld); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("key", (6.5, L / 2 + 2.0, 5.5), 3.0, 1400, (1.0, 0.82, 0.62), (0.5, 3.0, 2.4))
area("rim", (-6.0, -L / 2 - 2.0, 6.0), 4.0, 1500, (0.7, 0.8, 1.0), (0, -2, 2.5))
area("side", (7.0, -4.0, 3.0), 5.0, 900, (1.0, 0.9, 0.8), (0, -4, 2.0))
# worklight stands at the key positions so the light has a believable source
for (lx, ly) in ((7.6, L / 2 - 2.5),):
    tube("wl_pole", [(lx, ly, 0.0), (lx, ly, 2.4)], 0.025, yel)
    box("wl_head", lx - 0.25, lx + 0.25, ly - 0.1, ly + 0.1, 2.35, 2.7, blk, 0.02)
    for ang in (0, 2.1, 4.2):
        tube("wl_leg", [(lx, ly, 0.5), (lx + 0.6 * math.cos(ang), ly + 0.6 * math.sin(ang), 0.0)], 0.018, yel)

# ---------------------------------------------------------------- cameras
CAMS = {
    # name: location, target, lens
    "hero": ((7.4, L / 2 + 8.5, 1.55), (-0.4, 2.0, 2.6), 26),
    "wheel": ((3.9, SPEC[kind]["tc"] / 2 + 3.6, 0.42), (1.3, SPEC[kind]["tc"] / 2 - 1.0, 0.85), 22),
    "high": ((-5.6, -L / 2 - 5.0, 8.4), (0.4, 1.0, 2.0), 24),
    "side": ((8.6, -2.0, 2.3), (0.0, 0.0, 2.3), 16),
    "cab": ((3.2, L / 2 - 1.0, 4.2), (0.6, L / 2 - 4.5, 3.6), 30),
}
scene.render.engine = "CYCLES"
scene.cycles.samples = int(os.environ.get("SAMPLES", "48"))
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transparent_max_bounces = 8
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = int(os.environ.get("PCT", "50"))
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))
for nm in shots:
    loc, tgt, lens = CAMS[nm]
    cd = bpy.data.cameras.new(nm); cd.lens = lens
    cam = bpy.data.objects.new(nm, cd); scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = "%s_%s.png" % (out, nm)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath, flush=True)
