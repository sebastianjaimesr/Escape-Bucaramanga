class_name LevelBuilder
extends RefCounted
## Convierte el mapa ASCII de data/levels/*.json en TileMapLayer y entidades.

const TILE := 16
const TILES_TEX := "res://assets/tilesets/tiles.png"
const THEMES := ["calles", "comercial", "cai", "parque", "barrio", "viaducto", "final"]
const SOLID := "#B"

const SCENES := {
	"o": "res://scenes/obstacles/collectible.tscn",
	"a": "res://scenes/obstacles/collectible.tscn",
	"p": "res://scenes/obstacles/collectible.tscn",
	"h": "res://scenes/obstacles/collectible.tscn",
	"^": "res://scenes/obstacles/hazard.tscn",
	"n": "res://scenes/obstacles/hazard.tscn",
	"C": "res://scenes/obstacles/checkpoint.tscn",
	"X": "res://scenes/obstacles/level_exit.tscn",
	"M": "res://scenes/obstacles/moving_platform.tscn",
	"V": "res://scenes/obstacles/moving_platform.tscn",
	"|": "res://scenes/obstacles/barrier.tscn",
	"c": "res://scenes/obstacles/parked_car.tscn",
	"!": "res://scenes/obstacles/hint_sign.tscn",
	"d": "res://scenes/enemies/drone.tscn",
	"g": "res://scenes/enemies/police.tscn",
	"F": "res://scenes/friends/friend.tscn",
}

const SHOPS := ["oxxo", "d1", "cc", "granizado"]

const PROPS := {
	"L": "res://assets/sprites/lamp.png",
	"S": "res://assets/sprites/sign_stop.png",
	"b": "res://assets/sprites/bench.png",
	"K": "res://assets/sprites/cai.png",
	"k": "res://assets/sprites/patrol_car.png",
	"t": "res://assets/sprites/trash.png",
	"f": "res://assets/sprites/flowerpot.png",
}

var data: Dictionary
var rows: PackedStringArray
var width := 0
var height := 0
var theme_row := 0


func _init(level_data: Dictionary) -> void:
	data = level_data
	var map_rows: Array = data.get("map", [])
	rows = PackedStringArray(map_rows)
	height = rows.size()
	width = rows[0].length() if height > 0 else 0
	theme_row = maxi(0, THEMES.find(data.get("theme", "calles")))


func cell(x: int, y: int) -> String:
	if y < 0 or y >= height or x < 0 or x >= width:
		return "."
	return rows[y][x]


func is_solid(x: int, y: int) -> bool:
	return SOLID.contains(cell(x, y))


func pixel_size() -> Vector2:
	return Vector2(width * TILE, height * TILE)


static func bottom_center(x: int, y: int) -> Vector2:
	return Vector2(x * TILE + TILE * 0.5, (y + 1) * TILE)


static func center(x: int, y: int) -> Vector2:
	return Vector2(x * TILE + TILE * 0.5, y * TILE + TILE * 0.5)


# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
static func make_tileset() -> TileSet:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)
	ts.set_physics_layer_collision_mask(0, 0)
	var src := TileSetAtlasSource.new()
	src.texture = load(TILES_TEX)
	src.texture_region_size = Vector2i(TILE, TILE)
	ts.add_source(src, 0)
	var h := TILE * 0.5
	var full := PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)])
	var thin := PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, -h + 5), Vector2(-h, -h + 5)])
	for row in THEMES.size():
		for col in 8:
			var coords := Vector2i(col, row)
			src.create_tile(coords)
			var td := src.get_tile_data(coords, 0)
			td.add_collision_polygon(0)
			if col == 2:
				td.set_collision_polygon_points(0, 0, thin)
				td.set_collision_polygon_one_way(0, 0, true)
			else:
				td.set_collision_polygon_points(0, 0, full)
	return ts


func build_tiles() -> TileMapLayer:
	var layer := TileMapLayer.new()
	layer.name = "Tiles"
	layer.tile_set = make_tileset()
	for y in height:
		for x in width:
			var ch := cell(x, y)
			var coords := Vector2i(-1, -1)
			if ch == "#":
				coords = Vector2i(_fill_column(x, y), theme_row)
			elif ch == "B":
				coords = Vector2i(3, theme_row)
			elif ch == "=":
				coords = Vector2i(2, theme_row)
			if coords.x >= 0:
				layer.set_cell(Vector2i(x, y), 0, coords)
	return layer


