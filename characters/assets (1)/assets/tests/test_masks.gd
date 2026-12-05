extends SceneTree
## Verifies that every generated mask matches its atlas, uses exclusive RGB
## channels, covers every animation frame and never touches outlines, hair,
## shoes or accessories.  Run:
##   godot --headless --path . --script res://tests/test_masks.gd

const UNTOUCHED_COLORS := {
	"ink": Color(0.223529, 0.168627, 0.235294),          # #392B3C outline
	"shoe": Color(0.474510, 0.313725, 0.243137),         # #79503E leather / shoe
	"babushka_headscarf": Color(0.576471, 0.247059, 0.294118), # #933F4B headscarf
	"crowd_cap": Color(0.329412, 0.466667, 0.482353),    # #54777B knitted cap
	"student_headphones": Color(0.329412, 0.521569, 0.513725), # #548583
	"schoolboy_bag": Color(0.713725, 0.545098, 0.258824), # #B68B42 ochre backpack
	"couple_scarf": Color(0.831373, 0.666667, 0.325490), # #D4AA53 ochre scarf
}

var failures := 0
var checks := 0
var _physics_frames := 0
var _started := false
var _registry: MetroCharacterRegistry


func _initialize() -> void:
	print("=== Metro NPC Generator · test_masks ===")
	_registry = MetroCharacterRegistry.new()
	_registry.discover()
	physics_frame.connect(_on_physics_frame)


