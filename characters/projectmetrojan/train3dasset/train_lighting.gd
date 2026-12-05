extends Node3D
## Cool fluorescent-style lighting for the playable carriage.
##
## The car has its own light group, so it stays readable when the station is
## dark or the train is inside the tunnel. Ten evenly spaced, shadowless spots
## keep an unbroken cold wash down the whole length, and one simple cold fill
## per car lifts the gaps between lamps. The long lamp geometry is deliberately
## absent; only the light it used to cast remains. The blackout (B) blinks the
## lights 4 times, then leaves a dim red emergency light on until pressed again.

## One cold blue-white tone for every interior light, so no corner reads warm
## or dim next to another.
const SPOT_COLOR := Color(0.84, 0.92, 1.0)
const SPOT_ENERGY := 2.2
const EMERGENCY_COLOR := Color(1.0, 0.08, 0.05)
const EMERGENCY_ENERGY := 0.35
const BLINK_TIME := 1.12
const BLINK_STEP := 0.14
const COLD_FILL_COLOR := Color(0.84, 0.92, 1.0)
const COLD_FILL_ENERGY := 1.6
const COLD_FILL_RANGE := 15.0
const COLD_FILL_Z: Array[float] = [30.3, 10.1, -10.1, -30.3]
## Down the aisle every eight metres; ranges overlap so the floor between
## lamps gets the same amount of light as under one.
const SPOT_Z: Array[float] = [-36.0, -28.0, -20.0, -12.0, -4.0, 4.0, 12.0, 20.0, 28.0, 36.0]

var _rig: Node3D
var _spots: Array[SpotLight3D] = []
var _emergency: Array[OmniLight3D] = []
var _fills: Array[OmniLight3D] = []
var _blackout := false
var _blink_left := 0.0
var _blink_clock := 0.0
var _blink_on := true
var _normal_spot := {}


func _ready() -> void:
	_build_rig()


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	if (event as InputEventKey).keycode == KEY_B:
		trigger_blackout()
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not _blackout:
		return
	if _blink_left > 0.0:
		_blink_left -= delta
		_blink_clock += delta
		if _blink_clock >= BLINK_STEP:
			_blink_clock = 0.0
			_blink_on = not _blink_on
			_apply_blink()
		if _blink_left <= 0.0:
			_enter_emergency()
	return


func trigger_blackout() -> void:
	if _blackout:
		restore_lights()
		return
	_blackout = true
	_blink_left = BLINK_TIME
	_blink_clock = 0.0
	_blink_on = false
	_apply_blink()


func restore_lights() -> void:
	_blackout = false
	_blink_left = 0.0
	for spot in _spots:
		spot.visible = true
		spot.light_energy = _normal_spot.get(spot, SPOT_ENERGY)
	for light in _emergency:
		light.visible = false
	for light in _fills:
		light.visible = true


func _apply_blink() -> void:
	for spot in _spots:
		spot.visible = _blink_on
	for light in _fills:
		light.visible = _blink_on


func _enter_emergency() -> void:
	_blink_left = 0.0
	for spot in _spots:
		spot.visible = false
	for light in _emergency:
		light.visible = true
	for light in _fills:
		light.visible = false


func _build_rig() -> void:
	_rig = Node3D.new()
	_rig.name = "CarLightRig"
	add_child(_rig)

	for z in SPOT_Z:
		var spot := SpotLight3D.new()
		spot.name = "CarCeilingSpot"
		spot.light_color = SPOT_COLOR
		spot.light_energy = SPOT_ENERGY
		spot.light_specular = 0.15
		spot.spot_range = 8.0
		spot.spot_angle = 75.0
		spot.spot_angle_attenuation = 1.0
		spot.spot_attenuation = 1.0
		# Uniform light: shadows from the seats and the cutaway shell were what
		# left the aisle and the ends of the carriage dark.
		spot.shadow_enabled = false
		spot.position = Vector3(0.0, 3.22, z)
		spot.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
		_rig.add_child(spot)
		_spots.append(spot)
		_normal_spot[spot] = SPOT_ENERGY

	for z in [-30.0, 0.0, 30.0]:
		var red := OmniLight3D.new()
		red.name = "CarEmergencyLight"
		red.light_color = EMERGENCY_COLOR
		red.light_energy = 0.6
		red.omni_range = 9.0
		red.omni_attenuation = 1.2
		red.shadow_enabled = false
		red.visible = false
		red.position = Vector3(0.0, 3.05, z)
		_rig.add_child(red)
		_emergency.append(red)

	for z in COLD_FILL_Z:
		var fill := OmniLight3D.new()
		fill.name = "ColdFill"
		fill.light_color = COLD_FILL_COLOR
		fill.light_energy = COLD_FILL_ENERGY
		fill.omni_range = COLD_FILL_RANGE
		fill.omni_attenuation = 1.15
		fill.shadow_enabled = false
		fill.position = Vector3(0.0, 2.60, z)
		_rig.add_child(fill)
		_fills.append(fill)
