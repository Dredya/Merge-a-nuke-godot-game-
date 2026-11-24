"""Era I "Arsenal": the reference slice. Tier 1 (the icon's nuke), tier 4 (Gold Missile),
tier 6 (Neon Warhead), the two-stage family 20-24 and its capstone, tier 25 Hyper.

This file is the worked example for every other bomb module: read it before you write
your own. Each builder returns a mn_core.Model standing on z = 0. Names and colours come
from data/nuke_tiers.json (tier_data), which stays the single source.

Two things the fixed camera decides:
  * It looks down by 35 degrees, which squashes every height to 82 percent. Shapes are
    therefore drawn taller than they should look.
  * A fin that points at the camera is seen edge-on and, drawn full size, hangs below the
    rocket like a pole. So a four-fin rocket has two large fins in full profile and two
    short strakes front and back (four_fins); a three-fin rocket has two in profile and
    the third at the back (three_fins).
"""
from mathutils import Vector

from mn_core import (MAT_GLOW, MAT_METAL, Model, Part, bomb_markers, booster, darken, egg_profile,
                     fin_tints, four_fins, front, lighten, mix, move, nozzle, ogive, orbit_ring,
                     porthole, rgb, rot_z, rows_by_height, scale_outline, three_fins, tier_data)


# --------------------------------------------------------------------------- tier 1

