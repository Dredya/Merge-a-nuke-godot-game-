"""Raid screen models: the enemy targets (toy dioramas, one merged mesh each).

A target stands where RaidWorld puts "EnemyTarget": origin at the centre of a 6 x 6 block,
ground surface at y = 0.06. Tall things stand at the back (away from the camera) so they
hide nothing. Red roofs and a red flag mark the enemy.
"""
from mn_core import (MAT_GLOW, Model, Part, az_vec, darken, front, lighten, move, rot_y, rot_z)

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


# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {
    "target_village": build_target_village,
}
