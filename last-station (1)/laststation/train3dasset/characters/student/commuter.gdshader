shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;

#include "res://crowd/shaders/seat_pose.gdshaderinc"

uniform sampler2D sheet : source_color, filter_nearest, repeat_disable;

void fragment() {
	vec2 texel = 1.0 / vec2(textureSize(sheet, 0));
	vec2 ink_uv = seat_uv(UV, 1.0 / texel.y);
	vec4 ink = texture(sheet, ink_uv);
	// A single lit pixel on exposed upper edges picks out hair and jacket seams.
	float shoulder = 1.0 - texture(sheet, ink_uv - vec2(0.0, texel.y)).a;
	float side = 1.0 - texture(sheet, ink_uv - vec2(texel.x, 0.0)).a;
	vec3 edge = vec3(0.055, 0.080, 0.095) * max(shoulder, side * 0.45);
	// The cyan headphone rings are the only self-lit part of the drawing.
	float led = smoothstep(0.12, 0.45, min(ink.g, ink.b) - ink.r);
	ALBEDO = ink.rgb * 0.78;
	EMISSION = ink.rgb * (0.38 + led * 0.85) + edge;
	ROUGHNESS = 1.0;
	ALPHA = ink.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
