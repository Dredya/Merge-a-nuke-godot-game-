extends SceneTree

## Rebuilds resources/ui_theme.tres from data/ui_tokens.json, the record of truth
## (mirrored in the Figma file). Every token colour and number is also written onto
## the theme type "Tokens", so scripts ask the theme (get_theme_color(&"cash_deep", &"Tokens"),
## get_theme_constant(&"size_touch_min", &"Tokens")) instead of using hex literals.
## Theme item names cannot contain "-", so color.cash-deep becomes cash_deep, and
## numbers are named <group>_<key> (radius_l, space_4, size_nav, font_size_cash).
## Run: godot --headless --path . --script tools/build_theme.gd

const OUT_PATH := "res://resources/ui_theme.tres"
const TOKENS_PATH := "res://data/ui_tokens.json"
## Tokens give the visible outline in px; Godot's outline_size is centred on the
## glyph edge, so about half of it shows. Calibrated against the Figma frames.
const OUTLINE_FACTOR := 2
const NUMBER_GROUPS := ["radius", "border", "space", "size", "font-size"]

var tk: Dictionary
var fonts: Dictionary = {}


func _init() -> void:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(TOKENS_PATH))
	if not (parsed is Dictionary):
		push_error("Cannot read " + TOKENS_PATH)
		quit(1)
		return
	tk = parsed
	for key: String in tk["font"]:
		var spec: Dictionary = tk["font"][key]
		var file := load(str(spec["file"])) as FontFile
		if file == null:
			push_error("Theme font missing: " + str(spec["file"]))
			quit(1)
			return
		if file.get_supported_variation_list().is_empty():
			fonts[key] = file
		else:
			# Variable font: pick the weight on its axis instead of synthetic bold.
			var variation := FontVariation.new()
			variation.base_font = file
			# Keyed by the OpenType tag; a StringName key is silently ignored.
			var wght := TextServerManager.get_primary_interface().name_to_tag("wght")
			variation.variation_opentype = {wght: float(spec["weight"])}
			fonts[key] = variation

	var theme := Theme.new()
	theme.default_font = fonts["body"]
	theme.default_font_size = int(tk["font-size"]["body"])
	_apply_tokens(theme)
	_apply_labels(theme)
	_apply_panels(theme)
	_apply_buttons(theme)
	_apply_progress(theme)

	var err := ResourceSaver.save(theme, OUT_PATH)
	print("Theme saved: ", OUT_PATH, " err=", err)
	quit(0 if err == OK else 1)


func _apply_tokens(theme: Theme) -> void:
	for key: String in tk["color"]:
		theme.set_color(key.replace("-", "_"), "Tokens", _color(key))
	for group: String in NUMBER_GROUPS:
		for key: String in tk[group]:
			theme.set_constant(("%s_%s" % [group, key]).replace("-", "_"), "Tokens", int(tk[group][key]))


func _apply_labels(theme: Theme) -> void:
	_label_style(theme, "Label", "body", {})
	for variant: String in tk["label"]:
		theme.set_type_variation(variant, "Label")
		var entry: Dictionary = tk["label"][variant]
		_label_style(theme, variant, str(entry["type"]), entry)


## Font, size, colour, outline and hard shadow of one type style on a theme type.
## `entry` may override color, outline and shadow. Buttons have no text shadow in Godot.
func _label_style(theme: Theme, type_name: String, type_key: String, entry: Dictionary, with_shadow: bool = true) -> void:
	var style: Dictionary = tk["type"][type_key]
	var outline := int(entry.get("outline", style["outline"])) * OUTLINE_FACTOR
	theme.set_font("font", type_name, fonts[str(style["font"])])
	theme.set_font_size("font_size", type_name, int(style["size"]))
	theme.set_color("font_color", type_name, _color(str(entry.get("color", style["color"]))))
	theme.set_color("font_outline_color", type_name, _color("ink"))
	theme.set_constant("outline_size", type_name, outline)
	if not with_shadow:
		return
	var shadow: Array = entry.get("shadow", style["shadow"])
	var has_shadow := float(shadow[0]) != 0.0 or float(shadow[1]) != 0.0
	theme.set_color("font_shadow_color", type_name, _color("ink") if has_shadow else Color.TRANSPARENT)
	theme.set_constant("shadow_offset_x", type_name, int(shadow[0]))
	theme.set_constant("shadow_offset_y", type_name, int(shadow[1]))
	theme.set_constant("shadow_outline_size", type_name, outline)


func _apply_panels(theme: Theme) -> void:
	for variant: String in tk["panel"]:
		theme.set_type_variation(variant, "PanelContainer")
		theme.set_stylebox("panel", variant, _panel(tk["panel"][variant]))
	theme.set_stylebox("panel", "PanelContainer", _panel(tk["panel"]["PanelSection"]))


