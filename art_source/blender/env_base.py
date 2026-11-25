"""Base screen models: the launch decks (one mesh per board layout) and the ground kit
(sand island with its dunes, the tarmac apron of every board, the mesa).

The numbers come from data/art_layout.json, which mirrors BaseWorld in the game:
slot i sits at Godot x = (col - (cols-1)/2) * spacing, z = (row - (rows-1)/2) * spacing,
where col = i % cols and row = i / cols; bombs stand at y = pad_top_y.
Godot (x, y, z) is Blender (x, -z, y).

The props of the base (fence, tower, hangar, radar, runway, sign, sell bin, clouds, ...) are
in env_base_props.py, which also uses the helpers at the top of this file.
"""
import math

from mathutils import Matrix, Vector

from mn_core import (LAYOUT_JSON, MAT_GLOW, MAT_PAINT, Model, Part, darken, front,
                     lighten, load_json, mix, move, rot_x, rot_z)

# BaseWorld.GROUND_TOP_Y: the top of the sand island, where every ground prop stands.
# (Not in data/art_layout.json yet; the game script holds the same constant.)
GROUND_Y = -1.9
# BaseWorld._build_props: the apron is this much wider than the deck slab on every side.
APRON_MARGIN = 2.0

CONCRETE = "#7B8088"
CONCRETE_ALT = "#737984"
FRAME = "#5A606B"
STEEL = "#4A505C"
STEEL_DARK = "#343944"
FOOT = "#2A2E37"
HAZARD_DARK = "#1E222B"
HAZARD = "#FFC83D"
PAD_SIDE = "#8A8F99"
PAD_FLOOR = "#59616F"


SAND = "#D6BF96"
SAND_DARK = "#B89B6E"
SAND_DEEP = "#9C8259"
SAND_LIGHT = "#E6D3AC"
TARMAC = "#3A3F47"
TARMAC_SIDE = "#2A2E35"
LANE = "#D8DEE8"
ROCK = "#C8A97E"
ROCK_BAND = "#B98A5E"
ROCK_DEEP = "#A8754C"


# --------------------------------------------------------------------------- helpers
# Small building blocks shared with env_base_props.py. They only wrap Part calls.

def face_to(part, points, toward, color, mat=MAT_PAINT, xf=None, bake=None):
    """One flat face from 3D points whose front looks along `toward`. The order of the
    points is put right for you, so a face can never come out inside-out."""
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(points)):
        a, b = Vector(points[i]), Vector(points[(i + 1) % len(points)])
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(toward)) < 0.0:
        points = points[::-1]
    return part.poly(points, color, mat=mat, xf=xf, bake=bake)


def _aim(p0, p1):
    """Matrix that puts local z = 0 at p0 and local +Z along p0 -> p1, and the distance."""
    d = Vector(p1) - Vector(p0)
    return Matrix.Translation(Vector(p0)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), d.length


def tube(part, p0, p1, radius, color, segs=6, radius_end=None, mat=MAT_PAINT, caps=(False, False),
         xf=None):
    """Round bar from p0 to p1 (legs, masts, pipes). color may be a (start, end) pair.
    caps closes the start and the end."""
    place, length = _aim(p0, p1)
    if xf is not None:
        place = xf @ place
    r1 = radius if radius_end is None else radius_end
    pair = isinstance(color, tuple) and len(color) == 2 and not isinstance(color[0], float)
    c0, c1 = color if pair else (color, color)
    pts, rows = [(radius, 0.0), (r1, length)], [(c0, c1)]
    if caps[0]:
        pts.insert(0, (0.0, 0.0))
        rows.insert(0, c0)
    if caps[1]:
        pts.append((0.0, length))
        rows.append(c1)
    part.lathe(pts, rows, segs=segs, mat=mat, xf=place, sharp=tuple(range(len(pts))))


def bar(part, p0, p1, width, depth, color, mat=MAT_PAINT, bevel=0.0, xf=None):
    """Square bar from p0 to p1. For a level bar, width is its thickness seen from above
    and depth its height."""
    place, length = _aim(p0, p1)
    if xf is not None:
        place = xf @ place
    part.box((width, depth, length), (0.0, 0.0, length * 0.5), color, bevel=bevel, mat=mat, xf=place)


def wall(az_deg):
    """Matrix for drawing on an upright wall whose outside looks along azimuth az_deg:
    local x runs to the right and local y up as a viewer in front of the wall sees them,
    local z points out of the wall."""
    return rot_z(az_deg + 90.0) @ rot_x(90.0)