def build_bomb_001(scene):
    """Tier 1 Classic: the nuke from the store icon. Fat gunmetal teardrop, red nose cap,
    yellow trefoil towards the camera, swept fins it stands on."""
    t = tier_data(1)
    model = Model("bombs/bomb_001", "bomb", scene)
    body = Part("Body")
    dark = rgb(t["color"])
    hull_low = mix(dark, "gunmetal", 0.35)
    hull_high = mix(dark, t["color_secondary"], 0.45)
    red = rgb("nose_red")
    z_bot, z_wide, z_top = 0.20, 0.76, 1.44
    pts = egg_profile(0.43, z_bot, z_wide, z_top, 0.15, rows_low=4, rows_up=6, p_up=0.74)
    seam = 4 + 2                       # second ring above the widest: the red cap starts here
    z_seam, r_seam = pts[seam][1], pts[seam][0]
    # A narrow dark ring under the cap reads as the joint between cap and hull.
    band = 0.045
    below = pts[seam - 1]
    k = 1.0 - band / (z_seam - below[1])
    pts.insert(seam, (below[0] + (r_seam - below[0]) * k, z_seam - band))

    def colour(z):
        if z >= z_seam:
            return mix(red, lighten(red, 0.22), (z - z_seam) / (z_top - z_seam))
        if z >= z_seam - band:
            return darken(dark, 0.35)
        return mix(hull_low, hull_high, (z - z_bot) / (z_seam - z_bot))

    surf = body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(seam, seam + 1))
    # Tail stub with a flange, between the fins.
    steel = mix("gunmetal", t["color_secondary"], 0.3)
    body.lathe([(0.0, 0.06), (0.14, 0.06), (0.165, 0.09), (0.165, 0.14), (0.13, 0.16), (0.13, 0.26)],
               [darken(steel, 0.4), steel, lighten(steel, 0.1), steel, darken(steel, 0.15)],
               segs=12, mat=MAT_METAL, sharp=(1, 2, 3, 4))
    fin_col = mix(t["color_secondary"], "steel", 0.35)
    outline = [(0.10, 0.15), (0.42, 0.0), (0.60, 0.0), (0.595, 0.12), (0.33, 0.62)]
    four_fins(body, outline, 0.095, fin_col, fin_tints(fin_col), edge_on=0.5)
    body.trefoil(surf, front(), z_wide + 0.03, 0.205, t["color_accent"])
    model.add(body)
    bomb_markers(model, z_top, 0.06, z_wide)
    model.meta.update(tier=1, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


# --------------------------------------------------------------------------- tier 4

def build_bomb_004(scene):
    """Tier 4 Gold Missile: the first true missile. Straight gold hull, long curved nose in
    another colour, orange band, swept fins, four small front fins, engine bell."""
    t = tier_data(4)
    model = Model("bombs/bomb_004", "bomb", scene)
    body = Part("Body")
    gold_hi = rgb(t["color"])                        # #FFE58A
    gold_lo = mix(t["color"], t["color_secondary"], 0.42)
    bronze = rgb(t["color_secondary"])               # #A86A10
    orange = rgb(t["color_accent"])                  # #FF9A3D
    nose = mix(orange, "nose_red", 0.62)
    r = 0.25
    z_nose, z_top = 1.05, 1.58
    pts = [(0.13, 0.15), (0.20, 0.18), (r, 0.31), (r, 0.56), (r + 0.016, 0.57),
           (r + 0.016, 0.67), (r, 0.68), (r, z_nose)] + ogive(r, z_nose, z_top, rows=6, power=0.9)

    def colour(z):
        if z >= z_nose:
            return mix(nose, lighten(nose, 0.18), (z - z_nose) / (z_top - z_nose))
        if 0.568 <= z <= 0.675:
            return orange
        if z < 0.31:
            return bronze
        return mix(gold_lo, gold_hi, (z - 0.31) / (z_nose - 0.31))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(1, 2, 3, 4, 5, 6, 7))
    nozzle(body, 0.19, 0.03, 0.12, 0.19, rgb("gunmetal"), glow=t["glow_color"])
    outline = [(0.16, 0.17), (0.42, 0.0), (0.61, 0.0), (0.61, 0.12), (0.21, 0.54)]
    four_fins(body, outline, 0.085, bronze, fin_tints(bronze, mix(bronze, orange, 0.75)))
    canard = [(0.21, 0.87), (0.40, 0.84), (0.40, 0.895), (0.21, 1.03)]
    for offset in (90.0, -90.0, 0.0, 180.0):
        reach = 1.0 if abs(offset) == 90.0 else 0.3
        body.fin(scale_outline(canard, reach), 0.065, orange, front(offset), inset=0.02,
                 colors=[bronze, orange, lighten(orange, 0.15), bronze])
    model.add(body)
    bomb_markers(model, z_top, 0.03, 0.66)
    model.meta.update(tier=4, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


# --------------------------------------------------------------------------- tier 6

def build_bomb_006(scene):
    """Tier 6 Neon Warhead: fat pink and purple rocket with a bulging magenta warhead, cyan
    glow bands, three large swept fins with tip lights (two in profile, one at the back).
    One moving part, Spin_Orbs: two cyan lights that circle the hull on a tilted orbit.
    (It was a ring at first; the ring gave the outline two handles, the lights do not.)"""
    t = tier_data(6)
    model = Model("bombs/bomb_006", "bomb", scene)
    body = Part("Body")
    pink = rgb(t["color"])                           # #FF7A9A
    purple = rgb(t["color_secondary"])               # #5A1FA0
    cyan = rgb(t["color_accent"])                    # #4FE0FF
    magenta = rgb("#C03A9A")
    r = 0.29
    z_band, z_bulge, z_top = 0.84, 1.02, 1.58
    pts = [(0.16, 0.16), (0.24, 0.19), (r, 0.33), (r, 0.36), (r + 0.016, 0.37), (r + 0.016, 0.44),
           (r, 0.45), (r, z_band - 0.08), (r + 0.016, z_band - 0.07), (r + 0.016, z_band),
           (r + 0.03, z_band + 0.03), (0.335, z_band + 0.10), (0.345, z_bulge)]
    pts += ogive(0.345, z_bulge, z_top, rows=6, power=1.12)

    def colour(z):
        if z > z_band:
            return mix(magenta, lighten(magenta, 0.25), (z - z_band) / (z_top - z_band))
        if z < 0.345:
            return mix(darken(purple, 0.15), purple, z / 0.345)
        return mix(mix(pink, purple, 0.18), lighten(pink, 0.08), (z - 0.345) / (z_band - 0.345))

    rows = rows_by_height(pts, colour)
    for i in (4, 8):                                  # the two raised bands glow
        rows[i] = (cyan, MAT_GLOW)
    body.lathe(pts, rows, segs=12, sharp=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10))
    nozzle(body, 0.19, 0.02, 0.15, 0.24, darken(purple, 0.35), glow=cyan, lip=(cyan, MAT_GLOW))
    outline = [(0.20, 0.18), (0.44, 0.0), (0.60, 0.0), (0.60, 0.17), (0.26, 0.64)]
    fin_col = lighten(purple, 0.08)
    three_fins(body, outline, 0.10, fin_col, fin_tints(fin_col))
    for offset in (90.0, -90.0, 180.0):
        # Tip light: a glowing block on the outer corner of each fin.
        body.box((0.09, 0.12, 0.10), (0.555, 0.0, 0.215), cyan, bevel=0.0, mat=MAT_GLOW,
                 xf=rot_z(front(offset)))
    model.add(body)

    orbs = Part("Spin_Orbs")
    z_orbit = 0.62
    orbit_ring(orbs, 0.47, z_orbit, cyan, beads=2, bead_radius=0.08, tilt_deg=14.0, ring=False)
    model.add_moving(orbs, (0.0, 0.0, z_orbit), axis=(0.0, 0.0, 1.0), speed=1.6)
    bomb_markers(model, z_top, 0.02, 0.66)
    model.meta.update(tier=6, name=t["name"], hover=0.0, shadow_radius=0.58)
    return model


