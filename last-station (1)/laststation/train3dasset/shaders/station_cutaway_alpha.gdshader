shader_type spatial;
// Wall art with alpha retains its depth prepass outside the cutaway.
render_mode cull_disabled, depth_prepass_alpha, diffuse_burley, specular_schlick_ggx;

#define STATION_CUTAWAY_ALPHA
#include "res://shaders/station_cutaway.gdshaderinc"
