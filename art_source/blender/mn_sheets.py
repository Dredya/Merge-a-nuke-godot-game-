"""Lays the models out in the .blend and renders the preview sheets.

Sheets (art_source/previews):
  slice_contact_sheet.png   every model of the slice from the game's camera angle: the bomb
                            line-up, the 2x3 board as a phone shows it, the raid flight, the
                            impact, the effect meshes
  slice_bombs_40px.png      every bomb at the size it has on a phone (about 40 pixels tall),
                            in colour on three grounds and as a black outline, plus 4x zooms

The previews have no bloom: they show what the models look like with glow off.
"""
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import env_base
import mn_core as core
import mn_preview as pv

BOMBS = ["bomb_001", "bomb_004", "bomb_006", "bomb_020", "bomb_021", "bomb_022", "bomb_023",
         "bomb_024", "bomb_025"]
# One name per slot of the 2x3 board; None leaves the pad empty so its plus sign shows.
BOARD_BOMBS = ["bomb_001", "bomb_004", "bomb_006", None, "bomb_022", "bomb_025"]
LINE_STEP = 1.6
SMALL_PPU = 28.0            # pixels per unit of the "phone size" sheet
STATE = {}


def ground(u, v, z=0.0):
    """A point given by screen axes on the ground: u to the right, v away from the camera."""
    return pv.screen_right() * u + pv.screen_back() * v + Vector((0.0, 0.0, z))


def _scale(s):
    return Matrix.Diagonal(Vector((s, s, s, 1.0)))


def _godot_to_blender(p):
    return Vector((p[0], -p[2], p[1]))


