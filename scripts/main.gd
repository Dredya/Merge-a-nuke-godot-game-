extends Control

## Main shell: safe area, screen switcher, the five-button bottom nav, and the
## Overlay layer above the nav where screens put their pop-ups and toasts.

const SCREENS := {
	"base": preload("res://scenes/base_screen.tscn"),
	"shop": preload("res://scenes/shop_screen.tscn"),
	"raid": preload("res://scenes/raid_screen.tscn"),
	"upgrades": preload("res://scenes/upgrades_screen.tscn"),
	"settings": preload("res://scenes/settings_screen.tscn"),
}
## Nav item layout from the Figma NavItem (data/ui_tokens.json layout.nav): tab inset
## (sides, top), active bar size, active icon size, badge (x, y from the item's top
## centre, diameter).
const NAV_TAB_INSET := Vector2(9.0, 15.0)
const NAV_BAR := Vector2(96.0, 9.0)
const NAV_ICON_ACTIVE := 84.0
const NAV_BADGE := Vector3(24.0, 18.0, 57.0)
## Max logical width of the centered UI column on wide windows (desktop/tablet).
const MAX_CONTENT_WIDTH := 1200.0

@onready var safe_area: MarginContainer = $SafeArea
@onready var screen_container: Control = $SafeArea/ScreenContainer
@onready var nav_bar: PanelContainer = $BottomNav
@onready var nav_margin: MarginContainer = $BottomNav/NavMargin
@onready var base_button: Button = $BottomNav/NavMargin/NavRow/BaseButton
@onready var shop_button: Button = $BottomNav/NavMargin/NavRow/ShopButton
@onready var raid_button: Button = $BottomNav/NavMargin/NavRow/RaidButton
@onready var upgrades_button: Button = $BottomNav/NavMargin/NavRow/UpgradesButton
@onready var settings_button: Button = $BottomNav/NavMargin/NavRow/SettingsButton

## Capture tool only: safe insets (left, top, right, bottom, canvas px) to pretend,
## so desktop captures line up with the phone mock-ups.
var debug_insets := Vector4.ZERO
var _shop_badge: Control

var _current_screen: Control = null
var _current_name: String = ""


func get_current_screen_name() -> String:
	return _current_name
var _nav_parts: Dictionary = {}


func _ready() -> void:
	($Background as ColorRect).color = get_theme_color(&"ink", &"Tokens")
	_setup_nav()
	_apply_safe_area()
	get_viewport().size_changed.connect(_apply_safe_area)
	if not OS.has_feature("mobile"):
		# Keep the desktop window from being shrunk below readable size.
		get_window().min_size = Vector2i(360, 640)
	show_screen("base")


func _apply_safe_area() -> void:
	var insets := debug_insets
	if OS.has_feature("mobile") and insets == Vector4.ZERO:
		# The safe rect is in physical pixels but the UI is laid out in canvas units
		# (always 1080 wide), so scale it before using it as a margin.
		var window := Vector2(DisplayServer.window_get_size())
		var safe := DisplayServer.get_display_safe_area()
		if safe.size.x > 0 and safe.size.y > 0 and window.x > 0.0:
			var to_canvas := get_viewport().get_visible_rect().size.x / window.x
			insets = Vector4(safe.position.x, safe.position.y, window.x - safe.end.x, window.y - safe.end.y) * to_canvas
			# Clamp so a bogus report can never collapse the UI to nothing.
			insets = insets.clamp(Vector4.ZERO, Vector4.ONE * 200.0)
	safe_area.add_theme_constant_override("margin_left", int(insets.x))
	safe_area.add_theme_constant_override("margin_top", int(insets.y))
	safe_area.add_theme_constant_override("margin_right", int(insets.z))
	nav_margin.add_theme_constant_override("margin_left", int(insets.x))
	nav_margin.add_theme_constant_override("margin_right", int(insets.z))
	nav_margin.add_theme_constant_override("margin_bottom", int(insets.w))
	# Screens end where the nav starts; the nav background runs to the bottom edge.
	safe_area.offset_bottom = -nav_bar.get_combined_minimum_size().y
	_apply_content_width_cap()


func _apply_content_width_cap() -> void:
	# On windows much wider than 9:16 (desktop landscape, 4:3 tablets) keep the
	# UI in a centered column instead of stretching it across the screen.
	var wide := get_viewport().get_visible_rect().size.x > MAX_CONTENT_WIDTH
	for column: Control in [safe_area, nav_bar]:
		column.anchor_left = 0.5 if wide else 0.0
		column.anchor_right = 0.5 if wide else 1.0
		column.offset_left = -MAX_CONTENT_WIDTH * 0.5 if wide else 0.0
		column.offset_right = MAX_CONTENT_WIDTH * 0.5 if wide else 0.0


