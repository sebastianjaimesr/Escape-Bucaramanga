class_name SpriteFactory
extends RefCounted
## Construye SpriteFrames a partir de spritesheets con cuadros separados.

const FRAME := 32
## [nombre, cuadros, fps, bucle] en el mismo orden que las filas del spritesheet.
## [nombre, cuadros, fps, bucle] en el mismo orden que las filas del spritesheet
## (ver tools/art_v2/characters.py). Las hojas antiguas de 7 filas siguen
## funcionando: las animaciones que faltan usan una existente como respaldo.
const CHARACTER_ANIMS := [
	["idle", 6, 6.0, true],
	["walk", 8, 12.0, true],
	["run", 8, 16.0, true],
	["jump", 3, 10.0, false],
	["fall", 2, 8.0, true],
	["hurt", 3, 12.0, false],
	["interact", 4, 8.0, true],
	["land", 3, 18.0, false],
	["death", 6, 9.0, false],
]
const FALLBACK := {"land": "idle", "death": "hurt"}

static var _cache: Dictionary = {}


static func character_frames(sheet_path: String) -> SpriteFrames:
	if _cache.has(sheet_path):
		return _cache[sheet_path]
	var tex: Texture2D = load(sheet_path)
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	var rows := int(tex.get_height() / FRAME)
	var cols := int(tex.get_width() / FRAME)
	for row in CHARACTER_ANIMS.size():
		var def: Array = CHARACTER_ANIMS[row]
		var anim := StringName(def[0])
		frames.add_animation(anim)
		frames.set_animation_speed(anim, def[2])
		frames.set_animation_loop(anim, def[3])
		var src_row := row
		if row >= rows:
			src_row = _row_of(FALLBACK.get(def[0], "idle"))
		for i in mini(int(def[1]), cols):
			var at := AtlasTexture.new()
			at.atlas = tex
			at.region = Rect2(i * FRAME, src_row * FRAME, FRAME, FRAME)
			# Las hojas viejas tienen menos cuadros por fila: se omiten los vacíos.
			if src_row < rows and _is_empty(tex, at.region):
				continue
			frames.add_frame(anim, at)
		if frames.get_frame_count(anim) == 0:
			var at := AtlasTexture.new()
			at.atlas = tex
			at.region = Rect2(0, 0, FRAME, FRAME)
			frames.add_frame(anim, at)
	_cache[sheet_path] = frames
	return frames


## Tira horizontal de cuadros del mismo tamaño (enemigos, objetos animados).
static func strip_frames(sheet_path: String, frame_size: Vector2i, fps: float = 8.0, loop: bool = true) -> SpriteFrames:
	var key := "%s:%s:%s:%s" % [sheet_path, frame_size, fps, loop]
	if _cache.has(key):
		return _cache[key]
	var tex: Texture2D = load(sheet_path)
	var frames := SpriteFrames.new()
	frames.set_animation_speed(&"default", fps)
	frames.set_animation_loop(&"default", loop)
	var count := int(tex.get_width() / frame_size.x)
	for i in count:
		var at := AtlasTexture.new()
		at.atlas = tex
		at.region = Rect2(i * frame_size.x, 0, frame_size.x, frame_size.y)
		frames.add_frame(&"default", at)
	_cache[key] = frames
	return frames


static func atlas(sheet_path: String, region: Rect2) -> AtlasTexture:
	var at := AtlasTexture.new()
	at.atlas = load(sheet_path)
	at.region = region
	return at


static func _row_of(anim: String) -> int:
	for i in CHARACTER_ANIMS.size():
		if CHARACTER_ANIMS[i][0] == anim:
			return i
	return 0


static var _images: Dictionary = {}


## Un cuadro vacío (totalmente transparente) no se agrega a la animación.
static func _is_empty(tex: Texture2D, region: Rect2) -> bool:
	var key := tex.resource_path
	if not _images.has(key):
		_images[key] = tex.get_image()
	var img: Image = _images[key]
	if img == null:
		return false
	if img.is_compressed():
		img.decompress()
	var r := Rect2i(region)
	if r.end.x > img.get_width() or r.end.y > img.get_height():
		return true
	return img.get_region(r).is_invisible()
