extends CharacterBody2D
## The toddler: two thirds the height of everyone else, twice the volume.
##
## Frames are 32x40 with the feet on the bottom edge, AnimatedSprite2D is
## offset (0, -20) so this node's origin sits on the floor under him.
## His cry is the noise threat: start_cry() loops cry_loud until it is stopped,
## and every cry_loud / crouch_cry / sit_cry_loud clip emits cry_started.

signal cry_started              ## the noise threat began
signal cry_stopped              ## he finally calmed down
signal hiccup_hit               ## a hiccup landed (comedic nudge)

const CRY_STAND := &"cry_loud"
const CRY_CROUCH := &"crouch_cry"
const CRY_SIT := &"sit_cry_loud"
const IDLE := &"idle_sniffle"
const WALK := &"waddle"

@export var walk_speed: float = 26.0     ## short wobbly steps
@export var sleep_after: float = 8.0     ## quiet seconds until sit_sleep

const EMOTE_KEYS := {
	KEY_E: &"cry",                   # the loud noise threat
	KEY_R: &"tantrum",
	KEY_T: &"hiccup",
	KEY_F: &"calm_peek",
	KEY_G: &"scared_hold",
	KEY_Q: &"earthquake_react",
	KEY_B: &"blackout_react",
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
var crying: bool = false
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
	if not EMOTE_KEYS.has(key.keycode):
		return
	var clip: StringName = EMOTE_KEYS[key.keycode]
	if clip == &"cry":
		if crying:
			stop_cry()
		else:
			start_cry()
		return
	if busy:
		return
	if clip == &"sit_sleep":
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

	if crying:
		if dir != Vector2.ZERO:                  # waddling away calms him down
			stop_cry()
		else:
			velocity = Vector2.ZERO
			move_and_slide()
			return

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
	crying = false
	anim.play(anim_name)
	_busy_left = _clip_length(anim_name)
	if anim_name == &"hiccup":
		hiccup_hit.emit()


## The noise threat: loops the matching cry clip until stop_cry().
func start_cry() -> void:
	crying = true
	busy = false
	anim.play(_cry_clip())
	cry_started.emit()


func stop_cry() -> void:
	if not crying:
		return
	crying = false
	cry_stopped.emit()
	_resume_base()


func set_crouching(value: bool) -> void:
	if value == crouching:
		return
	crouching = value
	crying = false
	var clip := &"crouch_down" if value else &"stand_up"
	busy = true
	anim.play(clip)
	_busy_left = _clip_length(clip)


func sit_down() -> void:
	if sitting or crouching:
		return
	sitting = true
	_sit_time = 0.0
	crying = false
	busy = true
	anim.play(&"sit_down")
	_busy_left = _clip_length(&"sit_down")


func stand_up() -> void:
	if not sitting:
		return
	sitting = false
	crying = false
	_sit_time = 0.0
	busy = true
	anim.play(&"stand_up")
	_busy_left = _clip_length(&"stand_up")


## Throw himself on the floor: not movement, but the loudest tantrum.
func tantrum() -> void:
	crying = false
	play_emote(&"tantrum")


# --------------------------------------------------------------------------
# animation selection
# --------------------------------------------------------------------------
func _cry_clip() -> StringName:
	if sitting:
		return CRY_SIT
	if crouching:
		return CRY_CROUCH
	return CRY_STAND


func _clip_length(anim_name: StringName) -> float:
	var frames := anim.sprite_frames.get_frame_count(anim_name)
	var fps := anim.sprite_frames.get_animation_speed(anim_name)
	return float(frames) / maxf(fps, 1.0)


func _resume_base() -> void:
	if crying:
		anim.play(_cry_clip())
	elif sitting:
		_sit_time = 0.0
		play(&"sit_side_idle" if facing == "side" else &"sit_front_idle")
	elif crouching:
		play(&"crouch_idle")
	else:
		play(IDLE)