# --------------------------------------------------------------------------- family 20-24

# One function, five steps. Every step changes the outline and one big colour block, so
# two neighbours never differ in a detail only:
#   0 (tier 20) short and round: white dome nose, a glowing porthole, stubby fins
#   1 (tier 21) tall and pointed: dark nose cone, wider fins, one rank stripe
#   2 (tier 22) large swept fins and a nose in the accent colour, two stripes
#   3 (tier 23) two strap-on boosters at the sides
#   4 (tier 24) heavy lifter: four tall boosters, a bulging payload fairing with a glowing
#               band, a spike on top
TWO_STAGE_SCALE = (0.86, 0.92, 0.98, 1.0, 1.06)
TWO_STAGE_FINS = (
    [(0.17, 0.16), (0.36, 0.0), (0.50, 0.0), (0.50, 0.10), (0.23, 0.46)],
    [(0.17, 0.16), (0.39, 0.0), (0.55, 0.0), (0.55, 0.12), (0.23, 0.58)],
    [(0.17, 0.16), (0.42, 0.0), (0.62, 0.0), (0.62, 0.14), (0.23, 0.70)],
)


def build_two_stage(scene, tier):
    step = tier - 20
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    scale = TWO_STAGE_SCALE[step]
    cyan = rgb(t["color"])
    navy = rgb(t["color_secondary"])
    accent = rgb(t["color_accent"])
    glow = rgb(t["glow_color"])
    white = rgb("white")
    r1, r2 = 0.27, 0.195
    z_inter, z_s2 = 0.74, 0.86
    if step == 0:                        # short stage, round nose
        z_inter, z_s2 = 0.64, 0.76
        z_nose, z_top, nose_power = 0.98, 1.20, 0.5
    elif step == 4:                      # room for the fairing and the spike under the height limit
        z_nose, z_top, nose_power = 1.16, 1.40, 0.8
    else:
        z_nose, z_top, nose_power = 1.10, 1.48, 0.95
    # Rank stripes on the lower stage; from step 3 on the boosters cover that place.
    stripes = [(0.36 + 0.11 * i, 0.42 + 0.11 * i) for i in range(step if step < 3 else 0)]
    pts = [(0.14, 0.14), (0.21, 0.18), (r1, 0.30)]
    for lo, hi in stripes:                            # a profile point on every colour step
        pts += [(r1, lo), (r1, hi)]
    pts += [(r1, z_inter), (r2, z_s2)]
    r_nose = r2
    if step == 4:                        # payload fairing wider than the stage under it
        r_nose = 0.265
        pts += [(r2, 0.93), (r_nose, 1.00)]
    hard = len(pts)                      # every ring up to here is a hard edge
    pts += [(r_nose, z_nose)] + ogive(r_nose, z_nose, z_top, rows=5, power=nose_power)
    nose_col = {0: white, 1: darken(navy, 0.1)}.get(step, accent)
    z_cap = 0.93 if step == 4 else z_nose

    def colour(z):
        if z >= z_cap:
            return mix(nose_col, lighten(nose_col, 0.25), (z - z_cap) / (z_top - z_cap))
        if z >= z_s2:
            return white
        if z >= z_inter:
            return navy
        if z < 0.30:
            return navy
        for lo, hi in stripes:
            if lo <= z <= hi:
                return white
        return mix(darken(cyan, 0.08), cyan, (z - 0.30) / (z_inter - 0.30))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard + 1)))
    nozzle(body, 0.18, 0.03, 0.12, 0.20, rgb("gunmetal"), glow=glow)
    if step == 0:
        # Porthole towards the camera: a glowing pane in a dark frame.
        porthole(body, r2, 0.87, navy, lighten(glow, 0.2))

    limit = 0.615 / scale
    outline = [(min(r, limit), z) for r, z in TWO_STAGE_FINS[min(step, 2)]]
    fin_col = navy if step < 2 else accent
    boosters = {0: (), 1: (), 2: (), 3: (90.0, -90.0), 4: (90.0, -90.0, 0.0, 180.0)}[step]
    four_fins(body, outline, 0.085, fin_col, fin_tints(fin_col), skip=boosters)
    for offset in boosters:
        booster(body, front(offset), r1, cyan, navy, accent if step == 4 else white, glow,
                min(0.60, limit), tall=step == 4)
    if step == 4:
        # Glowing window band round the fairing and a spike on the nose.
        body.lathe([(r_nose + 0.014, 1.04), (r_nose + 0.014, 1.12)], [(glow, MAT_GLOW)], segs=12)
        body.lathe([(0.035, z_top - 0.05), (0.03, z_top + 0.07), (0.0, z_top + 0.10)],
                   [white, white], segs=6, mat=MAT_METAL)
        z_top += 0.10
    body.scale_all(scale)
    model.add(body)
    bomb_markers(model, z_top * scale, 0.03 * scale, 0.62 * scale)
    model.meta.update(tier=tier, name=t["name"], hover=0.0, family="two_stage", step=step,
                      shadow_radius=round(0.44 + 0.03 * step, 3))
    return model


