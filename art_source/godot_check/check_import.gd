extends SceneTree

## Headless check: loads every model named in manifest.json after Godot has imported it
## and compares what arrived with what the Blender build recorded.
## godot --headless --path . --script check_import.gd

const TOL := 0.002


func _initialize() -> void:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/models/manifest.json"))
	var problems: Array[String] = []
	var report := {}
	var notes := {}
	var models: Dictionary = manifest["models"]
	for key: String in models.keys():
		var entry: Dictionary = models[key]
		var packed := load("res://assets/models/" + String(entry["file"])) as PackedScene
		if packed == null:
			problems.append(key + ": did not load")
			continue
		var root := packed.instantiate() as Node3D
		var seen := {}
		var tris_total := 0
		var lo := Vector3(INF, INF, INF)
		var hi := Vector3(-INF, -INF, -INF)
		var info := {"root": "%s (%s)" % [root.name, root.get_class()], "children": []}
		for child in root.get_children():
			var node := child as Node3D
			var line := {"name": String(node.name), "type": node.get_class(), "pos": node.position}
			seen[String(node.name)] = true
			if node.get_child_count() > 0:
				problems.append("%s: %s has children" % [key, node.name])
			if not node.transform.basis.is_equal_approx(Basis.IDENTITY):
				problems.append("%s: %s has a rotation or scale" % [key, node.name])
			if node is MeshInstance3D:
				var mesh := (node as MeshInstance3D).mesh as ArrayMesh
				var surfaces: Array = []
				var node_tris := 0
				for s in mesh.get_surface_count():
					var arrays := mesh.surface_get_arrays(s)
					var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
					var idx = arrays[Mesh.ARRAY_INDEX]
					var count: int = (idx.size() if idx != null and idx.size() > 0 else verts.size()) / 3
					node_tris += count
					var fmt := mesh.surface_get_format(s)
					var mat := mesh.surface_get_material(s)
					var mat_name := "" if mat == null else mat.resource_name
					var colors = arrays[Mesh.ARRAY_COLOR]
					var surf := {
						"material": mat_name,
						"triangles": count,
						"vertices": verts.size(),
						"has_color": colors != null and colors.size() == verts.size(),
						"has_uv": (fmt & Mesh.ARRAY_FORMAT_TEX_UV) != 0,
						"has_tangent": arrays[Mesh.ARRAY_TANGENT] != null and arrays[Mesh.ARRAY_TANGENT].size() > 0,
						"tangent_flag": (fmt & Mesh.ARRAY_FORMAT_TANGENT) != 0,
						"lods": mesh.surface_get_lods(s).size() if mesh.has_method("surface_get_lods") else -1,
					}
					if mat is BaseMaterial3D:
						var bm := mat as BaseMaterial3D
						surf["imported_material"] = {
							"vertex_color_use_as_albedo": bm.vertex_color_use_as_albedo,
							"vertex_color_is_srgb": bm.vertex_color_is_srgb,
							"shading_mode": bm.shading_mode,
							"transparency": bm.transparency,
							"albedo": bm.albedo_color,
							"roughness": bm.roughness,
							"metallic": bm.metallic,
						}
					if not surf["has_color"]:
						problems.append("%s: %s surface %d has no vertex colours" % [key, node.name, s])
					if surf["has_uv"]:
						problems.append("%s: %s surface %d carries UVs" % [key, node.name, s])
					if surf["has_tangent"]:
						notes["surfaces with a tangent array"] = int(notes.get("surfaces with a tangent array", 0)) + 1
					if mat is BaseMaterial3D and not (mat as BaseMaterial3D).vertex_color_use_as_albedo:
						notes["imported materials without vertex_color_use_as_albedo"] = int(notes.get("imported materials without vertex_color_use_as_albedo", 0)) + 1
					if int(surf["lods"]) > 0:
						problems.append("%s: %s surface %d has %d LODs" % [key, node.name, s, surf["lods"]])
					surfaces.append(surf)
					for v in verts:
						var w: Vector3 = node.transform * v
						lo = lo.min(w)
						hi = hi.max(w)
				line["mesh"] = mesh.resource_name
				line["surfaces"] = surfaces
				tris_total += node_tris
				var want: Dictionary = entry["nodes"].get(String(node.name), {})
				if want.is_empty():
					problems.append("%s: mesh node %s is not in the manifest" % [key, node.name])
				else:
					if int(want["triangles"]) != node_tris:
						problems.append("%s: %s has %d triangles, manifest %d" % [key, node.name, node_tris, want["triangles"]])
					var names: Array = []
					for surf in surfaces:
						names.append(surf["material"])
					if names != want["surfaces"]:
						problems.append("%s: %s materials %s, manifest %s" % [key, node.name, names, want["surfaces"]])
			else:
				if node.get_class() != "Node3D":
					problems.append("%s: marker %s is a %s" % [key, node.name, node.get_class()])
				var m: Dictionary = entry["markers"]
				if not m.has(String(node.name)):
					problems.append("%s: node %s is not in the manifest" % [key, node.name])
				else:
					var p: Array = m[String(node.name)]
					if node.position.distance_to(Vector3(p[0], p[1], p[2])) > TOL:
						problems.append("%s: marker %s at %s, manifest %s" % [key, node.name, node.position, p])
			info["children"].append(line)
		for want_name: String in entry["nodes"].keys() + entry["markers"].keys():
			if not seen.has(want_name):
				problems.append("%s: node %s is missing" % [key, want_name])
		for part: Dictionary in entry["moving_parts"]:
			var pivot: Array = part["pivot"]
			var moving := root.get_node_or_null(String(part["node"])) as Node3D
			if moving == null or moving.position.distance_to(Vector3(pivot[0], pivot[1], pivot[2])) > TOL:
				problems.append("%s: moving part %s pivot differs" % [key, part["node"]])
		if tris_total != int(entry["triangles"]):
			problems.append("%s: %d triangles, manifest %d" % [key, tris_total, entry["triangles"]])
		var bmin: Array = entry["bounds_min"]
		var bmax: Array = entry["bounds_max"]
		if lo.distance_to(Vector3(bmin[0], bmin[1], bmin[2])) > TOL or hi.distance_to(Vector3(bmax[0], bmax[1], bmax[2])) > TOL:
			problems.append("%s: bounds %s .. %s, manifest %s .. %s" % [key, lo, hi, bmin, bmax])
		if String(root.name) != key.get_file():
			problems.append("%s: scene root is called %s" % [key, root.name])
		info["triangles"] = tris_total
		info["bounds"] = [lo, hi]
		report[key] = info
		root.free()
	# The swatch (optional, made by make_swatch.py): decode the vertex colours Godot kept
	# and compare them with the hex values.
	var swatch_lines: Array = []
	if ResourceLoader.exists("res://dev/swatch.glb"):
		var swatch := (load("res://dev/swatch.glb") as PackedScene).instantiate()
		var smesh := (swatch.get_child(0) as MeshInstance3D).mesh as ArrayMesh
		var wanted := ["#E5392B", "#FFC83D", "#151A30", "#F2F6FF", "#4FE0FF", "#808080"]
		for s in smesh.get_surface_count():
			var arrays := smesh.surface_get_arrays(s)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			for i in wanted.size():
				for v in verts.size():
					if absf(verts[v].x - float(i) * 1.2) < 0.6:
						var stored := colors[v].to_html(false)
						swatch_lines.append("%s %s stored as %s" % [smesh.surface_get_material(s).resource_name, wanted[i], stored])
						if stored.to_lower() != String(wanted[i]).substr(1).to_lower():
							problems.append("swatch colour %s arrived as %s" % [wanted[i], stored])
						break
		swatch.free()
	var out := FileAccess.open("res://report_import.json", FileAccess.WRITE)
	out.store_string(JSON.stringify({"problems": problems, "notes": notes, "swatch": swatch_lines, "models": report}, "  "))
	print("CHECK notes: ", notes)
	out.close()
	print("CHECK models: ", models.size(), "  problems: ", problems.size())
	for p in problems:
		print("CHECK PROBLEM ", p)
	for l in swatch_lines:
		print("CHECK SWATCH ", l)
	quit(0 if problems.is_empty() else 1)
