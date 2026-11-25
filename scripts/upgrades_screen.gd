extends Control

## Upgrades screen (Figma 12): an UPGRADES section with one row per upgrade (level,
## the effect now and after the next level, progress, a price button or MAXED), and a
## PRESTIGE section with its confirm pop-up.

## Lead icon per upgrade id.
const ICONS := {"spawn_tier": "up_spawn_tier", "slot_count": "up_grid", "offline_cap": "up_offline"}

var _refs: Dictionary
var _rows: VBoxContainer
var _prestige_rows: VBoxContainer
## upgrade id -> its price button, so cash changes only restyle them.
var _buttons: Dictionary = {}


func _ready() -> void:
	_refs = UiKit.screen(self, "UPGRADES", "nav_upgrades")
	var content := _refs["content"] as VBoxContainer
	_rows = UiKit.section(content, "UPGRADES", "nav_upgrades")["rows"]
	var prestige := UiKit.section(content, "PRESTIGE", "prestige")
	_prestige_rows = prestige["rows"]
	var note := UiKit.label("Reach tier 100 to prestige: restart your base with a permanent income bonus.",
		&"MutedLabel")
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	(prestige["rows"] as VBoxContainer).get_parent().add_child(note)
	Economy.upgrades_loaded.connect(_refresh)
	Economy.upgrade_purchased.connect(func(_id: String) -> void: _refresh())
	GameState.cash_changed.connect(_on_cash_changed)
	Economy.income_granted.connect(func(_amount: float) -> void: UiKit.update_cash(_refs))
	_refresh()


func _on_cash_changed(_cash: float) -> void:
	UiKit.update_cash(_refs)
	for id: String in _buttons:
		UiKit.set_affordable(_buttons[id] as Button, Economy.can_buy_upgrade(id))


func _refresh() -> void:
	UiKit.update_cash(_refs)
	for child in _rows.get_children():
		child.queue_free()
	_buttons.clear()
	for upgrade in Economy.upgrades:
		if upgrade is Dictionary:
			_add_upgrade_row(upgrade as Dictionary)
	_refresh_prestige()


func _add_upgrade_row(upgrade: Dictionary) -> void:
	var id := str(upgrade.get("id", ""))
	var level := Economy.get_upgrade_level(id)
	var max_level := int(upgrade.get("max_level", 1))
	var maxed := level >= max_level
	var trailing: Control
	if maxed:
		trailing = UiKit.tag("MAXED", "check", UiKit.color(&"live"), 220.0)
	else:
		var buy := UiKit.price_button("UPGRADE", "$" + Economy.format_number(Economy.get_upgrade_cost(id)))
		buy.pressed.connect(Economy.buy_upgrade.bind(id))
		UiKit.set_affordable(buy, Economy.can_buy_upgrade(id))
		_buttons[id] = buy
		trailing = buy
	var row := UiKit.row(_rows, str(ICONS.get(id, "nav_upgrades")), str(upgrade.get("name", id)), "", trailing)
	var body := row["body"] as VBoxContainer
	var effect := float(upgrade.get("effect_per_level", 1))
	var items: Array = [["LV %d/%d" % [level, max_level], &"MutedLabel"], [_effect(id, level, effect), &"WhiteLabel"]]
	if not maxed:
		items.append(["chevron_right", &"icon"])
		items.append([_effect(id, level + 1, effect), &"WhiteLabel", UiKit.color(&"live")])
	body.add_child(UiKit.parts(items))
	body.add_child(UiKit.progress(float(level), float(max_level)))


## What an upgrade gives at `level`, in the words of the Figma rows.
func _effect(id: String, level: int, effect: float) -> String:
	match id:
		"spawn_tier":
			return "Tier %d" % (1 + level)
		"slot_count":
			return "%d slots" % (GameState.BASE_SLOTS + level * int(effect))
		"offline_cap":
			return "%d hours" % int(8.0 + float(level) * effect)
	return "LV %d" % level


func _refresh_prestige() -> void:
	for child in _prestige_rows.get_children():
		child.queue_free()
	var now := Economy.prestige_money_multiplier
	var next := pow(1.5, float(GameState.prestige_level + 1))
	var trailing: Control
	if GameState.can_prestige():
		var go := UiKit.button("PRESTIGE", &"GoldButton", "prestige")
		go.pressed.connect(_ask_prestige)
		trailing = go
	else:
		trailing = UiKit.tag("TIER 100", "lock_small", UiKit.color(&"text_muted"))
	var row := UiKit.row(_prestige_rows, "prestige", "Prestige", "", trailing)
	(row["body"] as VBoxContainer).add_child(UiKit.parts([
		["Income x%.2f" % now, &"WhiteLabel"], ["chevron_right", &"icon"],
		["x%.2f" % next, &"WhiteLabel", UiKit.color(&"live")],
	]))


func _ask_prestige() -> void:
	UiKit.confirm(self, "PRESTIGE?", "Restart your base for a permanent x1.5 income bonus. Your bombs, cash and upgrades reset.",
		"prestige", "PRESTIGE", &"GoldButton", _on_prestige_confirmed)


func _on_prestige_confirmed() -> void:
	if GameState.prestige():
		var main := get_tree().root.get_node_or_null("Main")
		if main != null:
			main.call("show_screen", "base")
