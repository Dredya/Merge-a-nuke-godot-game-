"""Builds the Merge-a-Nuke 3D models and exports each one as a .glb for Godot.

Run with Blender in the background, from the project folder:

    blender --background --factory-startup --python art_source/blender/build_assets.py -- [options]

THE FULL BUILD (no --module, no --only): every model of every module, all checks, the
merged manifest, merge_a_nuke_assets.blend and, with --preview, the full sheets.

    ... build_assets.py -- --preview

A PARTIAL BUILD is what an artist runs. It builds and exports only the chosen models and
is safe to run next to other partial builds: it never writes the shared .blend or the
shared sheets, and the manifest cannot lose entries (see mn_manifest.py).

    ... build_assets.py -- --module=bombs_era2 --preview      all models of one module
    ... build_assets.py -- --only=bomb_030,bomb_031 --preview  some models by name

Options (after the "--"):
    --module=a,b      all models of these modules (file names without .py)
    --only=x,y        these models (file names without folder and extension)
    --preview         render sheets. Full build: slice_*.png and full_*.png. Partial build:
                      <stream>_sheet.png and <stream>_40px.png in art_source/previews
    --stream=name     name for the partial sheets (default: the module name)
    --blend           partial build: also save a private .blend in the temp folder
    --no-export       build and render only; write no model files, parts or manifest
    --no-save         full build: do not write merge_a_nuke_assets.blend
    --prune           full build: delete .glb files and manifest parts no builder makes
    --list            print modules and models and stop

Modules are found, not listed: every bombs_*.py, env_*.py and fx*.py in this folder that
has a MODELS table ({"file_name": builder}). Adding a model never means editing this file.

In order, for each chosen model: build it at the origin with the names the game expects,
export it to a temp file, read the .glb back, stop on a stray or duplicate node name or a
broken budget, and only then move it into assets/models and write its manifest part.
"""
import glob
import importlib
import os
import shutil
import sys
import traceback

sys.dont_write_bytecode = True  # no __pycache__ next to the scripts
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402

import mn_core as core  # noqa: E402
import mn_glb  # noqa: E402
import mn_manifest  # noqa: E402
import mn_preview as preview  # noqa: E402
import mn_sheets  # noqa: E402

MODULE_PATTERNS = ("bombs_*.py", "env_*.py", "fx*.py")
BOMB_KINDS = ("bomb", "milestone", "tier_100")
KINDS = BOMB_KINDS + ("fx", "deck", "prop", "launcher", "raid_target", "raid_prop")


def log(*parts):
    print("MN_BUILD", *parts)
    sys.stdout.flush()


def parse_args():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"only": None, "module": None, "export": True, "preview": False, "save": True,
            "list": False, "stream": None, "blend": False, "prune": False}
    for arg in args:
        if arg.startswith("--only="):
            opts["only"] = [n for n in arg[7:].split(",") if n]
        elif arg.startswith("--module="):
            opts["module"] = [n[:-3] if n.endswith(".py") else n for n in arg[9:].split(",") if n]
        elif arg.startswith("--stream="):
            opts["stream"] = arg[9:]
        elif arg == "--no-export":
            opts["export"] = False
        elif arg == "--preview":
            opts["preview"] = True
        elif arg == "--no-save":
            opts["save"] = False
        elif arg == "--blend":
            opts["blend"] = True
        elif arg == "--prune":
            opts["prune"] = True
        elif arg == "--list":
            opts["list"] = True
        else:
            raise SystemExit("MN_BUILD unknown option %r" % arg)
    return opts


def discover():
    """Imports every builder module. Returns ({module: {model: builder}}, {module: error})."""
    tables, errors = {}, {}
    names = set()
    for pattern in MODULE_PATTERNS:
        names.update(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, pattern)))
    for name in sorted(names):
        try:
            module = importlib.import_module(name)
        except Exception:
            # The last lines hold the file, the line and the error; the rest is importlib.
            errors[name] = "".join(traceback.format_exc().splitlines(True)[-6:])
            continue
        table = getattr(module, "MODELS", None)
        if not isinstance(table, dict) or not table:
            errors[name] = "no MODELS table: add MODELS = {\"file_name\": builder, ...}"
            continue
        tables[name] = table
    return tables, errors


