extends SceneTree

## Windowed check: renders the imported models with the light, sky and camera of the game
## (numbers copied from scripts/low_poly.gd, base_world.gd and raid_world.gd) and saves a PNG.
## godot --path . --resolution 540x960 --script capture.gd -- <mode> <out.png> [keys]
## Modes: board, board_raw (imported materials untouched), board_low, raid, impact, swatch,
## swatch_srgb, lineup (a row of bombs; keys = up to ten manifest keys separated by commas,
## default the reference slice) and model (one model framed to its size; keys = its key).
## run_check.py drives all of this; see art_source/blender/README.md.

const MODELS := "res://assets/models/"
const SLOT_SPACING := 2.55
const PAD_TOP_Y := 0.16

var _mode := "board"
var _out := "res://shot.png"
var _frames := 0
var _manifest: Dictionary
var _mats: Dictionary
var _lods_seen := 0
var _keys: PackedStringArray = []


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		_mode = args[0]
	if args.size() > 1:
		_out = args[1]
	if args.size() > 2:
		_keys = args[2].split(",", false)
	_manifest = JSON.parse_string(FileAccess.get_file_as_string(MODELS + "manifest.json"))["models"]
	_mats = make_materials()
	var world := Node3D.new()
	root.add_child(world)
	match _mode:
		"swatch", "swatch_srgb":
			_build_swatch(world)
		"lineup":
			_build_lineup(world)
		"model":
			_build_model(world)
		"raid", "impact":
			_build_raid(world, _mode == "impact")
		_:
			_build_board(world, _mode != "board_raw", _mode == "board_low")


# ---- what the loader of the game has to do ---------------------------------------------

## The four materials (plus the shadow) the game owns. Colours come from the vertices.
static func make_materials() -> Dictionary:
	var paint := StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true
	paint.roughness = 0.45
	var metal := StandardMaterial3D.new()
	metal.vertex_color_use_as_albedo = true
	metal.roughness = 0.3
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.vertex_color_use_as_albedo = true
	glow.albedo_color = Color(1.35, 1.35, 1.35)  # above 1 so bright parts pass the glow threshold
	var glass := StandardMaterial3D.new()
	glass.vertex_color_use_as_albedo = true
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.albedo_color = Color(1, 1, 1, 0.4)
	glass.roughness = 0.1
	var shadow := StandardMaterial3D.new()
	shadow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	shadow.vertex_color_use_as_albedo = true
	shadow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var mats := {"MN_Paint": paint, "MN_Metal": metal, "MN_Glow": glow, "MN_Glass": glass, "MN_Shadow": shadow}
	for mat: StandardMaterial3D in mats.values():
		# The files carry sRGB-encoded vertex colours, so that the OpenGL renderer (which
		# always reads them as sRGB) and the Mobile renderer show the same thing.
		mat.vertex_color_is_srgb = true
	return mats


## Instances a model and swaps the material of every surface for the game material of the
## same name.
func spawn(key: String, override_materials: bool = true) -> Node3D:
	var packed := load(MODELS + key + ".glb") as PackedScene
	var node := packed.instantiate() as Node3D
	for child in node.get_children():
		var mi := child as MeshInstance3D
		if mi == null:
			continue
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for s in mi.mesh.get_surface_count():
			var data := RenderingServer.mesh_get_surface(mi.mesh.get_rid(), s)
			if data.has("lods"):
				_lods_seen += (data["lods"] as Array).size()
			if override_materials:
				var slot := mi.mesh.surface_get_material(s).resource_name
				mi.set_surface_override_material(s, _mats[slot])
	# Turn the moving parts a little, about the axis and pivot the manifest gives.
	for part: Dictionary in _manifest[key]["moving_parts"]:
		var moving := node.get_node(String(part["node"])) as Node3D
		if part["kind"] == "spin":
			var a: Array = part["axis"]
			moving.rotate(Vector3(a[0], a[1], a[2]).normalized(), 0.9)
	return node


# ---- the environment of the game ---------------------------------------------------------

