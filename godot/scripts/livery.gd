extends RefCounted
## Per-unit paint schemes, identity and earned weathering, and applying them to an exterior model.
## Units are plain Dictionaries so they save straight into a ConfigFile.

const PAINT_SHADER := preload("res://shaders/loco_paint.gdshader")
const LETTER_FONT := preload("res://fonts/BarlowCondensed-Black.ttf")
const EXT_MODEL := {"sd70ace": "res://models_ext/sd70ace.glb", "es44ac": "res://models_ext/es44ac.glb", "gp38": "res://models_ext/gp38.glb"}
const EXT_META := {   # from tools/cabdesign/export_ext.py (metres)
	"sd70ace": {"split": 2.8415, "deck": 1.8415, "roof": 4.42, "L": 22.63, "number": "1201"},
	"es44ac": {"split": 2.8288, "deck": 1.8288, "roof": 4.5, "L": 22.30, "number": "1401"},
	"gp38": {"split": 2.524, "deck": 1.524, "roof": 3.92, "L": 18.04, "number": "2050"},
}
## game loco_model -> exterior kind
const KIND_OF := {"sd70ace": "sd70ace", "modern": "es44ac", "classic": "gp38", "classic_lhf": "gp38"}

const ZONES := ["upper", "lower", "band", "pin", "letter", "frame", "rail"]
const ZONE_NAMES := {"upper": "UPPER BODY", "lower": "LOWER BODY", "band": "BAND", "pin": "PINSTRIPE",
	"letter": "LETTERING", "frame": "FRAME & TRUCKS", "rail": "HANDRAILS"}
const FINISHES := ["GLOSS", "SATIN", "SUN FADED"]

## Heritage palette (the swatch grid in the shop)
const PALETTE := [
	["Maroon", "5c1712"], ["Oxide Red", "7a2a1a"], ["Burnt Orange", "8a3a14"], ["Chocolate", "2a1a12"],
	["Umber", "4a3a2a"], ["Vegas Gold", "c5b358"], ["Harvest Gold", "d9a83a"], ["Cream", "ecd9a6"],
	["Pine", "2c4a2a"], ["Spruce", "1f3a30"], ["Midnight", "1d2a44"], ["Royal Purple", "3a2a5a"],
	["Black", "141414"], ["Graphite", "5a5a55"], ["Silver", "b8b4a8"], ["Safety Yellow", "d9a020"],
]

## Premade schemes. special = anniversary / heritage units you can mix into a consist.
const SCHEMES := {
	"s8_heritage": {"name": "S8 Heritage", "upper": "5c1712", "lower": "2a1a12", "band": "c5b358", "pin": "ecd9a6", "letter": "d9a83a", "frame": "141414", "rail": "d9a020", "finish": 1},
	"pine_gold": {"name": "Pine & Gold", "upper": "2c4a2a", "lower": "141414", "band": "d9a83a", "pin": "ecd9a6", "letter": "d9a83a", "frame": "141414", "rail": "d9a020", "finish": 1},
	"midnight": {"name": "Midnight", "upper": "1d2a44", "lower": "121418", "band": "b8b4a8", "pin": "ecd9a6", "letter": "b8b4a8", "frame": "141414", "rail": "b8b4a8", "finish": 0},
	"rust_belt": {"name": "Rust Belt", "upper": "8a3a14", "lower": "3a2416", "band": "ecd9a6", "pin": "2a1a12", "letter": "ecd9a6", "frame": "141414", "rail": "d9a020", "finish": 1},
	"anniv_25": {"name": "25th Anniversary", "special": true, "upper": "ecd9a6", "lower": "5c1712", "band": "d9a83a", "pin": "5c1712", "letter": "5c1712", "frame": "141414", "rail": "5c1712", "finish": 0},
	"heritage_dixie": {"name": "Heritage: Dixie Line", "special": true, "upper": "1f3a30", "lower": "1f3a30", "band": "ecd9a6", "pin": "d9a83a", "letter": "ecd9a6", "frame": "141414", "rail": "ecd9a6", "finish": 1},
	"heritage_grain": {"name": "Heritage: Prairie Grain", "special": true, "upper": "d9a83a", "lower": "4a3a2a", "band": "5c1712", "pin": "ecd9a6", "letter": "5c1712", "frame": "141414", "rail": "5c1712", "finish": 1},
}
const SCHEME_ORDER := ["s8_heritage", "pine_gold", "midnight", "rust_belt", "anniv_25", "heritage_dixie", "heritage_grain"]

