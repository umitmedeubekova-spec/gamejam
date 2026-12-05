shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;

// One batch per generated character model.  The atlas and mask are the
// original 64x64 pixel-art sheets; the palette is a 3-row lookup shared by the
// whole generated crowd.
//
// Per-instance data:
//   COLOR.rgb   = palette indices / 255 (skin, upper, lower)
//   COLOR.a     = first atlas column / 255
//   INSTANCE_CUSTOM = (atlas row, frame count, phase in frames, fps)

uniform sampler2D atlas_tex : filter_nearest, repeat_disable;
uniform sampler2D mask_tex : filter_nearest, repeat_disable;
uniform sampler2D palette_tex : filter_nearest, repeat_disable;

uniform vec2 cell_size = vec2(64.0, 64.0);
uniform vec2 atlas_size = vec2(512.0, 896.0);
uniform vec3 skin_base = vec3(0.807843, 0.611765, 0.458824);
uniform vec3 upper_base = vec3(0.772549, 0.674510, 0.529412);
uniform vec3 lower_base = vec3(0.341176, 0.250980, 0.290196);
uniform float color_strength : hint_range(0.0, 1.0) = 1.0;

varying vec4 v_custom;
varying vec4 v_color;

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

void vertex() {
	v_custom = INSTANCE_CUSTOM;
	v_color = COLOR;
}

void fragment() {
	float row = floor(v_custom.x * 255.0 + 0.5);
	float first_column = floor(v_color.a * 255.0 + 0.5);
	float frame_count = max(floor(v_custom.y * 255.0 + 0.5), 1.0);
	float phase = v_custom.z * frame_count;
	float fps = max(v_custom.w * 255.0, 0.01);
	float frame = mod(floor(TIME * fps + phase), frame_count);

	vec2 atlas_uv = (vec2(first_column + frame, row) + UV) * cell_size / atlas_size;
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

	ALBEDO = result;
	ALPHA = source.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
