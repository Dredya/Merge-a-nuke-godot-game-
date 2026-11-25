"""Raid screen models: the enemy targets (toy dioramas, one merged mesh each).

A target stands where RaidWorld puts "EnemyTarget": origin at the centre of its plot,
ground surface at y = 0.06, nothing below y = -0.52. Tall things stand at the back (away
from the camera) so they hide nothing. Red marks the enemy on every target.

The targets are the rungs of a ladder, and each rung shows the one before it in small:
  village   four huts on a grass block (6 x 6)
  city      towers of glass around a plaza, a few village huts in its park (7 x 7)
  country   a relief map: coast, mountains, a river, three small cities (7 x 7)
  planet    a turning globe whose largest continent has the country's coastline
  galaxy    a turning spiral with a small ringed planet in one arm
target_base is the generic enemy base: a rival launch site with a bullseye on its yard.

What the game needs from each target is in its markers (all in the manifest):
  Mk_Fx      where the mushroom cloud stands
  Mk_Impact  where the missile's nose should arrive and the flash appears. Every target
             is built so that RaidWorld.ARC_END (0.3 left of the centre, 1.6 up) is a
             good place for it, so the old constant still works
  Mk_Ring    centre of the shockwave ring; its height is RaidWorld.impact_ring_y
"""
import math

from mn_core import (BAKE_RAW, MAT_GLOW, MAT_PAINT, Model, Part, az_vec, darken, front, lighten,
                     mix, move, rot_x, rot_y, rot_z)

GRASS = "#7CB85C"
GRASS_DARK = "#5E8F43"
EARTH = "#8A6A48"
DIRT = "#C2A070"
WALL = "#EAD3A2"
WALL_DARK = "#C9AC78"
ROOF = "#D2452F"
ROOF_DARK = "#A8321F"
WOOD = "#7A5232"
LEAF = "#3E8E4E"
LEAF_LIGHT = "#5DAA52"
STONE = "#9AA0A8"
WATER = "#4FA8D8"
ENEMY_RED = "#E5392B"
WINDOW = "#FFD45A"
GROUND_Z = 0.06


def _hut(part, x, y, size, height, door_az):
    """Chunky hut: cream walls, a red hip roof with an overhang, a door and a lit window."""
    part.box((size, size, height), (x, y, GROUND_Z + height * 0.5), WALL, bevel=0.06,
             top_color=WALL_DARK)
    h = size * 0.5 + 0.17
    roof = [(-h, -h), (h, -h), (h, h), (-h, h)]
    z0 = GROUND_Z + height - 0.04
    part.prism(roof, z0, z0 + 0.10, ROOF_DARK, xf=move(x, y, 0.0), bottom=True)
    part.prism(roof, z0 + 0.10, z0 + 0.10 + size * 0.62, ROOF, xf=move(x, y, 0.0),
               top_color=lighten(ROOF, 0.2), top_scale=0.16, bottom=False)
    place = move(x, y, 0.0) @ rot_z(door_az)
    reach = size * 0.5 + 0.01
    part.box((0.05, 0.26, 0.44), (reach, 0.0, GROUND_Z + 0.22), WOOD, bevel=0.015, xf=place)
    # The window goes on the other wall the camera sees.
    side = move(x, y, 0.0) @ rot_z(door_az - 90.0 if door_az > front() else door_az + 90.0)
    part.box((0.05, 0.26, 0.24), (reach, 0.0, GROUND_Z + height * 0.58), WINDOW, bevel=0.015,
             mat=MAT_GLOW, xf=side)


def _tree(part, x, y, scale=1.0):
    trunk_h = 0.42 * scale
    part.lathe([(0.11 * scale, GROUND_Z), (0.08 * scale, GROUND_Z + trunk_h + 0.1)], [WOOD],
               segs=6, xf=move(x, y, 0.0))
    lump = (1.0, 0.9, 1.07, 0.94)

    def wobble(seg, row):
        return lump[(seg + row) % 4]

    part.ball(0.50 * scale, (x, y, GROUND_Z + trunk_h + 0.40 * scale), None, segs=8, rings=5,
              scale=(1.0, 1.0, 0.92), wobble=wobble,
              rows=[darken(LEAF, 0.25), (darken(LEAF, 0.15), LEAF), (LEAF, LEAF_LIGHT),
                    (LEAF_LIGHT, lighten(LEAF_LIGHT, 0.12)), lighten(LEAF_LIGHT, 0.2)])
    part.ball(0.30 * scale, (x + 0.24 * scale, y - 0.24 * scale, GROUND_Z + trunk_h + 0.18 * scale),
              None, segs=6, rings=4,
              rows=[darken(LEAF, 0.2), (LEAF, LEAF_LIGHT), LEAF_LIGHT, lighten(LEAF_LIGHT, 0.15)])


