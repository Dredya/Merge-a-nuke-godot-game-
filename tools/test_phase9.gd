extends Node

## Phase 9 QA test: 100-tier data, bomb factory, base UI, milestones,
## tier-100 screen glow, removal of buying, shop content and save round-trip.
##
## Run: godot --headless --path . tools/test_phase9.tscn

const BASE_NAMES := [
	"Classic", "Steel", "Tech", "Gold Missile", "Plasma Core",
	"Neon Warhead", "Ion", "Crystal", "Antimatter", "Solar Flare",
	"Void", "Quantum Nuke", "Star Core", "Galaxy", "Omega Nuke",
]
const BASE_IDS := [
	"classic", "steel", "tech", "gold_missile", "plasma_core",
	"neon_warhead", "ion", "crystal", "antimatter", "solar_flare",
	"void", "quantum", "star_core", "galaxy", "omega",
]
const MILESTONES := {
	25: "Hyper",
	50: "Apex",
	75: "Transcendent",
	100: "Singularity",
}

var _failures: int = 0
var _max_triangles: int = 0
var _max_triangle_tier: int = 0
var _base: Control
var _main: Node


func _ready() -> void:
	if not SaveManager.save_path.begins_with("user://test_"):
		push_error("Refusing to run: SaveManager is not on test files")
		get_tree().quit(1)
		return
	_run.call_deferred()


func _run() -> void:
	_test_data()
	_test_factory()
	_test_models()

	var packed: PackedScene = load("res://scenes/main.tscn")
	if packed == null:
		push_error("Missing main scene")
		_finish()
		return
	_main = packed.instantiate()
	add_child(_main)
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	_base = get_tree().root.find_child("BaseScreen", true, false) as Control
	if _base == null:
		_fail("base screen could not be instantiated")
		_finish()
		return

	_prepare_base()
	await get_tree().process_frame
	await _test_base_ui()
	await _test_shop()
	_test_save_roundtrip()
	_test_load_grid()
	await _test_reset()
	_finish()


# --- Data -------------------------------------------------------------------

func _test_data() -> void:
	var issues: Array[String] = []
	var climbed := 0
	for tier in range(1, 101):
		var data := GameState.get_tier(tier)
		if data == null:
			issues.append("missing tier %d" % tier)
			continue
		climbed += 1
		if data.tier != tier:
			issues.append("tier %d has tier field %d" % [tier, data.tier])
		if data.name.is_empty():
			issues.append("tier %d has empty name" % tier)
		if data.build_id.is_empty():
			issues.append("tier %d has empty build_id" % tier)
		if data.color.a <= 0.0:
			issues.append("tier %d has transparent primary color" % tier)
		var expected_income := pow(2.0, float(tier - 1))
		var tolerance := maxf(1.0e-6, expected_income * 1.0e-9)
		if absf(data.income_per_sec - expected_income) > tolerance:
			issues.append("tier %d income %.6f != %.6f" % [tier, data.income_per_sec, expected_income])
		var expected_id := "procedural"
		if tier <= 15:
			expected_id = BASE_IDS[tier - 1]
			if data.name != BASE_NAMES[tier - 1]:
				issues.append("tier %d name %s != %s" % [tier, data.name, BASE_NAMES[tier - 1]])
		elif tier == 100:
			expected_id = "singularity"
			if data.name != "Singularity":
				issues.append("tier 100 name is not Singularity")
		else:
			var expected_name := str(MILESTONES.get(tier, Economy.format_number(expected_income)))
			if data.name != expected_name:
				issues.append("tier %d name %s != %s" % [tier, data.name, expected_name])
		if data.build_id != expected_id:
			issues.append("tier %d build_id %s != %s" % [tier, data.build_id, expected_id])
	_check(climbed == 100 and issues.is_empty(), "data: 100 sequential tiers with valid names, colors, income, build ids")
	for issue in issues:
		print("      ", issue)

	for tier in [25, 50, 75, 100]:
		var data := GameState.get_tier(tier)
		_check(data != null and data.name == str(MILESTONES[tier]), "data: milestone %d is %s" % [tier, MILESTONES[tier]])

	var json_text := FileAccess.get_file_as_string("res://data/nuke_tiers.json")
	_check(not json_text.contains("\"buy_cost\""), "data: no buy_cost fields")
	var tier_props := NukeTier.new().get_property_list()
	var has_buy_cost := false
	for prop in tier_props:
		if str(prop.get("name", "")) == "buy_cost":
			has_buy_cost = true
	_check(not has_buy_cost, "resource: NukeTier has no buy_cost property")
	_check(GameState.MAX_TIER == 100, "state: MAX_TIER is 100")
	_check(GameState.get_tier(101) == null, "state: tier 101 does not exist")
	_check(not GameState.has_method("try_buy_tier1"), "state: buying method removed")


