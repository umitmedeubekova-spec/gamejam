extends CharacterBody2D
## Generic Almaty commuter (variant C: the newspaper man).
##
## Frames are 32x40 with the feet on the bottom edge, AnimatedSprite2D is
## offset (0, -20) so this node's origin sits on the floor under him.
## The crowd filler: every clip is quiet and self-contained, so a carriage full
## of these reads as a calm background until something else happens.

signal annoyed_puff                 ## he exhaled at the noise around him

const IDLE := &"idle_phone"
const WALK := &"walk"

@export var walk_speed: float = 40.0
@export var sleep_after: float = 12.0    ## quiet seconds until sit_sleep

const EMOTE_KEYS := {
	KEY_E: &"idle_yawn",
	KEY_R: &"annoyed",
	KEY_T: &"scared_hold",
	KEY_F: &"flashlight",
	KEY_Q: &"earthquake_react",
	KEY_B: &"flashlight",
	KEY_Z: &"sit_read",
	KEY_X: &"sit_sleep",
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
var busy: bool = false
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
	if not key.pressed or key.echo or busy:
		return
	if not EMOTE_KEYS.has(key.keycode):
		return
	var clip: StringName = EMOTE_KEYS[key.keycode]
	if clip in [&"sit_read", &"sit_sleep"]:
		if sitting:
			play_emote(clip)
		return
	play_emote(clip)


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
		if absf(dir.x) > 0.5:
			anim.flip_h = dir.x < 0.0
			facing = "side"
		if dir != Vector2.ZERO:
			stand_up()
		elif _sit_time > sleep_after and anim.animation != &"sit_sleep":
			play(&"sit_sleep")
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
		play(&"crouch_idle" if crouching else IDLE)
		move_and_slide()
		return

	if absf(dir.x) > 0.5:
		anim.flip_h = dir.x < 0.0
		facing = "side"
	else:
		anim.flip_h = false
		facing = "down" if dir.y > 0.0 else "up"

	velocity = dir * walk_speed
	play(&"crouch_idle" if crouching else WALK)
	move_and_slide()


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
func play(anim_name: StringName) -> void:
	anim.play(anim_name)


## Play a single clip once, then return to the base state.
func play_emote(anim_name: StringName) -> void:
	busy = true
	anim.play(anim_name)
	_busy_left = _clip_length(anim_name)
	if anim_name == &"annoyed" or anim_name == &"sit_annoyed":
		annoyed_puff.emit()


## Jump straight to the blackout reaction (phone flashlight up).
func flashlight() -> void:
	if sitting:
		play_emote(&"sit_flashlight")
	else:
		play_emote(&"flashlight")


func set_crouching(value: bool) -> void:
	if value == crouching:
		return
	crouching = value
	var clip := &"crouch_down" if value else &"stand_up"
	busy = true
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


# --------------------------------------------------------------------------
# animation selection
# --------------------------------------------------------------------------
func _clip_length(anim_name: StringName) -> float:
	var frames := anim.sprite_frames.get_frame_count(anim_name)
	var fps := anim.sprite_frames.get_animation_speed(anim_name)
	return float(frames) / maxf(fps, 1.0)


func _resume_base() -> void:
	if sitting:
		_sit_time = 0.0
		play(&"sit_phone")
	elif crouching:
		play(&"crouch_idle")
	else:
		play(IDLE)
