"""Base screen props: everything around the launch deck.

Each model replaces one code-built object of scripts/base_world.gd and keeps its origin
convention, so BaseWorld places it with the numbers it already has:

  ground        the sand island; origin at the centre of its top (BaseWorld.GROUND_TOP_Y)
  dune          a low sand mound, radius 1; origin at its centre (scaled per dune)
  mesa          a rock mesa in a 1 x 1 x 1 box; origin at the box centre (scaled per mesa)
  cloud         three puffs; origin at the centre of the big puff
  apron         tarmac slab, 1 x 1 footprint, 0.12 thick; origin bottom centre (scaled x, z)
  runway        the strip (22 x 2.6), its dashes and edge lights, and the taxiway towards the
                apron; origin at the centre of the strip on the ground
  fence_panel   chain-link panel 1 long (x), 1.5 high; origin bottom centre (scaled along x)
  fence_post    post with a red beacon; origin bottom centre
  tower         guard tower; origin between the feet
  hangar        quonset hangar, door towards the camera side (Godot +Z); origin floor centre
  radar         radome with a turning dish (Spin_Dish); origin floor centre
  sign          warning sign, board facing Godot +Z (BaseWorld turns it 45 degrees)
  sell_bin      red bin with a lid; the $ coin on its front is the separate node Pulse_SellMark
  crates        three stacked crates; origin under the first crate
  sandbags      a short wall of sandbags along Godot +Z; origin under the first bag
  antenna       mast, tilted dish and a blue tip light; origin at the foot of the mast
  fuel_tank     one upright tank with its lid; origin floor centre

Godot (x, y, z) is Blender (x, -z, y): the Godot +Z side (towards the camera) is Blender -Y.
"""
import math

from mn_core import (MAT_GLOW, MAT_METAL, MAT_PAINT, Model, Part, darken, lighten, mix, move,
                     rgb, rot_x, rot_y, rot_z)
from env_base import (ROCK, ROCK_BAND, ROCK_DEEP, SAND, SAND_DARK, SAND_DEEP, SAND_LIGHT, TARMAC,
                      TARMAC_SIDE, LANE, bar, flat_trefoil, tube, wall)

STEEL = "#7A7F88"
STEEL_DARK = "#4A4F5A"
OLIVE = "#5A6B3A"
OLIVE_DARK = "#46542C"
FENCE = "#9AA0A8"
BEACON = "#FF4D3D"
HAZARD = "#FFC83D"
INK = "#1A1F2B"
CRATE = "#8A6B3A"
CRATE_DARK = "#6B4A2E"
BIN_RED = "#C0392B"
BIN_RED_DARK = "#8B2A1F"
LAMP_BLUE = "#6FA0FF"
CLOUD = "#FFFFFF"


# --------------------------------------------------------------------------- ground kit

def build_ground(scene):
    model = Model("base/ground", "prop", scene)
    body = Part("Body", gradient=0.0, sheen=0.0)
    # Island top at z = 0, 1.8 deep, a little narrower at the foot; a darker rim band.
    body.lathe([(0.0, -1.8), (19.2, -1.8), (19.7, -0.9), (20.0, -0.12), (20.0, 0.0), (0.0, 0.0)],
               [SAND_DEEP, (SAND_DEEP, SAND_DARK), (SAND_DARK, SAND), lighten(SAND, 0.04), SAND],
               segs=28, sharp=(1, 2, 3, 4))
    # A few wind ripples on the far half of the island (never under the board).
    for i, (x, y, r) in enumerate(((-11.0, 9.0, 2.2), (6.0, 13.5, 1.8), (13.5, 3.0, 1.6),
                                   (-15.0, -2.0, 1.4))):
        body.prism([(x - r, y - r * 0.35), (x + r, y - r * 0.35), (x + r * 0.8, y + r * 0.35),
                    (x - r * 0.8, y + r * 0.35)], 0.0, 0.03, SAND_LIGHT, bottom=False)
    model.add(body)
    model.meta.update(radius=20.0, top_y=0.0)
    return model


