extends SceneTree

# Validates every realistic character: the SpriteFrames resource loads, each
# animation has frames, every region is a 64 x 64 cell, and the cell lies
# inside the sheet.

const CHARACTERS := ["student", "commuter", "grandmother", "schoolboy", "toddler", "player", "crowd"]

func _initialize() -> void:
	var problems := 0
	var grand_total := 0
	for character in CHARACTERS:
		var path := "res://assets/characters_real/%s/%s_frames.tres" % [character, character]
		var sf := load(path) as SpriteFrames
		if sf == null:
			print("FAIL: %s did not load" % path)
			problems += 1
			continue
		var names := sf.get_animation_names()
		var total := 0
		var bad := 0
		var sheet := Vector2.ZERO
		for n in names:
			var count := sf.get_frame_count(n)
			total += count
			if count == 0:
				print("  %s/%s: no frames" % [character, n])
				bad += 1
			for i in count:
				var t := sf.get_frame_texture(n, i) as AtlasTexture
				if t == null or t.region.size != Vector2(64, 64):
					bad += 1
					continue
				sheet = t.atlas.get_size()
				if t.region.position.x + 64.0 > sheet.x or t.region.position.y + 64.0 > sheet.y:
					bad += 1
		grand_total += total
		print("%-12s %d animations, %d frames, bad cells %d  sheet %s"
			% [character, names.size(), total, bad, sheet])
		problems += bad
	print("real cast: %d characters, %d frames, problems %d"
		% [CHARACTERS.size(), grand_total, problems])
	print("OK" if problems == 0 else "PROBLEMS")
	quit()
