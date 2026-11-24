"""The manifest: one small JSON file per model, merged into assets/models/manifest.json.

Why parts: several builds may run at the same time (seven artists, each with --module or
--only). Each build writes only the parts of its own models, then merges *all* parts on
disk into manifest.json while holding a lock. So no build can drop another build's entry,
whatever the timing. The parts are the source of truth and belong in git next to the .glb
files; manifest.json can always be made again from them.

Plain Python, no Blender needed:
    python art_source/blender/mn_manifest.py            merge the parts into manifest.json
    python art_source/blender/mn_manifest.py --check    report only, write nothing
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_DIR, "assets", "models")
PARTS_DIR = os.path.join(HERE, "manifest_parts")
MANIFEST_PATH = os.path.join(MODELS_DIR, "manifest.json")
LOCK_PATH = os.path.join(PARTS_DIR, ".lock")

MATERIALS = ["MN_Paint", "MN_Metal", "MN_Glow", "MN_Glass", "MN_Shadow"]


def write_atomic(path, text):
    """Writes a text file in one step (temp file, then rename), so nobody ever reads half
    a file. Returns False and touches nothing when the content is already there."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            if handle.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    replace_file(tmp, path)
    return True


def replace_file(src, dst):
    """os.replace with a few retries: on Windows it fails while another program (an
    importer, a virus scanner) holds the target open for a moment."""
    for attempt in range(40):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == 39:
                raise
            time.sleep(0.05 + 0.05 * random.random())


class Lock:
    """A lock file. Only one build at a time merges the manifest; the others wait."""

    def __init__(self, path=None, timeout=120.0, stale=60.0):
        self.path, self.timeout, self.stale = path or LOCK_PATH, timeout, stale
        self.fd = None

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        start = time.time()
        while True:
            try:
                self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, ("pid %d\n" % os.getpid()).encode("ascii"))
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - os.path.getmtime(self.path) > self.stale:
                        os.remove(self.path)   # left behind by a build that crashed
                        continue
                except OSError:
                    pass
                if time.time() - start > self.timeout:
                    raise TimeoutError("could not get the manifest lock %s" % self.path)
                time.sleep(0.05 + 0.1 * random.random())

    def __exit__(self, *exc):
        os.close(self.fd)
        for _ in range(40):
            try:
                os.remove(self.path)
                break
            except FileNotFoundError:
                break
            except PermissionError:
                time.sleep(0.05)
        return False


def part_path(name):
    return os.path.join(PARTS_DIR, name + ".json")


def write_part(name, module, entry):
    """Stores the facts of one exported model. name is the file name without folder."""
    text = json.dumps({"model": name, "module": module, "entry": entry}, indent=2) + "\n"
    return write_atomic(part_path(name), text)


def remove_part(name):
    try:
        os.remove(part_path(name))
        return True
    except FileNotFoundError:
        return False


def read_parts():
    """All parts on disk: {model name: {"model", "module", "entry"}}."""
    parts = {}
    if not os.path.isdir(PARTS_DIR):
        return parts
    for file_name in sorted(os.listdir(PARTS_DIR)):
        if not file_name.endswith(".json"):
            continue
        with open(os.path.join(PARTS_DIR, file_name), "r", encoding="utf-8") as handle:
            part = json.load(handle)
        parts[part["model"]] = part
    return parts


def build_manifest(parts):
    """The manifest as a dict, from parts. Entries whose .glb is missing are left out and
    returned in a second list."""
    models, missing = {}, []
    for name, part in parts.items():
        entry = part["entry"]
        if not os.path.exists(os.path.join(MODELS_DIR, entry["file"].replace("/", os.sep))):
            missing.append(name)
            continue
        models[entry["file"][:-len(".glb")]] = entry
    data = {
        "about": ("Generated from art_source/blender/manifest_parts by the art build. Do not edit "
                  "by hand. Units are Godot units, Y up; positions are relative to the model origin."),
        "version": 2,
        "materials": MATERIALS,
        "color_attribute": ("COLOR_0 holds sRGB-encoded colours (not linear as glTF says): every "
                            "game material must set vertex_color_use_as_albedo and "
                            "vertex_color_is_srgb. MN_Shadow also uses the alpha."),
        "moving_part_rules": {
            "Spin_": "rotate about 'axis' (model space, Godot axes) at 'speed' radians per second",
            "Pulse_": "scale pulses by 7 percent about the node's own origin",
            "Hue_": "gets its own glow material and shifts hue",
        },
        "models": dict(sorted(models.items())),
    }
    return data, missing


def merge(write=True):
    """Merges every part on disk into manifest.json, under the lock.
    Returns (number of models, names left out because their .glb is missing, changed)."""
    with Lock():
        data, missing = build_manifest(read_parts())
        changed = False
        if write:
            changed = write_atomic(MANIFEST_PATH, json.dumps(data, indent=2) + "\n")
    return len(data["models"]), missing, changed


def load_models():
    """The models of the merged manifest ({} when there is none yet)."""
    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)["models"]
    except OSError:
        return {}


if __name__ == "__main__":
    count, left_out, did_change = merge(write="--check" not in sys.argv)
    print("MN_MANIFEST %d models%s%s" % (
        count, ", rewritten" if did_change else ", unchanged",
        "; no .glb for: " + ", ".join(left_out) if left_out else ""))
