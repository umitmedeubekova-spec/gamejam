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
## and only the red ceiling lamps stay lit.
##
## The rig is built in local station space, so it follows the station wherever
## it is placed. At most MAX_SHADOW_LIGHTS lights cast shadows (WebGL budget);
## the rest are shadowless fill.

@export_enum("Normal", "Emergency") var preset: String = "Normal":
	set(value):
		preset = value
		apply_preset()

const STATION_PLAQUE := preload("res://metro_station_raiymbek/station_plaque.tscn")

const MAIN_GROUPS: Array[String] = [
	"Lights/CeilingStrips",
	"Lights/WallLampGlows",
	"Lights/MuralWashers",
	"Lights/TunnelLights",
	"Lights/EndScreen",
]

## Fixture look, lifted from a warm 3000 K lamp and a 6200 K LED strip.
const CEILING_COLOR := Color(0.88, 0.93, 1.0)
const WALL_LAMP_COLOR := Color(1.0, 0.74, 0.48)
const EMERGENCY_LIGHT_COLOR := Color(1.0, 0.10, 0.06)

## The hall is 80 m long; a pool every 8 m keeps the floor readable while the
## vault, the pits and the tunnel mouths fall off into shadow.
const POOL_Z: Array[float] = [-32.0, -24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0]
const FILL_Z: Array[float] = [-36.0, -20.0, -4.0, 12.0, 28.0, 36.0]
const WARM_LAMP_Z: Array[float] = [-20.0, -4.0, 12.0, 28.0]
const EMERGENCY_Z: Array[float] = [-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0]

