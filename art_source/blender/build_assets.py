"""Builds the Merge-a-Nuke 3D models and exports each one as a .glb for Godot.

Run with Blender in the background, from the project folder:

    blender --background --factory-startup --python art_source/blender/build_assets.py -- [options]

Options (after the "--"):
    --only=bomb_004,flame   export only these models (file names without folder); the
                            other .glb files and their manifest entries are left alone
    --no-export             build and check in memory only, write no .glb and no manifest
    --preview               render the preview sheets into art_source/previews
    --no-save               do not write merge_a_nuke_assets.blend
    --list                  print the model names and stop

What it does, in order: builds every model at the origin with the names the game expects,
exports it, reads the .glb back and stops on a stray or duplicate node name or a broken
budget, writes assets/models/manifest.json, lays everything out in one scene, saves the
.blend, and (with --preview) renders the sheets.

Files: mn_core.py (mesh builder, materials, export), mn_glb.py (reads a .glb back),
mn_preview.py and mn_sheets.py (renders and sheets), bombs_era1.py, bombs_capstones.py,
fx.py, env_base.py, env_raid.py (the models).
"""
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402

import bombs_capstones  # noqa: E402
import bombs_era1  # noqa: E402
import env_base  # noqa: E402
import env_raid  # noqa: E402
import fx  # noqa: E402
import mn_core as core  # noqa: E402
import mn_glb  # noqa: E402
import mn_preview as preview  # noqa: E402
import mn_sheets  # noqa: E402

MANIFEST_PATH = os.path.join(core.MODELS_DIR, "manifest.json")


def _family(tier):
    return lambda scene: bombs_era1.build_two_stage(scene, tier)


# (file name, builder). The folder comes from the Model the builder returns.
BUILDERS = [
    ("bomb_001", bombs_era1.build_bomb_001),
    ("bomb_004", bombs_era1.build_bomb_004),
    ("bomb_006", bombs_era1.build_bomb_006),
    ("bomb_020", _family(20)),
    ("bomb_021", _family(21)),
    ("bomb_022", _family(22)),
    ("bomb_023", _family(23)),
    ("bomb_024", _family(24)),
    ("bomb_025", bombs_capstones.build_bomb_025),
    ("flame", fx.build_flame),
    ("smoke", fx.build_smoke),
    ("mushroom", fx.build_mushroom),
    ("blob_shadow", fx.build_blob_shadow),
    ("deck_2x3", lambda scene: env_base.build_deck(scene, 2, 3)),
    ("target_village", env_raid.build_target_village),
]


def parse_args():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"only": None, "export": True, "preview": False, "save": True, "list": False}
    for arg in args:
        if arg.startswith("--only="):
            opts["only"] = set(arg[7:].split(","))
        elif arg == "--no-export":
            opts["export"] = False
        elif arg == "--preview":
            opts["preview"] = True
        elif arg == "--no-save":
            opts["save"] = False
        elif arg == "--list":
            opts["list"] = True
        else:
            raise SystemExit("unknown option %r" % arg)
    return opts


def budget_problems(model, info, layout):
    """Checks one exported model against the limits in data/art_layout.json."""
    problems = []
    budget = layout["budget"]
    limits = layout["bomb"]
    tris, items = info["triangles"], info["surfaces"]
    body = [n for n in info["nodes"] if n["name"] == "Body"]
    moving = len(model.moving)
    if len(body) != 1:
        problems.append("needs exactly one Body, found %d" % len(body))
    if model.kind in ("bomb", "milestone", "tier_100"):
        rule = budget[model.kind]
        height_limit = {"bomb": limits["max_height"], "milestone": limits["max_height_milestone"],
                        "tier_100": limits["max_height_tier_100"]}[model.kind]
        if tris > rule["triangles"]:
            problems.append("%d triangles, limit %d" % (tris, rule["triangles"]))
        if body and body[0]["surfaces"] > rule["body_surfaces"]:
            problems.append("Body has %d surfaces, limit %d" % (body[0]["surfaces"],
                                                               rule["body_surfaces"]))
        if moving > rule["moving_parts"]:
            problems.append("%d moving parts, limit %d" % (moving, rule["moving_parts"]))
        if "draw_items" in rule and items > rule["draw_items"]:
            problems.append("%d draw items, limit %d" % (items, rule["draw_items"]))
        if info["radius"] > limits["max_radius"] + 1e-3:
            problems.append("radius %.3f, limit %.2f" % (info["radius"], limits["max_radius"]))
        if info["bounds_max"][1] > height_limit + 1e-3:
            problems.append("height %.3f, limit %.2f" % (info["bounds_max"][1], height_limit))
        if abs(info["bounds_min"][1]) > 0.02:
            problems.append("does not stand on y = 0 (lowest point %.3f)" % info["bounds_min"][1])
    elif model.kind in ("deck", "raid_target"):
        rule = budget[model.kind]
        if tris > rule["triangles"]:
            problems.append("%d triangles, limit %d" % (tris, rule["triangles"]))
        if items > rule["draw_items"]:
            problems.append("%d draw items, limit %d" % (items, rule["draw_items"]))
    elif model.kind == "fx":
        if tris > model.meta["budget"]:
            problems.append("%d triangles, limit %d" % (tris, model.meta["budget"]))
        if items != 1:
            problems.append("%d draw items, an effect mesh has 1" % items)
    return problems


