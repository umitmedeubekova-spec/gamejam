extends Node3D
## Atmosphere - the quiet layer over the ride.
##
## Nothing here touches the game loop: no collisions, no camera, no seat logic.
## The node only dresses the shot and can be switched off piece by piece while
## playing, which is what the digit keys do:
##
##   1 grade      3 grain      4 lamps (warm pools, flicker, drifting shadows)
##   5 dust   6 micro motion   7 ambience   8 music   9 sfx   0 everything
##
## Every intensity is a constant at the top of this file; the HUD line that
## appears for a moment after a key press shows which parts are on.

# --- dials ---------------------------------------------------------------

const TRAIN_LIGHTING := preload("res://train_lighting.gd")

## Keep the same restrained grade in the carriage and on the platform.
const GRADE_BRIGHTNESS := 0.99
const GRADE_CONTRAST := 1.04
const GRADE_SATURATION := 0.96
const GRADE_EXPOSURE := 0.97

## Film grain, multiplicative, snapped to screen-pixel cells.
const GRAIN_STRENGTH := 0.022
const GRAIN_CELL := 2.0
const GRAIN_STEPS := 12.0

## Warm ceiling pools. The authored lamp bar of each car gives the positions,
## one every LAMP_SPACING metres. The floor sheen is static, but only
## LAMP_LIGHTS real omni lights exist: they snap to the nearest positions with a
## distance weight. A fixed array of twenty-two lights cost a fifth of the frame
## on this GPU, three weighted ones cost a fraction of a frame.
const LAMP_COLOR := Color(1.0, 0.94, 0.86)
const LAMP_ENERGY := 0.55
const LAMP_RANGE := 3.2
const LAMP_SPACING := 3.15
const LAMP_DROP := 0.2
const LAMP_LIGHTS := 3
const LAMP_ACTIVE_RANGE := 9.0
const LAMP_UPDATE := 0.15
## Additive sheen on the floor under each lamp, so the aisle reads as polished.
const POOL_ALPHA := 0.045
const POOL_SIZE := Vector2(2.6, 2.2)
## A lamp dips for a fraction of a second now and then.
const FLICKER_DEPTH := 0.27
const FLICKER_WAIT_MIN := 4.0
const FLICKER_WAIT_MAX := 12.0
## The sun sways this many degrees, which walks the real shadows across the
## floor by a couple of centimetres over the ride.
const SHADOW_DRIFT_DEG := 1.1
const SHADOW_DRIFT_SPEED := 0.22

## Dust motes hanging in the light between the benches.
const DUST_AMOUNT := 64
const DUST_ALPHA := 0.33
const DUST_SIZE := 0.022
const DUST_BOX := Vector3(1.5, 1.0, 6.5)

## Levels on the three mood buses. The generated streams are already quiet, so
## these stay close to zero and the mix is dialled by the bus.
const BUS_AMBIENCE := "Mood_Ambience"
const BUS_MUSIC := "Mood_Music"
const BUS_SFX := "Mood_Sfx"
const AMBIENCE_DB := -4.0
const MUSIC_DB := -3.0
const AMBIENCE_BUS_DB := -14.0
const MUSIC_BUS_DB := -20.0
const SFX_BUS_DB := -8.0

## How long the mood readout stays on screen after a toggle, in seconds.
const READOUT_TIME := 2.6

const TOGGLE_KEYS := {
	KEY_1: "grade",
	KEY_3: "grain",
	KEY_4: "lamps",
	KEY_5: "dust",
	KEY_6: "micro",
	KEY_7: "ambience",
	KEY_8: "music",
	KEY_9: "sfx",
	KEY_0: "all",
}

## Readout labels, short enough for one HUD line.
const TOGGLE_LABELS := {
	"grade": "grade",
	"grain": "grain",
	"lamps": "lamps",
	"dust": "dust",
	"micro": "motion",
	"ambience": "ambience",
	"music": "music",
	"sfx": "sfx",
}