def frame_walls(part, hx, hy, thick, z0, z1, outer, top, inner, xf=None):
    """Rectangular collar (parapet, bin rim): outer faces, a flat top ring, inner faces."""
    out = [(hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)]
    ins = [(hx - thick, -hy + thick), (hx - thick, hy - thick), (-hx + thick, hy - thick),
           (-hx + thick, -hy + thick)]
    for i in range(4):
        j = (i + 1) % 4
        mid = Vector(((out[i][0] + out[j][0]) * 0.5, (out[i][1] + out[j][1]) * 0.5, 0.0))
        face_to(part, [(out[i][0], out[i][1], z0), (out[j][0], out[j][1], z0),
                       (out[j][0], out[j][1], z1), (out[i][0], out[i][1], z1)], mid, outer, xf=xf)
        face_to(part, [(out[i][0], out[i][1], z1), (out[j][0], out[j][1], z1),
                       (ins[j][0], ins[j][1], z1), (ins[i][0], ins[i][1], z1)], (0.0, 0.0, 1.0), top,
                xf=xf)
        face_to(part, [(ins[i][0], ins[i][1], z0), (ins[j][0], ins[j][1], z0),
                       (ins[j][0], ins[j][1], z1), (ins[i][0], ins[i][1], z1)], -mid, inner, xf=xf)


def flat_trefoil(part, place, radius, color, mat=MAT_PAINT, steps=3):
    """Radiation emblem on a flat face (one blade points down, as on the store icon).
    place maps local (x right, y up) onto the face, for example move(...) @ wall(az)."""
    r_in = radius * 0.30
    for centre in (30.0, 150.0, 270.0):
        for i in range(steps):
            a0 = math.radians(centre - 30.0 + 60.0 * i / steps)
            a1 = math.radians(centre - 30.0 + 60.0 * (i + 1) / steps)
            part.poly([(r_in * math.cos(a0), r_in * math.sin(a0), 0.0),
                       (radius * math.cos(a0), radius * math.sin(a0), 0.0),
                       (radius * math.cos(a1), radius * math.sin(a1), 0.0),
                       (r_in * math.cos(a1), r_in * math.sin(a1), 0.0)], color, mat=mat, xf=place)
    hub = radius * 0.19
    part.poly([(hub * math.cos(math.tau * i / 6), hub * math.sin(math.tau * i / 6), 0.0)
               for i in range(6)], color, mat=mat, xf=place)


def slot_positions(cols, rows, spacing):
    """Blender (x, y) of every slot, in the game's slot order."""
    out = []
    for i in range(cols * rows):
        col, row = i % cols, i // cols
        x = (col - (cols - 1) * 0.5) * spacing
        z_godot = (row - (rows - 1) * 0.5) * spacing
        out.append((x, -z_godot))
    return out


def _octagon(hx, hy, cut):
    return [(hx - cut, -hy), (hx, -hy + cut), (hx, hy - cut), (hx - cut, hy),
            (-hx + cut, hy), (-hx, hy - cut), (-hx, -hy + cut), (-hx + cut, -hy)]


