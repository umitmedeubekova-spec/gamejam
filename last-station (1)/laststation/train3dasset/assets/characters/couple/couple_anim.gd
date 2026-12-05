extends Node2D
## Visual controls for the pair. The NPC owns aura, blocking and movement.

enum State { IDLE, WALK, GLANCE, SIT, SMUG }

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

var _state: State = State.IDLE
var _facing: StringName = &"front"
var _shoved := false


func _ready() -> void:
	sprite.animation_finished.connect(_on_animation_finished)
	_refresh()


func set_state(next_state: State) -> void:
	_state = next_state
	_refresh()


func set_direction(direction: Vector2) -> void:
	_update_facing(direction)
	_refresh()


func update_motion(velocity: Vector2) -> void:
	if _state == State.IDLE or _state == State.WALK:
		_state = State.IDLE if velocity.is_zero_approx() else State.WALK
	_update_facing(velocity)
	_refresh()


func play_shoved() -> void:
	if not is_node_ready() or _shoved or _state == State.SIT or _state == State.SMUG:
		return
	_shoved = true
	sprite.play(StringName("shoved_" + String(_facing)))
	sprite.set_frame_and_progress(0, 0.0)


func _update_facing(direction: Vector2) -> void:
	if direction.is_zero_approx():
		return
	if absf(direction.x) > absf(direction.y):
		_facing = &"left" if direction.x < 0.0 else &"right"
	else:
		_facing = &"back" if direction.y < 0.0 else &"front"


func _refresh() -> void:
	if not is_node_ready() or _shoved:
		return
	var animation: StringName
	match _state:
		State.WALK:
			animation = StringName("walk_" + String(_facing))
		State.GLANCE:
			animation = StringName("glance_" + String(_facing))
		State.SIT:
			animation = &"sit_back" if _facing == &"back" else &"sit_front"
		State.SMUG:
			animation = &"smug_front"
		_:
			animation = StringName("idle_" + String(_facing))
	if sprite.animation != animation or not sprite.is_playing():
		sprite.play(animation)


func _on_animation_finished() -> void:
	_shoved = false
	_refresh()
