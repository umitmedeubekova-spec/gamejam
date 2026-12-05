shader_type spatial;
render_mode unshaded, cull_disabled;

#include "res://crowd/shaders/seat_pose.gdshaderinc"

// Перекраска 2D-спрайта, который AnimatedSprite3D рисует в 3D-вагоне.
// UV приходит в координатах всего атласа (как в student/commuter.gdshader),
// поэтому маска читается по тем же UV.

uniform sampler2D sheet : source_color, filter_nearest, repeat_disable;
uniform sampler2D mask_tex : filter_nearest, repeat_disable;

uniform vec3 skin_target = vec3(1.0);
uniform vec3 upper_target = vec3(1.0);
uniform vec3 lower_target = vec3(1.0);

uniform vec3 skin_base = vec3(0.807843, 0.611765, 0.458824);
uniform vec3 upper_base = vec3(0.356863, 0.403922, 0.388235);
uniform vec3 lower_base = vec3(0.341176, 0.250980, 0.290196);

vec3 shade_preserving_recolour(float source_luma, vec3 base, vec3 target) {
	float base_luma = max(dot(base, vec3(0.299, 0.587, 0.114)), 0.02);
	float ratio = clamp(source_luma / base_luma, 0.12, 1.9);
	return clamp(target * ratio, vec3(0.0), vec3(1.0));
}

void fragment() {
	vec2 ink_uv = seat_uv(UV, float(textureSize(sheet, 0).y));
	vec4 source = texture(sheet, ink_uv);
	if (source.a < 0.5) {
		discard;
	}
	float source_luma = dot(source.rgb, vec3(0.299, 0.587, 0.114));
	vec3 mask = texture(mask_tex, ink_uv).rgb;
	vec3 recoloured = source.rgb;
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source_luma, skin_base, skin_target),
		mask.r
	);
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source_luma, upper_base, upper_target),
		mask.g
	);
	recoloured = mix(
		recoloured,
		shade_preserving_recolour(source_luma, lower_base, lower_target),
		mask.b
	);
	ALBEDO = recoloured;
	ALPHA = source.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
