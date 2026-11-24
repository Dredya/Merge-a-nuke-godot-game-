"""Lays the models out in the scene and renders the preview sheets.

Full build (art_source/previews):
  slice_contact_sheet.png   the reference slice from the game's camera angle: the nine
                            reference bombs, the 2x3 board as a phone shows it, the raid
                            flight, the impact, the effect meshes
  slice_bombs_40px.png      the reference bombs at phone size
  full_bombs_sheet.png      every bomb, ten to a row, in tier order
  full_bombs_40px.png       every bomb at phone size, in colour and as a black outline
  full_kit_sheet.png        every other model, one tile each

Partial build (--module / --only), named after the stream so builds do not collide:
  <stream>_sheet.png        the bombs of the stream in rows, then its other models as tiles
  <stream>_40px.png         its bombs at phone size

"Phone size" is 28 pixels per unit: a bomb is then about 40 pixels tall, as on the 4x4
board. The previews have no bloom: they show what the models look like with glow off.
"""
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import mn_core as core
import mn_preview as pv

REFERENCE = ["bomb_001", "bomb_004", "bomb_006", "bomb_020", "bomb_021", "bomb_022", "bomb_023",
             "bomb_024", "bomb_025"]
# One name per slot of the 2x3 board; None leaves the pad empty so its plus sign shows.
BOARD_BOMBS = ["bomb_001", "bomb_004", "bomb_006", None, "bomb_022", "bomb_025"]
BOMB_KINDS = ("bomb", "milestone", "tier_100")
ROW_COUNT = 10              # bombs in one row of a sheet
LINE_STEP = 1.6             # distance between two bombs in a row
ROW_GAP = 14.0              # distance between two rows on the ground
ROW_WIDTH = ROW_COUNT * LINE_STEP + 1.0
SMALL_PPU = 28.0            # pixels per unit of the phone-size sheets
INK = "#0B1020"
STATE = {}


class Row:
    """One line of bombs on a strip of deck, each with a blob shadow."""

    def __init__(self, names, v):
        self.names = list(names)
        self.v = v
        self.u = {name: (i - (len(names) - 1) * 0.5) * LINE_STEP for i, name in enumerate(names)}
        self.shadows = []
        self.strip = None


def ground(u, v, z=0.0):
    """A point given by screen axes on the ground: u to the right, v away from the camera."""
    return pv.screen_right() * u + pv.screen_back() * v + Vector((0.0, 0.0, z))


def _scale(s):
    return Matrix.Diagonal(Vector((s, s, s, 1.0)))


def _godot_to_blender(p):
    return Vector((p[0], -p[2], p[1]))


def _is_bomb(model):
    return model.kind in BOMB_KINDS


def _shadow(collection, location, radius):
    """Preview-only blob shadow (the game uses fx/blob_shadow.glb)."""
    template = STATE.get("shadow_template")
    if template is None:
        part = core.Part("MN_PreviewShadow", gradient=0.0, sheen=0.0)
        ink = (0.01, 0.02, 0.05)
        part.lathe([(1.0, 0.0), (0.55, 0.0), (0.0, 0.0)], [ink, ink], segs=12, mat=core.MAT_SHADOW,
                   alphas=[0.0, 0.40, 0.46])
        template = part.finish(collection, "MN_PreviewShadow")
        template.hide_render = True
        template.location = ground(0.0, 400.0)
        STATE["shadow_template"] = template
    dup = template.copy()
    dup.hide_render = False
    collection.objects.link(dup)
    dup.matrix_world = Matrix.Translation(location) @ _scale(radius)
    return dup


def _strip(collection, row, tag):
    part = core.Part("MN_Strip_%s" % tag, gradient=0.0, sheen=0.0)
    width = len(row.names) * LINE_STEP + 0.7
    part.box((width, 2.3, 0.3), (0.0, 0.0, -0.15), "#8A8F99", bevel=0.06,
             xf=core.rot_z(core.front(90.0)), top_color="#7B8088")
    strip = part.finish(collection, "MN_Strip_%s" % tag)
    strip.location = ground(0.0, row.v)
    return strip


