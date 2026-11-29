extends CanvasLayer
## Diesel Shop menus over the bay (shop.gd). GTA-garage style list on the left, Ace Combat style unit
## plate bottom right; snapshot mode hides it all for set-up photo views. Approved mockups:
## design/diesel_shop/10_bay.png, 11_paint.png, 12_snapshot.png, 13_orbit.png.

const Livery = preload("res://scripts/livery.gd")
const Shop = preload("res://scripts/shop.gd")
const CREAM := Color("ecd9a6")
const GOLD := Color("d9a83a")
const VGOLD := Color("c5b358")
const MAROON := Color("5c1712")
const INK := Color("140d09")
const STATS := {"sd70ace": ["EMD SD70ACe", "4,300", "191,000", "70"], "es44ac": ["GE ES44AC", "4,400", "183,000", "70"],
	"gp38": ["EMD GP38-2", "2,000", "61,000", "65"]}
const LENSES := [0.0, 18.0, 24.0, 35.0, 50.0, 85.0]
const FILMS := ["NONE", "KODACHROME", "BLACK & WHITE", "SEPIA"]

var game
var shop: Shop
var ui: Control
var left: VBoxContainer
var right: Control
var plate: VBoxContainer
var hint: HBoxContainer
var toast_lbl: Label
var film_rect: ColorRect
var page := "main"
var fleet: Dictionary
var unit_idx := 0
var preview_fresh := false
var hide_all := false
var lens_i := 0
var film_i := 0
var f_black: FontFile
var f_bold: FontFile
var f_semi: FontFile
var f_med: FontFile
var toast_t := 0.0
var zone := "upper"
var sv_h: HSlider
var sv_s: HSlider
var sv_v: HSlider
var hex_lbl: Label
var on_close: Callable

func _ready() -> void:
	layer = 22
	process_mode = Node.PROCESS_MODE_ALWAYS
	f_black = load("res://fonts/BarlowCondensed-Black.ttf")
	f_bold = load("res://fonts/BarlowCondensed-Bold.ttf")
	f_semi = load("res://fonts/BarlowCondensed-SemiBold.ttf")
	f_med = load("res://fonts/BarlowCondensed-Medium.ttf")
	shop = Shop.new()
	add_child(shop)
	film_rect = ColorRect.new()
	film_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	film_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform int film = 0;
