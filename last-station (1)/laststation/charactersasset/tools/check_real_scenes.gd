extends SceneTree

# Instantiates every realistic character scene, lets it run _ready, then checks
# that the sprites are wired and every clip plus the signature exists.

const CHARACTERS := {
	"student": "idle_phone",
	"commuter": "read_paper",
	"grandmother": "shove",
	"schoolboy": "volume_max",
	"toddler": "cry",
	"player": "use_powerbank",
	"crowd": "annoyed",
}

func _initialize() -> void:
	var problems := 0
	for character in CHARACTERS:
		var path := "res://assets/characters_real/%s/%s.tscn" % [character, character]
		var packed := load(path) as PackedScene
		if packed == null:
			print("FAIL: %s did not load" % path)
			problems += 1
			continue
		var node := packed.instantiate()
		root.add_child(node)
		var sprite := node.get_node_or_null("AnimatedSprite2D") as AnimatedSprite2D
		if sprite == null or sprite.sprite_frames == null:
			print("FAIL: %s has no AnimatedSprite2D" % character)
			problems += 1
		else:
			var sf := sprite.sprite_frames
			var missing: Array[String] = []
			for clip in ["idle", "walk_side", "walk_side_left", CHARACTERS[character]]:
				if not sf.has_animation(clip):
					missing.append(clip)
			var sig: StringName = node.signature_action
			if not sf.has_animation(sig):
				missing.append(String(sig))
			if not missing.is_empty():
				problems += 1
				print("FAIL: %s missing %s" % [character, missing])
			else:
				print("%-12s clips ok  idle frame %s  signature %s  flip %s"
					% [character, sf.get_frame_texture("idle", 0) != null,
						sig, sprite.flip_h])
		node.free()
	print("real scenes: %d checked, problems %d" % [CHARACTERS.size(), problems])
	print("OK" if problems == 0 else "PROBLEMS")
	quit()
