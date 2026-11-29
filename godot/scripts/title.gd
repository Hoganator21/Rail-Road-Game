extends CanvasLayer
## Title screen + menus, "SAND & 8" style: weathered locomotive lettering logo over the triple
## crossing still, menu floating on a soft haze (no boxes on the main menu), sub-pages on a blurred
## copy of the picture with brass-riveted brown panels. Mouse, touch, keyboard and controller.
## Layout is designed at the 1280x720 base resolution (canvas_items stretch).

const LOCO_ORDER := ["modern", "sd70ace", "classic", "classic_lhf"]
const LOCO_INFO := {
	"modern": ["GE ES44AC", "4,400 hp  -  AC traction  -  wide cab, GE control stand"],
	"sd70ace": ["EMD SD70ACe", "4,300 hp  -  AC traction  -  wide cab, AAR control stand"],
	"classic": ["EMD GP38-2", "2,000 hp road switcher  -  short hood forward"],
	"classic_lhf": ["EMD GP38-2  (LHF)", "2,000 hp road switcher  -  long hood forward"],
}
const CREAM := Color("ecd9a6")
const GOLD := Color("d9a83a")
const VGOLD := Color("c5b358")
const MAROON := Color("5c1712")
const INK := Color("140d09")
const PANEL := Color(0.105, 0.068, 0.047, 0.9)

var game
var root: Control
var bg: TextureRect
var bg_blur: TextureRect
var haze: ColorRect
var logo: TextureRect
var crumb_small: Label
var crumb_big: Label
var body: Control
var hint: HBoxContainer
var card: PanelContainer
var toast_lbl: Label
var fade: ColorRect
var page := "main"
var stack: Array = []
var t := 0.0
var toast_t := 0.0
var f_black: FontFile
var f_bold: FontFile
var f_semi: FontFile
var f_med: FontFile
var hl_tex: ImageTexture
var row_hl: StyleBoxTexture
var info_lbl: Label
var dl_lbl: Label
var dl_queue: Array = []
var dl_rows := {}

