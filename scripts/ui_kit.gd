class_name UiKit
extends RefCounted

## Shared pieces of the Figma "Toy arsenal" UI kit for the sub-screens (Raid, Upgrades,
## Shop, Settings): backdrop, top bar, section panels, rows, icon buttons, price buttons,
## tags, switches and a segmented control. Sizes and colours come from the theme's Tokens
## (data/ui_tokens.json), never from literals here.

const THEME := preload("res://resources/ui_theme.tres")


static func color(token: StringName) -> Color:
	return THEME.get_color(token, &"Tokens")


static func num(token: StringName) -> int:
	return THEME.get_constant(token, &"Tokens")


static func icon(kind: String, size: float) -> UiIcon:
	var node := UiIcon.new()
	node.kind = kind
	node.custom_minimum_size = Vector2(size, size)
	node.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return node


static func label(text: String, variation: StringName, font_size: int = 0) -> Label:
	var node := Label.new()
	node.text = text
	node.theme_type_variation = variation
	if font_size > 0:
		node.add_theme_font_size_override(&"font_size", font_size)
	node.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return node


static func hbox(gap: int) -> HBoxContainer:
	var box := HBoxContainer.new()
	box.add_theme_constant_override(&"separation", gap)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return box


static func vbox(gap: int) -> VBoxContainer:
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", gap)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return box


## Builds a sub-screen inside `owner`: the blue backdrop, the top bar (cash pill and the
## screen's title with its icon) and a scrolling column for the sections.
## Returns {"content": VBoxContainer, "cash": Label, "income": Label, "top": Control}.
static func screen(owner: Control, title: String, icon_kind: String) -> Dictionary:
	var backdrop := UiBackdrop.new()
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	owner.add_child(backdrop)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var side := num(&"space_5")
	margin.add_theme_constant_override(&"margin_left", side)
	margin.add_theme_constant_override(&"margin_right", side)
	margin.add_theme_constant_override(&"margin_top", num(&"space_4"))
	margin.add_theme_constant_override(&"margin_bottom", num(&"space_4"))
	owner.add_child(margin)
	var column := vbox(num(&"space_4"))
	margin.add_child(column)

	var top := hbox(num(&"space_4"))
	column.add_child(top)
	var pill := PanelContainer.new()
	pill.theme_type_variation = &"PanelHud"
	pill.custom_minimum_size = Vector2(552, 168)
	top.add_child(pill)
	var pill_row := hbox(num(&"space_3"))
	pill.add_child(pill_row)
	pill_row.add_child(icon("cash", num(&"size_icon_l")))
	var cash_box := vbox(-6)
	cash_box.alignment = BoxContainer.ALIGNMENT_CENTER
	cash_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pill_row.add_child(cash_box)
	var cash := label("$0", &"CashAmount")
	cash_box.add_child(cash)
	var income_row := hbox(6)
	cash_box.add_child(income_row)
	income_row.add_child(icon("income", num(&"size_icon_s")))
	var income := label("+$0 / sec", &"IncomeLabel")
	income_row.add_child(income)

	var title_row := hbox(num(&"space_3"))
	title_row.alignment = BoxContainer.ALIGNMENT_END
	title_row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title_row)
	title_row.add_child(label(title, &"TitleLabel"))
	title_row.add_child(icon(icon_kind, num(&"size_icon_l")))

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(scroll)
	var content := vbox(num(&"space_4"))
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.mouse_filter = Control.MOUSE_FILTER_PASS
	scroll.add_child(content)
	var refs := {"content": content, "cash": cash, "income": income, "top": top}
	update_cash(refs)
	return refs


static func update_cash(refs: Dictionary) -> void:
	(refs["cash"] as Label).text = "$" + Economy.format_number(GameState.cash)
	(refs["income"] as Label).text = "+$" + Economy.format_number(Economy.income_per_second()) + " / sec"


