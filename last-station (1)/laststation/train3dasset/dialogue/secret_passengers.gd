extends RefCounted
## The cameos use the reserved crowd pool and stay outside the ordinary AI.

const NOTEBOOK_FRAMES := preload("res://assets/characters/notebook_passenger/notebook_passenger_frames.tres")
const MYSTERIOUS_FRAMES := preload("res://assets/characters/mysterious_passenger/mysterious_passenger_frames.tres")
const NOTEBOOK_ID := "secret_notebook"
const MYSTERIOUS_ID := "secret_mysterious"
const NOTEBOOK_NEAR := 1.85
const MYSTERIOUS_NEAR := 2.7
const NOTEBOOK_LINGER := 12.0
const MYSTERIOUS_LINES := [
	"Ты ведь знаешь, чем закончится эта поездка?",
	"Интересно, сколько ещё ты выдержишь.",
	"Не выходи на следующей станции.",
]

var notebook_chance := 0.55
var mysterious_chance := 0.24
var _rng := RandomNumberGenerator.new()
var _crowd: CrowdSpawner
var _train: Node3D
var _player: Node3D
var _notebook: CrowdNPC
var _mysterious: CrowdNPC
var _notebook_seen := false
var _repeat_line_pending := false
var _notebook_left := 0.0
var _mysterious_seen := false
var _mysterious_line := ""


func setup(crowd: CrowdSpawner, train: Node3D, player: Node3D) -> void:
	_crowd = crowd
	_train = train
	_player = player
	_rng.randomize()


func begin_leg() -> void:
	clear(true)
	if SaveGame.tutorial_active or not _crowd.population_enabled:
		return
	if _rng.randf() < notebook_chance:
		_notebook = _spawn_notebook()
	if _rng.randf() < mysterious_chance:
		_mysterious = _spawn_mysterious()


func _spawn_notebook() -> CrowdNPC:
	var npc := _crowd.claim_secret_npc()
	if npc == null:
		return null
	var seat := _crowd.reserve_secret_seat(npc)
	if seat.is_empty():
		_crowd.release_secret_npc(npc)
		return null
	var feet: Vector3 = seat["sit"]
	# The authored seated pose puts the hip fourteen pixels above the soles.
	feet.y = float(seat.get("surface_y", feet.y + 0.4)) - 14.0 * _crowd.sprite_pixel_size
	_pose(npc, &"notebook_passenger", NOTEBOOK_FRAMES, &"write_front", _train.to_local(feet))
	return npc


func _spawn_mysterious() -> CrowdNPC:
	# These are aisle spots near the rear end of the last carriage.
	for z: float in [-35.8, -37.1, -34.4]:
		var point := Vector3(-0.4, _crowd.floor_y, z)
		var beside_notebook := is_instance_valid(_notebook) and absf(_notebook.position.z - z) < 1.5
		if beside_notebook or absf(_train.to_local(_player.global_position).z - z) < 4.0 \
				or not _crowd.is_secret_spot_clear(_train.to_global(point)):
			continue
		var npc := _crowd.claim_secret_npc()
		if npc != null:
			_pose(npc, &"mysterious_passenger", MYSTERIOUS_FRAMES, &"idle_front", point)
		return npc
	return null


func _pose(npc: CrowdNPC, type: StringName, frames: SpriteFrames, clip: StringName,
		local_feet: Vector3) -> void:
	npc.npc_type = type
	npc.reparent(_train, false)
	npc.position = local_feet
	npc.sprite.material_override = null
	npc.sprite.sprite_frames = frames
	npc.sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	npc.sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	npc.sprite.play(clip)


func step(delta: float, aboard: bool) -> void:
	if is_instance_valid(_notebook):
		_step_notebook(delta, aboard)
	if aboard and is_instance_valid(_mysterious):
		_step_mysterious()


func _step_mysterious() -> void:
	var offset := _player.global_position - _mysterious.global_position
	if offset.length() > 8.0:
		return
	var direction := &"idle_front"
	if absf(offset.z) > 0.28:
		direction = &"idle_left" if offset.z > 0.0 else &"idle_right"
	if _mysterious.sprite.animation != direction:
		_mysterious.sprite.play(direction)
	if offset.length() <= MYSTERIOUS_NEAR:
		if not _mysterious_seen:
			_mysterious_seen = true
			_mysterious_line = MYSTERIOUS_LINES[_rng.randi_range(0, MYSTERIOUS_LINES.size() - 1)]
			Dialogue.unlock_secret_achievement(MYSTERIOUS_ID)
		if not _mysterious_line.is_empty() and Dialogue.secret_passenger_line(_mysterious, _mysterious_line):
			_mysterious_line = ""


func _step_notebook(delta: float, aboard: bool) -> void:
	var distance := _player.global_position.distance_to(_notebook.global_position)
	if not _notebook_seen:
		if not aboard or distance > NOTEBOOK_NEAR:
			return
		_notebook_seen = true
		_notebook_left = NOTEBOOK_LINGER
		_repeat_line_pending = SaveGame.story_has_achievement(NOTEBOOK_ID)
		_notebook.sprite.play(&"close_front")
		Dialogue.unlock_secret_achievement(NOTEBOOK_ID)
	if _notebook.sprite.animation == &"close_front" and not _notebook.sprite.is_playing():
		_notebook.sprite.play(&"closed_front")
	if _repeat_line_pending and aboard and distance <= MYSTERIOUS_NEAR \
			and _notebook.sprite.animation == &"closed_front":
		if Dialogue.secret_passenger_line(_notebook, "Мы уже встречались"):
			_repeat_line_pending = false
	_notebook_left -= delta
	if _notebook_left <= 0.0 or (_notebook_left < NOTEBOOK_LINGER - 3.0 and distance > 3.8):
		_remove_notebook(true)


func _remove_notebook(notify: bool) -> void:
	if is_instance_valid(_notebook):
		_crowd.release_secret_npc(_notebook)
		_notebook = null
		if notify and _notebook_seen:
			Dialogue.notify_notebook_disappeared()
	_notebook_seen = false
	_repeat_line_pending = false


func clear(notify := false) -> void:
	_remove_notebook(notify)
	if is_instance_valid(_mysterious):
		_crowd.release_secret_npc(_mysterious)
		_mysterious = null
	_mysterious_seen = false
	_mysterious_line = ""