def build_target_village(scene):
    """Raid target 0: a toy village on a grass block. Four red-roofed huts, a well, trees,
    hay bales, a red enemy flag, and a windmill whose sails turn (Spin_Blades)."""
    model = Model("raid/target_village", "raid_target", scene)
    part = Part("Body", gradient=0.12, sheen=0.1)
    # Ground block: a grass slab that overhangs a block of earth, rounded edges.
    part.box((5.84, 5.84, 0.42), (0.0, 0.0, GROUND_Z - 0.37), EARTH, bevel=0.08)
    part.box((6.0, 6.0, 0.20), (0.0, 0.0, GROUND_Z - 0.10), GRASS_DARK, bevel=0.06,
             top_color=GRASS)
    # Dirt paths in a cross and a round square in the middle, a hair above the grass.
    lift = GROUND_Z + 0.008
    part.poly([(-0.42, -2.9, lift), (0.42, -2.9, lift), (0.42, 2.9, lift), (-0.42, 2.9, lift)], DIRT)
    part.poly([(-2.9, -0.42, lift + 0.002), (2.9, -0.42, lift + 0.002), (2.9, 0.42, lift + 0.002),
               (-2.9, 0.42, lift + 0.002)], DIRT)
    part.lathe([(1.0, lift + 0.004), (0.0, lift + 0.004)], [lighten(DIRT, 0.08)], segs=12)

    # Huts. Doors face the camera side (+x or -y in Blender).
    _hut(part, 1.75, 1.65, 1.15, 0.80, 0.0)       # right
    _hut(part, -1.70, -1.75, 1.15, 0.80, -90.0)   # left
    _hut(part, 1.80, -1.75, 1.0, 0.66, 0.0)       # front, small
    _hut(part, -0.30, 2.05, 0.95, 0.70, -90.0)    # back, small

    # Well in the middle of the square.
    part.lathe([(0.40, GROUND_Z), (0.40, GROUND_Z + 0.34), (0.29, GROUND_Z + 0.34),
                (0.29, GROUND_Z + 0.22), (0.0, GROUND_Z + 0.22)],
               [STONE, lighten(STONE, 0.12), darken(STONE, 0.25), WATER], segs=10, sharp=(1, 2, 3))
    for side in (1.0, -1.0):
        part.box((0.07, 0.07, 0.62), (side * 0.34, 0.0, GROUND_Z + 0.55), WOOD, bevel=0.015,
                 xf=rot_z(front(90.0)))
    part.prism([(-0.52, -0.3), (0.52, -0.3), (0.52, 0.3), (-0.52, 0.3)], GROUND_Z + 0.84,
               GROUND_Z + 1.10, ROOF, xf=rot_z(front(90.0)), top_scale=0.3,
               top_color=lighten(ROOF, 0.2))

    # Trees, hay bales, a short fence.
    _tree(part, -2.35, 0.25, 1.0)
    _tree(part, 0.85, 2.45, 0.9)
    _tree(part, -0.35, -2.40, 0.85)
    _tree(part, 2.45, 0.15, 0.8)
    for hx, hy in ((0.95, -1.15), (1.25, -0.80)):
        part.lathe([(0.0, 0.0), (0.2, 0.0), (0.2, 0.3), (0.0, 0.3)], ["#D9A93A", "#E8BE55", "#F2D06A"],
                   segs=8, xf=move(hx, hy, GROUND_Z + 0.2) @ rot_z(front(90.0)) @ rot_y(90.0)
                   @ move(0.0, 0.0, -0.15), sharp=(1, 2))
    for k in range(4):
        part.box((0.09, 0.09, 0.34), (-2.72, -2.8 + 0.45 * k, GROUND_Z + 0.17), WOOD, bevel=0.02)
    part.box((0.06, 1.5, 0.07), (-2.72, -2.125, GROUND_Z + 0.24), lighten(WOOD, 0.1), bevel=0.015)

    # Red enemy flag at the right-hand corner.
    fx_, fy_ = 2.5, 2.5
    part.lathe([(0.05, GROUND_Z), (0.04, GROUND_Z + 1.85), (0.0, GROUND_Z + 1.9)], [STONE, STONE],
               segs=6, xf=move(fx_, fy_, 0.0))
    part.slab([(0.03, 1.30), (0.62, 1.42), (0.03, 1.80)], 0.025, ENEMY_RED,
              xf=move(fx_, fy_, GROUND_Z) @ rot_z(front(90.0)), top_color=lighten(ENEMY_RED, 0.1))

    # Windmill at the back: stone tower, red cap. The sails are the moving part.
    mx, my = -1.85, 1.85
    part.lathe([(0.56, GROUND_Z), (0.40, GROUND_Z + 1.30), (0.50, GROUND_Z + 1.30),
                (0.44, GROUND_Z + 1.42), (0.0, GROUND_Z + 1.86)],
               [(WALL_DARK, lighten(WALL, 0.1)), ROOF_DARK, ROOF, (ROOF, lighten(ROOF, 0.2))],
               segs=8, xf=move(mx, my, 0.0), sharp=(1, 2, 3))
    part.box((0.05, 0.24, 0.36), (0.50, 0.0, GROUND_Z + 0.2), WOOD, bevel=0.015,
             xf=move(mx, my, 0.0) @ rot_z(front()))
    model.add(part)

    hub_z = GROUND_Z + 1.12
    hub = az_vec(front(), 0.52) + move(mx, my, hub_z).to_translation()
    sails = Part("Spin_Blades", gradient=0.0, sheen=0.1)
    # Local axes of the sails: x to the right on screen, y away from the camera, z up.
    xf = move(*hub) @ rot_z(front(90.0))
    for k in range(4):
        turn = xf @ rot_y(22.0 + 90.0 * k)
        sails.box((0.95, 0.05, 0.06), (0.47, 0.0, 0.0), WOOD, bevel=0.015, xf=turn)
        sails.box((0.62, 0.035, 0.24), (0.60, 0.0, 0.13), lighten(WALL, 0.25), bevel=0.012, xf=turn)
    sails.ball(0.11, (0.0, 0.0, 0.0), ENEMY_RED, segs=6, rings=3, xf=xf)
    axis = az_vec(front(180.0))
    model.add_moving(sails, tuple(hub), axis=tuple(axis), speed=0.9)
    model.marker("Mk_Fx", (0.0, 0.0, GROUND_Z))
    model.meta.update(target_index=0, footprint=6.0, ground_y=GROUND_Z)
    return model