## A section panel with its header (icon, title and an optional caption on the right).
## Returns {"panel": PanelContainer, "rows": VBoxContainer, "caption": Label or null}.
static func section(parent: Control, title: String, icon_kind: String, caption: String = "",
		caption_icon: String = "timer") -> Dictionary:
	var panel := PanelContainer.new()
	panel.theme_type_variation = &"PanelSection"
	panel.mouse_filter = Control.MOUSE_FILTER_PASS
	parent.add_child(panel)
	var box := vbox(num(&"space_3"))
	panel.add_child(box)
	var head := hbox(num(&"space_3"))
	box.add_child(head)
	head.add_child(icon(icon_kind, num(&"size_icon_m")))
	var title_label := label(title, &"H2")
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title_label)
	var caption_label: Label = null
	if caption != "":
		head.add_child(icon(caption_icon, num(&"size_icon_s")))
		caption_label = label(caption, &"MutedLabel")
		head.add_child(caption_label)
	var rows := vbox(num(&"space_3"))
	box.add_child(rows)
	return {"panel": panel, "rows": rows, "caption": caption_label}


## One row card: a square lead (an icon on a sunk plate, or `lead` itself), a body with
## a title and an optional second line, and a trailing control.
## Returns {"panel", "body", "title", "sub"}.
static func row(parent: Control, lead_icon: String, title: String, sub: String = "",
		trailing: Control = null, lead: Control = null) -> Dictionary:
	var panel := PanelContainer.new()
	panel.theme_type_variation = &"PanelCard"
	panel.custom_minimum_size.y = 168
	panel.mouse_filter = Control.MOUSE_FILTER_PASS
	parent.add_child(panel)
	var line := hbox(num(&"space_3"))
	panel.add_child(line)
	if lead == null:
		lead = PanelContainer.new()
		lead.theme_type_variation = &"PanelInset"
		lead.custom_minimum_size = Vector2(132, 132)
		var glyph := icon(lead_icon, 84)
		glyph.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		lead.add_child(glyph)
	lead.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.add_child(lead)
	var body := vbox(num(&"space_1"))
	body.alignment = BoxContainer.ALIGNMENT_CENTER
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(body)
	var title_label := label(title, &"WhiteLabel")
	title_label.clip_text = true
	title_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	body.add_child(title_label)
	var sub_label: Label = null
	if sub != "":
		sub_label = label(sub, &"MutedLabel")
		body.add_child(sub_label)
	if trailing != null:
		trailing.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		line.add_child(trailing)
	return {"panel": panel, "body": body, "title": title_label, "sub": sub_label}


## A coloured avatar square with an emblem, for raid targets.
static func avatar(fill: Color, emblem: String) -> PanelContainer:
	var plate := PanelContainer.new()
	plate.custom_minimum_size = Vector2(132, 132)
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = color(&"ink")
	style.set_border_width_all(num(&"border_outline"))
	style.set_corner_radius_all(num(&"radius_m"))
	plate.add_theme_stylebox_override(&"panel", style)
	var glyph := icon(emblem, 84)
	glyph.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	# The emblems are one-colour icons; the avatars draw them in ink.
	glyph.modulate = color(&"ink")
	plate.add_child(glyph)
	return plate


## A text line made of label parts: [[text, variation], ...] side by side, all at the
## caption size (the second line of a row).
static func parts(items: Array, gap: int = 8) -> HBoxContainer:
	var line := hbox(gap)
	for item: Array in items:
		if item[1] == &"icon":
			line.add_child(icon(str(item[0]), num(&"size_icon_s")))
		else:
			var part := label(str(item[0]), item[1], num(&"font_size_caption"))
			if item.size() > 2:
				part.add_theme_color_override(&"font_color", item[2])
			line.add_child(part)
	return line


static func progress(value: float, max_value: float) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(0, 30)
	bar.show_percentage = false
	bar.max_value = maxf(max_value, 1.0)
	bar.value = value
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return bar


