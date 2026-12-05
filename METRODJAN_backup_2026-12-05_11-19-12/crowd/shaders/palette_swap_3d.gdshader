shader_type spatial;
render_mode unshaded, cull_disabled;

#include "res://crowd/shaders/seat_pose.gdshaderinc"

// Перекраска 2D-спрайта, который AnimatedSprite3D рисует в 3D-вагоне.
// UV приходит в координатах всего атласа (как в student/commuter.gdshader),
// поэтому маска читается по тем же UV.

uniform sampler2D sheet : source_color, filter_nearest, repeat_disable;
uniform sampler2D palette_tex : filter_nearest, repeat_disable;
uniform sampler2D mask_tex : filter_nearest, repeat_disable;

uniform int skin_index = 0;
uniform int upper_index = 1;
uniform int lower_index = 2;

uniform vec3 skin_base = vec3(0.807843, 0.611765, 0.458824);
uniform vec3 upper_base = vec3(0.772549, 0.674510, 0.529412);
uniform vec3 lower_base = vec3(0.341176, 0.250980, 0.290196);
uniform float color_strength : hint_range(0.0, 1.0) = 1.0;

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
	vec2 ink_uv = seat_uv(UV, float(textureSize(sheet, 0).y));
	vec4 source = texture(sheet, ink_uv);
	vec3 mask = texture(mask_tex, ink_uv).rgb;
	vec3 recoloured = source.rgb;
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source.rgb, skin_base, palette_color(skin_index, 0)),
		mask.r
	);
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source.rgb, upper_base, palette_color(upper_index, 1)),
		mask.g
	);
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source.rgb, lower_base, palette_color(lower_index, 2)),
		mask.b
	);
	vec3 result = mix(source.rgb, recoloured, color_strength);
	ALBEDO = result;
	ALPHA = source.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
