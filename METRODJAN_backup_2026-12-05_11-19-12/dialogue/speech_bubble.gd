class_name SpeechBubble
extends Label3D
## Короткое облачко над обычным пассажиром: 2–3 секунды, без большой панели
## и без выбора ответа. Живёт как дочерний узел пассажира, поэтому едет вместе
## с ним и не отстаёт, пока NPC идёт по вагону.

const LIFETIME := 2.6
const FADE_TIME := 0.25
const RAISE := 2.1
const WIDTH := 480.0
const FONT_SIZE := 38
const PIXEL_SIZE := 0.0034

var _tween: Tween


static func spawn(host: Node3D, text: String, color: Color = Color("#F4EAD0")) -> SpeechBubble:
	var bubble := SpeechBubble.new()
	bubble.text = text
	bubble.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	bubble.no_depth_test = true
	bubble.font_size = FONT_SIZE
	bubble.pixel_size = PIXEL_SIZE
	bubble.outline_size = 16
	bubble.outline_modulate = Color(0.04, 0.033, 0.012, 0.95)
	bubble.modulate = color
	bubble.width = WIDTH
	bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bubble.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bubble.offset = Vector2(-WIDTH * 0.5, 0.0)
	bubble.position = Vector3(0.0, RAISE, 0.0)
	bubble.render_priority = 2
	bubble.outline_render_priority = 1
	host.add_child(bubble)
	bubble._fade_in()
	return bubble


func _fade_in() -> void:
	modulate.a = 0.0
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 1.0, 0.12)
	_tween.tween_interval(LIFETIME - FADE_TIME)
	_tween.tween_property(self, "modulate:a", 0.0, FADE_TIME)
	_tween.tween_callback(queue_free)


func dismiss() -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	queue_free()