## A button of the theme variation `variation` (GreenButton, OrangeButton, ...), with an
## optional icon before its text, drawn centred on the face above the lip.
static func button(text: String, variation: StringName, icon_kind: String = "",
		width: float = 264.0) -> Button:
	var node := Button.new()
	node.theme_type_variation = variation
	node.custom_minimum_size = Vector2(width, 132)
	var content := hbox(num(&"space_2"))
	content.alignment = BoxContainer.ALIGNMENT_CENTER
	if icon_kind != "":
		content.add_child(icon(icon_kind, num(&"size_icon_m")))
	var text_label := label(text, &"ButtonText")
	text_label.name = "Text"
	content.add_child(text_label)
	node.add_child(content)
	on_face(node, content)
	return node


## A two-line price button: a word on top ("UPGRADE", "CLAIM") and a coin with the cost.
static func price_button(top: String, cost: String, variation: StringName = &"GreenButton") -> Button:
	var node := Button.new()
	node.theme_type_variation = variation
	node.custom_minimum_size = Vector2(264, 132)
	var content := vbox(-6)
	content.alignment = BoxContainer.ALIGNMENT_CENTER
	var word := label(top, &"ButtonText")
	word.name = "Word"
	word.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	content.add_child(word)
	var cost_row := hbox(8)
	cost_row.alignment = BoxContainer.ALIGNMENT_CENTER
	cost_row.add_child(icon("cash", 42))
	var cost_label := label(cost, &"ButtonText")
	cost_label.name = "Cost"
	cost_label.add_theme_color_override(&"font_color", color(&"cash"))
	cost_row.add_child(cost_label)
	content.add_child(cost_row)
	node.add_child(content)
	on_face(node, content)
	return node


## Greys out a price button that cannot be used yet: recessed face; the cost turns red
## when it is a price the player cannot afford (`price`), and stays gold for a reward.
static func set_affordable(node: Button, affordable: bool, variation: StringName = &"GreenButton",
		price: bool = true) -> void:
	node.theme_type_variation = variation if affordable else &"RecessedButton"
	var cost := node.find_child("Cost", true, false) as Label
	if cost != null:
		cost.add_theme_color_override(&"font_color", color(&"danger") if price and not affordable else color(&"cash"))
	var word := node.find_child("Word", true, false) as Label
	if word != null:
		word.modulate.a = 1.0 if affordable else 0.6


## Keeps `content` centred on the button's face (above its lip) and moves it with the face.
static func on_face(node: Button, content: Control) -> void:
	content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var normal := node.get_theme_stylebox(&"normal")
	var press := node.get_theme_stylebox(&"pressed").content_margin_top - normal.content_margin_top
	content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	content.offset_top = normal.content_margin_top
	content.offset_bottom = -normal.content_margin_bottom
	node.button_down.connect(func() -> void: content.position.y += press)
	node.button_up.connect(func() -> void: content.position.y -= press)


## A dark tag in place of a button: "LOCKED", "MAXED", "CLAIMED".
static func tag(text: String, icon_kind: String, text_color: Color, width: float = 264.0) -> PanelContainer:
	var plate := PanelContainer.new()
	plate.theme_type_variation = &"PanelTag"
	plate.custom_minimum_size = Vector2(width, 132)
	var line := hbox(num(&"space_2"))
	line.alignment = BoxContainer.ALIGNMENT_CENTER
	plate.add_child(line)
	if icon_kind != "":
		line.add_child(icon(icon_kind, 42))
	var text_label := label(text, &"LockedLabel")
	text_label.add_theme_color_override(&"font_color", text_color)
	line.add_child(text_label)
	return plate


## The on/off switch of the Settings rows.
static func switch(on: bool, toggled: Callable) -> CheckButton:
	var node := CheckButton.new()
	node.button_pressed = on
	node.custom_minimum_size = Vector2(168, 132)
	node.focus_mode = Control.FOCUS_NONE
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"]:
		node.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	node.add_theme_constant_override(&"icon_max_width", 0)
	node.add_theme_icon_override(&"checked", _switch_texture(true))
	node.add_theme_icon_override(&"unchecked", _switch_texture(false))
	node.toggled.connect(toggled)
	return node


static var _switch_cache: Dictionary = {}


