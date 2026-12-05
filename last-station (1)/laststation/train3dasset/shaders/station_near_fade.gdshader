shader_type spatial;
// Opaque PBR outside the side-on camera cutaway.
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

#include "res://shaders/station_cutaway.gdshaderinc"
