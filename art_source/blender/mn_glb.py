"""Reads an exported .glb back and checks it against the naming and budget rules.

Plain Python (struct + json), no Blender needed, so the same checks can run anywhere:
    python art_source/blender/mn_glb.py assets/models/bombs/bomb_004.glb
"""
import json
import math
import re
import struct
import sys

ALLOWED_PREFIXES = ("Spin_", "Pulse_", "Hue_", "Vortex_", "Mk_")
ALLOWED_MATERIALS = ("MN_Paint", "MN_Metal", "MN_Glow", "MN_Glass", "MN_Shadow")
NAME_RULE = re.compile(r"^[A-Z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$")
_COMPONENTS = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
               5125: ("I", 4), 5126: ("f", 4)}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    """Returns (json dict, binary chunk)."""
    with open(path, "rb") as handle:
        data = handle.read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("%s is not a glTF 2 binary" % path)
    offset = 12
    doc, blob = None, b""
    while offset < length:
        size, kind = struct.unpack_from("<I4s", data, offset)
        chunk = data[offset + 8: offset + 8 + size]
        if kind == b"JSON":
            doc = json.loads(chunk.decode("utf-8"))
        elif kind == b"BIN\x00":
            blob = chunk
        offset += 8 + size
    return doc, blob


def accessor_values(doc, blob, index):
    """All elements of one accessor as tuples (normalised integers become floats)."""
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    fmt, size = _COMPONENTS[acc["componentType"]]
    width = _WIDTH[acc["type"]]
    stride = view.get("byteStride", size * width)
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    scale = 1.0
    if acc.get("normalized"):
        scale = 1.0 / float({1: 255, 2: 65535, 4: 4294967295}[size])
    out = []
    for i in range(acc["count"]):
        row = struct.unpack_from("<%d%s" % (width, fmt), blob, start + i * stride)
        out.append(tuple(v * scale for v in row) if scale != 1.0 else row)
    return out


