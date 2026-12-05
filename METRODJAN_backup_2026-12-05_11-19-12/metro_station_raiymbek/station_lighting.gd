@tool
extends Node3D
## Lighting preset + artificial light rig for raiymbek_batyr_station.glb.
##
## Attach this script to the imported station root (RaiymbekBatyrStation). The
## station is authored as an underground hall: the ceiling coffers, wall lamps
## and end screen are emissive fixture geometry. This script adds the actual
## light sources that belong to an underground station - cool recessed ceiling
## spots in pools, small warm brass wall lamps, and red emergency lamps - and
## switches the set for the emergency preset, where the main fixtures go dark
## and only the red ceiling lamps stay lit. The rig follows the station and
## uses two shadow casters for the platform in normal service.

@export_enum("Normal", "Emergency") var preset: String = "Normal":
	set(value):
		preset = value
		apply_preset()

const STATION_PLAQUE := preload("res://metro_station_raiymbek/station_plaque.tscn")
const PLATFORM_LIGHTING := preload("res://station_tools/platform_lighting.gd")

const MAIN_GROUPS: Array[String] = [
	"Lights/CeilingStrips",
	"Lights/WallLampGlows",
	"Lights/MuralWashers",
	"Lights/TunnelLights",
	"Lights/EndScreen",
]

const WALL_LAMP_COLOR := Color(1.0, 0.74, 0.48)
const WARM_LAMP_Z: Array[float] = [-20.0, -4.0, 12.0, 28.0]
const EMERGENCY_Z: Array[float] = [-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0]

@export var normal_emergency_energy := 0.15
@export var emergency_energy := 3.2
@export var emergency_color := Color(1.0, 0.14, 0.09)

var _main_lights: Array[Light3D] = []
var _emergency_lights: Array[OmniLight3D] = []
var _rig: Node3D
var _env: Environment
var _ambient_color := Color(0.36, 0.34, 0.32)
var _ambient_energy := 0.27


func _ready() -> void:
	if not Engine.is_editor_hint():
		_build_rig()
		for z in WARM_LAMP_Z:
			var plaque := STATION_PLAQUE.instantiate() as Node3D
			plaque.position = Vector3(0.825, 1.44, z)
			plaque.rotation.y = PI / 2.0
			add_child(plaque)
		_retune_materials()
		_rebake_reflection_probe()
		if SaveGame.from_pavilion:
			_set_station_time(SaveGame.current_difficulty)
	apply_preset()


func _set_station_time(mode: String) -> void:
	if _env == null:
		return
	match mode:
		Difficulty.MEDIUM:
			_ambient_color = Color(0.53, 0.54, 0.54)
			_env.fog_light_color = Color(0.28, 0.30, 0.31)
			_env.fog_density = 0.0048
		Difficulty.HARD:
			_ambient_color = Color(0.56, 0.52, 0.47)
			_env.fog_light_color = Color(0.31, 0.28, 0.26)
			_env.fog_density = 0.0055
		Difficulty.IMPOSSIBLE:
			preset = "Emergency"
			_env.fog_light_color = Color(0.16, 0.07, 0.08)
			_env.fog_density = 0.015
		_:
			_ambient_color = PLATFORM_LIGHTING.AMBIENT_COLOR
			_env.fog_light_color = PLATFORM_LIGHTING.FOG_COLOR


func apply_preset() -> void:
	var root := _station_root()
	if root == null:
		return
	var emergency := preset == "Emergency"
	for path in MAIN_GROUPS:
		var node := root.get_node_or_null(path)
		if node is Node3D:
			node.visible = not emergency
	_set_wall_lamp_bulbs(root, emergency)
	_set_emergency_lamps(root, emergency)
	for light in _main_lights:
		light.visible = not emergency
	for light in _emergency_lights:
		light.visible = emergency
	_apply_ambient(emergency)


func _station_root() -> Node3D:
	if get_node_or_null("Lights") != null:
		return self
	# If the script sits on an ancestor, find the imported station below it.
	var found := find_child("RaiymbekBatyrStation", true, false)
	return found as Node3D


func _find_environment() -> Environment:
	var parent := get_parent()
	if parent != null:
		var world := parent.get_node_or_null("WorldEnvironment") as WorldEnvironment
		if world != null:
			return world.environment
	return null


