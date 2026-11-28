extends Control

## Base screen: 3D plot, touch drag/merge, HUD, merge effects and retention popups.

const FONT_PATH := "res://assets/fonts/LilitaOne-Regular.ttf"
const DRAG_LIFT := 0.55
const PICK_RADIUS := 1.18
## Radius of the upright capsule a tap is tested against: the widest bomb (0.62 x 1.15) and a bit.
const PICK_CAPSULE_RADIUS := 0.8
const INCOME_LABEL_POOL := 14
## A press that moves less than this many pixels is treated as a tap (select),
## not a drag.
const TAP_MOVE_THRESHOLD := 16.0
## Width of the offline pop-up's ribbon and close-button overhangs (Figma frame).
const POPUP_OVERHANG := Vector2(72.0, 54.0)

@onready var world_view: SubViewportContainer = $WorldView
@onready var sub_viewport: SubViewport = $WorldView/SubViewport
@onready var plot_input: Control = $PlotInput
@onready var flash_overlay: ColorRect = $FlashOverlay
@onready var screen_glow: ColorRect = $ScreenGlow
@onready var top_hud: Control = $HUD/TopMargin
@onready var cash_label: Label = $HUD/TopMargin/TopBar/CashPanel/CashPad/CashRow/CashBox/CashAmount
@onready var income_label: Label = $HUD/TopMargin/TopBar/CashPanel/CashPad/CashRow/CashBox/IncomeRow/IncomeLabel
@onready var lock_button: Button = $HUD/TopMargin/TopBar/LockButton
@onready var lock_content: Control = $HUD/TopMargin/TopBar/LockButton/LockContent
@onready var lock_title: Label = $HUD/TopMargin/TopBar/LockButton/LockContent/LockText/LockTitle
@onready var lock_price_icon: Control = $HUD/TopMargin/TopBar/LockButton/LockContent/LockText/PriceRow/PriceIcon
@onready var lock_price: Label = $HUD/TopMargin/TopBar/LockButton/LockContent/LockText/PriceRow/LockPrice
@onready var lock_panel: Control = $HUD/TopMargin/TopBar/LockPanel
@onready var lock_timer_label: Label = $HUD/TopMargin/TopBar/LockPanel/LockBox/LockedText/LockTimer
@onready var event_panel: PanelContainer = $EventBannerPanel
@onready var event_banner: Label = $EventBannerPanel/EventBanner
@onready var free_progress: ProgressBar = $HUD/BottomMargin/ControlRow/FreePanel/FreePad/FreeRow/FreeBox/FreeProgress
@onready var free_seconds: Label = $HUD/BottomMargin/ControlRow/FreePanel/FreePad/FreeRow/FreeBox/FreeHead/FreeSeconds
@onready var sell_button: Button = $HUD/BottomMargin/ControlRow/SellButton
@onready var milestone_panel: PanelContainer = $MilestoneToastPanel
@onready var milestone_label: Label = $MilestoneToastPanel/MilestoneToastLabel
@onready var tutorial_popup: Control = $TutorialPopup
@onready var tutorial_label: Label = $TutorialPopup/Center/Panel/Box/TutorialLabel
@onready var tutorial_next_button: Button = $TutorialPopup/Center/Panel/Box/TutorialNextButton
@onready var daily_popup: Control = $DailyPopup
@onready var daily_day_label: Label = $DailyPopup/Center/Panel/Box/DayLabel
@onready var daily_amount_label: Label = $DailyPopup/Center/Panel/Box/AmountLabel
@onready var claim_daily_button: Button = $DailyPopup/Center/Panel/Box/ClaimDailyButton
@onready var offline_popup: Control = $OfflinePopup
@onready var offline_frame: Control = $OfflinePopup/Center/Frame
@onready var offline_panel: PanelContainer = $OfflinePopup/Center/Frame/Panel
@onready var offline_time_label: Label = $OfflinePopup/Center/Frame/Panel/Pad/Box/InfoRow/InfoText/OfflineTime
@onready var offline_amount_label: Label = $OfflinePopup/Center/Frame/Panel/Pad/Box/Well/WellRow/OfflineAmount
@onready var claim_x2_button: Button = $OfflinePopup/Center/Frame/Panel/Pad/Box/ClaimX2Button
@onready var claim_button: Button = $OfflinePopup/Center/Frame/Panel/Pad/Box/ClaimButton
@onready var close_offline_button: Button = $OfflinePopup/Center/Frame/CloseButton

var world: BaseWorld
var slot_bombs: Array[Bomb] = []
var slot_tiers: Array[int] = []

var _low_quality: bool = false
var _is_dragging: bool = false
var _is_animating: bool = false
var _drag_bomb: Bomb = null
var _drag_from: int = -1
var _drag_tier: int = 0
var _drag_offset: Vector2 = Vector2.ZERO
var _drag_start_local: Vector2 = Vector2.ZERO
var _drag_moved: bool = false
var _selected_slot: int = -1

var _ui_timer: Timer
var _ad_timer: Timer
var _income_pool: Array[Label3D] = []
var _label_font: Font
var _rng := RandomNumberGenerator.new()

var _tutorial_step: int = 0
var _pending_daily: Dictionary = {}
var _daily_popup_shown: bool = false
var _milestone_tween: Tween
var _awaiting_rewarded: bool = false
var _x2_text: String = ""
var _x2_label: Label
var _sell_label: Label
var _lock_state: int = -1  # 0 locked, 1 cooldown, 2 open; -1 forces the first apply
var _overlay_nodes: Array[Control] = []
## Figma 05-08 pieces built in code: the event chip's bonus, the daily pop-up's week of
## pips, the "you were raided" toast and the tutorial card's step label and dots.
var _event_bonus: Label
var _daily_pips: HBoxContainer
var _raided_panel: PanelContainer
var _raided_body: Label
var _raided_tween: Tween
var _tutorial_step_label: Label
var _tutorial_dots: HBoxContainer

const TUTORIAL_STEPS := [
	"A free bomb arrives every few seconds. Wait for two of the same tier.",
	"Drag a bomb onto another bomb of the same tier to merge them.",
	"Tap a bomb to select it, then press SELL to cash it in.",
	"Higher tiers earn far more cash per second.",
	"Lock your base to protect your cash from raids.",
	"Raids, missions and codes are in the other tabs.",
]