def lay_out(scene, models):
    """Catalogue positions for the .blend, plus linked copies that stage the previews."""
    sets = bpy.data.collections.new("MN_Preview_Sets")
    scene.collection.children.link(sets)
    layout = core.load_json(core.LAYOUT_JSON)
    shadow = models.get("blob_shadow")

    # Bomb line-up along the screen's horizontal, each with its blob shadow.
    line = [name for name in BOMBS if name in models]
    STATE["line"] = line
    STATE["line_u"] = {}
    STATE["line_extras"] = []
    for i, name in enumerate(line):
        u = (i - (len(line) - 1) * 0.5) * LINE_STEP
        STATE["line_u"][name] = u
        models[name].place(ground(u, 0.0))
        if shadow is not None:
            radius = models[name].meta.get("shadow_radius", 0.55)
            STATE["line_extras"] += shadow.instance(
                Matrix.Translation(ground(u, 0.0, 0.03)) @ _scale(radius), sets, "pv_line")
    strip = core.Part("MN_LineStrip", gradient=0.0, sheen=0.0)
    half = (len(line) * LINE_STEP + 0.7) * 0.5
    strip.box((half * 2.0, 2.3, 0.3), (0.0, 0.0, -0.15), "#8A8F99", bevel=0.06,
              xf=core.rot_z(core.front(90.0)), top_color="#7B8088")
    STATE["strip"] = strip.finish(sets, "MN_LineStrip")
    STATE["line_width"] = half * 2.0 + 0.3

    # Effect meshes in a row in front of the line-up.
    fx_spots = {"flame": (-3.5, 0.9), "smoke": (-1.9, 0.5), "mushroom": (0.9, 0.0),
                "blob_shadow": (3.9, 0.02)}
    for name, (u, z) in fx_spots.items():
        if name in models:
            models[name].place(ground(u, -9.0, z))

    # The 2x3 board as the game shows it: bombs at factory scale on their pads.
    deck = models.get("deck_2x3")
    if deck is not None:
        origin = ground(-40.0, 0.0)
        deck.place(origin)
        STATE["deck_origin"] = origin
        board = layout["board"]
        k = layout["bomb"]["factory_scale"]
        slots = env_base.slot_positions(2, 3, board["slot_spacing"])
        for (x, y), name in zip(slots, BOARD_BOMBS):
            if name is None or name not in models:
                continue
            base = origin + Vector((x, y, board["pad_top_y"]))
            models[name].instance(Matrix.Translation(base + Vector((0.0, 0.0, 0.05))) @ _scale(k),
                                  sets, "pv_board")
            if shadow is not None:
                radius = models[name].meta.get("shadow_radius", 0.55) * k
                shadow.instance(Matrix.Translation(base + Vector((0.0, 0.0, 0.035))) @ _scale(radius),
                                sets, "pv_board")

    # Raid: the village, a missile on the game's arc (nose along the path), flame and smoke.
    village = models.get("target_village")
    if village is not None:
        origin = ground(40.0, 0.0)
        village.place(origin)
        STATE["village_origin"] = origin
        enemy = Vector((4.6, 0.0, -2.9))          # RaidWorld.ENEMY_POS and the arc, Godot axes
        start, control, end = Vector((-4.3, 1.5, 2.7)), Vector((0.4, 8.6, 0.2)), Vector((4.3, 1.6, -2.7))

        def arc(t):
            p = (1 - t) ** 2 * start + 2 * (1 - t) * t * control + t ** 2 * end
            return origin + _godot_to_blender(p - enemy)

        def tangent(t):
            d = 2 * (1 - t) * (control - start) + 2 * t * (end - control)
            return _godot_to_blender(d).normalized()

        missile = models.get("bomb_004")
        t_now = 0.6
        if missile is not None:
            k = layout["raid"]["missile_scale"]
            turn = tangent(t_now).to_track_quat("Z", "Y").to_matrix().to_4x4()
            m = Matrix.Translation(arc(t_now)) @ turn @ _scale(k)
            missile.instance(m, sets, "pv_raid")
            nozzle = Vector(missile.markers["Mk_Nozzle"])
            if "flame" in models:
                models["flame"].instance(m @ Matrix.Translation(nozzle), sets, "pv_raid")
            if "smoke" in models:
                for i in range(1, 8):
                    t = t_now - 0.085 - 0.058 * i
                    wobble = Vector((0.0, 0.0, 0.12 * (1 if i % 2 else -1)))
                    models["smoke"].instance(
                        Matrix.Translation(arc(t) + wobble) @ _scale(0.42 + 0.13 * i), sets, "pv_raid")
        # A second village for the moment of impact, with the mushroom cloud on it.
        origin2 = ground(80.0, 0.0)
        STATE["impact_origin"] = origin2
        village.instance(Matrix.Translation(origin2), sets, "pv_impact")
        if "mushroom" in models:
            models["mushroom"].instance(
                Matrix.Translation(origin2 + Vector((0.0, 0.0, 0.06))) @ _scale(1.4), sets, "pv_impact")
    pv.aim_camera(scene, ground(0.0, 0.0, 0.8), STATE["line_width"])


# --------------------------------------------------------------------------- sheets

def _tmp(name):
    return os.path.join(bpy.app.tempdir, name)


def _sky(width, height, top="#6FA8D8", bottom="#E8D4A8"):
    out = pv.canvas(width, height, top)
    a, b = np.array(core.rgb(top)), np.array(core.rgb(bottom))
    ramp = np.linspace(0.0, 1.0, height)[:, None]
    out[:, :, :3] = (a[None, None, :] * (1 - ramp[:, :, None]) + b[None, None, :] * ramp[:, :, None])
    return out


def _label(sheet, text, x, y, height=26, color=(1.0, 1.0, 1.0), centre=False):
    img = pv.text_image(text, height, color)
    if centre:
        x -= img.shape[1] // 2
    pv.paste(sheet, img, max(0, int(x)), int(y))


