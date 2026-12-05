extends CharacterBody2D
## The schoolboy with the giant bluetooth speaker: walks like the beat owns
## the carriage, and his speaker is the loudest thing in it.
##
## Frames are 32x40 with the feet on the bottom edge, AnimatedSprite2D is
## offset (0, -20) so this node's origin sits on the floor under him.
## Every animation in schoolboy_frames.tres is driven from here; the public
## methods can also be called from your own crowd/AI code.

signal volume_max_hit            ## speaker damage window opened (rings peak)
signal volume_max_done           ## volume_max finished
signal crouch_changed(is_crouching: bool)

const LOUD_CLIP := &"volume_max"     ## standing damage clip
const LOUD_SIT_CLIP := &"sit_volume_max"
const SIT_SIDE_CLIP := &"sit_side_idle"
const SIT_FRONT_CLIP := &"sit_front_idle"
const IDLE_CLIP := &"idle_bob"
const WALK_CLIP := &"walk_dance"

@export var walk_speed: float = 52.0      ## bouncy, faster than the others
@export var loud_damage_radius: float = 96.0

const EMOTE_KEYS := {
	KEY_E: &"attack",                 # boombox_up -> volume_max
	KEY_R: &"dance",
	KEY_T: &"smirk",
	KEY_F: &"startled",
	KEY_Q: &"earthquake_react",
	KEY_B: &"blackout_react",
	KEY_C: &"crouch_dance",
	KEY_X: &"crouch_hide",
	KEY_V: &"sit_volume_max",
	KEY_Z: &"sit_startled",
	KEY_G: &"sit_smirk",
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
var busy: bool = false           ## a one-shot clip (or clip chain) is playing
var _busy_left: float = 0.0
var _queue: Array[StringName] = []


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
		var clip: StringName = EMOTE_KEYS[key.keycode]
		if clip == &"attack":
			attack()
		elif clip in [LOUD_SIT_CLIP, &"sit_startled", &"sit_smirk"]:
			if sitting:
				play_emote(clip)
		elif clip in [&"crouch_dance", &"crouch_hide"]:
			if crouching:
				play_emote(clip)
		else:
			play_emote(clip)


func _physics_process(delta: float) -> void:
	if busy:
		velocity = Vector2.ZERO
		move_and_slide()
		_busy_left -= delta
		if _busy_left <= 0.0:
			_next_clip()
		return

	var dir := Vector2(
		Input.get_action_strength("move_right") - Input.get_action_strength("move_left"),
		Input.get_action_strength("move_down") - Input.get_action_strength("move_up"))
	if dir.length() > 1.0:
		dir = dir.normalized()

	if sitting:
		if absf(dir.x) > 0.5:
			anim.flip_h = dir.x < 0.0
			facing = "side"
		if dir != Vector2.ZERO:
			stand_up()
		else:
			_play_sit_idle()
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
	play(&"crouch_idle" if crouching else WALK_CLIP)
	move_and_slide()


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
func play(anim_name: StringName) -> void:
	anim.play(anim_name)


## Play a single clip once, then return to the base state.
func play_emote(anim_name: StringName) -> void:
	_start(anim_name)


## The loud attack: lift the speaker (telegraph), then blast at full volume.
func attack() -> void:
	if sitting:
		_start(LOUD_SIT_CLIP, [SIT_SIDE_CLIP if facing == "side" else SIT_FRONT_CLIP])
		return
	var blast := LOUD_CLIP if not crouching else &"crouch_idle"
	_start(&"boombox_up", [blast])


func set_crouching(value: bool) -> void:
	if value == crouching:
		return
	crouching = value
	crouch_changed.emit(value)
	var clip := &"crouch_down" if value else &"stand_up"
	_start(clip)


func sit_down() -> void:
	if sitting or crouching:
		return
	sitting = true
	_start(&"sit_down", [SIT_SIDE_CLIP if facing == "side" else SIT_FRONT_CLIP])


func stand_up() -> void:
	if not sitting:
		return
	sitting = false
	_start(&"stand_up")


# --------------------------------------------------------------------------
# clip plumbing
# --------------------------------------------------------------------------
func _start(clip: StringName, after: Array = []) -> void:
	busy = true
	anim.play(clip)
	_busy_left = _clip_length(clip)
	_queue.clear()
	for c in after:
		_queue.append(c)
	if clip == LOUD_CLIP or clip == LOUD_SIT_CLIP:
		volume_max_hit.emit()


func _next_clip() -> void:
	if _queue.is_empty():
		var was_loud := anim.animation == LOUD_CLIP or anim.animation == LOUD_SIT_CLIP
		busy = false
		if was_loud:
			volume_max_done.emit()
		_resume_base()
		return
	var nxt: StringName = _queue.pop_front()
	_start(nxt)


func _clip_length(anim_name: StringName) -> float:
	var frames := anim.sprite_frames.get_frame_count(anim_name)
	var fps := anim.sprite_frames.get_animation_speed(anim_name)
	return float(frames) / maxf(fps, 1.0)


# --------------------------------------------------------------------------
# animation selection
# --------------------------------------------------------------------------
func _play_sit_idle() -> void:
	play(SIT_SIDE_CLIP if facing == "side" else SIT_FRONT_CLIP)


func _play_idle() -> void:
	play(&"crouch_idle" if crouching else IDLE_CLIP)


func _resume_base() -> void:
	if sitting:
		_play_sit_idle()
	elif crouching:
		play(&"crouch_idle")
	else:
		play(IDLE_CLIP)