func _environment(world: Node3D, glow: bool, neutral: bool = false) -> void:
	var env := Environment.new()
	if neutral:
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color("#808080")
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color.WHITE
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	else:
		var sky_material := ProceduralSkyMaterial.new()
		sky_material.sky_top_color = Color("#6FA8D8")
		sky_material.sky_horizon_color = Color("#E8D4A8")
		sky_material.sky_curve = 0.18
		sky_material.ground_bottom_color = Color("#D6BF96")
		sky_material.ground_horizon_color = Color("#E8D4A8")
		sky_material.sun_angle_max = 0.0
		sky_material.sun_curve = 0.1
		var sky := Sky.new()
		sky.sky_material = sky_material
		env.background_mode = Environment.BG_SKY
		env.sky = sky
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		env.ambient_light_energy = 0.55
		env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY if glow else Environment.REFLECTION_SOURCE_DISABLED
		env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		env.tonemap_white = 2.4
		env.glow_enabled = glow
		env.glow_intensity = 0.45
		env.glow_strength = 0.85
		env.glow_bloom = 0.12
		env.glow_hdr_threshold = 1.1
		env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-52.0, -38.0, 0.0)
		sun.light_color = Color("#FFF1D6")
		sun.light_energy = 1.25
		sun.shadow_enabled = false
		world.add_child(sun)
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	world.add_child(world_env)


func _camera(world: Node3D, size: float, pos: Vector3, pitch: float = -35.0) -> Camera3D:
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = size
	camera.position = pos
	camera.rotation_degrees = Vector3(pitch, 45.0, 0.0)
	camera.near = 0.1
	camera.far = 120.0
	camera.current = true
	world.add_child(camera)
	return camera


func _bomb(world: Node3D, key: String, pos: Vector3, scale: float, override_materials: bool, shadows: bool) -> Node3D:
	var bomb := spawn(key, override_materials)
	bomb.position = pos
	bomb.scale = Vector3.ONE * scale
	world.add_child(bomb)
	if shadows:
		var shadow := spawn("fx/blob_shadow", override_materials)
		shadow.position = Vector3(pos.x, pos.y + 0.035 - 0.05, pos.z)
		shadow.scale = Vector3.ONE * float(_manifest[key]["shadow_radius"]) * scale
		world.add_child(shadow)
	return bomb


# ---- scenes -----------------------------------------------------------------------------

func _build_board(world: Node3D, override_materials: bool, low: bool) -> void:
	_environment(world, not low)
	_camera(world, 18.0, Vector3(22.0, 23.4, 22.0))
	var ground := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 20.0
	cyl.bottom_radius = 19.2
	cyl.height = 1.8
	ground.mesh = cyl
	var sand := StandardMaterial3D.new()
	sand.albedo_color = Color("#D6BF96")
	sand.roughness = 0.95
	ground.material_override = sand
	ground.position = Vector3(0.0, -1.9 - 0.9, 0.0)
	world.add_child(ground)
	world.add_child(spawn("base/deck_2x3", override_materials))
	var bombs := ["bombs/bomb_001", "bombs/bomb_004", "bombs/bomb_006", "", "bombs/bomb_022", "bombs/bomb_025"]
	for i in bombs.size():
		if bombs[i] == "":
			continue
		var col := i % 2
		var row := i / 2
		var pos := Vector3((float(col) - 0.5) * SLOT_SPACING, PAD_TOP_Y + 0.05, (float(row) - 1.0) * SLOT_SPACING)
		_bomb(world, bombs[i], pos, 1.15, override_materials, not low)


func _build_lineup(world: Node3D) -> void:
	_environment(world, true)
	var keys: Array = ["bombs/bomb_001", "bombs/bomb_004", "bombs/bomb_006", "bombs/bomb_020", "bombs/bomb_021",
		"bombs/bomb_022", "bombs/bomb_023", "bombs/bomb_024", "bombs/bomb_025"]
	if not _keys.is_empty():
		keys = Array(_keys)
	var step := 1.6
	var right := Vector3(1.0, 0.0, -1.0).normalized()   # runs to the right on screen
	var width := 10.0 * step + 1.0                       # always the scale of a row of ten
	var view := Vector2(DisplayServer.window_get_size())
	_camera(world, width * view.y / view.x, Vector3(20.0, 20.0 + 0.75, 20.0))
	var slab := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(width, 0.3, 2.3)
	slab.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#7B8088")
	mat.roughness = 0.9
	slab.material_override = mat
	slab.rotation_degrees.y = 45.0
	slab.position = Vector3(0.0, -0.15, 0.0)
	world.add_child(slab)
	for i in keys.size():
		_bomb(world, keys[i], right * (float(i) - float(keys.size() - 1) * 0.5) * step + Vector3(0, 0.05, 0), 1.0, true, true)


