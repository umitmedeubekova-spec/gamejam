extends CharacterBody2D
## Controller for the exhausted Kazakh student (Almaty metro, rush hour).
##
## Frames are 32x40 with the feet on the bottom edge of the frame, and the
## AnimatedSprite2D is offset by (0, -20), so this node's origin sits on the
## floor right under the character. Drop the scene in and every animation in
## player_frames.tres is driven from here; you can also call the public
## methods from your own state machine.

signal run_ended(kind: StringName)   ## victory_exit / meltdown_lose finished
signal seat_offered                  ## sit_offer_seat finished

@export var walk_speed: float = 55.0
@export var crouch_speed: float = 26.0
@export var dash_speed: float = 110.0
@export var sleep_after: float = 8.0     ## seconds seated until sit_sleep

const EMOTE_KEYS := {
	KEY_E: &"eat_chocolate",
	KEY_P: &"use_powerbank",
	KEY_F: &"headphones_failing",
	KEY_H: &"hurt",
	KEY_Q: &"earthquake_react",
	KEY_B: &"blackout_react",
	KEY_V: &"victory_exit",
	KEY_M: &"meltdown_lose",
	KEY_O: &"sit_offer_seat",
}

const DEFAULT_ACTIONS := {
	"move_left": [KEY_A, KEY_LEFT],
	"move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP],
	"move_down": [KEY_S, KEY_DOWN],
	"crouch": [KEY_C],
	"dash": [KEY_SHIFT, KEY_X],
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


# --------------------------------------------------------------------------
# input
# --------------------------------------------------------------------------
func _register_actions() -> void:
	# Keeps the asset plug-and-play: no project input map edits required.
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


# --------------------------------------------------------------------------
# movement / state
# --------------------------------------------------------------------------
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
		_play_idle()
		move_and_slide()
		return

	_update_facing(dir)
	var speed := walk_speed
	if crouching:
		speed = crouch_speed
	elif Input.is_action_pressed("dash"):
		speed = dash_speed
	velocity = dir * speed
	_play_walk()
	move_and_slide()


func _update_facing(dir: Vector2) -> void:
	if absf(dir.x) > absf(dir.y):
		facing = "side"
		anim.flip_h = dir.x < 0.0
	else:
		facing = "down" if dir.y > 0.0 else "up"
		anim.flip_h = false


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
func play(anim_name: StringName) -> void:
	anim.play(anim_name)


func play_emote(anim_name: StringName) -> void:
	busy = true
	anim.play(anim_name)
	var frames := anim.sprite_frames.get_frame_count(anim_name)
	var fps := anim.sprite_frames.get_animation_speed(anim_name)
	_busy_left = float(frames) / maxf(fps, 1.0)
	# this clip leaves the bench: the student is on his feet again
	if anim_name == &"sit_offer_seat":
		sitting = false
		seat_offered.emit()


func set_crouching(value: bool) -> void:
	if value == crouching:
		return
	crouching = value
	busy = true
	anim.play(&"crouch_down" if value else &"stand_up")
	_busy_left = 4.0 / maxf(anim.sprite_frames.get_animation_speed(
		&"crouch_down" if value else &"stand_up"), 1.0)


func sit_down() -> void:
	if sitting or crouching:
		return
	sitting = true
	_sit_time = 0.0
	busy = true
	anim.play(&"sit_down")
	_busy_left = 4.0 / maxf(anim.sprite_frames.get_animation_speed(&"sit_down"), 1.0)


func stand_up() -> void:
	if not sitting:
		return
	sitting = false
	_sit_time = 0.0
	busy = true
	anim.play(&"stand_up")
	_busy_left = 4.0 / maxf(anim.sprite_frames.get_animation_speed(&"stand_up"), 1.0)


func end_run(kind: StringName) -> void:
	play_emote(kind)
	run_ended.emit(kind)


# --------------------------------------------------------------------------
# animation selection
# --------------------------------------------------------------------------
func _play_idle() -> void:
	if crouching:
		play(&"crouch_idle")
	else:
		play(&"idle")


func _play_walk() -> void:
	var track: StringName = &"walk_down"
	if crouching:
		track = &"crouch_walk_side" if facing == "side" else &"crouch_walk_down"
	elif facing == "side":
		track = &"walk_side"
	elif facing == "up":
		track = &"walk_up"
	play(track)


func _resume_base() -> void:
	if sitting:
		play(&"sit_side_idle" if facing == "side" else &"sit_front_idle")
	else:
		_play_idle()