func _on_physics_frame() -> void:
	_physics_frames += 1
	if _started or _physics_frames < 2:
		return
	_started = true
	physics_frame.disconnect(_on_physics_frame)
	_run()
	print("--- %d checks, %d failures ---" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _run() -> void:
	for model_id in _registry.get_model_ids():
		_check_model(model_id)
	_check_import_settings()
	_check_project_filter()


func _check_model(model_id: StringName) -> void:
	var config := _registry.get_config(model_id)
	var mask_texture := config.load_mask()
	var atlas_texture := _registry.get_atlas(model_id)
	_check(mask_texture != null, "%s: mask exists" % model_id)
	_check(atlas_texture != null, "%s: atlas exists" % model_id)
	if mask_texture == null or atlas_texture == null:
		return
	_check(mask_texture.get_size() == atlas_texture.get_size(), "%s: mask size equals atlas size" % model_id)
	var mask_image := mask_texture.get_image()
	var atlas_image := atlas_texture.get_image()
	if mask_image == null or atlas_image == null:
		_check(false, "%s: mask/atlas image readable" % model_id)
		return
	mask_image.convert(Image.FORMAT_RGBA8)
	atlas_image.convert(Image.FORMAT_RGBA8)
	var mask_data := mask_image.get_data()
	var atlas_data := atlas_image.get_data()
	var pixels := mask_image.get_width() * mask_image.get_height()
	_check(mask_data.size() == pixels * 4, "%s: mask is an 8-bit RGB(A) image" % model_id)

	var skin := 0
	var upper := 0
	var lower := 0
	var overlap := 0
	var transparent_violations := 0
	var untouched_hits := 0
	var ink := UNTOUCHED_COLORS["ink"]
	var shoe := UNTOUCHED_COLORS["shoe"]
	var mask_by_index := PackedByteArray()
	mask_by_index.resize(pixels * 3)
	for index in pixels:
		var offset := index * 4
		var r := mask_data[offset]
		var g := mask_data[offset + 1]
		var b := mask_data[offset + 2]
		mask_by_index[index * 3] = r
		mask_by_index[index * 3 + 1] = g
		mask_by_index[index * 3 + 2] = b
		var channels := (1 if r > 0 else 0) + (1 if g > 0 else 0) + (1 if b > 0 else 0)
		if channels > 1:
			overlap += 1
		if r > 0:
			skin += 1
		elif g > 0:
			upper += 1
		elif b > 0:
			lower += 1
		if channels > 0 and atlas_data[offset + 3] == 0:
			transparent_violations += 1
		var source := Color8(atlas_data[offset], atlas_data[offset + 1], atlas_data[offset + 2])
		if channels > 0:
			if _color_close(source, ink) or _color_close(source, shoe):
				untouched_hits += 1
			if model_id == &"babushka" and _color_close(source, UNTOUCHED_COLORS["babushka_headscarf"]):
				untouched_hits += 1
			if model_id == &"crowd" and _color_close(source, UNTOUCHED_COLORS["crowd_cap"]):
				untouched_hits += 1
			if model_id == &"student" and _color_close(source, UNTOUCHED_COLORS["student_headphones"]):
				untouched_hits += 1
			if model_id == &"schoolboy" and _color_close(source, UNTOUCHED_COLORS["schoolboy_bag"]):
				untouched_hits += 1
			if model_id == &"couple" and _color_close(source, UNTOUCHED_COLORS["couple_scarf"]):
				untouched_hits += 1

	_check(overlap == 0, "%s: no pixel belongs to two mask channels" % model_id)
	_check(transparent_violations == 0, "%s: no transparent pixel is masked" % model_id)
	_check(untouched_hits == 0, "%s: outlines, shoes, hair and accessories stay outside the mask" % model_id)
	_check(skin > 200, "%s: skin channel has %d pixels" % [model_id, skin])
	_check(upper > 200, "%s: upper channel has %d pixels" % [model_id, upper])
	_check(lower > 50, "%s: lower channel has %d pixels" % [model_id, lower])
	print("    %s: skin=%d upper=%d lower=%d untouched=%d" % [model_id, skin, upper, lower, pixels - skin - upper - lower])

	# Every animation frame must contain mask data, so recolouring works for all
	# clips and directions, not just idle_front.
	var frames := config.load_frames()
	var cell := _registry.get_cell_size(model_id)
	var empty_frames := 0
	var frame_count := 0
	for animation in frames.get_animation_names():
		for frame_index in frames.get_frame_count(animation):
			var texture := frames.get_frame_texture(animation, frame_index)
			var atlas_texture_frame := texture as AtlasTexture
			if atlas_texture_frame == null:
				continue
			frame_count += 1
			var region := atlas_texture_frame.region
			var masked := 0
			var step := 4
			var y := int(region.position.y)
			while y < int(region.position.y + region.size.y):
				var x := int(region.position.x)
				while x < int(region.position.x + region.size.x):
					var pixel_index := y * mask_image.get_width() + x
					if mask_by_index[pixel_index * 3] or mask_by_index[pixel_index * 3 + 1] or mask_by_index[pixel_index * 3 + 2]:
						masked += 1
					x += step
				y += step
			if masked == 0:
				empty_frames += 1
	_check(frame_count > 0, "%s: frames inspected (%d)" % [model_id, frame_count])
	_check(empty_frames == 0, "%s: all %d frames contain recolourable pixels" % [model_id, frame_count])
	_check(cell.x == 64 and cell.y == 64, "%s: cell size is 64x64" % model_id)

	# Channel exclusivity really means independent appearance: an upper-only
	# pixel must not change when the skin colour changes.
	var upper_pixel := -1
	var skin_pixel := -1
	for index in pixels:
		if upper_pixel < 0 and mask_by_index[index * 3 + 1] > 0:
			upper_pixel = index
		if skin_pixel < 0 and mask_by_index[index * 3] > 0:
			skin_pixel = index
		if upper_pixel >= 0 and skin_pixel >= 0:
			break
	_check(upper_pixel >= 0 and skin_pixel >= 0, "%s: sample pixels for both channels" % model_id)
	if upper_pixel >= 0:
		_check(mask_by_index[upper_pixel * 3] == 0 and mask_by_index[upper_pixel * 3 + 2] == 0,
			"%s: upper-only pixel is not affected by skin or lower colours" % model_id)
	if skin_pixel >= 0:
		_check(mask_by_index[skin_pixel * 3 + 1] == 0 and mask_by_index[skin_pixel * 3 + 2] == 0,
			"%s: skin-only pixel is not affected by clothes colours" % model_id)


func _check_import_settings() -> void:
	for model_id in _registry.get_model_ids():
		var path := "res://addons/metro_npc_generator/masks/%s_mask.png.import" % model_id
		var text := FileAccess.get_file_as_string(path)
		_check(not text.is_empty(), "%s: mask .import exists" % model_id)
		_check(text.contains("mipmaps/generate=false"), "%s: mask mipmaps disabled" % model_id)
		_check(text.contains("compress/mode=0"), "%s: mask compression is lossless" % model_id)
		_check(text.contains("detect_3d/compress_to=0"), "%s: mask never recompresses to VRAM" % model_id)


func _check_project_filter() -> void:
	var filter := int(ProjectSettings.get_setting("rendering/textures/canvas_textures/default_texture_filter", -1))
	_check(filter == 0, "project default texture filter is Nearest")


func _color_close(a: Color, b: Color) -> bool:
	return absf(a.r - b.r) < 0.004 and absf(a.g - b.g) < 0.004 and absf(a.b - b.b) < 0.004


func _check(condition: bool, message: String = "") -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
