shader_type canvas_item;
render_mode blend_mul, unshaded;

// Multiplicative grain: bright cells lighten, dark cells darken, the average
// stays at 1.0 so the shot does not wash out. The grid is snapped to `cell`
// screen pixels and the pattern refreshes `steps` times a second, which keeps
// it chunky like the art instead of a twinkling per-pixel blur.
uniform float strength : hint_range(0.0, 0.2) = 0.035;
uniform float cell : hint_range(1.0, 8.0) = 2.0;
uniform float steps : hint_range(1.0, 60.0) = 12.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	float tick = floor(TIME * steps);
	vec2 grid = floor(FRAGCOORD.xy / cell);
	float n = hash(grid + vec2(tick * 17.13, tick * 37.71));
	float k = mix(1.0 - strength, 1.0 + strength, n);
	COLOR = vec4(vec3(k), 1.0);
}
