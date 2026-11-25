"""Era II "Strategic": tiers 26 to 49 as four generated families of six steps, and the
capstone of the era, tier 50 Apex.

  26-31  medium_range     a slim one-piece missile: needle nose, delta tail fins, later
                          mid-body wings and nose canards (a cross-shaped outline)
  32-37  booster_cluster  a core with cone-shaped strap-ons that lean on it: two, then four
                          (a tent-shaped outline, wide at the foot)
  38-43  warhead_bus      a stout hull that flares into a deck carrying a ring of small
                          warheads round a tall centre one (a hammerhead with spikes)
  44-49  heavy_lifter     a fat barrel on four engine bells, stages stacked like a wedding
                          cake, at last with an escape tower (a stepped tower)
  50     Apex             a fat gold-crowned nuke with a tilted, turning halo

What era II has that era I does not (the new language after the tier-25 milestone):
  * one turning part on every model (era I stands still): Spin_Lights, Spin_Collar,
    Spin_Bus; the capstone has Spin_Halo and Pulse_Core
  * the roll pattern: a band of white and dark blocks, as on a test missile
  * red warhead tips on white noses
Inside a family parts pile up step by step and every step changes the outline. Names and
colours come from data/nuke_tiers.json (tier_data); gold is used on tier 50 only.

Helpers of this module that others might want (see the end of the file for the list):
facet_band, light_blocks, collar, cone_booster, bell, warhead, crown.
"""
import math

from mn_core import (FRONT_AZ, MAT_GLOW, MAT_METAL, MAT_PAINT, Model, Part, bomb_markers, darken,
                     egg_profile, fin_tints, four_fins, front, lighten, mix, move, nozzle, ogive,
                     porthole, rgb, rot_x, rot_y, rot_z, rows_by_height, tier_data)

MAX_REACH = 0.612      # just inside the radius limit of a bomb (0.62)


# --------------------------------------------------------------------------- helpers

def facet_band(part, radius, z0, z1, colours, segs=12, lip=0.0, phase=None):
    """A band of flat facets round a hull, every facet in a colour of its own. `colours`
    are used in turn round the hull; an entry is a colour, a (colour, material) pair, or
    None for no facet at that place. The facets line up with a lathe() hull of the same
    segs (one facet centre faces the camera). lip > 0 adds a sloped edge above and below
    that runs back into the hull, so a block that stands alone looks solid.
    Two colours give the roll pattern of a test missile; (glow, MAT_GLOW) and None give a
    row of lights for a turning part."""
    if phase is None:
        phase = FRONT_AZ + 180.0 / segs
    levels = [(radius, z0), (radius, z1)]
    if lip > 0.0:
        levels = [(radius - lip, z0 - lip)] + levels + [(radius - lip, z1 + lip)]
    made = {}

    def vert(level, s):
        key = (level, s % segs)
        if key not in made:
            a = math.radians(phase) + math.tau * (s % segs) / segs
            r, z = levels[level]
            made[key] = part.vert((math.cos(a) * r, math.sin(a) * r, z))
        return made[key]

    for s in range(segs):
        entry = colours[s % len(colours)]
        if entry is None:
            continue
        colour, mat = entry, MAT_PAINT
        if isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[1], str):
            colour, mat = entry
        for level in range(len(levels) - 1):
            face = lip <= 0.0 or level == 1
            part.face((vert(level, s), vert(level, s + 1), vert(level + 1, s + 1), vert(level + 1, s)),
                      colour if face or mat == MAT_GLOW else darken(colour, 0.25), mat, smooth=face)


