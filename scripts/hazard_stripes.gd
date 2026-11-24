extends Control

## Hazard-stripe caps (ink diagonals on the gold plate) at both ends of a title
## ribbon, inside its ink outline, as in the Figma "TitleRibbon".

const CAP := 72.0
const INSET := 6.0
const STRIPE := 21.0
## Horizontal lean of a stripe over the full ribbon height (steeper than 45 degrees).
const LEAN := 42.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _draw() -> void:
	var ink := get_theme_color(&"ink", &"Tokens")
	var top := INSET
	var bottom := size.y - INSET
	var slant := bottom - top
	for left: float in [INSET, size.x - CAP]:
		var right := left + CAP - INSET
		var cap := PackedVector2Array([Vector2(left, top), Vector2(right, top), Vector2(right, bottom), Vector2(left, bottom)])
		var x := left - LEAN
		while x < right + LEAN:
			# "/" stripes, clipped to the cap.
			var stripe := PackedVector2Array([
				Vector2(x + LEAN, top), Vector2(x + LEAN + STRIPE, top),
				Vector2(x + STRIPE, bottom), Vector2(x, bottom),
			])
			for piece in Geometry2D.intersect_polygons(stripe, cap):
				draw_colored_polygon(piece, ink)
			x += STRIPE * 2.0
	# Ink dividers between the caps and the title plate.
	draw_rect(Rect2(CAP, top, INSET, slant), ink)
	draw_rect(Rect2(size.x - CAP - INSET, top, INSET, slant), ink)
