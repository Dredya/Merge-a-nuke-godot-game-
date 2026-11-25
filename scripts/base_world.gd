class_name BaseWorld
extends Node3D

## The player's 3D plot: an Area 51 style desert test range, built from the Blender models
## in assets/models/base (art_source/blender/env_base.py and env_base_props.py).
##
## Sky and sun (engine settings), the sand island with dunes, the launch deck of the
## current board layout, and the installation around it: apron, fence, guard towers,
## hangar, radar, runway, sign, sell bin and small props. The fixed isometric camera
## frames the deck.

# Layout is configured at setup()/rebuild() time.
var cols: int = 2
var rows: int = 3
var SLOT_COUNT: int:
	get:
		return cols * rows
const SLOT_SPACING := 2.55
const PAD_SIZE := 1.72
const PAD_TOP_Y := 0.16
const SLAB_THICKNESS := 1.8  # 18 design units at 0.1 world scale.
## Height above the deck the camera keeps in view: the tallest bomb (1.9 x 1.15 on the pad) and its label.
const BOARD_CLEARANCE := 2.6
## Top surface of the sand island; all ground-level props sit on this plane.
const GROUND_TOP_Y := -1.9

# Installation palette: concrete deck, steel sides, desert sand, olive drab.
const C_GROUND := Color("#D6BF96")
const C_HIGHLIGHT := Color("#B6F23C")
# Desert sky: pale blue overhead fading into warm sand haze at the horizon.
const C_SKY_TOP := Color("#6FA8D8")
const C_SKY_HORIZON := Color("#E8D4A8")
const C_SUN := Color("#FFF1D6")

var low_quality: bool = false
var camera: Camera3D
var slots_root: Node3D
var highlight: MeshInstance3D
var _props: Node3D = null
var _sell_bin_root: Node3D = null
var _sell_lit: bool = false
## One overlay for the highlight: the bin's own materials come from the shared LowPoly cache.
var _sell_glow := LowPoly.material_unique(Color("#FFC83D"), Color("#FFC83D"), 2.0, true, 0.35)
var _clouds: Array[Dictionary] = []
## Turning parts of the Blender props (the radar dish): {"node", "axis", "speed"}.
var _spinners: Array[Dictionary] = []
var _time: float = 0.0


func setup(quality_low: bool = false, p_cols: int = 2, p_rows: int = 3) -> void:
	low_quality = quality_low
	cols = maxi(1, p_cols)
	rows = maxi(1, p_rows)
	_build_environment()
	_build_ground()
	_build_baseplate()
	_build_slots()
	_build_props()
	_build_highlight()
	_build_clouds()
	_build_camera()


func slot_position(index: int) -> Vector3:
	var col := index % cols
	var row := index / cols
	return Vector3(
		(float(col) - float(cols - 1) * 0.5) * SLOT_SPACING,
		PAD_TOP_Y,
		(float(row) - float(rows - 1) * 0.5) * SLOT_SPACING
	)


func _build_environment() -> void:
	add_child(LowPoly.create_environment(
		not low_quality,
		C_SKY_TOP,
		C_SKY_HORIZON,
		C_GROUND,
		C_SKY_HORIZON
	))
	add_child(LowPoly.create_sun(C_SUN, 1.25))


func _build_ground() -> void:
	# A finite sand island: an orthographic camera never sees a horizon, so its edge
	# reads as the line between sky and ground.
	_prop(self, "ground", Vector3(0.0, GROUND_TOP_Y, 0.0), "Ground")
	_build_dunes()


