class_name UiBackdrop
extends Control

## The blue background of the sub-screens (Figma: backdrop): shield-deep with broad
## diagonal bands of shield at 35%.


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _draw() -> void:
	var w := size.x
	var h := size.y
	draw_rect(Rect2(Vector2.ZERO, size), UiKit.color(&"shield_deep"))
	var band := UiKit.color(&"shield")
	band.a = 0.35
	# Three bands rising to the right, as on the Figma frames.
	for k in 3:
		var y0 := h * (0.12 + 0.36 * float(k))
		draw_colored_polygon(PackedVector2Array([
			Vector2(0.0, y0 + h * 0.10), Vector2(w, y0 - h * 0.14),
			Vector2(w, y0 + h * 0.02), Vector2(0.0, y0 + h * 0.26),
		]), band)