def light_blocks(part, radius, z0, z1, colour, count=6, segs=12):
    """`count` glowing blocks spread evenly round a hull, for a Spin_ part: a turning row
    of lights changes nothing in the outline and still shows that it moves."""
    every = max(1, segs // count)
    facet_band(part, radius, z0, z1, [(colour, MAT_GLOW)] + [None] * (every - 1), segs=segs, lip=0.022)


def collar(part, radius, z, colour, beads=2, bead_colour=None, tube=0.03, bead_radius=0.058,
           tilt_deg=0.0):
    """A ring that hugs a hull, with beads on it, for a Spin_ part. The same idea as
    mn_core.orbit_ring with half the triangles (12-sided ring, 6-sided beads)."""
    place = move(0.0, 0.0, z) @ rot_z(front()) @ rot_x(tilt_deg)
    part.torus(radius, tube, colour, segs=12, tube=4, xf=place)
    bead_colour = lighten(colour, 0.45) if bead_colour is None else bead_colour
    for k in range(beads):
        part.ball(bead_radius, (radius, 0.0, 0.0), bead_colour, segs=6, rings=3, mat=MAT_GLOW,
                  xf=place @ rot_z(90.0 + 360.0 * k / beads))


def cone_booster(part, az, core_radius, r_base, height, hull, trim, nose, tip, glow, reach=None,
                 segs=6):
    """Cone-shaped strap-on booster that leans on a core stage of radius core_radius: wide
    at the foot with its own engine bell, tapering to a point that touches the core.
    reach gives it an outer fin that stands on the ground out to that radius."""
    lean = math.degrees(math.atan2(r_base - 0.04, height))
    lift = r_base * math.sin(math.radians(lean)) + 0.004      # the tilted bell stays above z = 0
    centre = core_radius + r_base - 0.02
    xf = rot_z(az) @ move(centre, 0.0, lift) @ rot_y(-lean)
    z_cyl = 0.13 + 0.20 * height
    r_neck, z_neck = r_base * 0.62, height - 0.30
    pts = [(0.06, 0.08), (r_base, 0.13), (r_base, z_cyl), (r_neck, z_neck)]
    pts += ogive(r_neck, z_neck, height, rows=3, power=0.8)
    rows = [trim, trim, (darken(hull, 0.08), hull), nose, nose, tip]
    part.lathe(pts, rows, segs=segs, xf=xf, sharp=(1, 2, 3))
    part.lathe([(0.0, 0.07), (r_base * 0.66, 0.0), (r_base * 0.80, 0.0), (0.06, 0.10)],
               [(glow, MAT_GLOW), rgb("gunmetal"), rgb("gunmetal")],
               segs=segs, mat=MAT_METAL, xf=xf, sharp=(1, 2))
    if reach is not None:
        foot = centre + r_base
        outline = [(foot - 0.04, 0.16), (foot + 0.04, 0.0), (reach, 0.0), (reach, 0.10),
                   (foot - 0.05, 0.50)]
        part.fin(outline, 0.075, trim, az, inset=0.02, colors=fin_tints(trim, nose))


def bell(part, x, y, z_top, z_exit, r_throat, r_exit, colour, glow, lip=None, segs=8, wall=0.03):
    """A light engine bell (40 triangles at 8 sides) for clusters of engines: a wall, a lip
    and a hot inside. lip is a colour or (colour, material) for the rim."""
    xf = move(x, y, 0.0)
    z_in = z_exit + (z_top - z_exit) * 0.7
    part.lathe([(0.0, z_in), (r_exit - wall, z_exit)], [(lighten(glow, 0.2), glow)], segs=segs,
               mat=MAT_GLOW, xf=xf)
    rim = lip if lip is not None else darken(colour, 0.2)
    part.lathe([(r_exit - wall, z_exit), (r_exit, z_exit), (r_exit, z_exit + 0.05), (r_throat, z_top)],
               [rim, rim, (darken(colour, 0.1), lighten(colour, 0.1))], segs=segs, mat=MAT_METAL,
               xf=xf, sharp=(1, 2))


def warhead(part, az, ring_radius, z, radius, height, colour, tip, base, segs=6, power=0.9):
    """A small cone warhead that stands on a deck at azimuth az: dark foot, body, tip."""
    xf = rot_z(az) @ move(ring_radius, 0.0, z)
    pts = [(radius, 0.0), (radius, height * 0.12)] + ogive(radius, height * 0.12, height, rows=3,
                                                          power=power)
    part.lathe(pts, [base, colour, colour, tip], segs=segs, xf=xf, sharp=(1,))


def crown(part, radius, z0, height, count, colour, tip_colour, width=0.13, depth=0.075,
          flare_deg=10.0, mat=MAT_METAL):
    """A ring of chunky spikes (the points of a crown) that stand on a hull at radius."""
    hw, hd = width * 0.5, depth * 0.5
    quad = [(-hd, -hw), (hd, -hw), (hd, hw), (-hd, hw)]
    for k in range(count):
        az = front(360.0 * (k + 0.5) / count)
        xf = rot_z(az) @ move(radius, 0.0, z0) @ rot_y(flare_deg)
        part.prism(quad, -0.03, height, colour, mat=mat, xf=xf, top_color=tip_colour, top_scale=0.14,
                   bottom=False)


def _colours(tier):
    t = tier_data(tier)
    return t, rgb(t["color"]), rgb(t["color_secondary"]), rgb(t["color_accent"]), rgb(t["glow_color"])


def _clip(outline, limit):
    """Keeps a fin outline inside the radius limit of the step it is scaled for."""
    return [(min(r, limit), z) for r, z in outline]


def _finish(model, body, spin, spin_z, scale, speed, tier, t, family, step, z_top, fx_z, shadow):
    """Scales the step, adds the body and its one turning part, the markers and the facts."""
    body.scale_all(scale)
    model.add(body)
    spin.scale_all(scale)
    model.add_moving(spin, (0.0, 0.0, spin_z * scale), axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, z_top * scale, 0.03 * scale, fx_z * scale)
    model.meta.update(tier=tier, name=t["name"], hover=0.0, family=family, step=step,
                      shadow_radius=round(shadow, 3))
    return model


# --------------------------------------------------------------------------- family 26-31

# Medium-range missile. One slim hull, no stages. What each step adds:
#   0 (26) short, with a blunt white nose and small tail fins
#   1 (27) tall: a long needle nose, and the roll pattern above the tail
#   2 (28) large swept tail fins in the accent colour
#   3 (29) mid-body wings: the outline becomes a cross
#   4 (30) larger wings with glowing tip pods, a glowing seeker window
#   5 (31) nose canards (a third set of fins) and a nose probe
# The turning part is Spin_Lights: six lights that run round the dark band under the nose.
MR_SCALE = (0.86, 0.90, 0.94, 0.97, 1.0, 1.0)
MR_NOSE = ((0.84, 1.26, 0.70), (0.94, 1.50, 1.0), (0.94, 1.50, 1.0), (0.98, 1.54, 1.0),
           (1.00, 1.57, 1.0), (0.96, 1.49, 1.0))          # hull top, nose tip, ogive power
MR_FIN_SMALL = [(0.17, 0.16), (0.34, 0.0), (0.49, 0.0), (0.49, 0.10), (0.19, 0.44)]
MR_FIN_BIG = [(0.17, 0.16), (0.40, 0.0), (0.62, 0.0), (0.62, 0.14), (0.19, 0.68)]


def build_medium_range(scene, tier):
    step = tier - 26
    t, blue, navy, accent, glow = _colours(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    scale = MR_SCALE[step]
    limit = MAX_REACH / scale
    white, red = rgb("white"), rgb("nose_red")
    r = 0.23
    z_nose, z_top, power = MR_NOSE[step]
    z_b0, z_b1 = z_nose - 0.21, z_nose - 0.06        # the dark band the lights run on
    pts = [(0.14, 0.15), (0.21, 0.18), (r, 0.30), (r, z_b0), (r, z_b1), (r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=6, power=power)
    z_cap = pts[-3][1]                               # the red tip starts on a ring

    def colour(z):
        if z >= z_cap:
            return mix(red, lighten(red, 0.2), (z - z_cap) / (z_top - z_cap))
        if z >= z_b1:
            return white
        if z >= z_b0:
            return darken(navy, 0.25)
        if z < 0.30:
            return navy
        return mix(darken(blue, 0.10), blue, (z - 0.30) / (z_b0 - 0.30))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard)))
    nozzle(body, 0.19, 0.03, 0.12, 0.19, rgb("gunmetal"), glow=glow)
    if step >= 1:
        facet_band(body, r + 0.014, 0.36, 0.49, [white, darken(navy, 0.2)], lip=0.014)

    fin_col = navy if step < 2 else accent
    outline = _clip(MR_FIN_SMALL if step < 2 else MR_FIN_BIG, limit)
    four_fins(body, outline, 0.085, fin_col, fin_tints(fin_col, lighten(fin_col, 0.3)))
    if step >= 3:
        # Mid-body wings, swept back; the pair towards and away from the camera is short.
        reach = 0.44 if step == 3 else 0.50
        wing = [(r - 0.05, 0.50), (reach, 0.47), (reach, 0.56), (r - 0.05, 0.80)]
        tints = [navy, navy, lighten(navy, 0.25), navy]
        for offset in (90.0, -90.0, 0.0, 180.0):
            side = abs(offset) == 90.0
            shape = wing if side else [(p[0] if i in (0, 3) else r + 0.10, p[1]) for i, p in enumerate(wing)]
            body.fin(shape, 0.075, navy, front(offset), colors=tints, inset=0.025)
            if step >= 4 and side:
                body.box((0.09, 0.11, 0.15), (reach - 0.005, 0.0, 0.525), glow, bevel=0.0, mat=MAT_GLOW,
                         xf=rot_z(front(offset)))
    if step >= 4:
        porthole(body, r, 0.66, navy, lighten(glow, 0.25), frame_radius=0.10, pane_radius=0.065)
    if step == 5:
        canard = [(0.19, z_nose + 0.02), (0.40, z_nose - 0.01), (0.40, z_nose + 0.05), (0.15, z_nose + 0.22)]
        for offset in (90.0, -90.0):
            body.fin(canard, 0.065, accent, front(offset), inset=0.02,
                     colors=[accent, accent, lighten(accent, 0.3), accent])
        body.lathe([(0.04, z_top - 0.06), (0.03, z_top + 0.07), (0.0, z_top + 0.10)],
                   [white, white], segs=6, mat=MAT_METAL)
        z_top += 0.10

    lights = Part("Spin_Lights")
    light_blocks(lights, r + 0.03, z_b0 + 0.025, z_b1 - 0.025, lighten(glow, 0.15), count=6)
    feet = min(0.49 if step < 2 else 0.62, limit) * scale
    return _finish(model, body, lights, (z_b0 + z_b1) * 0.5, scale, 1.4, tier, t, "medium_range",
                   step, z_top, 0.66, feet * 0.9)


