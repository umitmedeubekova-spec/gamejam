extends CharacterBody2D
## Shared controller for the realistic 64x64 cast.
##
## Frames are 64x64 with the feet on the bottom edge, and the AnimatedSprite2D
## is offset by (0, -32), so this node's origin sits on the floor under the
## character. Only the side view exists so far: the sprite flips for the other
## direction, and the signature clip plays on `signature_action`.

@export var walk_speed: float = 60.0
@export var signature_action: StringName = &"idle_phone"
@export var signature_key: Key = KEY_E

@onready var anim: AnimatedSprite2D = $AnimatedSprite2D

var _busy_left: float = 0.0


func _ready() -> void:
	play_idle()


func play_idle() -> void:
	anim.flip_h = false
	_play(&"idle")


func play_walk(direction: float) -> void:
	if direction == 0.0:
		play_idle()
		return
	anim.flip_h = direction < 0.0
	_play(&"walk_side_left" if direction < 0.0 else &"walk_side")


func play_signature() -> void:
	if not anim.sprite_frames.has_animation(signature_action):
		return
	_play(signature_action)
	_busy_left = anim.sprite_frames.get_frame_count(signature_action) \
		/ maxf(0.01, anim.sprite_frames.get_animation_speed(signature_action))


func _play(name: StringName) -> void:
	if anim.animation != name:
		anim.play(name)


func _physics_process(delta: float) -> void:
	if Input.is_action_just_pressed("ui_accept"):
		play_signature()
	if _busy_left > 0.0:
		_busy_left -= delta
		velocity = Vector2.ZERO
		move_and_slide()
		return

	var x := Input.get_axis("ui_left", "ui_right")
	velocity = Vector2(x * walk_speed, 0.0)
	move_and_slide()
	play_walk(sign(x))