func _build_dunes() -> void:
	# Low ridges near the island edge, always below the deck so they never cover a bomb.
	var defs: Array[Dictionary] = [
		{"pos": Vector3(-13.0, -2.15, -8.5), "scale": Vector3(6.0, 0.75, 4.0)},
		{"pos": Vector3(-7.5, -2.15, -14.0), "scale": Vector3(5.0, 0.70, 3.5)},
		{"pos": Vector3(9.5, -2.15, -12.0), "scale": Vector3(4.6, 0.65, 3.2)},
		{"pos": Vector3(-14.5, -2.15, 7.0), "scale": Vector3(5.0, 0.60, 3.6)},
		{"pos": Vector3(13.0, -2.15, 8.5), "scale": Vector3(5.4, 0.62, 3.8)},
	]
	for i in range(defs.size()):
		_prop(self, "dune", defs[i]["pos"] as Vector3, "Dune%d" % i, 0.0, defs[i]["scale"] as Vector3)


## Puts the Blender prop base/<key> under `parent` and registers its turning parts.
## Returns null (and places nothing) if the model is missing.
func _prop(parent: Node, key: String, pos: Vector3, node_name: String, yaw: float = 0.0,
		scale_by: Vector3 = Vector3.ONE) -> Node3D:
	var node := Models.instance("base/" + key)
	if node == null:
		return null
	node.name = node_name
	node.position = pos
	node.rotation_degrees.y = yaw
	node.scale = scale_by
	parent.add_child(node)
	for part: Dictionary in Models.entry("base/" + key).get("moving_parts", []):
		var spin := node.get_node_or_null(String(part.get("node", ""))) as Node3D
		if spin != null and part.get("kind", "") == "spin":
			var axis: Array = part.get("axis", [0, 1, 0])
			_spinners.append({"node": spin, "axis": Vector3(axis[0], axis[1], axis[2]).normalized(),
				"speed": float(part.get("speed", 1.0))})
	return node


func _build_baseplate() -> void:
	# One deck model per board layout, pads included (art_source/blender/env_base.py).
	var deck := Models.instance("base/deck_%dx%d" % [cols, rows])
	if deck == null:
		push_warning("BaseWorld: no deck model for %dx%d" % [cols, rows])
		return
	deck.name = "Baseplate"
	add_child(deck)


func _build_slots() -> void:
	# The pads are part of the deck model; this node only groups what sits on the slots.
	slots_root = Node3D.new()
	slots_root.name = "Slots"
	add_child(slots_root)


func _build_props() -> void:
	# Free any previously built props (rebuild path).
	if _props != null:
		remove_child(_props)
		_props.free()
		_props = null
		_sell_bin_root = null
	# Spinners of freed props go with them.
	_spinners = _spinners.filter(func(spin: Dictionary) -> bool: return is_instance_valid(spin["node"]))
	var root := Node3D.new()
	root.name = "Props"
	add_child(root)
	_props = root

	var slab_x := float(cols) * SLOT_SPACING + 2.0
	var slab_z := float(rows) * SLOT_SPACING + 2.0
	# Tarmac apron the installation sits on.
	var apron := Vector3(slab_x + 4.0, 0.12, slab_z + 4.0)
	_prop(root, "apron", Vector3(0.0, GROUND_TOP_Y, 0.0), "Apron", 0.0, Vector3(apron.x, 1.0, apron.z))
	var hx := apron.x * 0.5
	var hz := apron.z * 0.5
	_build_fence(root, hx, hz)
	# Guard towers on the two back corners so they never cover the board.
	_build_tower(root, Vector3(-hx - 1.5, GROUND_TOP_Y, -hz - 1.5), "TowerL")
	_build_tower(root, Vector3(hx + 1.5, GROUND_TOP_Y, -hz - 1.5), "TowerR")
	_build_hangar(root, Vector3(0.0, GROUND_TOP_Y, -hz - 5.2))
	_build_radar(root, Vector3(-hx - 3.2, GROUND_TOP_Y, -1.2))
	_build_runway(root, hz)
	_build_sign(root, Vector3(hx + 1.8, GROUND_TOP_Y, -1.6))
	_build_sell_bin(root, hx, hz)
	_build_extra_props(root, hx, hz)


