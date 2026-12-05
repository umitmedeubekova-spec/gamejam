shader_type canvas_item;
render_mode blend_mix, unshaded;

// Soft darkening towards the frame edges. `inner` is where the falloff starts
// (0 = dead centre, 1 = corner) and `strength` is the alpha at the corner.
uniform float strength : hint_range(0.0, 1.0) = 0.42;
uniform float inner : hint_range(0.0, 1.0) = 0.42;
uniform vec3 tint : source_color = vec3(0.015, 0.02, 0.035);

void fragment() {
	vec2 res = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 uv = (SCREEN_UV - 0.5) * vec2(res.x / res.y, 1.0) * 1.95;
	float d = length(uv);
	float edges = smoothstep(inner, 1.0, d);
	COLOR = vec4(tint, edges * strength);
}