# --- Bomb factory -----------------------------------------------------------

func _test_factory() -> void:
	var build_issues: Array[String] = []
	var label_issues: Array[String] = []
	# Triangle budgets per kind (art_source/blender/README.md, section 8).
	var budgets: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string("res://data/art_layout.json")) as Dictionary)["budget"]
	for tier in range(1, 101):
		var data := GameState.get_tier(tier)
		var bomb := BombFactory.build(tier, false, data)
		if bomb == null:
			build_issues.append("tier %d did not build" % tier)
			continue
		var triangles := _count_triangles(bomb.get_node("Bob/Visual"))
		if triangles > _max_triangles:
			_max_triangles = triangles
			_max_triangle_tier = tier
		var kind := "tier_100" if tier == 100 else ("milestone" if MILESTONES.has(tier) else "bomb")
		if triangles > int(budgets[kind]["triangles"]):
			build_issues.append("tier %d uses %d triangles, budget %d" % [tier, triangles, int(budgets[kind]["triangles"])])
		var label := bomb.find_child("TierLabel", true, false) as Label3D
		var expected_label := Economy.format_number(pow(2.0, float(tier - 1)))
		if label == null or label.text != expected_label:
			label_issues.append("tier %d label mismatch (got %s expected %s)" % [tier, label.text if label != null else "<null>", expected_label])
		if tier == 100 and bomb.find_child("Spin_SingularityShards", true, false) == null:
			build_issues.append("tier 100 missing Spin_SingularityShards")
		if tier == 15 and bomb.find_child("Spin_SingularityShards", true, false) != null:
			build_issues.append("tier 15 incorrectly has Spin_SingularityShards")
		bomb.free()

	_check(build_issues.is_empty(), "factory: all 100 tiers build within their triangle budgets (max %d at tier %d)" % [_max_triangles, _max_triangle_tier])
	for issue in build_issues:
		print("      ", issue)
	_check(label_issues.is_empty(), "factory: every bomb label matches its tier number")

	# Tier 4 is a Blender model, tier 50 (for now) a code-built bomb.
	for tier in [4, 50]:
		var first := BombFactory.build(tier, false, GameState.get_tier(tier))
		var second := BombFactory.build(tier, false, GameState.get_tier(tier))
		var body_a := first.find_child("Body", true, false) as MeshInstance3D
		var body_b := second.find_child("Body", true, false) as MeshInstance3D
		_check(
			body_a != null and body_b != null and body_a.mesh == body_b.mesh
				and body_a.get_active_material(0) == body_b.get_active_material(0),
			"factory: same-tier bombs (tier %d) reuse mesh and material resources" % tier
		)
		first.free()
		second.free()


# --- Models -----------------------------------------------------------------