func _build_rig() -> void:
	_env = _find_environment()
	if _env != null:
		_ambient_color = _env.ambient_light_color
		_ambient_energy = _env.ambient_light_energy
	_rig = Node3D.new()
	_rig.name = "StationLightRig"
	add_child(_rig)

	# The imported station is centred on the far platform. Its track-side edge
	# is at local X 4.215 and the standing surface at local Y 0.
	_main_lights = PLATFORM_LIGHTING.build(_rig, 4.215, 0.0, 8.4, 80.0)
	for z in [-42.0, 42.0]:
		var exit_light := OmniLight3D.new()
		exit_light.name = "ExitFill"
		exit_light.position = Vector3(-1.8, 2.75, z)
		exit_light.light_color = Color(1.0, 0.95, 0.87)
		exit_light.light_energy = 0.65
		exit_light.light_specular = 0.1
		exit_light.omni_range = 7.0
		exit_light.omni_attenuation = 0.95
		_main_lights.append(exit_light)
		_rig.add_child(exit_light, true)

	var mural := SpotLight3D.new()
	mural.name = "MuralWash"
	mural.position = Vector3(0.0, 2.35, 37.0)
	mural.rotation_degrees = Vector3(-14.0, 180.0, 0.0)
	mural.light_color = Color(1.0, 0.93, 0.82)
	mural.light_energy = 2.1
	mural.light_specular = 0.1
	mural.spot_range = 11.0
	mural.spot_angle = 55.0
	mural.spot_attenuation = 1.0
	_main_lights.append(mural)
	_rig.add_child(mural)

	# Red emergency lamps along the vault, dark until the preset flips.
	for z in EMERGENCY_Z:
		var red := OmniLight3D.new()
		red.name = "EmergencyLight"
		red.light_color = emergency_color
		red.light_energy = 1.15
		red.omni_range = 8.5
		red.omni_attenuation = 1.2
		red.light_specular = 0.0
		red.shadow_enabled = false
		red.visible = false
		red.position = Vector3(-4.6, 5.9, z)
		_emergency_lights.append(red)
		_rig.add_child(red)


## Granite floor: a satin surface, not a mirror. The atlas material is shared
## by every architectural surface, so the floor gets its own duplicate. The
## imported ORM map would multiply the scalar roughness back down to a glossy
## 0.1-0.3, so the floor drops those two texture slots and uses one flat value.
func _retune_materials() -> void:
	var floor_node := get_node_or_null("Floor") as MeshInstance3D
	if floor_node == null or floor_node.mesh == null:
		return
	for surface in floor_node.mesh.get_surface_count():
		var source := floor_node.mesh.surface_get_material(surface) as BaseMaterial3D
		if source == null:
			continue
		var mat := source.duplicate() as BaseMaterial3D
		mat.resource_name = "Floor_Satin"
		mat.albedo_color = Color(1.0, 0.985, 0.955)
		mat.roughness_texture = null
		mat.metallic_texture = null
		mat.roughness = 0.55
		mat.metallic = 0.0
		mat.metallic_specular = 0.30
		mat.clearcoat_enabled = true
		mat.clearcoat = 0.03
		mat.clearcoat_roughness = 0.65
		floor_node.set_surface_override_material(surface, mat)


## One static probe for the hall: the emissive ceiling strips and the walls are
## the only bright geometry, so the polished floor has something real to mirror.
func _rebake_reflection_probe() -> void:
	var probe := ReflectionProbe.new()
	probe.name = "StationReflectionProbe"
	probe.position = Vector3(0.0, 3.2, 0.0)
	probe.size = Vector3(14.2, 8.4, 80.0)
	probe.interior = true
	probe.box_projection = true
	probe.enable_shadows = false
	probe.max_distance = 80.0
	probe.intensity = 0.22
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(probe)


func _apply_ambient(emergency: bool) -> void:
	if Engine.is_editor_hint() or _env == null:
		return
	if not emergency:
		_env.ambient_light_color = _ambient_color
		_env.ambient_light_energy = _ambient_energy
		return
	_env.ambient_light_color = Color(0.20, 0.06, 0.05)
	_env.ambient_light_energy = 0.02


func _set_emergency_lamps(root: Node3D, emergency: bool) -> void:
	var lamps := root.get_node_or_null("Lights/EmergencyLamps")
	if lamps == null:
		return
	for child in lamps.get_children():
		if not child is MeshInstance3D:
			continue
		var mesh := child as MeshInstance3D
		# The imported glTF material is shared by every lamp; duplicate each
		# surface so the hall materials stay untouched. The steel housing has
		# a black emissive texel, so only the red bulb actually lights up.
		for surface in mesh.mesh.get_surface_count():
			var source := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			if source == null:
				continue
			var mat := source.duplicate() as BaseMaterial3D
			mat.emission_enabled = true
			mat.emission = emergency_color
			mat.emission_energy_multiplier = emergency_energy if emergency \
					else normal_emergency_energy
			mesh.set_surface_override_material(surface, mat)


func _set_wall_lamp_bulbs(root: Node3D, emergency: bool) -> void:
	var lamps := root.get_node_or_null("Props/WallLamps")
	if lamps == null:
		return
	var dark: BaseMaterial3D = null
	for child in lamps.get_children():
		if not child is MeshInstance3D:
			continue
		var mesh := child as MeshInstance3D
		if not emergency:
			mesh.set_surface_override_material(0, null)
			continue
		if dark == null:
			var source := mesh.mesh.surface_get_material(0) as BaseMaterial3D
			if source == null:
				continue
			dark = source.duplicate() as BaseMaterial3D
			dark.emission_enabled = true
			dark.emission_energy_multiplier = 0.0
		mesh.set_surface_override_material(0, dark)