## Elige el tile de suelo: superficie, relleno con variaciones (grietas, ventanas,
## enredaderas, murales) o relleno profundo más oscuro.
func _fill_column(x: int, y: int) -> int:
	if not is_solid(x, y - 1):
		return 0
	var depth := 1
	while depth < 4 and is_solid(x, y - depth - 1):
		depth += 1
	if depth >= 3:
		return 7
	var h := absi((x * 73856093) ^ (y * 19349663)) % 13
	# El barrio usa ladrillo liso, sin ventanas, enredaderas ni murales.
	var chance := 0 if data.get("theme", "") == "barrio" else 2
	if h < chance:
		return 4 + h % 3
	return 1


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------
## Recorre el mapa y crea las entidades. Devuelve información útil para el nivel.
func spawn_entities(world: Node2D, props_root: Node2D, entities_root: Node2D) -> Dictionary:
	var info := {"player_start": Vector2(64, 200), "exit": null, "friend": null, "hints": [],
		"total_granizados": 0, "total_pistas": 0, "total_hormigas": 0}
	var hints: Array = data.get("hints", [])
	var hint_index := 0
	var packed_cache := {}
	for x in width:
		for y in height:
			var ch := cell(x, y)
			if ch == "." or ch == "#" or ch == "=" or ch == "B":
				continue
			if ch == "P":
				info["player_start"] = bottom_center(x, y)
				continue
			if PROPS.has(ch) or ch == "T" or ch == "w":
				_spawn_prop(ch, x, y, props_root)
				if ch == "w" and shop_at(x) == "granizado":
					# Cada tienda de granizado regala una vida extra.
					var life = load(SCENES["o"]).instantiate()
					life.kind = "life"
					life.position = bottom_center(x, y) + Vector2(0, -12)
					entities_root.add_child(life)
				continue
			if not SCENES.has(ch):
				push_warning("Símbolo desconocido '%s' en (%d, %d)" % [ch, x, y])
				continue
			var path: String = SCENES[ch]
			if not packed_cache.has(path):
				packed_cache[path] = load(path)
			var node = packed_cache[path].instantiate()  # sin tipo: cada escena expone propiedades propias
			match ch:
				"o", "p", "h", "a":
					node.kind = {"o": "granizado", "p": "pista", "h": "heart", "a": "hormiga"}[ch]
					node.position = center(x, y)
					if ch == "o":
						info["total_granizados"] += 1
					elif ch == "a":
						info["total_hormigas"] += 1
					elif ch == "p":
						info["total_pistas"] += 1
				"^", "n":
					node.kind = "glass" if ch == "^" else "cone"
					node.position = bottom_center(x, y)
				"M", "V":
					node.vertical = ch == "V"
					node.position = center(x, y)
					node.phase = float(x) * 0.37
				"|":
					node.position = bottom_center(x, y)
					node.phase = float(x) * 0.21
				"c":
					node.variant = x % 4
					node.position = bottom_center(x, y)
				"!":
					node.text = hints[hint_index] if hint_index < hints.size() else ""
					hint_index += 1
					node.position = bottom_center(x, y)
				"d":
					node.position = center(x, y)
				"g":
					node.position = bottom_center(x, y)
					node.patrol_bounds = _ground_bounds(x, y)
				"F":
					var fdata: Dictionary = data.get("friend", {}) if data.get("friend") is Dictionary else {}
					node.friend_id = fdata.get("id", "gorra")
					node.dialogue_id = fdata.get("dialogue", "")
					node.position = bottom_center(x, y)
					info["friend"] = node
				"X":
					node.position = bottom_center(x, y)
					info["exit"] = node
				_:
					node.position = bottom_center(x, y)
			entities_root.add_child(node)
	return info


## Tienda que corresponde a la columna x (OXXO, D1, centro comercial o granizado).
static func shop_at(x: int) -> String:
	return SHOPS[(x * 7) % SHOPS.size()]


func _ground_bounds(x: int, y: int) -> Vector2:
	var left := x
	var right := x
	while left > x - 7 and is_solid(left - 1, y + 1) and not is_solid(left - 1, y):
		left -= 1
	while right < x + 7 and is_solid(right + 1, y + 1) and not is_solid(right + 1, y):
		right += 1
	return Vector2(left * TILE + 6, (right + 1) * TILE - 6)


