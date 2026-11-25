class_name BombFactory
extends RefCounted

## Builds a bomb of any tier from its Blender model (assets/models/bombs/bomb_NNN): the node
## tree gameplay relies on (Bomb > Bob > Visual and TierLabel, BlobShadow), the moving parts
## from the manifest, the label and the shadow.

const NumFormat := preload("res://scripts/num_format.gd")
const FONT_PATH := "res://assets/fonts/LilitaOne-Regular.ttf"

static var _label_font: Font


static func build(tier: int, low_quality: bool = false, _tier_data: NukeTier = null) -> Bomb:
	var bomb := Bomb.new()
	bomb.name = "BombT%d" % tier
	bomb.tier = tier

	var bob := Node3D.new()
	bob.name = "Bob"
	# Slightly oversized for readability on a phone; still fits inside a pad.
	bob.scale = Vector3.ONE * 1.15
	bomb.add_child(bob)
	var visual := Node3D.new()
	visual.name = "Visual"
	bob.add_child(visual)

	var shadow := Models.instance("fx/blob_shadow")
	if shadow == null:
		shadow = LowPoly.blob_shadow(1.0)
	shadow.name = "BlobShadow"
	shadow.position = Vector3(0.0, 0.035, 0.0)
	bomb.add_child(shadow)

	var key := "bombs/bomb_%03d" % tier
	var model := Models.instance(key)
	var label_height := 1.75
	if model != null:
		label_height = _use_model(model, visual, bomb, Models.entry(key))
	else:
		push_warning("BombFactory: no model %s; the bomb has only its label" % key)

	# Both shadows are discs of radius 1; "shadow_radius" is in bomb space.
	shadow.scale = Vector3.ONE * float(bomb.get_meta("shadow_radius", 0.55))
	_add_label(bob, tier, label_height)
	bomb.setup(tier, low_quality)
	return bomb


## A Blender model: moving parts, shadow, hover and label height come from the manifest.
static func _use_model(model: Node3D, visual: Node3D, bomb: Bomb, info: Dictionary) -> float:
	visual.add_child(model)
	# shortcut: Vortex_ parts stand still: models have no child nodes to spiral; wire them when one ships.
	for part: Dictionary in info.get("moving_parts", []):
		var node := model.get_node_or_null(String(part.get("node", ""))) as MeshInstance3D
		if node == null:
			continue
		match String(part.get("kind", "")):
			"spin":
				var axis: Array = part["axis"]
				bomb.register_spinner(node, Vector3(axis[0], axis[1], axis[2]), float(part["speed"]))
			"pulse":
				bomb.register_glow(node)
			"hue":
				# The hue shift edits its material, so each bomb gets its own copy.
				var hue := Models.material("MN_Glow").duplicate() as StandardMaterial3D
				node.material_override = hue
				bomb.register_hue_material(hue)
	# The model sits in Bob (scale 1.15); the shadow does not.
	bomb.set_meta("shadow_radius", float(info.get("shadow_radius", 0.48)) * 1.15)
	bomb.set_meta("hover", float(info.get("hover", 0.0)))
	return float(info.get("label_height", 1.75))


static func _add_label(parent: Node3D, tier: int, height: float) -> void:
	var label := Label3D.new()
	label.name = "TierLabel"
	# Display the doubled value (2^(tier-1)), not the internal tier index.
	label.text = NumFormat.format(pow(2.0, float(tier - 1)))
	label.font = _get_label_font()
	label.font_size = 58
	label.pixel_size = 0.0055
	label.outline_size = 18
	label.modulate = Color.WHITE
	label.outline_modulate = Color("#0E1420")
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.double_sided = true
	label.position = Vector3(0.0, height, 0.0)
	parent.add_child(label)


static func _get_label_font() -> Font:
	if _label_font == null:
		_label_font = load(FONT_PATH) as Font
	return _label_font
