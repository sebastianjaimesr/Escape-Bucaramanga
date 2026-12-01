class_name Player
extends CharacterBody2D
## Protagonista. La física vive aquí; el comportamiento por estado vive en
## scripts/player/states/ y lo coordina PlayerStateMachine.

signal died(reason: String)
signal landed

const WALK_SPEED := 112.0
const RUN_SPEED := 176.0
const GROUND_ACCEL := 950.0
const AIR_ACCEL := 700.0
const FRICTION := 1200.0
const JUMP_VELOCITY := -338.0
const GRAVITY := 900.0
const FALL_GRAVITY_MULT := 1.3
const MAX_FALL_SPEED := 520.0
const JUMP_CUT := 0.45
const COYOTE_TIME := 0.1
const JUMP_BUFFER_TIME := 0.12
const INVULNERABLE_TIME := 1.4
const STOMP_BOUNCE := -260.0
## Ayudas de sensación de control
const APEX_THRESHOLD := 40.0   ## |velocidad.y| bajo la que se considera la cima del salto
const APEX_GRAVITY_MULT := 0.6 ## gravedad reducida en la cima si se mantiene saltar
const CORNER_CORRECTION := 4   ## px que se corre el jugador para no chocar con una esquina del techo

@export var sheet_path := "res://assets/characters/protagonist.png"

var facing := 1
var coyote_timer := 0.0
var jump_buffer := 0.0
var invulnerable_timer := 0.0
var input_enabled := true
var is_dead := false
var interact_target: Node = null
var fall_limit_y := 10000.0
var knockback_dir := 0.0

var sprite: AnimatedSprite2D
var state_machine: PlayerStateMachine
var _was_on_floor := true
var _interact_bubble: Label
var _squash_tween: Tween
var _flash_tween: Tween
var _landing := false
var _shadow: Sprite2D
var _hero_light: PointLight2D
var _trail_timer := 0.0


func _ready() -> void:
	add_to_group("player")
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 6.0
	floor_constant_speed = true
	z_index = 5
	var shape := CollisionShape2D.new()
	var capsule := CapsuleShape2D.new()
	capsule.radius = 5.0
	capsule.height = 26.0
	shape.shape = capsule
	shape.position = Vector2(0, -13)
	add_child(shape)
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = SpriteFactory.character_frames(sheet_path)
	# El origen del sprite queda en los pies para que el estiramiento se apoye en el suelo.
	sprite.offset = Vector2(0, -16)
	add_child(sprite)
	sprite.play(&"idle")
	sprite.animation_finished.connect(_on_animation_finished)
	_build_visual_helpers()
	_interact_bubble = Label.new()
	_interact_bubble.text = "!" if DisplayServer.is_touchscreen_available() else "E"
	_interact_bubble.add_theme_font_size_override("font_size", 8)
	_interact_bubble.add_theme_constant_override("outline_size", 3)
	_interact_bubble.add_theme_color_override("font_outline_color", Color.BLACK)
	_interact_bubble.position = Vector2(-3, -44)
	_interact_bubble.visible = false
	add_child(_interact_bubble)
	state_machine = PlayerStateMachine.new()
	state_machine.name = "StateMachine"
	add_child(state_machine)
	state_machine.setup(self)


func _physics_process(delta: float) -> void:
	if invulnerable_timer > 0.0:
		invulnerable_timer -= delta
		sprite.visible = int(invulnerable_timer * 14.0) % 2 == 0 or invulnerable_timer <= 0.0
	if input_enabled and Input.is_action_just_pressed("jump"):
		jump_buffer = JUMP_BUFFER_TIME
	else:
		jump_buffer = maxf(0.0, jump_buffer - delta)
	if is_on_floor():
		coyote_timer = COYOTE_TIME
	else:
		coyote_timer = maxf(0.0, coyote_timer - delta)
	if input_enabled and not is_dead and interact_target != null and is_on_floor() \
			and Input.is_action_just_pressed("interact"):
		state_machine.change_state(&"Interact")
	state_machine.physics_update(delta)
	_correct_ceiling_corner(delta)
	var fall_speed := velocity.y
	move_and_slide()
	var on_floor := is_on_floor()
	if on_floor and not _was_on_floor and not is_dead:
		AudioManager.play_sfx("land", 0.1)
		# Aterrizaje: se aplasta más cuanto más fuerte cae.
		var k := clampf(fall_speed / MAX_FALL_SPEED, 0.2, 1.0)
		Effects.land_dust(get_parent(), global_position, k)
		squash(Vector2(1.0 + 0.3 * k, 1.0 - 0.25 * k))
		# Animación de aterrizaje (solo visual: no frena ni cambia la física).
		if absf(velocity.x) < 40.0 and k > 0.35:
			_landing = true
			sprite.play(&"land")
		landed.emit()
	_was_on_floor = on_floor
	_interact_bubble.visible = interact_target != null and not is_dead and input_enabled
	if not is_dead and global_position.y > fall_limit_y:
		die("Caíste al vacío")
	_update_visuals(delta)


