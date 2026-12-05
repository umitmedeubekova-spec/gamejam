extends SceneTree

# Validates the shipped loudboy assets in-engine: the SpriteFrames resource has
# the exact 14 clip names and frame counts, every region is one 64 x 64 cell,
# the scene loads, and the AnimatedSprite2D pivot offset is the documented one.

const EXPECTED := {
	"idle_front": 4, "idle_back": 4,
	"walk_front": 6, "walk_back": 6,
	"run_front": 6, "run_back": 6,
	"sit_front": 3, "sit_back": 3,
	"volume_front": 4, "volume_back": 4,
	"shout_front": 3, "shout_back": 3,
	"shove_front": 3, "shove_back": 3,
}


func _initialize() -> void:
	var problems := 0
	var sf := load("res://assets/characters_real/loudboy/loudboy_frames.tres") as SpriteFrames
	if sf == null:
		print("FAIL: SpriteFrames did not load")
		quit(1)
		return
	var names := sf.get_animation_names()
	if names.size() != EXPECTED.size():
		print("FAIL: %d animations, expected %d" % [names.size(), EXPECTED.size()])
		problems += 1
	var total := 0
	var sheet := Vector2.ZERO
	for n in names:
		if not EXPECTED.has(n):
			print("FAIL: unexpected clip %s" % n)
			problems += 1
			continue
		var count := sf.get_frame_count(n)
		total += count
		if count != EXPECTED[n]:
			print("FAIL: %s has %d frames, expected %d" % [n, count, EXPECTED[n]])
			problems += 1
		for i in count:
			var t := sf.get_frame_texture(n, i) as AtlasTexture
			if t == null:
				print("FAIL: %s/%d is not an AtlasTexture" % [n, i])
				problems += 1
				continue
			if t.region.size != Vector2(64, 64):
				print("FAIL: %s/%d region size %s" % [n, i, t.region.size])
				problems += 1
			sheet = t.atlas.get_size()
			if t.region.position.x + 64.0 > sheet.x or t.region.position.y + 64.0 > sheet.y:
				print("FAIL: %s/%d outside the sheet" % [n, i])
				problems += 1
	var packed := load("res://assets/characters_real/loudboy/loudboy.tscn") as PackedScene
	if packed == null:
		print("FAIL: scene did not load")
		problems += 1
	else:
		var root := packed.instantiate()
		var anim := root.get_node_or_null("AnimatedSprite2D") as AnimatedSprite2D
		if anim == null or anim.sprite_frames != sf:
			print("FAIL: AnimatedSprite2D missing or not using the SpriteFrames")
			problems += 1
		elif anim.offset != Vector2(0, -32):
			print("FAIL: pivot offset %s, expected (0, -32)" % anim.offset)
			problems += 1
		root.free()
	print("loudboy: %d animations, %d frames, sheet %s, problems %d"
		% [names.size(), total, sheet, problems])
	print("OK" if problems == 0 else "PROBLEMS")
	quit(0 if problems == 0 else 1)
