"""Era I "Arsenal" bombs: the hand-tuned named tiers and the generated families up to 24.

Each builder returns a mn_core.Model standing on z = 0. Names and colours come from
data/nuke_tiers.json (tier_data), which stays the single source.

Two things the fixed camera decides:
  * It looks down by 35 degrees, which squashes every height to 82 percent. Shapes are
    therefore drawn taller than they should look.
  * A fin that points at the camera is seen edge-on and, drawn full size, hangs below the
    rocket like a pole. So a four-fin rocket has two large fins in full profile and two
    short strakes front and back (EDGE_ON_FIN); a three-fin rocket has two in profile and
    the third at the back.
"""
from mn_core import (MAT_GLOW, MAT_METAL, Model, Part, darken, egg_profile, front, lighten, mix,
                     move, nozzle, ogive, rgb, rot_x, rot_z, rows_by_height, tier_data)

LABEL_GAP = 0.24
EDGE_ON_FIN = 0.45


def add_markers(model, height, nozzle_z, fx_z):
    """Mk_Label above the nose, Mk_Nozzle where the exhaust leaves, Mk_Fx at the centre."""
    model.marker("Mk_Label", (0.0, 0.0, round(height + LABEL_GAP, 4)))
    model.marker("Mk_Nozzle", (0.0, 0.0, nozzle_z))
    model.marker("Mk_Fx", (0.0, 0.0, fx_z))


def scale_outline(outline, reach, keep=(0, -1)):
    """Pulls a fin outline towards the hull (root points stay)."""
    n = len(outline)
    fixed = {i % n for i in keep}
    r_root = min(outline[i][0] for i in fixed)
    return [(r, z) if i in fixed else (r_root + (r - r_root) * reach, z)
            for i, (r, z) in enumerate(outline)]


def four_fins(part, outline, thick, color, colors=None, edge_on=EDGE_ON_FIN, skip=()):
    """Two fins in full profile to the camera, two short strakes front and back."""
    for offset in (90.0, -90.0, 0.0, 180.0):
        if offset in skip:
            continue
        shape = outline if abs(offset) == 90.0 else scale_outline(outline, edge_on)
        part.fin(shape, thick, color, front(offset), colors=colors)


