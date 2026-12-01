class_name AmbientDirector
extends Node
## Eventos de ambiente con tiempo propio (versión 2.0): relámpagos sobre el
## Viaducto, estrellas fugaces en el Santísimo, murciélagos en el Centro y García
## Rovira, haces de reflectores en Cabecera, el destello azul y rojo del CAI y
## salpicaduras de lluvia sobre el andén. Todo es barato (sprites, tweens y
## partículas de CPU) y funciona igual en escritorio, celular y WebGL 2.

var theme := "calles"
var camera: Camera2D
var background: Node2D
var night: CanvasModulate
var surfaces: PackedVector2Array = PackedVector2Array()  ## puntos del suelo (pies) para salpicaduras
var raining := false

var _rng := RandomNumberGenerator.new()
var _timers: Dictionary = {}
var _beams: Array[Polygon2D] = []
var _time := 0.0
var _base_night := Color.WHITE


func _ready() -> void:
	_rng.seed = hash(theme)
	if night:
		_base_night = night.color
	match theme:
		"viaducto":
			_timers["lightning"] = _rng.randf_range(4.0, 8.0)
		"final":
			_timers["star"] = _rng.randf_range(2.0, 5.0)
		"calles", "barrio":
			_timers["bats"] = _rng.randf_range(3.0, 7.0)
		"comercial":
			_build_searchlights()
		"cai":
			_timers["siren"] = 0.0
	if raining:
		_timers["splash"] = 0.0
	if theme in ["calles", "comercial", "cai"]:
		_add_steam_vents()


func _process(delta: float) -> void:
	_time += delta
	for key: String in _timers.keys():
		_timers[key] -= delta
		if _timers[key] > 0.0:
			continue
		match key:
			"lightning":
				_lightning()
				_timers[key] = _rng.randf_range(6.0, 12.0)
			"star":
				_shooting_star()
				_timers[key] = _rng.randf_range(4.0, 9.0)
			"bats":
				_bats()
				_timers[key] = _rng.randf_range(8.0, 15.0)
			"splash":
				_splashes()
				_timers[key] = 0.06
			"siren":
				_siren_glow()
				_timers[key] = 0.05
	for i in _beams.size():
		var b := _beams[i]
		b.rotation = sin(_time * 0.35 + i * 2.1) * 0.45


# ---------------------------------------------------------------------------
func _lightning() -> void:
	if night == null:
		return
	var tw := create_tween()
	tw.tween_property(night, "color", Color(1.2, 1.2, 1.35), 0.05)
	tw.tween_property(night, "color", _base_night, 0.1)
	tw.tween_property(night, "color", Color(1.05, 1.05, 1.2), 0.04)
	tw.tween_property(night, "color", _base_night, 0.45)
	if background:
		var bt := background.create_tween()
		bt.tween_property(background, "modulate", Color(1.8, 1.8, 2.1), 0.05)
		bt.tween_property(background, "modulate", Color.WHITE, 0.6)


func _shooting_star() -> void:
	if camera == null:
		return
	var star := Line2D.new()
	star.width = 1.0
	star.default_color = Color(1, 0.95, 0.85)
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 0))
	grad.set_color(1, Color(1, 0.95, 0.8, 1))
	star.gradient = grad
	star.points = PackedVector2Array([Vector2(-26, -10), Vector2(0, 0)])
	star.z_index = -90
	star.material = Effects.additive_material()
	var start := camera.get_screen_center_position() + Vector2(_rng.randf_range(-200, 120), _rng.randf_range(-130, -90))
	star.global_position = start
	get_parent().add_child(star)
	var tw := star.create_tween()
	tw.set_parallel(true)
	tw.tween_property(star, "global_position", start + Vector2(140, 52), 0.7)
	tw.tween_property(star, "modulate:a", 0.0, 0.7).set_delay(0.3)
	tw.chain().tween_callback(star.queue_free)


