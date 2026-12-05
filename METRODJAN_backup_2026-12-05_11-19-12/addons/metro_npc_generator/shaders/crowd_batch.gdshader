shader_type canvas_item;
render_mode blend_mix;

// Crowd (MultiMeshInstance2D) shader.
//
// One MultiMesh per base character, one shared atlas, mask and palette LUT.
// Per-instance data:
//   COLOR.rgb   = palette indices / 255  (r skin, g upper, b lower)
//   INSTANCE_CUSTOM = (atlas row, frame count, phase, fps)
//
// The animation frame is selected on the GPU from TIME, so thousands of
// instances animate without a single per-NPC script or node.  The palette
// lookup texture is shared by every model and instance.
//
// With cycle_all_animations the row / column / frame count come from the
// animation LUT instead and INSTANCE_CUSTOM.z is a 0..1 sequence offset.

uniform sampler2D atlas_tex : filter_nearest, repeat_disable;
uniform sampler2D mask_tex : filter_nearest, repeat_disable;
uniform sampler2D palette_tex : filter_nearest, repeat_disable;

// Animation LUT for the "full set" mode: one row of RGBA texels, one texel
// per clip of the model.  R = atlas row, G = first column, B = frame count,
// A = frames per second (all scaled to 0..255).
uniform sampler2D animation_lut : filter_nearest, repeat_disable;
uniform bool cycle_all_animations = false;
uniform int animation_count = 1;
uniform int animation_lut_size = 64;
uniform float animation_clip_seconds = 1.2;

uniform vec2 cell_size = vec2(64.0, 64.0);
uniform vec2 atlas_size = vec2(512.0, 512.0);
uniform vec3 skin_base = vec3(0.807843, 0.611765, 0.458824);
uniform vec3 upper_base = vec3(0.772549, 0.674510, 0.529412);
uniform vec3 lower_base = vec3(0.341176, 0.250980, 0.290196);
uniform float color_strength : hint_range(0.0, 1.0) = 1.0;
uniform float time_scale = 1.0;
uniform bool flip_v = false;

varying vec4 v_custom;
varying vec4 v_color;

void vertex() {
	v_custom = INSTANCE_CUSTOM;
	v_color = COLOR;
}

vec3 palette_color(int index, int row) {
	ivec2 size = textureSize(palette_tex, 0);
	vec2 lookup = vec2(
		(float(index) + 0.5) / float(max(size.x, 1)),
		(float(row) + 0.5) / float(max(size.y, 1))
	);
	return texture(palette_tex, lookup).rgb;
}

vec3 shade_preserving_recolour(vec3 source, vec3 base, vec3 target) {
	float source_luma = dot(source, vec3(0.299, 0.587, 0.114));
	float base_luma = max(dot(base, vec3(0.299, 0.587, 0.114)), 0.02);
	float ratio = clamp(source_luma / base_luma, 0.12, 1.9);
	return clamp(target * ratio, vec3(0.0), vec3(1.0));
}

void fragment() {
	vec2 uv = UV;
	if (flip_v) {
		uv.y = 1.0 - uv.y;
	}
	float row = v_custom.x;
	float first_column = 0.0;
	float frame_count = max(v_custom.y, 1.0);
	float frame = 0.0;
	if (cycle_all_animations && animation_count > 0) {
		// Every instance walks through the complete clip list of its model,
		// each clip playing start-to-finish.  v_custom.z desynchronises the
		// characters so the crowd does not switch clips in lockstep.
		float sequence = TIME * time_scale / max(animation_clip_seconds, 0.05) + v_custom.z;
		int clip = int(mod(floor(sequence), float(animation_count)));
		vec4 info = texture(
			animation_lut,
			vec2((float(clip) + 0.5) / float(max(animation_lut_size, 1)), 0.5)
		);
		row = floor(info.r * 255.0 + 0.5);
		first_column = floor(info.g * 255.0 + 0.5);
		frame_count = max(floor(info.b * 255.0 + 0.5), 1.0);
		frame = floor(fract(sequence) * frame_count);
	} else {
		float fps = max(v_custom.w, 0.001);
		frame = mod(floor(TIME * fps * time_scale + v_custom.z), frame_count);
	}
	vec2 atlas_uv = (vec2(first_column + frame, row) + uv) * cell_size / atlas_size;

	vec4 source = texture(atlas_tex, atlas_uv);
	vec3 mask = texture(mask_tex, atlas_uv).rgb;
	int skin = int(round(v_color.r * 255.0));
	int upper = int(round(v_color.g * 255.0));
	int lower = int(round(v_color.b * 255.0));

	vec3 recoloured = source.rgb;
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, skin_base, palette_color(skin, 0)), mask.r);
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, upper_base, palette_color(upper, 1)), mask.g);
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, lower_base, palette_color(lower, 2)), mask.b);
	vec3 result = mix(source.rgb, recoloured, color_strength);

	COLOR = vec4(result, source.a * v_color.a);
}