CONCRETE = "#7B8088"
CONCRETE_SIDE = "#4A4F5A"
ROAD = "#2B2F38"
LANE = "#D8DEE8"
STEEL = "#8A92A0"
STEEL_DARK = "#5A5F6B"
GLASS = "#6FA8D8"
GLASS_DARK = "#3E6F9E"
CITY_WINDOW = "#9FE4FF"
HAZARD = "#FFC83D"
NAVY = "#3A4673"


def _flag(part, x, y, z0, height=1.9):
    part.lathe([(0.05, z0), (0.04, z0 + height - 0.05), (0.0, z0 + height)], [STONE, STONE],
               segs=6, xf=move(x, y, 0.0))
    part.slab([(0.03, height - 0.6), (0.62, height - 0.48), (0.03, height - 0.1)], 0.025, ENEMY_RED,
              xf=move(x, y, z0) @ rot_z(front(90.0)), top_color=lighten(ENEMY_RED, 0.1))


def _tower(part, x, y, w, d, h, glass, bands, crown=None):
    """Glass tower: a steel base, glass body with glowing window bands, a roof box."""
    part.box((w + 0.1, d + 0.1, 0.18), (x, y, GROUND_Z + 0.09), STEEL_DARK, bevel=0.02)
    part.box((w, d, h), (x, y, GROUND_Z + 0.18 + h * 0.5), darken(glass, 0.12), bevel=0.03,
             top_color=lighten(glass, 0.1))
    for k in range(bands):
        z = GROUND_Z + 0.18 + h * (k + 0.6) / (bands + 0.4)
        part.box((w + 0.03, d + 0.03, 0.07), (x, y, z), CITY_WINDOW, bevel=0.0, mat=MAT_GLOW)
    part.box((w * 0.6, d * 0.6, 0.16), (x, y, GROUND_Z + 0.26 + h), STEEL, bevel=0.02)
    if crown:
        part.lathe([(0.0, 0.0), (0.06, 0.0), (0.03, 0.55), (0.0, 0.6)], [STEEL, STEEL, STEEL], segs=6,
                   xf=move(x, y, GROUND_Z + 0.34 + h), sharp=(1, 2))
        part.icoball(0.1, (x, y, GROUND_Z + 0.98 + h),
                     lambda d: mix(darken(crown, 0.1), lighten(crown, 0.4), max(0.0, d.z)),
                     subdivisions=1, mat=MAT_GLOW)