# ---------------------------------------------------------------------------
# Presentación: sombra de contacto, luz del personaje, estelas y destellos
# ---------------------------------------------------------------------------
func _build_visual_helpers() -> void:
	_shadow = Sprite2D.new()
	_shadow.name = "Shadow"
	_shadow.texture = load("res://assets/sprites/shadow.png")
	_shadow.top_level = true
	_shadow.z_index = 4
	add_child(_shadow)
	# Luz suave que acompaña al protagonista: siempre se lee sobre fondos oscuros.
	_hero_light = PointLight2D.new()
	_hero_light.name = "HeroLight"
	_hero_light.texture = load("res://assets/sprites/light.png")
	_hero_light.color = Color(1.0, 0.92, 0.82)
	_hero_light.energy = 0.45
	_hero_light.texture_scale = 0.55
	_hero_light.position = Vector2(0, -14)
	add_child(_hero_light)


func _update_visuals(delta: float) -> void:
	# La sombra se proyecta sobre el suelo y se achica con la altura.
	if _shadow and is_inside_tree():
		var space := get_world_2d().direct_space_state
		var q := PhysicsRayQueryParameters2D.create(global_position + Vector2(0, -2), global_position + Vector2(0, 90), 1)
		var hit := space.intersect_ray(q)
		if hit.is_empty() or is_dead:
			_shadow.visible = false
		else:
			_shadow.visible = true
			var h := clampf((hit["position"].y - global_position.y) / 90.0, 0.0, 1.0)
			_shadow.global_position = Vector2(global_position.x, hit["position"].y - 1.0).round()
			_shadow.scale = Vector2.ONE * (0.75 - 0.4 * h)
			_shadow.modulate.a = 1.0 - 0.7 * h
	# Estela tenue al correr a toda velocidad.
	if absf(velocity.x) > RUN_SPEED * 0.92 and not is_dead:
		_trail_timer -= delta
		if _trail_timer <= 0.0:
			_trail_timer = 0.07
			_spawn_afterimage()
	else:
		_trail_timer = 0.0


func _spawn_afterimage() -> void:
	if sprite.sprite_frames == null or get_parent() == null:
		return
	var ghost := Sprite2D.new()
	ghost.texture = sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
	ghost.flip_h = sprite.flip_h
	ghost.global_position = sprite.global_position + sprite.offset
	ghost.modulate = Color(1.0, 0.45, 0.55, 0.35)
	ghost.z_index = 4
	ghost.material = Effects.additive_material()
	get_parent().add_child(ghost)
	var tw := ghost.create_tween()
	tw.tween_property(ghost, "modulate:a", 0.0, 0.22)
	tw.tween_callback(ghost.queue_free)


func _on_animation_finished() -> void:
	if sprite.animation == &"land":
		_landing = false
		if state_machine and state_machine.current_name == &"Idle":
			sprite.play(&"idle")


## Destello blanco del sprite al recibir daño.
func flash_white() -> void:
	if _flash_tween:
		_flash_tween.kill()
	sprite.modulate = Color(3.0, 3.0, 3.0)
	_flash_tween = create_tween()
	_flash_tween.tween_property(sprite, "modulate", Color.WHITE, 0.18)


# ---------------------------------------------------------------------------
# Ayudas de movimiento usadas por los estados
# ---------------------------------------------------------------------------
func move_axis() -> float:
	if not input_enabled:
		return 0.0
	return Input.get_axis("move_left", "move_right")


func wants_run() -> bool:
	return input_enabled and Input.is_action_pressed("run")