def build_dune(scene):
    model = Model("base/dune", "prop", scene)
    body = Part("Body", gradient=0.25, sheen=0.05)
    low, high = rgb(SAND_DEEP), rgb(SAND_DARK)
    body.icoball(1.0, (0.0, 0.0, 0.0), lambda d: mix(low, high, 0.35 + 0.65 * max(0.0, d.z)),
                 subdivisions=1, scale=(1.0, 1.0, 1.0))
    model.add(body)
    return model


def build_mesa(scene):
    """A layered rock mesa inside a 1 x 1 x 1 box centred on the origin."""
    model = Model("base/mesa", "prop", scene)
    body = Part("Body", gradient=0.2, sheen=0.04)
    layers = ((-0.5, -0.18, 0.50, 0.44, ROCK_DEEP), (-0.18, 0.16, 0.44, 0.36, ROCK_BAND),
              (0.16, 0.42, 0.36, 0.31, ROCK), (0.42, 0.5, 0.31, 0.29, lighten(ROCK, 0.08)))
    for z0, z1, r0, r1, col in layers:
        pts = [(-r0, -r0 * 0.9), (r0 * 0.6, -r0), (r0, -r0 * 0.2), (r0 * 0.8, r0 * 0.9),
               (-r0 * 0.4, r0), (-r0, r0 * 0.4)]
        body.prism(pts, z0, z1, darken(col, 0.06), top_color=lighten(col, 0.06), top_scale=r1 / r0,
                   bottom=z0 < -0.49)
    model.add(body)
    return model


def build_cloud(scene):
    model = Model("base/cloud", "prop", scene)
    body = Part("Body", gradient=0.0, sheen=0.0)
    white, shade = rgb(CLOUD), rgb("#DCE6F2")

    def tint(d):
        return mix(shade, white, 0.45 + 0.55 * max(0.0, d.z))

    for r, loc, sc in ((0.62, (0.0, 0.0, 0.0), (1.9, 0.75, 0.62)),
                       (0.48, (1.05, 0.05, 0.22), (1.25, 0.8, 0.85)),
                       (0.44, (-0.95, -0.05, 0.14), (1.2, 0.8, 0.8)),
                       (0.36, (0.25, 0.1, 0.42), (1.2, 0.85, 0.9))):
        body.icoball(r, loc, tint, subdivisions=1, mat=MAT_GLOW, scale=sc)
    model.add(body)
    return model


def build_apron(scene):
    model = Model("base/apron", "prop", scene)
    body = Part("Body", gradient=0.0, sheen=0.0)
    body.box((1.0, 1.0, 0.12), (0.0, 0.0, 0.06), TARMAC_SIDE, bevel=0.0, top_color=TARMAC)
    model.add(body)
    return model


def build_runway(scene):
    model = Model("base/runway", "prop", scene)
    body = Part("Body", gradient=0.0, sheen=0.0)
    body.box((22.0, 2.6, 0.08), (0.0, 0.0, 0.04), TARMAC_SIDE, bevel=0.0, top_color=TARMAC)
    # Taxiway towards the apron (Godot -Z of the strip is Blender +Y).
    body.box((2.4, 3.0, 0.08), (0.0, 2.7, 0.04), TARMAC_SIDE, bevel=0.0, top_color=TARMAC)
    # Edge lines and centre dashes.
    for y in (1.12, -1.12):
        body.poly([(-10.8, y - 0.05, 0.082), (10.8, y - 0.05, 0.082), (10.8, y + 0.05, 0.082),
                   (-10.8, y + 0.05, 0.082)], LANE)
    for i in range(5):
        x = -8.0 + 4.0 * i
        body.poly([(x - 0.8, -0.09, 0.082), (x + 0.8, -0.09, 0.082), (x + 0.8, 0.09, 0.082),
                   (x - 0.8, 0.09, 0.082)], LANE)
    # Threshold bars at both ends.
    for sx in (1.0, -1.0):
        for k in range(4):
            y = -0.9 + 0.6 * k
            x = sx * 10.3
            body.poly([(x - 0.35, y - 0.12, 0.082), (x + 0.35, y - 0.12, 0.082),
                       (x + 0.35, y + 0.12, 0.082), (x - 0.35, y + 0.12, 0.082)], LANE)
    # Edge lights on the camera side, as BaseWorld had them.
    for i in range(6):
        x = -10.0 + 4.0 * i
        body.box((0.14, 0.14, 0.14), (x, -1.5, 0.07), LAMP_BLUE, bevel=0.0, mat=MAT_GLOW)
    model.add(body)
    return model


