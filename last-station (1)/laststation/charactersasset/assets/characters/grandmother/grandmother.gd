extends CharacterBody2D
## The әже: short, wide, and not to be argued with.
##
## Frames are 32x40 with the feet on the bottom edge, AnimatedSprite2D is
## offset (0, -20) so this node's origin sits on the floor under her.
## Every animation in grandmother_frames.tres is driven from here; the public
## methods can also be called from your own crowd/AI code.

signal shove_hit                     ## the trolley bag connected
signal seat_demanded                 ## demand_seat finished

@export var walk_speed: float = 34.0     ## tiny shuffling steps
@export var doze_after: float = 10.0     ## seconds seated until sit_doze

const EMOTE_KEYS := {
	KEY_E: &"shove",
	KEY_R: &"scold",
	KEY_T: &"demand_seat",
	KEY_G: &"offended",
	KEY_Q: &"earthquake_react",
	KEY_B: &"blackout_react",
	KEY_Z: &"stumble",
	KEY_X: &"sit_happy",
	KEY_C: &"sit_scold",
	KEY_V: &"sit_eat_seeds",
	KEY_F: &"crouch_pick_up",
}

const DEFAULT_ACTIONS := {
	"move_left": [KEY_A, KEY_LEFT],
	"move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP],
	"move_down": [KEY_S, KEY_DOWN],
	"crouch": [KEY_SHIFT],
	"sit": [KEY_SPACE],
}

@onready var anim: AnimatedSprite2D = $AnimatedSprite2D

var facing: String = "down"      ## "down" | "up" | "side"
var crouching: bool = false
var sitting: bool = false
var busy: bool = false           ## a one-shot clip is playing
var _busy_left: float = 0.0
var _sit_time: float = 0.0


func _ready() -> void:
	_register_actions()
	anim.flip_h = false
	_resume_base()


func _register_actions() -> void:
	for action in DEFAULT_ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		for key in DEFAULT_ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	if EMOTE_KEYS.has(key.keycode) and not busy:
		play_emote(EMOTE_KEYS[key.keycode])


func _physics_process(delta: float) -> void:
	if busy:
		velocity = Vector2.ZERO
		move_and_slide()
		_busy_left -= delta
		if _busy_left <= 0.0:
			busy = false
			_resume_base()
		return

	var dir := Vector2(
		Input.get_action_strength("move_right") - Input.get_action_strength("move_left"),
		Input.get_action_strength("move_down") - Input.get_action_strength("move_up"))
	if dir.length() > 1.0:
		dir = dir.normalized()

	if sitting:
		_sit_time += delta
		if dir != Vector2.ZERO:
			stand_up()
		elif _sit_time > doze_after and anim.animation != &"sit_doze":
			play(&"sit_doze")
		velocity = Vector2.ZERO
		move_and_slide()
		return

	if Input.is_action_just_pressed("crouch"):
		set_crouching(not crouching)
	if Input.is_action_just_pressed("sit"):
		sit_down()
		return

	if dir == Vector2.ZERO:
		velocity = Vector2.ZERO
		_play_idle()
		move_and_slide()
		return

	if absf(dir.x) > 0.5:
		anim.flip_h = dir.x < 0.0
		facing = "side"
	else:
		anim.flip_h = false
		facing = "down" if dir.y > 0.0 else "up"

	velocity = dir * walk_speed
	play(&"crouch_idle" if crouching else &"walk")
	move_and_slide()


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
func play(anim_name: StringName) -> void:
	anim.play(anim_name)


func play_emote(anim_name: StringName) -> void:
	busy = true
	anim.play(anim_name)
	_busy_left = _clip_length(anim_name)
	if anim_name == &"shove":
		# the bag connects on the 4th frame of 6
		shove_hit.emit()
	if anim_name == &"demand_seat":
		seat_demanded.emit()


func set_crouching(value: bool) -> void:
	if value == crouching:
		return
	crouching = value
	busy = true
	var clip := &"crouch_down" if value else &"stand_up"
	anim.play(clip)
	_busy_left = _clip_length(clip)


func sit_down() -> void:
	if sitting or crouching:
		return
	sitting = true
	_sit_time = 0.0
	busy = true
	anim.play(&"sit_down")
	_busy_left = _clip_length(&"sit_down")


func stand_up() -> void:
	if not sitting:
		return
	sitting = false
	_sit_time = 0.0
	busy = true
	anim.play(&"stand_up")
	_busy_left = _clip_length(&"stand_up")


func pick_up() -> void:
	if not crouching:
		set_crouching(true)
	play_emote(&"crouch_pick_up")


# --------------------------------------------------------------------------
# animation selection
# --------------------------------------------------------------------------
func _clip_length(anim_name: StringName) -> float:
	var frames := anim.sprite_frames.get_frame_count(anim_name)
	var fps := anim.sprite_frames.get_animation_speed(anim_name)
	return float(frames) / maxf(fps, 1.0)


func _play_idle() -> void:
	play(&"crouch_idle" if crouching else &"idle_suspicious")


func _resume_base() -> void:
	if sitting:
		play(&"sit_side_idle" if facing == "side" else &"sit_front_idle")
	elif crouching:
		play(&"crouch_idle")
	else:
		play(&"idle_suspicious")