func _ready() -> void:
	_rng.randomize()
	_low_quality = AudioManager.is_low_quality()
	world = BaseWorld.new()
	world.name = "BaseWorld"
	sub_viewport.add_child(world)
	var dims := _grid_dims(GameState.slot_count)
	world.setup(_low_quality, dims.x, dims.y)
	var root_vp := get_viewport()
	if root_vp != null and not root_vp.size_changed.is_connected(_sync_viewport_size):
		root_vp.size_changed.connect(_sync_viewport_size)
	# Defer and retry: on some platforms (Android) the container/parent has not
	# been laid out yet during _ready, so the first sync can land on a 2x2
	# viewport and stay there. Re-sync after layout settles.
	call_deferred("_sync_viewport_size")
	get_tree().create_timer(0.05).timeout.connect(_sync_viewport_size)
	get_tree().create_timer(0.2).timeout.connect(_sync_viewport_size)
	_style_from_tokens()
	_restyle_retention()
	_cap_popup_widths()
	_move_to_shell_overlay()

	slot_tiers.resize(GameState.slot_count)
	slot_bombs.resize(GameState.slot_count)
	for i in range(GameState.slot_count):
		slot_tiers[i] = 0
		slot_bombs[i] = null

	_build_income_pool()
	_ensure_slot_capacity()
	_refresh_all_slots()

	plot_input.gui_input.connect(_on_plot_input)
	lock_button.pressed.connect(_on_lock_pressed)
	sell_button.pressed.connect(_on_sell_pressed)
	claim_daily_button.pressed.connect(_on_claim_daily)
	tutorial_next_button.pressed.connect(_on_tutorial_next)
	claim_x2_button.pressed.connect(_on_claim_offline_x2)
	claim_button.pressed.connect(func(): _claim_offline(1))
	# Closing the offline pop-up is the plain claim, never a loss.
	close_offline_button.pressed.connect(func(): _claim_offline(1))
	GameState.slots_changed.connect(_on_slots_changed)
	GameState.slot_count_changed.connect(_on_slot_count_changed)
	GameState.cash_changed.connect(func(_cash): _update_hud())
	Economy.income_granted.connect(_on_income_granted)
	DailyRewardManager.daily_reward_available.connect(_on_daily_reward_available)
	SaveManager.offline_earnings_ready.connect(_on_offline_ready)
	AdService.rewarded_earned.connect(_on_rewarded_earned)
	AdService.rewarded_finished.connect(_on_rewarded_finished)
	EventManager.event_changed.connect(func(_event): _update_event_banner())

	# The spawner itself runs in GameState so it keeps going on other screens.
	GameState.bomb_spawned.connect(_on_bomb_spawned)
	GameState.spawn_gate = func() -> bool: return _is_dragging or _is_animating

	_ui_timer = Timer.new()
	_ui_timer.wait_time = 0.2
	_ui_timer.autostart = true
	_ui_timer.timeout.connect(_update_hud)
	add_child(_ui_timer)

	_ad_timer = Timer.new()
	_ad_timer.wait_time = AdService.AD_INTERVAL
	_ad_timer.autostart = true
	_ad_timer.timeout.connect(_on_ad_timer_timeout)
	add_child(_ad_timer)

	_update_hud()
	_update_event_banner()
	if GameState.tutorial_completed:
		_check_pending_popups()
	else:
		_tutorial_step = 0
		_show_tutorial_step()
	get_tree().create_timer(0.6).timeout.connect(_check_pending_popups)


func _style_from_tokens() -> void:
	# Colours, icons and the odd size come from the theme's Tokens (data/ui_tokens.json).
	for popup: Control in [tutorial_popup, daily_popup, offline_popup]:
		(popup.get_node("Dim") as ColorRect).color = get_theme_color(&"dim", &"Tokens")
	_sell_label = _icon_button(sell_button, "sell")
	_x2_label = _icon_button(claim_x2_button, "ad")
	_x2_text = _x2_label.text
	_on_button_face(lock_button, lock_content)
	close_offline_button.icon = load(UiIcon.ICON_DIR % "close")
	# The plain claim is a size-M button under the size-L x2.
	claim_button.add_theme_font_size_override(&"font_size", get_theme_constant(&"font_size_button_m", &"Tokens"))


## The Figma buttons centre icon and label as one group with a hard text shadow;
## Godot's Button pins its icon to the left edge and draws no text shadow, so the
## pair is drawn by child controls. Returns the label that now holds the text.
func _icon_button(button: Button, kind: String) -> Label:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override(&"separation", button.get_theme_constant(&"h_separation"))
	var icon := UiIcon.new()
	icon.kind = kind
	var icon_size := float(get_theme_constant(&"size_icon_m", &"Tokens"))
	icon.custom_minimum_size = Vector2(icon_size, icon_size)
	icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(icon)
	var label := Label.new()
	label.theme_type_variation = &"ButtonText"
	label.add_theme_font_size_override(&"font_size", button.get_theme_font_size(&"font_size"))
	label.text = button.text
	button.text = ""
	row.add_child(label)
	button.add_child(row)
	_on_button_face(button, row)
	return label


## Keeps `content` centred on the button's face (above its lip) and moves it down
## with the face while pressed.
func _on_button_face(button: Button, content: Control) -> void:
	var normal := button.get_theme_stylebox(&"normal")
	var press := button.get_theme_stylebox(&"pressed").content_margin_top - normal.content_margin_top
	content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	content.offset_top = normal.content_margin_top
	content.offset_bottom = -normal.content_margin_bottom
	button.button_down.connect(func() -> void: content.position.y += press)
	button.button_up.connect(func() -> void: content.position.y -= press)


func _move_to_shell_overlay() -> void:
	# Pop-ups and toasts live on the shell's Overlay, above the nav, so a dim covers
	# the whole screen. They still belong to this screen and leave with it.
	var main := find_parent("Main")
	var overlay := main.get_node_or_null("Overlay") as Control if main != null else null
	if overlay == null:
		return
	for node: Control in [event_panel, milestone_panel, _raided_panel, tutorial_popup, daily_popup, offline_popup]:
		node.reparent(overlay, false)
		_overlay_nodes.append(node)


func _exit_tree() -> void:
	GameState.spawn_gate = Callable()
	for node in _overlay_nodes:
		if is_instance_valid(node):
			node.queue_free()


func _place_toasts() -> void:
	# Toasts follow the real bottom of the top HUD instead of fixed offsets.
	var gap := float(get_theme_constant(&"space_4", &"Tokens"))
	# The bar's own rect (cash pill to shield widget), not its margin container.
	var hud := (top_hud.get_node("TopBar") as Control).get_global_rect()
	event_panel.global_position = Vector2(hud.position.x, hud.end.y + gap)
	var below := event_panel.get_global_rect().end.y if event_panel.visible else hud.end.y
	# The toasts are as wide as the top bar, stacked under the event chip.
	for toast: Control in [_raided_panel, milestone_panel]:
		toast.custom_minimum_size.x = hud.size.x
		toast.global_position = Vector2(hud.position.x, below + gap)
		if toast.visible:
			below = toast.get_global_rect().end.y


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		_sync_viewport_size()
		_cap_popup_widths()


func _cap_popup_widths() -> void:
	if tutorial_popup == null:
		return
	var vp_w := get_viewport().get_visible_rect().size.x
	var cap := func(panel: PanelContainer, base_min: float):
		if panel != null:
			panel.custom_minimum_size.x = min(base_min, max(240.0, vp_w - 40.0))
	cap.call(tutorial_popup.get_node_or_null("Center/Panel") as PanelContainer, 840.0)
	cap.call(daily_popup.get_node_or_null("Center/Panel") as PanelContainer, 840.0)
	cap.call(offline_panel, 936.0)
	_fit_offline_frame()


func _fit_offline_frame() -> void:
	# The frame holds the panel plus the ribbon and close button that stick out of it.
	offline_frame.custom_minimum_size = offline_panel.get_combined_minimum_size() + POPUP_OVERHANG


func _sync_viewport_size() -> void:
	if world_view == null or sub_viewport == null:
		return
	# The world is full-bleed behind the HUD, the status bar and the side insets,
	# down to the nav. This screen sits inside the safe area, so the world and its
	# input layer reach past the screen's own rect. Size it from that rect, not from
	# the container (its minimum size follows the SubViewport and would self-lock).
	var rect := get_global_rect()
	var window := get_viewport().get_visible_rect().size
	for layer: Control in [world_view, plot_input]:
		layer.offset_left = -rect.position.x
		layer.offset_top = -rect.position.y
		layer.offset_right = window.x - rect.end.x
	var target := Vector2i(maxi(2, int(window.x)), maxi(2, int(rect.end.y)))
	if sub_viewport.size != target:
		sub_viewport.size = target
	# Layout units are 1080 wide (canvas_items stretch); render 3D at real screen pixels.
	sub_viewport.scaling_3d_scale = clampf(
		float(DisplayServer.window_get_size().x) / get_viewport().get_visible_rect().size.x, 0.5, 1.0
	) * (0.75 if _low_quality else 1.0)
	if world != null:
		world.fit_camera(target, _free_area())
	_place_toasts()


