class_name RaidWorld
extends Node3D

## 3D raid diorama from the Blender models in assets/models/raid: the player's launch
## site, the dotted arc, and the target of the player's rank (village to galaxy).
## Shown as the framed preview on the Raid screen and full screen while a raid plays.

signal raid_complete

const PLAYER_POS := Vector3(-4.6, 0.0, 2.9)
const ENEMY_POS := Vector3(4.6, 0.0, -2.9)
const ARC_START := Vector3(-4.3, 1.5, 2.7)
const ARC_CONTROL := Vector3(0.4, 8.6, 0.2)
const ARC_END := Vector3(4.3, 1.6, -2.7)


var low_quality: bool = false
## Size of the launch site and the target (their spacing stays). The arc's ends,
## the impact ring and the mushroom follow it.
var site_scale: float = 1.0
var camera: Camera3D
var missile: Bomb
var trail: CPUParticles3D
# 0 village, 1 city, 2 country, 3 planet, 4 galaxy.
var target_index: int = 1
# The player's biggest bomb; shown as the raid missile.
var player_tier: int = 1
# Ground-level shockwave height; raised for the galaxy so the ring reads in space.
var impact_ring_y: float = 0.25

# Desert biome colours shared with the base screen.
const C_SKY_TOP := Color("#6FA8D8")
const C_SKY_HORIZON := Color("#E8D4A8")
const C_SAND := Color("#D6BF96")

var _launching: bool = false
## Exhaust when the effect models exist: fx/flame at the nozzle, fx/smoke puffs on the path.
var _flame: Node3D
var _puffs: Array[Node3D] = []
## Spin_ parts of the target model (the village's windmill).
var _spinners: Array[Dictionary] = []
var _progress: float = 0.0
var _shake_time: float = 0.0
var _rng := RandomNumberGenerator.new()
## The arc for this site_scale (ARC_* are for scale 1).
var _arc_start := ARC_START
var _arc_control := ARC_CONTROL
var _arc_end := ARC_END
## World points the camera keeps in frame: model bounds and the arc.
var _frame_points: PackedVector3Array = []


func setup(quality_low: bool = false, highest_tier: int = 0, sites: float = 1.0) -> void:
	low_quality = quality_low
	site_scale = sites
	# The arc leaves the gantry top and lands on the target's top, both scaled.
	_arc_start = PLAYER_POS + (ARC_START - PLAYER_POS) * site_scale
	_arc_end = ENEMY_POS + (ARC_END - ENEMY_POS) * site_scale
	_arc_control = ARC_CONTROL + Vector3(0.0, (site_scale - 1.0) * 2.0, 0.0)
	target_index = _target_index_for(highest_tier)
	player_tier = clampi(highest_tier, 1, GameState.MAX_TIER)
	_rng.randomize()
	add_child(LowPoly.create_environment(not low_quality, C_SKY_TOP, C_SKY_HORIZON, C_SAND, C_SKY_HORIZON))
	add_child(LowPoly.create_sun(Color("#FFF1D6"), 1.25))
	_build_ground()
	_build_player_base()
	_build_enemy_base()
	_build_dotted_arc()
	_build_missile()
	_build_clouds()
	_build_camera()


## Map the player's best-ever tier onto a raid target scale.
func _target_index_for(highest_tier: int) -> int:
	if highest_tier >= 100:
		return 4
	if highest_tier >= 75:
		return 3
	if highest_tier >= 50:
		return 2
	if highest_tier >= 25:
		return 1
	return 0


func _build_ground() -> void:
	var island := Models.instance("raid/raid_ground")
	if island != null:
		island.position = Vector3(0.0, -1.5, 0.0)
		add_child(island)


func _build_player_base() -> void:
	var root := Node3D.new()
	root.name = "PlayerSite"
	root.position = PLAYER_POS
	root.scale = Vector3.ONE * site_scale
	add_child(root)
	var launcher := Models.instance("raid/launcher")
	if launcher != null:
		root.add_child(launcher)


func _build_enemy_base() -> void:
	var root := Node3D.new()
	root.name = "EnemyTarget"
	root.position = ENEMY_POS
	root.scale = Vector3.ONE * site_scale
	add_child(root)
	var model := _target_model()
	if model != null:
		root.add_child(model)
	else:
		push_warning("RaidWorld: no raid target model for target_index %d" % target_index)