def _frame(sheet, x, y, w, h, color="#0B1020", t=3):
    c = core.rgb(color)
    for (x0, y0, x1, y1) in ((x, y, x + w, y + t), (x, y + h - t, x + w, y + h),
                             (x, y, x + t, y + h), (x + w - t, y, x + w, y + h)):
        sheet[y0:y1, x0:x1, :3] = c
        sheet[y0:y1, x0:x1, 3] = 1.0


def _hide_line_extras(hidden, strip_hidden):
    for obj in STATE.get("line_extras", []):
        obj.hide_render = hidden
    if "strip" in STATE:
        STATE["strip"].hide_render = strip_hidden


def render_sheets(scene, models, manifest):
    paths = []
    line = STATE["line"]
    line_w = STATE["line_width"]
    ink = "#0B1020"

    def facts(name):
        for key, entry in manifest.items():
            if key.endswith("/" + name):
                return entry
        return {}

    # ---- contact sheet
    W = 2400
    ppu = W / line_w
    _hide_line_extras(False, False)
    pv.aim_camera(scene, ground(0.0, 0.0, 0.62), line_w)
    lineup = pv.load_png(pv.render(scene, _tmp("mn_line.png"), (W, 500)))

    tiles = {}
    if "deck_origin" in STATE:
        # The base camera: Camera3D at (22, 23.4, 22), size 18 on a 9:16 screen.
        pv.aim_camera(scene, STATE["deck_origin"] + Vector((-1.6, 1.6, 0.0)), 18.0)
        tiles["board"] = pv.load_png(pv.render(scene, _tmp("mn_board.png"), (540, 960)))
    if "village_origin" in STATE:
        pv.aim_camera(scene, STATE["village_origin"] + pv.screen_right() * -2.2
                      + Vector((0.0, 0.0, 2.9)), 960 / 62.0)
        tiles["raid"] = pv.load_png(pv.render(scene, _tmp("mn_raid.png"), (930, 960)))
        pv.aim_camera(scene, STATE["impact_origin"] + Vector((0.0, 0.0, 1.25)), 930 / 70.0)
        tiles["impact"] = pv.load_png(pv.render(scene, _tmp("mn_impact.png"), (930, 520)))
    pv.aim_camera(scene, ground(0.2, -9.0, 1.05), 930 / 96.0)
    tiles["fx"] = pv.load_png(pv.render(scene, _tmp("mn_fx.png"), (930, 440)))

    H = 70 + 500 + 110 + 960 + 20
    sheet = pv.canvas(W, H, "#141C38")
    _label(sheet, "Merge-a-Nuke - Toy Arsenal slice - game camera (yaw 45, pitch -35) - "
           "Blender preview, no bloom", 24, 18, 27, core.rgb("#FFC83D"))
    y = 70
    pv.paste(sheet, _sky(W, 500, "#9CC2E4", "#DCE3EA"), 0, y)
    pv.paste(sheet, lineup, 0, y)
    for name in line:
        entry = facts(name)
        x = W / 2 + STATE["line_u"][name] * ppu
        title = "T%d %s" % (entry.get("tier", 0), entry.get("name", name)) if entry else name
        _label(sheet, title, x, y + 500 + 8, 18, centre=True)
        if entry:
            note = "%d tris, %d draw" % (entry["triangles"], entry["draw_items"])
            _label(sheet, note, x, y + 500 + 36, 18, core.rgb("#A9B6E0"), centre=True)
            moving = "+".join(p["node"] for p in entry.get("moving_parts", []))
            _label(sheet, moving if moving else "no moving part", x, y + 500 + 64, 18,
                   core.rgb("#B6F23C") if moving else core.rgb("#5C6790"), centre=True)
    y += 500 + 110
    if "board" in tiles:
        pv.paste(sheet, pv.canvas(540, 960, "#D6BF96"), 0, y)
        pv.paste(sheet, tiles["board"], 0, y)
        _frame(sheet, 0, y, 540, 960)
        _label(sheet, "deck_2x3 on a 540x960 phone", 14, y + 10, 18, core.rgb(ink))
    if "raid" in tiles:
        pv.paste(sheet, _sky(930, 960), 540, y)
        pv.paste(sheet, tiles["raid"], 540, y)
        _frame(sheet, 540, y, 930, 960)
        _label(sheet, "raid: tier 4 at scale 2 on the arc, flame + smoke at Mk_Nozzle",
               554, y + 10, 18, core.rgb(ink))
    if "impact" in tiles:
        pv.paste(sheet, _sky(930, 520), 1470, y)
        pv.paste(sheet, tiles["impact"], 1470, y)
        _frame(sheet, 1470, y, 930, 520)
        _label(sheet, "impact: mushroom.glb at scale 1.4", 1484, y + 10, 18, core.rgb(ink))
    pv.paste(sheet, pv.canvas(930, 440, "#C9CED6"), 1470, y + 520)
    pv.paste(sheet, tiles["fx"], 1470, y + 520)
    _frame(sheet, 1470, y + 520, 930, 440)
    _label(sheet, "fx: flame, smoke, mushroom, blob_shadow (real proportions)", 1484, y + 530, 18,
           core.rgb(ink))
    path = os.path.join(core.PREVIEW_DIR, "slice_contact_sheet.png")
    pv.save_png(path, sheet)
    paths.append(path)

    # ---- phone size sheet
    small_w = int(round(line_w * SMALL_PPU))
    small_h = 100
    pv.aim_camera(scene, ground(0.0, 0.0, 0.62), line_w)
    _hide_line_extras(False, True)
    colour = pv.load_png(pv.render(scene, _tmp("mn_small.png"), (small_w, small_h)))
    _hide_line_extras(True, True)
    black = pv.load_png(pv.render(scene, _tmp("mn_small_black.png"), (small_w, small_h),
                                  silhouette=True))
    _hide_line_extras(False, False)

    def on(bg, img):
        out = pv.canvas(small_w, small_h, bg)
        pv.paste(out, img, 0, 0)
        return out

    grounds = [("deck concrete", "#7B8088"), ("pad floor", "#59616F"), ("sand", "#D6BF96")]
    zoom = 4
    big_w = small_w * zoom
    W2 = big_w + 60
    H2 = 70 + (small_h + 44) * 2 + 20 + (small_h * zoom + 50) * 2 + 60
    sheet = pv.canvas(W2, H2, "#141C38")
    _label(sheet, "Bombs at phone size, %d pixels per unit. Top: real size. Below: the same pixels 4x."
           % int(SMALL_PPU), 24, 18, 27, core.rgb("#FFC83D"))
    y = 70
    cells = [(label, on(bg, colour)) for label, bg in grounds] + [("outline", on("#FFFFFF", black))]
    per_row = 2
    for i, (label, img) in enumerate(cells):
        cx = 30 + (i % per_row) * (small_w + 60)
        cy = y + (i // per_row) * (small_h + 44)
        pv.paste(sheet, img, cx, cy)
        _label(sheet, "real size, on " + label if label != "outline" else "real size, outline only",
               cx, cy + small_h + 6, 22, core.rgb("#A9B6E0"))
    # Tier numbers next to the real-size block.
    y += (small_h + 44) * 2 + 20
    for bg, img in (("#7B8088", colour), ("#FFFFFF", black)):
        pv.paste(sheet, pv.zoom(on(bg, img), zoom), 30, y)
        for name in line:
            entry = facts(name)
            x = 30 + (small_w / 2 + STATE["line_u"][name] * SMALL_PPU) * zoom
            _label(sheet, "T%d" % entry.get("tier", 0) if entry else name, x,
                   y + small_h * zoom + 8, 28, centre=True)
        y += small_h * zoom + 50
    path = os.path.join(core.PREVIEW_DIR, "slice_bombs_40px.png")
    pv.save_png(path, sheet)
    paths.append(path)
    return paths
