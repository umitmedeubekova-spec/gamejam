extends Node
## GPU render check (requires a real renderer, not --headless).
##
## Renders the same crowd frame twice - original art and recoloured art - then
## verifies that:
##   * every masked pixel changed and every unmasked pixel stayed identical;
##   * all three regions keep multiple shades (no flat fill);
##   * the MultiMesh crowd shader produces the same picture as the individual
##     AnimatedSprite2D shader (catches UV / atlas mistakes).
##
## Run (opens a small window briefly):
##   godot --path . --rendering-driver opengl3 res://tests/test_render.tscn

const CELL := 64
const SCALE := 4
const ORIGIN := Vector2i(64, 28)  # top-left of the drawn 64x64 cell

var failures := 0
var checks := 0


func _ready() -> void:
	await get_tree().process_frame
	var palettes := MetroPaletteSet.make_default()
	var palette_manager := MetroPaletteManager.new(palettes)
	var registry := MetroCharacterRegistry.new()
	registry.discover()
	var config := registry.get_config(&"crowd")
	if config == null:
		_fail("crowd config missing")
		_finish()
		return

	var data := MetroNpcData.new()
	data.setup(&"crowd", 0, 12, 5, 1)  # dark skin, steel jacket, dark trousers
	data.animation = &"idle_front"

	var viewport := _make_viewport()
	var character := MetroCharacter2D.new()
	character.setup(config, palette_manager, data)
	character.position = Vector2(192, 260)
	character.scale = Vector2.ONE * SCALE
	viewport.add_child(character)
	await _settle()
	if character.sprite != null:
		character.sprite.play(&"idle_front")
		character.sprite.pause()
		character.sprite.set_frame_and_progress(0, 0.0)

	character.set_comparison(true)
	await _settle()
	var original_image := viewport.get_texture().get_image()
	var original_path := "user://metro_render_original.png"
	original_image.save_png(original_path)

	character.set_comparison(false)
	await _settle()
	var generated_image := viewport.get_texture().get_image()
	var generated_path := "user://metro_render_generated.png"
	generated_image.save_png(generated_path)


	print("original render:  ", ProjectSettings.globalize_path(original_path))
	print("generated render: ", ProjectSettings.globalize_path(generated_path))
	_analyse(original_image, generated_image, config)

	# MultiMesh crowd shader must match the individual shader for the same
	# appearance, frame and position.
	var crowd_viewport := _make_viewport()
	var population := MetroPopulation.new()
	var names := PackedStringArray()
	for animation in registry.get_animation_table(&"crowd").keys():
		names.append(String(animation))
	names.sort()
	population.configure([&"crowd"], {&"crowd": names})
	var animation_index := names.find("idle_front")
	var record := population.append_record(0, data.skin_index, data.upper_index, data.lower_index, 0, maxi(animation_index, 0), 0, 0)
	population.set_position(record, Vector2(48, 65))  # x4 scale -> feet at (192, 260)
	var renderer := MetroCrowdRenderer.new()
	renderer.time_scale = 0.0
	renderer.scale = Vector2.ONE * SCALE
	crowd_viewport.add_child(renderer)
	renderer.setup(registry, palette_manager)
	renderer.set_population(population, PackedInt32Array([0]))
	await _settle()
	var crowd_image := crowd_viewport.get_texture().get_image()
	var crowd_path := "user://metro_render_crowd.png"
	crowd_image.save_png(crowd_path)
	print("crowd render:     ", ProjectSettings.globalize_path(crowd_path))
	_compare_individual_and_crowd(generated_image, crowd_image)
	_finish()


func _make_viewport() -> SubViewport:
	var viewport := SubViewport.new()
	viewport.size = Vector2i(384, 300)
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(viewport)
	var background := ColorRect.new()
	background.color = Color(0.05, 0.06, 0.08)
	background.size = Vector2(384, 300)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(background)
	return viewport


func _settle() -> void:
	for frame in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw


func _analyse(original: Image, generated: Image, config: MetroCharacterConfig) -> void:
	var mask_texture := config.load_mask()
	if mask_texture == null:
		_fail("mask missing for render analysis")
		return
	var mask_image := mask_texture.get_image()
	mask_image.convert(Image.FORMAT_RGBA8)
	original.convert(Image.FORMAT_RGBA8)
	generated.convert(Image.FORMAT_RGBA8)

	var missing := 0
	var unexpected := 0
	var counts := {"skin": 0, "upper": 0, "lower": 0}
	var shades := {"skin": {}, "upper": {}, "lower": {}}
	for y in range(ORIGIN.y, ORIGIN.y + CELL * SCALE):
		for x in range(ORIGIN.x, ORIGIN.x + CELL * SCALE):
			var local_x := int((x - ORIGIN.x) / float(SCALE))
			var local_y := int((y - ORIGIN.y) / float(SCALE))
			var mask := mask_image.get_pixel(local_x, local_y)
			var before := original.get_pixel(x, y)
			var after := generated.get_pixel(x, y)
			var region := ""
			if mask.r > 0.5:
				region = "skin"
			elif mask.g > 0.5:
				region = "upper"
			elif mask.b > 0.5:
				region = "lower"
			if region.is_empty():
				if _color_difference(before, after) > 0.012:
					unexpected += 1
			else:
				if _color_difference(before, after) < 0.02:
					missing += 1
				else:
					counts[region] += 1
					shades[region][after.to_rgba32()] = true

	_check(missing == 0, "all masked pixels changed colour (missing %d)" % missing)
	_check(unexpected == 0, "no unmasked pixel changed colour (unexpected %d)" % unexpected)
	for region in ["skin", "upper", "lower"]:
		_check(counts[region] > 100, "%s region recoloured (%d pixels)" % [region, counts[region]])
		var shade_count: int = shades[region].size()
		_check(shade_count >= 2, "%s region keeps %d distinct shades (not a flat fill)" % [region, shade_count])
		print("    %s: %d pixels, %d unique shades" % [region, counts[region], shade_count])


func _compare_individual_and_crowd(individual: Image, crowd: Image) -> void:
	individual.convert(Image.FORMAT_RGBA8)
	crowd.convert(Image.FORMAT_RGBA8)
	var total_difference := 0.0
	var large_differences := 0
	var compared := 0
	for y in range(ORIGIN.y, ORIGIN.y + CELL * SCALE):
		for x in range(ORIGIN.x, ORIGIN.x + CELL * SCALE):
			var a := individual.get_pixel(x, y)
			var b := crowd.get_pixel(x, y)
			var difference := absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)
			total_difference += difference
			if difference > 0.09:
				large_differences += 1
			compared += 1
	var mean := total_difference / maxf(compared, 1.0)
	print("    individual vs MultiMesh: mean channel difference %.4f, outliers %d/%d" % [mean, large_differences, compared])
	_check(mean < 0.02, "crowd shader matches individual shader (mean diff %.4f)" % mean)
	_check(large_differences < compared / 100, "crowd shader has no systematic UV/atlas offset (%d outliers)" % large_differences)


func _color_difference(a: Color, b: Color) -> float:
	return absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)


func _check(condition: bool, message: String) -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)


func _fail(message: String) -> void:
	_failures_only(message)


func _failures_only(message: String) -> void:
	failures += 1
	checks += 1
	printerr("  FAIL  ", message)


func _finish() -> void:
	print("--- %d checks, %d failures ---" % [checks, failures])
	get_tree().quit(1 if failures > 0 else 0)
