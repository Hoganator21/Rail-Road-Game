"""Detailed locomotive exteriors: EMD SD70ACe, GE ES44AC, EMD GP38-2 at real dimensions.
Shared by the title scene (triple.py) and, later, the in-game exterior export.
Frame: metres, Blender z up, rail top at z = 0, locomotive centre at the origin, FRONT (short hood / cab end) toward +Y.
Usage from another script:  exec(open(".../exteriors.py").read()); build_loco("sd70ace", LIVERIES["a"])
"""
import bpy, bmesh, math
from mathutils import Vector

FT, IN = 0.3048, 0.0254
_xm = {}


# ---------------------------------------------------------------- materials (Cycles procedural, weathered)
def _bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def paint(name, rgb, rough=0.42, grime=0.55, clearcoat=0.25, low_rgb=None, split_z=None, ref=None):
    """Locomotive paint: base colour, darker road grime toward the bottom, dust settled on top faces,
    streaks, and roughness variation."""
    key = "paint_" + name
    if key in _xm:
        return _xm[key]
    lin = lambda c3: tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in c3)   # display -> linear
    rgb = lin(rgb)
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # grime: 1 near the bottom of the body, fading by ~2.6 m above the rail
    low = nt.nodes.new("ShaderNodeMapRange")
    low.inputs["From Min"].default_value = 3.2
    low.inputs["From Max"].default_value = 0.8
    nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.5
    nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    # vertical streaks running down from roof seams
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(low.outputs["Result"], mul.inputs[0])
    nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    streak = nt.nodes.new("ShaderNodeMath")
    streak.operation = "MULTIPLY"
    streak.inputs[1].default_value = 0.25
    nt.links.new(wave.outputs["Fac"], streak.inputs[0])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(mul.outputs[0], add.inputs[0])
    nt.links.new(streak.outputs[0], add.inputs[1])
    amt = nt.nodes.new("ShaderNodeMath")
    amt.operation = "MULTIPLY"
    amt.use_clamp = True
    amt.inputs[1].default_value = grime
    nt.links.new(add.outputs[0], amt.inputs[0])
    # cavity grime from ambient occlusion
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.25
    ao_inv = nt.nodes.new("ShaderNodeMath")
    ao_inv.operation = "SUBTRACT"
    ao_inv.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_inv.inputs[1])
    ao_amt = nt.nodes.new("ShaderNodeMath")
    ao_amt.operation = "MULTIPLY_ADD"
    ao_amt.use_clamp = True
    ao_amt.inputs[1].default_value = 0.6
    nt.links.new(ao_inv.outputs[0], ao_amt.inputs[0])
    nt.links.new(amt.outputs[0], ao_amt.inputs[2])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*rgb, 1)
    if low_rgb is not None:
        # two-tone: lower colour below split_z, measured in the locomotive's own frame
        tl = nt.nodes.new("ShaderNodeTexCoord")
        tl.object = ref
        sl = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tl.outputs["Object"], sl.inputs[0])
        cmp = nt.nodes.new("ShaderNodeMath")
        cmp.operation = "LESS_THAN"
        cmp.inputs[1].default_value = split_z
        nt.links.new(sl.outputs["Z"], cmp.inputs[0])
        tone = nt.nodes.new("ShaderNodeMix")
        tone.data_type = "RGBA"
        tone.inputs[6].default_value = (*rgb, 1)
        tone.inputs[7].default_value = (*lin(low_rgb), 1)
        nt.links.new(cmp.outputs[0], tone.inputs["Factor"])
        nt.links.new(tone.outputs[2], mix.inputs[6])
    mix.inputs[7].default_value = (0.09, 0.075, 0.06, 1)     # brake dust / road grime
    nt.links.new(ao_amt.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough
    rr.inputs["To Max"].default_value = 0.85
    nt.links.new(ao_amt.outputs[0], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    try:
        b.inputs["Coat Weight"].default_value = clearcoat
        b.inputs["Coat Roughness"].default_value = 0.35
    except KeyError:
        pass
    _xm[key] = m
    return m


def plain(name, rgb, rough=0.6, metal=0.0, emit=0.0, alpha=1.0, trans=0.0):
    if name in _xm:
        return _xm[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    _xm[name] = m
    return m


def grimy_metal(name, rgb, rough=0.6, metal=0.5, rust=0.4):
    """Running gear / steel: dark metal with brown rust and brake dust blotches."""
    if name in _xm:
        return _xm[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 12
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.45
    cr.color_ramp.elements[0].color = (*rgb, 1)
    cr.color_ramp.elements[1].position = 0.75
    cr.color_ramp.elements[1].color = (0.23 * rust + rgb[0] * (1 - rust), 0.12 * rust + rgb[1] * (1 - rust), 0.06 * rust + rgb[2] * (1 - rust), 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    _xm[name] = m
    return m


def base_mats():
    return {
        "frame": grimy_metal("frame_black", (0.03, 0.028, 0.026), 0.7, 0.3, 0.12),
        "truck": grimy_metal("truck_steel", (0.035, 0.032, 0.03), 0.75, 0.4, 0.3),
        "wheel": grimy_metal("wheel_steel", (0.06, 0.05, 0.045), 0.55, 0.8, 0.45),
        "tread": plain("wheel_tread", (0.62, 0.6, 0.58), 0.25, 1.0),
        "chrome": plain("chrome", (0.85, 0.85, 0.83), 0.15, 1.0),
        "black": plain("matte_black", (0.02, 0.02, 0.02), 0.65),
        "rubber": plain("rubber", (0.015, 0.015, 0.015), 0.8),
        "glass": plain("loco_glass", (0.02, 0.025, 0.03), 0.04, 0.0),
        "lamp": plain("headlamp", (1.0, 0.95, 0.85), 0.1, emit=6.0),
        "lamp_off": plain("lamp_lens", (0.9, 0.9, 0.85), 0.05, 0.0, trans=0.6),
        "yellow": paint("safety_yellow", (0.85, 0.62, 0.04), 0.45, 0.5, 0.1),
        "white": paint("rail_white", (0.85, 0.84, 0.8), 0.45, 0.5, 0.1),
        "grille": plain("grille_dark", (0.03, 0.03, 0.03), 0.5, 0.6),
        "steel": grimy_metal("plain_steel", (0.3, 0.3, 0.29), 0.45, 0.8, 0.2),
        "numberboard": plain("numberboard", (0.95, 0.93, 0.86), 0.4, emit=0.3),
        "hose": plain("air_hose", (0.03, 0.03, 0.03), 0.6),
        "red": plain("glad_red", (0.6, 0.06, 0.03), 0.5),
    }


# ---------------------------------------------------------------- mesh helpers
def _finish(o, mat, bevel=0.0, segs=2, parent=None, smooth=False):
    o.data.materials.append(mat)
    if bevel > 0:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = segs
        b.limit_method = "ANGLE"
        b.harden_normals = True
        smooth = True
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if parent is not None:
        o.parent = parent
    return o


def B(name, size, loc, mat, parent, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    return _finish(o, mat, bevel, parent=parent)


def C(name, r, depth, loc, mat, parent, axis="x", verts=24, bevel=0.0, r2=None):
    rot = {"x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0), "z": (0, 0, 0)}[axis]
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.name = name
    return _finish(o, mat, bevel, parent=parent, smooth=True)


def T(name, pts, r, mat, parent):
    """Round tube through points (handrails, grab irons, pipes)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def P(name, profile_yz, x0, x1, mat, parent, bevel=0.0):
    """Shape from a side profile (y, z) extruded across x0..x1 (noses, sloped hoods)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y, z)) for y, z in profile_yz]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(x1 - x0, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    return _finish(o, mat, bevel, parent=parent)


# ---------------------------------------------------------------- shared assemblies
def truck(e, M, name, yc, axles, wb, kind):
    """Three-axle (HTCR / GE Hi-Ad) or two-axle (Blomberg B) truck centred at yc."""
    wr = 21 * IN if kind != "gp38" else 20 * IN          # 42 / 40 in wheels
    gauge = 0.7175                                         # half track gauge to the wheel tread
    span = wb
    for k in range(axles):
        ay = yc + (k - (axles - 1) / 2) * (span / (axles - 1))
        C(name + "_axle", 0.09, 2 * gauge + 0.3, (0, ay, wr), M["frame"], e, "x")
        for sx in (1, -1):
            C(name + "_wheel", wr, 0.14, (sx * gauge, ay, wr), M["wheel"], e, "x", 32)
            C(name + "_flange", wr + 0.028, 0.025, (sx * (gauge - 0.07), ay, wr), M["tread"], e, "x", 32)
            C(name + "_hub", 0.11, 0.2, (sx * (gauge + 0.12), ay, wr), M["truck"], e, "x", 16)
            # journal bearing box with end cap
            C(name + "_journal", 0.12, 0.24, (sx * (gauge + 0.42), ay, wr), M["truck"], e, "x", 16)
            C(name + "_cap", 0.085, 0.05, (sx * (gauge + 0.56), ay, wr), M["steel"], e, "x", 12)
    # side frames: deep cast beam with pedestal jaws over each journal and coil spring nests
    for sx in (1, -1):
        x = sx * (gauge + 0.42)
        fl = span + 1.1
        B(name + "_sideframe", (0.16, fl, 0.32), (x, yc, wr + 0.28), M["truck"], e, 0.03)
        B(name + "_sidelow", (0.14, fl - 0.7, 0.18), (x, yc, wr - 0.06), M["truck"], e, 0.03)
        for k in range(axles):
            ay = yc + (k - (axles - 1) / 2) * (span / (axles - 1))
            B(name + "_jaw", (0.18, 0.34, 0.42), (x, ay, wr + 0.05), M["truck"], e, 0.02)
        # spring nests between the axles
        nests = axles - 1 if kind != "gp38" else 1
        for k in range(nests):
            sy = yc + ((k + 0.5) - (axles - 1) / 2) * (span / (axles - 1)) if kind != "gp38" else yc
            for j in (-1, 1):
                C(name + "_spring", 0.075, 0.3, (x + sx * 0.02, sy + j * 0.12, wr + 0.6), M["steel"], e, "z", 12)
        # brake cylinders and sand pipes
        for k in range(axles):
            ay = yc + (k - (axles - 1) / 2) * (span / (axles - 1))
            C(name + "_brakecyl", 0.09, 0.22, (x + sx * 0.14, ay + 0.42 * (1 if k < axles - 1 else -1), wr + 0.3), M["frame"], e, "y", 14)
            T(name + "_sand", [(x + sx * 0.05, ay - 0.5, wr + 0.6), (x + sx * 0.05, ay - 0.55, 0.18)], 0.018, M["black"], e)
    # bolster across the middle
    B(name + "_bolster", (2 * gauge + 0.7, 0.55, 0.32), (0, yc, wr + 0.42), M["truck"], e, 0.03)


def frame_and_deck(e, M, body, s):
    L, d, w = s["L"], s["deck"], s["w"]
    # main sill with a lip, deck plate on top
    B("sill", (w - 0.06, L - 0.55, 0.34), (0, 0, d - 0.2), M["frame"], e, 0.012)
    B("deck", (w, L - 0.5, 0.05), (0, 0, d + 0.01), M["frame"], e, 0.006)
    for sx in (1, -1):
        B("sill_edge", (0.03, L - 0.6, 0.14), (sx * (w / 2 - 0.01), 0, d - 0.08), body, e, 0.005)   # painted sill stripe
    # ends: pilots with snowplow, anticlimber, coupler, hoses, MU receptacles, steps
    for end in (1, -1):
        ye = end * (L / 2 - 0.25)
        B("pilot", (w - 0.3, 0.4, 0.75), (0, ye, d - 0.62), body, e, 0.02)
        P("plow", [(ye + end * 0.18, 0.12), (ye + end * 0.18, 0.32), (ye - end * 0.15, 0.62), (ye - end * 0.15, 0.12)], -1.25, 1.25, M["frame"], e, 0.01) if end > 0 else None
        B("anticlimber", (w - 0.5, 0.12, 0.1), (0, ye + end * 0.22, d + 0.05), M["frame"], e, 0.01)
        # coupler: shank + knuckle head, cut lever
        B("coupler_shank", (0.22, 0.6, 0.2), (0, ye + end * 0.35, 0.88), M["frame"], e, 0.02)
        B("coupler_head", (0.34, 0.24, 0.3), (0.03, ye + end * 0.7, 0.88), M["frame"], e, 0.03)
        T("cutlever", [(0.05, ye + end * 0.6, 1.02), (1.1, ye + end * 0.55, 1.02), (1.2, ye + end * 0.4, 0.95)], 0.012, M["black"], e)
        # air hoses with glad hands hanging from the pilot
        for hx, mt in ((-0.45, M["hose"]), (0.45, M["hose"]), (-0.75, M["hose"])):
            T("hose", [(hx, ye + end * 0.2, 0.95), (hx, ye + end * 0.32, 0.7), (hx + 0.05, ye + end * 0.36, 0.55)], 0.028, mt, e)
            B("gladhand", (0.08, 0.08, 0.04), (hx + 0.05, ye + end * 0.37, 0.52), M["red"] if hx > 0 else M["steel"], e, 0.01)
        for mx in (-0.95, 0.95):
            B("mu_box", (0.18, 0.08, 0.14), (mx, ye + end * 0.21, d - 0.4), M["frame"], e, 0.01)
        # ditch lights on the pilot (front end only lit)
        if end > 0:
            for dx in (-1, 1):
                B("ditch_hood", (0.26, 0.16, 0.24), (dx * (w / 2 - 0.35), ye + 0.22, d - 0.08), M["frame"], e, 0.02)
                C("ditch_lens", 0.08, 0.04, (dx * (w / 2 - 0.35), ye + 0.31, d - 0.08), M["lamp"], e, "y", 20)
        # corner steps (three treads) and grab irons
        for sx in (1, -1):
            sxp = sx * (w / 2 - 0.32)
            B("step_side", (0.04, 0.42, 0.95), (sx * (w / 2 - 0.12), ye - end * 0.15, d - 0.5), body, e, 0.005)
            B("step_side", (0.04, 0.42, 0.95), (sx * (w / 2 - 0.62), ye - end * 0.15, d - 0.5), body, e, 0.005)
            for k in range(3):
                B("tread", (0.5, 0.36, 0.03), (sx * (w / 2 - 0.37), ye - end * 0.15, d - 0.25 - k * 0.32), M["frame"], e, 0.004)
                B("tread_edge", (0.5, 0.02, 0.03), (sx * (w / 2 - 0.37), ye - end * 0.15 + end * 0.18, d - 0.25 - k * 0.32), M["yellow"], e, 0.002)
            T("grab", [(sx * (w / 2 - 0.05), ye - end * 0.3, d - 0.9), (sx * (w / 2 - 0.05), ye - end * 0.3, d + 0.0)], 0.014, M["yellow"], e)


def handrails(e, M, s, y_front, y_rear, end_front=True):
    """Stanchions + top and middle rails along both sides of the walkway, end railings across the front."""
    d, w = s["deck"], s["w"]
    hh = 1.05
    for sx in (1, -1):
        x = sx * (w / 2 - 0.06)
        n = max(2, int((y_front - y_rear) / 1.6) + 1)
        for k in range(n):
            y = y_rear + k * (y_front - y_rear) / (n - 1)
            T("stanchion", [(x, y, d), (x, y, d + hh)], 0.019, M["yellow"], e)
        T("toprail", [(x, y_rear, d + hh), (x, y_front, d + hh)], 0.019, M["yellow"], e)
        T("midrail", [(x, y_rear, d + hh * 0.5), (x, y_front, d + hh * 0.5)], 0.016, M["yellow"], e)
    if end_front:
        for sx in (1, -1):
            x0 = sx * (w / 2 - 0.06)
            x1 = sx * 0.55
            T("endrail", [(x0, y_front, d + hh), (x0, y_front + 0.55, d + hh), (x1, y_front + 0.55, d + hh), (x1, y_front + 0.55, d)], 0.019, M["yellow"], e)
            T("endmid", [(x0, y_front + 0.55, d + hh * 0.5), (x1, y_front + 0.55, d + hh * 0.5)], 0.016, M["yellow"], e)


def fuel_tank(e, M, s, length, yc=0.0, depth=1.05, width=2.75):
    d = s["deck"]
    zt = d - 0.4
    B("tank", (width, length, depth), (0, yc, zt - depth / 2), M["frame"], e, 0.12)
    for sx in (1, -1):
        C("fillcap", 0.07, 0.06, (sx * (width / 2 + 0.03), yc + length * 0.3, zt - 0.25), M["steel"], e, "x", 16)
        B("gauge_win", (0.02, 0.18, 0.12), (sx * (width / 2 + 0.005), yc - length * 0.3, zt - 0.3), M["numberboard"], e, 0.0)
        # main reservoirs along the tank top
        C("reservoir", 0.17, length * 0.85, (sx * (width / 2 - 0.25), yc, zt + 0.12), M["frame"], e, "y", 20, 0.02)
    B("tank_band", (width + 0.02, 0.06, depth + 0.02), (0, yc + length * 0.18, zt - depth / 2), M["frame"], e, 0.02)
    B("tank_band", (width + 0.02, 0.06, depth + 0.02), (0, yc - length * 0.18, zt - depth / 2), M["frame"], e, 0.02)


def door_panels(e, M, body, x, y0, y1, z0, z1, n, side):
    """Hood doors: slightly proud panels with hinge strips and latch handles, plus seams."""
    pw = (y1 - y0) / n
    for k in range(n):
        yc = y0 + (k + 0.5) * pw
        B("door", (0.012, pw - 0.05, z1 - z0 - 0.08), (x + side * 0.006, yc, (z0 + z1) / 2), body, e, 0.004)
        B("latch", (0.025, 0.05, 0.12), (x + side * 0.02, yc + pw * 0.35, (z0 + z1) / 2), M["steel"], e, 0.004)
        B("hinge", (0.02, 0.03, z1 - z0 - 0.2), (x + side * 0.016, yc - pw * 0.45, (z0 + z1) / 2), body, e, 0.003)


def grille(e, M, x, yc, zc, ly, lz, side, slats=12, name="grille"):
    """Louvered grille set into a hood side."""
    B(name + "_frame", (0.03, ly, lz), (x + side * 0.01, yc, zc), M["grille"], e, 0.005)
    for k in range(slats):
        z = zc - lz / 2 + (k + 0.5) * lz / slats
        B(name + "_slat", (0.055, ly - 0.05, 0.01), (x + side * 0.018, yc, z), M["grille"], e, 0.0, rot=(0, math.radians(35 * side), 0))


def radiator_fan(e, M, x, y, z, r):
    C("fan_ring", r + 0.06, 0.12, (x, y, z + 0.03), M["grille"], e, "z", 40, 0.01)
    C("fan_hub", r * 0.18, 0.08, (x, y, z + 0.08), M["steel"], e, "z", 16)
    for k in range(8):   # wire guard spokes
        a = k * math.pi / 8
        B("fan_wire", (2 * r, 0.012, 0.012), (x, y, z + 0.1), M["steel"], e, 0.0, rot=(0, 0, a))
    for rr in (r * 0.45, r * 0.8):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.008, location=(x, y, z + 0.1), major_segments=40, minor_segments=6)
        _finish(bpy.context.object, M["steel"], parent=e)


def headlight_pair(e, M, x, y, z, horizontal=True, gap=0.22):
    for k in (-1, 1):
        px = x + (k * gap / 2 if horizontal else 0)
        pz = z + (0 if horizontal else k * gap / 2)
        C("headlight_can", 0.1, 0.14, (px, y - 0.05, pz), M["frame"], e, "y", 20)
        C("headlight", 0.082, 0.02, (px, y + 0.02, pz), M["lamp"], e, "y", 24)


def bell_horn(e, M, x, y, z):
    C("horn_base", 0.05, 0.06, (x, y, z), M["frame"], e, "z", 12)
    for k, (dx, ln) in enumerate(((-0.12, 0.42), (0.0, 0.5), (0.12, 0.36), (-0.06, 0.3), (0.06, 0.28))):
        C("horn_bell", 0.06, ln, (x + dx, y + (0.08 if k % 2 else -0.08) + ln / 2 * (1 if k % 2 else -1), z + 0.1 + (k % 2) * 0.05), M["chrome"], e, "y", 14, r2=0.02)


def cab_glass(e, M, name, x, y, z, w, h, axis="y", r=0.06):
    """Window: black gasket frame with dark glass, set flush in a body face."""
    if axis == "y":   # in a face normal to y (front / rear)
        B(name + "_gasket", (w + 0.07, 0.03, h + 0.07), (x, y, z), M["rubber"], e, r)
        B(name, (w, 0.035, h), (x, y + 0.004, z), M["glass"], e, r * 0.7)
    else:             # in a face normal to x (sides)
        B(name + "_gasket", (0.03, w + 0.07, h + 0.07), (x, y, z), M["rubber"], e, r)
        B(name, (0.035, w, h), (x + 0.004 * (1 if x > 0 else -1), y, z), M["glass"], e, r * 0.7)


# ---------------------------------------------------------------- wide-cab nose + cab (SD70ACe / ES44AC)
def wide_cab(e, M, body, band, s, ge=False):
    d, w = s["deck"], s["w"]
    cab_front = s["cab_front"]
    cab_rear = cab_front - s["cab_len"]
    nose_front = cab_front + s["nose_len"]
    cw = w - 0.16
    ctop = s["cab_top"]
    # nose: tall flat front with a sloped top running back to the windshield sill (wide-nose safety cab)
    nt = s["nose_top"]
    prof = [(nose_front, d), (nose_front, nt - 0.25), (nose_front - 0.25, nt), (cab_front, nt + 0.18), (cab_front, d)]
    P("nose", prof, -cw / 2 + 0.06, cw / 2 - 0.06, body, e, 0.03)
    B("nose_door", (0.62, 0.02, nt - d - 0.4), (-0.45 if not ge else 0.0, nose_front + 0.006, d + (nt - d) / 2 - 0.05), body, e, 0.01)
    B("nose_door_handle", (0.04, 0.03, 0.12), (-0.2 if not ge else 0.25, nose_front + 0.02, d + 0.8), M["steel"], e, 0.005)
    # number boards / headlight on the nose
    headlight_pair(e, M, 0.0, nose_front, nt - 0.5, horizontal=True, gap=0.34)
    for sx in (1, -1):
        B("nb", (0.5, 0.03, 0.17), (sx * 0.85, nose_front + 0.005, nt - 0.42), M["numberboard"], e, 0.01)
    # anti-climber plate on the nose sides, classlights
    # cab box: sides, back, roof with the raised centre section
    B("cab", (cw, s["cab_len"] - 0.3, ctop - d - 0.15), (0, (cab_front - 0.3 + cab_rear) / 2, (ctop - 0.15 + d) / 2), body, e, 0.03)
    # front face of the cab above the nose: raked windshields in a V
    rake = math.radians(16)
    zf0 = nt + 0.18
    zf1 = ctop - 0.12
    prof2 = [(cab_front, zf0), (cab_front + 0.02, zf0), (cab_front - (zf1 - zf0) * math.tan(rake), zf1), (cab_front - 0.02 - (zf1 - zf0) * math.tan(rake), zf1)]
    P("cab_front", [(cab_front + 0.06, zf0 - 0.02), (cab_front + 0.06 - (zf1 - zf0) * math.tan(rake), zf1), (cab_front - 0.3, zf1), (cab_front - 0.3, zf0 - 0.02)], -cw / 2, cw / 2, body, e, 0.02)
    wz = (zf0 + zf1) / 2 - 0.02
    wy = cab_front + 0.06 - ((wz - zf0 + 0.02) * math.tan(rake)) + 0.012
    for sx in (1, -1):
        g = B("windshield", (cw / 2 - 0.28, 0.03, (zf1 - zf0) * 0.62), (sx * (cw / 4 + 0.04), wy, wz), M["glass"], e, 0.05, rot=(rake, 0, 0))
        B("windshield_gasket", (cw / 2 - 0.22, 0.025, (zf1 - zf0) * 0.62 + 0.06), (sx * (cw / 4 + 0.04), wy - 0.008, wz), M["rubber"], e, 0.06, rot=(rake, 0, 0))
        B("wiper", (0.5, 0.02, 0.02), (sx * (cw / 4 + 0.04), wy + 0.03, wz - 0.18), M["black"], e, 0.0, rot=(rake, 0, math.radians(8 * sx)))
    # roof: overhang lip, raised air-conditioner / roof hatch, horn, antennas
    B("cab_roof", (cw + 0.08, s["cab_len"] + 0.12, 0.12), (0, (cab_front + cab_rear) / 2 - 0.03, ctop - 0.09), body, e, 0.04)
    B("ac_unit", (1.1, 0.95, 0.24), (0, cab_rear + 0.75, ctop + 0.09), body, e, 0.04)
    B("ac_grille", (0.9, 0.02, 0.14), (0, cab_rear + 0.27, ctop + 0.09), M["grille"], e, 0.0)
    bell_horn(e, M, 0.55, cab_rear + 0.5, ctop + 0.02)
    for ax in (-0.7, -0.4):
        T("antenna", [(ax, cab_front - 0.5, ctop), (ax, cab_front - 0.5, ctop + 0.32)], 0.012, M["black"], e)
        C("antenna_base", 0.06, 0.04, (ax, cab_front - 0.5, ctop + 0.01), M["black"], e, "z", 12)
    # cab sides: front door window, sliding window pair, small rear window, number boards on the cab corners
    for sx in (1, -1):
        xs = sx * (cw / 2 + 0.005)
        cab_glass(e, M, "cabside_win", xs, cab_front - 0.55, ctop - 0.75, 0.55, 0.62, "x")
        cab_glass(e, M, "cabside_win", xs, cab_front - 1.15, ctop - 0.75, 0.58, 0.62, "x")
        cab_glass(e, M, "cabside_win", xs, cab_front - 1.72, ctop - 0.75, 0.5, 0.62, "x")
        B("slide_track", (0.025, 1.3, 0.03), (xs + sx * 0.01, cab_front - 0.85, ctop - 1.1), M["steel"], e, 0.003)
        B("cab_nb", (0.03, 0.55, 0.17), (xs, cab_front - 0.4, ctop - 0.15), M["numberboard"], e, 0.008)
        T("cab_grab", [(xs + sx * 0.04, cab_rear + 0.15, d + 0.25), (xs + sx * 0.04, cab_rear + 0.15, d + 1.3)], 0.014, M["yellow"], e)
        B("mirror_arm", (0.25, 0.03, 0.03), (xs + sx * 0.12, cab_front - 0.25, ctop - 0.5), M["black"], e, 0.0)
        B("mirror", (0.03, 0.14, 0.24), (xs + sx * 0.25, cab_front - 0.25, ctop - 0.5), M["black"], e, 0.01)
    # stripe band wrapping the nose and cab
    for sx in (1, -1):
        B("band", (0.015, s["cab_len"] + s["nose_len"] - 0.1, 0.3), (sx * (cw / 2 + 0.012), (nose_front + cab_rear) / 2, s.get("split", d + 0.5)), band, e, 0.003)
    B("band_nose", (cw - 0.1, 0.015, 0.3), (0, nose_front + 0.01, s.get("split", d + 0.5)), band, e, 0.003)
    # back wall of the cab: door to the walkway
    B("cab_backdoor", (0.62, 0.02, ctop - d - 0.6), (0.85, cab_rear - 0.005, (ctop + d) / 2 - 0.1), body, e, 0.01)
    cab_glass(e, M, "backdoor_win", 0.85, cab_rear - 0.02, ctop - 0.85, 0.4, 0.5)
    return cab_rear


def long_hood_emd(e, M, body, s, cab_rear):
    """SD70ACe long hood: doors and grilles, dynamic brake blister, flared radiator section with three fans."""
    d = s["deck"]
    hw = s["hood_w"]
    ht = s["hood_top"]
    y_front = cab_rear - 0.15
    y_rear = -s["L"] / 2 + 0.75
    rad_front = y_rear + s["rad_len"]
    # main hood body
    B("hood", (hw, y_front - rad_front, ht - d), (0, (y_front + rad_front) / 2, (ht + d) / 2), body, e, 0.04)
    B("hood_roof", (hw - 0.1, y_front - rad_front - 0.1, 0.05), (0, (y_front + rad_front) / 2, ht + 0.02), body, e, 0.03)
    # flared radiator section: wider at the top
    rw = s["rad_w"]
    P("rad_flare", [(rad_front, d), (rad_front, ht + 0.12), (y_rear, ht + 0.12), (y_rear, d)], -hw / 2, hw / 2, body, e, 0.03)
    for sx in (1, -1):
        P("rad_wing", [(rad_front - 0.1, ht - 0.75), (rad_front - 0.1, ht + 0.12), (y_rear + 0.05, ht + 0.12), (y_rear + 0.05, ht - 0.75)],
          sx * hw / 2 if sx > 0 else -rw / 2, rw / 2 if sx > 0 else -hw / 2, body, e, 0.03)
        # radiator intake screens on the flare sides
        grille(e, M, sx * (rw / 2 + 0.003), (rad_front + y_rear) / 2, ht - 0.33, s["rad_len"] - 0.6, 0.62, sx, 10, "rad_screen")
    for k in range(3):
        radiator_fan(e, M, 0, y_rear + 0.95 + k * (s["rad_len"] - 1.6) / 2, ht + 0.12, 0.55)
    # dynamic brake blister + grids just behind the cab
    db0 = y_front - 0.7
    B("db_hatch", (hw - 0.2, 2.6, 0.32), (0, db0 - 1.3, ht + 0.16), body, e, 0.06)
    for k in range(2):
        radiator_fan(e, M, 0, db0 - 0.7 - k * 1.25, ht + 0.32, 0.36)
    # exhaust stack mid-hood
    B("stack_base", (0.6, 0.9, 0.12), (0, -0.3, ht + 0.06), body, e, 0.03)
    B("stack", (0.32, 0.6, 0.18), (0, -0.3, ht + 0.18), M["frame"], e, 0.03)
    # doors and grilles along both sides
    for sx in (1, -1):
        x = sx * hw / 2
        door_panels(e, M, body, x, rad_front + 0.2, y_front - 0.3, d + 0.15, ht - 0.25, 9, sx)
        grille(e, M, x, y_front - 1.6, ht - 0.55, 1.4, 0.5, sx, 8, "inertial")
        grille(e, M, x, rad_front + 1.4, d + 0.9, 0.9, 0.7, sx, 9, "engine_grille")
    # rear end: hood end with number boards and rear headlight
    headlight_pair(e, M, 0, y_rear - 0.005, ht - 0.4, horizontal=False, gap=0.26)
    for sx in (1, -1):
        B("nb_rear", (0.03, 0.03, 0.03), (sx * 0.6, y_rear - 0.01, ht - 0.35), M["numberboard"], e, 0.0)
    return y_front, y_rear


def long_hood_ge(e, M, body, s, cab_rear):
    """ES44AC long hood: tall boxy hood, big radiator 'wings' flaring out at the rear, GE intake, exhaust."""
    d = s["deck"]
    hw = s["hood_w"]
    ht = s["hood_top"]
    y_front = cab_rear - 0.15
    y_rear = -s["L"] / 2 + 0.7
    rad_front = y_rear + s["rad_len"]
    B("hood", (hw, y_front - rad_front, ht - d), (0, (y_front + rad_front) / 2, (ht + d) / 2), body, e, 0.04)
    # equipment blower housing behind the cab, slightly taller
    B("blower", (hw + 0.06, 1.8, ht - d + 0.1), (0, y_front - 0.9, (ht + d) / 2 + 0.05), body, e, 0.04)
    # radiator section: the signature wings, wide and angled out at the top
    rw = s["rad_w"]
    B("rad_core", (hw, s["rad_len"], ht - d + 0.15), (0, (rad_front + y_rear) / 2, (ht + d + 0.15) / 2), body, e, 0.04)
    for sx in (1, -1):
        wing_prof = [(0, 0), (0, 1.25), (0.42, 1.35), (0.42, 0.15)]
        me_pts = [(rad_front - 0.1, d + 1.9 + p[1] * 0.9) for p in wing_prof]
        P("rad_wing", [(rad_front - 0.08, ht - 1.05), (rad_front - 0.08, ht + 0.15), (y_rear + 0.02, ht + 0.15), (y_rear + 0.02, ht - 1.05)],
          sx * hw / 2 if sx > 0 else -rw / 2, rw / 2 if sx > 0 else -hw / 2, body, e, 0.04)
        grille(e, M, sx * (rw / 2 + 0.003), (rad_front + y_rear) / 2, ht - 0.45, s["rad_len"] - 0.5, 0.95, sx, 12, "rad_screen")
    for k in range(2):
        radiator_fan(e, M, 0, y_rear + 1.0 + k * 1.75, ht + 0.15, 0.62)
    # dynamic brake grid blister mid-hood, exhaust stack ahead of it
    B("db_box", (hw - 0.25, 3.2, 0.3), (0, rad_front + 2.3, ht + 0.15), body, e, 0.05)
    for k in range(3):
        B("db_vent", (hw - 0.45, 0.6, 0.02), (0, rad_front + 1.2 + k * 1.05, ht + 0.31), M["grille"], e, 0.0)
    B("stack", (0.45, 1.0, 0.2), (0, rad_front + 4.6, ht + 0.1), M["frame"], e, 0.04)
    for sx in (1, -1):
        x = sx * hw / 2
        door_panels(e, M, body, x, rad_front + 0.2, y_front - 1.9, d + 0.15, ht - 0.2, 8, sx)
        grille(e, M, x, y_front - 0.9, ht - 0.6, 1.3, 0.6, sx, 8, "intake")
    headlight_pair(e, M, 0, y_rear - 0.005, ht - 0.45, horizontal=False, gap=0.26)
    return y_front, y_rear


# ---------------------------------------------------------------- GP38-2 (narrow nose, Spartan cab)
def gp38_body(e, M, body, band, s):
    d, w = s["deck"], s["w"]
    L = s["L"]
    cab_front = s["cab_front"]
    cab_rear = cab_front - s["cab_len"]
    nf = cab_front + s["nose_len"]
    nw = s["nose_w"]
    nt = s["nose_top"]
    ctop = s["cab_top"]
    # short hood: narrow box with a rounded top front, headlight and number boards on the nose
    B("short_hood", (nw, s["nose_len"], nt - d), (0, cab_front + s["nose_len"] / 2, (nt + d) / 2), body, e, 0.07)
    headlight_pair(e, M, 0, nf + 0.005, nt - 0.3, horizontal=False, gap=0.24)
    for sx in (1, -1):
        B("nb", (0.36, 0.03, 0.15), (sx * 0.5, nf + 0.004, nt - 0.3), M["numberboard"], e, 0.008)
        C("classlight", 0.07, 0.05, (sx * 0.72, nf + 0.01, nt - 0.12), M["lamp_off"], e, "y", 16)
        door_panels(e, M, body, sx * nw / 2, cab_front + 0.2, nf - 0.25, d + 0.15, nt - 0.2, 2, sx)
    bell_horn(e, M, 0.0, cab_front + 0.4, nt + 0.02)
    C("bell", 0.12, 0.16, (-0.45, nf - 0.4, nt + 0.1), M["chrome"], e, "z", 20, r2=0.07)
    # cab: full-width box, 4 front windows (door window, 2 over the nose, engineer window)
    cw = w - 0.2
    B("cab", (cw, s["cab_len"], ctop - d), (0, (cab_front + cab_rear) / 2, (ctop + d) / 2), body, e, 0.03)
    B("cab_roof", (cw + 0.08, s["cab_len"] + 0.12, 0.1), (0, (cab_front + cab_rear) / 2, ctop + 0.02), body, e, 0.05)
    wz0 = d + 34 * IN + 0.12
    for (x, ww, z0, hh, nm) in ((-0.39, 0.6, nt + 0.12, 0.56, "fw_c"), (0.39, 0.6, nt + 0.12, 0.56, "fw_e"),
                                (-(cw / 2 - 0.32), 0.42, wz0, 0.76, "door_win"), (cw / 2 - 0.32, 0.42, wz0, 0.76, "eng_win")):
        cab_glass(e, M, nm, x, cab_front + 0.012, z0 + hh / 2, ww, hh, "y", 0.07)
    B("cab_door", (0.55, 0.02, ctop - d - 0.15), (-(cw / 2 - 0.32), cab_front + 0.008, (ctop + d) / 2 - 0.05), body, e, 0.01)
    for sx in (1, -1):
        xs = sx * (cw / 2 + 0.005)
        cab_glass(e, M, "cabside_win", xs, cab_front - 0.55, ctop - 0.65, 0.6, 0.58, "x")
        cab_glass(e, M, "cabside_win", xs, cab_front - 1.25, ctop - 0.65, 0.6, 0.58, "x")
        B("cab_nb", (0.03, 0.5, 0.15), (xs, cab_front - 0.4, ctop - 0.12), M["numberboard"], e, 0.008)
        B("mirror_arm", (0.22, 0.03, 0.03), (xs + sx * 0.1, cab_front - 0.2, ctop - 0.45), M["black"], e, 0.0)
        B("mirror", (0.03, 0.13, 0.22), (xs + sx * 0.22, cab_front - 0.2, ctop - 0.45), M["black"], e, 0.01)
    for sx in (1, -1):
        B("sunvisor", (0.6, 0.25, 0.015), (sx * 0.39, cab_front + 0.13, nt + 0.72), M["black"], e, 0.0)
    # long hood: narrow, doors, grilles, dynamic brake blister, 2 radiator fans at the rear, exhaust
    hw = s["hood_w"]
    ht = s["hood_top"]
    y_front = cab_rear - 0.1
    y_rear = -L / 2 + 0.75
    B("hood", (hw, y_front - y_rear, ht - d), (0, (y_front + y_rear) / 2, (ht + d) / 2), body, e, 0.06)
    B("db_blister", (hw + 0.02, 2.4, 0.28), (0, y_front - 2.2, ht + 0.1), body, e, 0.06)
    for k in range(2):
        radiator_fan(e, M, 0, y_rear + 1.0 + k * 1.45, ht, 0.5)
    for k in range(2):
        B("stack", (0.28, 0.45, 0.22), (0, -1.5 + k * 0.9, ht + 0.1), M["frame"], e, 0.03)
    for sx in (1, -1):
        x = sx * hw / 2
        door_panels(e, M, body, x, y_rear + 3.0, y_front - 0.3, d + 0.15, ht - 0.2, 10, sx)
        grille(e, M, x, y_rear + 1.5, ht - 0.6, 2.6, 0.75, sx, 12, "rad_screen")
        if "split" not in s or len(LIVERIES.get("s8", ())) < 4:
            B("band", (0.015, y_front - y_rear - 0.2, 0.14), (x + sx * 0.008, (y_front + y_rear) / 2, d + 0.45), band, e, 0.003)
    headlight_pair(e, M, 0, y_rear - 0.005, ht - 0.35, horizontal=False, gap=0.24)
    return y_front, y_rear, cab_front, nf


# ---------------------------------------------------------------- the three locomotives
SPEC = {
    "sd70ace": dict(L=74.25 * FT, tc=601 * IN, axles=3, wb=13.58 * FT, deck=72.5 * IN, w=10.25 * FT,
                    nose_len=1.45, nose_top=3.18, cab_len=2.67, cab_top=183 * IN, hood_top=4.42,
                    hood_w=2.42, rad_len=6.2, rad_w=3.02, tank=4.6 * 1.0),
    "es44ac": dict(L=73.17 * FT, tc=53.0 * FT, axles=3, wb=13.17 * FT, deck=72.0 * IN, w=10.25 * FT,
                   nose_len=1.5, nose_top=3.22, cab_len=2.55, cab_top=4.66, hood_top=4.5,
                   hood_w=2.5, rad_len=4.5, rad_w=3.15, tank=6.4),
    "gp38": dict(L=59.17 * FT, tc=34.0 * FT, axles=2, wb=9.0 * FT, deck=60 * IN, w=10.0 * FT,
                 nose_len=2.75, nose_w=1.72, nose_top=3.15, cab_len=2.1, cab_top=4.42, hood_top=3.92,
                 hood_w=1.82, rad_len=3.0, rad_w=1.82, tank=4.2),
}

LETTER_FONT = "/tmp/logo/BarlowCondensed-Black.ttf"


def lettering(e, text, at, side, size, mat, name="lettering"):
    """Painted lettering standing on a body side (side = +1 right, -1 left), reading front to back for the viewer."""
    bpy.ops.object.text_add(location=at)
    t = bpy.context.object
    t.name = name
    t.data.body = text
    try:
        t.data.font = bpy.data.fonts.load(LETTER_FONT, check_existing=True)
    except Exception:
        pass
    t.data.size = size
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.extrude = 0.002
    t.data.space_character = 1.05
    t.rotation_euler = (math.radians(90), 0, math.radians(90 if side > 0 else -90))
    t.data.materials.append(mat)
    t.parent = e
    return t


LIVERIES = {
    # body, stripe band; placeholder fictional schemes (no names or logos yet)
    "a": ((0.42, 0.06, 0.05), (0.9, 0.78, 0.5)),       # maroon with cream band
    "b": ((0.08, 0.27, 0.15), (0.92, 0.7, 0.12)),      # forest green with gold
    "c": ((0.09, 0.12, 0.22), (0.84, 0.84, 0.82)),     # midnight blue with silver
    # S8 default: deep maroon body, Vegas gold band, antique gold lettering
    "s8": ((0.36, 0.08, 0.07), (0.77, 0.69, 0.42), (0.86, 0.66, 0.22), (0.17, 0.1, 0.07)),   # maroon over chocolate, Vegas gold band, gold lettering
}


def build_loco(kind, livery, name=None, number=None):
    s = dict(SPEC[kind])
    M = base_mats()
    e = bpy.data.objects.new(name or kind, None)
    bpy.context.scene.collection.objects.link(e)
    SPLIT = s["deck"] + 1.0                  # two-tone split line, 1 m above the walkway
    s["split"] = SPLIT
    if len(livery) > 3:
        body = paint((name or kind) + "_body", livery[0], low_rgb=livery[3], split_z=SPLIT, ref=e)
    else:
        body = paint((name or kind) + "_body", livery[0])
    band = paint(kind + "_band", livery[1], 0.4, 0.4)
    L = s["L"]
    yf = L / 2 - 0.5
    frame_and_deck(e, M, body, s)
    for sgn in (1, -1):
        truck(e, M, "truck%d" % sgn, sgn * s["tc"] / 2, s["axles"], s["wb"], kind)
    tank_len = s["tc"] - s["wb"] - 2.0
    fuel_tank(e, M, s, tank_len if kind != "gp38" else s["tank"])
    if kind == "gp38":
        s["cab_front"] = yf - 0.55 - s["nose_len"]
        y_front, y_rear, cf, nf = gp38_body(e, M, body, band, s)
        handrails(e, M, s, nf - 0.1, y_rear + 0.2)
    else:
        s["cab_front"] = yf - 0.5 - s["nose_len"]
        cab_rear = wide_cab(e, M, body, band, s, ge=(kind == "es44ac"))
        if kind == "es44ac":
            y_front, y_rear = long_hood_ge(e, M, body, s, cab_rear)
        else:
            y_front, y_rear = long_hood_emd(e, M, body, s, cab_rear)
        handrails(e, M, s, cab_rear - 0.1, y_rear + 0.2, end_front=False)
        # front end railings either side of the nose
        d, w = s["deck"], s["w"]
        nf = s["cab_front"] + s["nose_len"]
        for sx in (1, -1):
            T("nose_rail", [(sx * (w / 2 - 0.06), nf + 0.05, d), (sx * (w / 2 - 0.06), nf + 0.05, d + 1.05), (sx * (w / 2 - 0.06), s["cab_front"] - 0.05, d + 1.05)], 0.019, M["yellow"], e)
    # railroad lettering: road initials on both long-hood sides, unit number on the cab sides
    if len(livery) > 2:
        let = paint(kind + "_letter", livery[2], 0.4, 0.35)
        cream = paint("cream_pin", (0.93, 0.87, 0.7), 0.4, 0.3)
        hw = s["hood_w"]
        ht = s["hood_top"]
        d = s["deck"]
        hy = (y_front + y_rear) / 2 + (0.6 if kind != "gp38" else 0.3)
        num = number or {"sd70ace": "1201", "es44ac": "1401", "gp38": "2050"}[kind]
        cab_side = (s["w"] - (0.16 if kind != "gp38" else 0.2)) / 2 + 0.015
        for sx in (1, -1):
            sp = s["split"]
            z0, z1 = sp + 0.28, ht - 0.12
            lettering(e, "S8", (sx * (hw / 2 + 0.012), hy, (z0 + z1) / 2 - 0.05), sx, (z1 - z0) * 1.38, let)
            # Vegas gold band on the split line the full length of the long hood, cream pinstripe above it
            B("hood_band", (0.012, y_front - y_rear - 0.3, 0.3), (sx * (hw / 2 + 0.008), (y_front + y_rear) / 2, sp), band, e, 0.002)
            B("hood_pin", (0.012, y_front - y_rear - 0.3, 0.035), (sx * (hw / 2 + 0.008), (y_front + y_rear) / 2, sp + 0.21), cream, e, 0.001)
            lettering(e, num, (sx * cab_side, s["cab_front"] - s["cab_len"] * 0.5, s["split"] + 0.55), sx, 0.42, let, "cabnumber")
    # rear end railings
    d, w = s["deck"], s["w"]
    for sx in (1, -1):
        T("rear_rail", [(sx * (w / 2 - 0.06), -L / 2 + 0.55, d), (sx * (w / 2 - 0.06), -L / 2 + 0.55, d + 1.05), (sx * 0.5, -L / 2 + 0.55, d + 1.05), (sx * 0.5, -L / 2 + 0.55, d)], 0.019, M["yellow"], e)
    return e
