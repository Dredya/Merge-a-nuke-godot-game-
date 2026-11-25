extends SceneTree

## Dev-only budget report: triangles and draw items (mesh surfaces) of every bomb, counted under
## Bob/Visual (shadow and label not included), against the budgets per kind in
## data/art_layout.json (art_source/blender/README.md, section 8).
## godot --headless --path . --script tools/count_tris.gd

func _init() -> void:
	var budgets: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string("res://data/art_layout.json")) as Dictionary)["budget"]
	var total := 0
	var worst_tier := 0
	var worst_tris := 0
	var model_count := 0
	var over: Array[String] = []
	for tier in range(1, 101):
		var bomb := BombFactory.build(tier, false)
		var is_model := bomb.find_child("Mk_Label", true, false) != null  # every bomb model has one
		var triangles := 0
		var draws := 0
		for node in bomb.get_node("Bob/Visual").find_children("*", "MeshInstance3D", true, false):
			var mesh := (node as MeshInstance3D).mesh
			if mesh != null:
				triangles += int(mesh.get_faces().size() / 3)
				draws += mesh.get_surface_count()
		var kind := "tier_100" if tier == 100 else ("milestone" if tier in [25, 50, 75] else "bomb")
		var budget := int(budgets[kind]["triangles"])
		if triangles > budget:
			over.append("%d (%d > %d)" % [tier, triangles, budget])
		if triangles > worst_tris:
			worst_tris = triangles
			worst_tier = tier
		if is_model:
			model_count += 1
		if is_model or tier <= 15 or tier in [16, 25, 50, 75, 99, 100]:
			print("Tier %3d: %4d triangles, %2d draw items, %s, budget %d (%s)" % [
				tier, triangles, draws, "model" if is_model else "code ", budget, kind])
		total += triangles
		bomb.free()
	print("Models: %d of 100 tiers" % model_count)
	print("Over budget: ", "none" if over.is_empty() else ", ".join(over))
	print("TOTAL for 100 tiers: ", total)
	print("Worst tier: %d at %d triangles" % [worst_tier, worst_tris])
	quit(0)