uniform sampler2D scr : hint_screen_texture, filter_linear;
void fragment() {
	vec3 c = texture(scr, SCREEN_UV).rgb;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	if (film == 1) { c = pow(c, vec3(0.92, 1.0, 1.12)) * vec3(1.06, 1.0, 0.92); c = mix(vec3(l), c, 1.25); }
	else if (film == 2) { c = vec3(smoothstep(0.03, 0.95, l)); }
	else if (film == 3) { c = vec3(l) * vec3(1.12, 0.95, 0.72); }
	vec2 v = UV - 0.5;
	c *= 1.0 - dot(v, v) * (film > 0 ? 0.9 : 0.0);
	COLOR = vec4(c, 1.0);
}"""
	var sm := ShaderMaterial.new()
	sm.shader = sh
	film_rect.material = sm
	film_rect.visible = false
	add_child(film_rect)
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(ui)
	left = VBoxContainer.new()
	left.add_theme_constant_override("separation", 0)
	left.position = Vector2(46, 40)
	left.custom_minimum_size = Vector2(400, 0)
	ui.add_child(left)
	right = Control.new()
	right.set_anchors_preset(Control.PRESET_FULL_RECT)
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(right)
	plate = VBoxContainer.new()
	plate.alignment = BoxContainer.ALIGNMENT_END
	plate.add_theme_constant_override("separation", -6)
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(plate)
	hint = HBoxContainer.new()
	hint.add_theme_constant_override("separation", 22)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hint)
	toast_lbl = _label(f_semi, 18, Color(1, 0.88, 0.6), "", 0.06, self)
	toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	visible = false

# ---------------------------------------------------------------- open / close
func open(model: String, units: int) -> void:
	fleet = Livery.load_fleet()
	unit_idx = clampi(unit_idx, 0, maxi(units, 1) - 1)
	set_meta("units", maxi(units, 1))
	set_meta("model", model)
	visible = true
	shop.visible = true
	shop.show_unit(model, cur())
	shop.free_from("hero")
	show_page("main")

func close() -> void:
	Livery.save_fleet(fleet)
	visible = false
	shop.visible = false
	if on_close.is_valid():
		on_close.call()

func kind() -> String:
	return Livery.KIND_OF[str(get_meta("model", "sd70ace"))]

func cur() -> Dictionary:
	return fleet[kind()][unit_idx]

func _changed(repaint := false) -> void:
	if repaint:
		Livery.repaint(cur())
	shop.refresh(preview_fresh)
	_plate()
	Livery.save_fleet(fleet)

# ---------------------------------------------------------------- widgets
func _label(font: Font, size: int, col: Color, txt: String, spacing: float = 0.04, parent: Node = null) -> Label:
	var l := Label.new()
	l.text = txt
	var fv := FontVariation.new()
	fv.base_font = font
	fv.spacing_glyph = int(round(spacing * size))
	l.add_theme_font_override("font", fv)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	l.add_theme_constant_override("shadow_offset_y", 2)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if parent:
		parent.add_child(l)
	return l

func _sb(col: Color, border: Color = Color(0, 0, 0, 0), bw: int = 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = col
	s.border_color = border
	s.set_border_width_all(bw)
	return s

func _banner(title: String, sub: String) -> void:
	var p := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color("5a1813")
	s.border_color = VGOLD
	s.border_width_bottom = 3
	s.content_margin_left = 22
	s.content_margin_top = 10
	s.content_margin_bottom = 10
	s.shadow_color = Color(0, 0, 0, 0.5)
	s.shadow_size = 14
	p.add_theme_stylebox_override("panel", s)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -6)
	p.add_child(v)
	_label(f_black, 44, CREAM, title, 0.12, v)
	_label(f_bold, 15, GOLD, sub, 0.3, v)
	left.add_child(p)

func _subhead(txt: String, count: String) -> void:
	var p := PanelContainer.new()
	var s := _sb(Color(0.055, 0.035, 0.024, 0.92))
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 6
	s.content_margin_bottom = 6
	p.add_theme_stylebox_override("panel", s)
	var h := HBoxContainer.new()
	p.add_child(h)
	var a := _label(f_bold, 16, CREAM, txt, 0.2, h)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_label(f_bold, 16, GOLD, count, 0.2, h)
	left.add_child(p)

## GTA-style row: name on the left, current value on the right; focus = gold bar with maroon edge.
func _row(txt: String, val: String, cb: Callable, desc: String = "") -> Button:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(400, 44)
	var off := _sb(Color(0.08, 0.05, 0.036, 0.8))
	var on := _sb(GOLD)
	on.border_color = MAROON
	on.border_width_left = 6
	for st in ["normal", "disabled"]:
		b.add_theme_stylebox_override(st, off)
	for st in ["hover", "focus", "pressed"]:
		b.add_theme_stylebox_override(st, on)
	var h := HBoxContainer.new()
	h.set_anchors_preset(Control.PRESET_FULL_RECT)
	h.offset_left = 22
	h.offset_right = -20
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(h)
	var a := _label(f_bold, 21, CREAM, txt, 0.12, h)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	a.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var v := _label(f_semi, 17, Color(CREAM, 0.72), val + ("  ›" if val != "" else ""), 0.05, h)
	v.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var paint := func(hot: bool):
		a.add_theme_color_override("font_color", INK if hot else CREAM)
		v.add_theme_color_override("font_color", Color(INK, 0.75) if hot else Color(CREAM, 0.72))
		for l in [a, v]:
			l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.0 if hot else 0.7))
		if hot and desc != "":
			_desc(desc)
	b.focus_entered.connect(func(): paint.call(true))
	b.focus_exited.connect(func(): paint.call(false))
	b.mouse_entered.connect(func(): b.grab_focus())
	b.pressed.connect(cb)
	left.add_child(b)
	return b

var desc_lbl: Label
func _desc_box() -> void:
	var p := PanelContainer.new()
	var s := _sb(Color(0.055, 0.035, 0.024, 0.9))
	s.border_color = Color(GOLD, 0.35)
	s.border_width_top = 2
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 8
	s.content_margin_bottom = 10
	p.add_theme_stylebox_override("panel", s)
	desc_lbl = _label(f_med, 15, Color(CREAM, 0.85), "", 0.02, p)
	desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc_lbl.custom_minimum_size = Vector2(356, 0)
	left.add_child(p)

func _desc(t: String) -> void:
	if desc_lbl and is_instance_valid(desc_lbl):
		desc_lbl.text = t

func _panel(pos: Vector2, w: float) -> VBoxContainer:
	var p := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.105, 0.068, 0.047, 0.9)
	s.border_color = Color(GOLD, 0.38)
	s.set_border_width_all(1)
	s.border_width_top = 3
	s.set_corner_radius_all(3)
	s.content_margin_left = 18
	s.content_margin_right = 18
	s.content_margin_top = 14
	s.content_margin_bottom = 14
	s.shadow_color = Color(0, 0, 0, 0.5)
	s.shadow_size = 14
	p.add_theme_stylebox_override("panel", s)
	p.position = pos
	p.custom_minimum_size = Vector2(w, 0)
	right.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	p.add_child(v)
	return v

func _btn(parent: Node, txt: String, cb: Callable, main := false) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(120, 40)
	var fv := FontVariation.new()
	fv.base_font = f_bold
	fv.spacing_glyph = 3
	b.add_theme_font_override("font", fv)
	b.add_theme_font_size_override("font_size", 18)
	b.add_theme_color_override("font_color", INK if main else CREAM)
	b.add_theme_color_override("font_focus_color", INK)
	b.add_theme_color_override("font_hover_color", INK)
	for st in ["normal", "hover", "focus", "pressed"]:
		var s := _sb((GOLD if main else Color(INK, 0.7)) if st == "normal" else GOLD, GOLD, 1)
		s.set_corner_radius_all(3)
		b.add_theme_stylebox_override(st, s)
	b.pressed.connect(cb)
	b.mouse_entered.connect(func(): b.grab_focus())
	parent.add_child(b)
	return b

func _pm(txt: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(34, 34)
	b.add_theme_font_override("font", f_black)
	b.add_theme_font_size_override("font_size", 22)
	b.add_theme_color_override("font_color", GOLD)
	b.add_theme_color_override("font_hover_color", INK)
	for st in ["normal", "hover", "pressed"]:
		var s := _sb(GOLD if st != "normal" else Color(INK, 0.6), GOLD, 1)
		s.set_corner_radius_all(3)
		b.add_theme_stylebox_override(st, s)
	b.pressed.connect(cb)
	return b

## Slider with - and + buttons (as in the settings menus).
func _slider(parent: Node, label: String, v: float, cb: Callable, step := 0.02) -> HSlider:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	parent.add_child(h)
	var l := _label(f_bold, 17, CREAM, label, 0.12, h)
	l.custom_minimum_size = Vector2(96, 0)
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = step
	s.value = v
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.custom_minimum_size = Vector2(160, 30)
	var line := _sb(Color(CREAM, 0.14))
	line.content_margin_top = 4
	line.content_margin_bottom = 4
	s.add_theme_stylebox_override("slider", line)
	var fill := _sb(GOLD)
	fill.content_margin_top = 4
	fill.content_margin_bottom = 4
	s.add_theme_stylebox_override("grabber_area", fill)
	s.add_theme_stylebox_override("grabber_area_highlight", fill)
	h.add_child(_pm("−", func(): s.value = maxf(0.0, s.value - 0.05)))
	h.add_child(s)
	h.add_child(_pm("+", func(): s.value = minf(1.0, s.value + 0.05)))
	s.value_changed.connect(cb)
	return s

## ‹ value › choice row.
func _choice(parent: Node, label: String, get_v: Callable, step: Callable) -> Button:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	parent.add_child(h)
	var l := _label(f_bold, 17, CREAM, label, 0.12, h)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var b := Button.new()
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(150, 34)
	for st in ["normal", "hover", "focus", "pressed"]:
		b.add_theme_stylebox_override(st, _sb(Color(GOLD, 0.25) if st != "normal" else Color(0, 0, 0, 0)))
	b.add_theme_font_override("font", f_bold)
	b.add_theme_font_size_override("font_size", 17)
	b.add_theme_color_override("font_color", Color(1, 0.95, 0.82))
	var refresh := func(): b.text = str(get_v.call())
	var go := func(d: int): step.call(d); refresh.call()
	h.add_child(_pm("‹", func(): go.call(-1)))
	h.add_child(b)
	h.add_child(_pm("›", func(): go.call(1)))
	refresh.call()
	b.pressed.connect(func(): go.call(1))
	b.gui_input.connect(func(e: InputEvent):
		if e.is_action_pressed("ui_right"):
			go.call(1); b.accept_event()
		elif e.is_action_pressed("ui_left"):
			go.call(-1); b.accept_event())
	b.mouse_entered.connect(func(): b.grab_focus())
	return b

func _hints(pairs: Array) -> void:
	for c in hint.get_children():
		c.queue_free()
	for pr in pairs:
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 6)
		var k := Label.new()
		k.text = pr[0]
		k.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		k.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		k.custom_minimum_size = Vector2(24, 24)
		k.add_theme_font_override("font", f_bold)
		k.add_theme_font_size_override("font_size", 12)
		k.add_theme_color_override("font_color", GOLD)
		var ks := _sb(Color(INK, 0.75), GOLD, 1)
		ks.set_corner_radius_all(12)
		ks.content_margin_left = 6
		ks.content_margin_right = 6
		k.add_theme_stylebox_override("normal", ks)
		h.add_child(k)
		_label(f_semi, 15, CREAM, pr[1], 0.14, h)
		hint.add_child(h)

func _plate() -> void:
	for c in plate.get_children():
		c.queue_free()
	var u := cur()
	var st: Array = STATS[kind()]
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_END
	h.add_theme_constant_override("separation", 14)
	plate.add_child(h)
	_label(f_black, 76, GOLD, str(u["road"]), 0.04, h)
	_label(f_black, 76, CREAM, str(u["number"]), 0.04, h)
	var m := _label(f_bold, 18, GOLD, st[0], 0.3, plate)
	m.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var s := HBoxContainer.new()
	s.alignment = BoxContainer.ALIGNMENT_END
	s.add_theme_constant_override("separation", 26)
	plate.add_child(s)
	for pr in [[st[1], "HP"], [st[2], "LB START TE"], [st[3], "MPH"]]:
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", -6)
		s.add_child(v)
		var a := _label(f_bold, 22, CREAM, pr[0], 0.04, v)
		a.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		var b := _label(f_semi, 13, Color(CREAM, 0.75), pr[1], 0.14, v)
		b.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

# ---------------------------------------------------------------- pages
func show_page(p: String) -> void:
	page = p
	for c in left.get_children():
		left.remove_child(c)
		c.queue_free()
	for c in right.get_children():
		right.remove_child(c)
		c.queue_free()
	desc_lbl = null
	var u := cur()
	var units: int = get_meta("units", 1)
	var vw := get_viewport().get_visible_rect().size.x
	left.visible = p != "snapshot"
	plate.visible = p in ["main", "schemes", "identity"]
	film_rect.visible = p == "snapshot" and film_i > 0
	_plate()
	match p:
		"main":
			_banner("DIESEL SHOP", "S8 RICHMOND  ·  BAY 2")
			_subhead("UNIT %d OF %d" % [unit_idx + 1, units], "LB / RB")
			_row("PREMADE SCHEMES", Livery.scheme_name(u), func(): show_page("schemes"), "Factory, anniversary and heritage schemes. Pick one as a starting point, then change anything you like.")
			_row("PAINT", Livery.color_name(u["upper"]), func(): show_page("paint"), "Paint each zone: body, band, pinstripe, lettering, frame and trucks, handrails.")
			_row("ROAD NAME", str(u["road"]), func(): show_page("road"), "The railroad name painted on the long hood.")
			_row("REPORTING MARKS", str(u["marks"]), func(): show_page("marks"), "Your own reporting marks, or the game default S8RR.")
			_row("UNIT NUMBER", str(u["number"]), func(): show_page("number"), "Your own number, or a random one.")
			_row("WEATHERING", _wear_word(u), func(): show_page("weather"), "Weathering is earned on the road: miles, weather, dust, hours in the high notches. Wash it here, or repaint.")
			_row("SNAPSHOT MODE", "8 views", func(): show_page("snapshot"), "Set-up camera views for railfan photos. Menus hide; photos save to your device.")
			_row("LEAVE SHOP", "", close, "Back to the locomotive menu. Everything is saved.")
			_desc_box()
			_hints([["A", "SELECT"], ["B", "BACK"], ["LB", "UNIT"], ["R", "ORBIT"], ["LT", "ZOOM"], ["Y", "SNAPSHOT"]])
		"schemes":
			_banner("SCHEMES", "DIESEL SHOP  ·  %s %s" % [u["road"], u["number"]])
			_subhead("PREMADE", "%d" % Livery.SCHEME_ORDER.size())
			for id in Livery.SCHEME_ORDER:
				var sid: String = id
				var sc: Dictionary = Livery.SCHEMES[id]
				var b := _row(str(sc["name"]).to_upper(), "SPECIAL" if sc.get("special", false) else "", func():
					Livery.apply_scheme(cur(), sid); _changed(); show_page("main"),
					("Anniversary / heritage unit. Mix it into any consist. " if sc.get("special", false) else "") + "Fresh paint: weathering starts over.")
				b.focus_entered.connect(func(): _preview_scheme(sid))
			_desc_box()
			_hints([["A", "PAINT IT"], ["B", "BACK"], ["R", "ORBIT"]])
		"paint":
			_paint_page(vw)
		"road", "marks", "number":
			_identity_page(p)
		"weather":
			_weather_page(vw)
		"snapshot":
			_snapshot_page(vw)
	if p != "snapshot" and p != "paint" and shop.view != "free":
		shop.free_from(shop.view)
	_focus_first.call_deferred()

func _wear_word(u: Dictionary) -> String:
	var w: Dictionary = u["weather"]
	var t := 0.0
	for k in Livery.LAYERS:
		t = maxf(t, float(w[k]))
	if t < 0.08:
		return "Fresh paint"
	if t < 0.35:
		return "In service"
	if t < 0.7:
		return "Hard working"
	return "Rough"

var _saved_unit: Dictionary
func _preview_scheme(id: String) -> void:
	# show the scheme on the unit without committing (B goes back to what was there)
	var tmp: Dictionary = cur().duplicate(true)
	Livery.apply_scheme(tmp, id)
	var keep := shop.unit
	shop.unit = tmp
	shop.refresh()
	shop.unit = keep

func _paint_page(vw: float) -> void:
	var u := cur()
	_banner("PAINT", "DIESEL SHOP  ·  %s %s" % [u["road"], u["number"]])
	_subhead("ZONE", "%d / %d" % [Livery.ZONES.find(zone) + 1, Livery.ZONES.size()])
	for z in Livery.ZONES:
		var zz: String = z
		var b := _row(Livery.ZONE_NAMES[z], Livery.color_name(u[z]), func(): zone = zz; _paint_panel_sync(); shop.frame_zone(zz))
		b.focus_entered.connect(func(): zone = zz; _paint_panel_sync(); shop.frame_zone(zz))
	var v := _panel(Vector2(vw - 46 - 420, 40), 420)
	_label(f_bold, 16, GOLD, "HERITAGE COLORS", 0.24, v)
	var g := GridContainer.new()
	g.columns = 8
	g.add_theme_constant_override("h_separation", 6)
	g.add_theme_constant_override("v_separation", 6)
	v.add_child(g)
	for pc in Livery.PALETTE:
		var hx: String = pc[1]
		var sw := Button.new()
		sw.custom_minimum_size = Vector2(42, 36)
		sw.focus_mode = Control.FOCUS_ALL
		sw.tooltip_text = pc[0]
		for st in ["normal", "hover", "focus", "pressed"]:
			var s := _sb(Color(hx), CREAM if st != "normal" else Color(0, 0, 0, 0.6), 3 if st != "normal" else 2)
			s.set_corner_radius_all(2)
			sw.add_theme_stylebox_override(st, s)
		sw.pressed.connect(func(): _set_zone_color(Color(hx)))
		g.add_child(sw)
	_label(f_bold, 16, GOLD, "CUSTOM", 0.24, v)
	var c := Color(u[zone])
	sv_h = _slider(v, "HUE", c.h, func(_x): _from_sliders(), 0.005)
	sv_s = _slider(v, "SATURATION", c.s, func(_x): _from_sliders(), 0.01)
	sv_v = _slider(v, "BRIGHTNESS", c.v, func(_x): _from_sliders(), 0.01)
	var hh := HBoxContainer.new()
	v.add_child(hh)
	var hl := _label(f_bold, 17, CREAM, "HEX", 0.12, hh)
	hl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hex_lbl = _label(f_bold, 20, Color(1, 0.95, 0.82), "#" + str(u[zone]).to_upper(), 0.06, hh)
	_choice(v, "FINISH", func(): return Livery.FINISHES[int(cur()["finish"])], func(d): cur()["finish"] = (int(cur()["finish"]) + d + 3) % 3; _changed())
	_text_note(v, "Any paint change is a fresh coat: weathering starts over.")
	_hints([["↕", "ZONE"], ["A", "PICK"], ["B", "BACK"], ["R", "ORBIT"], ["Y", "SNAPSHOT"]])
	shop.frame_zone(zone)

func _text_note(parent: Node, t: String) -> void:
	var l := _label(f_med, 14, Color(CREAM, 0.6), t, 0.02, parent)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

var _syncing := false
func _paint_panel_sync() -> void:
	if sv_h == null or not is_instance_valid(sv_h):
		return
	var c := Color(cur()[zone])
	_syncing = true
	sv_h.value = c.h
	sv_s.value = c.s
	sv_v.value = c.v
	_syncing = false
	hex_lbl.text = "#" + str(cur()[zone]).to_upper()

func _from_sliders() -> void:
	if _syncing:
		return
	_set_zone_color(Color.from_hsv(sv_h.value, sv_s.value, sv_v.value), false)

func _set_zone_color(c: Color, sync := true) -> void:
	var u := cur()
	var hx := c.to_html(false)
	if u[zone] == hx:
		return
	var fresh: bool = u["scheme"] != "custom" or _wear_word(u) != "Fresh paint"
	u[zone] = hx
	u["scheme"] = "custom"
	_changed(fresh)
	if sync:
		_paint_panel_sync()
	elif hex_lbl:
		hex_lbl.text = "#" + hx.to_upper()
	# refresh the zone row value
	for b in left.get_children():
		if b is Button and b.has_focus():
			var vl := (b.get_child(0) as HBoxContainer).get_child(1) as Label
			vl.text = Livery.color_name(hx) + "  ›"

func _identity_page(p: String) -> void:
	var u := cur()
	var titles := {"road": "ROAD NAME", "marks": "REPORTING MARKS", "number": "UNIT NUMBER"}
	_banner(titles[p], "DIESEL SHOP  ·  %s %s" % [u["road"], u["number"]])
	_subhead("TYPE YOUR OWN", "")
	var box := PanelContainer.new()
	var s := _sb(Color(0.08, 0.05, 0.036, 0.85))
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 14
	s.content_margin_bottom = 14
	box.add_theme_stylebox_override("panel", s)
	left.add_child(box)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	box.add_child(v)
	var le := LineEdit.new()
	le.text = str(u[p])
	le.max_length = {"road": 10, "marks": 4, "number": 5}[p]
	le.add_theme_font_override("font", f_black)
	le.add_theme_font_size_override("font_size", 40)
	le.add_theme_color_override("font_color", Color(1, 0.95, 0.82))
	var ul := _sb(Color(0, 0, 0, 0))
	ul.border_color = GOLD
	ul.border_width_bottom = 2
	for sn in ["normal", "focus"]:
		le.add_theme_stylebox_override(sn, ul)
	if p == "number":
		le.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
	v.add_child(le)
	var hint_t: String = {"road": "Up to 10 letters. Painted big on the long hood.",
		"marks": "2 to 4 letters, the railroad's AAR initials. Default: S8RR.",
		"number": "Up to 5 digits. Painted on the cab sides and number boards."}[p]
	_text_note(v, hint_t)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	var commit := func():
		var t := le.text.strip_edges().to_upper()
		if p == "number":
			t = "".join(Array(t.split("")).filter(func(ch): return ch >= "0" and ch <= "9"))
		if p == "marks":
			t = "".join(Array(t.split("")).filter(func(ch): return ch >= "A" and ch <= "Z"))
		if t != "":
			cur()[p] = t
			_changed()
		show_page("main")
	if p == "marks":
		_btn(row, "DEFAULT", func(): le.text = "S8RR")
	elif p == "number":
		_btn(row, "RANDOM", func():
			var r := RandomNumberGenerator.new(); r.randomize(); le.text = Livery.random_number(r))
	elif p == "road":
		_btn(row, "DEFAULT", func(): le.text = "S8")
	_btn(row, "DONE", commit, true)
	le.text_submitted.connect(func(_t): commit.call())
	_hints([["A", "EDIT"], ["B", "BACK"]])

func _weather_page(vw: float) -> void:
	var u := cur()
	var w: Dictionary = u["weather"]
	_banner("WEATHERING", "DIESEL SHOP  ·  %s %s" % [u["road"], u["number"]])
	_subhead("EARNED ON THE ROAD", "%d DAYS" % int(w.get("days", 0.0)))
	var box := PanelContainer.new()
	var s := _sb(Color(0.08, 0.05, 0.036, 0.85))
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 12
	s.content_margin_bottom = 12
	box.add_theme_stylebox_override("panel", s)
	left.add_child(box)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	box.add_child(v)
	for k in Livery.LAYERS:
		var h := HBoxContainer.new()
		v.add_child(h)
		var l := _label(f_bold, 16, CREAM, Livery.LAYER_NAMES[k], 0.12, h)
		l.custom_minimum_size = Vector2(170, 0)
		var bar := ProgressBar.new()
		bar.show_percentage = false
		bar.max_value = 1.0
		bar.value = float(w[k])
		bar.custom_minimum_size = Vector2(170, 10)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		bar.add_theme_stylebox_override("background", _sb(Color(CREAM, 0.12)))
		bar.add_theme_stylebox_override("fill", _sb(GOLD if k in ["fade", "rust"] else VGOLD))
		h.add_child(bar)
	_text_note(v, "Grime, dust, soot and brake dust wash off. Sun fade and rust only come off with a repaint.")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	_btn(row, "WASH", func(): Livery.wash(cur()); _changed(); toast("Washed. The roof never comes fully clean."); show_page("weather"), true)
	_btn(row, "REPAINT", func(): Livery.repaint(cur()); _changed(); toast("Fresh coat of paint."); show_page("weather"))
	var pv := _btn(row, "FRESH: " + ("ON" if preview_fresh else "OFF"), func(): pass)
	pv.pressed.connect(func(): preview_fresh = not preview_fresh; shop.refresh(preview_fresh); pv.text = "FRESH: " + ("ON" if preview_fresh else "OFF"))
	_hints([["A", "SELECT"], ["B", "BACK"], ["R", "ORBIT"]])

func _snapshot_page(vw: float) -> void:
	var vh := get_viewport().get_visible_rect().size.y
	if shop.view == "free":
		shop.set_view("hero")
	var strip := HBoxContainer.new()
	strip.add_theme_constant_override("separation", 8)
	strip.alignment = BoxContainer.ALIGNMENT_CENTER
	strip.position = Vector2(0, vh - 104)
	strip.size = Vector2(vw, 44)
	right.add_child(strip)
	for vname in Shop.VIEW_ORDER:
		var vn: String = vname
		var b := Button.new()
		b.text = Shop.VIEW_NAMES[vn]
		b.focus_mode = Control.FOCUS_ALL
		b.custom_minimum_size = Vector2(118, 42)
		var fv := FontVariation.new()
		fv.base_font = f_bold
		fv.spacing_glyph = 2
		b.add_theme_font_override("font", fv)
		b.add_theme_font_size_override("font_size", 15)
		b.add_theme_color_override("font_color", CREAM)
		b.add_theme_color_override("font_focus_color", INK)
		b.add_theme_color_override("font_hover_color", INK)
		for st in ["normal", "hover", "focus", "pressed"]:
			var on: bool = st != "normal" or shop.view == vn
			b.add_theme_stylebox_override(st, _sb(GOLD if on else Color(INK, 0.75), GOLD if on else Color(CREAM, 0.3), 1))
		b.pressed.connect(func(): shop.set_view(vn); show_page("snapshot"))
		b.mouse_entered.connect(func(): b.grab_focus())
		strip.add_child(b)
	var v := _panel(Vector2(vw - 46 - 300, 40), 300)
	_label(f_bold, 16, GOLD, "CAMERA", 0.24, v)
	_choice(v, "LENS", func(): return "VIEW" if lens_i == 0 else "%d MM" % int(LENSES[lens_i]), func(d): lens_i = (lens_i + d + LENSES.size()) % LENSES.size(); shop.set_lens(LENSES[lens_i]))
	_choice(v, "EXPOSURE", func(): return "%+.1f" % shop.exposure, func(d): shop.set_exposure(shop.exposure + 0.25 * d))
	_choice(v, "LIGHTS", func(): return shop.light_name(), func(d): shop.cycle_lights(d))
	_choice(v, "HEADLIGHT", func(): return "ON" if shop.headlight_on else "OFF", func(_d): shop.set_headlight(not shop.headlight_on))
	_choice(v, "FILM", func(): return FILMS[film_i], func(d):
		film_i = (film_i + d + FILMS.size()) % FILMS.size()
		(film_rect.material as ShaderMaterial).set_shader_parameter("film", film_i)
		film_rect.visible = film_i > 0)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	v.add_child(row)
	_btn(row, "TAKE PHOTO", _photo, true)
	_btn(row, "HIDE UI", func(): _set_hide(true))
	_label(f_bold, 17, CREAM, "●  SNAPSHOT  ·  " + Shop.VIEW_NAMES[shop.view], 0.2, right).position = Vector2(50, 44)
	_hints([["LB", "VIEW"], ["R", "FINE ADJUST"], ["A", "PHOTO"], ["X", "HIDE ALL"], ["B", "BACK"]])

func _photo() -> void:
	var was := ui.visible
	ui.visible = false
	hint.visible = false
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var stamp := Time.get_datetime_string_from_system().replace(":", "-").replace("T", "_")
	var dir := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES)
	if dir == "" or OS.has_feature("mobile"):
		dir = OS.get_user_data_dir()
	dir = dir.path_join("Sand & 8")
	DirAccess.make_dir_recursive_absolute(dir)
	var path := dir.path_join("S8_%s_%s.png" % [str(cur()["number"]), stamp])
	img.save_png(path)
	ui.visible = was
	hint.visible = true
	toast("Photo saved: " + path.get_file())

func _set_hide(h: bool) -> void:
	hide_all = h
	ui.visible = not h
	hint.visible = not h
	if h:
		toast("Tap or press any button to show the menu")

func _focus_first() -> void:
	var q: Array = [left if left.visible and left.get_child_count() > 0 else right]
	while not q.is_empty():
		var n: Node = q.pop_front()
		if n is Control and (n as Control).focus_mode == Control.FOCUS_ALL and (n as Control).is_visible_in_tree():
			(n as Control).grab_focus()
			return
		q.append_array(n.get_children())

func back() -> void:
	if page == "main":
		close()
	elif page == "schemes":
		shop.refresh(preview_fresh)
		show_page("main")
	else:
		show_page("main")

func toast(m: String) -> void:
	toast_lbl.text = m
	toast_t = 3.0

func _switch_unit(d: int) -> void:
	var n: int = get_meta("units", 1)
	if n <= 1:
		toast("This consist has 1 unit. Add units under Play.")
		return
	unit_idx = (unit_idx + d + n) % n
	shop.show_unit(str(get_meta("model")), cur())
	show_page(page if page != "paint" else "paint")

func _process(delta: float) -> void:
	if not visible:
		return
	var vs := get_viewport().get_visible_rect().size
	if shop.size != vs:
		shop.position = Vector2.ZERO
		shop.size = vs
	plate.position = Vector2(vs.x - plate.get_combined_minimum_size().x - 46, vs.y - plate.get_combined_minimum_size().y - 70)
	hint.position = Vector2((vs.x - hint.get_combined_minimum_size().x) * 0.5, vs.y - 40)
	toast_t = maxf(0.0, toast_t - delta)
	toast_lbl.modulate.a = clampf(toast_t / 0.6, 0.0, 1.0)
	toast_lbl.size = Vector2(vs.x, 30)
	toast_lbl.position = Vector2(0, vs.y - 76)
	# menus fade back while you spin the camera, then return
	if not hide_all and page != "snapshot":
		var a := clampf((shop.moving_t - 0.5) / 0.4, 0.2, 1.0)
		ui.modulate.a = lerpf(ui.modulate.a, a, minf(1.0, delta * 8.0))

func _input(e: InputEvent) -> void:
	if not visible:
		return
	if hide_all and e.is_pressed() and not e is InputEventMouseMotion:
		_set_hide(false)
		get_viewport().set_input_as_handled()
		return
	if e.is_action_pressed("ui_cancel"):
		back()
		get_viewport().set_input_as_handled()
	elif e is InputEventJoypadButton and e.pressed:
		var jb := e as InputEventJoypadButton
		match jb.button_index:
			JOY_BUTTON_LEFT_SHOULDER:
				if page == "snapshot":
					_step_view(-1)
				else:
					_switch_unit(-1)
			JOY_BUTTON_RIGHT_SHOULDER:
				if page == "snapshot":
					_step_view(1)
				else:
					_switch_unit(1)
			JOY_BUTTON_Y:
				show_page("snapshot" if page != "snapshot" else "main")
			JOY_BUTTON_X:
				if page == "snapshot":
					_set_hide(true)
			JOY_BUTTON_RIGHT_STICK:
				shop.set_view("free")
	elif e is InputEventKey and e.pressed and not e.echo:
		var k := (e as InputEventKey).keycode
		if k == KEY_Q or k == KEY_E:
			if page == "snapshot":
				_step_view(-1 if k == KEY_Q else 1)
			elif not (get_viewport().gui_get_focus_owner() is LineEdit):
				_switch_unit(-1 if k == KEY_Q else 1)

func _step_view(d: int) -> void:
	var i := Shop.VIEW_ORDER.find(shop.view)
	shop.set_view(Shop.VIEW_ORDER[(i + d + Shop.VIEW_ORDER.size()) % Shop.VIEW_ORDER.size()])
	show_page("snapshot")
