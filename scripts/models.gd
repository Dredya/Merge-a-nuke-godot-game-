class_name Models
extends RefCounted

## Blender models in assets/models (contract: art_source/blender/README.md, sections 4, 7, 8).
## Every model is optional: instance() returns null while a model does not exist (or does not
## import), and the caller keeps its old code-built version as the fallback.

const ROOT := "res://assets/models/"

static var _models: Dictionary = {}
static var _manifest_read := false
static var _scenes: Dictionary = {}
static var _materials: Dictionary = {}


## The manifest's models, read once per session: key ("bombs/bomb_004") -> facts.
static func manifest() -> Dictionary:
	if not _manifest_read:
		_manifest_read = true
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "manifest.json"))
		if parsed is Dictionary:
			_models = (parsed as Dictionary).get("models", {})
	return _models


static func entry(key: String) -> Dictionary:
	return manifest().get(key, {})


## A new instance of the model with the game's materials, or null if there is none.
static func instance(key: String) -> Node3D:
	if not _scenes.has(key):
		var path := ROOT + key + ".glb"
		_scenes[key] = load(path) if not entry(key).is_empty() and ResourceLoader.exists(path) else null
	var packed := _scenes[key] as PackedScene
	if packed == null:
		return null
	var node := packed.instantiate() as Node3D
	for child in node.get_children():
		var mesh := child as MeshInstance3D
		if mesh == null:
			continue
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Godot imports the first material of a mesh without the vertex-colour flag, so every
		# surface gets the game's material of the same name.
		for s in mesh.mesh.get_surface_count():
			var source := mesh.mesh.surface_get_material(s)
			mesh.set_surface_override_material(s, material(source.resource_name if source != null else "MN_Paint"))
	return node


## The mesh of a one-mesh model (the effect shapes in fx/), or `fallback` while it has none.
## The caller keeps its own material: effects are tinted and faded per use.
static func mesh(key: String, fallback: Mesh) -> Mesh:
	var node := instance(key)
	if node == null:
		return fallback
	var shape: Mesh = fallback
	for child in node.get_children():
		if child is MeshInstance3D:
			shape = (child as MeshInstance3D).mesh
			break
	node.free()
	return shape


## The shared game material for an MN_ name. Colours come from the vertices.
static func material(mat_name: String) -> StandardMaterial3D:
	if _materials.is_empty():
		var paint := StandardMaterial3D.new()
		paint.roughness = 0.45
		var metal := StandardMaterial3D.new()
		metal.roughness = 0.3
		var glow := StandardMaterial3D.new()
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = Color(1.35, 1.35, 1.35)  # above 1, so bright parts pass the glow threshold of 1.1
		var glass := StandardMaterial3D.new()
		glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		glass.albedo_color = Color(1.0, 1.0, 1.0, 0.4)
		glass.roughness = 0.1
		var shadow := StandardMaterial3D.new()
		shadow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shadow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_materials = {"MN_Paint": paint, "MN_Metal": metal, "MN_Glow": glow, "MN_Glass": glass, "MN_Shadow": shadow}
		for mat: StandardMaterial3D in _materials.values():
			mat.vertex_color_use_as_albedo = true
			# The files hold sRGB-encoded vertex colours: the OpenGL fallback renderer always
			# reads them as sRGB, so both renderers then show the same colours.
			mat.vertex_color_is_srgb = true
	return _materials.get(mat_name, _materials["MN_Paint"]) as StandardMaterial3D