def build_fence_panel(scene):
    """Chain-link panel 1 long along x: frame tubes, a mesh of diagonal wires."""
    model = Model("base/fence_panel", "prop", scene)
    body = Part("Body", gradient=0.1, sheen=0.1)
    frame, wire = rgb(STEEL_DARK), rgb(FENCE)
    for z in (0.05, 1.45):
        body.box((1.0, 0.07, 0.07), (0.0, 0.0, z), frame, bevel=0.0, mat=MAT_METAL)
    # Diamond mesh as thin crossing strips: reads as chain-link from the game camera.
    n = 4
    for k in range(n):
        x0 = -0.5 + k / n
        x1 = x0 + 1.0 / n
        for a, b in (((x0, 0.08), (x1, 1.42)), ((x1, 0.08), (x0, 1.42))):
            body.poly([(a[0] - 0.012, 0.0, a[1]), (a[0] + 0.012, 0.0, a[1]),
                       (b[0] + 0.012, 0.0, b[1]), (b[0] - 0.012, 0.0, b[1])], wire)
            body.poly([(b[0] - 0.012, 0.001, b[1]), (b[0] + 0.012, 0.001, b[1]),
                       (a[0] + 0.012, 0.001, a[1]), (a[0] - 0.012, 0.001, a[1])], wire)
    model.add(body)
    return model


def build_fence_post(scene):
    model = Model("base/fence_post", "prop", scene)
    body = Part("Body", gradient=0.15, sheen=0.15)
    body.box((0.16, 0.16, 0.1), (0.0, 0.0, 0.05), darken(STEEL_DARK, 0.2), bevel=0.0)
    body.box((0.13, 0.13, 1.8), (0.0, 0.0, 0.95), STEEL_DARK, bevel=0.02, mat=MAT_METAL)
    body.box((0.2, 0.2, 0.06), (0.0, 0.0, 1.87), darken(STEEL_DARK, 0.2), bevel=0.0)
    body.icoball(0.11, (0.0, 0.0, 1.99), lambda d: mix(rgb(BEACON), lighten(BEACON, 0.5), max(0.0, d.z)),
                 subdivisions=1, mat=MAT_GLOW)
    model.add(body)
    return model


# --------------------------------------------------------------------------- buildings

