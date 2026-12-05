shader_type canvas_item;
render_mode unshaded;

uniform sampler2D scene_texture : hint_screen_texture, repeat_disable, filter_linear;
uniform float stress : hint_range(0.0, 1.0) = 0.0;
uniform float dizziness : hint_range(0.0, 1.0) = 0.0;
uniform float impact : hint_range(0.0, 1.0) = 0.0;
uniform bool scenario_alarm = false;
uniform float scenario_darkness : hint_range(0.0, 1.0) = 0.0;
uniform float collapse : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 center = SCREEN_UV - vec2(0.5);
	float radius = dot(center, center);
	vec2 uv = SCREEN_UV + center * radius * stress * 0.025;
	uv.x += sin(uv.y * 17.0 + TIME * 2.0) * stress * stress * 0.0025;
	vec2 drift = vec2(sin(TIME * 1.45), sin(TIME * 1.1 + 0.7));
	uv += dizziness * (drift * 0.004 + center * radius * 0.055);
	vec3 picture = texture(scene_texture, uv).rgb;
	float vignette = smoothstep(0.08, 0.56, radius);
	picture = mix(picture, vec3(dot(picture, vec3(0.299, 0.587, 0.114))), collapse * 0.75);
	picture *= 1.0 - vignette * (stress * 0.35 + collapse * 0.45);
	picture = mix(picture, vec3(0.51, 0.055, 0.06), vignette * impact * 0.44);
	float tunnel_vision = smoothstep(0.025, 0.42, radius);
	picture *= 1.0 - dizziness * (0.32 + tunnel_vision * 0.44);
	picture *= 1.0 - scenario_darkness;
	if (scenario_alarm) {
		picture = mix(picture, vec3(0.42, 0.04, 0.06), vignette * 0.18);
	}
	COLOR = vec4(picture, 1.0);
}
