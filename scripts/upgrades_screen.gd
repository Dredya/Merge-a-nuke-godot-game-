extends Control

const UiIconScript = preload("res://scripts/ui_icon.gd")

## Upgrades screen: spend cash to raise the free-spawn tier and offline cap.

var _cash_label: Label
var _list: VBoxContainer
var _buttons: Dictionary = {}
var _prestige_button: Button
var _prestige_status: Label
var _prestige_dialog: AcceptDialog


func _ready() -> void:
	_build_ui()
	Economy.upgrades_loaded.connect(_refresh)
	Economy.upgrade_purchased.connect(func(_id): _refresh())
	GameState.cash_changed.connect(_on_cash_changed)
	_refresh()


func _on_cash_changed(_cash: float) -> void:
	if _cash_label == null:
		return
	_cash_label.text = "$" + Economy.format_number(GameState.cash)
	for id in _buttons.keys():
		var button := _buttons[id] as Button
		if button != null:
			button.disabled = not Economy.can_buy_upgrade(str(id))


func _build_ui() -> void:
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 20)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_right", 20)
	margin.add_theme_constant_override("margin_bottom", 12)
	add_child(margin)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	margin.add_child(box)

	var header := HBoxContainer.new()
	box.add_child(header)
	var title := Label.new()
	title.text = "UPGRADES"
	title.theme_type_variation = &"TitleLabel"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	_cash_label = Label.new()
	_cash_label.theme_type_variation = &"CashAmount"
	_cash_label.add_theme_font_size_override("font_size", 44)
	_cash_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	header.add_child(_cash_label)

	var hint := Label.new()
	hint.text = "Permanent boosts for your base."
	hint.theme_type_variation = &"MutedLabel"
	box.add_child(hint)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(scroll)

	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list.add_theme_constant_override("separation", 12)
	scroll.add_child(_list)

	# Prestige card lives outside the scroll so it stays visible.
	var prestige_panel := PanelContainer.new()
	prestige_panel.theme_type_variation = &"PanelSection"
	box.add_child(prestige_panel)
	var prestige_box := VBoxContainer.new()
	prestige_box.add_theme_constant_override("separation", 10)
	prestige_panel.add_child(prestige_box)

	var prestige_header := HBoxContainer.new()
	prestige_header.add_theme_constant_override("separation", 10)
	prestige_box.add_child(prestige_header)
	var prestige_icon := UiIconScript.new()
	prestige_icon.kind = "star"
	prestige_icon.icon_color = Color("#FFC83D")
	prestige_icon.accent_color = Color("#B6F23C")
	prestige_icon.custom_minimum_size = Vector2(48, 48)
	prestige_header.add_child(prestige_icon)
	var prestige_title := Label.new()
	prestige_title.text = "PRESTIGE"
	prestige_title.theme_type_variation = &"H2"
	prestige_title.add_theme_color_override("font_color", Color("#FFC83D"))
	prestige_header.add_child(prestige_title)

	_prestige_status = Label.new()
	_prestige_status.theme_type_variation = &"MutedLabel"
	_prestige_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	prestige_box.add_child(_prestige_status)

	var prestige_hint := Label.new()
	prestige_hint.text = "Reset your run for permanent bonuses. Requires reaching Tier 100."
	prestige_hint.theme_type_variation = &"MutedLabel"
	prestige_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	prestige_box.add_child(prestige_hint)

	_prestige_button = Button.new()
	_prestige_button.theme_type_variation = &"GoldButton"
	_prestige_button.custom_minimum_size = Vector2(0, 72)
	_prestige_button.add_theme_font_size_override("font_size", 26)
	_prestige_button.text = "PRESTIGE"
	_prestige_button.pressed.connect(func(): _prestige_dialog.popup_centered())
	prestige_box.add_child(_prestige_button)

	_prestige_dialog = AcceptDialog.new()
	_prestige_dialog.title = "Prestige?"
	_prestige_dialog.dialog_text = "Reset your run for permanent bonuses? This cannot be undone."
	_prestige_dialog.confirmed.connect(_on_prestige_confirmed)
	add_child(_prestige_dialog)


