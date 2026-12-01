class_name HUD
extends CanvasLayer
## HUD: salud, vidas, granizados, pistas, hormigas culonas, amigos, objetivo,
## puntaje con combo y distancia de la patrulla.

var _hearts: Array[TextureRect] = []
var _lives_label: Label
var _boca_label: Label
var _pistas_box: HBoxContainer
var _pistas_label: Label
var _friends_label: Label
var _objective: Label
var _level_title: Label
var _chase_box: VBoxContainer
var _chase_bar: ProgressBar
var _hint: Label
var _prompt: Label
var _toast: Label
var _hint_time := 0.0
var _toast_time := 0.0
var _heart_full: AtlasTexture
var _heart_empty: AtlasTexture
var _fill_styles: Dictionary = {}
var _score_label: Label
var _combo_label: Label
var _mute_label: Label
var _hormigas_box: HBoxContainer
var _hormigas_label: Label
var _hormigas_total := 3
var _shown_score := 0.0
var _target_score := 0
var _heart_flash: AtlasTexture
var _last_health := -1
var _chase_icon: TextureRect
var _objective_plate: PanelContainer
var _beat_time := 0.0


func _ready() -> void:
	layer = 10
	add_to_group("hud")
	_heart_full = SpriteFactory.atlas("res://assets/ui/hearts.png", Rect2(0, 0, 16, 16))
	_heart_empty = SpriteFactory.atlas("res://assets/ui/hearts.png", Rect2(16, 0, 16, 16))
	_heart_flash = SpriteFactory.atlas("res://assets/ui/hearts.png", Rect2(32, 0, 16, 16))
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UITheme.get_theme()
	add_child(root)

	# Esquina superior izquierda: salud, vidas y contadores sobre un panel translúcido
	var left_panel := PanelContainer.new()
	left_panel.position = Vector2(10, 8)
	left_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	left_panel.add_theme_stylebox_override("panel", _plate())
	root.add_child(left_panel)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 2)
	left_panel.add_child(left)
	var hearts_row := HBoxContainer.new()
	hearts_row.add_theme_constant_override("separation", 2)
	left.add_child(hearts_row)
	for i in GameState.MAX_HEALTH:
		var tr := TextureRect.new()
		tr.texture = _heart_full
		tr.custom_minimum_size = Vector2(28, 28)
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		tr.pivot_offset = Vector2(14, 14)
		hearts_row.add_child(tr)
		_hearts.append(tr)
	var counters := HBoxContainer.new()
	counters.add_theme_constant_override("separation", 8)
	left.add_child(counters)
	var life_icon := TextureRect.new()
	life_icon.texture = load("res://assets/ui/life_icon.png")
	life_icon.custom_minimum_size = Vector2(22, 22)
	life_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	life_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	counters.add_child(life_icon)
	_lives_label = _label("x5", 18)
	counters.add_child(_lives_label)
	var boca_icon := TextureRect.new()
	boca_icon.texture = SpriteFactory.atlas("res://assets/sprites/granizado.png", Rect2(0, 0, 16, 16))
	boca_icon.custom_minimum_size = Vector2(22, 22)
	boca_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	boca_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	counters.add_child(boca_icon)
	_boca_label = _label("0", 18)
	counters.add_child(_boca_label)
	_pistas_box = HBoxContainer.new()
	counters.add_child(_pistas_box)
	var pista_icon := TextureRect.new()
	pista_icon.texture = SpriteFactory.atlas("res://assets/sprites/pista.png", Rect2(0, 0, 16, 16))
	pista_icon.custom_minimum_size = Vector2(22, 22)
	pista_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pista_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_pistas_box.add_child(pista_icon)
	_pistas_label = _label("0", 18)
	_pistas_box.add_child(_pistas_label)
	_pistas_box.visible = false
	_hormigas_box = HBoxContainer.new()
	counters.add_child(_hormigas_box)
	var hormiga_icon := TextureRect.new()
	hormiga_icon.texture = load("res://assets/ui/hormiga_icon.png")
	hormiga_icon.custom_minimum_size = Vector2(22, 22)
	hormiga_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	hormiga_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_hormigas_box.add_child(hormiga_icon)
	_hormigas_label = _label("0/3", 18)
	_hormigas_label.add_theme_color_override("font_color", Color(1, 0.78, 0.5))
	_hormigas_box.add_child(_hormigas_label)
	_friends_label = _label("", 16)
	_friends_label.add_theme_color_override("font_color", Color(1, 0.88, 0.5))
	left.add_child(_friends_label)

	# Centro superior: nivel y objetivo
	var top := VBoxContainer.new()
	top.set_anchors_preset(Control.PRESET_CENTER_TOP)
	top.anchor_left = 0.5
	top.anchor_right = 0.5
	top.offset_left = -245
	top.offset_right = 245
	top.offset_top = 10
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(top)
	top.add_theme_constant_override("separation", 2)
	_level_title = _label("", 13)
	_level_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_level_title.add_theme_color_override("font_color", UITheme.TEXT_DIM)
	top.add_child(_level_title)
	_objective_plate = PanelContainer.new()
	_objective_plate.add_theme_stylebox_override("panel", UITheme.plate_style(Color(1.0, 0.82, 0.42, 0.55)))
	_objective_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_objective_plate.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	top.add_child(_objective_plate)
	_objective = _label("", 17)
	_objective.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_objective.autowrap_mode = TextServer.AUTOWRAP_OFF
	_objective_plate.add_child(_objective)

	# Esquina superior derecha: puntaje, combo y distancia a la patrulla
	var right := VBoxContainer.new()
	right.anchor_left = 1.0
	right.anchor_right = 1.0
	right.offset_left = -236
	right.offset_right = -12
	right.offset_top = 8
	right.add_theme_constant_override("separation", 2)
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(right)
	var score_panel := PanelContainer.new()
	score_panel.add_theme_stylebox_override("panel", _plate())
	score_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	right.add_child(score_panel)
	var score_row := HBoxContainer.new()
	score_row.alignment = BoxContainer.ALIGNMENT_END
	score_panel.add_child(score_row)
	var score_caption := _label("PUNTAJE", 14)
	score_caption.add_theme_color_override("font_color", Color(0.7, 0.75, 1.0))
	score_caption.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	score_row.add_child(score_caption)
	_score_label = _label("000000", 26)
	_score_label.add_theme_color_override("font_color", Color(1, 0.92, 0.6))
	_score_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_score_label.custom_minimum_size = Vector2(110, 0)
	score_row.add_child(_score_label)
	_combo_label = _label("", 18)
	_combo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_combo_label.add_theme_color_override("font_color", Color(1, 0.55, 0.35))
	right.add_child(_combo_label)
	_chase_box = VBoxContainer.new()
	right.add_child(_chase_box)
	var chase_label := _label("Distancia a la patrulla", 14)
	chase_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	chase_label.add_theme_color_override("font_color", UITheme.TEXT_DIM)
	_chase_box.add_child(chase_label)
	_chase_bar = ProgressBar.new()
	_chase_bar.custom_minimum_size = Vector2(200, 12)
	_chase_bar.show_percentage = false
	_chase_bar.max_value = 1.0
	_chase_bar.step = 0.001
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.03, 0.02, 0.08, 0.7)
	bg.set_corner_radius_all(6)
	bg.border_color = Color(1, 1, 1, 0.15)
	bg.set_border_width_all(1)
	bg.anti_aliasing = true
	_chase_bar.add_theme_stylebox_override("background", bg)
	_chase_box.add_child(_chase_bar)
	# Mini dron que se desliza sobre la barra: más cerca del borde = más peligro.
	_chase_icon = TextureRect.new()
	_chase_icon.texture = SpriteFactory.atlas("res://assets/sprites/patrol_drone.png", Rect2(0, 0, 48, 32))
	_chase_icon.custom_minimum_size = Vector2(30, 20)
	_chase_icon.size = Vector2(30, 20)
	_chase_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_chase_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_chase_icon.position = Vector2(-16, -5)
	_chase_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chase_bar.add_child(_chase_icon)
	_set_bar_color(Color(0.3, 1.0, 0.6))
	_chase_box.visible = false
	_mute_label = _label("Sonido silenciado (M)", 14)
	_mute_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_mute_label.add_theme_color_override("font_color", Color(0.8, 0.8, 0.9))
	right.add_child(_mute_label)
	_mute_label.visible = AudioManager.is_muted()
	AudioManager.mute_changed.connect(func(m: bool) -> void: _mute_label.visible = m)

	# Mensajes
	_hint = _label("", 20)
	_hint.anchor_left = 0.1
	_hint.anchor_right = 0.9
	# En pantallas táctiles los botones ocupan la franja inferior: el texto sube.
	_hint.anchor_top = 0.62 if DisplayServer.is_touchscreen_available() else 0.86
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hint.add_theme_color_override("font_color", Color(0.75, 0.95, 1.0))
	root.add_child(_hint)
	_prompt = _label("", 18)
	_prompt.anchor_left = 0.3
	_prompt.anchor_right = 0.7
	_prompt.anchor_top = 0.56
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.add_theme_color_override("font_color", Color(1, 0.9, 0.5))
	root.add_child(_prompt)
	_toast = _label("", 30)
	_toast.add_theme_constant_override("outline_size", 8)
	_toast.anchor_left = 0.05
	_toast.anchor_right = 0.95
	_toast.anchor_top = 0.3
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	root.add_child(_toast)

	GameState.health_changed.connect(_on_health_changed)
	GameState.lives_changed.connect(_on_lives_changed)
	GameState.granizados_changed.connect(_on_granizados_changed)
	GameState.pistas_changed.connect(_on_pistas_changed)
	GameState.friends_changed.connect(_on_friends_changed)
	GameState.score_changed.connect(_on_score_changed)
	GameState.hormigas_changed.connect(_on_hormigas_changed)
	GameState.combo_changed.connect(_on_combo_changed)
	refresh_all()