def build_target_city(scene):
    """Raid target 1: a glass and steel city on a 7 x 7 block, roads in a cross, a park
    with village trees and one hut, the tallest tower at the back with a red beacon."""
    model = Model("raid/target_city", "raid_target", scene)
    part = Part("Body", gradient=0.14, sheen=0.14)
    part.box((6.9, 6.9, 0.52), (0.0, 0.0, GROUND_Z - 0.32), CONCRETE_SIDE, bevel=0.06)
    part.box((7.0, 7.0, 0.12), (0.0, 0.0, GROUND_Z - 0.06), darken(CONCRETE, 0.1), bevel=0.04,
             top_color=CONCRETE)
    lift = GROUND_Z + 0.006
    for a, b in (((-0.45, -3.5), (0.45, 3.5)), ((-3.5, -0.45), (3.5, 0.45))):
        part.poly([(a[0], a[1], lift), (b[0], a[1], lift), (b[0], b[1], lift), (a[0], b[1], lift)], ROAD)
    for k in range(6):
        t = -3.0 + 1.2 * k
        z = lift + 0.003
        part.poly([(-0.04, t, z), (0.04, t, z), (0.04, t + 0.5, z), (-0.04, t + 0.5, z)], LANE)
        part.poly([(t, -0.04, z), (t + 0.5, -0.04, z), (t + 0.5, 0.04, z), (t, 0.04, z)], LANE)
    part.lathe([(0.75, lift + 0.006), (0.0, lift + 0.006)], ["#8A92A0"], segs=12)
    # Towers: tall at the back (Blender -x, +y), low at the front.
    _tower(part, -2.0, 2.0, 1.4, 1.4, 3.6, GLASS, 5, crown=ENEMY_RED)
    _tower(part, -2.3, 0.95, 0.9, 0.9, 2.4, GLASS_DARK, 3)
    _tower(part, -0.95, 2.35, 1.0, 0.9, 2.7, "#7F9CC0", 4)
    _tower(part, 1.95, 2.1, 1.2, 1.1, 2.1, GLASS, 3)
    _tower(part, -2.15, -1.25, 1.1, 1.2, 1.7, "#7F9CC0", 2)
    _tower(part, -1.0, -2.3, 0.9, 0.9, 1.15, GLASS_DARK, 2)
    _tower(part, 1.15, 1.0, 0.8, 0.8, 1.5, GLASS_DARK, 2)
    # Park at the front right corner: grass, trees and one village hut (the rung below).
    part.box((2.2, 2.2, 0.05), (1.95, -1.95, GROUND_Z + 0.025), GRASS_DARK, bevel=0.02, top_color=GRASS)
    _tree(part, 1.4, -1.35, 0.75)
    _tree(part, 2.55, -2.6, 0.7)
    _hut(part, 2.2, -1.45, 0.75, 0.5, 0.0)
    _flag(part, 3.0, 3.0, GROUND_Z)
    model.add(part)
    model.marker("Mk_Fx", (0.0, 0.0, GROUND_Z))
    model.meta.update(target_index=1, footprint=7.0, ground_y=GROUND_Z)
    return model


def _mountain(part, x, y, r, h):
    pts = [(x + r * math.cos(math.tau * k / 5 + 0.3), y + r * math.sin(math.tau * k / 5 + 0.3))
           for k in range(5)]
    split = 0.62
    keep = 1.0 - split * 0.9
    part.prism(pts, GROUND_Z, GROUND_Z + h * split, "#6E7B8A", top_color="#8692A0",
               top_scale=keep, bottom=False)
    top = [(x + (px - x) * keep, y + (py - y) * keep) for px, py in pts]
    part.prism(top, GROUND_Z + h * split, GROUND_Z + h, "#F2F5FA", top_scale=0.04, bottom=False)


