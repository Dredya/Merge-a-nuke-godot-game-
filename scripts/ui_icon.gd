class_name UiIcon
extends Control

## Icon by name. Draws res://assets/ui/icons/<kind>.svg (exported from the Figma
## kit) when it exists, as exported and never tinted; kinds without an SVG yet
## keep their code-drawn shape below, coloured with icon_color / accent_color.

const ICON_DIR := "res://assets/ui/icons/%s.svg"

@export var kind: String = "cash":
	set(value):
		kind = value
		var path := ICON_DIR % kind
		_texture = load(path) as Texture2D if ResourceLoader.exists(path) else null
		queue_redraw()

var _texture: Texture2D

@export var icon_color: Color = Color("#FFC83D"):
	set(value):
		icon_color = value
		queue_redraw()

@export var accent_color: Color = Color("#B6F23C"):
	set(value):
		accent_color = value
		queue_redraw()

@export var plate_color: Color = Color("#0B1020")


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# The SVGs are imported at 2x with mipmaps; sample them so small sizes stay clean.
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	if custom_minimum_size == Vector2.ZERO:
		custom_minimum_size = Vector2(48.0, 48.0)
	resized.connect(queue_redraw)
	queue_redraw()


func _draw() -> void:
	var extent := minf(size.x, size.y)
	if extent <= 2.0:
		return
	if _texture != null:
		draw_texture_rect(_texture, Rect2((size - Vector2(extent, extent)) * 0.5, Vector2(extent, extent)), false)
		return
	var c := size * 0.5
	var s := extent
	var col := icon_color
	var acc := accent_color
	var dark := plate_color
	var w := maxf(2.5, s * 0.075)
	match kind:
		"cash":
			# Stacked bills with a bright top note.
			draw_rect(Rect2(c + Vector2(-0.34 * s, -0.20 * s), Vector2(0.68 * s, 0.20 * s)), acc.darkened(0.25), true)
			draw_rect(Rect2(c + Vector2(-0.36 * s, -0.14 * s), Vector2(0.72 * s, 0.22 * s)), acc, true)
			draw_rect(Rect2(c + Vector2(-0.34 * s, -0.06 * s), Vector2(0.68 * s, 0.30 * s)), col, true)
			draw_circle(c + Vector2(0.0, 0.08 * s), 0.10 * s, dark)
			draw_line(c + Vector2(-0.24 * s, -0.02 * s), c + Vector2(0.24 * s, -0.02 * s), dark, w * 0.8, true)
			draw_line(c + Vector2(-0.24 * s, 0.18 * s), c + Vector2(0.24 * s, 0.18 * s), dark, w * 0.8, true)
		"trophy":
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(-0.28 * s, -0.34 * s),
				c + Vector2(0.28 * s, -0.34 * s),
				c + Vector2(0.20 * s, 0.06 * s),
				c + Vector2(0.0, 0.18 * s),
				c + Vector2(-0.20 * s, 0.06 * s),
			]), col)
			draw_rect(Rect2(c + Vector2(-0.05 * s, 0.16 * s), Vector2(0.10 * s, 0.20 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.22 * s, 0.34 * s), Vector2(0.44 * s, 0.08 * s)), acc, true)
			draw_arc(c + Vector2(-0.34 * s, -0.22 * s), 0.16 * s, -PI * 0.5, PI * 0.5, 12, col, w, true)
			draw_arc(c + Vector2(0.34 * s, -0.22 * s), 0.16 * s, PI * 0.5, PI * 1.5, 12, col, w, true)
		"merge":
			draw_circle(c + Vector2(-0.20 * s, 0.04 * s), 0.22 * s, col)
			draw_circle(c + Vector2(0.20 * s, 0.04 * s), 0.22 * s, acc)
			draw_circle(c + Vector2(0.0, -0.26 * s), 0.10 * s, col.lightened(0.25))
			draw_line(c + Vector2(0.0, -0.06 * s), c + Vector2(0.0, 0.20 * s), dark, w, true)
			draw_line(c + Vector2(-0.13 * s, 0.07 * s), c + Vector2(0.13 * s, 0.07 * s), dark, w, true)
		"raid":
			var rocket := PackedVector2Array([
				c + Vector2(0.0, -0.46 * s),
				c + Vector2(0.19 * s, -0.10 * s),
				c + Vector2(0.19 * s, 0.28 * s),
				c + Vector2(-0.19 * s, 0.28 * s),
				c + Vector2(-0.19 * s, -0.10 * s),
			])
			draw_colored_polygon(rocket, col)
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(-0.19 * s, 0.10 * s),
				c + Vector2(-0.38 * s, 0.36 * s),
				c + Vector2(-0.19 * s, 0.30 * s),
			]), acc)
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(0.19 * s, 0.10 * s),
				c + Vector2(0.38 * s, 0.36 * s),
				c + Vector2(0.19 * s, 0.30 * s),
			]), acc)
			draw_circle(c + Vector2(0.0, -0.06 * s), 0.075 * s, dark)
		"spawn_tier":
			draw_circle(c + Vector2(0.0, 0.08 * s), 0.30 * s, col)
			draw_rect(Rect2(c + Vector2(-0.08 * s, -0.34 * s), Vector2(0.16 * s, 0.14 * s)), acc, true)
			draw_line(c + Vector2(0.0, -0.34 * s), c + Vector2(0.14 * s, -0.44 * s), acc, w, true)
			draw_circle(c + Vector2(0.16 * s, -0.46 * s), 0.055 * s, col.lightened(0.3))
			draw_circle(c + Vector2(-0.10 * s, 0.02 * s), 0.06 * s, Color(1, 1, 1, 0.35))
		"grid":
			for row in range(3):
				for column in range(3):
					var p := c + Vector2((float(column) - 1.0) * 0.28 * s, (float(row) - 1.0) * 0.28 * s)
					var fill := acc if (row + column) % 2 == 0 else col
					draw_rect(Rect2(p - Vector2(0.11 * s, 0.11 * s), Vector2(0.22 * s, 0.22 * s)), fill, true)
		"offline":
			draw_arc(c, 0.34 * s, 0.0, TAU, 32, col, w, true)
			draw_line(c, c + Vector2(0.0, -0.20 * s), col, w, true)
			draw_line(c, c + Vector2(0.16 * s, 0.08 * s), acc, w, true)
			draw_circle(c, 0.055 * s, acc)
		"lock":
			draw_arc(c + Vector2(0.0, -0.12 * s), 0.20 * s, PI, TAU, 16, col, w, true)
			draw_rect(Rect2(c + Vector2(-0.28 * s, -0.10 * s), Vector2(0.56 * s, 0.44 * s)), col, true)
			draw_circle(c + Vector2(0.0, 0.06 * s), 0.07 * s, dark)
			draw_rect(Rect2(c + Vector2(-0.025 * s, 0.08 * s), Vector2(0.05 * s, 0.14 * s)), dark, true)
		"sound":
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(-0.34 * s, -0.14 * s),
				c + Vector2(-0.12 * s, -0.14 * s),
				c + Vector2(0.08 * s, -0.34 * s),
				c + Vector2(0.08 * s, 0.34 * s),
				c + Vector2(-0.12 * s, 0.14 * s),
				c + Vector2(-0.34 * s, 0.14 * s),
			]), col)
			draw_arc(c + Vector2(0.06 * s, 0.0), 0.22 * s, -0.8, 0.8, 12, acc, w, true)
			draw_arc(c + Vector2(0.06 * s, 0.0), 0.36 * s, -0.7, 0.7, 12, acc, w, true)
		"music":
			draw_line(c + Vector2(-0.06 * s, -0.28 * s), c + Vector2(-0.06 * s, 0.24 * s), col, w, true)
			draw_line(c + Vector2(-0.06 * s, -0.28 * s), c + Vector2(0.28 * s, -0.36 * s), col, w, true)
			draw_line(c + Vector2(0.28 * s, -0.36 * s), c + Vector2(0.28 * s, 0.16 * s), col, w, true)
			draw_circle(c + Vector2(-0.14 * s, 0.26 * s), 0.10 * s, acc)
			draw_circle(c + Vector2(0.20 * s, 0.18 * s), 0.10 * s, acc)
		"vibration":
			draw_rect(Rect2(c + Vector2(-0.18 * s, -0.36 * s), Vector2(0.36 * s, 0.72 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.13 * s, -0.28 * s), Vector2(0.26 * s, 0.50 * s)), dark, true)
			for i in range(2):
				var off := 0.28 + float(i) * 0.08
				draw_arc(c, off * s, -0.7, 0.7, 10, acc, w * 0.8, true)
				draw_arc(c, off * s, PI - 0.7, PI + 0.7, 10, acc, w * 0.8, true)
		"graphics":
			draw_rect(Rect2(c + Vector2(-0.38 * s, -0.30 * s), Vector2(0.76 * s, 0.48 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.32 * s, -0.24 * s), Vector2(0.64 * s, 0.36 * s)), dark, true)
			draw_rect(Rect2(c + Vector2(-0.08 * s, 0.18 * s), Vector2(0.16 * s, 0.14 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.26 * s, 0.32 * s), Vector2(0.52 * s, 0.06 * s)), acc, true)
			draw_circle(c + Vector2(0.0, -0.06 * s), 0.07 * s, acc)
		"save":
			draw_rect(Rect2(c + Vector2(-0.34 * s, -0.34 * s), Vector2(0.68 * s, 0.68 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.22 * s, -0.34 * s), Vector2(0.34 * s, 0.20 * s)), dark, true)
			draw_rect(Rect2(c + Vector2(-0.24 * s, 0.02 * s), Vector2(0.48 * s, 0.26 * s)), acc, true)
		"reset":
			draw_arc(c, 0.30 * s, -PI * 0.8, PI * 0.9, 24, col, w, true)
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(-0.34 * s, -0.10 * s),
				c + Vector2(-0.18 * s, -0.30 * s),
				c + Vector2(-0.12 * s, -0.04 * s),
			]), acc)
			draw_circle(c, 0.06 * s, acc)
		"back":
			draw_line(c + Vector2(-0.30 * s, 0.0), c + Vector2(0.30 * s, 0.0), col, w, true)
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(-0.34 * s, 0.0),
				c + Vector2(-0.08 * s, -0.24 * s),
				c + Vector2(-0.08 * s, 0.24 * s),
			]), col)
		"star":
			var points := PackedVector2Array()
			for i in range(10):
				var radius := 0.42 * s if i % 2 == 0 else 0.18 * s
				var angle := -PI * 0.5 + float(i) * PI / 5.0
				points.append(c + Vector2(cos(angle), sin(angle)) * radius)
			draw_colored_polygon(points, col)
			draw_circle(c, 0.08 * s, acc)
		"chest":
			draw_rect(Rect2(c + Vector2(-0.36 * s, -0.02 * s), Vector2(0.72 * s, 0.34 * s)), col, true)
			draw_rect(Rect2(c + Vector2(-0.36 * s, -0.26 * s), Vector2(0.72 * s, 0.22 * s)), acc, true)
			draw_rect(Rect2(c + Vector2(-0.08 * s, -0.10 * s), Vector2(0.16 * s, 0.18 * s)), dark, true)
		"lightning":
			draw_colored_polygon(PackedVector2Array([
				c + Vector2(0.04 * s, -0.44 * s),
				c + Vector2(-0.28 * s, 0.04 * s),
				c + Vector2(-0.02 * s, 0.04 * s),
				c + Vector2(-0.10 * s, 0.44 * s),
				c + Vector2(0.30 * s, -0.10 * s),
				c + Vector2(0.04 * s, -0.10 * s),
			]), col)

