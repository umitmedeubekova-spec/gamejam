shader_type canvas_item;
render_mode unshaded;

// Mask inspection shader used by the editor dock / demo mask viewer.
// R = skin, G = upper clothes, B = lower clothes, black = untouched.

uniform sampler2D mask_tex : filter_nearest, repeat_disable;
uniform vec4 tint_skin : source_color = vec4(1.0, 0.30, 0.32, 1.0);
uniform vec4 tint_upper : source_color = vec4(0.35, 1.0, 0.52, 1.0);
uniform vec4 tint_lower : source_color = vec4(0.36, 0.60, 1.0, 1.0);
uniform vec4 background : source_color = vec4(0.08, 0.09, 0.11, 1.0);
uniform float mask_alpha : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	vec3 mask = texture(mask_tex, UV).rgb;
	vec3 color = background.rgb;
	color = mix(color, tint_skin.rgb, mask.r * mask_alpha);
	color = mix(color, tint_upper.rgb, mask.g * mask_alpha);
	color = mix(color, tint_lower.rgb, mask.b * mask_alpha);
	COLOR = vec4(color, 1.0);
}
