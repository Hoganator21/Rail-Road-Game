extends SceneTree
## Screenshots of the Diesel Shop views. xvfb-run godot --path godot --rendering-driver vulkan
##   --resolution 1280x720 --script res://devtools/shop_shots.gd -- OUTDIR [game_model] [views,...] [scheme]
const Shop = preload("res://scripts/shop.gd")
const Livery = preload("res://scripts/livery.gd")
var shop
var views: Array = []
var out := "/tmp"
var frame := 0
var idx := 0

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	out = a[0] if a.size() > 0 else "/tmp"
	var model: String = a[1] if a.size() > 1 else "sd70ace"
	views = (a[2] if a.size() > 2 else "free,hero,cab,trucks,profile,crane,nose,pit").split(",")
	var u := Livery.new_unit(Livery.KIND_OF[model])
	if a.size() > 3:
		Livery.apply_scheme(u, a[3])
		if a.size() > 4:
			var w: Dictionary = u["weather"]
			for k in Livery.LAYERS:
				w[k] = float(a[4])
	shop = Shop.new()
	root.add_child(shop)
	set_meta("u", u)
	set_meta("model", model)

func _process(_d: float) -> bool:
	frame += 1
	if frame == 2:
		shop.size = Vector2(1280, 720)
		shop.show_unit(get_meta("model"), get_meta("u"))
		shop.set_view(views[0], true)
	if frame % 25 == 0:
		var img := root.get_texture().get_image()
		img.save_png("%s/shop_%s.png" % [out, views[idx]])
		print("SHOT ", views[idx])
		idx += 1
		if idx >= views.size():
			return true
		shop.set_view(views[idx], true)
	return false