def _mini_city(part, x, y, n, scale=1.0):
    for k in range(n):
        a = math.tau * k / n
        bx, by = x + 0.28 * scale * math.cos(a), y + 0.28 * scale * math.sin(a)
        h = (0.35 + 0.25 * ((k * 7) % 3)) * scale
        part.box((0.22 * scale, 0.22 * scale, h), (bx, by, GROUND_Z + 0.08 + h * 0.5), "#9AA2B0",
                 bevel=0.0, top_color="#C8D0DC")
    part.box((0.26 * scale, 0.26 * scale, 0.7 * scale), (x, y, GROUND_Z + 0.08 + 0.35 * scale), GLASS,
             bevel=0.0, top_color=CITY_WINDOW)


def build_target_country(scene):
    """Raid target 2: a relief map of a country. Green land with a coastline on the camera
    side, mountains at the back, a river, three small cities, the capital's red flag."""
    model = Model("raid/target_country", "raid_target", scene)
    part = Part("Body", gradient=0.12, sheen=0.1)
    part.box((7.0, 7.0, 0.5), (0.0, 0.0, GROUND_Z - 0.3), "#2E6FB0", bevel=0.06, top_color=WATER)
    coast = [(-3.4, 3.4), (-3.4, -2.2), (-2.6, -2.9), (-1.2, -2.4), (0.2, -3.1), (1.6, -2.3),
             (2.6, -1.0), (3.1, 0.4), (2.4, 1.6), (3.0, 3.0), (1.0, 3.4)]
    part.prism(coast, GROUND_Z - 0.06, GROUND_Z, "#E6D3AC", bottom=False)
    inland = [(-3.3, 3.3), (-3.3, -2.0), (-2.5, -2.65), (-1.2, -2.2), (0.2, -2.85), (1.45, -2.1),
              (2.4, -0.9), (2.85, 0.4), (2.2, 1.6), (2.8, 2.9), (1.0, 3.3)]
    part.prism(inland, GROUND_Z, GROUND_Z + 0.08, "#5A8F43", top_color="#79B85A", bottom=False)
    top = GROUND_Z + 0.08
    river = [(-1.6, 2.6), (-1.1, 1.4), (-0.3, 0.6), (0.4, -0.6), (0.9, -1.8), (1.2, -2.4)]
    for (x0, y0), (x1, y1) in zip(river, river[1:]):
        nx, ny = -(y1 - y0), (x1 - x0)
        ln = math.hypot(nx, ny)
        nx, ny = nx / ln * 0.12, ny / ln * 0.12
        z = top + 0.004
        part.poly([(x0 - nx, y0 - ny, z), (x1 - nx, y1 - ny, z), (x1 + nx, y1 + ny, z),
                   (x0 + nx, y0 + ny, z)], WATER, mat=MAT_GLOW)
    for x, y, r, h in ((-2.6, 2.6, 0.7, 1.6), (-1.5, 2.8, 0.55, 1.2), (-2.8, 1.4, 0.55, 1.15),
                       (-0.5, 2.9, 0.45, 0.9), (-2.9, 0.3, 0.45, 0.85)):
        _mountain(part, x, y, r, h + 0.08)
    for x, y in ((0.9, 2.1), (1.5, 2.6), (-0.4, -1.6), (-1.6, -1.3), (2.0, 0.2)):
        _tree(part, x, y, 0.45)
    for x, y, n, sc in ((0.2, 0.2, 6, 1.25), (1.6, -1.3, 4, 0.9), (-1.8, -0.2, 4, 0.85)):
        _mini_city(part, x, y, n, sc)
    for x, y in ((2.9, -2.6), (-2.9, -3.2)):
        part.box((0.4, 0.16, 0.08), (x, y, GROUND_Z + 0.02), "#F2F5FA", bevel=0.02)
    _flag(part, 0.15, 0.7, top, 1.6)
    model.add(part)
    model.marker("Mk_Fx", (0.2, 0.2, top))
    model.meta.update(target_index=2, footprint=7.0, ground_y=top)
    return model