def build_tower(scene):
    model = Model("base/tower", "prop", scene)
    body = Part("Body", gradient=0.18, sheen=0.12)
    steel, olive = rgb(STEEL_DARK), rgb(OLIVE)
    # Four legs leaning in a little, with X braces on the two sides the camera sees.
    feet = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    tops = [(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)]
    for (fx, fy), (tx, ty) in zip(feet, tops):
        tube(body, (fx, fy, 0.0), (tx, ty, 2.6), 0.07, (darken(steel, 0.15), steel), segs=6,
             mat=MAT_METAL)
    for i in (0, 1):                         # front (Blender -Y) and right (Blender +X) faces
        a, b = (0, 1) if i == 0 else (1, 2)
        for z0, z1 in ((0.15, 1.3), (1.3, 2.45)):
            def at(p, q, z):
                t = z / 2.6
                return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z)
            bar(body, at(feet[a], tops[a], z0), at(feet[b], tops[b], z1), 0.05, 0.05, steel)
            bar(body, at(feet[b], tops[b], z0), at(feet[a], tops[a], z1), 0.05, 0.05, steel)
    # Platform, cabin with dark windows, roof and beacon.
    body.box((1.5, 1.5, 0.18), (0.0, 0.0, 2.69), darken(olive, 0.15), bevel=0.03, top_color=olive)
    body.box((1.15, 1.15, 0.62), (0.0, 0.0, 3.09), olive, bevel=0.03)
    for az, sx, sy in ((0, 0.0, -0.585), (90, 0.585, 0.0)):
        place = move(sx, sy, 3.12) @ wall(-90.0 if az == 0 else 0.0)
        body.poly([(-0.42, -0.16, 0.0), (0.42, -0.16, 0.0), (0.42, 0.18, 0.0), (-0.42, 0.18, 0.0)],
                  INK, xf=place)
    body.box((1.75, 1.75, 0.14), (0.0, 0.0, 3.47), darken(steel, 0.1), bevel=0.03,
             taper=(0.82, 0.82), top_color=steel)
    body.box((0.08, 0.08, 0.28), (0.0, 0.0, 3.68), steel, bevel=0.0)
    body.icoball(0.12, (0.0, 0.0, 3.86), lambda d: mix(rgb(BEACON), lighten(BEACON, 0.5), max(0.0, d.z)),
                 subdivisions=1, mat=MAT_GLOW)
    # Searchlight on the camera side.
    body.lathe([(0.0, 0.0), (0.11, 0.0), (0.16, 0.2), (0.0, 0.2)],
               [darken(steel, 0.2), steel, (HAZARD, MAT_GLOW)], segs=8,
               xf=move(0.0, -0.62, 2.9) @ rot_x(80.0), sharp=(1, 2))
    model.add(body)
    return model


def build_hangar(scene):
    model = Model("base/hangar", "prop", scene)
    body = Part("Body", gradient=0.2, sheen=0.1)
    olive, dark = rgb(OLIVE), rgb(OLIVE_DARK)
    hx, hy, wall_h = 3.2, 1.7, 1.6
    body.box((hx * 2, hy * 2, wall_h), (0.0, 0.0, wall_h * 0.5), dark, bevel=0.0, top_color=olive)
    # Quonset roof: an arch outline (y, z) extruded along x.
    steps = 8
    roof_pts = [(-(hy + 0.08) * math.cos(math.pi * i / steps), wall_h + 1.35 * math.sin(math.pi * i / steps))
                for i in range(steps + 1)]
    # Build the roof as quads between successive arch points.
    for i in range(len(roof_pts) - 1):
        (y0, z0), (y1, z1) = roof_pts[i], roof_pts[i + 1]
        shade = mix(darken(olive, 0.12), lighten(olive, 0.12), 0.5 + 0.5 * math.sin(math.pi * i / steps))
        body.poly([(-hx - 0.1, y0, z0), (-hx - 0.1, y1, z1), (hx + 0.1, y1, z1), (hx + 0.1, y0, z0)]
                  if y1 > y0 else
                  [(hx + 0.1, y0, z0), (hx + 0.1, y1, z1), (-hx - 0.1, y1, z1), (-hx - 0.1, y0, z0)],
                  shade)
    # Gable ends of the arch.
    for sx in (1.0, -1.0):
        pts = [(sx * (hx + 0.1), y, z) for y, z in roof_pts]
        body.poly(pts if sx > 0 else pts[::-1], darken(olive, 0.05))
    # Ribs along the roof.
    for x in (-2.4, -0.8, 0.8, 2.4):
        for i in range(len(roof_pts) - 1):
            (y0, z0), (y1, z1) = roof_pts[i], roof_pts[i + 1]
            bar(body, (x, y0 * 1.02, z0 + 0.02), (x, y1 * 1.02, z1 + 0.02), 0.07, 0.04, dark)
    # Big door on the camera side (Blender -Y), hazard stripe above it.
    place = move(0.0, -hy - 0.01, 0.0) @ wall(-90.0)
    body.poly([(-1.5, 0.0, 0.0), (1.5, 0.0, 0.0), (1.5, 1.9, 0.0), (-1.5, 1.9, 0.0)], "#2F3640", xf=place)
    for k in range(5):
        x = -1.5 + 0.6 * k + 0.3
        body.poly([(x - 0.01, 0.05, 0.002), (x + 0.01, 0.05, 0.002), (x + 0.01, 1.85, 0.002),
                   (x - 0.01, 1.85, 0.002)], "#454D59", xf=place)
    body.poly([(-1.6, 1.95, 0.0), (1.6, 1.95, 0.0), (1.6, 2.1, 0.0), (-1.6, 2.1, 0.0)], HAZARD, xf=place)
    flat_trefoil(body, place @ move(2.35, 1.0, 0.002), 0.42, HAZARD)
    model.add(body)
    return model