## No more than eight dynamic shadow casters: eight ceiling spots today.
const MAX_SHADOW_LIGHTS := 8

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
			_ambient_color = Color(0.38, 0.48, 0.63)
			_env.fog_light_color = Color(0.29, 0.37, 0.50)
			_env.fog_density = 0.012
		Difficulty.HARD:
			_ambient_color = Color(0.54, 0.32, 0.23)
			_env.fog_light_color = Color(0.41, 0.28, 0.22)
			_env.fog_density = 0.009
		Difficulty.IMPOSSIBLE:
			preset = "Emergency"
			_env.fog_light_color = Color(0.16, 0.07, 0.08)
			_env.fog_density = 0.015
		_:
			_ambient_color = Color(0.49, 0.49, 0.45)
			_env.fog_light_color = Color(0.37, 0.43, 0.45)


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

	var shadows := 0
	for z in POOL_Z:
		var spot := _ceiling_spot(Vector3(-3.55, 6.30, z), 9.0, 18.0, 48.0,
				shadows < MAX_SHADOW_LIGHTS)
		shadows += 1
		_main_lights.append(spot)
		_rig.add_child(spot)
	for z in FILL_Z:
		var spot := _ceiling_spot(Vector3(0.0, 6.55, z), 6.0, 18.0, 62.0, false)
		_main_lights.append(spot)
		_rig.add_child(spot)

	# a little warm service light just inside each tunnel mouth, so the rings,
	# cables and rails read before the bore falls into black
	for z in [-43.5, 43.5]:
		for x in [-5.665, 5.665]:
			var service := OmniLight3D.new()
			service.name = "TunnelServiceLight"
			service.light_color = Color(1.0, 0.78, 0.34)
			service.light_energy = 1.25
			service.omni_range = 9.0
			service.omni_attenuation = 1.1
			service.light_specular = 0.15
			service.shadow_enabled = false
			service.position = Vector3(x, 2.45, z)
			_main_lights.append(service)
			_rig.add_child(service)

	# the exit arch needs its own wash: a warm mural spot and a cool alcove fill
	var mural := SpotLight3D.new()
	mural.name = "MuralWash"
	mural.light_color = Color(1.0, 0.93, 0.82)
	mural.light_energy = 6.0
	mural.light_specular = 0.1
	mural.spot_range = 11.0
	mural.spot_angle = 55.0
	mural.spot_attenuation = 1.0
	mural.shadow_enabled = false
	mural.position = Vector3(0.0, 2.35, 37.0)
	mural.rotation_degrees = Vector3(-14.0, 180.0, 0.0)
	_main_lights.append(mural)
	_rig.add_child(mural)
	var alcove := OmniLight3D.new()
	alcove.name = "ExitAlcoveFill"
	alcove.light_color = CEILING_COLOR
	alcove.light_energy = 1.3
	alcove.omni_range = 6.5
	alcove.omni_attenuation = 1.2
	alcove.shadow_enabled = false
	alcove.position = Vector3(0.0, 2.7, 42.6)
	_main_lights.append(alcove)
	_rig.add_child(alcove)
	var side := OmniLight3D.new()
	side.name = "ExitSideOpeningLamp"
	side.light_color = WALL_LAMP_COLOR
	side.light_energy = 0.6
	side.omni_range = 2.4
	side.shadow_enabled = false
	side.position = Vector3(3.25, 1.75, 40.9)
	_main_lights.append(side)
	_rig.add_child(side)
	var stair_fill := OmniLight3D.new()
	stair_fill.name = "ExitStairFill"
	stair_fill.light_color = CEILING_COLOR
	stair_fill.light_energy = 0.8
	stair_fill.omni_range = 4.5
	stair_fill.omni_attenuation = 1.2
	stair_fill.shadow_enabled = false
	stair_fill.position = Vector3(-2.75, 2.45, 42.7)
	_main_lights.append(stair_fill)
	_rig.add_child(stair_fill)
	var stair_goal := OmniLight3D.new()
	stair_goal.name = "ExitStairGoalGlow"
	stair_goal.light_color = Color(0.36, 1.0, 0.52)
	stair_goal.light_energy = 1.1
	stair_goal.omni_range = 3.2
	stair_goal.omni_attenuation = 1.3
	stair_goal.shadow_enabled = false
	stair_goal.position = Vector3(-2.75, 2.55, 45.0)
	_main_lights.append(stair_goal)
	_rig.add_child(stair_goal)
	var pillar := OmniLight3D.new()
	pillar.name = "ExitPillarLamp"
	pillar.light_color = WALL_LAMP_COLOR
	pillar.light_energy = 0.9
	pillar.omni_range = 3.4
	pillar.shadow_enabled = false
	pillar.position = Vector3(-1.8, 2.85, 39.6)
	_main_lights.append(pillar)
	_rig.add_child(pillar)

	# Small warm brass lamps on the pillars, one light per lamp head.
	for z in WARM_LAMP_Z:
		for x in [-0.62, 0.62]:
			var lamp := OmniLight3D.new()
			lamp.name = "WallLampLight"
			lamp.light_color = WALL_LAMP_COLOR
			lamp.light_energy = 1.5
			lamp.omni_range = 4.6
			lamp.omni_attenuation = 1.4
			lamp.light_specular = 0.2
			lamp.shadow_enabled = false
			lamp.position = Vector3(x, 2.7, z + (0.95 if x > 0.0 else -0.95))
			_main_lights.append(lamp)
			_rig.add_child(lamp)

	# Red emergency lamps along the vault, dark until the preset flips.
	for z in EMERGENCY_Z:
		var red := OmniLight3D.new()
		red.name = "EmergencyLight"
		red.light_color = EMERGENCY_LIGHT_COLOR
		red.light_energy = 1.15
		red.omni_range = 8.5
		red.omni_attenuation = 1.2
		red.light_specular = 0.0
		red.shadow_enabled = false
		red.visible = false
		red.position = Vector3(-4.6, 5.9, z)
		_emergency_lights.append(red)
		_rig.add_child(red)


func _ceiling_spot(position: Vector3, energy: float, reach: float,
		angle: float, with_shadow: bool) -> SpotLight3D:
	var spot := SpotLight3D.new()
	spot.name = "CeilingStrip"
	spot.light_color = CEILING_COLOR
	spot.light_energy = energy
	spot.light_specular = 0.18
	spot.spot_range = reach
	spot.spot_angle = angle
	spot.spot_angle_attenuation = 0.9
	spot.spot_attenuation = 1.1
	spot.shadow_enabled = with_shadow
	if with_shadow:
		spot.shadow_bias = 0.04
		spot.shadow_normal_bias = 1.2
		# A soft, short shadow: the source is a long ceiling strip, not a point.
		spot.set("light_size", 0.45)
	spot.position = position
	spot.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	return spot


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