## The Blender model for this target (manifest kind raid_target with this target_index).
func _target_model() -> Node3D:
	var models := Models.manifest()
	for key: String in models:
		var info: Dictionary = models[key]
		if info.get("kind") != "raid_target" or int(info.get("target_index", -1)) != target_index:
			continue
		var model := Models.instance(key)
		if model == null:
			return null
		for part: Dictionary in info.get("moving_parts", []):
			var node := model.get_node_or_null(String(part.get("node", ""))) as Node3D
			if node != null and part.get("kind") == "spin":
				var axis: Array = part["axis"]
				_spinners.append({"node": node, "axis": Vector3(axis[0], axis[1], axis[2]).normalized(), "speed": float(part["speed"])})
		# The ring and the mushroom start at the target's Mk_Fx (its ground).
		var fx: Array = (info.get("markers", {}) as Dictionary).get("Mk_Fx", [0.0, impact_ring_y, 0.0])
		impact_ring_y = float(fx[1]) * site_scale
		return model
	return null


func _build_dotted_arc() -> void:
	var dot_mat := LowPoly.material(Color.WHITE, 0.0, 0.2, Color.WHITE, 2.2, true, 0.95)
	var glow_mat := LowPoly.material(Color("#B6F23C"), 0.0, 0.2, Color("#B6F23C"), 2.6, true, 0.85)
	var dash_mesh := LowPoly.sphere(0.085, 6, 3)
	for i in range(22):
		var t := float(i) / 21.0
		var pos := _arc_point(t)
		LowPoly.add_mesh(self, dash_mesh, dot_mat, pos, Vector3.ZERO, Vector3.ONE, "PathDot%d" % i)
		# Stylized corridor: a parallel lime guide line.
		var side := _arc_side(t)
		LowPoly.add_mesh(self, LowPoly.sphere(0.05, 4, 2), glow_mat, pos + side * 0.35, Vector3.ZERO, Vector3.ONE, "GuideDot%d" % i)
	# Arrowheads mark the launch direction along the corridor.
	for i in range(4):
		var t := 0.18 + float(i) * 0.22
		var pos := _arc_point(t)
		var fwd := (_arc_point(t + 0.03) - pos).normalized()
		LowPoly.add_mesh(self, LowPoly.prism(Vector3(0.16, 0.16, 0.16)), glow_mat, pos + Vector3(0.0, 0.18, 0.0), Vector3(0.0, rad_to_deg(atan2(fwd.x, fwd.z)), 0.0), Vector3.ONE, "Arrow%d" % i)


func _build_missile() -> void:
	# Show the player's biggest bomb, not a fixed tier.
	missile = BombFactory.build(player_tier, low_quality, GameState.get_tier(player_tier))
	missile.name = "RaidMissile"
	missile.scale = Vector3.ONE * 2.0
	add_child(missile)
	# The value label would ride ahead of the turned nose; the flight shows none (approved sheet).
	(missile.get_node("Bob/TierLabel") as Node3D).visible = false
	_flame = Models.instance("fx/flame")
	if _flame != null:
		# The flame points down -Y from the nozzle marker; a code-built bomb has none.
		var nozzle := missile.find_child("Mk_Nozzle", true, false) as Node3D
		(nozzle if nozzle != null else missile).add_child(_flame)
	for i in range(8):
		var puff := Models.instance("fx/smoke")
		if puff == null:
			break
		puff.scale = Vector3.ONE * (0.55 + 0.13 * float(i))  # older puffs are bigger
		add_child(puff)
		_puffs.append(puff)
	if not _puffs.is_empty():
		reset_raid()
		return
	# Without the smoke model: the old particle trail.
	trail = CPUParticles3D.new()
	trail.name = "FlameTrail"
	trail.position = Vector3(0.0, -0.35, 0.0)
	trail.amount = 22
	trail.lifetime = 0.45
	trail.one_shot = false
	trail.emitting = false
	trail.local_coords = false
	trail.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	trail.emission_sphere_radius = 0.12
	trail.direction = Vector3(0.0, -1.0, 0.0)
	trail.spread = 25.0
	trail.gravity = Vector3(0.0, -0.5, 0.0)
	trail.initial_velocity_min = 0.1
	trail.initial_velocity_max = 0.4
	trail.scale_amount_min = 0.10
	trail.scale_amount_max = 0.24
	trail.color = Color("#FF9A3D")
	trail.mesh = LowPoly.sphere(1.0, 4, 2)
	trail.material_override = LowPoly.material(Color("#FF9A3D"), 0.0, 0.2, Color("#FF6A3D"), 3.0, true)
	trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	missile.add_child(trail)
	reset_raid()


