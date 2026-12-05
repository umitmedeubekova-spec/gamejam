extends Node3D
## Three soft ceiling spots and a broad fill in each carriage. The blackout
## key blinks the normal rig and leaves the red emergency lamps on.

const INTERIOR_LAYER := 1 << 3
const WHITE_LIGHT := Color(1.0, 0.98, 0.95)
const SPOT_ENERGY := 0.86
const EMERGENCY_COLOR := Color(1.0, 0.08, 0.05)
const EMERGENCY_ENERGY := 0.60
const BLINK_TIME := 1.12
const BLINK_STEP := 0.14
const FILL_ENERGY := 0.64
const CAR_CENTRES: Array[float] = [-30.30, -10.10, 10.10, 30.30]
const SPOT_OFFSETS: Array[float] = [-6.73, 0.0, 6.73]

var _rig: Node3D
var _spots: Array[SpotLight3D] = []
var _emergency: Array[OmniLight3D] = []
var _fills: Array[OmniLight3D] = []
var _blackout := false
var _blink_left := 0.0
var _blink_clock := 0.0
var _blink_on := true
var _normal_spot := {}
var _scenario_scale := 1.0


func _ready() -> void:
	for node in find_children("*", "GeometryInstance3D", true, false):
		(node as GeometryInstance3D).layers |= INTERIOR_LAYER
	var student := get_parent().get_node_or_null("Student/Sprite") as GeometryInstance3D
	if student != null:
		student.layers |= INTERIOR_LAYER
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
	GameAudio.play("switch", self)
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
		spot.light_energy = _normal_spot.get(spot, SPOT_ENERGY) * _scenario_scale
	for light in _emergency:
		light.visible = false
	for light in _fills:
		light.visible = true


func set_scenario_light_scale(scale: float) -> void:
	if is_equal_approx(scale, _scenario_scale):
		return
	_scenario_scale = scale
	for spot in _spots:
		spot.light_energy = _normal_spot.get(spot, SPOT_ENERGY) * scale
	for light in _fills:
		light.light_energy = FILL_ENERGY * scale
	for light in _emergency:
		light.light_energy = EMERGENCY_ENERGY * scale


func has_normal_lighting() -> bool:
	return not _blackout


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

	for centre in CAR_CENTRES:
		for offset in SPOT_OFFSETS:
			var spot := SpotLight3D.new()
			spot.name = "CarCeilingSpot"
			spot.light_cull_mask = INTERIOR_LAYER
			spot.light_color = WHITE_LIGHT
			spot.light_energy = SPOT_ENERGY
			spot.light_specular = 0.15
			spot.spot_range = 8.8
			spot.spot_angle = 77.0
			spot.spot_angle_attenuation = 1.0
			spot.spot_attenuation = 0.80
			spot.position = Vector3(0.0, 3.42, centre + offset)
			spot.rotation_degrees.x = -90.0
			_rig.add_child(spot, true)
			_spots.append(spot)
			_normal_spot[spot] = SPOT_ENERGY

	for z in CAR_CENTRES:
		var red := OmniLight3D.new()
		red.name = "CarEmergencyLight"
		red.light_cull_mask = INTERIOR_LAYER
		red.light_color = EMERGENCY_COLOR
		red.light_energy = EMERGENCY_ENERGY
		red.omni_range = 9.0
		red.omni_attenuation = 1.2
		red.visible = false
		red.position = Vector3(0.0, 3.05, z)
		_rig.add_child(red, true)
		_emergency.append(red)

	for z in CAR_CENTRES:
		var fill := OmniLight3D.new()
		fill.name = "CarFill"
		fill.light_cull_mask = INTERIOR_LAYER
		fill.light_color = WHITE_LIGHT
		fill.light_energy = FILL_ENERGY
		fill.omni_range = 20.5
		fill.omni_attenuation = 0.27
		fill.light_specular = 0.14
		fill.position = Vector3(0.0, 3.28, z)
		_rig.add_child(fill, true)
		_fills.append(fill)