# --------------------------------------------------------------------------- family 32-37

# Booster cluster. Cone-shaped strap-ons lean on a slim core, so the rocket is widest at
# the foot. What each step adds:
#   0 (32) two short boosters, a round white nose
#   1 (33) taller boosters, a pointed nose in the accent colour, the roll pattern
#   2 (34) tall fat boosters with large fins
#   3 (35) four boosters
#   4 (36) a bulging payload fairing with a glowing window band
#   5 (37) the tallest boosters with accent noses, a spike on the fairing
# The turning part is Spin_Collar: a ring with beads that hugs the core above the boosters.
BC_SCALE = (0.88, 0.92, 0.96, 0.98, 1.0, 1.0)
BC_BOOST = ((2, 0.62, 0.135, 0.54), (2, 0.80, 0.14, 0.56), (2, 0.96, 0.155, 0.62),
            (4, 0.90, 0.145, 0.62), (4, 0.94, 0.15, 0.62), (4, 1.08, 0.155, 0.62))   # count, height, radius, fin reach
BC_NOSE = ((0.94, 1.20, 0.5), (1.04, 1.40, 0.85), (1.12, 1.50, 0.9), (1.10, 1.48, 0.9),
           (1.06, 1.52, 0.8), (1.14, 1.50, 0.8))          # fairing base, tip, ogive power