## The part of the world view the HUD leaves open (viewport pixels, which are canvas units
## here): below the top bar and the event banner, above the spawn timer row.
func _free_area() -> Rect2:
	var top := top_hud.get_global_rect().end.y
	if event_panel.visible:
		top = maxf(top, event_panel.get_global_rect().end.y)
	var bottom := ($HUD/BottomMargin/ControlRow as Control).get_global_rect().position.y
	return Rect2(0.0, top, get_viewport().get_visible_rect().size.x, bottom - top)


func _ensure_slot_capacity() -> void:
	if GameState.slots.size() != GameState.slot_count:
		GameState.slots.resize(GameState.slot_count)
		for i in range(GameState.slot_count):
			if GameState.slots[i] < 0:
				GameState.slots[i] = 0
	for i in range(GameState.slots.size()):
		GameState.slots[i] = clampi(GameState.slots[i], 0, GameState.MAX_TIER)
	GameState.slot_count = clampi(GameState.slot_count, GameState.BASE_SLOTS, GameState.MAX_SLOTS)


func _grid_dims(n: int) -> Vector2i:
	# Pick cols <= rows so the board stays tall on phones, and cols*rows == n.
	# For a perfect square (e.g. 16) this yields cols == rows.
	var best_cols := 1
	var c := 1
	while c * c <= n:
		if n % c == 0:
			best_cols = c
		c += 1
	return Vector2i(best_cols, n / best_cols)


# --- Board visuals ----------------------------------------------------------

func _refresh_all_slots() -> void:
	if _is_dragging or _is_animating:
		return
	for i in range(GameState.slot_count):
		if slot_bombs[i] != null:
			slot_bombs[i].queue_free()
			slot_bombs[i] = null
	for i in range(GameState.slot_count):
		var tier := GameState.slots[i]
		slot_tiers[i] = tier
		if tier > 0:
			_create_bomb(i, tier, false)