var _main: Node3D
var _train: TRAIN_LIGHTING
var _student: Node3D
var _env: Environment
var _sun: DirectionalLight3D
var _sun_rest := Vector3.ZERO
var _hud: CanvasLayer

var _post_layer: CanvasLayer
var _grain: ColorRect

## Where the model's lamps are, and the static sheen under each of them.
var _lamp_spots: Array[Vector3] = []
var _pools: Array[MeshInstance3D] = []
## The few real lights, weighted by distance to the student.
var _lamps: Array[OmniLight3D] = []
var _lamp_weights: Array[float] = []
## Which lamp spot each real light currently covers, -1 while it is parked.
var _lamp_spot_index: Array[int] = []
var _nearest_spot := -1
var _flicker_wait := 6.0
var _lamp_update_left := 0.0
var _flicker_left := 0.0
var _flicker_age := 0.0
var _flicker_scale := 1.0
var _flicker_spot := -1

var _dust: CPUParticles3D

var _last_stress_gain := 0.0
var _ambience: AudioStreamPlayer
var _music: AudioStreamPlayer
var _bed_fade: Tween

var _readout: Label
var _readout_left := 0.0
var _clock := 0.0

var _on := {
	"grade": true,
	"grain": true,
	"lamps": true,
	"dust": true,
	"micro": true,
	"ambience": true,
	"music": true,
	"sfx": true,
}


func _ready() -> void:
	_main = get_parent() as Node3D
	if _main == null:
		push_warning("Atmosphere expects to sit under the game root")
		return
	_train = _main.get_node_or_null("Train") as TRAIN_LIGHTING
	_student = _main.get_node_or_null("Student")
	_hud = _main.get_node_or_null("HUD") as CanvasLayer
	var world := _main.get_node_or_null("WorldEnvironment") as WorldEnvironment
	_env = world.environment if world else null
	_sun = _main.get_node_or_null("Sun") as DirectionalLight3D
	if _sun:
		_sun_rest = _sun.rotation_degrees

	_setup_buses()
	_build_post()
	_build_lamps()
	_build_dust()
	_build_audio()
	_build_readout()
	_apply_grade()
	_apply_lamps()
	_apply_sound()
	_apply_micro()
	if SaveGame.from_pavilion:
		fade_beds_in()


func _process(delta: float) -> void:
	_clock += delta
	_tick_lamps(delta)
	_tick_flicker(delta)
	_tick_shadow_drift()
	_tick_dust(delta)
	_tick_readout(delta)


## Streams are refcounted and the mixer keeps a playing one alive, so the two
## beds are stopped when the scene goes away.
func _exit_tree() -> void:
	for player in [_ambience, _music]:
		if player:
			player.stop()
			# Dropping the stream releases the duplicated Ogg data as well; the
			# mixer keeps a playback alive for a frame after stop().
			player.stream = null


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var key := (event as InputEventKey).keycode
	if not TOGGLE_KEYS.has(key):
		return
	_toggle(TOGGLE_KEYS[key])
	get_viewport().set_input_as_handled()


## Flips one part of the mood, or everything with "all".
func _toggle(which: String) -> void:
	if which == "all":
		# Any part off means the master key brings them all back.
		var turn_on := _any_off()
		for key in _on:
			_on[key] = turn_on
	else:
		_on[which] = not _on.get(which, true)

	_apply_grade()
	_apply_lamps()
	_apply_sound()
	_apply_micro()
	_show_readout()


func _any_off() -> bool:
	for key in _on:
		if not _on[key]:
			return true
	return false


# --- grade ---------------------------------------------------------------