def owners(tables):
    """{model: module}. Stops when two modules claim the same model name."""
    owner, clashes = {}, []
    for module, table in tables.items():
        for model in table:
            if model in owner:
                clashes.append("%s is in both %s and %s" % (model, owner[model], module))
            owner[model] = module
    if clashes:
        raise SystemExit("MN_BUILD FAILED, model names must be unique:\n  " + "\n  ".join(clashes))
    return owner


def expected_kind(name):
    """bomb_NNN names carry their tier, and the tier decides the kind."""
    if name.startswith("bomb_") and name[5:].isdigit():
        tier = int(name[5:])
        return tier, "tier_100" if tier == 100 else "milestone" if tier in (25, 50, 75) else "bomb"
    return None, None


def budget_problems(model, info, layout):
    """Checks one exported model against the limits in data/art_layout.json."""
    problems = []
    budget = layout["budget"]
    limits = layout["bomb"]
    tris, items = info["triangles"], info["surfaces"]
    body = [n for n in info["nodes"] if n["name"] == "Body"]
    moving = len(model.moving)
    if model.kind not in KINDS:
        return ["kind %r is not one of %s" % (model.kind, ", ".join(KINDS))]
    if len(body) != 1:
        problems.append("needs exactly one Body, found %d" % len(body))
    folder = layout["folders"][model.kind]
    if model.path != "%s/%s" % (folder, model.key):
        problems.append("a %s belongs in %s/, not %s" % (model.kind, folder, model.path))
    tier, kind = expected_kind(model.key)
    if kind is not None:
        if model.kind != kind:
            problems.append("tier %d must be of kind %r, not %r" % (tier, kind, model.kind))
        if model.meta.get("tier") != tier:
            problems.append("meta tier %r does not match the file name" % model.meta.get("tier"))
    elif model.kind in BOMB_KINDS:
        problems.append("a bomb must be called bomb_NNN")
    if model.kind in BOMB_KINDS:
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
        lowest = info["bounds_min"][1]
        if model.meta.get("hover", 0.0) == 0.0 and abs(lowest) > 0.02:
            problems.append("does not stand on y = 0 (lowest point %.3f) and has no hover" % lowest)
        if lowest < -0.02 or lowest > 0.3:
            problems.append("lowest point %.3f: a bomb starts between y = 0 and 0.3" % lowest)
        names = [n["name"] for n in info["nodes"]]
        for marker in ("Mk_Label", "Mk_Nozzle", "Mk_Fx"):
            if marker not in names:
                problems.append("bomb without %s (use bomb_markers)" % marker)
        for key in ("shadow_radius", "hover", "name"):
            if key not in model.meta:
                problems.append("meta has no %r" % key)
    elif model.kind == "fx":
        limit = budget["fx"].get(model.key, model.meta.get("budget"))
        if limit is None:
            problems.append("an effect mesh needs meta budget=<triangles> (at most %d)" % budget["fx_max"])
        elif limit > budget["fx_max"] and model.key not in budget["fx"]:
            problems.append("budget %d is above the limit for effect meshes, %d" % (limit, budget["fx_max"]))
        elif tris > limit:
            problems.append("%d triangles, limit %d" % (tris, limit))
        if items != 1:
            problems.append("%d draw items, an effect mesh has 1" % items)
    else:
        rule = budget[model.kind]
        if tris > rule["triangles"]:
            problems.append("%d triangles, limit %d" % (tris, rule["triangles"]))
        if items > rule["draw_items"]:
            problems.append("%d draw items, limit %d" % (items, rule["draw_items"]))
    return problems


def manifest_entry(model, info, module):
    """What the game needs to know about one model. All positions are in Godot axes."""
    nodes = {n["name"]: n for n in info["nodes"]}
    entry = {"file": model.path + ".glb", "kind": model.kind, "module": module}
    for key in ("tier", "name", "family", "step", "milestone"):
        if key in model.meta:
            entry[key] = model.meta[key]
    entry["triangles"] = info["triangles"]
    entry["draw_items"] = info["surfaces"]
    entry["size"] = info["size"]
    entry["bounds_min"] = info["bounds_min"]
    entry["bounds_max"] = info["bounds_max"]
    entry["radius"] = info["radius"]
    if model.kind in BOMB_KINDS:
        entry["height"] = info["bounds_max"][1]
        entry["label_height"] = nodes["Mk_Label"]["translation"][1] if "Mk_Label" in nodes else None
        entry["shadow_radius"] = model.meta.get("shadow_radius")
        entry["hover"] = model.meta.get("hover")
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
        if part["node"] in nodes:
            item["pivot"] = nodes[part["node"]]["translation"]
        moving.append(item)
    entry["moving_parts"] = moving
    return entry