func _spawn_prop(ch: String, x: int, y: int, root: Node2D) -> void:
	var tex_path := ""
	if ch == "T":
		tex_path = "res://assets/sprites/tree.png"
	elif ch == "w":
		tex_path = "res://assets/sprites/shop_%s.png" % shop_at(x)
	else:
		tex_path = PROPS[ch]
	var spr := Sprite2D.new()
	spr.texture = load(tex_path)
	spr.centered = false
	var size := spr.texture.get_size()
	var base := bottom_center(x, y)
	spr.position = Vector2(round(base.x - size.x * 0.5), base.y - size.y)
	spr.z_index = -5 if ch in ["K", "w", "T"] else -3
	root.add_child(spr)
	if ch == "L":
		var light := PointLight2D.new()
		light.texture = load("res://assets/sprites/light.png")
		light.color = Color(1.0, 0.85, 0.55)
		light.energy = 1.1
		light.texture_scale = 1.6
		light.position = Vector2(18, 10)
		spr.add_child(light)
		# Haz de luz visible bajo la farola, polillas y algunas que titilan.
		var shaft := Sprite2D.new()
		shaft.texture = load("res://assets/sprites/light_cone.png")
		shaft.centered = false
		shaft.scale = Vector2(0.55, 0.5)
		shaft.position = Vector2(18 - 48 * 0.55, 8)
		shaft.modulate = Color(1.0, 0.85, 0.55, 0.16)
		shaft.material = Effects.additive_material()
		spr.add_child(shaft)
		var moths := CPUParticles2D.new()
		moths.texture = load("res://assets/sprites/particle.png")
		moths.amount = 3
		moths.lifetime = 1.6
		moths.preprocess = 1.6
		moths.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
		moths.emission_sphere_radius = 6.0
		moths.position = Vector2(18, 12)
		moths.gravity = Vector2.ZERO
		moths.initial_velocity_min = 6.0
		moths.initial_velocity_max = 14.0
		moths.spread = 180.0
		moths.orbit_velocity_min = 0.4
		moths.orbit_velocity_max = 0.8
		moths.scale_amount_min = 0.2
		moths.scale_amount_max = 0.3
		moths.color = Color(1.0, 0.95, 0.8)
		spr.add_child(moths)
		if (x * 31 + y * 7) % 5 == 0:
			var tw := light.create_tween().set_loops()
			tw.tween_interval(2.5 + (x % 4) * 0.7)
			tw.tween_property(light, "energy", 0.25, 0.05)
			tw.tween_property(light, "energy", 1.1, 0.05)
			tw.tween_property(light, "energy", 0.4, 0.06)
			tw.tween_property(light, "energy", 1.1, 0.08)
	elif ch == "k":
		var flasher := PatrolLights.new()
		flasher.position = Vector2(size.x * 0.5, 4)
		spr.add_child(flasher)
	elif ch == "w":
		var glow := PointLight2D.new()
		glow.texture = load("res://assets/sprites/light.png")
		glow.color = Color(1.0, 0.5, 0.8) if x % 2 == 0 else Color(0.5, 0.9, 1.0)
		glow.energy = 0.6
		glow.texture_scale = 1.2
		glow.position = Vector2(size.x * 0.5, size.y * 0.6)
		spr.add_child(glow)
		# Letrero de neón que respira y a veces parpadea.
		var tw := glow.create_tween().set_loops()
		tw.tween_property(glow, "energy", 0.85, 1.4).set_trans(Tween.TRANS_SINE)
		tw.tween_property(glow, "energy", 0.5, 1.4).set_trans(Tween.TRANS_SINE)
		if x % 3 == 0:
			tw.tween_property(glow, "energy", 0.1, 0.04)
			tw.tween_property(glow, "energy", 0.7, 0.04)


## Puntos del suelo expuesto (borde superior de cada tile con aire encima):
## charcos, salpicaduras de lluvia y vapor de alcantarillas.
func surface_points() -> PackedVector2Array:
	var pts := PackedVector2Array()
	for x in width:
		for y in range(1, height):
			if cell(x, y) == "#" and not is_solid(x, y - 1) and cell(x, y - 1) == ".":
				pts.append(Vector2(x * TILE + TILE * 0.5, y * TILE))
	return pts