## Every model in the manifest loads with the meshes, surfaces (and the game material of the
## same name), markers and moving parts the manifest declares; deck slot markers sit on
## BaseWorld.slot_position().
func _test_models() -> void:
	var issues: Array[String] = []
	var models := Models.manifest()
	for key: String in models:
		var info: Dictionary = models[key]
		var path := Models.ROOT + key + ".glb"
		if FileAccess.file_exists(path) and not FileAccess.file_exists(path + ".import"):
			# An artist's new model that this checkout has not imported yet.
			print("      note: %s is not imported yet (godot --headless --path . --import)" % key)
			continue
		var model := Models.instance(key)
		if model == null:
			issues.append("%s does not load" % key)
			continue
		var nodes: Dictionary = info.get("nodes", {})
		for node_name: String in nodes:
			var mesh := model.get_node_or_null(node_name) as MeshInstance3D
			var surfaces: Array = (nodes[node_name] as Dictionary).get("surfaces", [])
			if mesh == null or mesh.mesh.get_surface_count() != surfaces.size():
				issues.append("%s: mesh %s missing or with the wrong number of surfaces" % [key, node_name])
				continue
			for i in range(surfaces.size()):
				var want := String(surfaces[i])
				var imported := mesh.mesh.surface_get_material(i)
				var named := imported != null and imported.resource_name == want
				if not named or mesh.get_surface_override_material(i) != Models.material(want):
					issues.append("%s: %s surface %d is not %s" % [key, node_name, i, want])
		for marker: String in info.get("markers", {}):
			if model.get_node_or_null(marker) == null:
				issues.append("%s: marker %s missing" % [key, marker])
		for part: Dictionary in info.get("moving_parts", []):
			if model.get_node_or_null(String(part.get("node", ""))) == null:
				issues.append("%s: moving part %s missing" % [key, part.get("node", "")])
		if info.get("kind") == "deck":
			var board := BaseWorld.new()
			board.cols = int(info["cols"])
			board.rows = int(info["rows"])
			for i in range(board.cols * board.rows):
				var slot := model.get_node_or_null("Mk_Slot%d" % i) as Node3D
				if slot == null or slot.position.distance_to(board.slot_position(i)) > 0.001:
					issues.append("%s: Mk_Slot%d is not on slot_position(%d)" % [key, i, i])
			board.free()
		model.free()
	_check(issues.is_empty() and not models.is_empty(), "models: the %d manifest models load with their declared parts" % models.size())
	for issue in issues:
		print("      ", issue)


# --- Base UI ----------------------------------------------------------------

func _prepare_base() -> void:
	GameState.tutorial_completed = true
	GameState.daily_claimed_date = Time.get_date_string_from_system()
	SaveManager.pending_offline = 0.0
	_base.set("_daily_popup_shown", true)
	for popup_name in ["tutorial_popup", "daily_popup", "offline_popup"]:
		var popup := _base.get(popup_name) as Control
		if popup != null:
			popup.visible = false
	var auto_timer := _base.get("_auto_timer") as Timer
	if auto_timer != null:
		auto_timer.stop()
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.cash = 1000.0
	GameState.cash_changed.emit(GameState.cash)
	_base.call("_refresh_all_slots")
	_base.call("_update_hud")


