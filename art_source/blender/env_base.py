"""Base screen models: the launch deck (one mesh per board layout).

The numbers come from data/art_layout.json, which mirrors BaseWorld in the game:
slot i sits at Godot x = (col - (cols-1)/2) * spacing, z = (row - (rows-1)/2) * spacing,
where col = i % cols and row = i / cols; bombs stand at y = pad_top_y.
Godot (x, y, z) is Blender (x, -z, y).
"""
import math

from mn_core import (LAYOUT_JSON, MAT_GLOW, MAT_PAINT, Model, Part, darken, front,
                     lighten, load_json, mix, move, rot_z)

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
# build_deck() works for every layout in data/art_layout.json; only 2x3 is built so far.
MODELS = {
    "deck_2x3": deck(2, 3),
}
