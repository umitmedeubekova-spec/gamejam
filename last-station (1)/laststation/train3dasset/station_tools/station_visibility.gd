extends RefCounted

const ROOF_OPACITY := 0.12
const SUPPORT_NAMES := ["pillar", "column", "pylon", "pilaster", "pier", "post"]
const WALL_DETAILS := {
	"zhibek": ["mosaic_end_panel"],
	"almaly": ["stained_glass_panel"],
	"abay": ["corr_panel_", "shell_black"],
	"baiqonyr": ["videowall_frame"],
	"auezov": ["cornicetrack_", "friezetrack_", "mosaic_panel", "niche_reveal"],
	"sairan": ["landing_front_", "stairwell_bulkhead_", "lift_core_body", "lift_core_plinth",
		"lift_lobby_sill", "lift_reveal_"],
	"moskva": ["art_photo_panel_", "gal_back_joint_", "track_merlons_", "lift_core_body",
		"lift_core_plinth", "lift_lobby_sill", "lift_reveal_"],
	"saryarqa": ["niche_panel_", "structure_pylon_strip_backfill_"],
	"qalqaman": ["stair_e_cheeks", "stair_w_cheeks"],
}
const GALLERY_OVERHANGS := {
	"sairan": ["gallery_slab_", "gallery_floor_"],
	"moskva": ["gal_slab_", "gal_floor_"],
}
const ROOFS := {
	"raiymbek": ["vault", "rib_"],
	"zhibek": ["vault_central", "vault_side_", "stair_vault"],
	"almaly": ["vault_central_", "vault_side_", "vault_stair_", "roof_pylon_strip_", "pylon_top_"],
	"abay": ["vault_", "stair_recess_top"],
	"baiqonyr": ["shell_central_vault", "shell_track_vault_"],
	"auezov": ["vault_", "stairvault"],
	"alatau": ["vault", "gallery_ceiling_", "gallery_stub_"],
	"sairan": ["roof_slab", "ceil_main_finish", "ceil_coffer_beams", "gallery_ceil_",
		"soffit_", "bridge_soffit_", "lift_lobby_roof"],
	"moskva": ["ceil_flank_", "ceil_gallery_", "ceil_landing_back_", "ceil_landing_slats_",
		"ceil_mirror", "ceil_navy_", "lift_lobby_roof"],
	"saryarqa": ["vault_", "escalator_ceiling", "structure_pylon_strip_slab_"],
	"bauyrjan": ["ceiling_", "stairsshaft_ceiling", "escalatorshaft_ceiling"],
	"qalqaman": ["ceiling_", "stairwell_e_ceiling", "stairwell_w_ceiling",
		"mezzanine_e_ceiling", "mezzanine_w_ceiling", "vestibule_e_ceiling", "vestibule_w_ceiling"],
}


static func is_roof(slug: String, mesh_name: String) -> bool:
	var name := mesh_name.to_lower()
	if "wall" in name or "light" in name or "_spot_" in name or name.begins_with("ceiling_ledcove"):
		return false
	if name.begins_with("gallery_stub_"):
		return slug == "alatau" and name.ends_with("_ceiling")
	for prefix: String in ROOFS.get(slug, []):
		if name.begins_with(prefix):
			return true
	return false


static func is_support(slug: String, mesh_name: String) -> bool:
	var name := mesh_name.to_lower()
	if is_roof(slug, mesh_name) or name.begins_with("structure_pylon_strip_"):
		return false
	if name.begins_with("col_") or name.begins_with("colplinth_") or name.begins_with("colstripe_"):
		return true
	if slug == "zhibek" and (name.begins_with("archreveal_") or name.begins_with("spandrel_")):
		return true
	for token: String in SUPPORT_NAMES:
		if token in name:
			return true
	return false


static func is_wall_detail(slug: String, mesh_name: String) -> bool:
	var name := mesh_name.to_lower()
	for prefix: String in WALL_DETAILS.get(slug, []):
		if name.begins_with(prefix):
			return true
	return false


static func is_gallery_overhang(slug: String, mesh_name: String) -> bool:
	var name := mesh_name.to_lower()
	for prefix: String in GALLERY_OVERHANGS.get(slug, []):
		if name.begins_with(prefix):
			return true
	return false


## Set alpha on independent copies so shared wall and roof materials can differ.
static func apply_roofs(root: Node3D, slug: String) -> void:
	var copies := {}
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var instance := node as MeshInstance3D
		if instance.mesh == null or not instance.is_visible_in_tree() or not is_roof(slug, String(instance.name)):
			continue
		for surface in instance.mesh.get_surface_count():
			var original := instance.get_active_material(surface) as BaseMaterial3D
			if original == null:
				continue
			var transparent := copies.get(original) as BaseMaterial3D
			if transparent == null:
				transparent = original.duplicate() as BaseMaterial3D
				transparent.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				transparent.albedo_color.a = minf(transparent.albedo_color.a, ROOF_OPACITY)
				copies[original] = transparent
			instance.set_surface_override_material(surface, transparent)