func _test_base_ui() -> void:
	_check(_base.get_node_or_null("BottomControls/BottomBox/BuyBombButton") == null, "base: Buy Bomb button removed")
	var sell := _base.get("sell_button") as Button
	_check(sell != null and not sell.visible, "base: sell tray hidden until a bomb is selected")
	var hud := _base.get_node_or_null("HUD/TopMargin/TopBar/CashPanel/CashPad/CashRow/CashBox/CashAmount") as Label
	_check(hud != null, "base: cash HUD present")
	var next_bomb := _base.find_child("FreeLabel", true, false) as Label
	_check(next_bomb != null and next_bomb.text == "NEXT BOMB", "base: spawn timer reads NEXT BOMB")
	# UI slice rules: nothing tappable under 132 px, no text under 33 px (1080 canvas),
	# across the Base screen, its pop-ups on the shell overlay and the nav.
	var too_small: Array[String] = []
	for node in _main.find_children("*", "Control", true, false):
		if node is Button and (node as Button).get_combined_minimum_size().y < 132.0:
			too_small.append(str(node.name))
		elif node is Label and (node as Label).get_theme_font_size(&"font_size") < 33:
			too_small.append(str(node.name))
	_check(too_small.is_empty(), "base: tap targets >= 132 px and text >= 33 px %s" % [too_small])
	var hex := RegEx.create_from_string("#[0-9A-Fa-f]{6}")
	for path: String in ["res://scripts/base_screen.gd", "res://scripts/main.gd"]:
		_check(hex.search(FileAccess.get_file_as_string(path)) == null, "tokens: no hex colours in " + path.get_file())
	var tutorial := _base.get("tutorial_label") as Label
	_base.set("_tutorial_step", 0)
	_base.call("_show_tutorial_step")
	await get_tree().process_frame
	tutorial = _base.get("tutorial_label") as Label
	_check(
		tutorial != null and tutorial.text.to_lower().contains("free bomb") and not tutorial.text.to_upper().contains("BUY"),
		"base: tutorial describes free spawns, not buying"
	)
	var tutorial_popup := _base.get("tutorial_popup") as Control
	tutorial_popup.visible = false

	# Auto-spawn works without the buying system.
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	_base.call("_refresh_all_slots")
	await get_tree().process_frame
	_base.call("_on_auto_spawn")
	await get_tree().process_frame
	_check(GameState.slots[0] == 1, "base: free spawn places a tier 1 bomb")

	# Full-board progress state.
	for i in range(GameState.slot_count):
		GameState.slots[i] = 1
	_base.call("_refresh_all_slots")
	_base.call("_update_hud")
	var free_seconds := _base.get("free_seconds") as Label
	_check(free_seconds != null and free_seconds.text == "FULL", "base: free-bomb bar reports FULL on a full board")

	# Screen glow must be tier 100 only.
	var glow := _base.get("screen_glow") as ColorRect
	glow.visible = false
	_base.call("_play_merge_fx", 0, 15)
	await get_tree().process_frame
	_check(not glow.visible, "fx: tier 15 merge does not trigger screen glow")
	_base.call("_play_merge_fx", 0, 100)
	await get_tree().process_frame
	_check(glow.visible, "fx: tier 100 merge triggers screen glow")
	await get_tree().create_timer(0.8).timeout
	_check(not glow.visible, "fx: screen glow clears after merge")

	# Milestone toasts.
	var milestone_label := _base.get("milestone_label") as Label
	var milestone_panel := _base.get("milestone_panel") as PanelContainer
	_base.call("_show_milestone", 25)
	await get_tree().process_frame
	_check(milestone_panel.visible and milestone_label.text.to_upper().contains("HYPER"), "milestone: Hyper toast")
	_base.call("_show_milestone", 50)
	_check(milestone_label.text.to_upper().contains("APEX"), "milestone: Apex toast")
	_base.call("_show_milestone", 75)
	_check(milestone_label.text.to_upper().contains("TRANSCENDENT"), "milestone: Transcendent toast")
	_base.call("_show_milestone", 100)
	_check(milestone_label.text.to_upper().contains("SINGULARITY"), "milestone: Singularity toast")
	var toast_tween := _base.get("_milestone_tween") as Tween
	if toast_tween != null and toast_tween.is_valid():
		toast_tween.kill()
	milestone_panel.visible = false


# --- Shop -------------------------------------------------------------------

