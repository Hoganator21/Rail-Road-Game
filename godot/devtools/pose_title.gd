extends SceneTree
## Poses the three locomotives side by side, noses toward the camera, and saves a still.
## Placeholder art for title-screen layout mockups (exteriors get rebuilt later).
## xvfb-run godot --path godot --rendering-driver vulkan --resolution 1920x1080 --script ../tools/pose_title.gd -- OUT.png

const CabBuilder = preload("res://scripts/cab.gd")

func _init() -> void:
	var out := "/tmp/title_pose.png"
	for a in OS.get_cmdline_user_args():
		if a.ends_with(".png"):
			out = a
	var root3 := Node3D.new()
	get_root().add_child(root3)
	# sky, sun, fog: late-afternoon golden light
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.32, 0.45, 0.66)
	sm.sky_horizon_color = Color(0.86, 0.72, 0.55)
	sm.ground_horizon_color = Color(0.6, 0.52, 0.42)
	sm.ground_bottom_color = Color(0.2, 0.18, 0.15)
	sm.sun_angle_max = 12.0
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.05
	env.fog_enabled = true
	env.fog_light_color = Color(0.85, 0.74, 0.6)
	env.fog_density = 0.0015
	env.ssao_enabled = true
	env.glow_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	root3.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-16), deg_to_rad(-140), 0)), Vector3.ZERO)
	sun.light_color = Color(1.0, 0.86, 0.68)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120.0
	root3.add_child(sun)
	# ground, ballast, ties and rails for three parallel tracks
	var ground := MeshInstance3D.new()
	var gp := PlaneMesh.new()
	gp.size = Vector2(600, 600)
	ground.mesh = gp
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.36, 0.38, 0.24)
	gm.roughness = 1.0
	ground.material_override = gm
	ground.position.y = -3.95
	root3.add_child(ground)
	var bal := StandardMaterial3D.new()
	bal.albedo_texture = load("res://textures/ballast.png")
	bal.uv1_triplanar = true
	bal.uv1_scale = Vector3(0.4, 0.4, 0.4)
	bal.roughness = 1.0
	var tie := StandardMaterial3D.new()
	tie.albedo_color = Color(0.2, 0.15, 0.11)
	tie.roughness = 0.95
	var rail := StandardMaterial3D.new()
	rail.albedo_color = Color(0.42, 0.38, 0.34)
	rail.metallic = 0.85
	rail.roughness = 0.35
	var xs := [-5.2, 0.0, 5.2]
	for x in xs:
		_box(root3, Vector3(4.2, 0.35, 140), Vector3(x, -3.93, 40), bal)
		for k in range(-30, 260):
			_box(root3, Vector3(2.6, 0.16, 0.24), Vector3(x, -3.82, -15.0 + k * 0.6), tie)
		for s in [-0.72, 0.72]:
			_box(root3, Vector3(0.08, 0.16, 140), Vector3(x + s, -3.68, 40), rail)
	# the three locomotives, noses toward the camera, slightly staggered
	var lineup := [["sd70ace", -5.2, 1.5], ["modern", 0.0, -1.0], ["classic", 5.2, 2.5]]
	for l in lineup:
		var cb = CabBuilder.new()
		var model: Node3D = cb.build(l[0], true, true)
		model.position = Vector3(l[1], 0.0, l[2])
		root3.add_child(model)
	var cam := Camera3D.new()
	cam.fov = 38.0
	root3.add_child(cam)
	cam.transform = Transform3D(Basis(), Vector3(-9.5, -2.6, -19.0)).looking_at(Vector3(1.0, -1.6, 4.0), Vector3.UP)
	cam.current = true
	for i in 12:
		await process_frame
	var img := get_root().get_texture().get_image()
	img.save_png(out)
	print("SAVED ", out)
	quit()

func _box(p: Node, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	p.add_child(mi)