# ---------------------------------------------------------------- setup
func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	f_black = load("res://fonts/BarlowCondensed-Black.ttf")
	f_bold = load("res://fonts/BarlowCondensed-Bold.ttf")
	f_semi = load("res://fonts/BarlowCondensed-SemiBold.ttf")
	f_med = load("res://fonts/BarlowCondensed-Medium.ttf")
	hl_tex = _highlight_texture()
	row_hl = StyleBoxTexture.new()
	row_hl.texture = _row_texture()
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	bg = _picture("res://textures/ui/title_bg.jpg")
	bg_blur = _picture("res://textures/ui/title_bg_blur.jpg")
	var dim := ColorRect.new()
	dim.color = Color(0.06, 0.04, 0.03, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg_blur.add_child(dim)
	# soft dark haze behind the floating main menu, so cream text reads over the busy scene
	haze = ColorRect.new()
	haze.set_anchors_preset(Control.PRESET_FULL_RECT)
	haze.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform float amount = 1.0;
void fragment() {
	vec2 p = (UV - vec2(0.14, 0.42)) * vec2(1.0 / 0.55, 1.0 / 0.78);
	float h = 1.0 - smoothstep(0.25, 1.0, length(p));
	float bottom = smoothstep(0.82, 1.0, UV.y) * 0.5;
	COLOR = vec4(0.055, 0.035, 0.024, clamp(h * 0.82 + bottom, 0.0, 0.9) * amount);
}"""
	var sm := ShaderMaterial.new()
	sm.shader = sh
	haze.material = sm
	root.add_child(haze)
	logo = TextureRect.new()
	logo.texture = load("res://textures/ui/logo_s8.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	logo.position = Vector2(46, 34)
	logo.size = Vector2(430, 112)
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(logo)
	crumb_small = _label(f_bold, 17, GOLD, "", 0.24)
	crumb_small.position = Vector2(54, 36)
	crumb_big = _label(f_black, 46, CREAM, "", 0.1)
	crumb_big.position = Vector2(52, 54)
	crumb_big.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	crumb_big.add_theme_constant_override("shadow_offset_y", 3)
	body = Control.new()
	body.set_anchors_preset(Control.PRESET_FULL_RECT)
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(body)
	hint = HBoxContainer.new()
	hint.add_theme_constant_override("separation", 22)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hint)
	card = _profile_card()
	toast_lbl = _label(f_semi, 18, Color(1, 0.88, 0.6), "", 0.06)
	toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	fade = ColorRect.new()
	fade.color = Color(0, 0, 0, 1)
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(fade)
	visible = false

func _picture(path: String) -> TextureRect:
	var r := TextureRect.new()
	r.texture = load(path)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(r)
	return r

## Gold bar with a maroon leading edge, fading out to the right (selected menu item).
func _highlight_texture() -> ImageTexture:
	var w := 256
	var img := Image.create(w, 4, false, Image.FORMAT_RGBA8)
	for x in w:
		var c: Color
		if x < 5:
			c = MAROON
		else:
			var k := float(x - 5) / float(w - 5)
			c = GOLD.lerp(VGOLD, minf(k / 0.7, 1.0))
			c.a = 0.95 if k < 0.65 else 0.95 * (1.0 - (k - 0.65) / 0.35)
		for y in 4:
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)

## Faint gold wash with a gold edge (selected settings row).
func _row_texture() -> ImageTexture:
	var w := 256
	var img := Image.create(w, 4, false, Image.FORMAT_RGBA8)
	for x in w:
		var c := GOLD if x < 5 else Color(GOLD.r, GOLD.g, GOLD.b, 0.22 * (1.0 - float(x) / w) + 0.03)
		for y in 4:
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)

func _label(font: Font, size: int, col: Color, txt: String, spacing: float = 0.04, parent: Node = null) -> Label:
	var l := Label.new()
	l.text = txt
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
	l.add_theme_constant_override("shadow_offset_y", 2)
	l.add_theme_constant_override("shadow_outline_size", 4)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_spacing(l, font, spacing, size)
	(parent if parent else root).add_child(l)
	return l

## Letter spacing like painted locomotive lettering.
func _spacing(c: Control, font: Font, em: float, size: int) -> void:
	var fv := FontVariation.new()
	fv.base_font = font
	fv.spacing_glyph = int(round(em * size))
	c.add_theme_font_override("font", fv)

func _panel_style(alpha: float = 0.9) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(PANEL.r, PANEL.g, PANEL.b, alpha)
	s.border_color = Color(GOLD.r, GOLD.g, GOLD.b, 0.38)
	s.set_border_width_all(1)
	s.border_width_top = 3
	s.set_corner_radius_all(3)
	s.shadow_color = Color(0, 0, 0, 0.5)
	s.shadow_size = 18
	s.content_margin_left = 20
	s.content_margin_right = 20
	s.content_margin_top = 16
	s.content_margin_bottom = 16
	return s

func _panel(pos: Vector2, size: Vector2) -> PanelContainer:
	var p := PanelContainer.new()
	p.position = pos
	p.size = size
	p.add_theme_stylebox_override("panel", _panel_style())
	body.add_child(p)
	return p

func _profile_card() -> PanelContainer:
	var p := PanelContainer.new()
	var s := _panel_style(0.82)
	s.content_margin_left = 12
	s.content_margin_right = 16
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	p.add_theme_stylebox_override("panel", s)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	p.add_child(h)
	var dot := Panel.new()
	var ds := StyleBoxFlat.new()
	ds.bg_color = Color("4a3020")
	ds.border_color = GOLD
	ds.set_border_width_all(2)
	ds.set_corner_radius_all(20)
	dot.add_theme_stylebox_override("panel", ds)
	dot.custom_minimum_size = Vector2(38, 38)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(dot)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -4)
	h.add_child(v)
	var n := _label(f_bold, 19, CREAM, "", 0.1, v)
	n.name = "pname"
	var d := _label(f_med, 13, Color(CREAM, 0.8), "", 0.1, v)
	d.name = "pdesc"
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(p)
	return p

# ---------------------------------------------------------------- open / close
func open() -> void:
	visible = true
	t = 0.0
	stack.clear()
	show_page("main", false)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--title-page="):
			show_page(a.substr(13))

func close() -> void:
	visible = false

## Kept for older callers: the title is a still picture now, never a video.
func video_on() -> bool:
	return visible

func start_video() -> void:
	pass

func _process(delta: float) -> void:
	if not visible:
		return
	t += delta
	var vw := root.size.x
	var vh := root.size.y
	var main := page == "main"
	bg.visible = main
	bg_blur.visible = not main
	haze.visible = main
	logo.visible = main
	card.visible = main
	crumb_small.visible = not main
	crumb_big.visible = not main
	logo.modulate.a = clampf((t - 0.3) / 1.2, 0.0, 1.0)
	body.modulate.a = clampf((t - 0.6) / 0.8, 0.0, 1.0) if main else 1.0
	fade.color.a = 1.0 - clampf(t / 1.0, 0.0, 1.0)
	card.position = Vector2(vw - card.size.x - 36, 32)
	hint.position = Vector2(54 if main else (vw - hint.get_combined_minimum_size().x) * 0.5, vh - 42)
	toast_t = maxf(0.0, toast_t - delta)
	toast_lbl.modulate.a = clampf(toast_t / 0.6, 0.0, 1.0)
	toast_lbl.size = Vector2(vw, 30)
	toast_lbl.position = Vector2(0, vh - 84)

func _input(event: InputEvent) -> void:
	if not visible:
		return
	if t < 1.4 and event.is_pressed() and not event is InputEventMouseMotion:
		t = 1.4          # skip the fade-in on any press
	if event.is_action_pressed("ui_cancel"):
		back()
		get_viewport().set_input_as_handled()

# ---------------------------------------------------------------- widgets
func _clear() -> void:
	for c in body.get_children():
		body.remove_child(c)
		c.queue_free()
	for c in hint.get_children():
		hint.remove_child(c)
		c.queue_free()
	dl_rows.clear()

func _hints(pairs: Array) -> void:
	for pr in pairs:
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 7)
		var k := Label.new()
		k.text = pr[0]
		k.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		k.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		k.custom_minimum_size = Vector2(24, 24)
		k.add_theme_font_override("font", f_bold)
		k.add_theme_font_size_override("font_size", 12)
		k.add_theme_color_override("font_color", GOLD)
		var ks := StyleBoxFlat.new()
		ks.bg_color = Color(INK, 0.75)
		ks.border_color = GOLD
		ks.set_border_width_all(1)
		ks.set_corner_radius_all(12)
		ks.content_margin_left = 6
		ks.content_margin_right = 6
		k.add_theme_stylebox_override("normal", ks)
		h.add_child(k)
		var l := _label(f_semi, 15, CREAM, pr[1], 0.14, h)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		hint.add_child(h)

func _flat(c: Control) -> void:
	for s in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		c.add_theme_stylebox_override(s, StyleBoxEmpty.new())

## Main-menu item: cream type with a shadow; focus shows the gold bar, text turns dark.
func _item(parent: Node, text: String, cb: Callable, sub: String = "", enabled: bool = true, size: int = 26) -> Button:
	var b := Button.new()
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.focus_mode = Control.FOCUS_ALL
	b.disabled = not enabled
	b.custom_minimum_size = Vector2(0, 42 if sub == "" else 56)
	_flat(b)
	var on := StyleBoxTexture.new()
	on.texture = hl_tex
	on.content_margin_left = 22
	b.add_theme_stylebox_override("focus", on)
	b.add_theme_stylebox_override("hover", on)
	b.add_theme_stylebox_override("pressed", on)
	var off := StyleBoxEmpty.new()
	off.content_margin_left = 22
	b.add_theme_stylebox_override("normal", off)
	b.add_theme_stylebox_override("disabled", off)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -6)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 22
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	b.add_child(v)
	var l := _label(f_bold, size, CREAM if enabled else Color(CREAM, 0.35), text, 0.14, v)
	var s: Label = null
	if sub != "":
		s = _label(f_med, 13, Color(CREAM, 0.82), sub, 0.06, v)
	var paint := func(hot: bool):
		l.add_theme_color_override("font_color", INK if hot else (CREAM if enabled else Color(CREAM, 0.35)))
		l.add_theme_constant_override("shadow_outline_size", 0 if hot else 4)
		l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.0 if hot else 0.75))
		if s:
			s.add_theme_color_override("font_color", Color(INK, 0.8) if hot else Color(CREAM, 0.82))
			s.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.0 if hot else 0.75))
	b.focus_entered.connect(func(): paint.call(true))
	b.focus_exited.connect(func(): paint.call(false))
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

## A settings row (inside a panel): highlights gold while any control in it has focus.
func _row(parent: Node, label: String, h: float = 58.0) -> Array:
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(0, h)
	p.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	parent.add_child(p)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 12)
	p.add_child(hb)
	var pad := Control.new()
	pad.custom_minimum_size = Vector2(10, 0)
	hb.add_child(pad)
	var l := _label(f_bold, 21, CREAM, label, 0.12, hb)
	l.custom_minimum_size = Vector2(230, 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var on := func(hot: bool):
		p.add_theme_stylebox_override("panel", row_hl if hot else StyleBoxEmpty.new())
		l.add_theme_color_override("font_color", GOLD if hot else CREAM)
	return [p, hb, on]

func _pm(txt: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(38, 38)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.add_theme_font_override("font", f_black)
	b.add_theme_font_size_override("font_size", 24)
	b.add_theme_color_override("font_color", GOLD)
	b.add_theme_color_override("font_hover_color", INK)
	b.add_theme_color_override("font_pressed_color", INK)
	for st in ["normal", "hover", "pressed"]:
		var s := StyleBoxFlat.new()
		s.bg_color = GOLD if st != "normal" else Color(INK, 0.6)
		s.border_color = GOLD
		s.set_border_width_all(1)
		s.set_corner_radius_all(3)
		b.add_theme_stylebox_override(st, s)
	b.pressed.connect(cb)
	return b

## Slider row: drag the slider, or tap - / + (steps of 5). Left/right on a controller.
func _slider(parent: Node, label: String, v: float, cb: Callable, fmt: Callable = Callable()) -> HSlider:
	var r := _row(parent, label)
	var hb: HBoxContainer = r[1]
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.05
	s.value = v
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.custom_minimum_size = Vector2(240, 36)
	var grab := Image.create(12, 30, false, Image.FORMAT_RGBA8)
	grab.fill(CREAM)
	var gt := ImageTexture.create_from_image(grab)
	s.add_theme_icon_override("grabber", gt)
	s.add_theme_icon_override("grabber_highlight", gt)
	var line := StyleBoxFlat.new()
	line.bg_color = Color(CREAM, 0.14)
	line.content_margin_top = 5
	line.content_margin_bottom = 5
	s.add_theme_stylebox_override("slider", line)
	var fill := StyleBoxFlat.new()
	fill.bg_color = GOLD
	fill.content_margin_top = 5
	fill.content_margin_bottom = 5
	s.add_theme_stylebox_override("grabber_area", fill)
	s.add_theme_stylebox_override("grabber_area_highlight", fill)
	s.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	var show := func(x: float) -> String: return str(fmt.call(x)) if fmt.is_valid() else str(int(round(x * 100)))
	var val := _label(f_bold, 21, CREAM, show.call(v), 0.04)
	root.remove_child(val)
	val.custom_minimum_size = Vector2(44, 0)
	val.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	val.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hb.add_child(_pm("−", func(): s.value = maxf(0.0, s.value - 0.05)))
	hb.add_child(s)
	hb.add_child(_pm("+", func(): s.value = minf(1.0, s.value + 0.05)))
	hb.add_child(val)
	var pad := Control.new()
	pad.custom_minimum_size = Vector2(12, 0)
	hb.add_child(pad)
	s.value_changed.connect(func(x): val.text = show.call(x); cb.call(x))
	s.focus_entered.connect(func(): r[2].call(true))
	s.focus_exited.connect(func(): r[2].call(false))
	s.mouse_entered.connect(func(): s.grab_focus())
	return s

## Choice row: ‹ value ›. Tap the arrows, tap the value to step forward, or left/right.
func _choice(parent: Node, label: String, get_v: Callable, step: Callable, size: int = 21) -> Button:
	var r := _row(parent, label)
	var hb: HBoxContainer = r[1]
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(spacer)
	var b := Button.new()
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(240, 40)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_flat(b)
	b.add_theme_font_override("font", f_bold)
	b.add_theme_font_size_override("font_size", size)
	b.add_theme_color_override("font_color", CREAM)
	b.add_theme_color_override("font_focus_color", Color(1, 0.95, 0.82))
	b.add_theme_color_override("font_hover_color", Color(1, 0.95, 0.82))
	var refresh := func(): b.text = str(get_v.call())
	var go := func(d: int): step.call(d); refresh.call(); _refresh_info()
	hb.add_child(_pm("‹", func(): go.call(-1)))
	hb.add_child(b)
	hb.add_child(_pm("›", func(): go.call(1)))
	var pad := Control.new()
	pad.custom_minimum_size = Vector2(12, 0)
	hb.add_child(pad)
	refresh.call()
	b.pressed.connect(func(): go.call(1))
	b.gui_input.connect(func(e: InputEvent):
		if e.is_action_pressed("ui_right"):
			go.call(1); b.accept_event()
		elif e.is_action_pressed("ui_left"):
			go.call(-1); b.accept_event())
	b.focus_entered.connect(func(): r[2].call(true))
	b.focus_exited.connect(func(): r[2].call(false))
	b.mouse_entered.connect(func(): b.grab_focus())
	return b

func _text(parent: Node, txt: String, size: int = 17, col: Color = Color(CREAM, 0.85), font: Font = null) -> Label:
	var l := _label(font if font else f_med, size, col, txt, 0.02, parent)
	l.add_theme_constant_override("shadow_outline_size", 0)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.5))
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l

func _button(parent: Node, txt: String, cb: Callable, main_btn: bool = false) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(150, 44)
	_spacing(b, f_bold, 0.16, 19)
	b.add_theme_font_size_override("font_size", 19)
	b.add_theme_color_override("font_color", INK if main_btn else CREAM)
	b.add_theme_color_override("font_focus_color", INK)
	b.add_theme_color_override("font_hover_color", INK)
	for st in ["normal", "hover", "focus", "pressed"]:
		var s := StyleBoxFlat.new()
		s.bg_color = (GOLD if main_btn else Color(INK, 0.7)) if st == "normal" else GOLD
		s.border_color = GOLD
		s.set_border_width_all(1)
		s.set_corner_radius_all(3)
		b.add_theme_stylebox_override(st, s)
	b.pressed.connect(cb)
	b.mouse_entered.connect(func(): b.grab_focus())
	parent.add_child(b)
	return b

func _vbox(parent: Node, sep: int = 4) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	parent.add_child(v)
	return v

func _crumb(small: String, big: String) -> void:
	crumb_small.text = small
	crumb_big.text = big

func _refresh_info() -> void:
	if info_lbl and is_instance_valid(info_lbl):
		if page == "depart":
			info_lbl.text = game.consist_text()
		elif page == "locos":
			info_lbl.text = LOCO_INFO[game.loco_model][1]

func _refresh_card() -> void:
	var pr: Dictionary = game.profile
	(card.find_child("pname", true, false) as Label).text = str(pr["name"]).to_upper()
	(card.find_child("pdesc", true, false) as Label).text = "BEST %s  ·  %d RUNS  ·  %.0f MI" % [game._commas(game.best), int(pr["runs"]), float(pr["miles"])]

# ---------------------------------------------------------------- pages
func show_page(p: String, push: bool = true) -> void:
	if push and page != p and visible and body.get_child_count() > 0:
		stack.append(page)
	page = p
	info_lbl = null
	_clear()
	var vw := root.size.x if root.size.x > 0 else 1280.0
	match p:
		"main":
			_refresh_card()
			var m := _vbox(body, 2)
			m.position = Vector2(40, 246)
			m.size = Vector2(420, 0)
			if game.has_saved_run():
				_item(m, "CONTINUE", func(): game.continue_run(), "Resume your last run  ·  " + LOCO_INFO[game.loco_model][0])
			_item(m, "PLAY", func(): show_page("play"))
			_item(m, "LOCOMOTIVES", func(): show_page("locos"))
			_item(m, "PROFILE", func(): show_page("profile"))
			_item(m, "DOWNLOAD CONTENT", func(): show_page("download"))
			_item(m, "SETTINGS", func(): show_page("settings"))
			if not OS.has_feature("web"):
				_item(m, "QUIT", func(): get_tree().quit())
			_hints([["A", "SELECT"], ["↕", "MOVE"]])
		"settings":
			_crumb("MAIN MENU", "SETTINGS")
			var m := _vbox(body, 2)
			m.position = Vector2(40, 170)
			m.size = Vector2(400, 0)
			_item(m, "AUDIO", func(): show_page("audio"), "Engine, horn and bell, ambience")
			_item(m, "DISPLAY", func(): show_page("display"), "Graphics, field of view, screen")
			_item(m, "STORAGE", func(): show_page("storage"), "Installed content and space used")
			_gapv(m, 14)
			_item(m, "BACK", back, "", true, 22)
			_hints([["A", "OPEN"], ["B", "BACK"]])
		"audio":
			_crumb("SETTINGS", "AUDIO")
			var pnl := _panel(Vector2(180, 160), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 2)
			var st: Dictionary = game.settings
			_slider(v, "MASTER", st["vol_master"], func(x): game.set_setting("vol_master", x))
			_slider(v, "LOCOMOTIVE", st["vol_engine"], func(x): game.set_setting("vol_engine", x))
			_slider(v, "HORN & BELL", st["vol_horn"], func(x): game.set_setting("vol_horn", x))
			_slider(v, "AMBIENCE", st["vol_ambient"], func(x): game.set_setting("vol_ambient", x))
			_hints([["↕", "MOVE"], ["↔", "− / +"], ["B", "BACK"]])
		"display":
			_crumb("SETTINGS", "DISPLAY")
			var pnl := _panel(Vector2(180, 160), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 2)
			_choice(v, "GRAPHICS", func(): return game.quality_name(), func(d): game.cycle_quality(d))
			var fov := _slider(v, "FIELD OF VIEW", (float(game.settings["fov"]) - 55.0) / 35.0, func(x): game.set_setting("fov", 55.0 + x * 35.0), func(x): return "%d°" % int(round(55.0 + x * 35.0)))
			fov.step = 1.0 / 35.0
			if not OS.has_feature("mobile"):
				_choice(v, "FULLSCREEN", func(): return "ON" if game.settings["fullscreen"] else "OFF", func(_d): game.set_setting("fullscreen", not game.settings["fullscreen"]))
			_choice(v, "SHOW FPS", func(): return "ON" if game.settings["show_fps"] else "OFF", func(_d): game.set_setting("show_fps", not game.settings["show_fps"]))
			_hints([["↕", "MOVE"], ["↔", "CHANGE"], ["B", "BACK"]])
		"storage":
			_crumb("SETTINGS", "STORAGE")
			var pnl := _panel(Vector2(180, 160), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 4)
			var total := 0.0
			for id in game.packs.PACKS:
				var nm: String = game.packs.PACKS[id]["name"]
				var pid: String = id
				if game.packs.installed(id):
					var mb: float = game.packs.size_mb(id)
					total += mb
					_choice(v, nm.to_upper(), func(): return "%d MB   DELETE" % int(mb), func(_d): game.packs.remove(pid); toast("%s will be removed when you restart." % nm); show_page.call_deferred("storage", false), 18)
				else:
					_choice(v, nm.to_upper(), func(): return "NOT INSTALLED", func(_d): show_page("download"), 18)
			_text(v, "Installed: %d MB. Get more under DOWNLOAD CONTENT." % int(total), 15)
			_hints([["A", "SELECT"], ["B", "BACK"]])
		"download":
			_download_page(vw)
		"play":
			_crumb("MAIN MENU", "PLAY")
			var m := _vbox(body, 2)
			m.position = Vector2(40, 170)
			m.size = Vector2(520, 0)
			_item(m, "SWITCH CHALLENGE", func(): show_page("depart"), "Read the switches, follow the yardmaster. How far can you run?")
			_item(m, "CAREER", func(): pass, "Coming soon", false)
			_item(m, "PRACTICE", func(): pass, "Coming soon", false)
			_item(m, "TUTORIAL", func(): pass, "Coming soon", false)
			_gapv(m, 14)
			_item(m, "BACK", back, "", true, 22)
			_hints([["A", "SELECT"], ["B", "BACK"]])
		"depart":
			_crumb("PLAY", "SWITCH CHALLENGE")
			var pnl := _panel(Vector2(180, 150), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 2)
			_loco_rows(v)
			_choice(v, "CARS", func(): return game.consist["cars"], func(d): game.set_consist("cars", int(game.consist["cars"]) + 10 * d))
			_choice(v, "LOADING", func(): return str(game.consist["load"]).to_upper(), func(d): _cycle("load", game.LOAD_KINDS, d))
			_choice(v, "DPU", func(): return str(game.consist["dpu"]).to_upper(), func(d): _cycle("dpu", game.DPU_KINDS, d))
			info_lbl = _text(v, game.consist_text(), 15, Color(0.75, 1.0, 0.8, 0.9))
			if not game.packs.installed(game.packs.pack_for_loco(game.loco_model)):
				_text(v, "Built-in cab. Get the HD cab under DOWNLOAD CONTENT.", 14, Color(GOLD, 0.9))
			var row := HBoxContainer.new()
			row.alignment = BoxContainer.ALIGNMENT_END
			row.add_theme_constant_override("separation", 14)
			v.add_child(row)
			_button(row, "BACK", back)
			_button(row, "DEPART", func(): game.start_switch_challenge(), true)
			_hints([["↕", "MOVE"], ["↔", "CHANGE"], ["B", "BACK"]])
		"locos":
			_crumb("MAIN MENU", "LOCOMOTIVES")
			var pnl := _panel(Vector2(180, 150), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 2)
			_loco_rows(v)
			_choice(v, "CAB LAYOUT", func(): return game.cab_builder.LAYOUT_NAMES.get(game.cab_layout(), "STANDARD"), func(d): game.cycle_cab_layout(d))
			info_lbl = _text(v, LOCO_INFO[game.loco_model][1], 15)
			var srow := HBoxContainer.new()
			srow.alignment = BoxContainer.ALIGNMENT_END
			v.add_child(srow)
			_button(srow, "DIESEL SHOP", func(): game.open_shop(), true)
			var id: String = game.packs.pack_for_loco(game.loco_model)
			if game.packs.installed(id):
				_text(v, "HD cab installed", 15, Color(0.6, 1.0, 0.65, 0.9))
			else:
				_text(v, "Built-in cab. Get the HD cab under DOWNLOAD CONTENT.", 14, Color(GOLD, 0.9))
			_hints([["↕", "MOVE"], ["↔", "CHANGE"], ["B", "BACK"]])
		"profile":
			_crumb("MAIN MENU", "PROFILE")
			var pnl := _panel(Vector2(180, 150), Vector2(vw - 360, 0))
			var v := _vbox(pnl, 8)
			var r := _row(v, "NAME")
			var le := LineEdit.new()
			le.text = str(game.profile["name"])
			le.max_length = 20
			le.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			le.add_theme_font_override("font", f_bold)
			le.add_theme_font_size_override("font_size", 22)
			le.add_theme_color_override("font_color", Color(1, 0.95, 0.82))
			var ul := StyleBoxFlat.new()
			ul.bg_color = Color(0, 0, 0, 0)
			ul.border_color = GOLD
			ul.border_width_bottom = 2
			for sname in ["normal", "focus", "read_only"]:
				le.add_theme_stylebox_override(sname, ul)
			le.text_changed.connect(func(s): game.set_profile_name(s))
			le.focus_entered.connect(func(): r[2].call(true))
			le.focus_exited.connect(func(): r[2].call(false))
			(r[1] as HBoxContainer).add_child(le)
			var pr: Dictionary = game.profile
			_text(v, "Best score %s     Runs %d     Miles run %.1f" % [game._commas(game.best), int(pr["runs"]), float(pr["miles"])], 17)
			_text(v, "Up to 4 profiles per device, character creation and customization are coming next.", 14, Color(CREAM, 0.6))
			_hints([["A", "EDIT"], ["B", "BACK"]])
	_focus_first.call_deferred()

func _gapv(parent: Node, h: float) -> void:
	var c := Control.new()
	c.custom_minimum_size = Vector2(0, h)
	parent.add_child(c)

## DOWNLOAD CONTENT: how packs work on the left, the packs on the right.
const PACK_INFO := {
	"sd70ace": ["Detailed AAR control stand cab, textures and wear", 32],
	"es44ac": ["Detailed GE control stand cab", 32],
	"gp38": ["Short and long hood forward, factory tan and green repaint", 19],
}
const SOON := [["A-LINE: RICHMOND – PETERSBURG", "Region pack"], ["CREW CHARACTERS VOL. 1", "Character pack"]]

func _download_page(vw: float) -> void:
	_crumb("MAIN MENU", "DOWNLOAD CONTENT")
	var left := _panel(Vector2(46, 150), Vector2(400, 0))
	var lv := _vbox(left, 8)
	_label(f_bold, 17, GOLD, "HOW IT WORKS", 0.24, lv)
	_text(lv, "The game installs small so it fits on any phone. Extra content comes as packs you download here, only when you want them.", 16)
	_text(lv, "HD CABS replace the built-in cab with a detailed one. You can always play without them.", 16)
	_text(lv, "REGIONS add new territory and towns.  CHARACTERS add new looks for your railroader.", 16)
	_text(lv, "Packs stay on your device. Delete any of them under Settings → Storage, and download again any time. Wi-Fi recommended.", 16)
	var right := _panel(Vector2(470, 150), Vector2(vw - 470 - 46, 0))
	var rv := _vbox(right, 2)
	var missing: Array = []
	for id in game.packs.PACKS:
		var have: bool = game.packs.installed(id)
		if not have:
			missing.append(id)
		var pid: String = id
		var info: Array = PACK_INFO.get(id, ["", 0])
		var b := _pack_row(rv, str(game.packs.PACKS[id]["name"]).to_upper(), info[0], "%d MB" % (int(game.packs.size_mb(id)) if have else int(info[1])),
			"INSTALLED" if have else "DOWNLOAD", have)
		dl_rows[pid] = b
		b.pressed.connect(func():
			if game.packs.installed(pid):
				toast("Installed. Delete it under Settings → Storage.")
			else:
				_start_downloads([pid]))
	for s in SOON:
		var b := _pack_row(rv, s[0], s[1] + "  ·  coming soon", "—", "SOON", false)
		b.disabled = true
		b.modulate.a = 0.55
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 12)
	rv.add_child(foot)
	dl_lbl = _text(foot, "Installed %d MB" % _installed_mb(), 15)
	dl_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	dl_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if missing.size() > 1:
		_button(foot, "DOWNLOAD ALL", func(): _start_downloads(missing))
	_hints([["A", "DOWNLOAD"], ["↕", "MOVE"], ["B", "BACK"]])

func _installed_mb() -> int:
	var t2 := 0.0
	for id in game.packs.PACKS:
		t2 += game.packs.size_mb(id)
	return int(t2)

func _pack_row(parent: Node, name: String, desc: String, size: String, status: String, have: bool) -> Button:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(0, 62)
	_flat(b)
	b.add_theme_stylebox_override("focus", row_hl)
	b.add_theme_stylebox_override("hover", row_hl)
	parent.add_child(b)
	var hb := HBoxContainer.new()
	hb.set_anchors_preset(Control.PRESET_FULL_RECT)
	hb.offset_left = 18
	hb.offset_right = -12
	hb.add_theme_constant_override("separation", 12)
	hb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(hb)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -4)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hb.add_child(v)
	var n := _label(f_bold, 20, CREAM, name, 0.1, v)
	n.name = "nm"
	_label(f_med, 14, Color(CREAM, 0.72), desc, 0.02, v)
	var sz := _label(f_bold, 18, Color(CREAM, 0.85), size, 0.04, hb)
	sz.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var tag := _label(f_bold, 13, Color(0.65, 0.9, 0.65) if have else GOLD, status, 0.12, hb)
	tag.name = "tag"
	tag.custom_minimum_size = Vector2(96, 0)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tag.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var ts := StyleBoxFlat.new()
	ts.bg_color = Color(0.3, 0.55, 0.3, 0.25) if have else Color(0, 0, 0, 0)
	ts.border_color = Color(0, 0, 0, 0) if have else GOLD
	ts.set_border_width_all(1)
	ts.set_corner_radius_all(2)
	ts.content_margin_top = 3
	ts.content_margin_bottom = 3
	tag.add_theme_stylebox_override("normal", ts)
	b.focus_entered.connect(func(): n.add_theme_color_override("font_color", GOLD))
	b.focus_exited.connect(func(): n.add_theme_color_override("font_color", CREAM))
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	return b

func _start_downloads(ids: Array) -> void:
	if game.packs.busy_id != "":
		return
	dl_queue = ids.duplicate()
	if not game.packs.progress.is_connected(_on_dl_progress):
		game.packs.progress.connect(_on_dl_progress)
		game.packs.finished.connect(_on_dl_done)
	game.packs.download(dl_queue.pop_front())

func _on_dl_progress(id: String, done: int, total: int) -> void:
	var b: Button = dl_rows.get(id)
	if b and is_instance_valid(b):
		var tag := b.find_child("tag", true, false) as Label
		if tag:
			tag.text = ("%d%%" % int(100.0 * done / total)) if total > 0 else ("%.1f MB" % (done / 1048576.0))
	if dl_lbl and is_instance_valid(dl_lbl):
		var nm: String = game.packs.PACKS[id]["name"]
		dl_lbl.text = ("Downloading %s   %.1f / %.1f MB" % [nm, done / 1048576.0, total / 1048576.0]) if total > 0 else ("Downloading %s   %.1f MB" % [nm, done / 1048576.0])

func _on_dl_done(id: String, ok: bool, msg: String) -> void:
	var nm: String = game.packs.PACKS[id]["name"]
	if ok:
		game.on_pack_installed()
	toast("%s: %s" % [nm, msg])
	if ok and not dl_queue.is_empty():
		game.packs.download(dl_queue.pop_front())
	elif visible and (page == "download" or page == "storage" or page == "locos"):
		show_page.call_deferred(page, false)

func _loco_rows(parent: Node) -> void:
	_choice(parent, "LOCOMOTIVE", func(): return LOCO_INFO[game.loco_model][0], func(d):
		var i := LOCO_ORDER.find(game.loco_model)
		game.set_loco(LOCO_ORDER[(i + d + LOCO_ORDER.size()) % LOCO_ORDER.size()])
		_rebuild_rows())
	_choice(parent, "UNITS", func(): return game.consist["units"], func(d): game.set_consist("units", (int(game.consist["units"]) - 1 + d + 4) % 4 + 1))
	if game.loco_model.begins_with("classic"):
		_choice(parent, "DYNAMIC BRAKE", func(): return "EQUIPPED" if game.classic_db else "NOT EQUIPPED", func(_d): game.set_classic_db(not game.classic_db))

## Changing locomotive can add/remove the dynamic brake row, so rebuild the page.
func _rebuild_rows() -> void:
	show_page.call_deferred(page, false)

func _cycle(key: String, kinds: Array, d: int) -> void:
	var i := kinds.find(game.consist[key])
	game.set_consist(key, kinds[(i + d + kinds.size()) % kinds.size()])

func _focus_first() -> void:
	var stack2: Array = [body]
	while not stack2.is_empty():
		var n: Node = stack2.pop_front()
		if n is Control and (n as Control).focus_mode == Control.FOCUS_ALL and n.is_visible_in_tree() and not (n is Button and (n as Button).disabled):
			(n as Control).grab_focus()
			return
		stack2.append_array(n.get_children())

func back() -> void:
	if stack.is_empty():
		return
	show_page(stack.pop_back(), false)

func toast(msg: String) -> void:
	toast_lbl.text = msg
	toast_t = 3.5