func _build_sell_bin(root: Node3D, hx: float, hz: float) -> void:
	# A small sell bin on the near edge (camera side) of the apron so a dragged
	# bomb can be dropped onto it to be sold. Kept low so it never occludes bombs.
	var pos := Vector3(6.0, GROUND_TOP_Y, hz + 3.6)
	_sell_bin_root = Node3D.new()
	_sell_lit = false
	_sell_bin_root.name = "SellBin"
	_sell_bin_root.position = pos
	root.add_child(_sell_bin_root)
	var bin := _prop(_sell_bin_root, "sell_bin", Vector3.ZERO, "SellBinModel")
	if bin != null:
		# The coin is its own node in the model; BaseWorld and the tests know it as SellMark.
		var mark := bin.get_node_or_null("Pulse_SellMark")
		if mark != null:
			mark.name = "SellMark"
	# Floating "SELL" label above the bin.
	var label := Label3D.new()
	label.name = "SellLabel"
	label.text = "SELL"
	label.font_size = 48
	label.pixel_size = 0.01
	label.outline_size = 12
	label.modulate = Color("#FFC83D")
	label.outline_modulate = Color("#0E1420")
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.position = Vector3(0.0, 1.9, 0.0)
	_sell_bin_root.add_child(label)


func _build_extra_props(root: Node3D, hx: float, hz: float) -> void:
	# Accents that sell the test range without covering the board: crates, sandbags,
	# antenna, mesas, fuel tanks (the runway model carries the runway's edge lights).
	_prop(root, "crates", Vector3(4.6, GROUND_TOP_Y, hz + 3.0), "Crates")
	for side in [-1.0, 1.0]:
		_prop(root, "sandbags", Vector3(side * (hx + 0.8), GROUND_TOP_Y, -hz + 0.6),
			"Sandbags%d" % int(side), side * 8.0)
	_prop(root, "antenna", Vector3(hx + 2.4, GROUND_TOP_Y, 0.4), "Antenna")
	var mesa_defs: Array[Dictionary] = [
		{"pos": Vector3(-12.0, -2.4, -hz - 6.0), "scale": Vector3(4.5, 2.6, 3.0)},
		{"pos": Vector3(13.5, -2.4, -hz - 4.5), "scale": Vector3(5.0, 3.0, 3.5)},
		{"pos": Vector3(0.0, -2.4, -hz - 8.0), "scale": Vector3(3.8, 2.0, 2.6)},
	]
	for i in range(mesa_defs.size()):
		_prop(root, "mesa", mesa_defs[i]["pos"] as Vector3, "Mesa%d" % i, 30.0 * float(i),
			mesa_defs[i]["scale"] as Vector3)
	for i in range(2):
		_prop(root, "fuel_tank", Vector3(-hx - 2.0 - float(i) * 1.8, GROUND_TOP_Y, hz + 1.2), "FuelTank%d" % i)


func _build_fence(root: Node3D, hx: float, hz: float) -> void:
	# Chain-link panels on the two far sides only, leaving the near edge open so
	# nothing ever occludes the merge board. Posts carry red beacon lights.
	var h := 1.5
	var y := GROUND_TOP_Y + h * 0.5
	var gap := 1.8
	# Far -Z run, split into two panels leaving a gate gap in the middle.
	_build_fence_panel(
		root,
		Vector3(-(hx + gap * 0.5) * 0.5, y, -hz - 0.35),
		Vector3(hx - gap * 0.5, h, 0.06),
		"FenceBackL"
	)
	_build_fence_panel(
		root,
		Vector3((hx + gap * 0.5) * 0.5, y, -hz - 0.35),
		Vector3(hx - gap * 0.5, h, 0.06),
		"FenceBackR"
	)
	# Far -X run (full length).
	_build_fence_panel(
		root,
		Vector3(-hx - 0.35, y, 0.0),
		Vector3(0.06, h, hz * 2.0 + 2.0),
		"FenceLeft"
	)
	# Corner and gate posts.
	var post_positions: Array[Vector3] = [
		Vector3(-hx - 0.35, GROUND_TOP_Y, -hz - 0.35),
		Vector3(-gap * 0.5, GROUND_TOP_Y, -hz - 0.35),
		Vector3(gap * 0.5, GROUND_TOP_Y, -hz - 0.35),
		Vector3(hx + 0.35, GROUND_TOP_Y, -hz - 0.35),
		Vector3(-hx - 0.35, GROUND_TOP_Y, hz + 1.0),
	]
	for i in range(post_positions.size()):
		_prop(root, "fence_post", post_positions[i], "FencePost%d" % i)


