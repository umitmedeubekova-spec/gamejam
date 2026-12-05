extends Node2D
## Visual state controller. The parent NPC owns gameplay, physics, and the aura.

enum State { IDLE, WALK, SIT, CRY }

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

var _state: State = State.IDLE
var _facing: StringName = &"front"
var _seated := false
var _one_shot: StringName = &""


func _ready() -> void:
	sprite.animation_finished.connect(_on_animation_finished)
	_refresh()


func set_state(next_state: State) -> void:
	_state = next_state
	if next_state != State.CRY:
		_seated = next_state == State.SIT
	_refresh()


func set_direction(direction: Vector2) -> void:
	if direction.is_zero_approx():
		return
	if absf(direction.x) > absf(direction.y):
		_facing = &"left" if direction.x < 0.0 else &"right"
	else:
		_facing = &"back" if direction.y < 0.0 else &"front"
	_refresh()


func update_motion(velocity: Vector2) -> void:
	# An NPC may call this every physics frame while it is seated or crying.
	if _state == State.IDLE or _state == State.WALK:
		_state = State.IDLE if velocity.is_zero_approx() else State.WALK
	set_direction(velocity)
	_refresh()


func set_crying(seated: bool = false) -> void:
	_seated = seated
	set_state(State.CRY)


func play_calm_down() -> void:
	if _state != State.CRY:
		return
	# The front-facing one-shot is drawn standing. A seated NPC settles in place.
	set_state(State.SIT if _seated else State.IDLE)
	if not _seated:
		_facing = &"front"
		_play_once(&"calm_down")


func play_pushed() -> void:
	# This contact reaction is for a passenger on their feet.
	if not _seated:
		_play_once(&"pushed")


func _play_once(animation: StringName) -> void:
	if not is_node_ready() or _one_shot == animation:
		return
	_one_shot = animation
	sprite.play(animation)
	sprite.set_frame_and_progress(0, 0.0)


func _refresh() -> void:
	if not is_node_ready() or _one_shot != &"":
		return
	var animation: StringName
	match _state:
		State.WALK:
			animation = StringName("walk_" + String(_facing))
		State.SIT:
			animation = &"sit_back" if _facing == &"back" else &"sit_front"
		State.CRY:
			animation = &"cry_sit" if _seated else &"cry_stand"
		_:
			animation = StringName("idle_" + String(_facing))
	if sprite.animation != animation or not sprite.is_playing():
		sprite.play(animation)


func _on_animation_finished() -> void:
	_one_shot = &""
	_refresh()