func _bats() -> void:
	if camera == null:
		return
	var frames := SpriteFactory.strip_frames("res://assets/sprites/bat.png", Vector2i(8, 6), 10.0)
	var dir := 1.0 if _rng.randf() < 0.5 else -1.0
	var origin := camera.get_screen_center_position() + Vector2(-260 * dir, _rng.randf_range(-120, -60))
	for i in _rng.randi_range(2, 4):
		var bat := AnimatedSprite2D.new()
		bat.sprite_frames = frames
		bat.play()
		bat.frame = i % 2
		bat.z_index = -20
		bat.flip_h = dir < 0
		bat.global_position = origin + Vector2(-i * 12 * dir, _rng.randf_range(-10, 10))
		get_parent().add_child(bat)
		var tw := bat.create_tween()
		var end := bat.global_position + Vector2(540 * dir, _rng.randf_range(-40, 10))
		tw.tween_property(bat, "global_position", end, _rng.randf_range(4.0, 5.5))
		tw.tween_callback(bat.queue_free)


func _build_searchlights() -> void:
	if background == null:
		return
	var layer := Parallax2D.new()
	layer.name = "Searchlights"
	layer.scroll_scale = Vector2(0.08, 1.0)
	layer.repeat_size = Vector2(480, 0)
	layer.repeat_times = 3
	layer.z_index = 2
	background.add_child(layer)
	for x in [90.0, 330.0]:
		var beam := Polygon2D.new()
		beam.polygon = PackedVector2Array([Vector2(-3, 0), Vector2(3, 0), Vector2(26, -260), Vector2(-26, -260)])
		beam.vertex_colors = PackedColorArray([Color(1, 0.8, 1, 0.22), Color(1, 0.8, 1, 0.22),
			Color(1, 0.8, 1, 0.0), Color(1, 0.8, 1, 0.0)])
		beam.position = Vector2(x, 240)
		beam.material = Effects.additive_material()
		layer.add_child(beam)
		_beams.append(beam)


func _siren_glow() -> void:
	# El CAI tiñe muy suave el ambiente de rojo y azul alternado.
	if night == null:
		return
	var k := (sin(_time * 4.0) + 1.0) * 0.5
	var tint := Color(1.0, 0.92, 0.95).lerp(Color(0.9, 0.95, 1.08), k)
	night.color = _base_night * tint


func _splashes() -> void:
	if surfaces.is_empty() or camera == null:
		return
	var center := camera.get_screen_center_position()
	for _i in 3:
		var p := surfaces[_rng.randi() % surfaces.size()]
		if absf(p.x - center.x) > 260.0 or absf(p.y - center.y) > 160.0:
			continue
		Effects.anim_fx(get_parent(), p + Vector2(_rng.randf_range(-7, 7), -2), "res://assets/sprites/rain_splash.png",
			Vector2i(8, 4), 14.0, Vector2.ONE, Color(0.85, 0.9, 1.0, 0.8), false, 3)


## Vapor que sale de alcantarillas en las calles de la ciudad.
func _add_steam_vents() -> void:
	for i in range(5, surfaces.size(), 23):
		var p := CPUParticles2D.new()
		p.name = "Steam"
		p.texture = load("res://assets/sprites/glow_soft.png")
		p.amount = 5
		p.lifetime = 2.4
		p.preprocess = 2.4
		p.position = surfaces[i]
		p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		p.emission_rect_extents = Vector2(4, 1)
		p.direction = Vector2.UP
		p.spread = 12.0
		p.gravity = Vector2(4, -6)
		p.initial_velocity_min = 8.0
		p.initial_velocity_max = 14.0
		p.scale_amount_min = 0.12
		p.scale_amount_max = 0.25
		p.color = Color(0.85, 0.85, 0.95, 0.22)
		var ramp := Gradient.new()
		ramp.set_color(0, Color(1, 1, 1, 0))
		ramp.add_point(0.3, Color(1, 1, 1, 1))
		ramp.set_color(ramp.get_point_count() - 1, Color(1, 1, 1, 0))
		p.color_ramp = ramp
		var curve := Curve.new()
		curve.add_point(Vector2(0, 0.4))
		curve.add_point(Vector2(1, 1))
		p.scale_amount_curve = curve
		p.z_index = -3
		get_parent().add_child.call_deferred(p)
