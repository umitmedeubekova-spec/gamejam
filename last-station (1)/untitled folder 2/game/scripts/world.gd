class_name World
extends Node3D

## Wraps the exported pavilion with a Godot environment, the sun settings and
## one atmosphere per difficulty. The menu backdrop and the first-person scene
## share this node, so the chosen mode looks the same in both.

@onready var world_environment: WorldEnvironment = $WorldEnvironment
@onready var pavilion: Node3D = $MetroPavilion
@onready var sun: DirectionalLight3D = $MetroPavilion/L_Sun
@onready var snow: Snowfall = $Snow

var _entrance_lights: Array[Light3D] = []
var _new_year: NewYearAtmosphere
var _street_lamps: StreetLampRow


func _ready() -> void:
	apply_difficulty(SaveGame.load_current())


func apply_difficulty(mode: String) -> void:
	_setup_sun(mode)
	_setup_environment(mode)
	_setup_snow(mode)
	_setup_entrance_lights(mode)
	_setup_shop_windows(mode)
	_setup_street_lamps(mode)
	_setup_new_year(mode)


func _setup_sun(mode: String) -> void:
	if sun == null:
		return
	# glTF carries lux; Godot's directional energy is a multiplier.
	sun.light_energy = 0.9
	sun.light_color = Color(1.0, 0.97, 0.92)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 90.0
	sun.shadow_blur = 1.2

	match mode:
		Difficulty.MEDIUM:
			# Just before sunrise: barely blue, no direct sun.
			sun.light_energy = 0.10
			sun.light_color = Color(0.52, 0.60, 0.82)
			sun.shadow_enabled = false
		Difficulty.HARD:
			# Low evening sun, just a warm rim on the facades.
			sun.light_energy = 0.18
			sun.light_color = Color(1.0, 0.46, 0.22)
		Difficulty.IMPOSSIBLE:
			sun.light_energy = 0.0
			sun.shadow_enabled = false


func _setup_environment(mode: String) -> void:
	var env := Environment.new()
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 0.82
	env.ssao_enabled = true
	env.ssao_radius = 1.4
	env.ssao_intensity = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.08

	match mode:
		Difficulty.MEDIUM:
			# 6 AM in a blizzard: dark blue, visibility cut by fog.
			_setup_sky(env)
			env.background_energy_multiplier = 0.30
			env.ambient_light_energy = 0.10
			env.tonemap_exposure = 0.55
			env.fog_enabled = true
			env.fog_light_color = Color(0.30, 0.35, 0.44)
			env.fog_density = 0.022
			env.fog_sky_affect = 1.0
			env.glow_intensity = 0.55
		Difficulty.HARD:
			# Evening: dark dusk sky, warm horizon, only the street is lit.
			_setup_dusk_sky(env)
			env.background_energy_multiplier = 0.45
			env.ambient_light_energy = 0.06
			env.tonemap_exposure = 0.62
			env.fog_enabled = true
			env.fog_light_color = Color(0.16, 0.12, 0.10)
			env.fog_density = 0.008
			env.fog_sky_affect = 0.35
			env.glow_intensity = 0.9
			env.glow_bloom = 0.32
		Difficulty.IMPOSSIBLE:
			# Nothing but the metro entrance lamp: no sky, no sun, no ambient.
			env.background_mode = Environment.BG_COLOR
			env.background_color = Color.BLACK
			env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			env.ambient_light_color = Color.BLACK
			env.ambient_light_energy = 0.0
			env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
			env.tonemap_exposure = 1.0
			env.fog_enabled = false
			env.glow_intensity = 0.8
		_:
			# EASY: the daylight pavilion exactly as before.
			_setup_sky(env)
			env.background_energy_multiplier = 1.0
			env.ambient_light_energy = 0.42
			env.fog_enabled = true
			env.fog_light_color = Color(0.72, 0.78, 0.85)
			env.fog_density = 0.0016
			env.fog_sky_affect = 0.0

	world_environment.environment = env