func _plate() -> StyleBoxFlat:
	return UITheme.plate_style()


func _label(text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _set_bar_color(c: Color) -> void:
	if not _fill_styles.has(c):
		var fill := StyleBoxFlat.new()
		fill.bg_color = c
		fill.set_corner_radius_all(6)
		fill.border_color = c.lightened(0.45)
		fill.border_width_top = 2
		fill.anti_aliasing = true
		_fill_styles[c] = fill
	_chase_bar.add_theme_stylebox_override("fill", _fill_styles[c])


func refresh_all() -> void:
	_on_health_changed(GameState.health, GameState.MAX_HEALTH)
	_on_lives_changed(GameState.lives)
	_on_granizados_changed(GameState.level_granizados)
	_on_pistas_changed(GameState.level_pistas)
	_on_friends_changed(GameState.friends)
	_on_hormigas_changed(GameState.level_hormigas)
	_target_score = GameState.level_score
	_shown_score = float(_target_score)
	_score_label.text = "%06d" % _target_score


func set_level_title(text: String) -> void:
	_level_title.text = text


func set_objective(text: String) -> void:
	_objective.text = text
	_objective_plate.visible = text != ""


func set_hormigas_total(total: int) -> void:
	_hormigas_total = total
	_hormigas_box.visible = total > 0
	_on_hormigas_changed(GameState.level_hormigas)


func show_pistas(value: bool) -> void:
	_pistas_box.visible = value


func set_chase_visible(value: bool) -> void:
	_chase_box.visible = value


func set_chase_distance(distance: float, max_distance: float) -> void:
	var ratio := clampf(distance / max_distance, 0.0, 1.0)
	_chase_bar.value = ratio
	if _chase_icon:
		_chase_icon.position.x = _chase_bar.size.x * ratio - 15.0
		_chase_icon.position.y = -5.0 + sin(Time.get_ticks_msec() * 0.008) * 1.5
	if ratio < 0.25:
		_set_bar_color(Color(1.0, 0.25, 0.3) if int(Time.get_ticks_msec() / 150) % 2 == 0 else Color(1, 0.6, 0.3))
	elif ratio < 0.5:
		_set_bar_color(Color(1.0, 0.75, 0.3))
	else:
		_set_bar_color(Color(0.3, 1.0, 0.6))


## En pantallas táctiles las ayudas nombran los botones en vez de las teclas.
const TOUCH_WORDS := [
	["con A/D o las flechas", "con los botones de dirección"],
	["con ESPACIO, W o flecha arriba", "con el botón de salto"],
	["Mantén SHIFT para correr", "Mantén el botón de correr"],
	["¡Corre (SHIFT) y salta!", "¡Corre y salta!"],
	["presiona E para hablar", "toca el botón E para hablar"],
	["con E:", "con el botón E:"],
]


static func touch_text(text: String) -> String:
	if not DisplayServer.is_touchscreen_available():
		return text
	for pair: Array in TOUCH_WORDS:
		text = text.replace(pair[0], pair[1])
	return text


func show_hint(text: String) -> void:
	_hint.text = touch_text(text)
	_hint_time = 5.0


func show_prompt(text: String) -> void:
	_prompt.text = text


func show_toast(text: String, duration: float = 2.5, color: Color = Color(1, 0.95, 0.85)) -> void:
	_toast.text = text
	_toast.add_theme_color_override("font_color", color)
	_toast_time = duration
	_toast.modulate.a = 1.0
	_toast.pivot_offset = _toast.size * 0.5
	_toast.scale = Vector2(0.6, 0.6)
	_toast.create_tween().tween_property(_toast, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _process(delta: float) -> void:
	if int(_shown_score) != _target_score:
		_shown_score = move_toward(_shown_score, _target_score, maxf(60.0, absf(_target_score - _shown_score) * 6.0) * delta)
		_score_label.text = "%06d" % int(_shown_score)
	if _hint_time > 0.0:
		_hint_time -= delta
		_hint.modulate.a = clampf(_hint_time, 0.0, 1.0)
	if _toast_time > 0.0:
		_toast_time -= delta
		_toast.modulate.a = clampf(_toast_time * 2.0, 0.0, 1.0)
	# Latido del último corazón cuando queda poca salud.
	if GameState.health == 1 and _hearts.size() > 0:
		_beat_time += delta
		var k := 1.0 + maxf(0.0, sin(_beat_time * 7.0)) * 0.18
		_hearts[0].scale = Vector2(k, k)


func _on_health_changed(health: int, max_health: int) -> void:
	for i in _hearts.size():
		_hearts[i].texture = _heart_full if i < health else _heart_empty
		_hearts[i].visible = i < max_health
		_hearts[i].scale = Vector2.ONE
	if _last_health >= 0 and health < _last_health:
		# Corazón perdido: destello blanco, crece y tiembla.
		for i in range(health, mini(_last_health, _hearts.size())):
			var h := _hearts[i]
			h.texture = _heart_flash
			var tw := h.create_tween()
			tw.tween_property(h, "scale", Vector2(1.5, 1.5), 0.06)
			tw.tween_property(h, "rotation", 0.3, 0.05)
			tw.tween_property(h, "rotation", -0.3, 0.05)
			tw.tween_property(h, "rotation", 0.0, 0.05)
			tw.tween_callback(func() -> void: h.texture = _heart_empty)
			tw.tween_property(h, "scale", Vector2.ONE, 0.15)
	elif _last_health >= 0 and health > _last_health:
		for i in range(_last_health, mini(health, _hearts.size())):
			var h := _hearts[i]
			h.scale = Vector2(0.3, 0.3)
			h.create_tween().tween_property(h, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_last_health = health


func _on_score_changed(score: int, delta_points: int) -> void:
	_target_score = score
	if delta_points >= 100:
		var tw := _score_label.create_tween()
		_score_label.pivot_offset = _score_label.size * Vector2(1.0, 0.5)
		tw.tween_property(_score_label, "scale", Vector2(1.25, 1.25), 0.08)
		tw.tween_property(_score_label, "scale", Vector2.ONE, 0.18)


func _on_combo_changed(combo: int) -> void:
	_combo_label.text = "COMBO x%d" % combo if combo > 1 else ""


func _on_hormigas_changed(count: int) -> void:
	_hormigas_label.text = "%d/%d" % [count, _hormigas_total]


func _on_lives_changed(lives: int) -> void:
	_lives_label.text = "x%d" % lives


func _on_granizados_changed(count: int) -> void:
	_boca_label.text = str(count)


func _on_pistas_changed(count: int) -> void:
	_pistas_label.text = str(count)


func _on_friends_changed(friends: Array) -> void:
	if friends.is_empty():
		_friends_label.text = ""
		return
	var names := PackedStringArray()
	for id: String in friends:
		names.append(GameState.character_name(id))
	_friends_label.text = "Grupo: " + ", ".join(names)
