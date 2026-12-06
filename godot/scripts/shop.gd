extends SubViewportContainer
## Diesel Shop bay: its own little 3D world (own World3D) with the locomotive over the pit, the shop
## lights, a free orbit camera that stays inside the building, and set-up snapshot views.
## The menus live in shop_ui.gd on top of this.

const Livery = preload("res://scripts/livery.gd")
const SHOP_MODEL := "res://models_ext/shop.glb"
const SURF := preload("res://shaders/shop_surface.gdshader")

## material name in shop.glb -> [mode, color_a, color_b, rough, metal, emit, scale]
const MATS := {
	"floor": [0, Color(0.17, 0.162, 0.15), Color(0.27, 0.255, 0.235), 0.7, 0.0, 0.0, 0.35],
	"pit": [0, Color(0.16, 0.155, 0.145), Color(0.25, 0.24, 0.22), 0.7, 0.0, 0.0, 0.8],
	"wallconc": [0, Color(0.2, 0.195, 0.185), Color(0.3, 0.29, 0.27), 0.85, 0.0, 0.0, 0.35],
	"ballast": [0, Color(0.3, 0.29, 0.27), Color(0.42, 0.4, 0.37), 0.95, 0.0, 0.0, 2.0],
	"brick": [1, Color(0.24, 0.085, 0.05), Color(0.16, 0.06, 0.04), 0.9, 0.0, 0.0, 1.0],
	"tin": [2, Color(0.32, 0.33, 0.31), Color(0, 0, 0), 0.6, 0.5, 0.0, 1.0],
	"roof": [2, Color(0.2, 0.2, 0.19), Color(0, 0, 0), 0.6, 0.5, 0.0, 1.0],
	"paint_shop_green": [3, Color(0.17, 0.24, 0.2), Color(0, 0, 0), 0.55, 0.0, 0.0, 1.0],
	"paint_worn_yellow": [3, Color(0.8, 0.58, 0.05), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"paint_toolbox_red": [3, Color(0.5, 0.04, 0.03), Color(0, 0, 0), 0.25, 0.0, 0.0, 1.0],
	"paint_blue_flag": [3, Color(0.03, 0.12, 0.5), Color(0, 0, 0), 0.45, 0.0, 0.0, 1.0],
	"paint_drum_blue": [3, Color(0.05, 0.12, 0.3), Color(0, 0, 0), 0.45, 0.0, 0.0, 1.0],
	"paint_drum_black": [3, Color(0.03, 0.03, 0.03), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"paint_spill_pallet": [3, Color(0.75, 0.55, 0.03), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"paint_hopper0": [3, Color(0.25, 0.12, 0.07), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"paint_hopper1": [3, Color(0.25, 0.12, 0.07), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"paint_hopper2": [3, Color(0.25, 0.12, 0.07), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"paint_hopper3": [3, Color(0.25, 0.12, 0.07), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"plat_grate": [3, Color(0.12, 0.12, 0.115), Color(0, 0, 0), 0.6, 0.6, 0.0, 1.0],
	"floor_yellow": [4, Color(0.62, 0.46, 0.06), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"floor_white": [4, Color(0.62, 0.6, 0.55), Color(0, 0, 0), 0.65, 0.0, 0.0, 1.0],
	"black2": [4, Color(0.02, 0.02, 0.02), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"chrome2": [4, Color(0.8, 0.8, 0.78), Color(0, 0, 0), 0.18, 1.0, 0.0, 1.0],
	"wood_bench": [4, Color(0.26, 0.16, 0.09), Color(0, 0, 0), 0.75, 0.0, 0.0, 1.0],
	"pegboard": [4, Color(0.55, 0.45, 0.3), Color(0, 0, 0), 0.8, 0.0, 0.0, 1.0],
	"ext_red": [4, Color(0.6, 0.03, 0.02), Color(0, 0, 0), 0.35, 0.0, 0.0, 1.0],
	"ext_sign": [4, Color(0.6, 0.03, 0.02), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"sign_white": [4, Color(0.88, 0.86, 0.8), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"sign_green": [4, Color(0.05, 0.3, 0.12), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"shop_name": [4, Color(0.86, 0.66, 0.22), Color(0, 0, 0), 0.5, 0.0, 0.0, 1.0],
	"crane_txt": [4, Color(0.03, 0.03, 0.03), Color(0, 0, 0), 0.6, 0.0, 0.0, 1.0],
	"rail_head": [4, Color(0.5, 0.48, 0.45), Color(0, 0, 0), 0.3, 1.0, 0.0, 1.0],
	"highbay_lamp": [4, Color(1.0, 0.86, 0.66), Color(0, 0, 0), 0.4, 0.0, 6.0, 1.0],
	"pitlamp": [4, Color(1.0, 0.9, 0.75), Color(0, 0, 0), 0.4, 0.0, 3.0, 1.0],
}
## Locomotive geometry per exterior kind (metres): truck centres, cab centre from the front.
const GEOM := {"sd70ace": {"tc": 15.27, "cab": 3.3}, "es44ac": {"tc": 16.15, "cab": 3.3}, "gp38": {"tc": 10.36, "cab": 4.35}}
const VIEW_ORDER := ["hero", "cab", "trucks", "profile", "crane", "nose", "pit", "free"]
const VIEW_NAMES := {"hero": "HERO 3/4", "cab": "CAB 3/4", "trucks": "TRUCKS", "profile": "PROFILE", "crane": "CRANE VIEW",
	"nose": "NOSE ON", "pit": "FROM THE PIT", "free": "FREE"}
const BX := 9.5
const Z_FRONT := -24.0
const Z_BACK := 26.0

var vp: SubViewport
var world: Node3D
var cam: Camera3D
var env: Environment
var loco: Node3D
var kind := "sd70ace"
var unit: Dictionary = {}
var L := 22.6
var work_lights: Array = []
var bay_lights: Array = []
var headlights: Array = []
var sun: DirectionalLight3D
# camera state
var view := "free"
var yaw := 0.6
var pitch := 0.12
var dist := 15.0
var focus_z := 0.0
var cam_from := Transform3D()
var cam_to := Transform3D()
var fov_to := 50.0
var blend := 1.0
var nudge := Vector2.ZERO          # snapshot fine adjust (yaw, pitch offsets in radians)
var moving_t := 0.0                # seconds since the camera last moved (menus fade while moving)
var drag := false
var touches := {}
var pinch0 := 0.0
var shop_light_mode := 0           # 0 shop lights, 1 work lights only, 2 everything
var headlight_on := true
var exposure := 0.0
var lens_mm := 0.0                 # 0 = the view's own lens

func _ready() -> void:
	stretch = true
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_PASS
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	vp.positional_shadow_atlas_size = 4096
	add_child(vp)
	world = Node3D.new()
	vp.add_child(world)
	_build_env()
	_build_bay()
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 400.0
	world.add_child(cam)
	cam.current = true

func _build_env() -> void:
	env = Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.35, 0.5, 0.72)
	sm.sky_horizon_color = Color(0.85, 0.82, 0.76)
	sm.ground_bottom_color = Color(0.3, 0.28, 0.25)
	sm.ground_horizon_color = Color(0.7, 0.66, 0.6)
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.44)
	env.ambient_light_energy = 0.22
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.2
	# dusty shop air: the sun through the clerestory windows shows up as shafts (desktop renderer)
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.006
	env.volumetric_fog_albedo = Color(0.9, 0.82, 0.7)
	env.volumetric_fog_anisotropy = 0.6
	env.volumetric_fog_length = 48.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 0.95
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)

func _surf(spec: Array) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SURF
	m.set_shader_parameter("mode", spec[0])
	m.set_shader_parameter("color_a", spec[1])
	m.set_shader_parameter("color_b", spec[2])
	m.set_shader_parameter("rough", spec[3])
	m.set_shader_parameter("metal", spec[4])
	m.set_shader_parameter("emit", spec[5])
	m.set_shader_parameter("scale", spec[6])
	return m

func _build_bay() -> void:
	var bay: Node3D = (load(SHOP_MODEL) as PackedScene).instantiate()
	world.add_child(bay)
	var cache := {}
	for mi in bay.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i)
			var nm: String = src.resource_name if src else ""
			if nm == "window_glass":
				var g := StandardMaterial3D.new()
				g.albedo_color = Color(0.55, 0.55, 0.45, 0.55)
				g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				g.roughness = 0.45
				g.emission_enabled = true
				g.emission = Color(0.9, 0.9, 0.85)
				g.emission_energy_multiplier = 0.35
				m.set_surface_override_material(i, g)
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif MATS.has(nm):
				if not cache.has(nm):
					cache[nm] = _surf(MATS[nm])
				m.set_surface_override_material(i, cache[nm])
	# sun: low afternoon light through the windows and the open door
	sun = DirectionalLight3D.new()
	sun.rotation = Vector3(deg_to_rad(-32), deg_to_rad(28), 0)
	sun.light_color = Color(1.0, 0.88, 0.72)
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	sun.light_volumetric_fog_energy = 2.5
	sun.directional_shadow_max_distance = 70.0
	world.add_child(sun)
	# high-bay pendants over the bay (the ones nearest the unit carry real light)
	for z in [-15.0, -9.0, -3.0, 3.0, 9.0, 15.0]:
		for x in [-4.5, 4.5]:
			var s := SpotLight3D.new()
			s.position = Vector3(x, 8.8, z)
			s.rotation = Vector3(-PI / 2.0, 0, 0)
			s.spot_range = 14.0
			s.spot_angle = 52.0
			s.spot_angle_attenuation = 0.8
			s.light_energy = 5.0
			s.light_color = Color(1.0, 0.86, 0.7)
			s.light_volumetric_fog_energy = 0.4
			world.add_child(s)
			bay_lights.append(s)
	# portable work lights: key on the nose quarter, cool rim from the rear, soft side fill
	work_lights.append(_spot(Vector3(6.5, 5.5, -13.3), Vector3(0.5, 2.4, -3.0), Color(1.0, 0.82, 0.62), 24.0, true))
	work_lights.append(_spot(Vector3(-6.0, 6.0, 13.3), Vector3(0, 2.5, 2.0), Color(0.7, 0.8, 1.0), 20.0, false))
	work_lights.append(_spot(Vector3(7.0, 3.0, 4.0), Vector3(0, 2.0, 4.0), Color(1.0, 0.9, 0.8), 14.0, false))
	_worklight_stand(Vector3(7.6, 0, -8.8))

func _spot(pos: Vector3, target: Vector3, col: Color, energy: float, shadow: bool) -> SpotLight3D:
	var s := SpotLight3D.new()
	world.add_child(s)
	s.position = pos
	s.look_at(target, Vector3.UP)
	s.spot_range = 30.0
	s.spot_angle = 38.0
	s.spot_angle_attenuation = 1.5
	s.light_energy = energy
	s.light_color = col
	s.shadow_enabled = shadow
	s.light_volumetric_fog_energy = 0.3
	return s

func _worklight_stand(p: Vector3) -> void:
	var y := StandardMaterial3D.new()
	y.albedo_color = Color(0.8, 0.58, 0.05)
	y.roughness = 0.5
	var pole := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.025
	cm.bottom_radius = 0.025
	cm.height = 2.4
	pole.mesh = cm
	pole.material_override = y
	pole.position = p + Vector3(0, 1.2, 0)
	world.add_child(pole)
	var head := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.5, 0.35, 0.2)
	head.mesh = bm
	var hm := StandardMaterial3D.new()
	hm.albedo_color = Color(0.03, 0.03, 0.03)
	head.material_override = hm
	head.position = p + Vector3(0, 2.5, 0)
	world.add_child(head)

## Put a unit in the bay. game_model: the game's loco id (sd70ace / modern / classic / classic_lhf).
func show_unit(game_model: String, u: Dictionary) -> void:
	var k: String = Livery.KIND_OF[game_model]
	unit = u
	if loco == null or kind != k:
		if loco:
			loco.queue_free()
		kind = k
		loco = Livery.load_exterior(kind)
		world.add_child(loco)
		L = float(Livery.EXT_META[kind]["L"])
		_chocks()
		_headlights()
	Livery.apply(loco, unit)
	_set_lights()
	if view == "free":
		free_from("hero")
	else:
		set_view(view, true)

func refresh(preview_fresh: bool = false) -> void:
	if loco:
		Livery.apply(loco, unit, preview_fresh)

func _chocks() -> void:
	for c in get_tree().get_nodes_in_group("shop_chock"):
		c.queue_free()
	var y := StandardMaterial3D.new()
	y.albedo_color = Color(0.8, 0.58, 0.05)
	for sx in [-1.0, 1.0]:
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.1, 0.12, 0.3)
		mi.mesh = bm
		mi.material_override = y
		var tz := -float(GEOM[kind]["tc"]) / 2.0 - 2.4
		mi.position = Vector3(sx * 0.72, 0.06, tz)
		mi.add_to_group("shop_chock")
		world.add_child(mi)

func _headlights() -> void:
	for h in headlights:
		h.queue_free()
	headlights.clear()
	var s := SpotLight3D.new()
	s.position = Vector3(0, 2.6 if kind != "gp38" else 3.3, -L / 2.0 - 0.1)
	s.rotation = Vector3(deg_to_rad(-4), 0, 0)
	s.spot_range = 40.0
	s.spot_angle = 14.0
	s.light_energy = 6.0
	s.light_color = Color(1.0, 0.95, 0.85)
	world.add_child(s)
	headlights.append(s)

func _set_lights() -> void:
	for s in bay_lights:
		(s as Light3D).visible = shop_light_mode != 1
	for s in work_lights:
		(s as Light3D).visible = true
	for h in headlights:
		(h as Light3D).visible = headlight_on
	env.tonemap_exposure = pow(2.0, exposure)

func cycle_lights(d: int) -> String:
	shop_light_mode = (shop_light_mode + d + 3) % 3
	_set_lights()
	return light_name()

func light_name() -> String:
	return ["SHOP LIGHTS", "WORK LIGHTS", "ALL LIGHTS"][shop_light_mode]

func set_headlight(on: bool) -> void:
	headlight_on = on
	_set_lights()

func set_exposure(e: float) -> void:
	exposure = clampf(e, -1.5, 1.5)
	_set_lights()

# ---------------------------------------------------------------- cameras
static func _vfov(mm: float) -> float:
	return rad_to_deg(2.0 * atan(18.0 / mm * 9.0 / 16.0))

## A snapshot view: [position, target, lens mm] in game space (front of the unit toward -z).
func view_spec(v: String) -> Array:
	var tc: float = GEOM[kind]["tc"]
	var cabz := -L / 2.0 + float(GEOM[kind]["cab"])
	var f := -L / 2.0
	match v:
		"hero": return [Vector3(7.4, 1.55, f - 8.5 + 1.8), Vector3(-0.4, 2.6, -2.0), 26.0]
		"cab": return [Vector3(3.4, 4.3, cabz - 2.4), Vector3(0.6, 3.6, cabz + 1.2), 30.0]
		"trucks": return [Vector3(3.9, 0.42, -tc / 2.0 - 3.6), Vector3(1.3, 0.85, -tc / 2.0 + 1.0), 22.0]
		"profile": return [Vector3(8.6, 2.3, 2.0), Vector3(0.0, 2.3, 0.0), 16.0]
		"crane": return [Vector3(-5.6, 8.4, L / 2.0 + 5.0), Vector3(0.4, 2.0, -1.0), 24.0]
		"nose": return [Vector3(0.0, 1.45, f - 9.0), Vector3(0.0, 2.7, f), 50.0]
		"pit": return [Vector3(0.0, -0.75, f - 2.2), Vector3(0.0, 2.6, f + 3.5), 16.0]
	return []

func set_view(v: String, instant: bool = false) -> void:
	view = v
	nudge = Vector2.ZERO
	if v == "free":
		_free_target(instant)
		return
	var s := view_spec(v)
	var t := Transform3D(Basis(), s[0]).looking_at(s[1], Vector3.UP)
	_go(t, _vfov(lens_mm if lens_mm > 0.0 else s[2]), instant)

func set_lens(mm: float) -> void:
	lens_mm = mm
	if view != "free":
		set_view(view)

func _go(t: Transform3D, fov: float, instant: bool) -> void:
	cam_from = cam.global_transform
	cam_to = t
	fov_to = fov
	blend = 1.0 if instant else 0.0
	if instant:
		cam.global_transform = t
		cam.fov = fov
	moving_t = 0.0

## Glide the free camera to a zone (used by the paint menu: body, trucks, rails...).
func frame_zone(z: String) -> void:
	match z:
		"frame":
			set_view("trucks")
		"rail":
			view = "free"; yaw = 0.9; pitch = 0.32; dist = 9.0; focus_z = -2.0; _free_target(false)
		_:
			set_view("profile")

## Switch to the free camera, starting from where a snapshot view stands (so orbiting starts there).
func free_from(v: String) -> void:
	var s := view_spec(v)
	var p: Vector3 = s[0]
	focus_z = clampf((s[1] as Vector3).z, -L / 2.0, L / 2.0)
	var d := p - Vector3(0, 2.4, focus_z)
	dist = clampf(d.length(), 4.5, 24.0)
	pitch = clampf(asin(d.y / d.length()), -0.12, 1.25)
	yaw = atan2(d.x, -d.z)
	set_view("free")

func _free_pos() -> Array:
	var tgt := Vector3(0, 2.4, focus_z)
	var dir := Vector3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))
	var d := dist
	var p := tgt + dir * d
	# never inside the locomotive: back the camera out along its ray
	for i in 40:
		if absf(p.x) < 1.8 and p.y < 4.9 and absf(p.z) < L / 2.0 + 0.4:
			d += 0.5
			p = tgt + dir * d
		else:
			break
	p.x = clampf(p.x, -BX + 0.6, BX - 0.6)
	p.y = clampf(p.y, 0.35, 10.0)
	p.z = clampf(p.z, Z_FRONT + 0.6, Z_BACK - 0.6)
	return [p, tgt]

func _free_target(instant: bool) -> void:
	var pt := _free_pos()
	_go(Transform3D(Basis(), pt[0]).looking_at(pt[1], Vector3.UP), _vfov(lens_mm if lens_mm > 0.0 else 22.0), instant)

func orbit(dyaw: float, dpitch: float) -> void:
	if view != "free":
		# snapshot views only allow a small nudge so the composition holds
		nudge = Vector2(clampf(nudge.x + dyaw, -0.12, 0.12), clampf(nudge.y + dpitch, -0.08, 0.08))
		var s := view_spec(view)
		var base := Transform3D(Basis(), s[0]).looking_at(s[1], Vector3.UP)
		cam_to = Transform3D(base.basis.rotated(Vector3.UP, -nudge.x).rotated(base.basis.x, nudge.y), base.origin)
		blend = maxf(blend, 0.85)
		cam_from = cam.global_transform
		return
	yaw += dyaw
	pitch = clampf(pitch + dpitch, -0.12, 1.25)
	_free_target(true)

func zoom(f: float) -> void:
	if view != "free":
		return
	dist = clampf(dist * f, 4.5, 24.0)
	_free_target(true)

func slide(dz: float) -> void:
	if view != "free":
		return
	focus_z = clampf(focus_z + dz, -L / 2.0, L / 2.0)
	_free_target(true)

func _process(delta: float) -> void:
	moving_t += delta
	if blend < 1.0:
		blend = minf(1.0, blend + delta * 1.4)
		var k := blend * blend * (3.0 - 2.0 * blend)
		cam.global_transform = cam_from.interpolate_with(cam_to, k)
		cam.fov = lerpf(cam.fov, fov_to, k)
		moving_t = 0.0
	# controller: right stick orbit, triggers zoom, left stick slides along the unit
	var rs := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	if rs.length() > 0.2:
		orbit(rs.x * delta * 1.8, -rs.y * delta * 1.2)
		moving_t = 0.0
	var tz := Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) - Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT)
	if absf(tz) > 0.15:
		zoom(1.0 - tz * delta * 1.2)
		moving_t = 0.0
	var ls := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	if absf(ls) > 0.3 and view == "free" and visible:
		slide(ls * delta * 8.0)
		moving_t = 0.0

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		var mb := e as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT or mb.button_index == MOUSE_BUTTON_RIGHT:
			drag = mb.pressed
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom(0.9)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom(1.1)
	elif e is InputEventMouseMotion and drag and touches.size() < 2:
		var mm := e as InputEventMouseMotion
		orbit(mm.relative.x * 0.006, mm.relative.y * 0.004)
		moving_t = 0.0
	elif e is InputEventScreenTouch:
		var st := e as InputEventScreenTouch
		if st.pressed:
			touches[st.index] = st.position
		else:
			touches.erase(st.index)
		if touches.size() == 2:
			var v: Array = touches.values()
			pinch0 = (v[0] as Vector2).distance_to(v[1])
	elif e is InputEventScreenDrag:
		var sd := e as InputEventScreenDrag
		touches[sd.index] = sd.position
		if touches.size() == 2:
			var v: Array = touches.values()
			var d := (v[0] as Vector2).distance_to(v[1])
			if pinch0 > 0.0:
				zoom(pinch0 / maxf(d, 1.0))
			pinch0 = d
			moving_t = 0.0

## Save what the camera sees (the 3D only, no menus) and return the file path.
func take_photo() -> String:
	var img := vp.get_texture().get_image()
	var stamp := Time.get_datetime_string_from_system().replace(":", "-").replace("T", "_")
	var dir := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES)
	if dir == "" or OS.has_feature("mobile"):
		dir = OS.get_user_data_dir()
	dir = dir.path_join("Sand & 8")
	DirAccess.make_dir_recursive_absolute(dir)
	var path := dir.path_join("S8_%s_%s.png" % [str(unit.get("number", "")), stamp])
	img.save_png(path)
	return path