func _setup_sky(env: Environment) -> void:
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_material := PanoramaSkyMaterial.new()
	sky_material.panorama = load("res://assets/sky/partly_cloudy_2k.hdr")
	sky_material.energy_multiplier = 1.0
	sky.sky_material = sky_material
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.fog_sky_affect = 0.0


func _setup_dusk_sky(env: Environment) -> void:
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var mat := ProceduralSkyMaterial.new()
	mat.sky_top_color = Color(0.035, 0.05, 0.12)
	mat.sky_horizon_color = Color(0.36, 0.18, 0.10)
	mat.sky_curve = 0.12
	mat.ground_bottom_color = Color(0.015, 0.015, 0.02)
	mat.ground_horizon_color = Color(0.24, 0.13, 0.08)
	mat.sun_angle_max = 12.0
	mat.sun_curve = 0.08
	sky.sky_material = mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY


func _setup_shop_windows(mode: String) -> void:
	# The imported shop interiors carry emission in their GLB material, so they
	# would still glow in the pitch-black IMPOSSIBLE night. Hide their glowing
	# panes there and restore them everywhere else.
	var lit := mode != Difficulty.IMPOSSIBLE
	for node in pavilion.find_children("Building_ShopGlow*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).visible = lit


func _setup_street_lamps(mode: String) -> void:
	# The lamp posts are part of the street, not of the holiday dressing: they
	# stay in every difficulty. Daylight keeps them dim, IMPOSSIBLE unlit.
	if _street_lamps != null:
		remove_child(_street_lamps)
		_street_lamps.queue_free()
	_street_lamps = StreetLampRow.new()
	_street_lamps.name = "StreetLamps"
	match mode:
		Difficulty.EASY:
			_street_lamps.light_scale = 0.35
		Difficulty.IMPOSSIBLE:
			_street_lamps.light_scale = 0.0
	add_child(_street_lamps)


func _setup_new_year(mode: String) -> void:
	if _new_year != null:
		remove_child(_new_year)
		_new_year.queue_free()
		_new_year = null
	if mode != Difficulty.HARD:
		return
	# Lit windows, shop garlands and passing cars only in the evening.
	_new_year = NewYearAtmosphere.new()
	_new_year.name = "NewYear"
	add_child(_new_year)


func _setup_snow(mode: String) -> void:
	if snow == null:
		return
	match mode:
		Difficulty.MEDIUM:
			# Heavy, wind-blown blizzard.
			snow.configure(7000, 1.30, 2.80, Vector3(0.50, -1.0, 0.18), 20.0)
		Difficulty.HARD:
			snow.configure(3200, 0.60, 1.40, Vector3(0.18, -1.0, 0.08), 24.0)
		Difficulty.IMPOSSIBLE:
			snow.configure(1200, 0.40, 0.90, Vector3(0.10, -1.0, 0.04), 22.0)
		_:
			snow.configure(2600, 0.45, 1.10, Vector3(0.10, -1.0, 0.04), 22.0)


func _setup_entrance_lights(mode: String) -> void:
	for light in _entrance_lights:
		light.queue_free()
	_entrance_lights.clear()
	if mode != Difficulty.IMPOSSIBLE:
		return
	# The only light left in IMPOSSIBLE: the lamp over the stair opening in the
	# pavement and the warm glow spilling out of the metro entrance below.
	_add_entrance_light(Vector3(-1.35, 0.35, 0.75), Color(1.0, 0.82, 0.58), 2.6, 8.0)
	_add_entrance_light(Vector3(0.0, -0.95, -10.3), Color(1.0, 0.76, 0.46), 2.4, 7.0)


func _add_entrance_light(position: Vector3, color: Color, energy: float, reach: float) -> void:
	var light := OmniLight3D.new()
	light.position = position
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.shadow_enabled = false
	add_child(light)
	_entrance_lights.append(light)
