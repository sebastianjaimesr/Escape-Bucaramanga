class_name UITheme
extends RefCounted
## Tema visual de la interfaz (versión 2.0): paneles de vidrio oscuro con una
## franja de acento arriba, botones planos con barra lateral al enfocarse,
## jerarquía tipográfica clara y animaciones cortas. Neón nocturno de Bucaramanga,
## pero limpio y legible.

const ACCENT := Color(1.0, 0.33, 0.45)       # rojo coral (camiseta de Sebas)
const ACCENT_BLUE := Color(0.35, 0.62, 1.0)  # azul de la patrulla
const GOLD := Color(1.0, 0.82, 0.42)         # granizado / estrellas
const MINT := Color(0.45, 1.0, 0.72)
const TEXT := Color(1.0, 0.97, 0.92)
const TEXT_DIM := Color(0.72, 0.74, 0.9)
const BG := Color(0.055, 0.045, 0.12, 0.94)

static var _theme: Theme


## Panel de vidrio oscuro: borde fino, franja de color arriba y sombra suave.
static func panel_style(bg: Color = BG, border: Color = ACCENT_BLUE, width: int = 3) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = Color(border.r, border.g, border.b, 0.9)
	sb.border_width_left = 1
	sb.border_width_right = 1
	sb.border_width_bottom = 1
	sb.border_width_top = maxi(width, 1)
	sb.set_corner_radius_all(12)
	sb.content_margin_left = 22
	sb.content_margin_right = 22
	sb.content_margin_top = 16
	sb.content_margin_bottom = 16
	sb.shadow_color = Color(0, 0, 0, 0.45)
	sb.shadow_size = 14
	sb.shadow_offset = Vector2(0, 6)
	sb.anti_aliasing = true
	return sb


## Placa translúcida para el HUD (no tapa el juego).
static func plate_style(accent: Color = Color(1, 1, 1, 0.0)) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.03, 0.02, 0.08, 0.58)
	sb.border_color = Color(1, 1, 1, 0.09) if accent.a == 0.0 else accent
	sb.set_border_width_all(1)
	if accent.a > 0.0:
		sb.border_width_bottom = 2
	sb.set_corner_radius_all(9)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 5
	sb.content_margin_bottom = 5
	sb.anti_aliasing = true
	return sb


static func _button_style(bg: Color, border: Color, left: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.border_width_left = left
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 16 + left
	sb.content_margin_right = 16
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	sb.anti_aliasing = true
	return sb


static func get_theme() -> Theme:
	if _theme != null:
		return _theme
	var t := Theme.new()
	t.default_font_size = 20
	t.set_color("font_color", "Label", TEXT)
	t.set_color("font_outline_color", "Label", Color(0.03, 0.01, 0.08))
	t.set_constant("outline_size", "Label", 5)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.35))
	t.set_constant("shadow_offset_y", "Label", 2)
	t.set_stylebox("normal", "Button", _button_style(Color(0.07, 0.055, 0.15, 0.82), Color(1, 1, 1, 0.12), 1))
	t.set_stylebox("hover", "Button", _button_style(Color(0.24, 0.07, 0.17, 0.92), ACCENT, 5))
	t.set_stylebox("focus", "Button", _button_style(Color(0.28, 0.08, 0.18, 0.94), ACCENT, 5))
	t.set_stylebox("pressed", "Button", _button_style(Color(GOLD.r, GOLD.g, GOLD.b, 0.3), GOLD, 5))
	t.set_stylebox("disabled", "Button", _button_style(Color(0, 0, 0, 0.25), Color(1, 1, 1, 0.05), 1))
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_hover_color", "Button", Color(1, 0.94, 0.78))
	t.set_color("font_focus_color", "Button", Color(1, 0.94, 0.78))
	t.set_color("font_pressed_color", "Button", Color(1, 1, 1))
	t.set_color("font_disabled_color", "Button", Color(0.45, 0.45, 0.52))
	t.set_color("font_outline_color", "Button", Color(0.03, 0.01, 0.08))
	t.set_constant("outline_size", "Button", 4)
	t.set_font_size("font_size", "Button", 21)
	t.set_stylebox("panel", "PanelContainer", panel_style())
	t.set_font_size("font_size", "CheckButton", 20)
	t.set_color("font_color", "CheckButton", TEXT)
	t.set_stylebox("focus", "CheckButton", _button_style(Color(ACCENT.r, ACCENT.g, ACCENT.b, 0.18), ACCENT, 4))
	t.set_stylebox("hover", "CheckButton", _button_style(Color(1, 1, 1, 0.06), Color(1, 1, 1, 0.2), 1))
	t.set_stylebox("normal", "CheckButton", _button_style(Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.0), 0))
	var slider := StyleBoxFlat.new()
	slider.bg_color = Color(1, 1, 1, 0.12)
	slider.set_corner_radius_all(4)
	slider.content_margin_top = 3
	slider.content_margin_bottom = 3
	t.set_stylebox("slider", "HSlider", slider)
	var grab := StyleBoxFlat.new()
	grab.bg_color = ACCENT
	grab.set_corner_radius_all(4)
	t.set_stylebox("grabber_area", "HSlider", grab)
	t.set_stylebox("grabber_area_highlight", "HSlider", grab)
	_theme = t
	return t