func _build_fence_panel(root: Node3D, center: Vector3, size: Vector3, tag: String) -> void:
	# The model is one panel 1 long and 1.5 high along x: a run is a row of them, each
	# stretched a little so the run ends exactly (turned 90 degrees for runs along z).
	var along_z := size.z > size.x
	var length := size.z if along_z else size.x
	var count := maxi(1, roundi(length / 1.4))
	var step := length / float(count)
	var dir := Vector3(0.0, 0.0, 1.0) if along_z else Vector3(1.0, 0.0, 0.0)
	var base := center - Vector3(0.0, size.y * 0.5, 0.0) - dir * (length * 0.5 - step * 0.5)
	for k in count:
		_prop(root, "fence_panel", base + dir * step * float(k), "%s%d" % [tag, k], 90.0 if along_z else 0.0,
			Vector3(step, size.y / 1.5, 1.0))


func _build_tower(root: Node3D, pos: Vector3, tag: String) -> void:
	_prop(root, "tower", pos, tag)


func _build_hangar(root: Node3D, pos: Vector3) -> void:
	_prop(root, "hangar", pos, "Hangar")


func _build_radar(root: Node3D, pos: Vector3) -> void:
	_prop(root, "radar", pos, "Radar")


func _build_runway(root: Node3D, hz: float) -> void:
	# The model holds the strip, its markings and edge lights, and the taxiway.
	_prop(root, "runway", Vector3(0.0, GROUND_TOP_Y, hz + 4.2), "Runway")


func _build_sign(root: Node3D, pos: Vector3) -> void:
	_prop(root, "sign", pos, "Sign", 45.0)


func _build_highlight() -> void:
	highlight = MeshInstance3D.new()
	highlight.name = "SlotHighlight"
	highlight.mesh = LowPoly.torus(0.98, 0.055, 16, 6)
	var mat := LowPoly.material_unique(C_HIGHLIGHT, C_HIGHLIGHT, 2.4, true, 0.9)
	highlight.material_override = mat
	highlight.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	highlight.position = Vector3(0.0, PAD_TOP_Y + 0.04, 0.0)
	highlight.visible = false
	add_child(highlight)


func _build_clouds() -> void:
	# Thin high desert clouds that drift slowly (see _process).
	var cloud_defs: Array[Dictionary] = [
		{"pos": Vector3(-11.0, 16.0, -7.0), "scale": 1.25, "speed": 0.22},
		{"pos": Vector3(4.0, 17.5, 1.0), "scale": 0.95, "speed": 0.15},
		{"pos": Vector3(10.0, 15.0, -10.0), "scale": 0.8, "speed": 0.11},
	]
	for def in cloud_defs:
		var cloud := _prop(self, "cloud", def["pos"] as Vector3, "Cloud", 0.0, Vector3.ONE * float(def["scale"]))
		if cloud != null:
			_clouds.append({"node": cloud, "speed": float(def["speed"])})


func _build_camera() -> void:
	camera = LowPoly.create_camera(28.5)
	# Frame the plot slightly above the vertical center; UI overlays the bottom.
	camera.position = Vector3(22.0, 23.4, 22.0)
	add_child(camera)