func _apply_grade() -> void:
	if _env == null:
		return
	var on: bool = _on["grade"]
	_env.adjustment_enabled = on
	_env.adjustment_brightness = GRADE_BRIGHTNESS if on else 1.0
	_env.adjustment_contrast = GRADE_CONTRAST if on else 1.0
	_env.adjustment_saturation = GRADE_SATURATION if on else 1.0
	_env.tonemap_exposure = GRADE_EXPOSURE if on else 1.0
	_grain.visible = _on["grain"]


# --- post ----------------------------------------------------------------

## One full-screen quad over the 3D view and under the HUD. It does not read
## the screen texture, so there is no extra viewport copy in the frame.
func _build_post() -> void:
	_post_layer = CanvasLayer.new()
	_post_layer.name = "MoodPost"
	_post_layer.layer = 0
	add_child(_post_layer)

	_grain = ColorRect.new()
	_grain.name = "Grain"
	_grain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_grain.color = Color.WHITE
	_grain.material = _shader_material("res://atmosphere/mood_grain.gdshader", {
		"strength": GRAIN_STRENGTH,
		"cell": GRAIN_CELL,
		"steps": GRAIN_STEPS,
	})
	_post_layer.add_child(_grain)
	_grain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _shader_material(path: String, uniforms: Dictionary) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load(path)
	for key in uniforms:
		material.set_shader_parameter(key, uniforms[key])
	return material


# --- lamps ---------------------------------------------------------------

