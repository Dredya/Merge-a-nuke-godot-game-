"""Checks the exported .glb files in Godot, in a scratch project OUTSIDE the game folder.

Never run Godot on the game folder for this: two Godot processes importing in one project
damage its cache, and the game's tests may be running there.

    python art_source/godot_check/run_check.py --name=bombs_era2            import check
    python art_source/godot_check/run_check.py --name=bombs_era2 --shots    + Godot renders
    python art_source/godot_check/run_check.py --name=reference --reference the reference sheet

What it does:
  1. makes (or refreshes) the scratch project <temp>/mn_glb_check/<name>: this folder's
     scripts, a project.godot of its own, a copy of assets/models without the .gdignore
  2. godot --headless --import, then check_import.gd: every model in the manifest is
     loaded and compared with it (node names and types, triangles, materials, bounds,
     markers, pivots). Exit code 1 if anything differs.
  3. with --shots: renders the models of the module --name (or of --module=...) with the
     game's sky, sun, glow and camera on the Mobile renderer and puts them on one sheet,
     art_source/previews/<name>_godot.png. Add --gl for the OpenGL fallback renderer too.
     with --reference: builds the colour swatch with Blender, measures it on both
     renderers, renders the reference views and writes
     art_source/previews/slice_godot_check.png.
     Sheets need Pillow; without it the single pictures stay in the scratch project.

Use your own --name, so two artists never share a scratch project.
Other options: --godot=<Godot exe>, --blender=<Blender exe>.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_DIR, "assets", "models")
PREVIEW_DIR = os.path.join(PROJECT_DIR, "art_source", "previews")
GODOT = r"D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
BLENDER = r"D:\SteamLibrary\steamapps\common\Blender\blender.exe"
BOMB_KINDS = ("bomb", "milestone", "tier_100")
INK = (20, 28, 56)


def option(name, default=None):
    for arg in sys.argv[1:]:
        if arg == "--" + name:
            return True
        if arg.startswith("--%s=" % name):
            return arg.split("=", 1)[1]
    return default


def run(godot, scratch, *args):
    result = subprocess.run([godot, "--path", scratch] + list(args), capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def inside_project(path):
    try:
        return os.path.commonpath([os.path.abspath(path), PROJECT_DIR]) == PROJECT_DIR
    except ValueError:               # another drive
        return False


def refresh_scratch(scratch):
    os.makedirs(scratch, exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "scratch_project.godot"), os.path.join(scratch, "project.godot"))
    for script in ("check_import.gd", "capture.gd"):
        shutil.copyfile(os.path.join(HERE, script), os.path.join(scratch, script))
    target = os.path.join(scratch, "assets", "models")
    for folder, _, files in os.walk(MODELS_DIR):
        for file_name in files:
            if not file_name.endswith((".glb", ".json")):
                continue                         # leaves the .gdignore behind
            src = os.path.join(folder, file_name)
            dst = os.path.join(target, os.path.relpath(src, MODELS_DIR))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(src, "rb") as handle:
                data = handle.read()
            same = False
            if os.path.exists(dst):
                with open(dst, "rb") as handle:
                    same = handle.read() == data
            if not same:
                shutil.copyfile(src, dst)
    for folder, _, files in os.walk(target):     # models that no longer exist
        for file_name in files:
            if file_name.endswith(".glb"):
                path = os.path.join(folder, file_name)
                if not os.path.exists(os.path.join(MODELS_DIR, os.path.relpath(path, target))):
                    os.remove(path)
                    if os.path.exists(path + ".import"):
                        os.remove(path + ".import")


def shot(godot, scratch, renderer, size, mode, out_name, keys=None):
    args = ["--rendering-method", renderer, "--resolution", size, "--script", "capture.gd", "--",
            mode, "res://" + out_name]
    if keys:
        args.append(",".join(keys))
    _, out = run(godot, scratch, *args)
    return out


def compose(rows, title, path):
    """rows: lists of (file path, label). Needs Pillow."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("RUN_CHECK Pillow is not installed: the single pictures stay in the scratch project")
        return None
    loaded = [[(Image.open(p).convert("RGB"), label) for p, label in row if os.path.exists(p)]
              for row in rows]
    loaded = [row for row in loaded if row]
    width = max(sum(i.width + 10 for i, _ in row) for row in loaded)
    height = sum(max(i.height for i, _ in row) + 34 for row in loaded) + 34
    sheet = Image.new("RGB", (width, height), INK)
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 10), title, fill=(255, 200, 61))
    y = 34
    for row in loaded:
        x = 0
        for image, label in row:
            draw.text((x + 8, y + 6), label, fill=(255, 255, 255))
            sheet.paste(image, (x, y + 24))
            x += image.width + 10
        y += max(i.height for i, _ in row) + 34
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    sheet.save(path)
    print("RUN_CHECK sheet:", path)
    return path


