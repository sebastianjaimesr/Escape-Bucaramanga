class_name Effects
extends RefCounted
## Efectos visuales reutilizables (partículas de un solo disparo, textos flotantes).

const PARTICLE_TEX := "res://assets/sprites/particle.png"


static func burst(parent: Node, pos: Vector2, color: Color, amount: int = 12, speed: float = 90.0,
		lifetime: float = 0.5, gravity: float = 200.0) -> void:
	if parent == null or not parent.is_inside_tree():
		return
	var p := CPUParticles2D.new()
	p.texture = load(PARTICLE_TEX)
	p.one_shot = true
	p.emitting = false
	p.amount = amount
	p.lifetime = lifetime
	p.explosiveness = 1.0
	p.direction = Vector2.UP
	p.spread = 180.0
	p.initial_velocity_min = speed * 0.5
	p.initial_velocity_max = speed
	p.gravity = Vector2(0, gravity)
	p.scale_amount_min = 0.25
	p.scale_amount_max = 0.6
	p.color = color
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1, 1, 1, 1))
	ramp.set_color(1, Color(1, 1, 1, 0))
	p.color_ramp = ramp
	p.position = pos
	p.z_index = 20
	parent.add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)


## Congela el juego un instante para dar peso a un impacto ("hit stop").
static func hit_stop(tree: SceneTree, duration: float = 0.05) -> void:
	if tree == null or Engine.time_scale < 1.0:
		return
	Engine.time_scale = 0.05
	await tree.create_timer(duration, true, false, true).timeout
	Engine.time_scale = 1.0


static func dust(parent: Node, pos: Vector2) -> void:
	anim_fx(parent, pos + Vector2(0, -6), "res://assets/sprites/fx_dust.png", Vector2i(16, 16), 18.0,
		Vector2(0.7, 0.7), Color(0.9, 0.88, 0.95, 0.85))


## Hoja animada de un solo uso (polvo, destellos, ondas). Se libera sola.
static func anim_fx(parent: Node, pos: Vector2, sheet: String, frame: Vector2i, fps: float,
		fx_scale: Vector2 = Vector2.ONE, color: Color = Color.WHITE, flip: bool = false, z: int = 20,
		additive: bool = false) -> AnimatedSprite2D:
	if parent == null or not parent.is_inside_tree() or not ResourceLoader.exists(sheet):
		return null
	var spr := AnimatedSprite2D.new()
	spr.sprite_frames = SpriteFactory.strip_frames(sheet, frame, fps, false)
	spr.position = pos
	spr.scale = fx_scale
	spr.modulate = color
	spr.flip_h = flip
	spr.z_index = z
	if additive:
		spr.material = additive_material()
	parent.add_child(spr)
	spr.play()
	spr.animation_finished.connect(spr.queue_free)
	return spr


static var _additive: CanvasItemMaterial


## Mezcla aditiva: brillos, neón y reflejos que suman luz (compatible con WebGL 2).
static func additive_material() -> CanvasItemMaterial:
	if _additive == null:
		_additive = CanvasItemMaterial.new()
		_additive.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return _additive


## Nubecitas de polvo a los lados al despegar.
static func jump_puff(parent: Node, pos: Vector2) -> void:
	for side: int in [-1, 1]:
		var s := anim_fx(parent, pos + Vector2(5 * side, -5), "res://assets/sprites/fx_dust.png", Vector2i(16, 16),
			20.0, Vector2(0.6, 0.5), Color(0.92, 0.9, 0.98, 0.8), side < 0)
		if s:
			s.create_tween().tween_property(s, "position:x", s.position.x + 7 * side, 0.3)
	burst(parent, pos, Color(0.85, 0.82, 0.9, 0.7), 4, 35.0, 0.3, 40.0)


## Polvo al aterrizar: más grande cuanto más fuerte fue la caída (0..1).
static func land_dust(parent: Node, pos: Vector2, strength: float) -> void:
	var k := clampf(strength, 0.2, 1.0)
	for side: int in [-1, 1]:
		var s := anim_fx(parent, pos + Vector2(4 * side, -5), "res://assets/sprites/fx_dust.png", Vector2i(16, 16),
			16.0, Vector2(0.6 + 0.5 * k, 0.5 + 0.4 * k), Color(0.92, 0.9, 0.98, 0.9), side < 0)
		if s:
			s.create_tween().tween_property(s, "position:x", s.position.x + (6 + 12 * k) * side, 0.35) \
				.set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	if k > 0.6:
		anim_fx(parent, pos + Vector2(0, -2), "res://assets/sprites/fx_ring.png", Vector2i(32, 32), 24.0,
			Vector2(1.2, 0.35), Color(1, 1, 1, 0.5))


## Recompensa al recoger: destello, onda de color y chispas.
static func pickup(parent: Node, pos: Vector2, color: Color, big: bool = false) -> void:
	anim_fx(parent, pos, "res://assets/sprites/fx_sparkle.png", Vector2i(16, 16), 22.0,
		Vector2.ONE * (1.6 if big else 1.1), Color(1, 1, 1), false, 21, true)
	anim_fx(parent, pos, "res://assets/sprites/fx_ring.png", Vector2i(32, 32), 22.0,
		Vector2.ONE * (1.3 if big else 0.8), color, false, 20, true)
	burst(parent, pos, color, 14 if big else 8, 110.0 if big else 70.0, 0.45, 160.0)


## Onda de impacto (pisotón, punto de control).
static func impact(parent: Node, pos: Vector2, color: Color = Color.WHITE, size: float = 1.0) -> void:
	anim_fx(parent, pos, "res://assets/sprites/fx_ring.png", Vector2i(32, 32), 20.0,
		Vector2(size, size * 0.6), color, false, 20, true)


static func floating_text(parent: Node, pos: Vector2, text: String, color: Color = Color.WHITE) -> void:
	if parent == null or not parent.is_inside_tree():
		return
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 8)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 3)
	l.add_theme_color_override("font_outline_color", Color(0.06, 0.03, 0.12))
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.5))
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.position = pos - Vector2(12, 12)
	l.z_index = 30
	l.scale = Vector2(0.4, 0.4)
	parent.add_child(l)
	l.pivot_offset = l.get_combined_minimum_size() * 0.5
	# Aparece con un pequeño rebote, sube y se desvanece.
	var tw := l.create_tween()
	tw.tween_property(l, "scale", Vector2(1.15, 1.15), 0.1).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "scale", Vector2.ONE, 0.08)
	tw.set_parallel(true)
	tw.tween_property(l, "position:y", l.position.y - 18.0, 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(l, "modulate:a", 0.0, 0.45).set_delay(0.35)
	tw.chain().tween_callback(l.queue_free)