def _hazard_stripes(part, poly, z_lo, z_hi, period=0.64, width=0.32, slant=0.34, lift=0.012):
    """Yellow slanted stripes on the outside of every side of a polygon (seen from above,
    counter-clockwise). They sit a hair in front of the dark band behind them."""
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        length = math.hypot(x1 - x0, y1 - y0)
        tx, ty = (x1 - x0) / length, (y1 - y0) / length
        nx, ny = ty, -tx                                # outwards for a counter-clockwise polygon
        count = int((length - slant - 0.16) // period)
        if count < 1:
            continue
        start = (length - (count * period - (period - width) + slant)) * 0.5
        for k in range(count):
            s = start + k * period
            corners = [(s, z_lo), (s + width, z_lo), (s + width + slant, z_hi), (s + slant, z_hi)]
            part.poly([(x0 + tx * a + nx * lift, y0 + ty * a + ny * lift, z) for a, z in corners],
                      HAZARD, mat=MAT_PAINT)


def _pad(part, x, y, pad_top, radius, inner, segs=16):
    """Round launch pad: concrete plinth, raised yellow ring, dark floor with a yellow plus.
    The floor is at pad_top, where the game puts the bombs."""
    lip = pad_top + 0.028
    pts = [(radius, 0.03), (radius - 0.06, pad_top - 0.03), (radius - 0.10, lip),
           (inner + 0.045, lip), (inner, pad_top), (0.0, pad_top)]
    rows = [(darken(PAD_SIDE, 0.12), PAD_SIDE), lighten(PAD_SIDE, 0.1), (HAZARD, MAT_GLOW),
            darken(HAZARD, 0.3), (PAD_FLOOR, lighten(PAD_FLOOR, 0.06))]
    part.lathe(pts, rows, segs=segs, xf=move(x, y, 0.0), sharp=(1, 2, 3, 4))
    # Plus sign, turned so that it stands upright on screen. A hair above the floor.
    a, b = 0.30, 0.075
    plus = [(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b),
            (-a, b), (-a, -b), (-b, -b)]
    xf = move(x, y, pad_top + 0.008) @ rot_z(front())
    part.poly([(px, py, 0.0) for px, py in plus], HAZARD, mat=MAT_GLOW, xf=xf)


def build_deck(scene, cols, rows):
    """Launch deck for a cols x rows board: chamfered steel and concrete slab with a
    hazard-stripe rim, one round pad per slot. Origin: centre of the board, deck top at 0."""
    layout = load_json(LAYOUT_JSON)["board"]
    spacing, margin = layout["slot_spacing"], layout["slab_margin"]
    thick, pad_top = layout["slab_thickness"], layout["pad_top_y"]
    model = Model("base/deck_%dx%d" % (cols, rows), "deck", scene)
    part = Part("Body", gradient=0.22, sheen=0.08)
    hx = cols * spacing * 0.5 + margin
    hy = rows * spacing * 0.5 + margin
    cut = 0.6
    outer = _octagon(hx, hy, cut)
    # Slab, from the top down: chamfered top plate, steel band, hazard band, body, foot.
    part.prism(_octagon(hx, hy, cut), -0.10, 0.0, lighten(FRAME, 0.06), top_color=FRAME,
               top_scale=1.0 - 0.10 / hx, bottom=False)
    part.prism(outer, -0.34, -0.10, mix(STEEL, FRAME, 0.5), bottom=False)
    part.prism(outer, -0.74, -0.34, HAZARD_DARK, bottom=False)
    _hazard_stripes(part, outer, -0.71, -0.37)
    part.prism(_octagon(hx - 0.07, hy - 0.07, cut - 0.03), -(thick - 0.18), -0.74, STEEL,
               bottom=False)
    part.prism(_octagon(hx + 0.06, hy + 0.06, cut + 0.02), -(thick + 0.04), -(thick - 0.18), FOOT,
               top_color=STEEL_DARK)
    # Raised concrete field under the pads, laid in two tones of slab.
    fx = cols * spacing * 0.5 + 0.52
    fy = rows * spacing * 0.5 + 0.52
    part.prism(_octagon(fx, fy, 0.3), 0.0, 0.035, darken(CONCRETE, 0.12), top_color=CONCRETE,
               top_scale=1.0 - 0.03 / fx, bottom=False)
    slots = slot_positions(cols, rows, spacing)
    half = spacing * 0.5
    for i, (x, y) in enumerate(slots):
        if (i % cols + i // cols) % 2 == 1:
            part.poly([(x - half, y - half, 0.041), (x + half, y - half, 0.041),
                       (x + half, y + half, 0.041), (x - half, y + half, 0.041)], CONCRETE_ALT)
    # Large boards get 12-sided pads and plain lamp blocks, to stay inside the budget.
    big = cols * rows > 8
    for i, (x, y) in enumerate(slots):
        _pad(part, x, y, pad_top, layout["pad_radius"], layout["pad_inner_radius"],
             segs=12 if big else 16)
        model.marker("Mk_Slot%d" % i, (x, y, pad_top))
    # Corner lamps on the frame.
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            part.box((0.26, 0.26, 0.10), (sx * (hx - 0.42), sy * (hy - 0.42), 0.05),
                     STEEL_DARK, bevel=0.0 if big else 0.03)
            part.box((0.15, 0.15, 0.07), (sx * (hx - 0.42), sy * (hy - 0.42), 0.125), HAZARD,
                     bevel=0.0 if big else 0.025, mat=MAT_GLOW)
    model.add(part)
    model.meta.update(cols=cols, rows=rows, slot_spacing=spacing, pad_top_y=pad_top,
                      slab=[round(hx * 2, 3), round(thick + 0.04, 3), round(hy * 2, 3)])
    return model


def deck(cols, rows):
    """A MODELS entry for one board layout: "deck_2x4": deck(2, 4)."""
    return lambda scene: build_deck(scene, cols, rows)


# The table build_assets.py looks for: file name (without folder) -> builder.
# One deck per board layout of data/art_layout.json (the Grid Size upgrade walks through them).
MODELS = {
    "deck_2x3": deck(2, 3),
    "deck_2x4": deck(2, 4),
    "deck_2x5": deck(2, 5),
    "deck_3x4": deck(3, 4),
    "deck_2x7": deck(2, 7),
    "deck_4x4": deck(4, 4),
}