def manifest_entry(model, info):
    """What the game needs to know about one model. All positions are in Godot axes."""
    nodes = {n["name"]: n for n in info["nodes"]}
    entry = {"file": model.path + ".glb", "kind": model.kind}
    for key in ("tier", "name", "family", "step", "milestone"):
        if key in model.meta:
            entry[key] = model.meta[key]
    entry["triangles"] = info["triangles"]
    entry["draw_items"] = info["surfaces"]
    entry["size"] = info["size"]
    entry["bounds_min"] = info["bounds_min"]
    entry["bounds_max"] = info["bounds_max"]
    entry["radius"] = info["radius"]
    if model.kind in ("bomb", "milestone", "tier_100"):
        entry["height"] = info["bounds_max"][1]
        entry["label_height"] = nodes["Mk_Label"]["translation"][1]
        entry["shadow_radius"] = model.meta["shadow_radius"]
        entry["hover"] = model.meta["hover"]
    for key in ("cols", "rows", "slot_spacing", "pad_top_y", "slab", "length", "target_index",
                "footprint", "ground_y"):
        if key in model.meta:
            entry[key] = model.meta[key]
    entry["nodes"] = {n["name"]: {"triangles": n["triangles"], "surfaces": n["materials"]}
                      for n in info["nodes"] if n["has_mesh"]}
    entry["markers"] = {n["name"]: n["translation"] for n in info["nodes"]
                        if n["name"].startswith("Mk_")}
    moving = []
    for part in model.moving:
        item = dict(part)
        item["pivot"] = nodes[part["node"]]["translation"]
        moving.append(item)
    entry["moving_parts"] = moving
    return entry


def write_manifest(entries, replace_all):
    data = {"models": {}}
    if not replace_all and os.path.exists(MANIFEST_PATH):
        data = core.load_json(MANIFEST_PATH)
    data["about"] = ("Generated by art_source/blender/build_assets.py. Do not edit by hand. "
                     "Units are Godot units, Y up; positions are relative to the model origin.")
    data["version"] = 1
    data["materials"] = list(core.MATERIAL_NAMES)
    data["color_attribute"] = ("COLOR_0 holds sRGB-encoded colours (not linear as glTF says): "
                               "every game material must set vertex_color_use_as_albedo and "
                               "vertex_color_is_srgb. MN_Shadow also uses the alpha.")
    data["moving_part_rules"] = {
        "Spin_": "rotate about 'axis' (model space, Godot axes) at 'speed' radians per second",
        "Pulse_": "scale pulses by 7 percent about the node's own origin",
        "Hue_": "gets its own glow material and shifts hue",
    }
    data["models"].update(entries)
    data["models"] = dict(sorted(data["models"].items()))
    with open(MANIFEST_PATH, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")


def main():
    opts = parse_args()
    names = [name for name, _ in BUILDERS]
    if opts["list"]:
        print("MN_BUILD models:", ", ".join(names))
        return
    if opts["only"]:
        unknown = opts["only"] - set(names)
        if unknown:
            raise SystemExit("MN_BUILD unknown model(s): %s" % ", ".join(sorted(unknown)))
    layout = core.load_json(core.LAYOUT_JSON)
    scene = core.fresh_scene()
    preview.setup_scene(scene)
    models, facts, entries, failed = {}, {}, {}, []
    for name, builder in BUILDERS:
        model = builder(scene)
        if model.key != name:
            raise SystemExit("MN_BUILD builder for %s returned %s" % (name, model.key))
        if opts["export"] and (opts["only"] is None or name in opts["only"]):
            path = os.path.join(core.MODELS_DIR, model.path.replace("/", os.sep) + ".glb")
            core.export_glb(scene, model, path)
            info = mn_glb.inspect(path)
            problems = mn_glb.check(info, model.expected_nodes()) + budget_problems(model, info, layout)
            if info["scene_name"] != name:
                problems.append("glTF scene is called %r, not %r" % (info["scene_name"], name))
            print("MN_BUILD %-16s %5d tris %d items  size %s  radius %.3f"
                  % (name, info["triangles"], info["surfaces"], info["size"], info["radius"]))
            if problems:
                failed.append("%s:\n    %s" % (name, "\n    ".join(problems)))
            facts[name] = info
            entries[model.path] = manifest_entry(model, info)
        model.rename_for_blend()
        models[name] = model
    if failed:
        raise SystemExit("MN_BUILD FAILED, nothing else was written:\n  " + "\n  ".join(failed))
    if entries:
        write_manifest(entries, replace_all=opts["only"] is None)
        print("MN_BUILD manifest:", MANIFEST_PATH)
    mn_sheets.lay_out(scene, models)
    if opts["save"]:
        bpy.ops.wm.save_as_mainfile("EXEC_DEFAULT", filepath=core.BLEND_PATH)
        print("MN_BUILD saved:", core.BLEND_PATH)
    if opts["preview"]:
        os.makedirs(core.PREVIEW_DIR, exist_ok=True)
        manifest = core.load_json(MANIFEST_PATH)["models"] if os.path.exists(MANIFEST_PATH) else {}
        for path in mn_sheets.render_sheets(scene, models, manifest):
            print("MN_BUILD preview:", path)
    print("MN_BUILD done:", len(models), "models built,", len(entries), "exported")


if __name__ == "__main__":
    main()