func _build_clouds() -> void:
	# The base screen's cloud model, a little smaller.
	for pos: Vector3 in [Vector3(-8.0, 9.0, -4.0), Vector3(6.0, 10.0, 3.0), Vector3(10.0, 8.5, -8.0)]:
		var cloud := Models.instance("base/cloud")
		if cloud != null:
			cloud.position = pos
			cloud.scale = Vector3.ONE * 0.75
			add_child(cloud)


func _build_camera() -> void:
	camera = LowPoly.create_camera(16.0)
	camera.position = Vector3(16.0, 14.0, 16.0)
	camera.rotation_degrees = Vector3(-32.0, 45.0, 0.0)
	add_child(camera)


func _arc_point(t: float) -> Vector3:
	var u := 1.0 - t
	return u * u * _arc_start + 2.0 * u * t * _arc_control + t * t * _arc_end


func _arc_side(t: float) -> Vector3:
	var pos := _arc_point(t)
	var next := _arc_point(clampf(t + 0.02, 0.0, 1.0))
	var fwd := (next - pos).normalized()
	return fwd.cross(Vector3.UP).normalized()


func launch() -> void:
	if _launching:
		return
	_launching = true
	reset_raid()
	_set_exhaust(true)
	var tween := create_tween()
	tween.tween_method(_set_progress, 0.0, 1.0, 1.2).set_trans(Tween.TRANS_LINEAR)
	await tween.finished
	_set_exhaust(false)
	missile.visible = false
	_explode(_arc_end)
	await get_tree().create_timer(0.55).timeout
	_launching = false
	raid_complete.emit()


func reset_raid() -> void:
	if missile != null:
		missile.visible = true
	_set_progress(0.0)
	_set_exhaust(false)


## Flame and trail on while flying. Low quality keeps the flame (one mesh) but drops the trail.
func _set_exhaust(on: bool) -> void:
	if _flame != null:
		_flame.visible = on
	if trail != null:
		trail.emitting = on and not low_quality
	if not on:
		for puff in _puffs:
			puff.visible = false


func _set_progress(value: float) -> void:
	_progress = value
	if missile == null:
		return
	missile.position = _arc_point(value)
	# The nose (+Y of every bomb) follows the path: the arc's tangent.
	var heading := (1.0 - value) * (_arc_control - _arc_start) + value * (_arc_end - _arc_control)
	missile.quaternion = Quaternion(Vector3.UP, heading.normalized())
	for i in range(_puffs.size()):
		var t := value - 0.085 - 0.058 * float(i)
		_puffs[i].visible = _launching and not low_quality and t >= 0.0
		_puffs[i].position = _arc_point(maxf(t, 0.0))