## Botón con sonido y un leve crecimiento al enfocarlo (teclado, mando o ratón).
static func button(text: String, callback: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(300, 46)
	b.pressed.connect(func() -> void: AudioManager.play_sfx("ui_select"))
	b.pressed.connect(callback)
	b.focus_entered.connect(func() -> void:
		AudioManager.play_sfx("ui_move")
		_pop(b, 1.035))
	b.focus_exited.connect(func() -> void: _pop(b, 1.0))
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			b.grab_focus())
	b.resized.connect(func() -> void: b.pivot_offset = b.size * 0.5)
	return b


static func _pop(c: Control, target: float) -> void:
	if not c.is_inside_tree():
		return
	c.pivot_offset = c.size * 0.5
	var tw := c.create_tween()
	tw.tween_property(c, "scale", Vector2(target, target), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Fila de 3 estrellas (llenas según `count`) para menús y resultados.
static func stars_row(count: int, size: int = 24) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 2)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for i in 3:
		row.add_child(star_icon(i < count, size))
	return row


static func star_icon(filled: bool, size: int = 24) -> TextureRect:
	var t := TextureRect.new()
	t.texture = SpriteFactory.atlas("res://assets/ui/star.png", Rect2(0 if filled else 32, 0, 32, 32))
	t.custom_minimum_size = Vector2(size, size)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.pivot_offset = Vector2(size, size) * 0.5
	return t


static func title_label(text: String, size: int = 40, color: Color = TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 9)
	l.add_theme_constant_override("shadow_offset_y", 3)
	l.add_theme_color_override("font_shadow_color", Color(color.r * 0.3, color.g * 0.1, color.b * 0.3, 0.8))
	return l


## Etiqueta pequeña en mayúsculas para encabezados de sección ("NIVEL 3", "PAUSA").
static func caption(text: String, color: Color = TEXT_DIM, size: int = 13) -> Label:
	var l := Label.new()
	l.text = text.to_upper()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 3)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Panel con franja de acento del color indicado (victoria verde, derrota roja...).
static func accent_panel(accent: Color) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", panel_style(BG, accent, 4))
	return p


## Entrada estándar de paneles: aparece desde abajo con un leve rebote.
static func pop_in(c: Control, delay: float = 0.0) -> void:
	c.modulate.a = 0.0
	c.scale = Vector2(0.94, 0.94)
	c.resized.connect(func() -> void: c.pivot_offset = c.size * 0.5, CONNECT_ONE_SHOT)
	var tw := c.create_tween().set_parallel(true)
	tw.tween_property(c, "modulate:a", 1.0, 0.22).set_delay(delay)
	tw.tween_property(c, "scale", Vector2.ONE, 0.3).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Confeti de colores para victoria y final (partículas de CPU en la interfaz).
static func confetti(parent: Control, amount: int = 60) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.texture = load("res://assets/sprites/particle.png")
	p.amount = amount
	p.lifetime = 4.0
	p.preprocess = 1.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(520, 4)
	p.position = Vector2(480, -10)
	p.direction = Vector2.DOWN
	p.spread = 25.0
	p.gravity = Vector2(0, 40)
	p.initial_velocity_min = 40.0
	p.initial_velocity_max = 110.0
	p.angular_velocity_min = -300.0
	p.angular_velocity_max = 300.0
	p.scale_amount_min = 1.2
	p.scale_amount_max = 2.2
	var g := Gradient.new()
	g.set_color(0, ACCENT)
	g.set_color(1, ACCENT_BLUE)
	g.add_point(0.33, GOLD)
	g.add_point(0.66, MINT)
	p.color_initial_ramp = g
	parent.add_child(p)
	return p


## Fila con los cuatro protagonistas animados y sus nombres.
static func cast_row() -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 26)
	for id: String in ["protagonist", "gorra", "rulos", "gafas"]:
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 0)
		row.add_child(col)
		var holder := Control.new()
		holder.custom_minimum_size = Vector2(64, 64)
		col.add_child(holder)
		var spr := AnimatedSprite2D.new()
		spr.sprite_frames = SpriteFactory.character_frames(GameState.character_sheet(id))
		spr.scale = Vector2(2, 2)
		spr.position = Vector2(32, 32)
		spr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		holder.add_child(spr)
		spr.play(&"idle")
		spr.speed_scale = randf_range(0.9, 1.1)
		var l := UITheme.caption(GameState.character_name(id), UITheme.TEXT, 14)
		col.add_child(l)
	return row
