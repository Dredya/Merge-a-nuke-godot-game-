"""Milestone bombs (25, 50, 75, 100): each ends an era with its own design."""
from mathutils import Vector

from bombs_era1 import add_markers, fin_tints, four_fins
from mn_core import (MAT_GLOW, MAT_METAL, Model, Part, darken, front, lighten, mix, move, nozzle,
                     rgb, rot_z, rows_by_height, tier_data)


def build_bomb_025(scene):
    """Tier 25 Hyper: a hypersonic glider, an arrowhead with swept-back barbs riding a
    booster, so the whole bomb reads as an arrow pointing up. The flat side of the arrowhead
    faces the camera. Gold leading edges and a gold collar mark the milestone.
    Moving parts: Spin_Halo (gold ring with three beads) and Pulse_Core (the glowing gem
    on the spine of the glider)."""
    t = tier_data(25)
    model = Model("bombs/bomb_025", "milestone", scene)
    body = Part("Body")
    cyan = rgb(t["color"])
    navy = rgb(t["color_secondary"])
    accent = rgb(t["color_accent"])
    glow = rgb(t["glow_color"])
    white = rgb("white")
    gold = rgb("gold")

    # Booster: short fat stage with a gold collar and a neck that carries the glider.
    r = 0.235
    pts = [(0.14, 0.14), (0.20, 0.18), (r, 0.30), (r, 0.50), (r + 0.016, 0.51), (r + 0.016, 0.59),
           (r, 0.60), (r, 0.78), (0.125, 0.94), (0.125, 1.20)]

    def colour(z):
        if z < 0.30:
            return navy
        if 0.505 <= z <= 0.595:
            return gold
        if z > 0.78:
            return navy
        if z > 0.60:
            return white
        return mix(darken(cyan, 0.08), cyan, (z - 0.30) / 0.2)

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(1, 2, 3, 4, 5, 6, 7, 8))
    nozzle(body, 0.18, 0.03, 0.12, 0.20, rgb("gunmetal"), glow=glow)
    outline = [(0.16, 0.16), (0.42, 0.0), (0.61, 0.0), (0.61, 0.13), (0.20, 0.60)]
    four_fins(body, outline, 0.085, accent, fin_tints(accent, gold))

    # Glider. Local axes: x runs to the right on screen, -y faces the camera, z is up.
    xf = rot_z(front(90.0))
    points = [(0.0, 0.0, 1.73),                         # 0 nose
              (0.50, 0.0, 1.00), (-0.50, 0.0, 1.00),    # 1, 2 barb tips
              (0.15, 0.0, 1.17), (-0.15, 0.0, 1.17),    # 3, 4 where the barbs leave the hull
              (0.0, -0.13, 1.50), (0.0, -0.17, 1.17),   # 5, 6 spine, camera side
              (0.0, 0.13, 1.50), (0.0, 0.17, 1.17)]     # 7, 8 spine, far side
    faces = [(0, 5, 1), (5, 6, 1), (6, 3, 1), (0, 2, 5), (5, 2, 6), (6, 2, 4),
             (0, 1, 7), (7, 1, 8), (8, 1, 3), (0, 7, 2), (7, 8, 2), (8, 4, 2),
             (6, 3, 8), (6, 8, 4)]

    def skin(centre, normal):
        if normal.z < -0.45:
            return navy
        return white if centre.z > 1.36 else mix(cyan, white, 0.12)

    body.solid(points, faces, skin, xf=xf)
    # Gold leading edges: two bars from the nose to the barb tips.
    for side in (1.0, -1.0):
        rail = [(0.0, 1.745), (side * 0.555, 0.985), (side * 0.47, 0.965), (0.0, 1.63)]
        body.slab(rail, 0.04, gold, mat=MAT_METAL, xf=xf, top_color=lighten(gold, 0.2))
    # Glowing strip on the spine, under the gem.
    body.slab([(-0.035, 1.19), (0.035, 1.19), (0.035, 1.30), (-0.035, 1.30)], 0.012, glow,
              mat=MAT_GLOW, xf=xf @ move(0.0, -0.172, 0.0))
    model.add(body)

    core = Part("Pulse_Core")
    gem = tuple(xf @ Vector((0.0, -0.15, 1.40)))
    core.ball(0.085, gem, lighten(glow, 0.35), segs=6, rings=4, mat=MAT_GLOW,
              scale=(1.0, 1.0, 1.3))
    model.add_moving(core, gem)

    halo = Part("Spin_Halo")
    z_halo = 0.86
    halo.torus(0.40, 0.034, lighten(gold, 0.1), segs=16, tube=4, xf=move(0.0, 0.0, z_halo))
    for k in range(3):
        halo.ball(0.065, (0.40, 0.0, 0.0), lighten(glow, 0.4), segs=6, rings=3, mat=MAT_GLOW,
                  xf=move(0.0, 0.0, z_halo) @ rot_z(120.0 * k))
    model.add_moving(halo, (0.0, 0.0, z_halo), axis=(0.0, 0.0, 1.0), speed=-1.1)
    add_markers(model, 1.745, 0.03, 0.8)
    model.meta.update(tier=25, name=t["name"], hover=0.0, milestone=True, shadow_radius=0.6)
    return model