def build_booster_cluster(scene, tier):
    step = tier - 32
    t, blue, navy, accent, glow = _colours(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    scale = BC_SCALE[step]
    limit = MAX_REACH / scale
    white, red = rgb("white"), rgb("nose_red")
    r = 0.21
    count, b_height, b_radius, b_reach = BC_BOOST[step]
    z_nose, z_top, power = BC_NOSE[step]
    z_col = b_height + 0.09                           # the collar turns just above the booster tips
    r_nose = 0.275 if step >= 4 else r
    pts = [(0.13, 0.15), (0.19, 0.18), (r, 0.30), (r, z_col - 0.07), (r, z_col + 0.07)]
    if step >= 4:
        pts += [(r, z_nose - 0.10), (r_nose, z_nose - 0.02)]
    hard = len(pts)
    pts += [(r_nose, z_nose)] + ogive(r_nose, z_nose, z_top, rows=5, power=power)
    z_cap = pts[-3][1]
    z_fair = z_nose - 0.10 if step >= 4 else z_nose
    nose_col = white if step == 0 else accent

    def colour(z):
        if z >= z_cap and step >= 1:
            return mix(red, lighten(red, 0.2), (z - z_cap) / (z_top - z_cap))
        if z >= z_fair:
            return mix(nose_col, lighten(nose_col, 0.25), (z - z_fair) / (z_top - z_fair))
        if z >= z_col + 0.07:
            return white
        if z >= z_col - 0.07:
            return darken(navy, 0.2)
        if z < 0.30:
            return navy
        return mix(darken(blue, 0.10), blue, (z - 0.30) / (z_col - 0.37))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard + 1)))
    nozzle(body, 0.19, 0.03, 0.11, 0.17, rgb("gunmetal"), glow=glow, segs=8)
    if step >= 1:
        z_roll = z_fair - 0.03
        facet_band(body, r + 0.014, z_roll - 0.12, z_roll, [white, darken(navy, 0.2)], lip=0.014)
    if step >= 4:
        body.lathe([(r_nose + 0.014, z_nose + 0.03), (r_nose + 0.014, z_nose + 0.12)], [(glow, MAT_GLOW)],
                   segs=12)
    if step == 5:
        body.lathe([(0.04, z_top - 0.06), (0.03, z_top + 0.06), (0.0, z_top + 0.09)], [white, white],
                   segs=6, mat=MAT_METAL)
        z_top += 0.09

    sides = (90.0, -90.0) if count == 2 else (90.0, -90.0, 0.0, 180.0)
    b_nose = white if step < 5 else accent
    for offset in sides:
        reach = min(b_reach, limit) if abs(offset) == 90.0 else None
        cone_booster(body, front(offset), r, b_radius, b_height, blue, navy, b_nose,
                     b_nose if step < 2 else red, glow, reach)
    if count == 2:
        # The core still needs feet between the boosters: two short strakes.
        strake = [(0.15, 0.16), (0.36, 0.0), (0.52, 0.0), (0.52, 0.10), (0.17, 0.50)]
        four_fins(body, strake, 0.085, navy, fin_tints(navy, accent), skip=(90.0, -90.0))

    ring = Part("Spin_Collar")
    collar(ring, r + 0.055, z_col, lighten(glow, 0.1), beads=2 if step < 3 else 3)
    return _finish(model, body, ring, z_col, scale, -1.2, tier, t, "booster_cluster", step, z_top,
                   0.62, min(b_reach, limit) * scale * 0.9)