func _build_model(world: Node3D) -> void:
	# One model of any kind, framed to the size the manifest gives.
	_environment(world, true)
	var key := String(_keys[0])
	var lo: Array = _manifest[key]["bounds_min"]
	var hi: Array = _manifest[key]["bounds_max"]
	var a := Vector3(lo[0], lo[1], lo[2])
	var b := Vector3(hi[0], hi[1], hi[2])
	var centre := (a + b) * 0.5
	var view := Vector2(DisplayServer.window_get_size())
	var flat := Vector2(b.x - a.x, b.z - a.z).length()          # widest the footprint can look
	var tall := (b.y - a.y) * 0.82 + flat * 0.58
	var size := maxf(tall, flat * view.y / view.x) * 1.25 + 0.3
	var cam := _camera(world, size, centre)
	cam.position = centre + cam.basis.z * 40.0          # back along the line of sight
	world.add_child(spawn(key))


func _build_raid(world: Node3D, impact: bool) -> void:
	_environment(world, true)
	var enemy := Vector3(4.6, 0.0, -2.9)
	var cam := _camera(world, 13.0, Vector3(16.0, 14.0, 16.0), -32.0)
	cam.position += Vector3(2.4, 1.2, -2.4) if not impact else Vector3(4.6, 0.6, -2.9)
	var village := spawn("raid/target_village")
	village.position = enemy
	world.add_child(village)
	if impact:
		var cloud := spawn("fx/mushroom")
		cloud.position = enemy + Vector3(0.0, 0.06, 0.0)
		cloud.scale = Vector3.ONE * 1.4
		world.add_child(cloud)
		return
	var a := Vector3(-4.3, 1.5, 2.7)
	var c := Vector3(0.4, 8.6, 0.2)
	var b := Vector3(4.3, 1.6, -2.7)
	var t := 0.6
	var arc := func(u: float) -> Vector3: return (1.0 - u) * (1.0 - u) * a + 2.0 * (1.0 - u) * u * c + u * u * b
	var missile := spawn("bombs/bomb_004")
	var dir: Vector3 = (2.0 * (1.0 - t) * (c - a) + 2.0 * t * (b - c)).normalized()
	# The nose of every bomb model is +Y: turn +Y onto the direction of flight.
	missile.quaternion = Quaternion(Vector3.UP, dir)
	missile.position = arc.call(t)
	missile.scale = Vector3.ONE * 2.0
	world.add_child(missile)
	var flame := spawn("fx/flame")
	missile.get_node("Mk_Nozzle").add_child(flame)   # the flame points down the -Y of the missile
	for i in range(1, 8):
		var puff := spawn("fx/smoke")
		puff.position = arc.call(t - 0.085 - 0.058 * float(i))
		puff.scale = Vector3.ONE * (0.42 + 0.13 * float(i))
		world.add_child(puff)


func _build_swatch(world: Node3D) -> void:
	_environment(world, false, true)
	var cam := _camera(world, 4.0, Vector3(3.0, 10.0, 0.6), -90.0)
	cam.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	var packed := load("res://dev/swatch.glb") as PackedScene
	var node := packed.instantiate() as Node3D
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.vertex_color_use_as_albedo = true
	flat.vertex_color_is_srgb = _mode == "swatch_srgb"
	(node.get_child(0) as MeshInstance3D).material_override = flat
	world.add_child(node)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 40:
		return false
	var image := root.get_texture().get_image()
	image.save_png(_out)
	print("CAPTURE ", _mode, " saved ", _out, " ", image.get_size(), " lods_seen=", _lods_seen)
	if _mode.begins_with("swatch"):
		var wanted := ["#E5392B", "#FFC83D", "#151A30", "#F2F6FF", "#4FE0FF", "#808080"]
		var cam := root.get_camera_3d()
		for row in 2:
			for i in wanted.size():
				var px := cam.unproject_position(Vector3(float(i) * 1.2, 0.0, float(row) * 1.2))
				var got := image.get_pixelv(Vector2i(px))
				var want := Color(wanted[i])
				var diff := maxf(absf(got.r - want.r), maxf(absf(got.g - want.g), absf(got.b - want.b))) * 255.0
				print("CAPTURE SWATCH row %d %s rendered %s  max channel error %.1f / 255" % [row, wanted[i], got.to_html(false), diff])
	quit()
	return true