## Bare-metal and fixed parts: colour, metallic, roughness (Blender's procedural colours don't export)
const FIXED := {
	"steel": [Color(0.3, 0.3, 0.29), 0.7, 0.45], "wheel": [Color(0.09, 0.08, 0.07), 0.7, 0.55],
	"tread": [Color(0.62, 0.6, 0.58), 1.0, 0.25], "grille": [Color(0.04, 0.04, 0.04), 0.5, 0.5],
	"black": [Color(0.025, 0.025, 0.025), 0.0, 0.65], "hose": [Color(0.03, 0.03, 0.03), 0.0, 0.6],
	"rubber": [Color(0.02, 0.02, 0.02), 0.0, 0.8], "chrome": [Color(0.85, 0.85, 0.83), 1.0, 0.15],
	"red": [Color(0.55, 0.06, 0.03), 0.0, 0.5],
}
const LAYERS := ["grime", "dust", "soot", "brake", "fade", "rust"]
const LAYER_NAMES := {"grime": "ROAD GRIME", "dust": "DUST", "soot": "EXHAUST SOOT", "brake": "BRAKE & SAND DUST", "fade": "SUN FADE", "rust": "RUST & CHIPS"}

static func new_unit(kind: String, idx: int = 0, rng_seed: int = 0) -> Dictionary:
	var u := {"scheme": "s8_heritage", "road": "S8", "marks": "S8RR", "number": "", "weather": {}}
	for z in ZONES:
		u[z] = SCHEMES["s8_heritage"][z]
	u["finish"] = SCHEMES["s8_heritage"]["finish"]
	var base := int(EXT_META[kind]["number"])
	u["number"] = str(base + idx)
	# a unit off the road comes in with some honest miles on it
	u["weather"] = {"grime": 0.25, "dust": 0.15, "soot": 0.3, "brake": 0.3, "fade": 0.1, "rust": 0.05, "days": 400.0}
	return u

static func apply_scheme(u: Dictionary, id: String) -> void:
	var s: Dictionary = SCHEMES[id]
	u["scheme"] = id
	for z in ZONES:
		u[z] = s[z]
	u["finish"] = s["finish"]
	repaint(u)

static func scheme_name(u: Dictionary) -> String:
	if SCHEMES.has(u.get("scheme", "")):
		return SCHEMES[u["scheme"]]["name"]
	return "Custom"

static func color_name(hex: String) -> String:
	for p in PALETTE:
		if p[1] == hex.to_lower():
			return p[0]
	return "#" + hex.to_upper()

static func random_number(rng: RandomNumberGenerator) -> String:
	return str(rng.randi_range(1000, 9899))

# ---------------------------------------------------------------- weathering (earned)
## Call while running. env: {"wet": 0..1, "dusty": 0..1, "sun": 0..1}. Until weather and regions exist
## the game passes the default "clear, light dust".
static func wear(u: Dictionary, dt_s: float, miles: float, notch: int, braking: float, sanding: bool, env: Dictionary) -> void:
	var w: Dictionary = u["weather"]
	var wet: float = env.get("wet", 0.0)
	var dusty: float = env.get("dusty", 0.2)
	var hours := dt_s / 3600.0
	# road grime: ~1500 miles to get properly dirty, twice as fast on wet rail
	w["grime"] = minf(1.0, w["grime"] + miles / 1500.0 * (1.0 + wet))
	# dust: dry dusty territory; rain rinses some back off
	w["dust"] = clampf(w["dust"] + miles / 900.0 * dusty * (1.0 - wet) - hours * wet * 0.05, 0.0, 1.0)
	# exhaust soot: hours in the high notches
	if notch >= 6:
		w["soot"] = minf(1.0, w["soot"] + hours / 60.0 * (1.0 + 0.5 * (notch - 6)))
	# brake shoes and sand
	w["brake"] = minf(1.0, w["brake"] + hours * braking / 8.0 + (hours / 12.0 if sanding else 0.0))
	# outdoor days: sun fade and rust (repaint only)
	var days := hours / 24.0 * 6.0     # paint ages faster than play time: fade shows after a few dozen hours of running
	w["days"] = w["days"] + days
	w["fade"] = minf(1.0, w["fade"] + days / 15.0 * env.get("sun", 0.6))
	w["rust"] = minf(1.0, w["rust"] + days / 60.0 + miles / 3000.0 * wet)

static func wash(u: Dictionary) -> void:
	var w: Dictionary = u["weather"]
	w["grime"] = 0.0
	w["dust"] = 0.0
	w["brake"] = 0.05
	w["soot"] = w["soot"] * 0.45     # the roof never comes fully clean

static func repaint(u: Dictionary) -> void:
	var w: Dictionary = u["weather"]
	for k in LAYERS:
		w[k] = 0.0
	w["days"] = 0.0

# ---------------------------------------------------------------- applying to a model
static func load_exterior(kind: String) -> Node3D:
	var ps: PackedScene = load(EXT_MODEL[kind])
	var n: Node3D = ps.instantiate()
	n.set_meta("kind", kind)
	return n