func _explode(pos: Vector3) -> void:
	_shake_time = 0.42
	var flash := MeshInstance3D.new()
	# fx/flash has radius 0.38: x1.45 gives the raid's 0.55.
	flash.mesh = Models.mesh("fx/flash", LowPoly.sphere(0.38, 8, 4))
	flash.scale = Vector3.ONE * 1.45
	flash.material_override = LowPoly.material_unique(Color("#FFF3B0"), Color("#FF9A3D"), 5.0, true, 0.95)
	flash.position = pos
	add_child(flash)
	var flash_tween := create_tween()
	flash_tween.tween_property(flash, "scale", Vector3.ONE * 3.5, 0.22)
	flash_tween.parallel().tween_property(flash.material_override as StandardMaterial3D, "albedo_color:a", 0.0, 0.3)
	flash_tween.finished.connect(func(): flash.queue_free())

	var ring := MeshInstance3D.new()
	# fx/ring has radius 0.45: the scales below are x1.78 to give the raid's 0.8.
	ring.mesh = Models.mesh("fx/ring", LowPoly.torus(0.45, 0.05, 18, 5))
	ring.material_override = LowPoly.material_unique(Color("#FF9A3D"), Color("#FF6A3D"), 2.8, true, 0.9)
	ring.position = Vector3(pos.x, impact_ring_y, pos.z)
	ring.scale = Vector3.ONE * 0.53
	add_child(ring)
	var ring_tween := create_tween()
	ring_tween.tween_property(ring, "scale", Vector3.ONE * 5.7 * site_scale, 0.5)
	ring_tween.parallel().tween_property(ring.material_override as StandardMaterial3D, "albedo_color:a", 0.0, 0.55)
	ring_tween.finished.connect(func(): ring.queue_free())

	var cloud := Models.instance("fx/mushroom")
	if cloud != null:
		cloud.position = Vector3(ENEMY_POS.x, impact_ring_y, ENEMY_POS.z)
		cloud.scale = Vector3.ONE * 0.2
		add_child(cloud)
		var cloud_tween := create_tween()
		cloud_tween.tween_property(cloud, "scale", Vector3.ONE * 1.4 * site_scale, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		cloud_tween.tween_interval(0.9)
		cloud_tween.tween_property(cloud, "scale", Vector3.ZERO, 0.3).set_trans(Tween.TRANS_SINE)
		cloud_tween.finished.connect(cloud.queue_free)

	if not low_quality:
		var particles := CPUParticles3D.new()
		particles.position = pos
		particles.amount = 64
		particles.lifetime = 1.0
		particles.one_shot = true
		particles.explosiveness = 1.0
		particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		particles.emission_sphere_radius = 0.35
		particles.direction = Vector3(0.0, 1.0, 0.0)
		particles.spread = 180.0
		particles.gravity = Vector3(0.0, -7.0, 0.0)
		particles.initial_velocity_min = 3.5
		particles.initial_velocity_max = 8.0
		particles.scale_amount_min = 0.10
		particles.scale_amount_max = 0.26
		particles.color = Color("#FF9A3D")
		particles.mesh = Models.mesh("fx/spark", LowPoly.sphere(1.0, 4, 2))
		particles.material_override = LowPoly.material(Color("#FF9A3D"), 0.0, 0.2, Color("#FF6A3D"), 3.2, true)
		particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(particles)
		particles.emitting = true
		get_tree().create_timer(1.6).timeout.connect(particles.queue_free)


## Frames the launch site, the target and the arc as tightly as `margin` allows.
## yaw 45 lays the two sites side by side (the wide preview); a smaller yaw stacks
## them corner to corner, which fills a tall full-screen view.
func fit_camera(viewport_size: Vector2i, yaw_deg: float = 45.0, pitch_deg: float = -32.0, margin: float = 1.1) -> void:
	if camera == null:
		return
	if _frame_points.is_empty():
		_collect_frame_points()
	var basis := Basis.from_euler(Vector3(deg_to_rad(pitch_deg), deg_to_rad(yaw_deg), 0.0))
	var right := basis.x
	var up := basis.y
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p in _frame_points:
		var q := Vector2(p.dot(right), p.dot(up))
		lo = lo.min(q)
		hi = hi.max(q)
	var mid := (lo + hi) * 0.5
	var extent := hi - lo
	var aspect := float(viewport_size.x) / float(maxi(1, viewport_size.y))
	camera.rotation_degrees = Vector3(pitch_deg, yaw_deg, 0.0)
	# Orthographic: the centre of the frame is placed on the view axis, well back.
	camera.position = right * mid.x + up * mid.y + basis.z * 40.0
	# Camera3D keeps the height: size is the visible height in world units.
	camera.size = maxf(extent.y, extent.x / maxf(aspect, 0.01)) * margin


func _collect_frame_points() -> void:
	_frame_points.clear()
	for root_name: String in ["PlayerSite", "EnemyTarget"]:
		var root := get_node_or_null(root_name) as Node3D
		if root == null:
			continue
		for node in root.find_children("*", "VisualInstance3D", true, false):
			var visual := node as VisualInstance3D
			var box := visual.global_transform * visual.get_aabb()
			for k in range(8):
				_frame_points.append(box.get_endpoint(k))
	for k in range(11):
		var p := _arc_point(float(k) / 10.0)
		# Room for the missile body around the path.
		_frame_points.append(p + Vector3.UP * 0.9)
		_frame_points.append(p - Vector3.UP * 0.6)


func _process(delta: float) -> void:
	for spinner in _spinners:
		(spinner["node"] as Node3D).rotate(spinner["axis"] as Vector3, float(spinner["speed"]) * delta)
	if _shake_time <= 0.0:
		return
	_shake_time -= delta
	if _shake_time > 0.0:
		camera.h_offset = _rng.randf_range(-0.16, 0.16)
		camera.v_offset = _rng.randf_range(-0.16, 0.16)
	else:
		camera.h_offset = 0.0
		camera.v_offset = 0.0
