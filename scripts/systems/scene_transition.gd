extends CanvasLayer
## Transiciones entre escenas (versión 2.0): una cortina de franjas diagonales
## cubre la pantalla (shader canvas_item, compatible con WebGL 2), muestra una
## tarjeta de título del nivel y se retira en sentido contrario. También ofrece
## destellos rápidos de pantalla para daño y momentos dramáticos.

signal transition_finished

const WIPE_SHADER := """
shader_type canvas_item;
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float reverse = 0.0;
uniform vec4 color_a : source_color = vec4(0.04, 0.02, 0.09, 1.0);
uniform vec4 color_b : source_color = vec4(0.09, 0.04, 0.16, 1.0);
uniform vec4 edge : source_color = vec4(1.0, 0.33, 0.45, 1.0);
uniform float aspect = 1.777;
void fragment() {
	vec2 uv = UV;
	uv.x *= aspect;
	// Franjas diagonales que avanzan escalonadas, con un filo de color.
	float band = floor(uv.y * 9.0);
	float jitter = fract(sin(band * 12.9898) * 43758.5453) * 0.12;
	float d = (uv.x + uv.y * 0.6) / (aspect + 0.6);
	float local = reverse > 0.5 ? (1.0 - d) : d;
	float threshold = progress * 1.3 - 0.15 + jitter;
	float cover = step(local, threshold);
	float rim = cover * step(threshold - 0.025, local);
	float stripe = step(0.5, fract((uv.x - uv.y) * 8.0));
	vec4 c = mix(color_a, color_b, stripe * 0.5);
	c = mix(c, edge, rim);
	COLOR = vec4(c.rgb, cover);
}
"""

var busy := false
var _fade: ColorRect
var _wipe: ColorRect
var _wipe_mat: ShaderMaterial
var _card: Control
var _title: Label
var _subtitle: Label
var _caption: Label
var _bar: ColorRect


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_wipe = ColorRect.new()
	_wipe.set_anchors_preset(Control.PRESET_FULL_RECT)
	_wipe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_wipe_mat = ShaderMaterial.new()
	var shader := Shader.new()
	shader.code = WIPE_SHADER
	_wipe_mat.shader = shader
	_wipe.material = _wipe_mat
	_wipe.visible = false
	add_child(_wipe)
	# Tarjeta de título: «NIVEL 3» pequeño, nombre grande y subtítulo.
	_card = Control.new()
	_card.set_anchors_preset(Control.PRESET_FULL_RECT)
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.visible = false
	add_child(_card)
	_caption = _make_label(18, UITheme.ACCENT)
	_caption.position.y = -62
	_card.add_child(_caption)
	_title = _make_label(46, Color(1, 0.96, 0.88))
	_title.position.y = -14
	_card.add_child(_title)
	_bar = ColorRect.new()
	_bar.color = UITheme.ACCENT
	_bar.anchor_left = 0.5
	_bar.anchor_right = 0.5
	_bar.anchor_top = 0.5
	_bar.anchor_bottom = 0.5
	_bar.offset_left = -90
	_bar.offset_right = 90
	_bar.offset_top = 26
	_bar.offset_bottom = 29
	_bar.pivot_offset = Vector2(90, 1)
	_card.add_child(_bar)
	_subtitle = _make_label(19, Color(0.72, 0.84, 1.0))
	_subtitle.position.y = 48
	_card.add_child(_subtitle)
	# Capa de destellos (daño, relámpagos)
	_fade = ColorRect.new()
	_fade.color = Color(0.03, 0.02, 0.07, 1.0)
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.modulate.a = 0.0
	add_child(_fade)


func _make_label(size: int, color: Color) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 8)
	l.add_theme_color_override("font_outline_color", Color(0.02, 0.01, 0.05))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _set_progress(v: float) -> void:
	_wipe_mat.set_shader_parameter("progress", v)


func change_scene(path: String, title: String = "", subtitle: String = "") -> void:
	if busy:
		return
	busy = true
	_wipe.mouse_filter = Control.MOUSE_FILTER_STOP
	var vp := get_viewport().get_visible_rect().size
	_wipe_mat.set_shader_parameter("aspect", vp.x / maxf(1.0, vp.y))
	_wipe_mat.set_shader_parameter("reverse", 0.0)
	_wipe.visible = true
	_set_progress(0.0)
	var tw := create_tween()
	tw.tween_method(_set_progress, 0.0, 1.0, 0.42).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	await tw.finished
	get_tree().paused = false
	var err := get_tree().change_scene_to_file(path)
	if err != OK:
		push_error("No se pudo cargar la escena %s (%d)" % [path, err])
	if title != "":
		_show_card(title, subtitle)
		await get_tree().create_timer(1.4, true).timeout
		var out := create_tween().set_parallel(true)
		out.tween_property(_card, "modulate:a", 0.0, 0.2)
		await out.finished
		_card.visible = false
	else:
		await get_tree().process_frame
	_wipe_mat.set_shader_parameter("reverse", 1.0)
	var tw2 := create_tween()
	tw2.tween_method(_set_progress, 1.0, 0.0, 0.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	await tw2.finished
	_wipe.visible = false
	_wipe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	busy = false
	transition_finished.emit()


func _show_card(title: String, subtitle: String) -> void:
	# «Nivel 3: El CAI de San Pío» -> «NIVEL 3» + «El CAI de San Pío»
	var parts := title.split(": ", false, 1)
	_caption.text = parts[0].to_upper() if parts.size() > 1 else ""
	_title.text = parts[1] if parts.size() > 1 else title
	_subtitle.text = subtitle
	_card.visible = true
	_card.modulate.a = 0.0
	_title.modulate.a = 0.0
	_title.position.x = 40.0
	_bar.scale.x = 0.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(_card, "modulate:a", 1.0, 0.2)
	tw.tween_property(_title, "modulate:a", 1.0, 0.35).set_delay(0.05)
	tw.tween_property(_title, "position:x", 0.0, 0.45).set_delay(0.05).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	tw.tween_property(_bar, "scale:x", 1.0, 0.5).set_delay(0.15).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)


## Destello rápido de pantalla (daño, cambios dramáticos).
func flash(color: Color = Color(1, 0.2, 0.25, 0.35), duration: float = 0.25) -> void:
	if busy:
		return
	_fade.color = color
	_fade.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_property(_fade, "modulate:a", 0.0, duration)
	await tw.finished
