class_name MetroPassage
extends CanvasLayer

## One persistent curtain covers the scene swap, including the first frame
## spent building the train's cutaway meshes.
signal finished
signal failed

var busy := false
var _curtain := ColorRect.new()
var _rumble := AudioStreamPlayer.new()
var _curtain_tween: Tween


func _ready() -> void:
	SaveGame.import_previous_user_data()
	layer = 100
	add_child(_curtain)
	_curtain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_curtain.color = Color.BLACK
	_curtain.hide()
	_rumble.stream = preload("res://audio/ambience.ogg")
	add_child(_rumble)


func _input(_event: InputEvent) -> void:
	if busy:
		get_viewport().set_input_as_handled()


func travel(path: String, camera: MenuCamera = null) -> void:
	if busy:
		return
	busy = true
	var error := ResourceLoader.load_threaded_request(path, "PackedScene")
	if error != OK:
		busy = false
		push_error("Cannot load %s: %s" % [path, error_string(error)])
		failed.emit()
		return
	_curtain.color.a = 0.0
	_curtain.show()
	if camera:
		_rumble.volume_db = -55.0
		_rumble.play()
		create_tween().tween_property(_rumble, "volume_db", -19.0, 3.8)
		camera.entered_darkness.connect(_fade.bind(1.0, 0.80), CONNECT_ONE_SHOT)
		await camera.play_descent()
	else:
		_fade(1.0, 0.42)
	if _curtain_tween.is_running():
		await _curtain_tween.finished
	while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await get_tree().process_frame
	var scene := ResourceLoader.load_threaded_get(path) as PackedScene
	var changed := scene != null and get_tree().change_scene_to_packed(scene) == OK
	if changed:
		await get_tree().scene_changed
	else:
		push_error("Cannot open " + path)
	if _rumble.playing:
		create_tween().tween_property(_rumble, "volume_db", -55.0, 0.75)
	_fade(0.0, 1.0)
	await _curtain_tween.finished
	_rumble.stop()
	_curtain.hide()
	busy = false
	finished.emit()
	if not changed:
		failed.emit()


func _fade(alpha: float, seconds: float) -> void:
	_curtain_tween = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_curtain_tween.tween_property(_curtain, "color:a", alpha, seconds)