## Frames the board (the slab, plus room above it for bombs and labels) inside `free_area`,
## the part of the viewport the HUD leaves open (viewport pixels; empty = all of it).
func fit_camera(viewport_size: Vector2i, free_area: Rect2 = Rect2()) -> void:
	if camera == null:
		return
	var view := Vector2(maxi(1, viewport_size.x), maxi(1, viewport_size.y))
	if free_area.size.x < 1.0 or free_area.size.y < 1.0:
		free_area = Rect2(Vector2.ZERO, view)
	# The board's corners on the camera plane: x right, y up, in metres.
	var half_x := float(cols) * SLOT_SPACING * 0.5 + 1.0
	var half_z := float(rows) * SLOT_SPACING * 0.5 + 1.0
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for corner in range(8):
		var p := Vector3(
			half_x if corner & 1 else -half_x,
			BOARD_CLEARANCE if corner & 2 else -SLAB_THICKNESS,
			half_z if corner & 4 else -half_z
		)
		var on_plane := Vector2(camera.basis.x.dot(p), camera.basis.y.dot(p))
		lo = lo.min(on_plane)
		hi = hi.max(on_plane)
	# The orthographic size is the view height in metres; keep an 8 percent margin.
	camera.size = maxf((hi.x - lo.x) * view.y / free_area.size.x, (hi.y - lo.y) * view.y / free_area.size.y) * 1.08
	# Slide the camera on its plane so the board's centre lands on the free area's centre.
	var shift := (free_area.get_center() - view * 0.5) * camera.size / view.y
	var centre := (lo + hi) * 0.5
	camera.position = camera.basis.x * (centre.x - shift.x) + camera.basis.y * (centre.y + shift.y) + camera.basis.z * 40.0


func _process(delta: float) -> void:
	_time += delta
	for spin in _spinners:
		(spin["node"] as Node3D).rotate(spin["axis"] as Vector3, float(spin["speed"]) * delta)
	for cloud in _clouds:
		var node := cloud["node"] as Node3D
		node.position.x += float(cloud["speed"]) * delta
		if node.position.x > 15.0:
			node.position.x = -15.0
	if highlight.visible:
		var pulse := 0.55 + 0.45 * sin(_time * 6.0)
		var mat := highlight.material_override as StandardMaterial3D
		if mat != null:
			mat.albedo_color.a = pulse
			mat.emission_energy_multiplier = 1.4 + pulse * 1.6


func rebuild(p_cols: int, p_rows: int) -> void:
	cols = maxi(1, p_cols)
	rows = maxi(1, p_rows)
	var plate := get_node_or_null("Baseplate")
	if plate != null:
		remove_child(plate)
		plate.free()
	if slots_root != null:
		remove_child(slots_root)
		slots_root.free()
		slots_root = null
	if _props != null:
		remove_child(_props)
		_props.free()
		_props = null
		_sell_bin_root = null
	_build_baseplate()
	_build_slots()
	_build_props()


func sell_zone_center() -> Vector3:
	if _sell_bin_root != null and is_instance_valid(_sell_bin_root):
		return _sell_bin_root.global_position
	return Vector3(6.0, BaseWorld.PAD_TOP_Y, 0.0)


func set_sell_highlight(active: bool) -> void:
	# Called on every drag motion; only act when the state changes.
	if active == _sell_lit or _sell_bin_root == null or not is_instance_valid(_sell_bin_root):
		return
	_sell_lit = active
	_sell_bin_root.scale = Vector3.ONE * (1.18 if active else 1.0)
	for child in _sell_bin_root.find_children("*", "MeshInstance3D", true, false):
		(child as MeshInstance3D).material_overlay = _sell_glow if active else null


func show_slot_highlight(index: int) -> void:
	if index < 0:
		highlight.visible = false
		return
	highlight.position = slot_position(index) + Vector3(0.0, 0.045, 0.0)
	highlight.visible = true


func hide_slot_highlight() -> void:
	highlight.visible = false
