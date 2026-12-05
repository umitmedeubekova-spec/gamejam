shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D led_texture : source_color, filter_nearest, repeat_disable;
uniform vec2 led_grid = vec2(96.0, 24.0);
uniform vec3 led_color : source_color = vec3(0.22, 1.0, 0.36);
uniform float led_gain = 2.2;

void fragment() {
	vec2 grid_uv = UV * led_grid;
	vec2 cell = fract(grid_uv) - 0.5;
	float dot = 1.0 - smoothstep(0.24, 0.52, length(cell));
	vec4 tex = texture(led_texture, (floor(grid_uv) + 0.5) / led_grid);
	float lit = smoothstep(0.12, 0.6, tex.g);
	vec3 color = led_color * lit * led_gain;
	ALBEDO = color * dot;
}
