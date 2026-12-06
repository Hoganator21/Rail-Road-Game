"""Export the Diesel Shop bay (from dieselshop.py) to Godot: geometry joined per material, lights removed
(the game places its own), lamp positions kept as markers. python export_shop.py -- OUT.glb"""
import bpy, sys, os, math
OUTGLB = sys.argv[sys.argv.index("--") + 1:][0]
src = open("/home/claude/cabdesign/dieselshop.py").read()
src = src[:src.index("# ---------------------------------------------------------------- cameras")]
src = src.replace('loco = build_loco(kind, LIVERIES["s8"])', "loco = None")
sys.argv = ["x", "--", "sd70ace", "/tmp/none"]
exec(src)
scene = bpy.context.scene
# markers for the game's lights, then drop every Blender light and the chocks (placed per locomotive in game)
for o in list(bpy.data.objects):
    if o.type == "LIGHT":
        if o.data.type in ("SPOT", "AREA"):
            m = bpy.data.objects.new("lamp_" + o.name, None)
            scene.collection.objects.link(m)
            m.matrix_world = o.matrix_world
        bpy.data.objects.remove(o, do_unlink=True)
    elif o.name.startswith("chock"):
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    if o.type in ("CURVE", "FONT"):
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
if bpy.context.selected_objects:
    bpy.ops.object.convert(target="MESH")
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=md.name)
        except Exception:
            o.modifiers.remove(md)
# join per material
bymat = {}
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    if len(o.material_slots) == 1 and o.material_slots[0].material:
        bymat.setdefault(o.material_slots[0].material.name, []).append(o)
for name, objs in bymat.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.object
    j.name = "m_" + name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=OUTGLB, export_format="GLB", export_apply=True, export_materials="EXPORT", export_yup=True)
print("EXPORTED", OUTGLB, os.path.getsize(OUTGLB) // 1024, "KB", len(bymat), "materials", flush=True)
print("MATS", sorted(bymat.keys()))
