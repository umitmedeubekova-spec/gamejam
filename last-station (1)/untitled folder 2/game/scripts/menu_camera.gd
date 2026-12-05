class_name MenuCamera
extends Camera3D

## Fixed at the Blender camera transform, with a continuous low-amplitude
## handheld drift, and a scripted walk down the stairs for the start action.

signal entered_darkness

const START_POSITION := Vector3(-2.70, 1.62, 8.00)
# Blender camera orientation for the shifted position, still aimed at the entry.
const START_BASIS := Basis(
	Vector3(0.962788, 0.0, 0.270256),
	Vector3(-0.031286, 0.993277, 0.111457),
	Vector3(-0.268439, -0.115764, 0.956315)
)
const MENU_TARGET := Vector3(0.50, 3.00, -3.40)
const STAIR_TOP := Vector3(-1.35, 1.62, 0.10)
const STAIRS_LOOK := Vector3(-1.10, -1.10, -4.20)
const PORTAL_LOOK := Vector3(0.05, -1.05, -11.55)

const STEP_COUNT := 16
const STEP_RUN := 0.528125
const STEP_RISE := 0.18125
const EYE_HEIGHT := 1.62

const WALK_IN_TIME := 1.7
const DESCENT_TIME := 5.2
# Fading starts as the foot lands on stair 1 and is complete around stair 3.
const DARK_AT_STEP := 1.0
const DARK_TIME := 0.85

var shake_enabled := true

var _base := Transform3D(START_BASIS, START_POSITION)
var _time := 0.0
var _descent_shake := 1.0


func _ready() -> void:
	keep_aspect = Camera3D.KEEP_WIDTH
	fov = rad_to_deg(2.0 * atan(36.0 / (2.0 * 20.0)))
	near = 0.05
	far = 900.0
	transform = _base


func _process(delta: float) -> void:
	_time += delta
	var offset := Vector3.ZERO
	var shake_rotation := Basis.IDENTITY
	if shake_enabled:
		var t := _time
		var amount := _descent_shake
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
	transform = _base * Transform3D(shake_rotation, offset)


func play_descent() -> void:
	_descent_shake = 1.0
	var walk_in_from := _base
	var walk_in_to := _look_transform(STAIR_TOP, STAIRS_LOOK)
	var elapsed := 0.0
	while elapsed < WALK_IN_TIME:
		elapsed += get_process_delta_time()
		var t := smoothstep(0.0, 1.0, clampf(elapsed / WALK_IN_TIME, 0.0, 1.0))
		_base = walk_in_from.interpolate_with(walk_in_to, t)
		_descent_shake = lerpf(1.0, 1.35, t)
		await get_tree().process_frame

	_apply_walk(0.0)
	var walked := 0.0
	var dark_elapsed := 0.0
	var fading := false
	while walked < 1.0:
		walked = minf(1.0, walked + get_process_delta_time() / DESCENT_TIME)
		_apply_walk(walked)
		if not fading and walked * float(STEP_COUNT) >= DARK_AT_STEP:
			fading = true
			entered_darkness.emit()
		if fading:
			dark_elapsed += get_process_delta_time()
			if dark_elapsed >= DARK_TIME:
				return
		await get_tree().process_frame

	# Safety net: never hand over without a finished fade.
	if not fading:
		entered_darkness.emit()
		await get_tree().create_timer(DARK_TIME).timeout


func _apply_walk(progress: float) -> void:
	var n := progress * float(STEP_COUNT)
	var index := mini(int(floor(n)), STEP_COUNT - 1)
	var fraction := n - float(index)
	var step_drop := float(index) + smoothstep(0.30, 0.90, fraction)
	var floor_height := -step_drop * STEP_RISE
	var forward := -progress * STEP_RUN * float(STEP_COUNT)
	var stride := sin(progress * PI * 2.0 * float(STEP_COUNT)) * 0.012
	var sway := sin(progress * PI * float(STEP_COUNT)) * 0.018
	var position := Vector3(-1.35 + sway, floor_height + EYE_HEIGHT + stride, forward)
	var look := STAIRS_LOOK.lerp(PORTAL_LOOK, smoothstep(0.0, 0.85, progress))
	_base = _look_transform(position, look)
	_descent_shake = 1.0 + 0.35 * sin(progress * PI)


func _look_transform(position: Vector3, target: Vector3) -> Transform3D:
	var forward := (target - position).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	return Transform3D(Basis(right, up, -forward), position)