def fin_tints(base, tip=None):
    """Five corner colours for the usual fin outline: darker at the foot, lighter (or the
    tip colour) at the outer corner."""
    tip = lighten(base, 0.2) if tip is None else tip
    return [base, darken(base, 0.1), mix(base, tip, 0.6), tip, base]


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
    add_markers(model, z_top, 0.06, z_wide)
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
    add_markers(model, z_top, 0.03, 0.66)
    model.meta.update(tier=4, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


# --------------------------------------------------------------------------- tier 6

def build_bomb_006(scene):
    """Tier 6 Neon Warhead: fat pink and purple rocket with a bulging magenta warhead, cyan
    glow bands, three large swept fins with tip lights (two in profile, one at the back),
    and one moving part: a tilted cyan halo with two beads that turns around the hull."""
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
    for offset in (90.0, -90.0, 180.0):
        body.fin(outline, 0.10, fin_col, front(offset), colors=fin_tints(fin_col))
        # Tip light: a glowing block on the outer corner of the fin.
        body.box((0.09, 0.12, 0.10), (0.555, 0.0, 0.215), cyan, bevel=0.0, mat=MAT_GLOW,
                 xf=rot_z(front(offset)))
    model.add(body)

    halo = Part("Spin_Halo")
    z_halo = 0.62
    tilt = move(0.0, 0.0, z_halo) @ rot_z(front()) @ rot_x(12.0)
    halo.torus(0.50, 0.036, cyan, segs=16, tube=4, xf=tilt)
    for side in (1.0, -1.0):
        halo.ball(0.07, (0.0, side * 0.50, 0.0), lighten(cyan, 0.45), segs=6, rings=3,
                  mat=MAT_GLOW, xf=tilt)
    model.add_moving(halo, (0.0, 0.0, z_halo), axis=(0.0, 0.0, 1.0), speed=1.4)
    add_markers(model, z_top, 0.02, 0.66)
    model.meta.update(tier=6, name=t["name"], hover=0.0, shadow_radius=0.58)
    return model


# --------------------------------------------------------------------------- family 20-24

# One function, five steps. Every step changes the outline, not only the colours:
#   0 (tier 20) small two-stage rocket: round white nose, stubby fins
#   1 (tier 21) pointed nose in the accent colour, wider fins, one rank stripe
#   2 (tier 22) large swept fins in the accent colour, two stripes
#   3 (tier 23) two strap-on boosters at the sides
#   4 (tier 24) four tall boosters with coloured noses, glowing window band, nose spike
TWO_STAGE_SCALE = (0.84, 0.92, 0.98, 1.0, 1.06)
TWO_STAGE_FINS = (
    [(0.17, 0.16), (0.36, 0.0), (0.49, 0.0), (0.49, 0.10), (0.23, 0.48)],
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
    z_inter, z_s2, z_nose = 0.74, 0.86, 1.10
    pointed = step >= 1
    z_top = 1.46 if pointed else 1.34
    if step == 4:
        z_top = 1.40
    # Rank stripes on the lower stage; from step 3 on the boosters cover that place.
    stripes = [(0.36 + 0.11 * i, 0.42 + 0.11 * i) for i in range(step if step < 3 else 0)]
    pts = [(0.14, 0.14), (0.21, 0.18), (r1, 0.30)]
    for lo, hi in stripes:                            # a profile point on every colour step
        pts += [(r1, lo), (r1, hi)]
    pts += [(r1, z_inter), (r2, z_s2), (r2, z_nose)]
    pts += ogive(r2, z_nose, z_top, rows=5, power=0.9 if pointed else 0.55)
    nose_col = (accent if pointed else white)

    def colour(z):
        if z >= z_nose:
            return mix(nose_col, lighten(nose_col, 0.25), (z - z_nose) / (z_top - z_nose))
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

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, len(pts) - 5)))
    nozzle(body, 0.18, 0.03, 0.12, 0.20, rgb("gunmetal"), glow=glow)

    limit = 0.615 / scale
    outline = [(min(r, limit), z) for r, z in TWO_STAGE_FINS[min(step, 2)]]
    fin_col = navy if step < 2 else accent
    boosters = {0: (), 1: (), 2: (), 3: (90.0, -90.0), 4: (90.0, -90.0, 0.0, 180.0)}[step]
    four_fins(body, outline, 0.085, fin_col, fin_tints(fin_col), skip=boosters)
    for offset in boosters:
        _booster(body, front(offset), r1, cyan, navy, accent if step == 4 else white, glow,
                 min(0.60, limit), tall=step == 4)
    if step == 4:
        # Glowing window band on the upper stage and a spike on the nose.
        body.lathe([(r2 + 0.014, 0.93), (r2 + 0.014, 1.02)], [(glow, MAT_GLOW)], segs=12)
        body.lathe([(0.035, z_top - 0.05), (0.03, z_top + 0.07), (0.0, z_top + 0.10)],
                   [white, white], segs=6, mat=MAT_METAL)
        z_top += 0.10
    body.scale_all(scale)
    model.add(body)
    add_markers(model, round(z_top * scale, 4), round(0.03 * scale, 4), round(0.62 * scale, 4))
    model.meta.update(tier=tier, name=t["name"], hover=0.0, family="two_stage", step=step,
                      shadow_radius=round(0.44 + 0.03 * step, 3))
    return model


def _booster(part, az, core_radius, hull, trim, nose, glow, reach, tall=False):
    """Strap-on booster leaning on the lower stage, with its own nose, bell and outer fin."""
    r = 0.115
    centre = core_radius + r - 0.01
    z_shoulder, z_tip = (0.68, 0.96) if tall else (0.54, 0.80)
    xf = rot_z(az) @ move(centre, 0.0, 0.0)
    pts = [(0.07, 0.10), (r, 0.13), (r, z_shoulder)] + ogive(r, z_shoulder, z_tip, rows=3, power=0.8)
    rows = [trim, (darken(hull, 0.06), hull), nose, nose, nose]
    part.lathe(pts, rows, segs=6, xf=xf, sharp=(1, 2))
    part.lathe([(0.0, 0.07), (0.085, 0.02), (0.10, 0.02), (0.07, 0.11)],
               [(glow, MAT_GLOW), rgb("gunmetal"), rgb("gunmetal")],
               segs=6, mat=MAT_METAL, xf=xf, sharp=(1, 2))
    outline = [(centre + r - 0.03, 0.14), (centre + r + 0.06, 0.0), (reach, 0.0), (reach, 0.09),
               (centre + r - 0.03, 0.40)]
    part.fin(outline, 0.07, trim, az, inset=0.02)