## Re-colour and weather a model made by load_exterior. preview_fresh shows it clean (for comparing).
static func apply(model: Node3D, u: Dictionary, preview_fresh: bool = false) -> void:
	var kind: String = model.get_meta("kind")
	var meta: Dictionary = EXT_META[kind]
	var w: Dictionary = u["weather"]
	var mats: Dictionary = model.get_meta("paint_mats", {})
	if mats.is_empty():
		for mi in model.find_children("*", "MeshInstance3D", true, false):
			var m: MeshInstance3D = mi
			for i in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(i)
				var nm: String = src.resource_name if src else ""
				var zone := -1
				match nm:
					"paint_body": zone = 0
					"paint_band", "paint_pin": zone = 1
					"paint_frame": zone = 2
					"paint_rail": zone = 3
					"steel", "wheel", "tread", "grille", "black", "hose", "rubber", "chrome", "red":
						zone = 4
				if zone < 0:
					continue
				var sm := ShaderMaterial.new()
				sm.shader = PAINT_SHADER
				sm.set_shader_parameter("zone", zone)
				if zone == 4:
					var fx: Array = FIXED[nm]
					sm.set_shader_parameter("color_a", fx[0])
					sm.set_shader_parameter("metallic_v", fx[1])
					sm.set_shader_parameter("base_rough", fx[2])
				m.set_surface_override_material(i, sm)
				mats[sm] = nm
		model.set_meta("paint_mats", mats)
	for sm in mats:
		var nm: String = mats[sm]
		var mat: ShaderMaterial = sm
		match nm:
			"paint_body":
				mat.set_shader_parameter("color_a", Color(u["upper"]))
				mat.set_shader_parameter("color_b", Color(u["lower"]))
			"paint_band":
				mat.set_shader_parameter("color_a", Color(u["band"]))
			"paint_pin":
				mat.set_shader_parameter("color_a", Color(u["pin"]))
			"paint_frame":
				mat.set_shader_parameter("color_a", Color(u["frame"]))
			"paint_rail":
				mat.set_shader_parameter("color_a", Color(u["rail"]))
		mat.set_shader_parameter("split_y", meta["split"])
		mat.set_shader_parameter("deck_y", meta["deck"])
		mat.set_shader_parameter("roof_y", meta["roof"])
		if nm.begins_with("paint"):
			mat.set_shader_parameter("finish", float(u["finish"]) * 0.5)
		for k in LAYERS:
			mat.set_shader_parameter(k, 0.0 if preview_fresh else float(w.get(k, 0.0)))
	_letters(model, u, meta)

static func _letters(model: Node3D, u: Dictionary, _meta: Dictionary) -> void:
	for mk in model.find_children("let_*", "Node3D", true, false):
		var lbl: Label3D = mk.get_node_or_null("txt")
		if lbl == null:
			lbl = Label3D.new()
			lbl.name = "txt"
			lbl.font = LETTER_FONT
			lbl.font_size = 128
			lbl.outline_size = 0
			lbl.pixel_size = 1.0 / 128.0       # 1 em = 1 m, the marker's scale sets the real size
			lbl.shaded = true
			lbl.double_sided = false
			lbl.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
			lbl.rotation = Vector3(-PI / 2.0, 0.0, 0.0)
			lbl.position = Vector3(0, 0.004, 0)
			mk.add_child(lbl)
		var cab: bool = mk.name.begins_with("let_cab")
		lbl.text = str(u["number"] if cab else u["road"])
		lbl.modulate = Color(u["letter"])

# ---------------------------------------------------------------- the fleet (saved per locomotive kind)
const FLEET_FILE := "user://fleet.cfg"
const MAX_UNITS := 4

static func load_fleet() -> Dictionary:
	var f := {}
	var cf := ConfigFile.new()
	if cf.load(FLEET_FILE) == OK:
		for k in EXT_META:
			var arr = cf.get_value("fleet", k, [])
			if arr is Array:
				f[k] = arr
	for k in EXT_META:
		if not f.has(k):
			f[k] = []
		while (f[k] as Array).size() < MAX_UNITS:
			f[k].append(new_unit(k, (f[k] as Array).size()))
		for u in f[k]:
			_fill(u, k)
	return f

## older saves / hand edits: make sure every key exists
static func _fill(u: Dictionary, k: String) -> void:
	var d := new_unit(k)
	for key in d:
		if not u.has(key):
			u[key] = d[key]
	for key in d["weather"]:
		if not (u["weather"] as Dictionary).has(key):
			u["weather"][key] = d["weather"][key]

static func save_fleet(f: Dictionary) -> void:
	var cf := ConfigFile.new()
	for k in f:
		cf.set_value("fleet", k, f[k])
	cf.save(FLEET_FILE)
