"""Preview renders: the game's camera angle, a sun like the game's, and PNG sheets.

Renders go through EEVEE in the background. Sheets are put together with numpy (bundled
with Blender), so nothing outside Blender is needed.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import mn_core as core

PITCH_DEG = 35.0           # the base camera looks down by 35 degrees


def setup_scene(scene):
    """World, sun and camera that make a render look roughly like the game."""
    col = bpy.data.collections.new("MN_Preview")
    scene.collection.children.link(col)

    cam_data = bpy.data.cameras.new("MN_Camera")
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.1
    cam_data.clip_end = 400.0
    cam = bpy.data.objects.new("MN_Camera", cam_data)
    col.objects.link(cam)
    scene.camera = cam

    sun_data = bpy.data.lights.new("MN_Sun", "SUN")
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.945, 0.84)   # #FFF1D6
    sun_data.angle = math.radians(6)
    try:
        sun_data.use_shadow = False       # the game has no real-time shadows
    except Exception:
        pass
    sun = bpy.data.objects.new("MN_Sun", sun_data)
    sun.rotation_euler = (-core.SUN_FROM).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sun)

    world = bpy.data.worlds.get("MN_World") or bpy.data.worlds.new("MN_World")
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.62, 0.74, 0.86, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
        scene.eevee.taa_render_samples = 24
    except Exception:
        pass
    aim_camera(scene, (0.0, 0.0, 0.8), 6.0)
    return cam


def aim_camera(scene, target, ortho_scale, pitch_deg=PITCH_DEG):
    """Points the camera at target from the game's side. ortho_scale is the world width
    covered by the longer side of the picture."""
    cam = scene.camera
    p = math.radians(pitch_deg)
    away = core.az_vec(core.FRONT_AZ, math.cos(p), math.sin(p))
    cam.location = Vector(target) + away * 120.0
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = ortho_scale


def screen_right():
    """World direction that runs to the right on screen."""
    return core.az_vec(core.FRONT_AZ + 90.0)


def screen_up(pitch_deg=PITCH_DEG):
    """World direction that runs straight up the picture (the up vector of the camera)."""
    p = math.radians(pitch_deg)
    away = core.az_vec(core.FRONT_AZ, math.cos(p), math.sin(p))
    return away.cross(screen_right()).normalized()


def screen_back():
    """World direction (on the ground) that runs up the screen, away from the camera."""
    return core.az_vec(core.FRONT_AZ + 180.0)


def render(scene, path, size, transparent=True, silhouette=False):
    """Renders the camera view to a PNG. silhouette paints everything black."""
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = transparent
    scene.render.filepath = path
    layer = scene.view_layers[0]
    layer.material_override = _black_material() if silhouette else None
    with core.override(scene, layer):
        bpy.ops.render.render("EXEC_DEFAULT", write_still=True, scene=scene.name)
    layer.material_override = None
    return path


def _black_material():
    mat = bpy.data.materials.get("MN_PreviewBlack")
    if mat is None:
        mat = bpy.data.materials.new("MN_PreviewBlack")
        if mat.node_tree is None:
            mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        em = tree.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        tree.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


# --------------------------------------------------------------------------- images

def load_png(path):
    """PNG -> float array (height, width, 4), top row first."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    data = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(data)
    bpy.data.images.remove(img)
    return data.reshape(h, w, 4)[::-1].copy()


def save_png(path, pixels):
    h, w = pixels.shape[:2]
    img = bpy.data.images.new("MN_Sheet", w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(pixels[::-1], dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def canvas(width, height, color):
    out = np.empty((height, width, 4), dtype=np.float32)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = core.rgb(color)
    out[:, :, 3] = 1.0
    return out


def paste(dst, src, x, y):
    """Alpha-blends src onto dst with its top-left corner at (x, y)."""
    h = min(src.shape[0], dst.shape[0] - y)
    w = min(src.shape[1], dst.shape[1] - x)
    if h <= 0 or w <= 0:
        return
    s = src[:h, :w]
    a = s[:, :, 3:4]
    d = dst[y:y + h, x:x + w]
    d[:, :, :3] = s[:, :, :3] * a + d[:, :, :3] * (1.0 - a)
    d[:, :, 3:4] = a + d[:, :, 3:4] * (1.0 - a)


def zoom(pixels, factor):
    """Enlarges without smoothing, so single pixels stay visible."""
    return np.repeat(np.repeat(pixels, factor, axis=0), factor, axis=1)


# A 5 x 7 pixel font for the sheet labels. Rendering text through a second Blender scene
# crashes Blender 5.3 in the background (access violation in the dependency graph), and a
# few capitals do not need more than this.
_FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000", ":": "00000 01100 01100 00000 01100 01100 00000",
    "-": "00000 00000 00000 11111 00000 00000 00000", "+": "00000 00100 00100 11111 00100 00100 00000",
    "_": "00000 00000 00000 00000 00000 00000 11111", "/": "00001 00001 00010 00100 01000 10000 10000",
    "(": "00010 00100 01000 01000 01000 00100 00010", ")": "01000 00100 00010 00010 00010 00100 01000",
    "%": "11001 11010 00010 00100 01000 01011 10011", "=": "00000 00000 11111 00000 11111 00000 00000",
    "?": "01110 10001 00001 00010 00100 00000 00100",
}


def text_image(text, height_px, color=(1.0, 1.0, 1.0)):
    """One line of text as an RGBA array (capitals, digits and a few signs)."""
    k = max(1, int(round(height_px / 9.0)))        # pixel size of one font dot
    text = text.upper()
    width = max(1, len(text) * 6 * k)
    out = np.zeros((9 * k, width, 4), dtype=np.float32)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = color[0], color[1], color[2]
    for i, ch in enumerate(text):
        rows = _FONT.get(ch, _FONT["?"]).split(" ")
        for r, bits in enumerate(rows):
            for c, bit in enumerate(bits):
                if bit == "1":
                    y0, x0 = (r + 1) * k, (i * 6 + c) * k
                    out[y0:y0 + k, x0:x0 + k, 3] = 1.0
    return out
