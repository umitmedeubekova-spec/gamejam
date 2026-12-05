extends Node3D
## The service on the far track: it arrives against the opposite platform face,
## stands with its platform-side doors open for ten seconds, then leaves.
##
## The playable train is parked on the near track for the whole game. This one
## is a second, independent 4-car set that runs the other way along +Z and never
## touches the player: it has its own AnimationPlayer, no player collision and no
## camera-wall layer. Its cycle is anchored to arrival times, so it returns every
## ten minutes regardless of how long a frame took.

const CYCLE_TIME := 600.0
## The first arrival is early enough to be seen without waiting ten minutes;
## every following one stays on the ten-minute beat.
const FIRST_ARRIVAL := 20.0
## A full train is 76.5 m of body. It starts and ends far enough down the
## tunnels that it is out of sight, then rolls in over this many seconds.
const APPROACH_TIME := 18.0
const DEPART_TIME := 18.0
const START_Z := -118.0
const STOP_Z := 0.0
const END_Z := 118.0
## Seconds the doors stay fully open, between opening and closing.
const DOOR_OPEN_HOLD := 10.0
## The platform side after the 180-degree turn: the authored left-hand leaves.
const DOOR_CLIP := "Doors_Left_Open"

@onready var _model: Node3D = $TrainModel

var _doors: AnimationPlayer
var _door_length := 1.21
var _state := "waiting"
var _clock := 0.0
var _arrival := FIRST_ARRIVAL
## Absolute times inside the current stop, recomputed on arrival.
var _doors_opened := 0.0
var _doors_close := 0.0
var _depart := 0.0
var _move_from := 0.0


func _ready() -> void:
	_model.visible = false
	position.z = START_Z
	_doors = _model.get_node_or_null("AnimationPlayer") as AnimationPlayer
	if _doors != null and _doors.has_animation(DOOR_CLIP):
		_door_length = _doors.get_animation(DOOR_CLIP).length
	_disable_collisions(_model)
	_build_lights()


func _process(delta: float) -> void:
	_clock += delta
	match _state:
		"waiting":
			if _clock >= _arrival - APPROACH_TIME:
				_model.visible = true
				_move_from = _clock
				_state = "approach"
		"approach":
			var t := clampf((_clock - _move_from) / APPROACH_TIME, 0.0, 1.0)
			# Decelerating arrival: fast down the tunnel, easing to a standstill.
			position.z = lerpf(START_Z, STOP_Z, t * t * (3.0 - 2.0 * t))
			if t >= 1.0:
				_stop_at_platform()
		"opening":
			if _clock >= _doors_opened:
				_state = "holding"
		"holding":
			if _clock >= _doors_close:
				_play_doors(false)
				_state = "closing"
		"closing":
			if _clock >= _depart:
				_move_from = _clock
				_state = "departing"
		"departing":
			var t := clampf((_clock - _move_from) / DEPART_TIME, 0.0, 1.0)
			# Accelerating departure: it pulls out and keeps gathering speed.
			position.z = lerpf(STOP_Z, END_Z, t * t)
			if t >= 1.0:
				_model.visible = false
				position.z = START_Z
				_arrival += CYCLE_TIME
				_state = "waiting"


## The train has come to rest with its doors centred on the platform. Open them,
## then schedule the whole stop from this instant so the hold is exactly ten
## seconds of fully open doors.
func _stop_at_platform() -> void:
	position.z = STOP_Z
	_play_doors(true)
	_doors_opened = _clock + _door_length
	_doors_close = _doors_opened + DOOR_OPEN_HOLD
	_depart = _doors_close + _door_length
	_state = "opening"


func _play_doors(opening: bool) -> void:
	if _doors == null or not _doors.has_animation(DOOR_CLIP):
		return
	_doors.speed_scale = 1.0
	if opening:
		_doors.play(DOOR_CLIP)
	else:
		_doors.play(DOOR_CLIP, -1.0, -1.0, true)


## The second set is scenery: its moving collision panels must not push the
## player, block the camera sweep or collide with the station as it rolls in.
func _disable_collisions(node: Node) -> void:
	if node is CollisionObject3D:
		var body := node as CollisionObject3D
		body.collision_layer = 0
		body.collision_mask = 0
	for child in node.get_children():
		_disable_collisions(child)


## The parked train carries the authored interior rig; this one is only ever
## seen from across the platform. A few shadowless cool fills make its windows
## and open doorways read at that distance without lighting up the hall.
func _build_lights() -> void:
	for z in [-27.0, -9.0, 9.0, 27.0]:
		var fill := OmniLight3D.new()
		fill.name = "OppositeCarFill"
		fill.light_color = Color(0.62, 0.78, 1.0)
		fill.light_energy = 1.0
		fill.omni_range = 9.0
		fill.omni_attenuation = 1.2
		fill.shadow_enabled = false
		fill.position = Vector3(0.0, 2.6, z)
		_model.add_child(fill)