func _test_shop() -> void:
	_main.call("show_screen", "shop")
	await get_tree().process_frame
	await get_tree().process_frame
	var shop := get_tree().root.find_child("ShopScreen", true, false)
	_check(shop != null, "shop: screen instantiated")
	if shop == null:
		return
	_check(not shop.has_method("_on_buy_tier"), "shop: bomb purchase handler removed")
	var has_bombs := false
	var has_rewards := false
	var has_missions := false
	for node in shop.find_children("*", "Label", true, false):
		var label := node as Label
		if label == null:
			continue
		if label.text == "BOMBS":
			has_bombs = true
		elif label.text == "DAILY REWARD":
			has_rewards = true
		elif label.text == "MISSIONS":
			has_missions = true
	_check(not has_bombs, "shop: no bomb purchase section")
	_check(has_rewards and has_missions, "shop: rewards and missions sections remain")
	var has_buy_button := false
	for node in shop.find_children("*", "Button", true, false):
		var button := node as Button
		if button != null and button.text.to_upper().begins_with("BUY"):
			has_buy_button = true
	_check(not has_buy_button, "shop: no buy buttons")


# --- Save round-trip --------------------------------------------------------

func _test_save_roundtrip() -> void:
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.slots[0] = 100
	GameState.cash = 987654.0
	SaveManager.pending_offline = 0.0
	SaveManager.save()
	GameState.slots[0] = 0
	GameState.cash = 0.0
	SaveManager.load_save()
	_check(GameState.slots[0] == 100, "save: tier 100 round-trips through save/load")
	_check(absf(GameState.cash - 987654.0) < 0.5, "save: cash round-trips through save/load")


func _test_load_grid() -> void:
	# A save that claims a maxed grid but has level 0 upgrades must load as the
	# base board instead of handing out free slots.
	for upgrade in Economy.upgrades:
		if upgrade is Dictionary:
			Economy.upgrade_levels[str(upgrade.get("id", ""))] = 0
	GameState.slot_count = GameState.MAX_SLOTS
	GameState.slots.resize(GameState.MAX_SLOTS)
	for i in range(GameState.slots.size()):
		GameState.slots[i] = 0
	SaveManager.save()
	GameState.slot_count = GameState.BASE_SLOTS
	GameState.slots.resize(GameState.BASE_SLOTS)
	SaveManager.load_save()
	_check(GameState.slot_count == GameState.BASE_SLOTS, "load: grid size follows upgrade level")


# --- Reset ------------------------------------------------------------------

func _test_reset() -> void:
	_main.call("show_screen", "settings")
	await get_tree().process_frame
	await get_tree().process_frame
	var settings := get_tree().root.find_child("SettingsScreen", true, false)
	_check(settings != null, "reset: settings screen instantiated")
	if settings == null:
		return
	# Simulate a player who maxed the grid upgrade.
	GameState.cash = 5000.0
	GameState.slot_count = GameState.MAX_SLOTS
	GameState.slots.resize(GameState.MAX_SLOTS)
	for i in range(GameState.slots.size()):
		GameState.slots[i] = 10
	Economy.upgrade_levels["slot_count"] = 5
	settings.call("_on_reset_confirmed")
	await get_tree().process_frame
	_check(GameState.slot_count == GameState.BASE_SLOTS, "reset: grid returns to base size")
	_check(GameState.slots.size() == GameState.BASE_SLOTS, "reset: board is the base 2x3 grid")
	_check(GameState.cash == 0.0, "reset: cash cleared")
	_check(Economy.get_upgrade_level("slot_count") == 0, "reset: grid upgrade level cleared")


# --- Helpers ----------------------------------------------------------------

func _count_triangles(root: Node) -> int:
	var total := 0
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var instance := node as MeshInstance3D
		if instance != null and instance.mesh != null:
			total += int(instance.mesh.get_faces().size() / 3)
	return total


func _finish() -> void:
	if _failures == 0:
		print("PHASE 9 TEST: PASS")
		get_tree().quit(0)
	else:
		print("PHASE 9 TEST: FAIL (%d)" % _failures)
		get_tree().quit(1)


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_fail(label)


func _fail(label: String) -> void:
	_failures += 1
	push_error("  FAIL  " + label)