def model_bounds(model):
    """(lowest corner, highest corner) of a model in its own space."""
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for obj in model.objects:
        if obj.type != "MESH":
            continue
        for vertex in obj.data.vertices:
            p = vertex.co + model.local[obj]
            lo = Vector((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
            hi = Vector((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
    return lo, hi


def _screen_frame(model):
    """(centre, width, height) of a model as the camera sees it, in units."""
    lo, hi = model_bounds(model)
    right = pv.screen_right()
    up = pv.screen_up()
    xs, ys = [], []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                p = Vector((x, y, z))
                xs.append(p.dot(right))
                ys.append(p.dot(up))
    return (lo + hi) * 0.5, max(xs) - min(xs), max(ys) - min(ys)


def lay_out(scene, models, full):
    """Puts every built model in its place and, for the full build, stages the reference
    views with linked copies."""
    STATE.clear()
    sets = bpy.data.collections.new("MN_Preview_Sets")
    scene.collection.children.link(sets)
    layout = core.load_json(core.LAYOUT_JSON)

    # Bombs: ten to a row in tier order, rows running towards the camera.
    bombs = sorted((m for m in models.values() if _is_bomb(m)), key=lambda m: m.meta.get("tier", 0))
    rows = []
    for r in range(0, len(bombs), ROW_COUNT):
        row = Row([m.key for m in bombs[r:r + ROW_COUNT]], -ROW_GAP * (r // ROW_COUNT))
        for name in row.names:
            models[name].place(ground(row.u[name], row.v))
            row.shadows.append(_shadow(sets, ground(row.u[name], row.v, 0.03),
                                       models[name].meta.get("shadow_radius", 0.55)))
        row.strip = _strip(sets, row, "Row%d" % len(rows))
        rows.append(row)
    STATE["rows"] = rows

    # Everything else: one line far behind the bombs, spaced by size.
    kit = [m for m in models.values() if not _is_bomb(m)]
    cursor = 0.0
    STATE["kit"] = {}
    for model in kit:
        centre, width, height = _screen_frame(model)
        reach = max(width, height * 4.0 / 3.0) * 0.62 + 0.5
        cursor += reach
        origin = ground(cursor, 60.0)
        model.place(origin)
        STATE["kit"][model.key] = (origin + centre, max(width, height * 4.0 / 3.0) * 1.2 + 0.4)
        cursor += reach
    if not full:
        pv.aim_camera(scene, ground(0.0, 0.0, 0.8), ROW_WIDTH)
        return

    # --- reference stagings (linked copies), only for what exists
    ref = [name for name in REFERENCE if name in models]
    if ref:
        row = Row(ref, 150.0)
        for name in ref:
            models[name].instance(Matrix.Translation(ground(row.u[name], row.v)), sets, "pv_ref")
            row.shadows.append(_shadow(sets, ground(row.u[name], row.v, 0.03),
                                       models[name].meta.get("shadow_radius", 0.55)))
        row.strip = _strip(sets, row, "Ref")
        STATE["ref_row"] = row
    fx_spots = {"flame": (-3.5, 0.9), "smoke": (-1.9, 0.5), "mushroom": (0.9, 0.0),
                "blob_shadow": (3.9, 0.02)}
    if any(name in models for name in fx_spots):
        STATE["fx_origin"] = ground(0.0, 190.0)
        for name, (u, z) in fx_spots.items():
            if name in models:
                models[name].instance(Matrix.Translation(ground(u, 190.0, z)), sets, "pv_fx")

    deck = models.get("deck_2x3")
    if deck is not None:
        import env_base
        origin = ground(-80.0, 260.0)
        STATE["deck_origin"] = origin
        deck.instance(Matrix.Translation(origin), sets, "pv_board")
        board = layout["board"]
        k = layout["bomb"]["factory_scale"]
        slots = env_base.slot_positions(2, 3, board["slot_spacing"])
        for (x, y), name in zip(slots, BOARD_BOMBS):
            if name is None or name not in models:
                continue
            base = origin + Vector((x, y, board["pad_top_y"]))
            models[name].instance(Matrix.Translation(base + Vector((0.0, 0.0, 0.05))) @ _scale(k),
                                  sets, "pv_board")
            _shadow(sets, base + Vector((0.0, 0.0, 0.035)),
                    models[name].meta.get("shadow_radius", 0.55) * k)

    village = models.get("target_village")
    if village is not None:
        origin = ground(60.0, 260.0)
        STATE["village_origin"] = origin
        village.instance(Matrix.Translation(origin), sets, "pv_raid")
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
        origin2 = ground(140.0, 260.0)
        STATE["impact_origin"] = origin2
        village.instance(Matrix.Translation(origin2), sets, "pv_impact")
        if "mushroom" in models:
            models["mushroom"].instance(
                Matrix.Translation(origin2 + Vector((0.0, 0.0, 0.06))) @ _scale(1.4), sets, "pv_impact")
    pv.aim_camera(scene, ground(0.0, 0.0, 0.8), ROW_WIDTH)


# --------------------------------------------------------------------------- drawing helpers

def _tmp(name):
    return os.path.join(bpy.app.tempdir, name)


def _sky(width, height, top="#6FA8D8", bottom="#E8D4A8"):
    out = pv.canvas(width, height, top)
    a, b = np.array(core.rgb(top)), np.array(core.rgb(bottom))
    ramp = np.linspace(0.0, 1.0, height)[:, None]
    out[:, :, :3] = (a[None, None, :] * (1 - ramp[:, :, None]) + b[None, None, :] * ramp[:, :, None])
    return out


def _label(sheet, text, x, y, height=18, color=(1.0, 1.0, 1.0), centre=False):
    img = pv.text_image(text, height, color)
    if centre:
        x -= img.shape[1] // 2
    pv.paste(sheet, img, max(0, int(x)), int(y))


def _frame(sheet, x, y, w, h, color=INK, t=3):
    c = core.rgb(color)
    for (x0, y0, x1, y1) in ((x, y, x + w, y + t), (x, y + h - t, x + w, y + h),
                             (x, y, x + t, y + h), (x + w - t, y, x + w, y + h)):
        sheet[y0:y1, x0:x1, :3] = c
        sheet[y0:y1, x0:x1, 3] = 1.0


def _entry(manifest, name):
    for key, entry in manifest.items():
        if key.endswith("/" + name):
            return entry
    return {}


def _stack(blocks, width, background="#141C38"):
    """Puts image blocks under each other on one canvas."""
    height = sum(b.shape[0] for b in blocks)
    sheet = pv.canvas(width, max(height, 1), background)
    y = 0
    for block in blocks:
        pv.paste(sheet, block, 0, y)
        y += block.shape[0]
    return sheet


def _title(text, width, height=27):
    bar = pv.canvas(width, 64, "#141C38")
    _label(bar, text, 24, 18, height, core.rgb("#FFC83D"))
    return bar


def _show(row, shadows, strip):
    for obj in row.shadows:
        obj.hide_render = not shadows
    if row.strip is not None:
        row.strip.hide_render = not strip


# --------------------------------------------------------------------------- blocks

def lineup_block(scene, rows, manifest, width=2400, height=500):
    """Bombs in rows, large, each with its name, triangle count and moving parts."""
    blocks = []
    ppu = width / ROW_WIDTH
    for row in rows:
        _show(row, True, True)
        pv.aim_camera(scene, ground(0.0, row.v, 0.62), ROW_WIDTH)
        shot = pv.load_png(pv.render(scene, _tmp("mn_row.png"), (width, height)))
        block = pv.canvas(width, height + 96, "#141C38")
        pv.paste(block, _sky(width, height, "#9CC2E4", "#DCE3EA"), 0, 0)
        pv.paste(block, shot, 0, 0)
        for name in row.names:
            entry = _entry(manifest, name)
            x = width / 2 + row.u[name] * ppu
            title = "T%d %s" % (entry["tier"], entry.get("name", "")) if "tier" in entry else name
            _label(block, title, x, height + 8, 18, centre=True)
            if entry:
                _label(block, "%d tris, %d draw" % (entry["triangles"], entry["draw_items"]), x,
                       height + 36, 18, core.rgb("#A9B6E0"), centre=True)
                moving = "+".join(p["node"] for p in entry.get("moving_parts", []))
                _label(block, moving if moving else "no moving part", x, height + 64, 18,
                       core.rgb("#B6F23C") if moving else core.rgb("#5C6790"), centre=True)
        blocks.append(block)
    return _stack(blocks, width)


def small_block(scene, rows, manifest, zoom=4):
    """Bombs at phone size: real size on three grounds and as an outline, then enlarged
    without smoothing."""
    small_w = int(round(ROW_WIDTH * SMALL_PPU))
    small_h = 100
    width = small_w * zoom + 60
    grounds = [("deck concrete", "#7B8088"), ("pad floor", "#59616F"), ("sand", "#D6BF96")]
    blocks = []
    for row in rows:
        pv.aim_camera(scene, ground(0.0, row.v, 0.62), ROW_WIDTH)
        _show(row, True, False)
        colour = pv.load_png(pv.render(scene, _tmp("mn_small.png"), (small_w, small_h)))
        _show(row, False, False)
        black = pv.load_png(pv.render(scene, _tmp("mn_small_black.png"), (small_w, small_h),
                                      silhouette=True))
        _show(row, True, True)

        def on(bg, img):
            out = pv.canvas(small_w, small_h, bg)
            pv.paste(out, img, 0, 0)
            return out

        cells = [("real size, on " + label, on(bg, colour)) for label, bg in grounds]
        cells.append(("real size, outline only", on("#FFFFFF", black)))
        per_line = max(1, min(4, (width - 30) // (small_w + 30)))
        lines = (len(cells) + per_line - 1) // per_line
        block = pv.canvas(width, lines * (small_h + 40) + 2 * (small_h * zoom + 46) + 30, "#141C38")
        for i, (label, img) in enumerate(cells):
            cx = 30 + (i % per_line) * (small_w + 30)
            cy = (i // per_line) * (small_h + 40)
            pv.paste(block, img, cx, cy)
            _label(block, label, cx, cy + small_h + 6, 18, core.rgb("#A9B6E0"))
        y = lines * (small_h + 40) + 10
        for bg, img in (("#7B8088", colour), ("#FFFFFF", black)):
            pv.paste(block, pv.zoom(on(bg, img), zoom), 30, y)
            for name in row.names:
                entry = _entry(manifest, name)
                x = 30 + (small_w / 2 + row.u[name] * SMALL_PPU) * zoom
                _label(block, "T%d" % entry["tier"] if "tier" in entry else name, x,
                       y + small_h * zoom + 8, 27, centre=True)
            y += small_h * zoom + 46
        blocks.append(block)
    return _stack(blocks, small_w * zoom + 60)


def kit_block(scene, names, manifest, width=2400, per_line=4):
    """Every model that is not a bomb, one tile each, framed to its own size."""
    tile_w = width // per_line
    tile_h = tile_w * 3 // 4
    lines = (len(names) + per_line - 1) // per_line
    block = pv.canvas(width, lines * (tile_h + 70), "#141C38")
    for i, name in enumerate(names):
        centre, span = STATE["kit"][name]
        pv.aim_camera(scene, centre, span)
        shot = pv.load_png(pv.render(scene, _tmp("mn_tile.png"), (tile_w, tile_h)))
        x, y = (i % per_line) * tile_w, (i // per_line) * (tile_h + 70)
        pv.paste(block, _sky(tile_w, tile_h, "#C9D3DE", "#B9C2CD"), x, y)
        pv.paste(block, shot, x, y)
        _frame(block, x, y, tile_w, tile_h)
        entry = _entry(manifest, name)
        _label(block, name, x + tile_w / 2, y + tile_h + 6, 18, centre=True)
        if entry:
            note = "%d tris, %d draw" % (entry["triangles"], entry["draw_items"])
            moving = "+".join(p["node"] for p in entry.get("moving_parts", []))
            _label(block, note + (", " + moving if moving else ""), x + tile_w / 2, y + tile_h + 34,
                   18, core.rgb("#A9B6E0"), centre=True)
    return block


def staged_block(scene, width=2400):
    """The reference views: board as a phone shows it, raid flight, impact, effect meshes."""
    block = pv.canvas(width, 980, "#141C38")
    y = 0
    if "deck_origin" in STATE:
        # The base camera: Camera3D at (22, 23.4, 22), size 18 on a 9:16 screen.
        pv.aim_camera(scene, STATE["deck_origin"] + Vector((-1.6, 1.6, 0.0)), 18.0)
        tile = pv.load_png(pv.render(scene, _tmp("mn_board.png"), (540, 960)))
        pv.paste(block, pv.canvas(540, 960, "#D6BF96"), 0, y)
        pv.paste(block, tile, 0, y)
        _frame(block, 0, y, 540, 960)
        _label(block, "deck_2x3 on a 540x960 phone", 14, y + 10, 18, core.rgb(INK))
    if "village_origin" in STATE:
        pv.aim_camera(scene, STATE["village_origin"] + pv.screen_right() * -2.2
                      + Vector((0.0, 0.0, 2.9)), 960 / 62.0)
        tile = pv.load_png(pv.render(scene, _tmp("mn_raid.png"), (930, 960)))
        pv.paste(block, _sky(930, 960), 540, y)
        pv.paste(block, tile, 540, y)
        _frame(block, 540, y, 930, 960)
        _label(block, "raid: tier 4 at scale 2 on the arc, flame + smoke at Mk_Nozzle", 554, y + 10,
               18, core.rgb(INK))
        pv.aim_camera(scene, STATE["impact_origin"] + Vector((0.0, 0.0, 1.45)), 930 / 66.0)
        tile = pv.load_png(pv.render(scene, _tmp("mn_impact.png"), (930, 520)))
        pv.paste(block, _sky(930, 520), 1470, y)
        pv.paste(block, tile, 1470, y)
        _frame(block, 1470, y, 930, 520)
        _label(block, "impact: mushroom.glb at scale 1.4", 1484, y + 10, 18, core.rgb(INK))
    if "fx_origin" in STATE:
        pv.aim_camera(scene, STATE["fx_origin"] + pv.screen_right() * 0.2 + Vector((0.0, 0.0, 1.15)),
                      930 / 92.0)
        tile = pv.load_png(pv.render(scene, _tmp("mn_fx.png"), (930, 440)))
        pv.paste(block, pv.canvas(930, 440, "#C9CED6"), 1470, y + 520)
        pv.paste(block, tile, 1470, y + 520)
        _frame(block, 1470, y + 520, 930, 440)
        _label(block, "fx: flame, smoke, mushroom, blob_shadow (real proportions)", 1484, y + 530,
               18, core.rgb(INK))
    return block


# --------------------------------------------------------------------------- sheets

def _save(name, blocks, width):
    path = os.path.join(core.PREVIEW_DIR, name)
    pv.save_png(path, _stack(blocks, width))
    return path


def render_full(scene, models, manifest):
    """The sheets of the full build."""
    paths = []
    rows = STATE["rows"]
    ref = STATE.get("ref_row")
    if ref is not None:
        paths.append(_save("slice_contact_sheet.png", [
            _title("Merge-a-Nuke - Toy Arsenal reference slice - game camera (yaw 45, pitch -35) - "
                   "Blender preview, no bloom", 2400),
            lineup_block(scene, [ref], manifest), staged_block(scene)], 2400))
        small = small_block(scene, [ref], manifest)
        paths.append(_save("slice_bombs_40px.png", [
            _title("Reference bombs at phone size, %d pixels per unit. Below: the same pixels 4x."
                   % int(SMALL_PPU), small.shape[1]), small], small.shape[1]))
    if rows:
        paths.append(_save("full_bombs_sheet.png", [
            _title("Every bomb built so far (%d of 100), in tier order" % sum(len(r.names) for r in rows),
                   2400), lineup_block(scene, rows, manifest)], 2400))
        small = small_block(scene, rows, manifest)
        paths.append(_save("full_bombs_40px.png", [
            _title("Every bomb at phone size, %d pixels per unit" % int(SMALL_PPU), small.shape[1]),
            small], small.shape[1]))
    kit = list(STATE["kit"])
    if kit:
        paths.append(_save("full_kit_sheet.png", [
            _title("Every model that is not a bomb (%d), each framed to its own size" % len(kit), 2400),
            kit_block(scene, kit, manifest)], 2400))
    return paths


def render_stream(scene, models, manifest, stream):
    """The sheets of a partial build, in files named after the stream."""
    paths = []
    rows = STATE["rows"]
    kit = list(STATE["kit"])
    blocks = [_title("Stream %s - %d models - game camera, Blender preview, no bloom"
                     % (stream, len(models)), 2400)]
    if rows:
        blocks.append(lineup_block(scene, rows, manifest))
    if kit:
        blocks.append(kit_block(scene, kit, manifest))
    paths.append(_save("%s_sheet.png" % stream, blocks, 2400))
    if rows:
        small = small_block(scene, rows, manifest)
        paths.append(_save("%s_40px.png" % stream, [
            _title("Stream %s at phone size, %d pixels per unit" % (stream, int(SMALL_PPU)),
                   small.shape[1]), small], small.shape[1]))
    return paths