def install(tmp_path, final_path):
    """Moves a checked .glb into assets/models. An unchanged file is left untouched, so a
    rebuild does not make Godot import everything again."""
    with open(tmp_path, "rb") as handle:
        new = handle.read()
    try:
        with open(final_path, "rb") as handle:
            same = handle.read() == new
    except OSError:
        same = False
    if same:
        os.remove(tmp_path)
        return False
    os.makedirs(os.path.dirname(final_path), exist_ok=True)
    staged = "%s.%d.tmp" % (final_path, os.getpid())
    shutil.move(tmp_path, staged)
    mn_manifest.replace_file(staged, final_path)
    return True


def whole_set_problems(entries, layout):
    """Checks that need all models at once (full build only)."""
    problems, notes = [], []
    tiers = {}
    for key, entry in entries.items():
        if "tier" in entry:
            tiers.setdefault(entry["tier"], []).append(key)
    for tier, keys in sorted(tiers.items()):
        if len(keys) > 1:
            problems.append("tier %d is built twice: %s" % (tier, ", ".join(keys)))
    absent = [t for t in range(1, 101) if t not in tiers]
    if absent:
        notes.append("%d of 100 tiers are built; still missing: %s" % (len(tiers), _ranges(absent)))
    props = [e for e in entries.values() if e["kind"] == "prop"]
    if props:
        rule = layout["budget"]["all_props"]
        tris = sum(e["triangles"] for e in props)
        items = sum(e["draw_items"] for e in props)
        if tris > rule["triangles"]:
            problems.append("all base props together have %d triangles, limit %d" % (tris, rule["triangles"]))
        if items > rule["draw_items"]:
            notes.append("all base props together are %d draw items, the plan asks for %d"
                         % (items, rule["draw_items"]))
    return problems, notes


def _ranges(numbers):
    out, start, prev = [], None, None
    for n in numbers:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append("%d" % start if start == prev else "%d-%d" % (start, prev))
            start = prev = n
    if start is not None:
        out.append("%d" % start if start == prev else "%d-%d" % (start, prev))
    return ", ".join(out)


def stray_files(owner):
    """.glb files and manifest parts that no builder makes (after a rename, for example)."""
    stray = []
    for path in glob.glob(os.path.join(core.MODELS_DIR, "**", "*.glb"), recursive=True):
        if os.path.basename(path)[:-4] not in owner:
            stray.append(path)
    for name in mn_manifest.read_parts():
        if name not in owner:
            stray.append(mn_manifest.part_path(name))
    return sorted(stray)


