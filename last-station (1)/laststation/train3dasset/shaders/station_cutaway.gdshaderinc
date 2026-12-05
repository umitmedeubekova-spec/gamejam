global uniform vec3 station_view_position;
uniform float clearance = 1.65;
uniform float floor_keep_y = 1.15;
uniform bool wall_cutaway = false;
uniform bool overhead_cutaway = false;
uniform float specular_value = 0.5;
uniform bool use_vertex_color = false;
uniform float ao_light_affect = 0.0;
uniform float coat_strength = 0.0;
uniform float coat_roughness = 0.5;

uniform vec4 albedo_color : source_color = vec4(1.0);
uniform sampler2D albedo_texture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_albedo_texture = false;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);

uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float normal_scale = 0.0;

uniform float metallic_value = 0.0;
uniform float roughness_value = 0.5;
uniform sampler2D metallic_texture : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_metallic_texture = false;
uniform int metallic_texture_channel = 2;
uniform sampler2D roughness_texture : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_roughness_texture = false;
uniform int roughness_texture_channel = 1;
uniform sampler2D ao_texture : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_ao_texture = false;
uniform int ao_texture_channel = 0;
uniform bool ao_on_uv2 = false;

uniform vec4 emission_color : source_color = vec4(0.0);
uniform float emission_energy = 1.0;
uniform bool emission_enabled = false;
uniform sampler2D emission_texture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_emission_texture = false;

varying vec3 world_position;
varying float shadow_pass;

// BaseMaterial3D's texture-channel selector, so an ORM atlas is read exactly as
// StandardMaterial3D would read it (R = AO, G = roughness, B = metallic).
float channel_value(vec4 texel, int channel) {
	if (channel == 0) {
		return texel.r;
	} else if (channel == 1) {
		return texel.g;
	} else if (channel == 2) {
		return texel.b;
	} else if (channel == 3) {
		return texel.a;
	}
	return dot(texel.rgb, vec3(0.299, 0.587, 0.114));
}

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	shadow_pass = IN_SHADOW_PASS ? 1.0 : 0.0;
}

void fragment() {
	// Station walls can span the entire shot. Separately modelled
	// wall details are opened only along the student's sightline.
	// Gallery floors only act as ceilings when the student is below them.
	float keep_y = overhead_cutaway ? station_view_position.y + 1.45 : floor_keep_y;
	if (shadow_pass < 0.5 && world_position.x > station_view_position.x + 0.04 &&
		world_position.y > keep_y &&
		(wall_cutaway || abs(world_position.z - station_view_position.z) < clearance)) {
		discard;
	}
	vec2 uv = UV * uv_scale + uv_offset;
	vec4 albedo = albedo_color;
	if (use_albedo_texture) {
		albedo *= texture(albedo_texture, uv);
	}
	ALBEDO = albedo.rgb * (use_vertex_color ? COLOR.rgb : vec3(1.0));
#ifdef STATION_CUTAWAY_ALPHA
	ALPHA = albedo.a * (use_vertex_color ? COLOR.a : 1.0);
#endif
	SPECULAR = specular_value;
	CLEARCOAT = coat_strength;
	CLEARCOAT_ROUGHNESS = coat_roughness;
	if (normal_scale > 0.0) {
		NORMAL_MAP = texture(normal_texture, uv).rgb;
		NORMAL_MAP_DEPTH = normal_scale;
	}
	if (use_ao_texture) {
		AO_LIGHT_AFFECT = ao_light_affect;
		AO = channel_value(texture(ao_texture, ao_on_uv2 ? UV2 : uv),
			ao_texture_channel);
	}
	if (use_metallic_texture) {
		METALLIC = metallic_value * channel_value(
			texture(metallic_texture, uv), metallic_texture_channel);
	} else {
		METALLIC = metallic_value;
	}
	if (use_roughness_texture) {
		ROUGHNESS = roughness_value * channel_value(
			texture(roughness_texture, uv), roughness_texture_channel);
	} else {
		ROUGHNESS = roughness_value;
	}
	if (emission_enabled) {
		vec3 emission_tex = vec3(1.0);
		if (use_emission_texture) {
			emission_tex = texture(emission_texture, uv).rgb;
		}
		// glTF import uses the Multiply operator: colour * texture * energy.
		EMISSION = (emission_color.rgb * emission_tex) * emission_energy;
	}
}
