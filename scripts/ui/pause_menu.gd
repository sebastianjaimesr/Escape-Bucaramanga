class_name PauseMenu
extends CanvasLayer
## Pantalla de pausa: continuar, reiniciar nivel, opciones y menú principal.

var is_open := false
var _root: Control
var _menu: VBoxContainer
var _options: OptionsPanel
var _status: Label
var _panel: PanelContainer


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UITheme.get_theme()
	add_child(_root)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.01, 0.06, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(center)
	_panel = UITheme.accent_panel(UITheme.GOLD)
	center.add_child(_panel)
	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 10)
	_panel.add_child(_menu)
	_menu.add_child(UITheme.title_label("Pausa", 40, UITheme.GOLD))
	_status = Label.new()
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.add_theme_font_size_override("font_size", 16)
	_status.add_theme_color_override("font_color", Color(0.8, 0.85, 1.0))
	_menu.add_child(_status)
	_menu.add_child(UITheme.button("Continuar", close))
	_menu.add_child(UITheme.button("Reiniciar nivel", _restart))
	_menu.add_child(UITheme.button("Opciones", _open_options))
	_menu.add_child(UITheme.button("Menú principal", _to_menu))
	var help := Label.new()
	help.text = "Mover: A/D o flechas · Saltar: ESPACIO/W · Correr: SHIFT · Hablar: E · Silenciar: M"
	help.add_theme_font_size_override("font_size", 13)
	help.add_theme_color_override("font_color", UITheme.TEXT_DIM)
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_menu.add_child(help)
	_root.visible = false


func _process(_delta: float) -> void:
	if Input.is_action_just_pressed("pause"):
		if is_open:
			if _options == null:
				close()
		elif _can_open():
			open()


func _can_open() -> bool:
	if SceneTransition.busy:
		return false
	for box in get_tree().get_nodes_in_group("dialogue"):
		if box.active:
			return false
	return not get_tree().paused


func open() -> void:
	is_open = true
	_status.text = _status_text()
	_root.visible = true
	_panel.visible = true
	UITheme.pop_in(_panel)
	get_tree().paused = true
	(_menu.get_child(2) as Button).grab_focus()


func _status_text() -> String:
	var level := get_parent() as Level
	var lines := PackedStringArray()
	if level != null and level.mission != null:
		lines.append("Objetivo: " + level.mission.current_text())
		lines.append("Puntaje %d   ·   Hormigas culonas %d/%d   ·   Vidas %d" % [GameState.level_score,
			GameState.level_hormigas, level.total_hormigas, GameState.lives])
	return "\n".join(lines)


func close() -> void:
	is_open = false
	_root.visible = false
	get_tree().paused = false


func _restart() -> void:
	close()
	GameState.restart_level()


func _open_options() -> void:
	_panel.visible = false
	_options = OptionsPanel.new()
	_root.add_child(_options)
	_options.closed.connect(func() -> void:
		_options = null
		_panel.visible = true
		(_menu.get_child(4) as Button).grab_focus())


func _to_menu() -> void:
	close()
	SaveSystem.save_game()
	SceneTransition.change_scene("res://scenes/menus/main_menu.tscn")