# --------------------------------------------------------------------------- tier 25

def build_bomb_025(scene):
    """Tier 25 Hyper, the capstone of era I: a hypersonic glider riding a short booster.
    The glider shows its back to the camera, the way a space plane is drawn from above:
    a white hull with a dark nose cap, a glowing canopy, and delta wings with gold leading
    edges. A gold collar marks the milestone.
    Moving parts: Spin_Halo (the collar ring with three beads) and Pulse_Core (the canopy)."""
    t = tier_data(25)
    model = Model("bombs/bomb_025", "milestone", scene)
    body = Part("Body")
    cyan = rgb(t["color"])
    navy = rgb(t["color_secondary"])
    accent = rgb(t["color_accent"])
    glow = rgb(t["glow_color"])
    white = rgb("white")
    gold = rgb("gold")
    dark = darken(navy, 0.35)

    # Booster: a short fat stage with a gold band, tapering to the neck that carries the glider.
    r = 0.235
    pts = [(0.14, 0.14), (0.20, 0.18), (r, 0.30), (r, 0.42), (r + 0.016, 0.43), (r + 0.016, 0.51),
           (r, 0.52), (r, 0.62), (0.15, 0.76), (0.15, 0.88)]

    def colour(z):
        if z < 0.30:
            return navy
        if 0.425 <= z <= 0.515:
            return gold
        if z > 0.62:
            return navy
        if z > 0.52:
            return white
        return mix(darken(cyan, 0.08), cyan, (z - 0.30) / 0.12)

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(1, 2, 3, 4, 5, 6, 7, 8))
    nozzle(body, 0.18, 0.03, 0.12, 0.20, rgb("gunmetal"), glow=glow)
    outline = [(0.16, 0.16), (0.42, 0.0), (0.61, 0.0), (0.61, 0.13), (0.20, 0.54)]
    four_fins(body, outline, 0.085, accent, fin_tints(accent, gold))

    # Glider hull: a rounded tube with a long pointed nose. The nose cap is dark, like the
    # heat tiles of a space plane.
    rg = 0.16
    z_tail, z_shoulder, z_tip = 0.84, 1.30, 1.74
    hull = [(0.13, z_tail), (rg, z_tail + 0.06), (rg, z_shoulder)]
    hull += ogive(rg, z_shoulder, z_tip, rows=6, power=0.9)
    z_cap = hull[5][1]               # the dark cap starts on a ring, so its edge is clean

    def skin(z):
        if z >= z_cap:
            return dark
        return mix(lighten(cyan, 0.75), white, (z - z_tail) / (z_cap - z_tail))

    body.lathe(hull, rows_by_height(hull, skin), segs=12, sharp=(1,))
    # Delta wings in full profile to the camera, with gold bars along the leading edges.
    wing = [(0.10, 0.90), (0.54, 0.90), (0.56, 1.00), (0.10, 1.47)]
    tints = [white, lighten(cyan, 0.55), lighten(cyan, 0.7), white]
    for offset in (90.0, -90.0):
        body.fin(wing, 0.075, white, front(offset), colors=tints, inset=0.03)
    xf = rot_z(front(90.0))          # local x runs to the right on screen, -y faces the camera
    for side in (1.0, -1.0):
        bar = [(side * 0.135, 1.50), (side * 0.585, 1.005), (side * 0.56, 0.93), (side * 0.135, 1.385)]
        body.slab(bar, 0.05, gold, mat=MAT_METAL, xf=xf, top_color=lighten(gold, 0.2))
    model.add(body)

    # The canopy: a glowing pane on the back of the hull, just under the dark nose cap.
    canopy = Part("Pulse_Core")
    spot = tuple(xf @ Vector((0.0, -(rg - 0.025), 1.40)))
    canopy.ball(0.085, (0.0, 0.0, 0.0), lighten(glow, 0.35), segs=8, rings=4, mat=MAT_GLOW,
                scale=(1.0, 0.6, 1.45), xf=move(*spot) @ xf)
    model.add_moving(canopy, spot)

    halo = Part("Spin_Halo")
    z_halo = 0.72
    orbit_ring(halo, 0.31, z_halo, lighten(gold, 0.1), beads=3, bead_color=lighten(glow, 0.4))
    model.add_moving(halo, (0.0, 0.0, z_halo), axis=(0.0, 0.0, 1.0), speed=-1.1)
    bomb_markers(model, z_tip, 0.03, 0.8)
    model.meta.update(tier=25, name=t["name"], hover=0.0, milestone=True, shadow_radius=0.6)
    return model


def _family(tier):
    return lambda scene: build_two_stage(scene, tier)


# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {
    "bomb_001": build_bomb_001,
    "bomb_004": build_bomb_004,
    "bomb_006": build_bomb_006,
    "bomb_020": _family(20),
    "bomb_021": _family(21),
    "bomb_022": _family(22),
    "bomb_023": _family(23),
    "bomb_024": _family(24),
    "bomb_025": build_bomb_025,
}