# --------------------------------------------------------------------------- family 38-43

# Multi-warhead bus. A stout hull flares into a round deck; on the deck stands a ring of
# small warheads round a tall centre one. What each step adds:
#   0 (38) three warheads, small fins
#   1 (39) four warheads, the roll pattern, a taller centre warhead
#   2 (40) five warheads on a wider deck, large swept fins
#   3 (41) six warheads; the centre one moves up onto a pedestal
#   4 (42) a glowing deck rim and glowing windows in the pedestal
#   5 (43) eight warheads on the widest deck, a spike on the centre warhead
# The turning part is Spin_Bus: the deck's ring of warheads turns like a carousel.
WB_SCALE = (0.88, 0.92, 0.95, 0.98, 1.0, 1.0)
WB_DECK = ((0.30, 0.82), (0.32, 0.86), (0.35, 0.88), (0.37, 0.90), (0.39, 0.92), (0.415, 0.92))  # radius, height
WB_COUNT = (3, 4, 5, 6, 6, 8)
WB_CENTRE = (0.40, 0.48, 0.50, 0.44, 0.44, 0.38)        # height of the centre warhead
WB_FIN_SMALL = [(0.19, 0.16), (0.36, 0.0), (0.51, 0.0), (0.51, 0.10), (0.21, 0.46)]
WB_FIN_BIG = [(0.19, 0.16), (0.42, 0.0), (0.62, 0.0), (0.62, 0.15), (0.21, 0.62)]