def main():
    opts = parse_args()
    partial = opts["only"] is not None or opts["module"] is not None
    tables, errors = discover()
    owner = owners(tables)
    if opts["list"]:
        for module, table in tables.items():
            log("%-22s %s" % (module, ", ".join(table)))
        for module, error in errors.items():
            log("%-22s CANNOT BE LOADED: %s" % (module, error.strip().splitlines()[-1]))
        return

    # Which models, from which modules.
    chosen = []
    for module in opts["module"] or []:
        if module in errors:
            raise SystemExit("MN_BUILD FAILED, module %s cannot be loaded:\n%s" % (module, errors[module]))
        if module not in tables:
            raise SystemExit("MN_BUILD FAILED, there is no module %s" % module)
        chosen += [m for m in tables[module] if m not in chosen]
    for name in opts["only"] or []:
        if name not in owner:
            hint = ""
            if errors:
                hint = " (these modules could not be loaded: %s)" % ", ".join(errors)
            raise SystemExit("MN_BUILD FAILED, unknown model %s%s" % (name, hint))
        if opts["module"] is None and name not in chosen:
            chosen.append(name)
    if opts["module"] is not None and opts["only"] is not None:
        chosen = [m for m in chosen if m in opts["only"]]   # --only narrows --module
    if not partial:
        if errors:
            raise SystemExit("MN_BUILD FAILED, the full build needs every module:\n" + "\n".join(
                "--- %s\n%s" % (m, e) for m, e in errors.items()))
        chosen = [m for table in tables.values() for m in table]
    else:
        for module, error in errors.items():
            log("note: module %s is skipped, it cannot be loaded (%s)"
                % (module, error.strip().splitlines()[-1]))
    if not chosen:
        raise SystemExit("MN_BUILD FAILED, nothing to build")
    used_modules = sorted({owner[m] for m in chosen})
    stream = opts["stream"] or (used_modules[0] if len(used_modules) == 1 else "mixed")

    layout = core.load_json(core.LAYOUT_JSON)
    scene = core.fresh_scene()
    preview.setup_scene(scene)
    models, entries, failed, changed = {}, {}, [], 0
    for name in chosen:
        try:
            model = tables[owner[name]][name](scene)
        except Exception:
            failed.append("%s: the builder raised\n%s" % (name, traceback.format_exc()))
            break
        if model.key != name:
            failed.append("%s: the builder returned a model called %s" % (name, model.key))
            break
        if opts["export"]:
            tmp_path = os.path.join(bpy.app.tempdir, name + ".glb")
            core.export_glb(scene, model, tmp_path)
            info = mn_glb.inspect(tmp_path)
            problems = mn_glb.check(info, model.expected_nodes()) + budget_problems(model, info, layout)
            if info["scene_name"] != name:
                problems.append("glTF scene is called %r, not %r" % (info["scene_name"], name))
            log("%-16s %5d tris %d items  size %s  radius %.3f"
                % (name, info["triangles"], info["surfaces"], info["size"], info["radius"]))
            if problems:
                failed.append("%s:\n    %s" % (name, "\n    ".join(problems)))
                os.remove(tmp_path)
            else:
                entries[name] = (model, manifest_entry(model, info, owner[name]), tmp_path)
        model.rename_for_blend()
        models[name] = model
    if failed:
        raise SystemExit("MN_BUILD FAILED, no model file was changed:\n  " + "\n  ".join(failed))

    if not partial and opts["export"]:
        problems, notes = whole_set_problems({n: e for n, (_, e, _) in entries.items()}, layout)
        stray = stray_files(owner)
        for note in notes:
            log("note:", note)
        if stray and opts["prune"]:
            for path in stray:
                os.remove(path)
                log("pruned", path)
        elif stray:
            problems.append("files no builder makes (run again with --prune to delete them):\n      "
                            + "\n      ".join(stray))
        if problems:
            raise SystemExit("MN_BUILD FAILED, no model file was changed:\n  " + "\n  ".join(problems))

    # Everything passed: install the files, write the parts, merge the manifest.
    for name, (model, entry, tmp_path) in entries.items():
        final = os.path.join(core.MODELS_DIR, model.path.replace("/", os.sep) + ".glb")
        changed += 1 if install(tmp_path, final) else 0
        mn_manifest.write_part(name, owner[name], entry)
    if entries:
        count, missing, _ = mn_manifest.merge()
        log("manifest: %d models in %s" % (count, mn_manifest.MANIFEST_PATH))
        for name in missing:
            log("note: manifest part %s has no .glb and was left out" % name)

    manifest = mn_manifest.load_models()
    mn_sheets.lay_out(scene, models, full=not partial)
    if not partial and opts["save"]:
        bpy.ops.wm.save_as_mainfile("EXEC_DEFAULT", filepath=core.BLEND_PATH)
        log("saved:", core.BLEND_PATH)
    if partial and opts["blend"]:
        path = os.path.join(os.path.dirname(bpy.app.tempdir.rstrip("\\/")), "mn_stream_%s.blend" % stream)
        bpy.ops.wm.save_as_mainfile("EXEC_DEFAULT", filepath=path, copy=True)
        log("private .blend:", path)
    if opts["preview"]:
        os.makedirs(core.PREVIEW_DIR, exist_ok=True)
        paths = mn_sheets.render_full(scene, models, manifest) if not partial \
            else mn_sheets.render_stream(scene, models, manifest, stream)
        for path in paths:
            log("preview:", path)
    log("done: %s, %d models built, %d exported, %d files changed"
        % ("full build" if not partial else "partial build (%s)" % stream, len(models),
           len(entries), changed))


if __name__ == "__main__":
    main()