## Draws the switch (track and knob) once per state into a texture.
static func _switch_texture(on: bool) -> Texture2D:
	if _switch_cache.has(on):
		return _switch_cache[on]
	var w := 168
	var h := 90
	var image := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var track := color(&"go") if on else color(&"panel_sunk")
	var ink := color(&"ink")
	var knob := color(&"white") if on else color(&"text_muted")
	var r := h * 0.5
	for y in h:
		for x in w:
			var cx := clampf(float(x), r, float(w) - r)
			var d := Vector2(float(x) + 0.5, float(y) + 0.5).distance_to(Vector2(cx, r))
			if d <= r:
				image.set_pixel(x, y, ink if d > r - 6.0 else track)
	var kx := float(w) - r if on else r
	for y in h:
		for x in w:
			var d := Vector2(float(x) + 0.5, float(y) + 0.5).distance_to(Vector2(kx, r))
			if d <= r - 12.0:
				image.set_pixel(x, y, knob if d < r - 16.0 else ink)
	var texture := ImageTexture.create_from_image(image)
	_switch_cache[on] = texture
	return texture


## A segmented control of two or more options. `selected` is the index; `picked` gets it.
static func segmented(options: Array, selected: int, picked: Callable) -> PanelContainer:
	var plate := PanelContainer.new()
	plate.theme_type_variation = &"PanelTag"
	plate.custom_minimum_size = Vector2(396, 132)
	var line := hbox(0)
	plate.add_child(line)
	var group := ButtonGroup.new()
	for i in options.size():
		var option := Button.new()
		option.toggle_mode = true
		option.button_group = group
		option.button_pressed = i == selected
		option.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		option.focus_mode = Control.FOCUS_NONE
		option.text = str(options[i])
		option.theme_type_variation = &"BlueButton" if i == selected else &"NavButton"
		option.add_theme_color_override(&"font_color", color(&"text_muted"))
		option.toggled.connect(func(on: bool) -> void:
			option.theme_type_variation = &"BlueButton" if on else &"NavButton"
			if on:
				picked.call(i))
		line.add_child(option)
	return plate


## A confirm pop-up on the shell's Overlay (above the nav): dim, panel with a title
## ribbon, a big icon, the question, and Cancel / confirm buttons. `on_ok` runs on confirm.
static func confirm(owner: Control, title: String, body: String, icon_kind: String, ok_text: String,
		ok_variation: StringName, on_ok: Callable) -> Control:
	var main := owner.find_parent("Main")
	var host: Control = main.get_node_or_null("Overlay") as Control if main != null else null
	if host == null:
		host = owner
	var layer := Control.new()
	layer.name = "ConfirmPopup"
	layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	host.add_child(layer)
	var dim := ColorRect.new()
	dim.color = color(&"dim")
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(dim)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(centre)
	var panel := PanelContainer.new()
	panel.theme_type_variation = &"PanelPopup"
	panel.custom_minimum_size = Vector2(936, 0)
	centre.add_child(panel)
	var box := vbox(num(&"space_4"))
	panel.add_child(box)
	var ribbon := PanelContainer.new()
	ribbon.theme_type_variation = &"PanelRibbon"
	ribbon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var ribbon_label := label(title, &"TitleLabel")
	ribbon_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ribbon.add_child(ribbon_label)
	box.add_child(ribbon)
	var glyph := icon(icon_kind, 120)
	glyph.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(glyph)
	var text := label(body, &"WhiteLabel")
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.custom_minimum_size.x = 780
	box.add_child(text)
	var buttons := hbox(num(&"space_4"))
	box.add_child(buttons)
	var cancel := button("CANCEL", &"RecessedButton", "", 0.0)
	cancel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	buttons.add_child(cancel)
	var ok := button(ok_text, ok_variation, "", 0.0)
	ok.name = "OkButton"
	ok.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	buttons.add_child(ok)
	cancel.pressed.connect(layer.queue_free)
	ok.pressed.connect(func() -> void:
		layer.queue_free()
		on_ok.call())
	return layer
