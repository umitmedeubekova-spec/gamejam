extends AnimatedSprite2D


func close_notebook() -> void:
	var clip := String(animation)
	if clip.begins_with("write_"):
		play("close_" + clip.trim_prefix("write_"))


func _on_animation_finished() -> void:
	var clip := String(animation)
	if clip.begins_with("close_"):
		play("closed_" + clip.trim_prefix("close_"))