def reference_sheet(godot, scratch):
    """Swatch measurement on both renderers and the reference views."""
    worst = 0.0
    for renderer in ("mobile", "gl_compatibility"):
        out = shot(godot, scratch, renderer, "900x400", "swatch_srgb", "shot_swatch_%s.png" % renderer)
        for line in out.splitlines():
            if line.startswith("CAPTURE SWATCH row 1"):
                print("%-16s %s" % (renderer, line[len("CAPTURE SWATCH row 1 "):]))
                worst = max(worst, float(line.split("error")[1].split("/")[0]))
    print("RUN_CHECK swatch: largest colour error %.1f of 255 (%s)" % (worst, "fine" if worst <= 6 else "TOO LARGE"))
    p = lambda n: os.path.join(scratch, n)   # noqa: E731
    shot(godot, scratch, "mobile", "540x960", "board", "shot_board.png")
    shot(godot, scratch, "gl_compatibility", "540x960", "board", "shot_board_gl.png")
    shot(godot, scratch, "mobile", "540x960", "board_low", "shot_board_low.png")
    shot(godot, scratch, "mobile", "540x960", "board_raw", "shot_board_raw.png")
    shot(godot, scratch, "mobile", "1700x440", "lineup", "shot_lineup.png")
    shot(godot, scratch, "mobile", "810x720", "raid", "shot_raid.png")
    shot(godot, scratch, "mobile", "810x720", "impact", "shot_impact.png")
    compose([[(p("shot_board.png"), "Mobile renderer, glow on"),
              (p("shot_board_gl.png"), "OpenGL fallback renderer"),
              (p("shot_board_low.png"), "Low quality (glow, shadows off)"),
              (p("shot_board_raw.png"), "WRONG: imported materials not replaced")],
             [(p("shot_lineup.png"), "line-up, Mobile renderer, glow on")],
             [(p("shot_raid.png"), "raid: flame.glb parented to Mk_Nozzle, smoke.glb puffs"),
              (p("shot_impact.png"), "impact: mushroom.glb at scale 1.4")]],
            "Godot 4.7 render of the exported GLB files in a scratch project: game sky, sun and camera; "
            "materials assigned by name with vertex_color_use_as_albedo and vertex_color_is_srgb",
            os.path.join(PREVIEW_DIR, "slice_godot_check.png"))
    return worst <= 6


def stream_sheet(godot, scratch, name):
    with open(os.path.join(MODELS_DIR, "manifest.json"), "r", encoding="utf-8") as handle:
        models = json.load(handle)["models"]
    module = option("module", name)
    mine = {key: entry for key, entry in models.items() if entry.get("module") == module}
    if not mine:
        raise SystemExit("RUN_CHECK no model of module %r in the manifest; nothing to render" % module)
    bombs = sorted((k for k, e in mine.items() if e["kind"] in BOMB_KINDS), key=lambda k: mine[k]["tier"])
    kit = [k for k, e in mine.items() if e["kind"] not in BOMB_KINDS]
    rows = []
    for renderer in ["mobile"] + (["gl_compatibility"] if option("gl", False) else []):
        for start in range(0, len(bombs), 10):
            out_name = "shot_%s_row%02d.png" % (renderer, start // 10)
            keys = bombs[start:start + 10]
            shot(godot, scratch, renderer, "1700x440", "lineup", out_name, keys)
            rows.append([(os.path.join(scratch, out_name),
                          "%s:  %s" % (renderer, "  ".join(k.split("/")[-1] for k in keys)))])
        tiles = []
        for key in kit:
            out_name = "shot_%s_%s.png" % (renderer, key.replace("/", "_"))
            shot(godot, scratch, renderer, "850x640", "model", out_name, [key])
            tiles.append((os.path.join(scratch, out_name), "%s:  %s" % (renderer, key)))
        rows += [tiles[i:i + 2] for i in range(0, len(tiles), 2)]
    compose(rows, "Godot 4.7 render of module %s: game sky, sun, glow and camera; materials by name" % module,
            os.path.join(PREVIEW_DIR, "%s_godot.png" % name))


def main():
    name = option("name")
    if not name or name is True:
        raise SystemExit("give your scratch project a name: --name=<your module>")
    godot = option("godot", GODOT)
    scratch = os.path.join(tempfile.gettempdir(), "mn_glb_check", name)
    if inside_project(scratch):
        raise SystemExit("the scratch project must be outside the game folder")
    refresh_scratch(scratch)
    if option("reference", False):
        os.makedirs(os.path.join(scratch, "dev"), exist_ok=True)
        subprocess.run([option("blender", BLENDER), "--background", "--factory-startup", "--python",
                        os.path.join(HERE, "make_swatch.py"), "--",
                        os.path.join(PROJECT_DIR, "art_source", "blender"),
                        os.path.join(scratch, "dev", "swatch.glb")], capture_output=True, text=True)

    _, out = run(godot, scratch, "--headless", "--import")
    errors = [line for line in out.splitlines() if "ERROR" in line]
    code, out = run(godot, scratch, "--headless", "--script", "check_import.gd")
    for line in out.splitlines():
        if line.startswith("CHECK") and not line.startswith("CHECK SWATCH"):
            print(line)
    for line in errors[:10]:
        print("IMPORT", line)
    print("RUN_CHECK import check: %s (scratch project %s)" % ("passed" if code == 0 else "FAILED", scratch))
    if code != 0:
        raise SystemExit(code)
    if option("reference", False):
        if not reference_sheet(godot, scratch):
            raise SystemExit(1)
    elif option("shots", False):
        stream_sheet(godot, scratch, name)


if __name__ == "__main__":
    main()
