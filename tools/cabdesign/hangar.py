"""Hangar render of one locomotive for the locomotive screen. python hangar.py -- KIND OUT.png"""
import bpy, math, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
kind, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open("/home/claude/cabdesign/exteriors.py").read())
scene = bpy.context.scene
build_loco(kind, LIVERIES["s8"])
# shop floor: dark polished concrete, a track with pit rails
bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.01))
fl = bpy.context.object
m = bpy.data.materials.new("shopfloor"); m.use_nodes = True
nt = m.node_tree; b = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.03, 0.028, 0.025, 1); cr.color_ramp.elements[1].color = (0.07, 0.06, 0.05, 1)
nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.15; rr.inputs["To Max"].default_value = 0.45
nt.links.new(nz.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
fl.data.materials.append(m)
for sx in (-0.7175, 0.7175):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0, 0.0))
    r = bpy.context.object; r.scale = (0.075, 60, 0.04); r.data.materials.append(plain("rail_polished", (0.6, 0.58, 0.55), 0.25, 1.0))
# dark world, warm key light from above-front, cool rim from behind, soft fill
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.01, 0.009, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
def area(name, loc, size, energy, color, target=(0, 0, 2)):
    L = bpy.data.lights.new(name, "AREA"); L.energy = energy; L.size = size; L.color = color
    o = bpy.data.objects.new(name, L); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("key", (9, 14, 12), 6, 9000, (1.0, 0.86, 0.68))
area("rim", (-10, -16, 7), 5, 5000, (0.6, 0.72, 1.0))
area("fill", (14, -4, 3), 8, 1500, (1.0, 0.95, 0.9))
area("top", (0, 0, 14), 20, 2500, (1.0, 0.95, 0.88))
cd = bpy.data.cameras.new("c"); cd.lens = 42
cam = bpy.data.objects.new("c", cd); scene.collection.objects.link(cam)
cam.location = (13.5, 19.0, 3.0)
look = Vector((0, 2.5, 2.1))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.engine = "CYCLES"; scene.cycles.samples = 40; scene.cycles.use_denoising = True; scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