def _quat_rotate(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    # v + 2w(q x v) + 2 q x (q x v)
    cx, cy, cz = y * vz - z * vy, z * vx - x * vz, x * vy - y * vx
    dx, dy, dz = y * cz - z * cy, z * cx - x * cz, x * cy - y * cx
    return (vx + 2 * (w * cx + dx), vy + 2 * (w * cy + dy), vz + 2 * (w * cz + dz))


def inspect(path):
    """Facts about one file, in Godot axes (Y up): nodes, triangles, bounds, materials."""
    doc, blob = read_glb(path)
    nodes = doc.get("nodes", [])
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    info = {"nodes": [], "triangles": 0, "surfaces": 0, "materials": [], "problems": [],
            "color_format": None, "scene_name": doc["scenes"][doc.get("scene", 0)].get("name", "")}
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    radius = 0.0
    child_ids = {c for n in nodes for c in n.get("children", [])}
    for index, node in enumerate(nodes):
        name = node.get("name", "")
        entry = {"name": name, "root": index in roots and index not in child_ids,
                 "translation": [round(v, 5) for v in node.get("translation", (0, 0, 0))],
                 "has_mesh": "mesh" in node, "triangles": 0, "surfaces": 0, "materials": []}
        if "rotation" in node and max(abs(v) for v in node["rotation"][:3]) > 1e-5:
            entry["rotation"] = node["rotation"]
        if "scale" in node and max(abs(v - 1.0) for v in node["scale"]) > 1e-5:
            entry["scale"] = node["scale"]
        if "mesh" in node:
            mesh = doc["meshes"][node["mesh"]]
            entry["mesh_name"] = mesh.get("name", "")
            t = node.get("translation", (0.0, 0.0, 0.0))
            q = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
            s = node.get("scale", (1.0, 1.0, 1.0))
            for prim in mesh["primitives"]:
                attrs = prim["attributes"]
                count = doc["accessors"][prim["indices"]]["count"] if "indices" in prim \
                    else doc["accessors"][attrs["POSITION"]]["count"]
                entry["triangles"] += count // 3
                entry["surfaces"] += 1
                mat = doc["materials"][prim["material"]]["name"] if "material" in prim else ""
                entry["materials"].append(mat)
                if mat not in info["materials"]:
                    info["materials"].append(mat)
                if "COLOR_0" not in attrs:
                    info["problems"].append("%s: a surface has no vertex colours" % name)
                else:
                    acc = doc["accessors"][attrs["COLOR_0"]]
                    info["color_format"] = "%s/%d%s" % (acc["type"], acc["componentType"],
                                                        "n" if acc.get("normalized") else "")
                if mat and doc["materials"][prim["material"]].get("doubleSided"):
                    info["problems"].append("%s: material %s is double sided" % (name, mat))
                if "TEXCOORD_0" in attrs:
                    info["problems"].append("%s: has texture coordinates" % name)
                for p in accessor_values(doc, blob, attrs["POSITION"]):
                    w = _quat_rotate(q, (p[0] * s[0], p[1] * s[1], p[2] * s[2]))
                    w = (w[0] + t[0], w[1] + t[1], w[2] + t[2])
                    for axis in range(3):
                        lo[axis] = min(lo[axis], w[axis])
                        hi[axis] = max(hi[axis], w[axis])
                    radius = max(radius, math.hypot(w[0], w[2]))
            info["triangles"] += entry["triangles"]
            info["surfaces"] += entry["surfaces"]
        info["nodes"].append(entry)
    info["bounds_min"] = [round(v, 4) for v in lo]
    info["bounds_max"] = [round(v, 4) for v in hi]
    info["size"] = [round(hi[i] - lo[i], 4) for i in range(3)]
    info["radius"] = round(radius, 4)
    info["has_cameras_or_lights"] = bool(doc.get("cameras")) or \
        "KHR_lights_punctual" in doc.get("extensionsUsed", [])
    info["has_animations"] = bool(doc.get("animations"))
    info["has_images"] = bool(doc.get("images")) or bool(doc.get("textures"))
    return info


def check(info, expected_nodes):
    """Problems with names and contents. An empty list means the file is clean."""
    problems = list(info["problems"])
    names = [n["name"] for n in info["nodes"]]
    for name in names:
        if names.count(name) > 1:
            problems.append("duplicate node name %r" % name)
        if re.search(r"\.\d{3}$", name):
            problems.append("Blender numbered name %r" % name)
        if not NAME_RULE.match(name):
            problems.append("name %r is not PascalCase_With_Underscores" % name)
        if name != "Body" and not name.startswith(ALLOWED_PREFIXES):
            problems.append("stray node %r (not Body, Spin_, Pulse_, Hue_, Vortex_ or Mk_)" % name)
    if sorted(names) != sorted(expected_nodes):
        problems.append("nodes %s differ from the built objects %s"
                        % (sorted(names), sorted(expected_nodes)))
    for node in info["nodes"]:
        if not node["root"]:
            problems.append("node %r is not at the top level" % node["name"])
        if "rotation" in node or "scale" in node:
            problems.append("node %r carries a rotation or scale" % node["name"])
        if node["name"].startswith("Mk_") and node["has_mesh"]:
            problems.append("marker %r has a mesh" % node["name"])
    for mat in info["materials"]:
        if mat not in ALLOWED_MATERIALS:
            problems.append("material %r is not one of %s" % (mat, ", ".join(ALLOWED_MATERIALS)))
    if info["has_cameras_or_lights"]:
        problems.append("the file contains a camera or a light")
    if info["has_animations"]:
        problems.append("the file contains animations")
    if info["has_images"]:
        problems.append("the file contains images or textures")
    return sorted(set(problems))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        facts = inspect(arg)
        print(arg)
        print(json.dumps(facts, indent=1))