func _apply_buttons(theme: Theme) -> void:
	for variant: String in tk["button"]:
		theme.set_type_variation(variant, "Button")
		_button(theme, variant, tk["button"][variant])
	_button(theme, "Button", tk["button"]["GreenButton"])
	_button(theme, "OptionButton", tk["button"]["RecessedButton"])
	_button(theme, "CheckButton", tk["button"]["RecessedButton"])
	# Nav items draw their own tab panel and label (main.gd); the button is invisible.
	theme.set_type_variation("NavButton", "Button")
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		theme.set_stylebox(state, "NavButton", StyleBoxEmpty.new())


func _button(theme: Theme, type_name: String, entry: Dictionary) -> void:
	var common: Dictionary = tk["button_common"]
	var fill := _color(str(entry["fill"]))
	var disabled: Dictionary = common["disabled"]
	_label_style(theme, type_name, str(entry["type"]), {}, false)
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		theme.set_color(state, type_name, _color(str(entry["text"])))
	theme.set_color("font_disabled_color", type_name, _color(str(disabled["text"])))
	theme.set_color("icon_disabled_color", type_name, Color(1, 1, 1, float(disabled["icon-alpha"])))
	theme.set_constant("icon_max_width", type_name, int(tk["size"][str(common["icon-size"])]))
	theme.set_constant("h_separation", type_name, int(tk["space"][str(common["icon-gap"])]))
	var normal := _button_texture("normal", fill)
	var pressed := _button_texture("pressed", fill)
	theme.set_stylebox("normal", type_name, normal)
	theme.set_stylebox("hover", type_name, normal)
	theme.set_stylebox("pressed", type_name, pressed)
	theme.set_stylebox("hover_pressed", type_name, pressed)
	theme.set_stylebox("disabled", type_name, _button_texture("normal", _color(str(disabled["fill"]))))
	theme.set_stylebox("focus", type_name, StyleBoxEmpty.new())


## The greyscale 9-slice from Figma, tinted with the fill colour. Its lip comes out
## at 60% of the fill, close to (not exactly) the *-deep token.
func _button_texture(state: String, fill: Color) -> StyleBoxTexture:
	var spec: Dictionary = tk["button_common"]["texture"][state]
	var style := StyleBoxTexture.new()
	style.texture = load(str(spec["file"])) as Texture2D
	style.modulate_color = fill
	for side: String in ["left", "right", "top", "bottom"]:
		style.set("texture_margin_" + side, float(spec["margin"][side]))
		style.set("content_margin_" + side, float(spec["content-margin"][side]))
	return style


func _apply_progress(theme: Theme) -> void:
	var spec: Dictionary = tk["progress"]
	var track := _flat(_color(str(spec["track"]["fill"])), int(spec["track"]["radius"]))
	track.set_border_width_all(_ref("border", spec["track"]["border"]))
	track.border_color = _color(str(spec["track"]["outline"]))
	theme.set_stylebox("background", "ProgressBar", track)
	theme.set_stylebox("fill", "ProgressBar", _flat(_color(str(spec["fill"]["fill"])), int(spec["fill"]["radius"])))
	# Full board: same track, gold fill.
	theme.set_type_variation("ProgressBarFull", "ProgressBar")
	theme.set_stylebox("fill", "ProgressBarFull", _flat(_color(str(spec["fill-full"]["fill"])), int(spec["fill-full"]["radius"])))


# --- Token helpers -----------------------------------------------------------

func _color(key: String) -> Color:
	return Color.html(str(tk["color"][key]))


## A number field is either a literal or the key of a token in `group`.
func _ref(group: String, value: Variant) -> int:
	if value is String:
		return int(tk[group][value])
	return int(value)


func _flat(fill: Color, radius: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(radius)
	style.anti_aliasing = true
	return style


func _panel(entry: Dictionary) -> StyleBoxFlat:
	var style := _flat(_color(str(entry["fill"])), _ref("radius", entry["radius"]))
	var border := _ref("border", entry["border"])
	if entry.has("border-sides"):
		for side: String in entry["border-sides"]:
			style.set("border_width_" + side, border)
	else:
		style.set_border_width_all(border)
	style.border_color = _color(str(entry["outline"]))
	style.set_content_margin_all(float(_ref("space", entry["margin"])))
	if entry["shadow"] != null:
		var shadow: Dictionary = tk["shadow"][str(entry["shadow"])]
		var ink := _color(str(shadow["color"]))
		style.shadow_color = Color(ink, float(shadow["alpha"]))
		# Size 1 is the smallest Godot draws: an almost hard edge.
		style.shadow_size = maxi(1, int(shadow["blur"]))
		style.shadow_offset = Vector2(float(shadow["offset"][0]), float(shadow["offset"][1]))
	return style