def _land(d):
    """Continents on the globe, as a function of the direction from its centre."""
    return (0.62 * math.sin(2.3 * d.x + 0.5) + 0.5 * math.sin(2.9 * d.y + 1.7)
            + 0.45 * math.sin(3.3 * d.z + 0.2) + 0.3 * math.sin(5.0 * (d.x + d.y)))


def build_target_planet(scene):
    """Raid target 3: a turning planet. Ocean, green continents with sandy coasts, ice caps,
    a tilted ring and a small moon. The globe is the moving part."""
    model = Model("raid/target_planet", "raid_target", scene)
    body = Part("Body", gradient=0.0, sheen=0.1)
    centre_z, radius = -1.0, 2.6
    ring = move(0.0, 0.0, centre_z + 0.1) @ rot_x(20.0) @ rot_y(-14.0)
    body.torus(3.25, 0.09, "#B8C4D8", segs=24, tube=4, mat=MAT_GLOW, xf=ring)
    body.torus(3.5, 0.05, "#8F9CB4", segs=24, tube=3, mat=MAT_GLOW, xf=ring)
    body.icoball(0.4, (3.0, -0.9, 1.2), lambda d: mix("#8E949E", "#D0D5DE", 0.5 + 0.5 * d.z),
                 subdivisions=2)
    model.add(body)
    globe = Part("Spin_Globe", gradient=0.0, sheen=0.15)

    def color(d):
        if abs(d.z) > 0.86:
            return "#F2F7FC"
        f = _land(d)
        if f > 0.55:
            return mix("#4E9A48", "#7CC05C", min(1.0, (f - 0.55) * 2.0))
        if f > 0.42:
            return "#E6D3AC"
        return mix("#245C99", "#2E7FC0", 0.5 + 0.5 * d.z)

    globe.icoball(radius, (0.0, 0.0, centre_z), color, subdivisions=3)
    model.add_moving(globe, (0.0, 0.0, centre_z), axis=(0.0, 0.0, 1.0), speed=0.25)
    model.marker("Mk_Fx", (0.0, 0.0, 1.35))
    model.meta.update(target_index=3, footprint=7.0, ground_y=1.35)
    return model


def build_target_galaxy(scene):
    """Raid target 4: a spiral galaxy floating above a dark disc. The arms turn; a small
    ringed planet sits in one arm (the rung below)."""
    model = Model("raid/target_galaxy", "raid_target", scene)
    body = Part("Body", gradient=0.0, sheen=0.0)
    cz = 1.0
    body.lathe([(0.0, cz - 0.6), (3.7, cz - 0.6), (3.7, cz - 0.52), (0.0, cz - 0.52)],
               ["#140C26", "#241640", "#1A1030"], segs=24, sharp=(1, 2))
    body.icoball(0.7, (0.0, 0.0, cz), lambda d: mix("#FFD27A", "#FFF7D0", 0.5 + 0.5 * d.z),
                 subdivisions=2, mat=MAT_GLOW, scale=(1.0, 1.0, 0.7))
    body.icoball(1.25, (0.0, 0.0, cz), lambda d: mix("#FF9A3D", "#FFC83D", 0.5 + 0.5 * d.z),
                 subdivisions=1, mat=MAT_GLOW, scale=(1.0, 1.0, 0.22))
    for x, y, z in ((2.2, -0.4, 1.3), (-1.6, 2.0, 0.7), (0.5, 2.4, 1.5), (-2.6, -0.6, 0.9),
                    (1.4, -2.2, 0.6), (-0.8, -2.5, 1.4), (2.8, 1.4, 1.0), (-2.2, 1.0, 1.2),
                    (0.2, 2.9, 0.5)):
        body.icoball(0.07, (x, y, cz + z), lambda d: "#FFFFFF", subdivisions=0, mat=MAT_GLOW)
    model.add(body)
    arms = Part("Spin_Arms", gradient=0.0, sheen=0.0)
    for a in range(2):
        lo, hi = ("#4FB8E8", "#BFF0FF") if a == 0 else ("#9A50E0", "#E2B8FF")
        for i in range(16):
            t = i / 15.0
            ang = t * math.pi * 2.2 + a * math.pi
            r = 0.9 + t * 2.75
            arms.icoball(0.26 - 0.13 * t, (math.cos(ang) * r, math.sin(ang) * r,
                                           cz + 0.12 * math.sin(t * math.pi)),
                         lambda d, lo=lo, hi=hi: mix(lo, hi, 0.5 + 0.5 * d.z), subdivisions=1,
                         mat=MAT_GLOW)
    px, py = math.cos(1.1 * math.pi) * 2.2, math.sin(1.1 * math.pi) * 2.2
    arms.icoball(0.24, (px, py, cz + 0.15), lambda d: mix("#245C99", "#5DAA52", 0.5 + 0.5 * d.x),
                 subdivisions=1, mat=MAT_GLOW)
    arms.torus(0.38, 0.03, "#D8E0EE", segs=12, tube=3, mat=MAT_GLOW,
               xf=move(px, py, cz + 0.15) @ rot_x(24.0))
    model.add_moving(arms, (0.0, 0.0, cz), axis=(0.0, 0.0, 1.0), speed=0.35)
    model.marker("Mk_Fx", (0.0, 0.0, 0.9))
    model.meta.update(target_index=4, footprint=7.4, ground_y=0.9)
    return model


