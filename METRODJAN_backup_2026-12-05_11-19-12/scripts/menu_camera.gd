class_name MenuCamera
extends Camera3D

## Fixed at the Blender camera transform, with a continuous low-amplitude
## handheld drift, and a scripted walk down the stairs for the start action.

signal entered_darkness
signal reached_landing

const START_POSITION := Vector3(-2.70, 1.62, 8.00)
# Blender camera orientation for the shifted position, still aimed at the entry.
const START_BASIS := Basis(
	Vector3(0.962788, 0.0, 0.270256),
	Vector3(-0.031286, 0.993277, 0.111457),
	Vector3(-0.268439, -0.115764, 0.956315)
)
const STAIR_TOP := Vector3(-1.35, 1.62, 0.0)
const STAIRS_LOOK := Vector3(-1.10, -1.10, -4.20)

const STEP_COUNT := 16
const STEP_RUN := 0.528125
const STEP_RISE := 0.18125
const EYE_HEIGHT := 1.62

const WALK_IN_TIME := 5.25
const DESCENT_TIME := 9.0
const DARK_AT_STEP := 14.5
const FOOT_PLANT_PHASE := 0.20
const STAIR_CONTACT_MASK := preload("res://scripts/entrance_corridor.gd").TREAD_COLLISION_LAYER
const FOOTSTEP := preload("res://audio/step.ogg")

var shake_enabled := true

var _base := Transform3D(START_BASIS, START_POSITION)
var _time := 0.0
var _footsteps: AudioStreamPlayer
var _last_pavement_step := 0
var _planted_tread := -1
var _walking := false
var _elapsed := 0.0
var _support_y := 0.0
var _head_velocity := 0.0
var _previous := _base
var _fading := false


func _ready() -> void:
	keep_aspect = Camera3D.KEEP_WIDTH
	fov = rad_to_deg(2.0 * atan(36.0 / (2.0 * 20.0)))
	near = 0.05
	far = 900.0
	transform = _base
	_footsteps = AudioStreamPlayer.new()
	_footsteps.name = "Footsteps"
	_footsteps.stream = FOOTSTEP
	_footsteps.volume_db = -13.0
	add_child(_footsteps)


func _process(delta: float) -> void:
	_time += delta
	var offset := Vector3.ZERO
	var shake_rotation := Basis.IDENTITY
	if shake_enabled:
		var t := _time
		var amount := 0.25 if _walking else 1.0
		# Layered incommensurate sines: continuous, never a random jitter.
		offset = Vector3(
			sin(t * 0.73 + 0.4) * 0.014 + sin(t * 1.91 + 2.2) * 0.005,
			sin(t * 1.13 + 1.1) * 0.010 + sin(t * 2.63 + 0.7) * 0.0035,
			sin(t * 0.57 + 3.0) * 0.005
		) * amount
		var pitch := deg_to_rad(sin(t * 0.67 + 1.2) * 0.10) * amount
		var yaw := deg_to_rad(sin(t * 0.88 + 2.7) * 0.12) * amount
		var roll := deg_to_rad(sin(t * 0.61 + 0.9) * 0.18 + sin(t * 1.47 + 1.9) * 0.06) * amount
		shake_rotation = Basis.from_euler(Vector3(pitch, yaw, roll))
	var pose := _base
	if _walking:
		pose = _previous.interpolate_with(_base, Engine.get_physics_interpolation_fraction())
	transform = pose * Transform3D(shake_rotation, offset)


func play_descent() -> void:
	_walking = true
	_elapsed = 0.0
	_last_pavement_step = 0
	_planted_tread = -1
	_support_y = 0.0
	_head_velocity = 0.0
	_fading = false
	_base = Transform3D(START_BASIS.orthonormalized(), START_POSITION)
	_previous = _base
	await reached_landing
	_footsteps.stop()


func _physics_process(delta: float) -> void:
	if not _walking:
		return
	_previous = _base
	_elapsed += delta
	if _elapsed < WALK_IN_TIME:
		_approach_stairs(_elapsed / WALK_IN_TIME)
		return

	var count := minf(STEP_COUNT, (_elapsed - WALK_IN_TIME) * STEP_COUNT / DESCENT_TIME)
	var travel := count * STEP_RUN
	var side := float(shake_enabled) * sin(PI * count)
	var pos := Vector3(STAIR_TOP.x + side * 0.029, _base.origin.y, -travel)
	var tread := floori(count - FOOT_PLANT_PHASE)
	if tread > _planted_tread:
		_plant_foot(tread)

	# Damped leg support lowers the head after each foot plant. Gravity limits
	# downward acceleration; the knees absorb the drop as weight transfers.
	var target := _support_y + EYE_HEIGHT
	var acceleration := maxf(-9.81, 95.0 * (target - pos.y) - 17.0 * _head_velocity)
	_head_velocity += acceleration * delta
	pos.y += _head_velocity * delta
	var forward := (STAIRS_LOOK - STAIR_TOP).normalized().lerp(Vector3(0.07, -0.035, -1.0), smoothstep(0.12, 0.93, count / STEP_COUNT))
	_base = _look_transform(pos, pos + forward)
	_base.basis = _base.basis.rotated(_base.basis.z, side * 0.006)
	if not _fading and count >= DARK_AT_STEP:
		_fading = true
		entered_darkness.emit()
	if count >= STEP_COUNT:
		_walking = false
		reached_landing.emit()


func _approach_stairs(progress: float) -> void:
	var turn := smoothstep(0.0, 1.0, progress)
	# Match the horizontal speed on the stair flight at the first riser.
	var distance := START_POSITION.z - STAIR_TOP.z
	var stair_speed := STEP_RUN * STEP_COUNT / DESCENT_TIME
	var end_slope := stair_speed * WALK_IN_TIME / distance
	var along := turn + progress * progress * (progress - 1.0) * end_slope
	var pos := START_POSITION.lerp(STAIR_TOP, along)
	pos.x = lerpf(START_POSITION.x, STAIR_TOP.x, turn)
	var stride := (START_POSITION.z - pos.z) / 0.75
	var gait := float(shake_enabled) * smoothstep(0.0, 0.12, progress)
	pos.y += gait * (1.0 - cos(TAU * stride)) * 0.014
	var orientation := START_BASIS.orthonormalized().slerp(
		_look_transform(STAIR_TOP, STAIRS_LOOK).basis, turn
	)
	_base = Transform3D(orientation, pos)
	if floori(stride) > _last_pavement_step:
		_last_pavement_step = floori(stride)
		_play_step()


func _plant_foot(tread: int) -> void:
	var offset := 0.095 if tread % 2 == 0 else -0.095
	var foot := Vector3(STAIR_TOP.x + offset, 1.0, -(tread + 0.5) * STEP_RUN)
	var ray := PhysicsRayQueryParameters3D.create(foot, foot + Vector3.DOWN * 5.0, STAIR_CONTACT_MASK)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	_support_y = hit.position.y if not hit.is_empty() else -(tread + 1) * STEP_RISE
	_planted_tread = tread
	_play_step()


func _play_step() -> void:
	_footsteps.pitch_scale = randf_range(0.94, 1.04)
	_footsteps.volume_db = randf_range(-15.0, -12.0)
	_footsteps.play()


func _look_transform(position: Vector3, target: Vector3) -> Transform3D:
	var forward := (target - position).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	return Transform3D(Basis(right, up, -forward), position)