## Every lamp position gets a floor sheen; only a few real lights exist and they
## are moved onto whichever spots are nearest the student.
func _build_lamps() -> void:
	if _train == null:
		return
	var sheen := _dot_texture(64, 2.4)
	for node in _train.find_children("*_Lighting", "", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node == null or mesh_node.mesh == null:
			continue
		var box: AABB = mesh_node.global_transform * mesh_node.get_aabb()
		var centre := box.get_center()
		var start := box.position.z + LAMP_SPACING * 0.5
		var end := box.end.z - LAMP_SPACING * 0.5
		var z := start
		while z <= end:
			var spot := _train.to_local(Vector3(centre.x, box.position.y - LAMP_DROP, z))
			_lamp_spots.append(spot)
			_pools.append(_floor_pool(sheen, spot))
			z += LAMP_SPACING

	for i in LAMP_LIGHTS:
		var light := OmniLight3D.new()
		light.name = "MoodLamp%d" % i
		light.light_color = LAMP_COLOR
		light.light_cull_mask = TRAIN_LIGHTING.INTERIOR_LAYER
		light.light_energy = 0.0
		light.omni_range = LAMP_RANGE
		# A flat-ish falloff keeps the warm patch on the bench, not only under the
		# fixture.
		light.omni_attenuation = 0.9
		# No specular: a wet-looking dot on the cushion breaks the matte pixel look.
		light.light_specular = 0.0
		# Shadows on a lamp would cost more than the whole mood layer.
		light.shadow_enabled = false
		light.visible = false
		add_child(light)
		_lamps.append(light)
		_lamp_weights.append(0.0)
		_lamp_spot_index.append(-1)


func _floor_pool(sheen: Texture2D, position: Vector3) -> MeshInstance3D:
	var mesh := PlaneMesh.new()
	mesh.size = POOL_SIZE
	var material := StandardMaterial3D.new()
	material.albedo_texture = sheen
	material.albedo_color = Color(LAMP_COLOR.r, LAMP_COLOR.g, LAMP_COLOR.b, POOL_ALPHA)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	material.no_depth_test = false
	mesh.material = material

	var node := MeshInstance3D.new()
	node.name = "MoodPool"
	node.mesh = mesh
	node.set_meta(&"mood_material", material)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Just over the floor line so it never fights the floor material for depth.
	node.position = Vector3(position.x, 1.106, position.z)
	_train.add_child(node)
	return node


func _apply_lamps() -> void:
	var on: bool = _on["lamps"]
	_lamp_update_left = 0.0
	_flicker_scale = 1.0
	_flicker_left = 0.0
	_flicker_spot = -1
	for light in _lamps:
		light.visible = on
		light.light_energy = 0.0
	for pool in _pools:
		pool.visible = on
		var material := pool.get_meta(&"mood_material", null) as StandardMaterial3D
		if material:
			var color: Color = material.albedo_color
			color.a = POOL_ALPHA
			material.albedo_color = color
	if _sun and not on:
		_sun.rotation_degrees = _sun_rest


## Pools are shown within LAMP_ACTIVE_RANGE of the student - more car than the
## 35 mm frame can hold - and the few real lights are re-seated on the nearest
## spots with a distance weight, so a light that jumps to another lamp is already
## faded to nothing when it does.
func _tick_lamps(delta: float) -> void:
	if _lamps.is_empty():
		return
	_lamp_update_left -= delta
	if _lamp_update_left > 0.0:
		return
	_lamp_update_left = LAMP_UPDATE
	var on: bool = _on["lamps"] and _train.is_visible_in_tree() and _train.has_normal_lighting()
	var z := 0.0
	if _student:
		z = _train.to_local(_student.global_position).z

	var nearest: Array[int] = []
	for i in _lamp_spots.size():
		var distance := absf(_lamp_spots[i].z - z)
		_pools[i].visible = on and distance <= LAMP_ACTIVE_RANGE
		if not on or distance > LAMP_ACTIVE_RANGE:
			continue
		nearest.append(i)
	nearest.sort_custom(func(a: int, b: int) -> bool:
		return absf(_lamp_spots[a].z - z) < absf(_lamp_spots[b].z - z))
	_nearest_spot = nearest[0] if not nearest.is_empty() else -1

	for k in _lamps.size():
		if not on or k >= nearest.size():
			_lamps[k].visible = false
			_lamp_weights[k] = 0.0
			_lamp_spot_index[k] = -1
			continue
		_lamp_spot_index[k] = nearest[k]
		var spot := _lamp_spots[nearest[k]]
		var reach := absf(spot.z - z)
		var weight := clampf((LAMP_ACTIVE_RANGE - reach) / (LAMP_ACTIVE_RANGE - 1.0), 0.0, 1.0)
		_lamp_weights[k] = weight
		_lamps[k].global_position = _train.to_global(spot)
		_lamps[k].visible = true
		var dip := _flicker_scale if nearest[k] == _flicker_spot else 1.0
		_lamps[k].light_energy = LAMP_ENERGY * weight * dip


## One lamp near the student stutters for a fraction of a second now and then.
## The dip is applied to the light that currently sits on that spot and to its
## floor sheen, so the whole pool breathes with it.
func _tick_flicker(delta: float) -> void:
	if _lamps.is_empty() or not _on["lamps"]:
		return
	if _flicker_left > 0.0:
		_flicker_left -= delta
		_flicker_age += delta
		_flicker_scale = 1.0 - FLICKER_DEPTH * (0.5 + 0.5 * sin(_flicker_age * 55.0))
		_apply_flicker()
		if _flicker_left <= 0.0:
			_flicker_scale = 1.0
			_apply_flicker()
			_flicker_spot = -1
		return
	_flicker_wait -= delta
	if _flicker_wait > 0.0 or _nearest_spot < 0:
		return
	_flicker_wait = randf_range(FLICKER_WAIT_MIN, FLICKER_WAIT_MAX)
	_flicker_spot = _nearest_spot
	_flicker_left = randf_range(0.08, 0.26)
	_flicker_age = 0.0


func _apply_flicker() -> void:
	if _flicker_spot < 0 or _flicker_spot >= _pools.size():
		return
	var pool := _pools[_flicker_spot]
	var material := pool.get_meta(&"mood_material", null) as StandardMaterial3D
	if material:
		var color: Color = material.albedo_color
		color.a = POOL_ALPHA * _flicker_scale
		material.albedo_color = color
	for k in _lamps.size():
		if _lamp_weights[k] <= 0.0:
			continue
		var dip := _flicker_scale if _lamp_spot_index[k] == _flicker_spot else 1.0
		_lamps[k].light_energy = LAMP_ENERGY * _lamp_weights[k] * dip


func _tick_shadow_drift() -> void:
	if _sun == null or not _on["lamps"]:
		return
	var sway := sin(_clock * SHADOW_DRIFT_SPEED) * SHADOW_DRIFT_DEG
	_sun.rotation_degrees = _sun_rest + Vector3(sway * 0.35, sway, 0.0)


# --- dust ----------------------------------------------------------------

func _build_dust() -> void:
	_dust = CPUParticles3D.new()
	_dust.name = "MoodDust"
	_dust.amount = DUST_AMOUNT
	_dust.lifetime = 7.0
	_dust.preprocess = 4.0
	_dust.local_coords = false
	_dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_dust.emission_box_extents = DUST_BOX
	_dust.direction = Vector3(0.05, -0.02, 0.0)
	_dust.spread = 180.0
	_dust.initial_velocity_min = 0.008
	_dust.initial_velocity_max = 0.05
	_dust.gravity = Vector3(0.004, -0.006, 0.0)
	_dust.scale_amount_min = 0.6
	_dust.scale_amount_max = 1.5
	_dust.color = Color(0.86, 0.91, 1.0, DUST_ALPHA)

	var mesh := QuadMesh.new()
	mesh.size = Vector2(DUST_SIZE, DUST_SIZE)
	var material := StandardMaterial3D.new()
	material.albedo_texture = _dot_texture(32, 1.6)
	material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.vertex_color_use_as_albedo = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mesh.material = material
	_dust.mesh = mesh
	_dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_dust.position = Vector3(0.0, 2.0, _student.position.z if _student else 0.0)
	add_child(_dust)


func _tick_dust(delta: float) -> void:
	if _dust == null:
		return
	_dust.visible = _on["dust"]
	if _student == null or not _on["dust"]:
		return
	var target := _student.global_position + Vector3.UP * 1.05
	_dust.global_position = _dust.global_position.lerp(target, 1.0 - exp(-2.5 * delta))


## Soft round speck, drawn once and reused by the dust and by the floor sheen.
func _dot_texture(size: int, falloff: float) -> ImageTexture:
	var image := Image.create(size, size, false, Image.FORMAT_RGBA8)
	image.fill(Color(0, 0, 0, 0))
	var centre := (size - 1) * 0.5
	for y in size:
		for x in size:
			var distance := Vector2(x - centre, y - centre).length() / centre
			var alpha := clampf(1.0 - distance, 0.0, 1.0)
			image.set_pixel(x, y, Color(1, 1, 1, pow(alpha, falloff)))
	return ImageTexture.create_from_image(image)


# --- sound ---------------------------------------------------------------

func set_stress_gain(value: float) -> void:
	if absf(value - _last_stress_gain) < 0.01 and (value != 0.0 or _last_stress_gain == 0.0):
		return
	_last_stress_gain = value
	var index := AudioServer.get_bus_index(BUS_AMBIENCE)
	if index >= 0:
		AudioServer.set_bus_volume_db(index, AMBIENCE_BUS_DB + value)


func _setup_buses() -> void:
	_ensure_bus(BUS_AMBIENCE, AMBIENCE_BUS_DB)
	_ensure_bus(BUS_MUSIC, MUSIC_BUS_DB)
	_ensure_bus(BUS_SFX, SFX_BUS_DB)


func _ensure_bus(bus_name: String, volume_db: float) -> void:
	var index := AudioServer.get_bus_index(bus_name)
	if index == -1:
		index = AudioServer.bus_count
		AudioServer.add_bus(index)
		AudioServer.set_bus_name(index, bus_name)
		AudioServer.set_bus_send(index, &"Master")
	AudioServer.set_bus_volume_db(index, volume_db)
	AudioServer.set_bus_mute(index, false)


func _build_audio() -> void:
	_ambience = _loop_player("res://audio/ambience.ogg", BUS_AMBIENCE, AMBIENCE_DB)
	_music = _loop_player("res://audio/music.ogg", BUS_MUSIC, MUSIC_DB)


func fade_beds_in() -> void:
	for bed in [_ambience, _music]:
		bed.volume_db = -48.0
	_fade_beds(AMBIENCE_DB, MUSIC_DB, 1.25)


func fade_beds_out() -> void:
	_fade_beds(-48.0, -48.0, 0.4)


func _fade_beds(ambient_db: float, music_db: float, duration: float) -> void:
	if _bed_fade:
		_bed_fade.kill()
	_bed_fade = create_tween().set_parallel(true).set_trans(Tween.TRANS_SINE)
	_bed_fade.tween_property(_ambience, "volume_db", ambient_db, duration)
	_bed_fade.tween_property(_music, "volume_db", music_db, duration)


## The two beds are flagged as looping in their import settings; if an asset ever
## comes in without that flag, the player loops its own copy instead.
func _loop_player(path: String, bus: String, volume_db: float) -> AudioStreamPlayer:
	var stream: AudioStream = load(path)
	if stream == null:
		push_warning("missing audio stream %s" % path)
		return null
	if stream is AudioStreamOggVorbis and not (stream as AudioStreamOggVorbis).loop:
		var ogg := (stream as AudioStreamOggVorbis).duplicate() as AudioStreamOggVorbis
		ogg.loop = true
		stream = ogg
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.bus = bus
	player.volume_db = volume_db
	add_child(player)
	player.play()
	return player


func _apply_sound() -> void:
	_set_bus_muted(BUS_AMBIENCE, not _on["ambience"])
	_set_bus_muted(BUS_MUSIC, not _on["music"])
	_set_bus_muted(BUS_SFX, not _on["sfx"])
	_set_bus_muted("Ambient", not _on["ambience"])
	_set_bus_muted("Music", not _on["music"])
	_set_bus_muted("SFX", not _on["sfx"])


func _set_bus_muted(bus_name: String, muted: bool) -> void:
	var index := AudioServer.get_bus_index(bus_name)
	if index >= 0:
		AudioServer.set_bus_mute(index, muted)


# --- micro motion --------------------------------------------------------

func _apply_micro() -> void:
	if _student == null:
		_student = _main.get_node_or_null("Student")
	if _student and _student.has_method("set_micro_motion"):
		_student.set_micro_motion(_on["micro"])


# --- readout -------------------------------------------------------------

func _build_readout() -> void:
	if _hud == null:
		return
	_readout = Label.new()
	_readout.name = "Mood"
	_readout.visible = false
	_readout.anchor_top = 1.0
	_readout.anchor_bottom = 1.0
	_readout.offset_left = 28.0
	_readout.offset_top = -76.0
	_readout.offset_right = 1200.0
	_readout.offset_bottom = -50.0
	_readout.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_readout.add_theme_font_size_override("font_size", 14)
	_readout.add_theme_color_override("font_color", Color(0.56, 0.64, 0.76))
	_hud.add_child(_readout)
	_readout.text = _readout_text()
	_readout.visible = false


func _readout_text() -> String:
	var parts: Array[String] = []
	for key in TOGGLE_LABELS:
		parts.append("%s%s" % [TOGGLE_LABELS[key], "+" if _on.get(key, true) else "-"])
	return "mood   " + "   ".join(parts) + "      1-0 toggles"


func _show_readout() -> void:
	if _readout == null:
		return
	_readout.text = _readout_text()
	_readout.visible = true
	_readout_left = READOUT_TIME


func _tick_readout(delta: float) -> void:
	if _readout == null or _readout_left <= 0.0:
		return
	_readout_left -= delta
	if _readout_left <= 0.0:
		_readout.visible = false