func _refresh() -> void:
	if _cash_label == null:
		return
	_cash_label.text = "$" + Economy.format_number(GameState.cash)
	_refresh_prestige()
	for child in _list.get_children():
		child.queue_free()
	_buttons.clear()
	for upgrade in Economy.upgrades:
		if not (upgrade is Dictionary):
			continue
		var id := str(upgrade.get("id", ""))
		var level := Economy.get_upgrade_level(id)
		var max_level := int(upgrade.get("max_level", 1))
		var cost := Economy.get_upgrade_cost(id)
		var card := PanelContainer.new()
		card.theme_type_variation = &"PanelCard"
		_list.add_child(card)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		card.add_child(row)

		var badge_panel := PanelContainer.new()
		badge_panel.custom_minimum_size = Vector2(88, 88)
		var badge_color := _badge_color(id)
		badge_panel.add_theme_stylebox_override("panel", _badge_style(badge_color))
		row.add_child(badge_panel)
		var badge := UiIconScript.new()
		badge.kind = _badge_icon(id)
		badge.icon_color = Color("#0E1420")
		badge.accent_color = Color("#0E1420")
		badge.plate_color = badge_color
		badge.custom_minimum_size = Vector2(58, 58)
		badge.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		badge.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		badge_panel.add_child(badge)

		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info)
		var name_label := Label.new()
		name_label.text = str(upgrade.get("name", id))
		name_label.theme_type_variation = &"WhiteLabel"
		info.add_child(name_label)
		var level_label := Label.new()
		level_label.text = "LEVEL %d / %d  •  %s" % [level, max_level, _effect_text(id)]
		level_label.theme_type_variation = &"MutedLabel"
		level_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info.add_child(level_label)
		var progress := ProgressBar.new()
		progress.custom_minimum_size = Vector2(0, 16)
		progress.show_percentage = false
		progress.max_value = float(maxi(1, max_level))
		progress.value = float(level)
		info.add_child(progress)
		var cost_label := Label.new()
		cost_label.text = "MAXED" if level >= max_level else "COST $%s" % Economy.format_number(cost)
		cost_label.theme_type_variation = &"GoldLabel"
		info.add_child(cost_label)

		var buy := Button.new()
		buy.theme_type_variation = &"GreenButton"
		buy.custom_minimum_size = Vector2(200, 72)
		buy.add_theme_font_size_override("font_size", 25)
		buy.text = "MAX" if level >= max_level else "UPGRADE"
		buy.disabled = not Economy.can_buy_upgrade(id)
		buy.pressed.connect(_on_buy.bind(id))
		row.add_child(buy)
		_buttons[id] = buy


func _badge_icon(id: String) -> String:
	match id:
		"spawn_tier":
			return "spawn_tier"
		"slot_count":
			return "grid"
		"offline_cap":
			return "offline"
		_:
			return "star"


func _badge_color(id: String) -> Color:
	match id:
		"spawn_tier":
			return Color("#FFC83D")
		"slot_count":
			return Color("#B6F23C")
		"offline_cap":
			return Color("#4FE0FF")
		_:
			return Color("#C77DFF")


func _badge_style(color: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.border_color = Color("#0E1420")
	style.set_border_width_all(3)
	style.set_corner_radius_all(16)
	style.content_margin_left = 8
	style.content_margin_right = 8
	style.content_margin_top = 8
	style.content_margin_bottom = 8
	style.shadow_color = Color(0.01, 0.02, 0.05, 0.45)
	style.shadow_size = 5
	style.shadow_offset = Vector2(0, 3)
	return style


func _effect_text(id: String) -> String:
	match id:
		"spawn_tier":
			return "free bombs spawn at a higher tier"
		"offline_cap":
			return "offline earning limit"
		_:
			return "bonus"


func _refresh_prestige() -> void:
	if _prestige_status == null:
		return
	_prestige_status.text = "Level %d  •  Spawn -%ds  •  Money x%.2f" % [
		GameState.prestige_level, GameState.prestige_level, Economy.prestige_money_multiplier
	]
	if _prestige_button != null:
		_prestige_button.disabled = not GameState.can_prestige()
		_prestige_button.text = "PRESTIGE" if GameState.can_prestige() else "REACH TIER 100"


func _on_prestige_confirmed() -> void:
	if GameState.prestige():
		var main := get_tree().root.get_node_or_null("Main")
		if main != null:
			main.call("show_screen", "base")


func _on_buy(id: String) -> void:
	# A successful buy emits upgrade_purchased, which already calls _refresh().
	Economy.buy_upgrade(id)
