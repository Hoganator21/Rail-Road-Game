"""Export the detailed exteriors to Godot as one mesh per unit with paint-zone materials.
python export_ext.py -- OUTDIR [kind ...]
Materials are renamed to zones the game recolors/weathers in its own shader:
  paint_body (two-tone split by height), paint_band, paint_pin, paint_frame, paint_rail,
  plus fixed: glass, chrome, lamp, numberboard, black, rubber, steel, wheel, tread, grille, hose, red.
Painted lettering is removed and replaced by marker empties (game draws the text so it can change):
  let_hood_L/R (road name), let_cab_L/R (unit number). Empty scale.x = text height in metres."""
import bpy, sys, os, math, json
a = sys.argv[sys.argv.index("--") + 1:]
outdir = a[0]
kinds = a[1:] or ["sd70ace", "es44ac", "gp38"]
os.makedirs(outdir, exist_ok=True)
ZONE = {"body": "paint_body", "band": "paint_band", "cream_pin": "paint_pin", "frame_black": "paint_frame",
        "truck_steel": "paint_frame", "safety_yellow": "paint_rail", "rail_white": "paint_rail",
        "loco_glass": "glass", "chrome": "chrome", "headlamp": "lamp", "lamp_lens": "lamp_lens",
        "numberboard": "numberboard", "matte_black": "black", "rubber": "rubber", "plain_steel": "steel",
        "wheel_steel": "wheel", "wheel_tread": "tread", "grille_dark": "grille", "air_hose": "hose", "glad_red": "red"}
meta = {}
for kind in kinds:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    exec(open("/home/claude/cabdesign/exteriors.py").read())
    e = build_loco(kind, LIVERIES["s8"], name=kind)
    s = dict(SPEC[kind])
    # lettering -> markers
    markers = []
    for o in list(bpy.data.objects):
        if o.type == "FONT":
            side = "L" if o.location.x < 0 else "R"
            nm = ("let_cab_" if o.name.startswith("cabnumber") else "let_hood_") + side
            m = bpy.data.objects.new(nm, None)
            bpy.context.scene.collection.objects.link(m)
            m.parent = e
            m.location = o.location
            m.rotation_euler = o.rotation_euler
            m.scale = (o.data.size, o.data.size, o.data.size)
            markers.append(nm)
            bpy.data.objects.remove(o, do_unlink=True)
    # curves (railings, hoses) -> meshes; apply modifiers
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        if o.type == "CURVE":
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
    if bpy.context.selected_objects:
        bpy.ops.object.convert(target="MESH")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception:
                o.modifiers.remove(md)
    # rename materials to zones
    for mat in list(bpy.data.materials):
        base = mat.name[6:] if mat.name.startswith("paint_") else mat.name
        z = None
        for k, v in ZONE.items():
            if base == k or base.endswith("_" + k):
                z = v
                break
        if z:
            if z in bpy.data.materials and bpy.data.materials[z] != mat:
                mat.user_remap(bpy.data.materials[z])
            else:
                mat.name = z
        else:
            print("UNMAPPED", mat.name)
    # join every mesh into one object under the root
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = "body"
    mw = body.matrix_world.copy()
    body.parent = None
    body.matrix_world = mw
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object, "shade_auto_smooth") else None
    body.parent = e
    for m in bpy.data.objects:
        if m.type == "EMPTY" and m.name.startswith("let_"):
            pass
    path = os.path.join(outdir, kind + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_materials="EXPORT",
                              export_extras=False, export_yup=True, use_selection=False)
    meta[kind] = {"split": s["deck"] + 1.0, "deck": s["deck"], "L": s["L"], "markers": markers,
                  "tris": sum(len(p.vertices) - 2 for p in body.data.polygons)}
    print("EXPORTED", path, os.path.getsize(path) // 1024, "KB", meta[kind]["tris"], "tris", flush=True)
json.dump(meta, open(os.path.join(outdir, "meta.json"), "w"), indent=1)