def build_warhead_bus(scene, tier):
    step = tier - 38
    t, blue, navy, accent, glow = _colours(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    scale = WB_SCALE[step]
    limit = MAX_REACH / scale
    white, red, steel = rgb("white"), rgb("nose_red"), rgb("steel")
    r = 0.25
    r_deck, z_deck = WB_DECK[step]
    z_flare = z_deck - 0.24
    pts = [(0.14, 0.15), (0.21, 0.18), (r, 0.30), (r, z_flare), (r_deck, z_deck - 0.09),
           (r_deck, z_deck), (r_deck - 0.035, z_deck + 0.02), (0.0, z_deck + 0.02)]
    rim = (lighten(glow, 0.1), MAT_GLOW) if step >= 4 else darken(navy, 0.15)

    def colour(z):
        if z < 0.30:
            return navy
        if z >= z_flare:
            return mix(blue, lighten(blue, 0.12), (z - z_flare) / 0.15)
        return mix(darken(blue, 0.10), blue, (z - 0.30) / (z_flare - 0.30))

    rows = rows_by_height(pts, colour)
    rows[4] = rim                                     # the rim of the deck
    rows[5] = darken(steel, 0.25)
    rows[6] = darken(steel, 0.35)                     # the deck itself
    body.lathe(pts, rows, segs=12, sharp=(1, 2, 3, 4, 5, 6))
    nozzle(body, 0.19, 0.03, 0.13, 0.20, rgb("gunmetal"), glow=glow)
    if step >= 1:
        facet_band(body, r + 0.014, 0.37, 0.50, [white, darken(navy, 0.2)], lip=0.014)
    fin_col = navy if step < 2 else accent
    outline = _clip(WB_FIN_SMALL if step < 2 else WB_FIN_BIG, limit)
    four_fins(body, outline, 0.09, fin_col, fin_tints(fin_col, lighten(fin_col, 0.3)))

    # The centre warhead, from step 3 on a pedestal.
    z_base = z_deck + 0.02
    r_c = 0.125
    if step >= 3:
        r_p, h_p = 0.17, 0.15
        body.lathe([(r_p, z_base), (r_p, z_base + h_p), (r_c, z_base + h_p + 0.04)],
                   [navy, darken(navy, 0.2)], segs=8, sharp=(1,))
        if step >= 4:
            facet_band(body, r_p + 0.012, z_base + 0.035, z_base + h_p - 0.03,
                       [(lighten(glow, 0.25), MAT_GLOW), None], segs=8, lip=0.012)
        z_base += h_p + 0.04
    z_tip = z_base + WB_CENTRE[step]
    centre = [(r_c, z_base), (r_c, z_base + 0.10)] + ogive(r_c, z_base + 0.10, z_tip, rows=4, power=0.9)
    body.lathe(centre, [darken(navy, 0.1), white, white, (red, lighten(red, 0.1)), red], segs=8,
               sharp=(1,))
    z_top = z_tip
    if step == 5:
        body.lathe([(0.035, z_tip - 0.05), (0.028, z_tip + 0.05), (0.0, z_tip + 0.08)], [white, white],
                   segs=6, mat=MAT_METAL)
        z_top += 0.08

    bus = Part("Spin_Bus", sheen=0.08)
    count = WB_COUNT[step]
    w_r = 0.095 if count < 8 else 0.085
    w_h = 0.30 + 0.01 * step
    ring = r_deck - w_r - 0.025
    for k in range(count):
        warhead(bus, front(360.0 * k / count), ring, z_deck + 0.02, w_r, w_h, white, red,
                darken(navy, 0.1))
    feet = min(0.51 if step < 2 else 0.62, limit) * scale
    return _finish(model, body, bus, z_deck + 0.02, scale, 0.9, tier, t, "warhead_bus", step, z_top,
                   0.56, feet * 0.9)


# --------------------------------------------------------------------------- family 44-49

# Heavy lifter. A fat barrel that stands over four engine bells, with stubby fins. Stages
# are stacked on it like a wedding cake. What each step adds:
#   0 (44) one fat stage with a dome nose
#   1 (45) a pointed white nose with a red tip, the roll pattern
#   2 (46) a second, narrower stage; larger fins
#   3 (47) a third stage: the stepped tower
#   4 (48) glowing engine rims and a glowing window band on the second stage
#   5 (49) an escape tower on top
# The turning part is Spin_Lights: four large lit windows that run round the barrel.
HL_SCALE = (0.88, 0.91, 0.94, 0.97, 1.0, 1.0)
HL_FIN_SMALL = [(0.31, 0.30), (0.45, 0.0), (0.58, 0.0), (0.58, 0.12), (0.31, 0.54)]
HL_FIN_BIG = [(0.31, 0.30), (0.44, 0.0), (0.62, 0.0), (0.62, 0.17), (0.31, 0.76)]


def build_heavy_lifter(scene, tier):
    step = tier - 44
    t, blue, navy, accent, glow = _colours(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    scale = HL_SCALE[step]
    limit = MAX_REACH / scale
    white, red, steel = rgb("white"), rgb("nose_red"), rgb("steel")
    r1, r2, r3 = 0.33, 0.245, 0.17
    # Stage tops, bottom to top; the last one carries the nose.
    if step == 0:
        stages, z_top, power = [(r1, 0.92)], 1.22, 0.5
    elif step == 1:
        stages, z_top, power = [(r1, 0.94)], 1.38, 0.8
    elif step == 2:
        stages, z_top, power = [(r1, 0.90), (r2, 1.18)], 1.50, 0.8
    elif step < 5:
        stages, z_top, power = [(r1, 0.86), (r2, 1.10), (r3, 1.28)], 1.52, 0.8
    else:                                            # room for the escape tower
        stages, z_top, power = [(r1, 0.84), (r2, 1.06), (r3, 1.22)], 1.43, 0.8
    pts = [(0.24, 0.25), (0.375, 0.27), (0.375, 0.36), (r1, 0.46)]
    marks = []                                       # (from, to, colour) blocks by height
    z_prev = 0.46
    for i, (radius, z_stage) in enumerate(stages):
        if i > 0:
            pts.append((radius, z_prev + 0.09))      # the shoulder between two stages
            marks.append((z_prev, z_prev + 0.09, darken(navy, 0.1)))
            z_prev += 0.09
        pts.append((radius, z_stage))
        tone = (blue, white, blue)[i]
        marks.append((z_prev, z_stage, tone))
        z_prev = z_stage
    hard = len(pts)
    r_top = stages[-1][0]
    pts += ogive(r_top, z_prev, z_top, rows=5, power=power)
    z_cap = pts[-3][1]
    nose_col = white if len(stages) != 2 else blue

    def colour(z):
        if z >= z_cap and step >= 1:
            return mix(red, lighten(red, 0.2), (z - z_cap) / (z_top - z_cap))
        if z >= z_prev:
            return mix(nose_col, lighten(nose_col, 0.2), (z - z_prev) / (z_top - z_prev))
        if z < 0.46:
            return navy
        for lo, hi, tone in marks:
            if lo <= z <= hi:
                return mix(darken(tone, 0.10), tone, (z - lo) / (hi - lo))
        return blue

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard)))
    # Four engine bells on the diagonals: the two front ones show side by side under the skirt.
    lip = (lighten(glow, 0.15), MAT_GLOW) if step >= 4 else None
    for offset in (45.0, -45.0, 135.0, -135.0):
        p = rot_z(front(offset)) @ move(0.20, 0.0, 0.0)
        bell(body, p.translation.x, p.translation.y, 0.30, 0.03, 0.07, 0.135, steel, glow, lip)
    z1 = stages[0][1]
    if step >= 1:
        facet_band(body, r1 + 0.014, z1 - 0.15, z1 - 0.03, [white, darken(navy, 0.2)], lip=0.014)
    if step >= 4:
        z2 = stages[1][1]
        body.lathe([(r2 + 0.014, z2 - 0.13), (r2 + 0.014, z2 - 0.05)], [(glow, MAT_GLOW)], segs=12)
    fin_col = navy if step < 2 else accent
    outline = _clip(HL_FIN_SMALL if step < 2 else HL_FIN_BIG, limit)
    four_fins(body, outline, 0.10, fin_col, fin_tints(fin_col, lighten(fin_col, 0.3)), edge_on=0.6)
    if step == 5:
        # Escape tower: a thin mast with a small rocket on top.
        body.lathe([(0.035, z_top - 0.06), (0.035, z_top + 0.03), (0.06, z_top + 0.05), (0.06, z_top + 0.09),
                    (0.0, z_top + 0.16)], [steel, steel, white, red], segs=6, mat=MAT_PAINT, sharp=(1, 2, 3))
        z_top += 0.16

    lights = Part("Spin_Lights")
    z_l0, z_l1 = 0.52, 0.66
    light_blocks(lights, r1 + 0.03, z_l0, z_l1, lighten(glow, 0.15), count=4)
    feet = min(0.58 if step < 2 else 0.62, limit) * scale
    return _finish(model, body, lights, (z_l0 + z_l1) * 0.5, scale, 1.1, tier, t, "heavy_lifter", step,
                   z_top, 0.66, feet * 0.9)