def build_radar(scene):
    model = Model("base/radar", "prop", scene)
    body = Part("Body", gradient=0.18, sheen=0.2)
    steel, dome = rgb(STEEL_DARK), rgb("#C8CED8")
    body.lathe([(0.0, 0.0), (1.1, 0.0), (0.92, 0.7), (0.0, 0.7)],
               [darken(steel, 0.2), (darken(steel, 0.1), steel), steel], segs=10, sharp=(1, 2))
    body.box((0.5, 0.06, 0.24), (0.0, -1.02, 0.36), HAZARD, bevel=0.0, mat=MAT_GLOW)
    # Radome, then the mast the dish turns on.
    dome_pts = [(0.0, 0.7), (1.0, 0.7)]
    for i in range(1, 5):
        a = math.pi * 0.5 * i / 4
        dome_pts.append((1.0 * math.cos(a), 0.7 + 0.95 * math.sin(a)))
    body.lathe(dome_pts, [darken(dome, 0.2)] + [mix(dome, lighten(dome, 0.15), i / 4) for i in range(4)],
               segs=12, sharp=(1,))
    body.lathe([(0.0, 1.62), (0.09, 1.62), (0.07, 2.18), (0.0, 2.18)], [steel, steel, steel], segs=6,
               sharp=(1, 2))
    dish = Part("Spin_Dish", gradient=0.1, sheen=0.25)
    # A shallow bowl facing sideways, on a short arm.
    place = move(0.0, 0.0, 2.25) @ rot_y(-70.0)
    dish.lathe([(0.0, 0.0), (0.28, 0.02), (0.55, 0.1), (0.72, 0.24), (0.66, 0.26), (0.5, 0.15),
                (0.0, 0.08)],
               [lighten(dome, 0.1), dome, darken(dome, 0.1), steel, darken(dome, 0.15),
                darken(dome, 0.25)], segs=12, mat=MAT_METAL, xf=place, sharp=(3, 4))
    dish.box((0.06, 0.06, 0.36), (0.0, 0.0, 0.18), steel, bevel=0.0, mat=MAT_METAL, xf=place)
    model.add(body)
    model.add_moving(dish, (0.0, 0.0, 2.25), axis=(0.0, 0.0, 1.0), speed=0.8)
    return model


def build_sign(scene):
    model = Model("base/sign", "prop", scene)
    body = Part("Body", gradient=0.12, sheen=0.12)
    steel = rgb(STEEL_DARK)
    for x in (-0.45, 0.45):
        body.box((0.09, 0.09, 1.1), (x, 0.0, 0.55), steel, bevel=0.0, mat=MAT_METAL)
    body.box((1.46, 0.07, 0.96), (0.0, 0.0, 1.35), INK, bevel=0.02)
    place = move(0.0, -0.04, 1.35) @ wall(-90.0)
    body.poly([(-0.68, -0.43, 0.0), (0.68, -0.43, 0.0), (0.68, 0.43, 0.0), (-0.68, 0.43, 0.0)],
              HAZARD, xf=place)
    flat_trefoil(body, place @ move(-0.36, 0.0, 0.003), 0.3, INK)
    for y, w in ((0.17, 0.5), (0.0, 0.36), (-0.17, 0.44)):
        body.poly([(0.0, y - 0.045, 0.003), (w, y - 0.045, 0.003), (w, y + 0.045, 0.003),
                   (0.0, y + 0.045, 0.003)], INK, xf=place)
    model.add(body)
    return model