func _create_bomb(index: int, tier: int, pop: bool) -> Bomb:
	var tier_data := GameState.get_tier(tier)
	var bomb := BombFactory.build(tier, _low_quality, tier_data)
	bomb.name = "Bomb_%d_T%d" % [index, tier]
	bomb.position = world.slot_position(index)
	world.add_child(bomb)
	slot_bombs[index] = bomb
	slot_tiers[index] = tier
	if pop:
		bomb.scale = Vector3(0.2, 0.2, 0.2)
		var tween := create_tween()
		tween.tween_property(bomb, "scale", Vector3(1.12, 1.12, 1.12), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tween.tween_property(bomb, "scale", Vector3.ONE, 0.10)
	return bomb


func _board_copy() -> Array[int]:
	var copy: Array[int] = []
	copy.resize(GameState.slot_count)
	for i in range(GameState.slot_count):
		copy[i] = GameState.slots[i]
	return copy


func _on_slots_changed() -> void:
	if _is_dragging or _is_animating:
		return
	_sync_changed_slots()
	_update_hud()


## Rebuilds only the slots whose tier changed, so a free spawn elsewhere on the
## board does not restart every other bomb's bob and glow.
func _sync_changed_slots() -> void:
	if slot_bombs.size() != GameState.slot_count:
		_refresh_all_slots()
		return
	for i in range(GameState.slot_count):
		var tier := GameState.slots[i]
		if tier == slot_tiers[i] and (tier > 0) == (slot_bombs[i] != null):
			continue
		if slot_bombs[i] != null:
			slot_bombs[i].queue_free()
			slot_bombs[i] = null
		slot_tiers[i] = tier
		if tier > 0:
			_create_bomb(i, tier, false)


func _on_slot_count_changed() -> void:
	_clear_selection()
	# Make sure GameState.slots matches the new count before touching the visuals.
	_ensure_slot_capacity()
	var dims := _grid_dims(GameState.slot_count)
	var cols := dims.x
	var rows := dims.y
	if world != null:
		world.rebuild(cols, rows)
		_sync_viewport_size()
	# Free any bombs still referenced by the old (smaller) arrays before resizing.
	for i in range(slot_bombs.size()):
		if slot_bombs[i] != null:
			slot_bombs[i].queue_free()
			slot_bombs[i] = null
	slot_tiers.resize(GameState.slot_count)
	slot_bombs.resize(GameState.slot_count)
	for i in range(slot_tiers.size()):
		slot_tiers[i] = 0
		slot_bombs[i] = null
	_refresh_all_slots()
	_update_hud()


# --- Touch picking and dragging --------------------------------------------

func _on_plot_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index != MOUSE_BUTTON_LEFT:
			return
		if button.pressed:
			if not _is_dragging and not _is_animating:
				_try_start_drag(button.position)
		elif _is_dragging:
			_finish_drag(button.position)
	elif event is InputEventMouseMotion and _is_dragging:
		_move_drag((event as InputEventMouseMotion).position)


func _to_viewport(local_position: Vector2) -> Vector2:
	var container_size := world_view.size
	if container_size.x <= 1.0 or container_size.y <= 1.0:
		return Vector2.ZERO
	if sub_viewport.size.x <= 0 or sub_viewport.size.y <= 0:
		return Vector2.ZERO
	var result := Vector2(
		local_position.x / container_size.x * float(sub_viewport.size.x),
		local_position.y / container_size.y * float(sub_viewport.size.y)
	)
	# Keep the point inside the render target so a stale/out-of-range coordinate
	# cannot produce a misleading ground-plane hit after a resize.
	result.x = clampf(result.x, 0.0, float(sub_viewport.size.x) - 1.0)
	result.y = clampf(result.y, 0.0, float(sub_viewport.size.y) - 1.0)
	return result


func _ground_point(local_position: Vector2, height: float) -> Variant:
	var viewport_point := _to_viewport(local_position)
	var origin := world.camera.project_ray_origin(viewport_point)
	var direction := world.camera.project_ray_normal(viewport_point)
	var plane := Plane(Vector3.UP, -height)
	return plane.intersects_ray(origin, direction)


func _pick_bomb(viewport_point: Vector2) -> int:
	# Cheap analytic pick (no physics bodies): the ray against an upright capsule per bomb,
	# from its pad up to its label, so a tap on a tall rocket's nose picks that rocket and
	# not the slot behind it. Where capsules overlap on screen the one nearest the camera wins.
	var origin := world.camera.project_ray_origin(viewport_point)
	var ray_end := origin + world.camera.project_ray_normal(viewport_point) * 200.0
	var best := -1
	var best_depth := INF
	for i in range(GameState.slot_count):
		if GameState.slots[i] <= 0 or slot_bombs[i] == null:
			continue
		var base := world.slot_position(i)
		var top := (slot_bombs[i].get_node("Bob/TierLabel") as Node3D).global_position.y - base.y
		var axis_low := base + Vector3.UP * PICK_CAPSULE_RADIUS
		var axis_high := base + Vector3.UP * maxf(PICK_CAPSULE_RADIUS, top - PICK_CAPSULE_RADIUS)
		var closest := Geometry3D.get_closest_points_between_segments(origin, ray_end, axis_low, axis_high)
		var depth := origin.distance_to(closest[0])
		if closest[0].distance_to(closest[1]) <= PICK_CAPSULE_RADIUS and depth < best_depth:
			best_depth = depth
			best = i
	return best


func _nearest_slot(point: Vector3) -> int:
	var best := -1
	var best_distance := 100000.0
	for i in range(GameState.slot_count):
		var slot_pos := world.slot_position(i)
		var distance := Vector2(point.x - slot_pos.x, point.z - slot_pos.z).length()
		if distance < best_distance:
			best_distance = distance
			best = i
	if best_distance > PICK_RADIUS:
		return -1
	return best


func _try_start_drag(local_position: Vector2) -> void:
	var slot := _pick_bomb(_to_viewport(local_position))
	if slot < 0:
		var hit: Variant = _ground_point(local_position, BaseWorld.PAD_TOP_Y)
		if hit != null:
			slot = _nearest_slot(hit as Vector3)
	if slot < 0 or GameState.slots[slot] <= 0 or slot_bombs[slot] == null:
		# Pressing empty ground/tarmac clears the current selection.
		_clear_selection()
		return
	_drag_start_local = local_position
	_drag_moved = false
	_is_dragging = true
	_drag_from = slot
	_drag_tier = slot_tiers[slot]
	_drag_bomb = slot_bombs[slot]
	slot_bombs[slot] = null
	slot_tiers[slot] = 0
	var shadow := _drag_bomb.get_node_or_null("BlobShadow") as Node3D
	if shadow != null:
		shadow.visible = false
	_drag_bomb.scale = Vector3.ONE * 1.08
	var slot_pos := world.slot_position(slot)
	_drag_offset = Vector2.ZERO
	var hit: Variant = _ground_point(local_position, BaseWorld.PAD_TOP_Y)
	if hit != null:
		var hit_point := hit as Vector3
		_drag_offset = Vector2(slot_pos.x - hit_point.x, slot_pos.z - hit_point.z)
	_drag_bomb.position = Vector3(slot_pos.x, BaseWorld.PAD_TOP_Y + DRAG_LIFT, slot_pos.z)
	world.show_slot_highlight(slot)
	AudioManager.play_sfx("pick")


func _move_drag(local_position: Vector2) -> void:
	if _drag_bomb == null:
		return
	if not _drag_moved and local_position.distance_to(_drag_start_local) > TAP_MOVE_THRESHOLD:
		# Past the tap threshold this is a real drag; drop any prior selection.
		_drag_moved = true
		_clear_selection()
	var hit: Variant = _ground_point(local_position, BaseWorld.PAD_TOP_Y)
	if hit == null:
		return
	var p := hit as Vector3
	_drag_bomb.position = Vector3(
		p.x + _drag_offset.x,
		BaseWorld.PAD_TOP_Y + DRAG_LIFT,
		p.z + _drag_offset.y
	)
	# Sell zone takes priority when the dragged bomb hovers over it.
	var sell_center := world.sell_zone_center()
	var dxz := Vector2(_drag_bomb.position.x - sell_center.x, _drag_bomb.position.z - sell_center.z)
	if dxz.length() <= 1.7:
		world.set_sell_highlight(true)
		world.hide_slot_highlight()
		return
	world.set_sell_highlight(false)
	var slot := _nearest_slot(_drag_bomb.position)
	if slot >= 0:
		world.show_slot_highlight(slot)
	else:
		world.hide_slot_highlight()


func _finish_drag(local_position: Vector2) -> void:
	if _drag_bomb == null:
		_is_dragging = false
		_drag_from = -1
		return
	_move_drag(local_position)
	_is_dragging = false
	world.set_sell_highlight(false)
	if not _drag_moved:
		# A tap (no significant movement) selects the bomb instead of moving it.
		var tapped := _drag_from
		_return_drag()
		_select_slot(tapped)
		return
	_clear_selection()
	# Selling takes priority over placement.
	var sell_center := world.sell_zone_center()
	var dxz := Vector2(_drag_bomb.position.x - sell_center.x, _drag_bomb.position.z - sell_center.z)
	if dxz.length() <= 1.7:
		_sell_dragged()
		return
	var target := _nearest_slot(_drag_bomb.position)
	world.hide_slot_highlight()
	if target < 0 or target == _drag_from:
		_return_drag()
		return
	var target_tier := GameState.slots[target]
	if target_tier <= 0:
		_move_to_slot(target)
	elif target_tier == _drag_tier:
		if _drag_tier >= GameState.MAX_TIER:
			_return_drag()
		else:
			_merge_into(target)
	else:
		_swap_with(target)


func _return_drag() -> void:
	if _drag_bomb == null:
		return
	_is_animating = true
	world.set_sell_highlight(false)
	var from := _drag_from
	var bomb := _drag_bomb
	var tween := create_tween()
	tween.tween_property(bomb, "position", world.slot_position(from), 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await tween.finished
	bomb.scale = Vector3.ONE
	var shadow := bomb.get_node_or_null("BlobShadow") as Node3D
	if shadow != null:
		shadow.visible = not _low_quality
	if from >= 0:
		slot_bombs[from] = bomb
		slot_tiers[from] = _drag_tier
	_drag_bomb = null
	_drag_from = -1
	_drag_tier = 0
	_is_animating = false


func _sell_dragged() -> void:
	if _drag_bomb == null:
		_is_animating = false
		return
	_is_animating = true
	var from := _drag_from
	var bomb := _drag_bomb
	var tier := _drag_tier
	var value := _sell_value(tier)
	# Fly the bomb to the sell bin, then grant cash.
	var bin_pos := world.sell_zone_center()
	var tween := create_tween()
	tween.tween_property(bomb, "position", bin_pos + Vector3(0.0, 0.6, 0.0), 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_property(bomb, "scale", Vector3(0.1, 0.1, 0.1), 0.14)
	await tween.finished
	bomb.queue_free()
	# Free the slot.
	if from >= 0:
		slot_bombs[from] = null
		slot_tiers[from] = 0
	var new_slots := _board_copy()
	if from >= 0:
		new_slots[from] = 0
	GameState.commit_slots(new_slots)
	GameState.add_cash(value)
	_spawn_sell_label(bin_pos, value)
	AudioManager.play_sfx("claim")
	AudioManager.vibrate(20)
	SaveManager.save()
	_drag_bomb = null
	_drag_from = -1
	_drag_tier = 0
	_is_animating = false
	_update_hud()


# --- Tap selection and Sell button ------------------------------------------

func _select_slot(slot: int) -> void:
	# Selection is validated against game state, not visuals: during a drag the
	# visual reference is detached from the slot until the return tween ends.
	if slot < 0 or slot >= GameState.slot_count or GameState.slots[slot] <= 0:
		_clear_selection()
		return
	_selected_slot = slot
	world.show_slot_highlight(slot)
	_update_selection_ui()


func _clear_selection() -> void:
	if _selected_slot < 0:
		return
	_selected_slot = -1
	if world != null:
		world.hide_slot_highlight()
	_update_selection_ui()


func _sell_value(tier: int) -> float:
	var tier_data := GameState.get_tier(tier)
	var income := 0.0
	if tier_data != null:
		income = tier_data.income_per_sec
	return maxf(1.0, income * Economy.sell_income_seconds) * Economy.prestige_money_multiplier


func _on_sell_pressed() -> void:
	if _selected_slot < 0 or _is_dragging or _is_animating:
		return
	var slot := _selected_slot
	if slot >= GameState.slot_count or GameState.slots[slot] <= 0 or slot_bombs[slot] == null:
		_clear_selection()
		return
	_clear_selection()
	_sell_slot(slot)


func _sell_slot(slot: int) -> void:
	# Sell the bomb where it sits so the action reads clearly even though the 3D
	# sell bin sits at the edge of the framed view.
	if slot < 0 or slot >= GameState.slot_count:
		return
	var bomb := slot_bombs[slot]
	if bomb == null or GameState.slots[slot] <= 0:
		return
	_is_animating = true
	var tier := GameState.slots[slot]
	var value := _sell_value(tier)
	var slot_pos := world.slot_position(slot)
	var tween := create_tween()
	tween.tween_property(bomb, "position", slot_pos + Vector3(0.0, 1.1, 0.0), 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(bomb, "scale", Vector3(0.12, 0.12, 0.12), 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	await tween.finished
	bomb.queue_free()
	slot_bombs[slot] = null
	slot_tiers[slot] = 0
	var new_slots := _board_copy()
	new_slots[slot] = 0
	GameState.commit_slots(new_slots)
	GameState.add_cash(value)
	_spawn_sell_label(slot_pos, value)
	AudioManager.play_sfx("claim")
	AudioManager.vibrate(20)
	SaveManager.save()
	_is_animating = false
	_update_hud()


func _spawn_sell_label(pos: Vector3, value: float) -> void:
	var label := _get_income_label()
	if label == null:
		return
	label.text = "+$" + Economy.format_number(value)
	label.position = pos + Vector3(0.0, 1.4, 0.0)
	label.modulate = get_theme_color(&"cash", &"Tokens")
	label.outline_modulate = get_theme_color(&"ink", &"Tokens")
	label.visible = true
	var start_y := label.position.y
	var tween := create_tween()
	tween.tween_property(label, "position:y", start_y + 0.9, 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 0.9)
	tween.finished.connect(func(): label.visible = false)


func _move_to_slot(target: int) -> void:
	if _drag_bomb == null:
		return
	_is_animating = true
	var from := _drag_from
	var bomb := _drag_bomb
	var new_slots := _board_copy()
	new_slots[target] = _drag_tier
	new_slots[from] = 0
	GameState.commit_slots(new_slots)
	slot_bombs[target] = bomb
	slot_bombs[from] = null
	slot_tiers[target] = _drag_tier
	slot_tiers[from] = 0
	bomb.scale = Vector3.ONE
	var shadow := bomb.get_node_or_null("BlobShadow") as Node3D
	if shadow != null:
		shadow.visible = not _low_quality
	var tween := create_tween()
	tween.tween_property(bomb, "position", world.slot_position(target), 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await tween.finished
	_drag_bomb = null
	_drag_from = -1
	_drag_tier = 0
	_is_animating = false
	SaveManager.save()


func _swap_with(target: int) -> void:
	if _drag_bomb == null:
		return
	_is_animating = true
	var from := _drag_from
	var bomb := _drag_bomb
	var other := slot_bombs[target]
	var other_tier := slot_tiers[target]
	var new_slots := _board_copy()
	new_slots[target] = _drag_tier
	new_slots[from] = other_tier
	GameState.commit_slots(new_slots)
	slot_bombs[target] = bomb
	slot_bombs[from] = other
	slot_tiers[target] = _drag_tier
	slot_tiers[from] = other_tier
	bomb.scale = Vector3.ONE
	var shadow := bomb.get_node_or_null("BlobShadow") as Node3D
	if shadow != null:
		shadow.visible = not _low_quality
	var tween := create_tween()
	tween.tween_property(bomb, "position", world.slot_position(target), 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	if other != null:
		var shadow_other := other.get_node_or_null("BlobShadow") as Node3D
		if shadow_other != null:
			shadow_other.visible = not _low_quality
		tween.parallel().tween_property(other, "position", world.slot_position(from), 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await tween.finished
	_drag_bomb = null
	_drag_from = -1
	_drag_tier = 0
	_is_animating = false
	SaveManager.save()


func _merge_into(target: int) -> void:
	if _drag_bomb == null:
		return
	_is_animating = true
	var from := _drag_from
	var bomb := _drag_bomb
	var other := slot_bombs[target]
	var target_pos := world.slot_position(target)
	# Both bombs fly together toward the target before the flash.
	var midpoint := (bomb.position + target_pos) * 0.5 + Vector3(0.0, 0.42, 0.0)
	var tween := create_tween()
	tween.tween_property(bomb, "position", midpoint, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	if other != null:
		tween.parallel().tween_property(other, "position", midpoint, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await tween.finished

	var new_tier := mini(_drag_tier + 1, GameState.MAX_TIER)
	bomb.scale = Vector3.ONE
	if other != null:
		other.scale = Vector3.ONE
	_play_merge_fx(target, new_tier)
	bomb.queue_free()
	if other != null:
		other.queue_free()
	slot_bombs[from] = null
	slot_bombs[target] = null
	slot_tiers[from] = 0
	slot_tiers[target] = 0

	var new_slots := _board_copy()
	new_slots[from] = 0
	new_slots[target] = new_tier
	GameState.commit_slots(new_slots)
	var merged := _create_bomb(target, new_tier, true)
	merged.position = target_pos
	_show_milestone(new_tier)

	MissionManager.on_merge()
	SaveManager.save()
	_drag_bomb = null
	_drag_from = -1
	_drag_tier = 0
	_is_animating = false


# --- Merge VFX --------------------------------------------------------------

func _play_merge_fx(target: int, new_tier: int) -> void:
	var tier_data: NukeTier = GameState.get_tier(new_tier)
	var fx_color := Color.WHITE
	if tier_data != null:
		fx_color = tier_data.glow_color
	var fx_pos := world.slot_position(target) + Vector3(0.0, 0.58, 0.0)

	_spawn_flash(fx_pos, fx_color)
	_spawn_shockwave(fx_pos, fx_color)
	if not _low_quality:
		_spawn_particles(fx_pos, fx_color)

	flash_overlay.visible = true
	flash_overlay.color = Color(1.0, 1.0, 1.0, 0.42)
	var flash_tween := create_tween()
	flash_tween.tween_property(flash_overlay, "color:a", 0.0, 0.28)
	flash_tween.finished.connect(func(): flash_overlay.visible = false)

	if new_tier >= GameState.MAX_TIER and not _low_quality:
		screen_glow.visible = true
		screen_glow.color = Color(1.0, 1.0, 1.0, 0.26)
		var glow_tween := create_tween()
		glow_tween.tween_method(_set_singularity_glow, 0.0, 1.0, 0.7)
		glow_tween.finished.connect(func(): screen_glow.visible = false)

	AudioManager.play_sfx("merge")
	AudioManager.vibrate(30)


func _set_singularity_glow(t: float) -> void:
	screen_glow.color = Color.from_hsv(fmod(t * 0.55, 1.0), 0.65, 1.0, 0.18 * (1.0 - t))


func _show_milestone(tier: int) -> void:
	var tier_data := GameState.get_tier(tier)
	if tier_data == null:
		return
	# Only the four milestone tiers get a toast; renamed income tiers do not.
	if tier not in [25, 50, 75, 100]:
		return
	milestone_label.text = "Tier %d - %s reached" % [tier, tier_data.name]
	milestone_panel.visible = true
	milestone_panel.modulate = Color(1.0, 1.0, 1.0, 0.0)
	if _milestone_tween != null and _milestone_tween.is_valid():
		_milestone_tween.kill()
	_milestone_tween = create_tween()
	_milestone_tween.tween_property(milestone_panel, "modulate:a", 1.0, 0.15)
	_milestone_tween.tween_interval(1.05)
	_milestone_tween.tween_property(milestone_panel, "modulate:a", 0.0, 0.35)
	_milestone_tween.finished.connect(func(): milestone_panel.visible = false)


func _spawn_flash(pos: Vector3, color: Color) -> void:
	var mat := LowPoly.material_unique(color, color, 5.0, true, 0.9)
	var flash := MeshInstance3D.new()
	flash.mesh = Models.mesh("fx/flash", LowPoly.sphere(0.38, 8, 4))
	flash.material_override = mat
	flash.position = pos
	flash.scale = Vector3.ONE * 0.25
	flash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(flash)
	var tween := create_tween()
	tween.tween_property(flash, "scale", Vector3.ONE * 2.1, 0.24).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(mat, "albedo_color:a", 0.0, 0.30)
	tween.finished.connect(func(): flash.queue_free())


func _spawn_shockwave(pos: Vector3, color: Color) -> void:
	var mat := LowPoly.material_unique(color, color, 2.6, true, 0.85)
	var ring := MeshInstance3D.new()
	ring.mesh = Models.mesh("fx/ring", LowPoly.torus(0.45, 0.045, 18, 5))
	ring.material_override = mat
	ring.position = Vector3(pos.x, BaseWorld.PAD_TOP_Y + 0.20, pos.z)
	ring.scale = Vector3.ONE * 0.25
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(ring)
	var tween := create_tween()
	tween.tween_property(ring, "scale", Vector3.ONE * 2.9, 0.52).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(mat, "albedo_color:a", 0.0, 0.55)
	tween.finished.connect(func(): ring.queue_free())


func _spawn_particles(pos: Vector3, color: Color) -> void:
	var particles := CPUParticles3D.new()
	particles.position = pos
	particles.amount = 24
	particles.lifetime = 0.75
	particles.one_shot = true
	particles.explosiveness = 1.0
	particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	particles.emission_sphere_radius = 0.18
	particles.direction = Vector3(0.0, 1.0, 0.0)
	particles.spread = 180.0
	particles.gravity = Vector3(0.0, -2.2, 0.0)
	particles.initial_velocity_min = 1.4
	particles.initial_velocity_max = 3.4
	particles.scale_amount_min = 0.04
	particles.scale_amount_max = 0.10
	particles.color = color
	particles.mesh = Models.mesh("fx/spark", LowPoly.sphere(1.0, 4, 2))
	particles.material_override = LowPoly.material(color, 0.0, 0.2, color, 2.8, true)
	particles.emitting = true
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(particles)
	get_tree().create_timer(1.2).timeout.connect(particles.queue_free)


# --- Income labels ----------------------------------------------------------

func _build_income_pool() -> void:
	_label_font = load(FONT_PATH) as Font
	for i in range(INCOME_LABEL_POOL):
		var label := Label3D.new()
		label.font = _label_font
		label.font_size = 56
		label.pixel_size = 0.006
		label.outline_size = 14
		label.modulate = get_theme_color(&"live", &"Tokens")
		label.outline_modulate = get_theme_color(&"ink", &"Tokens")
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.double_sided = true
		label.no_depth_test = true
		label.visible = false
		world.add_child(label)
		_income_pool.append(label)


func _on_income_granted(amount: float) -> void:
	if amount <= 0.0 or _income_pool.is_empty():
		return
	var occupied: Array[int] = []
	for i in range(GameState.slot_count):
		if GameState.slots[i] > 0:
			occupied.append(i)
	if occupied.is_empty():
		return
	var slot := occupied[_rng.randi_range(0, occupied.size() - 1)]
	var label := _get_income_label()
	if label == null:
		return
	label.text = "+$" + Economy.format_number(amount)
	label.position = world.slot_position(slot) + Vector3(0.0, 1.55, 0.0)
	label.modulate = get_theme_color(&"live", &"Tokens")
	label.outline_modulate = get_theme_color(&"ink", &"Tokens")
	label.visible = true
	var start_y := label.position.y
	var tween := create_tween()
	tween.tween_property(label, "position:y", start_y + 0.95, 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 0.9)
	tween.parallel().tween_property(label, "outline_modulate:a", 0.0, 0.9)
	tween.finished.connect(func(): label.visible = false)


func _get_income_label() -> Label3D:
	for label in _income_pool:
		if not label.visible:
			return label
	return null


# --- HUD --------------------------------------------------------------------

func _on_lock_pressed() -> void:
	var now := Time.get_unix_time_from_system()
	if now < GameState.lock_until or now < GameState.lock_cooldown_until:
		return
	var lock_cost := Economy.bal("lock_cost", 500.0)
	if GameState.cash < lock_cost:
		return
	GameState.cash -= lock_cost
	GameState.cash_changed.emit(GameState.cash)
	GameState.lock_until = now + Economy.bal("lock_duration", 120.0)
	GameState.lock_cooldown_until = now + Economy.bal("lock_cooldown", 300.0)
	SaveManager.save()
	AudioManager.play_sfx("lock")
	_update_hud()


func _update_hud() -> void:
	var income := Economy.income_per_second()
	cash_label.text = "$" + Economy.format_number(GameState.cash)
	income_label.text = "+$" + Economy.format_number(income) + " / sec"

	var now := Time.get_unix_time_from_system()
	var lock_state := 0 if now < GameState.lock_until else (1 if now < GameState.lock_cooldown_until else 2)
	if lock_state != _lock_state:
		# Shield widget: locked shows the countdown panel; open is one big lock button
		# with its price; recharging (not in Figma yet) is that button, disabled, with
		# the time left in place of the price.
		_lock_state = lock_state
		lock_panel.visible = lock_state == 0
		lock_button.visible = lock_state != 0
		lock_title.text = "RECHARGING" if lock_state == 1 else "LOCK BASE"
		lock_price_icon.visible = lock_state == 2
	if lock_state == 0:
		lock_timer_label.text = _format_time(GameState.lock_until - now)
	elif lock_state == 1:
		lock_price.text = _format_time(GameState.lock_cooldown_until - now)
		lock_button.disabled = true
	else:
		lock_price.text = "$" + Economy.format_number(Economy.bal("lock_cost", 500.0))
		lock_button.disabled = GameState.cash < Economy.bal("lock_cost", 500.0)
	# Disabled: the label and icons fade like the button face.
	lock_content.modulate.a = 0.5 if lock_button.disabled else 1.0

	if offline_popup.visible:
		# x2 needs a completed rewarded ad; until one is loaded the button says so.
		var ad_ready := AdService.is_rewarded_ready()
		claim_x2_button.disabled = _awaiting_rewarded or not ad_ready
		_x2_label.get_parent().modulate.a = 0.5 if claim_x2_button.disabled else 1.0
		var x2_text := _x2_text if ad_ready else "AD NOT READY"
		if _x2_label.text != x2_text:
			_x2_label.text = x2_text

	var full := GameState.empty_slot_count() <= 0
	free_progress.theme_type_variation = &"ProgressBarFull" if full else &""
	if full:
		free_progress.value = 100.0
		free_seconds.text = "FULL"
	else:
		var wait := maxf(Economy.spawn_wait(), 0.01)
		var left := clampf(wait - GameState.spawn_elapsed, 0.0, wait)
		free_progress.value = (1.0 - left / wait) * 100.0
		free_seconds.text = "%ds" % int(ceil(left))

	_update_selection_ui()


func _update_selection_ui() -> void:
	if sell_button == null:
		return
	# Drop a selection that no longer points at a live bomb (sold, merged, resized).
	var has_selection := (
		_selected_slot >= 0
		and _selected_slot < GameState.slot_count
		and GameState.slots[_selected_slot] > 0
	)
	if not has_selection and _selected_slot >= 0:
		_selected_slot = -1
		if world != null:
			world.hide_slot_highlight()
	# The sell tray shows only while a bomb is selected, with its price on the button.
	sell_button.visible = has_selection
	sell_button.disabled = not has_selection or _is_dragging or _is_animating
	if has_selection:
		var text := "SELL +$" + Economy.format_number(_sell_value(GameState.slots[_selected_slot]))
		if _sell_label.text != text:
			_sell_label.text = text


func _format_time(seconds_left: float) -> String:
	var total := int(maxf(ceil(seconds_left), 0.0))
	return "%d:%02d" % [total / 60, total % 60]


func _update_event_banner() -> void:
	var event_data := EventManager.active_event
	if event_data is Dictionary and not event_data.is_empty():
		var bonus := int(round(float(event_data.get("income_bonus", 0.0)) * 100.0))
		event_banner.text = str(event_data.get("name", "EVENT")).to_upper()
		_event_bonus.text = "+%d%% INCOME" % bonus
		event_panel.visible = true
	else:
		event_panel.visible = false
	# The banner bounds the board's free area: refit once it has its size.
	_sync_viewport_size.call_deferred()


# --- Retention popups -------------------------------------------------------

func _show_tutorial_step() -> void:
	if _tutorial_step < TUTORIAL_STEPS.size():
		tutorial_label.text = TUTORIAL_STEPS[_tutorial_step]
		_tutorial_step_label.text = "STEP %d OF %d" % [_tutorial_step + 1, TUTORIAL_STEPS.size()]
		for i in _tutorial_dots.get_child_count():
			(_tutorial_dots.get_child(i) as Control).modulate = Color.WHITE if i == _tutorial_step else Color(1, 1, 1, 0.45)
		tutorial_popup.visible = true
	else:
		tutorial_popup.visible = false
		GameState.tutorial_completed = true
		SaveManager.save()
		_check_pending_popups()


## Figma frames 05 to 08, built on the scene's nodes: the event chip, the milestone toast,
## the new "you were raided" toast, the daily pop-up and the tutorial coach card.
func _restyle_retention() -> void:
	var gap := get_theme_constant(&"space_3", &"Tokens")
	# Event chip: icon, the event's name, its bonus in the live colour.
	event_panel.theme_type_variation = &"PanelChip"
	var chip := UiKit.hbox(get_theme_constant(&"space_2", &"Tokens"))
	event_panel.add_child(chip)
	chip.add_child(UiKit.icon("event", 60))
	event_banner.reparent(chip, false)
	event_banner.theme_type_variation = &"WhiteLabel"
	event_banner.add_theme_font_size_override(&"font_size", get_theme_constant(&"font_size_caption", &"Tokens"))
	_event_bonus = UiKit.label("", &"IncomeLabel")
	chip.add_child(_event_bonus)

	# Milestone toast: gold, medal, title and the tier reached.
	milestone_panel.theme_type_variation = &"PanelToastGold"
	var milestone_row := UiKit.hbox(gap)
	milestone_panel.add_child(milestone_row)
	milestone_row.add_child(UiKit.icon("milestone", get_theme_constant(&"size_icon_l", &"Tokens")))
	var milestone_text := UiKit.vbox(-6)
	milestone_row.add_child(milestone_text)
	milestone_text.add_child(UiKit.label("MILESTONE!", &"H2"))
	milestone_label.reparent(milestone_text, false)
	milestone_label.theme_type_variation = &"WhiteLabel"
	milestone_label.add_theme_color_override(&"font_color", get_theme_color(&"ink", &"Tokens"))

	# "You were raided" toast (the raid service signals it; it used to be silent).
	_raided_panel = PanelContainer.new()
	_raided_panel.name = "RaidedToast"
	_raided_panel.theme_type_variation = &"PanelToast"
	_raided_panel.visible = false
	_raided_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_raided_panel)
	var raided_row := UiKit.hbox(gap)
	_raided_panel.add_child(raided_row)
	raided_row.add_child(UiKit.icon("raided", get_theme_constant(&"size_icon_l", &"Tokens")))
	var raided_text := UiKit.vbox(-6)
	raided_row.add_child(raided_text)
	raided_text.add_child(UiKit.label("YOU WERE RAIDED", &"H2"))
	_raided_body = UiKit.label("", &"WhiteLabel", get_theme_constant(&"font_size_caption", &"Tokens"))
	raided_text.add_child(_raided_body)
	RaidService.player_raided.connect(_on_player_raided)

	# Daily pop-up: title ribbon, streak line, a week of pips, the amount in a well.
	var daily_box := daily_popup.get_node("Center/Panel/Box") as VBoxContainer
	daily_box.add_theme_constant_override(&"separation", get_theme_constant(&"space_5", &"Tokens"))
	var title := daily_box.get_node("Title") as Label
	var ribbon := PanelContainer.new()
	ribbon.theme_type_variation = &"PanelRibbon"
	ribbon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	daily_box.add_child(ribbon)
	daily_box.move_child(ribbon, 0)
	title.reparent(ribbon, false)
	var streak := UiKit.hbox(gap)
	streak.alignment = BoxContainer.ALIGNMENT_CENTER
	daily_box.add_child(streak)
	daily_box.move_child(streak, 1)
	streak.add_child(UiKit.icon("streak", get_theme_constant(&"size_icon_m", &"Tokens")))
	daily_day_label.reparent(streak, false)
	daily_day_label.theme_type_variation = &"H2"
	_daily_pips = UiKit.hbox(gap)
	_daily_pips.alignment = BoxContainer.ALIGNMENT_CENTER
	daily_box.add_child(_daily_pips)
	daily_box.move_child(_daily_pips, 2)
	var well := PanelContainer.new()
	well.theme_type_variation = &"PanelInset"
	well.custom_minimum_size.y = 192
	daily_box.add_child(well)
	daily_box.move_child(well, 3)
	var amount_row := UiKit.hbox(gap)
	amount_row.alignment = BoxContainer.ALIGNMENT_CENTER
	well.add_child(amount_row)
	amount_row.add_child(UiKit.icon("cash", 96))
	daily_amount_label.reparent(amount_row, false)

	# Tutorial: a cream coach card in the lower half with step, text, dots, SKIP, NEXT.
	var centre := tutorial_popup.get_node("Center") as Control
	centre.anchor_top = 0.45
	var card := tutorial_popup.get_node("Center/Panel") as PanelContainer
	card.theme_type_variation = &"PanelCoach"
	var tutorial_box := card.get_node("Box") as VBoxContainer
	tutorial_box.add_theme_constant_override(&"separation", get_theme_constant(&"space_4", &"Tokens"))
	_tutorial_step_label = tutorial_box.get_node("Title") as Label
	_tutorial_step_label.theme_type_variation = &"LockedLabel"
	_tutorial_step_label.add_theme_color_override(&"font_color", get_theme_color(&"shield_deep", &"Tokens"))
	_tutorial_step_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	tutorial_label.add_theme_color_override(&"font_color", get_theme_color(&"ink", &"Tokens"))
	tutorial_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var controls := UiKit.hbox(get_theme_constant(&"space_4", &"Tokens"))
	tutorial_box.add_child(controls)
	_tutorial_dots = UiKit.hbox(12)
	_tutorial_dots.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	controls.add_child(_tutorial_dots)
	for i in TUTORIAL_STEPS.size():
		var dot := Panel.new()
		dot.custom_minimum_size = Vector2(24, 24)
		dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var dot_style := StyleBoxFlat.new()
		dot_style.bg_color = get_theme_color(&"shield", &"Tokens")
		dot_style.set_corner_radius_all(12)
		dot.add_theme_stylebox_override(&"panel", dot_style)
		_tutorial_dots.add_child(dot)
	var skip := UiKit.button("SKIP", &"RecessedButton", "", 216.0)
	skip.pressed.connect(func() -> void:
		_tutorial_step = TUTORIAL_STEPS.size()
		_show_tutorial_step())
	controls.add_child(skip)
	tutorial_next_button.reparent(controls, false)
	tutorial_next_button.custom_minimum_size = Vector2(276, 132)
	var next_label := UiKit.label(tutorial_next_button.text, &"ButtonText")
	next_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	next_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	tutorial_next_button.text = ""
	tutorial_next_button.add_child(next_label)
	UiKit.on_face(tutorial_next_button, next_label)


## One round pip per day of the week: done (green tick), today (gold), still to come.
func _fill_daily_pips(day: int) -> void:
	for child in _daily_pips.get_children():
		child.queue_free()
	var today := (day - 1) % 7 + 1
	for d in range(1, 8):
		var pip := PanelContainer.new()
		pip.custom_minimum_size = Vector2(96, 96)
		var style := StyleBoxFlat.new()
		style.set_corner_radius_all(48)
		style.set_border_width_all(get_theme_constant(&"border_outline", &"Tokens"))
		style.border_color = get_theme_color(&"ink", &"Tokens")
		style.bg_color = get_theme_color(&"go" if d < today else (&"cash" if d == today else &"panel_sunk"), &"Tokens")
		if d > today:
			style.border_color = get_theme_color(&"line", &"Tokens")
		pip.add_theme_stylebox_override(&"panel", style)
		if d < today:
			var tick := UiKit.icon("check", 54)
			tick.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
			pip.add_child(tick)
		else:
			var number := UiKit.label(str(d), &"H2" if d == today else &"MutedLabel")
			number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			if d == today:
				# Ink on gold, without the label's ink outline and shadow.
				number.add_theme_color_override(&"font_color", get_theme_color(&"ink", &"Tokens"))
				number.add_theme_color_override(&"font_outline_color", get_theme_color(&"cash", &"Tokens"))
				number.add_theme_color_override(&"font_shadow_color", Color.TRANSPARENT)
			pip.add_child(number)
		_daily_pips.add_child(pip)


func _on_player_raided(amount: float) -> void:
	_raided_body.text = "A rival stole $%s. Lock your base!" % Economy.format_number(amount)
	_raided_panel.visible = true
	_raided_panel.modulate.a = 0.0
	_place_toasts.call_deferred()
	if _raided_tween != null and _raided_tween.is_valid():
		_raided_tween.kill()
	_raided_tween = create_tween()
	_raided_tween.tween_property(_raided_panel, "modulate:a", 1.0, 0.15)
	_raided_tween.tween_interval(2.5)
	_raided_tween.tween_property(_raided_panel, "modulate:a", 0.0, 0.35)
	_raided_tween.finished.connect(func() -> void: _raided_panel.visible = false)


func _on_tutorial_next() -> void:
	_tutorial_step += 1
	_show_tutorial_step()


func _on_daily_reward_available(day: int, amount: float) -> void:
	_pending_daily = {"day": day, "amount": amount}
	if tutorial_popup.visible or offline_popup.visible or _daily_popup_shown:
		return
	_show_daily(day, amount)


func _check_pending_popups() -> void:
	if not GameState.tutorial_completed:
		return
	if SaveManager.pending_offline > 0.0 and not offline_popup.visible:
		_show_offline()
		return
	if offline_popup.visible:
		return
	_check_pending_daily()


func _on_ad_timer_timeout() -> void:
	# Gate: only show when the player is actively on the base screen with no
	# popup open and no drag/merge animation in flight.
	if not is_inside_tree():
		return
	if not GameState.tutorial_completed:
		return
	if offline_popup.visible or daily_popup.visible or tutorial_popup.visible:
		return
	if _is_dragging or _is_animating:
		return
	# Only fire while the base screen is the visible screen.
	var main := get_tree().root.get_node_or_null("Main")
	if main != null and main.has_method("get_current_screen_name"):
		if str(main.call("get_current_screen_name")) != "base":
			return
	var shown := AdService.show_interstitial_if_ready()
	if not shown:
		# Retry sooner if an ad was not ready.
		_ad_timer.start(10.0)
	else:
		_ad_timer.start(AdService.AD_INTERVAL)
	# React to dismissal by reloading state; nothing else needed here.


func _on_offline_ready(amount: float) -> void:
	if amount <= 0.0:
		return
	if not GameState.tutorial_completed:
		return
	_show_offline()


func _show_offline() -> void:
	if SaveManager.pending_offline <= 0.0:
		return
	offline_amount_label.text = "+$" + Economy.format_number(SaveManager.pending_offline)
	var duration := _format_duration(SaveManager.pending_offline_seconds)
	offline_time_label.text = duration
	_fit_offline_frame()
	offline_popup.visible = true
	if daily_popup.visible:
		daily_popup.visible = false
		_daily_popup_shown = false


func _on_claim_offline_x2() -> void:
	if _awaiting_rewarded:
		return
	_awaiting_rewarded = true
	if not AdService.show_rewarded_ad():
		# No ad ready: keep the popup open; the player can wait for x2 or take x1.
		_awaiting_rewarded = false
	_update_hud()


func _on_rewarded_earned() -> void:
	if not _awaiting_rewarded:
		return
	_awaiting_rewarded = false
	_claim_offline(2)


func _on_rewarded_finished(earned: bool) -> void:
	if not _awaiting_rewarded or earned:
		return
	# The ad failed or was closed early: no x2, and the popup stays open.
	_awaiting_rewarded = false
	_update_hud()


func _claim_offline(multiplier: int) -> void:
	var amount := SaveManager.pending_offline
	offline_popup.visible = false
	if amount <= 0.0:
		_check_pending_popups()
		return
	GameState.add_cash(amount * float(multiplier))
	SaveManager.pending_offline = 0.0
	SaveManager.pending_offline_seconds = 0.0
	SaveManager.save()
	AudioManager.play_sfx("claim")
	_check_pending_popups()


func _format_duration(seconds: float) -> String:
	var total := int(maxf(seconds, 0.0))
	if total >= 3600:
		return "%dh %dm" % [total / 3600, (total % 3600) / 60]
	if total >= 60:
		return "%dm" % [total / 60]
	return "%ds" % total


func _check_pending_daily() -> void:
	if _daily_popup_shown or daily_popup.visible or tutorial_popup.visible or offline_popup.visible:
		return
	if not GameState.tutorial_completed:
		return
	var today := Time.get_date_string_from_system()
	if GameState.daily_claimed_date == today:
		return
	var day := maxi(GameState.daily_streak, 1)
	var amount := 100.0
	if not _pending_daily.is_empty():
		day = int(_pending_daily.get("day", day))
		amount = float(_pending_daily.get("amount", amount))
	else:
		amount = DailyRewardManager.get_reward_amount(day)
	_show_daily(day, amount)


func _show_daily(day: int, amount: float) -> void:
	_pending_daily = {"day": day, "amount": amount}
	daily_day_label.text = "DAY %d STREAK" % day
	daily_amount_label.text = "+$" + Economy.format_number(amount)
	_fill_daily_pips(day)
	daily_popup.visible = true
	_daily_popup_shown = true


func _on_claim_daily() -> void:
	DailyRewardManager.claim()
	daily_popup.visible = false


# --- Auto spawn -------------------------------------------------------------

## GameState placed a free bomb; slots_changed already built it, so pop it in.
func _on_bomb_spawned(index: int, tier: int) -> void:
	if index < 0 or index >= slot_bombs.size():
		return
	var bomb := slot_bombs[index]
	if bomb == null or slot_tiers[index] != tier:
		return
	bomb.scale = Vector3(0.2, 0.2, 0.2)
	var tween := create_tween()
	tween.tween_property(bomb, "scale", Vector3(1.12, 1.12, 1.12), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(bomb, "scale", Vector3.ONE, 0.10)