# --------------------------------------------------------------------------- tier 50

def build_bomb_050(scene):
    """Tier 50 Apex, the capstone of era II: the icon's fat nuke grown up. A deep blue
    teardrop with a gold nose cap and a crown of eight gold spikes, a gold trefoil towards
    the camera, large fins with gold leading edges, a gold tail ring.
    Moving parts: Spin_Halo (a tilted gold ring with three beads round the crown) and
    Pulse_Core (the jewel on the tip)."""
    t, blue, indigo, accent, glow = _colours(50)
    model = Model("bombs/bomb_050", "milestone", scene)
    body = Part("Body")
    gold, white = rgb("gold"), rgb("white")
    radius = 0.47
    z_bot, z_wide, z_top = 0.24, 0.80, 1.46
    pts = egg_profile(radius, z_bot, z_wide, z_top, 0.16, rows_low=4, rows_up=7, p_up=0.74)
    seam = 4 + 3                                     # the gold cap starts on this ring
    z_seam, r_seam = pts[seam][1], pts[seam][0]
    band = 0.05                                      # dark joint under the cap, as on tier 1
    below = pts[seam - 1]
    k = 1.0 - band / (z_seam - below[1])
    pts.insert(seam, (below[0] + (r_seam - below[0]) * k, z_seam - band))
    seam += 1

    def colour(z):
        if z >= z_seam - band:
            return darken(indigo, 0.45)
        return mix(mix(indigo, blue, 0.25), mix(blue, glow, 0.12), (z - z_bot) / (z_seam - z_bot))

    rows = rows_by_height(pts, colour)
    for i in range(seam, len(rows)):                 # the gold cap, lighter towards the tip
        rows[i] = (mix(gold, white, 0.08 * (i - seam)), MAT_METAL)
    surf = body.lathe(pts, rows, segs=16, sharp=(seam - 1, seam))
    # Crown: a raised gold band on the seam and eight spikes standing on it.
    body.lathe([(r_seam + 0.012, z_seam - 0.03), (r_seam + 0.03, z_seam), (r_seam + 0.02, z_seam + 0.07),
                (r_seam - 0.03, z_seam + 0.08)],
               [(darken(gold, 0.12), MAT_METAL), (gold, MAT_METAL), (lighten(gold, 0.15), MAT_METAL)],
               segs=16, sharp=(1, 2))
    crown(body, r_seam + 0.005, z_seam + 0.05, 0.25, 8, gold, lighten(gold, 0.35))
    body.trefoil(surf, front(), z_wide - 0.02, 0.215, lighten(gold, 0.1))

    # Tail: a gold ring and an engine bell between the fins.
    body.lathe([(0.0, 0.07), (0.15, 0.07), (0.185, 0.10), (0.185, 0.16), (0.14, 0.19), (0.14, 0.28)],
               [darken(gold, 0.45), (gold, MAT_METAL), (lighten(gold, 0.12), MAT_METAL),
                (gold, MAT_METAL), (darken(gold, 0.2), MAT_METAL)], segs=12, mat=MAT_METAL,
               sharp=(1, 2, 3, 4))
    fin_col = mix(indigo, accent, 0.35)
    outline = [(0.12, 0.16), (0.43, 0.0), (0.615, 0.0), (0.61, 0.14), (0.36, 0.66)]
    four_fins(body, outline, 0.10, fin_col, fin_tints(fin_col, accent), edge_on=0.5)
    xf = rot_z(front(90.0))                           # local x runs to the right on screen
    for side in (1.0, -1.0):
        bar = [(side * 0.385, 0.70), (side * 0.616, 0.17), (side * 0.585, 0.10), (side * 0.335, 0.66)]
        body.slab(bar, 0.062, gold, mat=MAT_METAL, xf=xf, top_color=lighten(gold, 0.2))
    model.add(body)

    # The jewel on the tip: a glowing ball in the tier's glow colour.
    jewel = Part("Pulse_Core")
    z_jewel = z_top + 0.07
    jewel.ball(0.095, (0.0, 0.0, z_jewel), lighten(glow, 0.45), segs=8, rings=4, mat=MAT_GLOW,
               scale=(1.0, 1.0, 1.15))
    model.add_moving(jewel, (0.0, 0.0, z_jewel))

    halo = Part("Spin_Halo")
    z_halo = z_seam + 0.02
    collar(halo, 0.455, z_halo, lighten(gold, 0.12), beads=3, bead_colour=lighten(glow, 0.5),
           tube=0.036, bead_radius=0.07, tilt_deg=13.0)
    model.add_moving(halo, (0.0, 0.0, z_halo), axis=(0.0, 0.0, 1.0), speed=-1.0)
    bomb_markers(model, z_jewel + 0.11, 0.07, z_wide)
    model.meta.update(tier=50, name=t["name"], hover=0.0, milestone=True, shadow_radius=0.58)
    return model


# --------------------------------------------------------------------------- table

FAMILIES = (
    (range(26, 32), build_medium_range),
    (range(32, 38), build_booster_cluster),
    (range(38, 44), build_warhead_bus),
    (range(44, 50), build_heavy_lifter),
)


def _family(builder, tier):
    return lambda scene: builder(scene, tier)


# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {"bomb_%03d" % tier: _family(builder, tier) for tiers, builder in FAMILIES for tier in tiers}
MODELS["bomb_050"] = build_bomb_050