def build_launcher(scene):
    """The player's launch site in the raid scene: a steel and concrete slab, a round pad
    under the missile, a gantry behind it and a blast deflector. Top of the slab at 0.08."""
    model = Model("raid/launcher", "launcher", scene)
    part = Part("Body", gradient=0.16, sheen=0.12)
    part.box((5.4, 4.2, 1.2), (0.0, 0.0, -0.6), CONCRETE_SIDE, bevel=0.05)
    part.box((5.45, 4.25, 0.08), (0.0, 0.0, 0.04), darken(CONCRETE, 0.08), bevel=0.02,
             top_color=CONCRETE)
    part.box((5.47, 4.27, 0.16), (0.0, 0.0, -0.18), HAZARD, bevel=0.0)
    for k in range(9):
        part.box((0.22, 4.29, 0.17), (-2.4 + 0.6 * k, 0.0, -0.18), "#1A1F2B", bevel=0.0)
    part.lathe([(0.0, 0.08), (1.25, 0.08), (1.25, 0.16), (1.05, 0.18), (0.0, 0.18)],
               ["#5A606B", "#8A8F99", HAZARD, "#59616F"], segs=16, xf=move(0.2, 0.0, 0.0),
               sharp=(1, 2, 3))
    for x in (-1.2, 1.6):
        part.box((0.4, 0.4, 2.1), (x, 1.1, 1.13), NAVY, bevel=0.03)
        for z in (0.5, 1.1, 1.7):
            part.box((0.46, 0.46, 0.06), (x, 1.1, 0.08 + z), HAZARD, bevel=0.0)
    part.box((3.2, 0.3, 0.26), (0.2, 1.1, 2.0), NAVY, bevel=0.03)
    part.box((0.18, 0.7, 0.14), (0.2, 0.65, 1.7), STEEL, bevel=0.02)
    part.prism([(-0.9, -1.6), (1.3, -1.6), (1.3, -1.1), (-0.9, -1.1)], 0.08, 0.42, STEEL_DARK,
               top_scale=0.7, top_color=STEEL)
    for x in (-2.4, 2.4):
        part.box((0.26, 0.26, 0.09), (x, -1.8, 0.125), HAZARD, bevel=0.0, mat=MAT_GLOW)
    model.add(part)
    model.meta.update(top_y=0.08)
    return model


def build_raid_ground(scene):
    """The sand island of the raid scene: radius 11 at the top, which is at z = 0."""
    model = Model("raid/raid_ground", "raid_prop", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    part.lathe([(0.0, -1.8), (10.4, -1.8), (10.8, -0.9), (11.0, -0.1), (11.0, 0.0), (0.0, 0.0)],
               ["#9C8259", ("#9C8259", "#B89B6E"), ("#B89B6E", "#D6BF96"), "#DCC79F", "#D6BF96"],
               segs=28, sharp=(1, 2, 3, 4))
    model.add(part)
    return model


# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {
    "target_village": build_target_village,
    "target_city": build_target_city,
    "target_country": build_target_country,
    "target_planet": build_target_planet,
    "target_galaxy": build_target_galaxy,
    "launcher": build_launcher,
    "raid_ground": build_raid_ground,
}