func apply_gravity(delta: float) -> void:
	var g := GRAVITY
	if velocity.y > 0.0:
		g *= FALL_GRAVITY_MULT
	# Cima del salto más suave: da tiempo de ajustar la caída si se mantiene el botón.
	if absf(velocity.y) < APEX_THRESHOLD and input_enabled and Input.is_action_pressed("jump") \
			and not is_on_floor():
		g *= APEX_GRAVITY_MULT
	velocity.y = minf(velocity.y + g * delta, MAX_FALL_SPEED)


func apply_horizontal(delta: float, allow_run: bool = true) -> void:
	var axis := move_axis()
	var max_speed := RUN_SPEED if (allow_run and wants_run()) else WALK_SPEED
	var accel := GROUND_ACCEL if is_on_floor() else AIR_ACCEL
	if absf(axis) > 0.05:
		velocity.x = move_toward(velocity.x, axis * max_speed, accel * delta)
		facing = 1 if axis > 0.0 else -1
	else:
		var fr := FRICTION if is_on_floor() else AIR_ACCEL * 0.5
		velocity.x = move_toward(velocity.x, 0.0, fr * delta)
	sprite.flip_h = facing < 0


## Si al subir la cabeza apenas roza la esquina de un techo, desliza al jugador
## unos píxeles en vez de cortar el salto (técnica habitual en plataformas).
func _correct_ceiling_corner(delta: float) -> void:
	if velocity.y >= 0.0 or is_dead:
		return
	var motion := Vector2(0, velocity.y * delta)
	if not test_move(global_transform, motion):
		return
	for i in range(1, CORNER_CORRECTION + 1):
		for dir: int in [1, -1]:
			var shifted := global_transform.translated(Vector2(i * dir, 0))
			if not test_move(shifted, motion):
				global_position.x += i * dir
				return


## Estira o aplasta el sprite y lo devuelve a su forma con un rebote suave.
func squash(amount: Vector2, duration: float = 0.16) -> void:
	if _squash_tween:
		_squash_tween.kill()
	sprite.scale = amount
	_squash_tween = create_tween()
	_squash_tween.tween_property(sprite, "scale", Vector2.ONE, duration) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func can_jump() -> bool:
	return jump_buffer > 0.0 and coyote_timer > 0.0


func consume_jump() -> void:
	jump_buffer = 0.0
	coyote_timer = 0.0


func play_anim(anim: StringName) -> void:
	# Deja terminar la animación de aterrizaje si el jugador se queda quieto.
	if _landing and anim == &"idle" and sprite.animation == &"land" and sprite.is_playing():
		return
	_landing = false
	if sprite.animation != anim:
		sprite.play(anim)


# ---------------------------------------------------------------------------
# Daño, muerte y rebotes
# ---------------------------------------------------------------------------
func is_invulnerable() -> bool:
	return invulnerable_timer > 0.0 or is_dead


func take_damage(amount: int, from_position: Vector2) -> void:
	if is_invulnerable() or not input_enabled:
		return
	var remaining := GameState.damage(amount)
	AudioManager.play_sfx("hurt")
	SceneTransition.flash()
	flash_white()
	var cam := get_viewport().get_camera_2d()
	if cam is CameraController:
		(cam as CameraController).shake(4.0, 0.3)
	Effects.burst(get_parent(), global_position + Vector2(0, -14), Color(1, 0.3, 0.35), 10, 80.0)
	if remaining <= 0:
		die("Sin energía")
		return
	invulnerable_timer = INVULNERABLE_TIME
	knockback_dir = signf(global_position.x - from_position.x)
	if knockback_dir == 0.0:
		knockback_dir = -float(facing)
	state_machine.change_state(&"Hurt")


func bounce(strength: float = STOMP_BOUNCE) -> void:
	velocity.y = strength
	state_machine.change_state(&"Jump", {"bounce": true})


func die(reason: String = "") -> void:
	if is_dead:
		return
	is_dead = true
	invulnerable_timer = 0.0
	sprite.visible = true
	state_machine.change_state(&"Dead", {"reason": reason})


func respawn(pos: Vector2) -> void:
	global_position = pos
	velocity = Vector2.ZERO
	is_dead = false
	input_enabled = true
	set_collision_mask_value(1, true)
	invulnerable_timer = INVULNERABLE_TIME
	interact_target = null
	state_machine.change_state(&"Idle")


func set_interact_target(node: Node) -> void:
	interact_target = node


func clear_interact_target(node: Node) -> void:
	if interact_target == node:
		interact_target = null