func _setup_nav() -> void:
	var defs: Array[Dictionary] = [
		{"name": "base", "label": "Base", "icon": "nav_base", "button": base_button},
		{"name": "shop", "label": "Shop", "icon": "nav_shop", "button": shop_button},
		{"name": "raid", "label": "Raid", "icon": "nav_raid", "button": raid_button},
		{"name": "upgrades", "label": "Upgrades", "icon": "nav_upgrades", "button": upgrades_button},
		{"name": "settings", "label": "Settings", "icon": "nav_settings", "button": settings_button},
	]
	for def in defs:
		var button := def["button"] as Button
		var screen_name := str(def["name"])
		var parts := _decorate_nav_button(button, str(def["icon"]), str(def["label"]))
		_nav_parts[screen_name] = parts
		button.pressed.connect(show_screen.bind(screen_name))
		button.pressed.connect(_press_anim.bind(button))
	_shop_badge = _add_badge(shop_button)
	# Deferred so a claim has finished updating its state before the badge looks.
	GameState.cash_changed.connect(func(_cash: float) -> void: _update_badges.call_deferred())
	MissionManager.mission_progress_changed.connect(func(_id: String, _p: int) -> void: _update_badges.call_deferred())
	_update_badges()


func _decorate_nav_button(button: Button, icon_kind: String, label_text: String) -> Dictionary:
	button.text = ""
	button.theme_type_variation = &"NavButton"
	button.custom_minimum_size = Vector2(0.0, get_theme_constant(&"size_nav", &"Tokens"))
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	# Active state: a raised tab inset in the item, with a lime bar on its top edge.
	var tab := PanelContainer.new()
	tab.theme_type_variation = &"PanelNavTab"
	tab.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tab.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tab.offset_left = NAV_TAB_INSET.x
	tab.offset_top = NAV_TAB_INSET.y
	tab.offset_right = -NAV_TAB_INSET.x
	tab.offset_bottom = -NAV_TAB_INSET.x
	button.add_child(tab)
	var bar := ColorRect.new()
	bar.color = get_theme_color(&"live", &"Tokens")
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.set_anchors_preset(Control.PRESET_CENTER_TOP)
	bar.offset_left = -NAV_BAR.x * 0.5
	bar.offset_right = NAV_BAR.x * 0.5
	bar.offset_top = NAV_TAB_INSET.y - NAV_BAR.y
	bar.offset_bottom = NAV_TAB_INSET.y
	button.add_child(bar)

	var box := VBoxContainer.new()
	box.name = "Content"
	box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 0)
	button.add_child(box)

	var icon := UiIcon.new()
	icon.name = "Icon"
	icon.kind = icon_kind
	icon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(icon)

	var label := Label.new()
	label.name = "Label"
	label.text = label_text
	label.theme_type_variation = &"NavLabel"
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(label)

	return {"icon": icon, "label": label, "tab": tab, "bar": bar}


func _add_badge(button: Button) -> Control:
	# Danger pill with "!", top right of the item's icon.
	var badge := PanelContainer.new()
	badge.theme_type_variation = &"PanelBadge"
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.set_anchors_preset(Control.PRESET_CENTER_TOP)
	badge.offset_left = NAV_BADGE.x
	badge.offset_top = NAV_BADGE.y
	badge.offset_right = NAV_BADGE.x + NAV_BADGE.z
	badge.offset_bottom = NAV_BADGE.y + NAV_BADGE.z
	var mark := Label.new()
	mark.text = "!"
	mark.theme_type_variation = &"ButtonText"
	mark.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mark.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	badge.add_child(mark)
	badge.visible = false
	button.add_child(badge)
	return badge


func _update_badges() -> void:
	# Shop: something is waiting to be collected (today's daily reward or a finished mission).
	var waiting := GameState.daily_claimed_date != Time.get_date_string_from_system()
	for mission in MissionManager.get_missions():
		if mission is Dictionary:
			var id := str(mission.get("id", ""))
			var done := int(GameState.mission_progress.get(id, 0)) >= int(mission.get("target", 1))
			waiting = waiting or (done and not bool(GameState.mission_claimed.get(id, false)))
	_shop_badge.visible = waiting


func show_screen(screen_name: String) -> void:
	if screen_name == _current_name or not SCREENS.has(screen_name):
		_set_active_screen(screen_name)
		return
	if _current_screen != null:
		_current_screen.queue_free()
		_current_screen = null
	_current_screen = (SCREENS[screen_name] as PackedScene).instantiate() as Control
	screen_container.add_child(_current_screen)
	_current_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_current_name = screen_name
	_set_active_screen(screen_name)
	_animate_buttons(_current_screen)
	_update_badges()


func _set_active_screen(screen_name: String) -> void:
	for key in _nav_parts.keys():
		var parts: Dictionary = _nav_parts[key]
		var active := str(key) == screen_name
		var color := get_theme_color(&"live" if active else &"text_muted", &"Tokens")
		(parts["label"] as Label).add_theme_color_override("font_color", color)
		var icon_size := NAV_ICON_ACTIVE if active else float(get_theme_constant(&"size_icon_m", &"Tokens"))
		(parts["icon"] as Control).custom_minimum_size = Vector2(icon_size, icon_size)
		(parts["tab"] as Control).visible = active
		(parts["bar"] as Control).visible = active


func _animate_buttons(root: Node) -> void:
	for child in _all_buttons(root):
		if not child.pressed.is_connected(_press_anim):
			child.pressed.connect(_press_anim.bind(child))


func _all_buttons(node: Node) -> Array[Button]:
	var result: Array[Button] = []
	if node is Button:
		result.append(node as Button)
	for child in node.get_children():
		result.append_array(_all_buttons(child))
	return result


func _press_anim(button: Button) -> void:
	if not is_instance_valid(button):
		return
	button.pivot_offset = button.size * 0.5
	button.scale = Vector2(0.96, 0.96)
	var tween := create_tween()
	tween.tween_property(button, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
