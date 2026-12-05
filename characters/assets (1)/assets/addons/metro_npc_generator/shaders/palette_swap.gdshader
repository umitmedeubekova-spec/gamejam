shader_type canvas_item;
render_mode blend_mix;

// Individual (per-node) recolour shader.
//
// The original atlas stays untouched.  The shader reads the animation frame
// through the canvas TEXTURE/UV pair (AtlasTexture UVs already point into the
// shared atlas) and samples the RGB mask at the same atlas coordinate:
//
//   mask.r - skin, mask.g - upper clothes, mask.b - lower clothes
//
// Every channel is recoloured independently.  The new colour is scaled by the
// original pixel luminance divided by the luminance of the region base colour,
// which keeps shadows, highlights and pixel-art volume intact.  Untouched
// pixels (outlines, face, hair, shoes, accessories) are copied verbatim.

uniform sampler2D palette_tex : filter_nearest, repeat_disable;
uniform sampler2D mask_tex : filter_nearest, repeat_disable;

// When mask_is_region_space is false (default) UV is already in atlas space.
// For custom art whose shader UV covers only the current frame, set this flag
// and describe the frame in mask_rect (normalised atlas rectangle).
uniform bool mask_is_region_space = false;
uniform vec4 mask_rect = vec4(0.0, 0.0, 1.0, 1.0);

uniform int skin_index = 0;
uniform int upper_index = 1;
uniform int lower_index = 2;

uniform vec3 skin_base = vec3(0.807843, 0.611765, 0.458824);
uniform vec3 upper_base = vec3(0.772549, 0.674510, 0.529412);
uniform vec3 lower_base = vec3(0.341176, 0.250980, 0.290196);

uniform float color_strength : hint_range(0.0, 1.0) = 1.0;
uniform float original_mix : hint_range(0.0, 1.0) = 0.0;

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
	vec4 source = texture(TEXTURE, UV);
	vec2 mask_uv = mask_is_region_space ? (mask_rect.xy + UV * mask_rect.zw) : UV;
	vec3 mask = texture(mask_tex, mask_uv).rgb;

	vec3 result = source.rgb;
	vec3 recoloured = source.rgb;
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, skin_base, palette_color(skin_index, 0)), mask.r);
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, upper_base, palette_color(upper_index, 1)), mask.g);
	recoloured = mix(recoloured, shade_preserving_recolour(source.rgb, lower_base, palette_color(lower_index, 2)), mask.b);
	result = mix(source.rgb, recoloured, color_strength);
	result = mix(result, source.rgb, original_mix);

	// COLOR already holds the sampled texture multiplied by the vertex colour;
	// write the recoloured RGB directly instead of multiplying the texture again.
	COLOR = vec4(result, source.a * COLOR.a);
}