def build_sell_bin(scene):
    model = Model("base/sell_bin", "prop", scene)
    body = Part("Body", gradient=0.2, sheen=0.25)
    red, dark = rgb(BIN_RED), rgb(BIN_RED_DARK)
    body.box((1.5, 1.2, 1.0), (0.0, 0.0, 0.55), dark, bevel=0.05, taper=(1.04, 1.04), top_color=red)
    body.box((1.58, 1.28, 0.1), (0.0, 0.0, 0.07), darken(dark, 0.3), bevel=0.02)
    # Vertical ribs on the front and side.
    for x in (-0.45, 0.45):
        body.box((0.08, 0.04, 0.82), (x, -0.62, 0.56), red, bevel=0.0)
    # Lid, tilted open a little towards the back.
    body.box((1.7, 1.36, 0.12), (0.0, 0.0, 0.0), dark, bevel=0.03, top_color=red,
             xf=move(0.0, 0.05, 1.12) @ rot_x(-10.0))
    body.box((0.5, 0.1, 0.06), (0.0, -0.66, 0.0), darken(dark, 0.3), bevel=0.0,
             xf=move(0.0, 0.05, 1.12) @ rot_x(-10.0))
    model.add(body)
    # The $ coin: its own node (Pulse_SellMark), so BaseWorld can find it and let it pulse.
    mark = Part("Pulse_SellMark", gradient=0.0, sheen=0.0)
    coin = move(0.0, -0.64, 0.56) @ rot_x(90.0)
    mark.lathe([(0.0, 0.0), (0.34, 0.0), (0.34, 0.05), (0.0, 0.05)],
               [darken(HAZARD, 0.25), lighten(HAZARD, 0.1), HAZARD], segs=16, mat=MAT_GLOW, xf=coin,
               sharp=(1, 2))
    face = move(0.0, -0.695, 0.56) @ wall(-90.0)
    ink = rgb("#7A4A00")
    # A chunky $: an S of three bars and two half-height posts, and the vertical stroke.
    for y in (0.17, 0.0, -0.17):
        mark.poly([(-0.13, y - 0.035, 0.0), (0.13, y - 0.035, 0.0), (0.13, y + 0.035, 0.0),
                   (-0.13, y + 0.035, 0.0)], ink, mat=MAT_GLOW, xf=face)
    mark.poly([(-0.13, 0.0, 0.0), (-0.065, 0.0, 0.0), (-0.065, 0.17, 0.0), (-0.13, 0.17, 0.0)], ink,
              mat=MAT_GLOW, xf=face)
    mark.poly([(0.065, -0.17, 0.0), (0.13, -0.17, 0.0), (0.13, 0.0, 0.0), (0.065, 0.0, 0.0)], ink,
              mat=MAT_GLOW, xf=face)
    mark.poly([(-0.025, -0.25, 0.001), (0.025, -0.25, 0.001), (0.025, 0.25, 0.001), (-0.025, 0.25, 0.001)],
              ink, mat=MAT_GLOW, xf=face)
    model.add_moving(mark, (0.0, -0.64, 0.56))
    model.marker("Mk_Label", (0.0, 0.0, 1.9))
    return model


# --------------------------------------------------------------------------- small props

def build_crates(scene):
    model = Model("base/crates", "prop", scene)
    body = Part("Body", gradient=0.2, sheen=0.08)
    for i in range(3):
        h = 0.55 + 0.12 * i
        col = rgb(CRATE if i % 2 == 0 else CRATE_DARK)
        xf = move(0.2 * i, -0.15 * i, 0.0) @ rot_z(-12.0 * i)
        body.box((0.7, 0.7, h), (0.0, 0.0, h * 0.5), darken(col, 0.08), bevel=0.02,
                 top_color=lighten(col, 0.1), xf=xf)
        # Plank bands on the two faces the camera sees.
        for z in (0.08, h - 0.08):
            body.box((0.72, 0.72, 0.06), (0.0, 0.0, z), darken(col, 0.25), bevel=0.0, xf=xf)
    model.add(body)
    return model


