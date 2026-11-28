"""Render one locomotive from the front 3/4 for review. python locoview.py -- KIND LIVERY OUT.png [side]"""
import bpy, math, sys
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
kind, liv, out = a[0], a[1], a[2]
side = "side" in a
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open("/home/claude/cabdesign/exteriors.py").read())
scene = bpy.context.scene
build_loco(kind, LIVERIES[liv])
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.02))
g = bpy.context.object
g.data.materials.append(plain("ground", (0.3, 0.28, 0.25), 0.9))
for sx in (-0.7175, 0.7175):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, 0, -0.06))
    r = bpy.context.object; r.scale = (0.07, 60, 0.14); r.data.materials.append(plain("railsteel", (0.4, 0.38, 0.36), 0.3, 0.9))
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
sky = w.node_tree.nodes.new("ShaderNodeTexSky")
try:
    sky.sky_type = "NISHITA"; sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(210)
except Exception:
    pass
w.node_tree.links.new(sky.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(1); sun.color = (1, 0.9, 0.78)
so = bpy.data.objects.new("sun", sun); scene.collection.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(-40))
cd = bpy.data.cameras.new("c"); cd.lens = 40
cam = bpy.data.objects.new("c", cd); scene.collection.objects.link(cam)
cam.location = (12, 18, 3.2) if not side else (22, 0, 2.6)
look = Vector((0, 4 if not side else 0, 2.2))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.engine = "CYCLES"; scene.cycles.samples = 24; scene.cycles.use_denoising = True; scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
