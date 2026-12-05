extends SceneTree
## Headless validation of every character asset.
##   godot --headless --path . --script tools/check_frames.gd

const CHARACTERS := {
	"student": {
		"tres": "res://assets/characters/student/student_frames.tres",
		"scene": "res://assets/characters/student/student.tscn",
		"frames": 126,
		"anims": 27,
		"probe": &"walk_side",
		"idle": &"idle",
	},
	"grandmother": {
		"tres": "res://assets/characters/grandmother/grandmother_frames.tres",
		"scene": "res://assets/characters/grandmother/grandmother.tscn",
		"frames": 93,
		"anims": 21,
		"probe": &"shove",
		"idle": &"idle_suspicious",
	},
	"schoolboy": {
		"tres": "res://assets/characters/schoolboy/schoolboy_frames.tres",
		"scene": "res://assets/characters/schoolboy/schoolboy.tscn",
		"frames": 90,
		"anims": 20,
		"probe": &"volume_max",
		"idle": &"idle_bob",
	},
	"toddler": {
		"tres": "res://assets/characters/toddler/toddler_frames.tres",
		"scene": "res://assets/characters/toddler/toddler.tscn",
		"frames": 84,
		"anims": 18,
		"probe": &"cry_loud",
		"idle": &"idle_sniffle",
	},
	"commuter": {
		"tres": "res://assets/characters/commuter/commuter_frames.tres",
		"scene": "res://assets/characters/commuter/commuter.tscn",
		"frames": 80,
		"anims": 19,
		"probe": &"walk",
		"idle": &"idle_phone",
	},
	# 64 x 64 backup set: same rows, 1.6x nearest upscale in a square frame
	"student64": {
		"tres": "res://assets/characters64/student/student_frames.tres",
		"scene": "res://assets/characters64/student/student.tscn",
		"frames": 126, "anims": 27, "probe": &"walk_side", "idle": &"idle",
		"cw": 64, "ch": 64,
	},
	"grandmother64": {
		"tres": "res://assets/characters64/grandmother/grandmother_frames.tres",
		"scene": "res://assets/characters64/grandmother/grandmother.tscn",
		"frames": 93, "anims": 21, "probe": &"shove", "idle": &"idle_suspicious",
		"cw": 64, "ch": 64,
	},
	"schoolboy64": {
		"tres": "res://assets/characters64/schoolboy/schoolboy_frames.tres",
		"scene": "res://assets/characters64/schoolboy/schoolboy.tscn",
		"frames": 90, "anims": 20, "probe": &"volume_max", "idle": &"idle_bob",
		"cw": 64, "ch": 64,
	},
	"toddler64": {
		"tres": "res://assets/characters64/toddler/toddler_frames.tres",
		"scene": "res://assets/characters64/toddler/toddler.tscn",
		"frames": 84, "anims": 18, "probe": &"cry_loud", "idle": &"idle_sniffle",
		"cw": 64, "ch": 64,
	},
	"commuter64": {
		"tres": "res://assets/characters64/commuter/commuter_frames.tres",
		"scene": "res://assets/characters64/commuter/commuter.tscn",
		"frames": 80, "anims": 19, "probe": &"walk", "idle": &"idle_phone",
		"cw": 64, "ch": 64,
	},
}

var _nodes: Array = []
var _frame := 0
var _ok := true
var _loud_hits := 0
var _loud_nodes := 0
var _cries := 0
var _cry_nodes := 0
var _elapsed := 0.0
var _phase2 := false


func _initialize() -> void:
	for who in CHARACTERS:
		var cfg: Dictionary = CHARACTERS[who]
		if not _check_character(who, cfg):
			_ok = false


func _check_character(who: String, cfg: Dictionary) -> bool:
	var ok := true
	var sf := load(cfg["tres"]) as SpriteFrames
	if sf == null:
		print("FAIL: ", who, " SpriteFrames did not load")
		return false

	var names := sf.get_animation_names()
	var total := 0
	for n in names:
		total += sf.get_frame_count(n)
	print("%s: %d animations, %d frames" % [who, names.size(), total])
	if total != cfg["frames"]:
		print("  FAIL: expected %d frames" % cfg["frames"])
		ok = false
	if names.size() != cfg["anims"]:
		print("  FAIL: expected %d animations" % cfg["anims"])
		ok = false

	var bad := 0
	var cw: int = cfg.get("cw", 32)
	var ch: int = cfg.get("ch", 40)
	for n in names:
		for i in sf.get_frame_count(n):
			var t := sf.get_frame_texture(n, i)
			if not (t is AtlasTexture):
				bad += 1
				continue
			var at := t as AtlasTexture
			if at.region.size != Vector2(cw, ch) or at.get_size() != Vector2(cw, ch):
				print("  FAIL ", n, "[", i, "] region ", at.region)
				bad += 1
			if at.region.position.x != i * cw or int(at.region.position.y) % ch != 0:
				print("  FAIL ", n, "[", i, "] cell ", at.region.position)
				bad += 1
	if bad:
		ok = false
	print("  atlas cells ok: ", bad == 0,
		"  sheet: ", sf.get_frame_texture(names[0], 0).atlas.get_size(),
		"  probe ", cfg["probe"], " fps=", sf.get_animation_speed(cfg["probe"]),
		" loop=", sf.get_animation_loop(cfg["probe"]))

	var packed := load(cfg["scene"]) as PackedScene
	if packed == null:
		print("  FAIL: scene did not load")
		return false
	var node := packed.instantiate()
	root.add_child(node)
	_nodes.append(node)
	var spr := node.get_node("AnimatedSprite2D") as AnimatedSprite2D
	if node.has_signal("volume_max_hit"):
		node.connect("volume_max_hit", func() -> void: _loud_hits += 1)
		_loud_nodes += 1
	if node.has_signal("cry_started"):
		node.connect("cry_started", func() -> void: _cries += 1)
		_cry_nodes += 1
	print("  scene: ", node.name, "  frames=", spr.sprite_frames != null,
		"  offset=", spr.offset, "  frame=", spr.sprite_frames.get_frame_texture(
			spr.animation, 0).get_size())
	return ok


func _process(delta: float) -> bool:
	_frame += 1
	_elapsed += delta
	if _frame == 1:
		for node in _nodes:
			node.call("play_emote", &"sit_down")
			node.call("stand_up")
			node.call("play", CHARACTERS[node.name.to_lower()]["idle"])
			if node.has_method("attack"):
				node.call("attack")
			if node.has_method("start_cry"):
				node.call("start_cry")
		print("state calls ran on ", _nodes.size(), " characters")
		return false
	if not _phase2 and _elapsed > 1.4:
		_phase2 = true
		for node in _nodes:
			node.call("set_crouching", true)
		return false
	if _elapsed < 2.4:
		return false
	if _cries != _cry_nodes:
		print("FAIL: cry_started fired ", _cries, " times (expected ", _cry_nodes, ")")
		_ok = false
	if _loud_hits != _loud_nodes:
		print("FAIL: volume_max_hit fired ", _loud_hits, " times (expected ",
			_loud_nodes, ")")
		_ok = false
	for node in _nodes:
		var spr := node.get_node("AnimatedSprite2D") as AnimatedSprite2D
		var busy: bool = node.get("busy") if node.get("busy") != null else false
		print("  ", node.name, " settled on ", spr.animation,
			" frame ", spr.frame, " busy=", busy)
		if spr.sprite_frames.get_animation_speed(spr.animation) <= 0.0:
			_ok = false
	print("OK" if _ok else "PROBLEMS")
	return true