def build_sandbags(scene):
    model = Model("base/sandbags", "prop", scene)
    body = Part("Body", gradient=0.25, sheen=0.05)
    tones = (rgb("#B89B6E"), rgb("#A88B60"))
    # Four bags along Godot +Z (Blender -Y), three more on top.
    for j in range(4):
        body.box((1.1, 0.42, 0.3), (0.0, -0.46 * j, 0.15), tones[j % 2], bevel=0.1, smooth=True)
    for j in range(3):
        body.box((1.0, 0.4, 0.26), (0.05, -0.23 - 0.46 * j, 0.42), tones[(j + 1) % 2], bevel=0.09,
                 smooth=True)
    model.add(body)
    return model


def build_antenna(scene):
    model = Model("base/antenna", "prop", scene)
    body = Part("Body", gradient=0.15, sheen=0.2)
    steel = rgb(STEEL)
    body.box((0.4, 0.4, 0.12), (0.0, 0.0, 0.06), STEEL_DARK, bevel=0.02)
    tube(body, (0.0, 0.0, 0.1), (0.0, 0.0, 2.35), 0.06, (darken(steel, 0.2), steel), segs=6,
         mat=MAT_METAL)
    place = move(0.0, 0.0, 2.35) @ rot_x(72.0)
    body.lathe([(0.0, -0.06), (0.4, -0.02), (0.82, 0.14), (0.9, 0.2), (0.0, 0.04)],
               [lighten(steel, 0.15), steel, darken(steel, 0.1), darken(steel, 0.3)], segs=12,
               mat=MAT_METAL, xf=place, sharp=(2, 3))
    body.icoball(0.15, (0.0, 0.0, 2.9), lambda d: mix(rgb(LAMP_BLUE), lighten(LAMP_BLUE, 0.6), max(0.0, d.z)),
                 subdivisions=1, mat=MAT_GLOW)
    tube(body, (0.0, 0.0, 2.35), (0.0, 0.0, 2.78), 0.025, steel, segs=4, mat=MAT_METAL)
    model.add(body)
    return model


def build_fuel_tank(scene):
    model = Model("base/fuel_tank", "prop", scene)
    body = Part("Body", gradient=0.2, sheen=0.25)
    steel = rgb(STEEL)
    body.lathe([(0.0, 0.0), (0.74, 0.0), (0.74, 0.08), (0.7, 0.1), (0.7, 0.55), (0.71, 0.55),
                (0.71, 0.75), (0.7, 0.75), (0.7, 1.6), (0.76, 1.62), (0.76, 1.72), (0.0, 1.76)],
               [darken(steel, 0.3), darken(steel, 0.3), darken(steel, 0.1), (darken(steel, 0.08), steel),
                HAZARD, HAZARD, HAZARD, (steel, lighten(steel, 0.1)), CRATE_DARK, CRATE_DARK, CRATE_DARK],
               segs=12, mat=MAT_METAL, sharp=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10))
    # Ladder on the camera side.
    for x in (-0.12, 0.12):
        bar(body, (x, -0.72, 0.1), (x, -0.72, 1.62), 0.03, 0.03, STEEL_DARK)
    for k in range(6):
        z = 0.3 + 0.24 * k
        bar(body, (-0.12, -0.72, z), (0.12, -0.72, z), 0.025, 0.025, STEEL_DARK)
    model.add(body)
    return model


MODELS = {
    "ground": build_ground,
    "dune": build_dune,
    "mesa": build_mesa,
    "cloud": build_cloud,
    "apron": build_apron,
    "runway": build_runway,
    "fence_panel": build_fence_panel,
    "fence_post": build_fence_post,
    "tower": build_tower,
    "hangar": build_hangar,
    "radar": build_radar,
    "sign": build_sign,
    "sell_bin": build_sell_bin,
    "crates": build_crates,
    "sandbags": build_sandbags,
    "antenna": build_antenna,
    "fuel_tank": build_fuel_tank,
}
