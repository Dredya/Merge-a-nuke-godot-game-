"""Era IV "Cosmic": tiers 76 to 99 in four generated families of six, and tier 100.

    76 to 81   star forge   a small sun clamped in the waist of the rocket
    82 to 87   nebula       a dark hull with star inlays that rises out of a glowing cloud
    88 to 93   quantum      a hull pinched round a light core, inside nested turning frames
    94 to 99   omega        a fat white and gold nuke with crown rings round a gold spire
    100        Singularity  a black sphere in a three-ring gold gimbal on a short rocket body

The end game. About 40 percent of each model glows, every model floats (hover in the
manifest) and has orbiting parts. They are still rockets: each one keeps a pointed nose in
another colour, a hull, fins and an engine bell.

The four families are told apart by where their mass sits in the outline:
  star forge  a ball in the MIDDLE          nebula  a lumpy cloud at the BOTTOM
  quantum     flat frames AROUND the waist  omega   a ringed spire on TOP of a fat hull
Inside a family every step adds a part that changes the outline (see the tables above
each builder). Colours come from data/nuke_tiers.json; the neighbours in this era differ
by a few degrees of hue only, so the shapes carry the difference.

All four families are drawn at design size (a rocket about 1.57 units tall) and scaled
down for the early steps, so size grows inside a family and drops at the next one.
"""
import colorsys
import math

from mn_core import (MAT_GLOW, MAT_METAL, Model, Part, az_vec, bomb_markers, darken, fin_tints,
                     four_fins, front, lighten, mix, move, nozzle, ogive, orbit_ring, rgb, rot_x,
                     rot_y, rot_z, rows_by_height, scale_outline, three_fins, tier_data)

RADIUS_LIMIT = 0.612        # a little inside the 0.62 of data/art_layout.json


# --------------------------------------------------------------------------- helpers
# (kept here because the shared files are not mine to edit; candidates for mn_core)

def arc_points(radius, z_centre, a0_deg, a1_deg, steps):
    """Profile points along a circle, for a ball that is part of a turned hull. Angles are
    measured from the equator, so -90 is the south pole; write them bottom -> top."""
    out = []
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        out.append((radius * math.cos(a), z_centre + radius * math.sin(a)))
    return out


def frame_ring(part, radius, half_w, half_h, tints, segs=4, xf=None, phase=0.0, mat=MAT_GLOW):
    """A polygonal ring with a rectangular bar: a square frame for segs=4, a hexagon for 6.
    Its corners lie at radius + half_w. tints = (underside, outside, top, inside): a glow
    material is unshaded, so the light and shade of the bar are painted."""
    pts = [(radius - half_w, -half_h), (radius + half_w, -half_h), (radius + half_w, half_h),
           (radius - half_w, half_h), (radius - half_w, -half_h)]
    part.lathe(pts, list(tints), segs=segs, mat=mat, xf=xf, phase=phase, sharp=(0, 1, 2, 3))


def gem(part, loc, radius, half_h, color, top=None, mat=MAT_GLOW, sides=4, xf=None, spin=0.0):
    """A bipyramid: a shard, a bead with corners, a star. Upper faces get the top colour."""
    top = lighten(color, 0.35) if top is None else top
    pts = [(0.0, 0.0, -half_h)]
    for i in range(sides):
        a = math.radians(spin) + math.tau * i / sides
        pts.append((radius * math.cos(a), radius * math.sin(a), 0.0))
    pts.append((0.0, 0.0, half_h))
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(0, 1 + j, 1 + i), (sides + 1, 1 + i, 1 + j)]
    place = move(*loc) if xf is None else xf @ move(*loc)
    part.solid(pts, faces, lambda centre, normal: top if normal.z > 0.0 else color, mat, place)


def stud(part, hull_radius, z, az_deg, width, height, color, proud=0.035, mat=MAT_GLOW):
    """A raised diamond on a 12-sided hull, on the facet at az_deg (a star inlay). Solid
    geometry, so it does not sink into the corners of a narrow hull as a decal would."""
    r = hull_radius * math.cos(math.pi / 12.0) - 0.006
    pts = [(r, 0.0, -height / 2), (r, width / 2, 0.0), (r, 0.0, height / 2), (r, -width / 2, 0.0),
           (r + proud, 0.0, 0.0)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]
    part.solid(pts, faces, lambda centre, normal: lighten(color, 0.3) if normal.z > 0.0 else color,
               mat, move(0.0, 0.0, z) @ rot_z(az_deg))


def sun_rays(part, count, r_in, r_out, z, width, thick, color, top):
    """Flat pointed rays round the Z axis, like the rays of a drawn sun. For a Spin_ part:
    the rays make the turning visible."""
    for i in range(count):
        pts = [(r_in, -width / 2, -thick / 2), (r_in, width / 2, -thick / 2),
               (r_in, width / 2, thick / 2), (r_in, -width / 2, thick / 2), (r_out, 0.0, 0.0)]
        faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]
        part.solid(pts, faces, lambda centre, normal: top if normal.z > 0.2 else color, MAT_GLOW,
                   move(0.0, 0.0, z) @ rot_z(front(360.0 * i / count)))


def spike(part, az_deg, r_base, z_base, r_tip, z_tip, width, depth, color, mat=MAT_METAL):
    """A four-sided point that stands on a hull (a point of a crown)."""
    pts = [(r_base - depth / 2, -width / 2, z_base), (r_base + depth / 2, -width / 2, z_base),
           (r_base + depth / 2, width / 2, z_base), (r_base - depth / 2, width / 2, z_base),
           (r_tip, 0.0, z_tip)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]
    part.solid(pts, faces, lambda centre, normal: lighten(color, 0.18) if normal.z > 0.3 else color,
               mat, rot_z(az_deg))


def omega_polys(radius, thick, steps=9):
    """The letter omega as flat polygons for Part.decal(): an arc open at the bottom and
    two feet. u runs to the right, v up."""
    polys = []
    r_in, r_out = radius - thick / 2, radius + thick / 2
    a0, a1 = -52.0, 232.0
    for i in range(steps):
        b0 = math.radians(a0 + (a1 - a0) * i / steps)
        b1 = math.radians(a0 + (a1 - a0) * (i + 1) / steps)
        polys.append([(r_in * math.cos(b0), r_in * math.sin(b0)), (r_out * math.cos(b0), r_out * math.sin(b0)),
                      (r_out * math.cos(b1), r_out * math.sin(b1)), (r_in * math.cos(b1), r_in * math.sin(b1))])
    y1 = radius * math.sin(math.radians(a0)) + thick * 0.2
    y0 = y1 - thick
    x_in = r_in * math.cos(math.radians(a0)) - thick * 0.15
    for side in (1.0, -1.0):
        xa, xb = side * x_in, side * (radius * 1.22)
        lo, hi = min(xa, xb), max(xa, xb)
        polys.append([(lo, y0), (hi, y0), (hi, y1), (lo, y1)])
    return polys


def rainbow_band(part, radius, half_h, bulge, segs, xf, value=1.0, saturation=0.5):
    """A band round the Z axis whose hue runs once round the circle (the seam of the
    Singularity). The colours are pastel on purpose: the game shifts the hue of a Hue_
    part by tinting its material, and a pale colour survives every tint."""
    rings = []
    profile = [(radius, -half_h), (radius + bulge, -half_h * 0.45), (radius + bulge, half_h * 0.45),
               (radius, half_h)]
    for r, z in profile:
        ring = []
        for s in range(segs):
            a = math.tau * s / segs
            ring.append(part.vert((r * math.cos(a), r * math.sin(a), z), xf))
        rings.append(ring)
    hues = [colorsys.hsv_to_rgb(s / segs, saturation, value) for s in range(segs)]
    for i in range(len(profile) - 1):
        k = 0.82 if i != 1 else 1.0            # the two chamfers a little darker
        for s in range(segs):
            s2 = (s + 1) % segs
            c0 = tuple(c * k for c in hues[s])
            c1 = tuple(c * k for c in hues[s2])
            part.face((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]), None, MAT_GLOW,
                      colors=(c0, c1, c1, c0))


def _finish(model, body, movers, scale, height, nozzle_z, fx_z):
    """Scales a model that was drawn at design size, adds it and its markers.
    movers: (part, pivot, axis, speed) for each moving part, drawn at design size too."""
    body.scale_all(scale)
    model.add(body)
    for part, pivot, axis, speed in movers:
        part.scale_all(scale)
        model.add_moving(part, tuple(c * scale for c in pivot), axis=axis, speed=speed)
    bomb_markers(model, height * scale, nozzle_z * scale, fx_z * scale)


# --------------------------------------------------------------------------- 76-81 star forge

# A rocket that carries a small sun in its waist: tail and engine, a cup, the star, a cap,
# the nose. Dark iron clamps and four bars hold the star. One function, six steps:
#   0 (76) short and round: dome nose, stubby fins, two sparks circle the star
#   1 (77) tall: long pale nose, an iron band round the star, wider fins, three sparks
#   2 (78) the sparks become a turning corona of six rays: the waist gets points
#   3 (79) two iron horns rise beside the nose, with hot tips: a trident top
#   4 (80) the star is its own pulsing part, eight long rays, a wide bell with a glowing
#          lip, a white-hot nose tip
#   5 (81) the horns carry two small stars of their own: three suns on one rocket
FORGE_SCALE = (0.84, 0.88, 0.92, 0.96, 1.0, 1.0)


def build_star_forge(scene, tier):
    step = tier - 76
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    k = FORGE_SCALE[step]
    limit = RADIUS_LIMIT / k
    violet, dark, pink = rgb(t["color"]), rgb(t["color_secondary"]), rgb(t["color_accent"])
    iron = mix(dark, "gunmetal", 0.62)
    hot = lighten(pink, 0.62)
    zc, rs, cut = 0.80, 0.33, 35.0           # the star: centre, radius, how far cup and cap reach
    star = arc_points(rs, zc, -cut, cut, 4)
    r_cut, z_lo = star[0]
    z_hi = star[-1][1]
    pulse = step >= 4                         # from step 4 the star is a part of its own
    z_neck = 1.14
    z_top, power = (1.36, 0.6) if step == 0 else (1.57, 0.9)

    pts = [(0.14, 0.16), (0.23, 0.22), (0.23, 0.40), (0.33, 0.52), (0.345, z_lo)]
    i_lo = len(pts)
    pts += [star[0], star[-1]] if pulse else star
    i_hi = len(pts) - 1
    pts += [(0.345, z_hi), (0.345, 1.045), (0.24, z_neck)]
    pts += ogive(0.24, z_neck, z_top, rows=4, power=power)
    nose = violet if step == 0 else mix(violet, "white", 0.72)

    def colour(z):
        if z >= z_neck:
            return mix(nose, lighten(nose, 0.3), (z - z_neck) / (z_top - z_neck))
        if z >= 0.40:
            return iron
        return mix(darken(violet, 0.3), violet, (z - 0.16) / 0.24)

    rows = rows_by_height(pts, colour)
    rows[i_lo - 1] = lighten(iron, 0.16)      # the rim of the cup
    rows[i_hi + 2] = lighten(iron, 0.10)      # the slope of the cap
    for j in range(i_hi - i_lo):
        tint = mix(pink, hot, (j + 0.5) / (i_hi - i_lo))
        rows[i_lo + j] = darken(iron, 0.3) if pulse else (tint, MAT_GLOW)
    if step >= 4:
        rows[-1] = rows[-2] = (hot, MAT_GLOW)
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, i_lo + 1)) + (i_hi, i_hi + 1, i_hi + 2, i_hi + 3))

    # The cage: four bars from cup to cap, and from step 1 a clamp band round the equator.
    for offset in (45.0, -45.0, 135.0, -135.0):
        body.box((0.07, 0.10, z_hi - z_lo + 0.05), (0.352, 0.0, zc), lighten(iron, 0.08), bevel=0.0,
                 xf=rot_z(front(offset)))
    if step >= 1:
        body.lathe([(rs - 0.005, zc - 0.055), (rs + 0.028, zc - 0.035), (rs + 0.028, zc + 0.035),
                    (rs - 0.005, zc + 0.055)], [darken(iron, 0.2), iron, lighten(iron, 0.2)],
                   segs=12, sharp=(1, 2))

    if step >= 4:
        nozzle(body, 0.23, 0.0, 0.15, 0.30, iron, glow=hot, lip=(pink, MAT_GLOW))
    else:
        nozzle(body, 0.20, 0.02, 0.13, 0.21, rgb("gunmetal"), glow=hot)
    reach = min((0.44, 0.50, 0.56, 0.56, 0.58, 0.58)[step], limit)
    outline = [(0.18, 0.20), (reach - 0.16, 0.05), (reach, 0.05), (reach, 0.17), (0.19, 0.47)]
    three_fins(body, outline, 0.085, violet, fin_tints(violet, lighten(violet, 0.3)))

    z_peak = z_top
    if step >= 3:
        # Horns: two claws in full profile beside the nose.
        horn = [(0.24, 1.00), (0.43, 1.05), (0.50, 1.40), (0.37, 1.20), (0.24, 1.13)]
        tints = [iron, iron, mix(iron, violet, 0.6), iron, iron]
        for offset in (90.0, -90.0):
            body.fin(horn, 0.09, iron, front(offset), colors=tints, inset=0.025)
            if step >= 5:
                body.ball(0.095, (0.50, 0.0, 1.455), hot, segs=8, rings=4, mat=MAT_GLOW,
                          xf=rot_z(front(offset)), rows=[pink, mix(pink, hot, 0.5), hot, hot])
            else:
                gem(body, (0.50, 0.0, 1.42), 0.05, 0.075, pink, hot, xf=rot_z(front(offset)))

    movers = []
    if pulse:
        core = Part("Pulse_Star")
        core.ball(rs, (0.0, 0.0, zc), hot, segs=12, rings=6, mat=MAT_GLOW,
                  rows=[mix(pink, hot, i / 5.0) for i in range(6)])
        movers.append((core, (0.0, 0.0, zc), (0.0, 0.0, 1.0), 0.0))
    if step >= 2:
        corona = Part("Spin_Corona")
        count = 6 if step < 4 else 8
        r_out = min((0.0, 0.0, 0.55, 0.57, 0.61, 0.61)[step], limit)
        sun_rays(corona, count, rs + 0.02, r_out, zc, 0.20 if count == 6 else 0.17, 0.09, pink, hot)
        movers.append((corona, (0.0, 0.0, zc), (0.0, 0.0, 1.0), 0.8))
    else:
        sparks = Part("Spin_Sparks")
        orbit_ring(sparks, 0.50, zc, hot, beads=2 + step, bead_color=hot, bead_radius=0.075,
                   tilt_deg=14.0, ring=False)
        movers.append((sparks, (0.0, 0.0, zc), (0.0, 0.0, 1.0), 1.5))
    _finish(model, body, movers, k, max(z_peak, 1.55 if step >= 5 else 0.0), 0.02, zc)
    model.meta.update(tier=tier, name=t["name"], hover=0.12, family="star_forge", step=step,
                      shadow_radius=round(0.40 + 0.025 * step, 3))
    return model


# --------------------------------------------------------------------------- 82-87 nebula

# A slim dark rocket with star inlays that stands in a glowing cloud. The cloud is one
# moving part (Spin_Nebula): lumps that turn slowly round the tail. Six steps:
#   0 (82) short, a round nose with a light on its tip, a small cloud of four puffs
#   1 (83) tall and pointed, a glowing band, more stars, five puffs
#   2 (84) two glowing crescent wings swept forward (their tips point up), six puffs
#   3 (85) an arm of the cloud climbs the hull in a spiral, larger fins
#   4 (86) three star gems circle the nose (Spin_Stars)
#   5 (87) a four-pointed star stands on the nose as a beacon (Pulse_Beacon)
NEBULA_SCALE = (0.86, 0.90, 0.94, 0.97, 1.0, 1.0)
# Puffs of the cloud ring: (count, distance from the axis, radius of a large puff)
NEBULA_CLOUD = ((4, 0.24, 0.155), (5, 0.27, 0.175), (6, 0.31, 0.19), (6, 0.33, 0.20),
                (6, 0.34, 0.205), (7, 0.36, 0.21))
# The spiral arm from step 3: (degrees round the hull, distance, height, radius)
NEBULA_ARM = ((150.0, 0.31, 0.46, 0.15), (205.0, 0.27, 0.64, 0.12), (258.0, 0.25, 0.80, 0.095))
# Star inlays on the camera side: (degrees from the front, height)
NEBULA_STARS = ((0.0, 0.56), (-30.0, 0.70), (30.0, 0.44), (30.0, 0.96), (-30.0, 0.42), (0.0, 0.98),
                (60.0, 0.66))


def build_nebula(scene, tier):
    step = tier - 82
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    k = NEBULA_SCALE[step]
    limit = RADIUS_LIMIT / k
    violet, dark, pink, glow = (rgb(t[key]) for key in ("color", "color_secondary", "color_accent",
                                                        "glow_color"))
    night_lo = mix(dark, "graphite", 0.72)
    night_hi = mix(dark, "graphite", 0.42)
    starlight = lighten(pink, 0.6)
    r = 0.20
    band = step >= 1
    z_b0, z_b1 = 0.80, 0.88
    if step == 0:
        z_sh, z_top, power = 0.92, 1.30, 0.7
    elif step == 5:                      # room for the beacon under the height limit
        z_sh, z_top, power = 1.00, 1.30, 0.85
    else:
        z_sh, z_top, power = 1.02, 1.57, 0.95
    pts = [(0.11, 0.10), (0.18, 0.14), (r, 0.28)]
    if band:
        pts += [(r, z_b0), (r + 0.018, z_b0 + 0.008), (r + 0.018, z_b1 - 0.008), (r, z_b1)]
    hard = len(pts)
    pts += [(r, z_sh)] + ogive(r, z_sh, z_top, rows=5, power=power)

    def colour(z):
        return mix(night_lo, night_hi, min(1.0, max(0.0, (z - 0.10) / (z_top - 0.10))))

    rows = rows_by_height(pts, colour)
    if band:
        rows[4] = (mix(glow, pink, 0.4), MAT_GLOW)
    rows[-1] = rows[-2] = (starlight, MAT_GLOW)           # the light on the nose
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard + 1)))
    nozzle(body, 0.16, 0.02, 0.10, 0.16, rgb("gunmetal"), glow=starlight, segs=8)

    # Fins above the cloud, so they stay clear of it: dark, with a lit outer corner.
    reach = min((0.42, 0.47, 0.50, 0.56, 0.56, 0.58)[step], limit)
    fin_col = mix(dark, "graphite", 0.25)
    outline = [(0.15, 0.32), (reach - 0.13, 0.27), (reach, 0.27), (reach, 0.39), (0.16, 0.74)]
    three_fins(body, outline, 0.08, fin_col, fin_tints(fin_col, glow))

    for az, z in NEBULA_STARS[:(3, 5, 5, 6, 7, 7)[step]]:
        if z > z_sh - 0.03 or (band and z_b0 - 0.07 < z < z_b1 + 0.07):
            continue
        stud(body, r, z, front(az), 0.095, 0.14, starlight)

    if step >= 2:
        # Crescent wings: swept forward, the tips point up. Glow, pale at the root.
        wing = [(0.16, 0.93), (0.40, 1.00), (0.55, 1.27), (0.38, 1.14), (0.16, 1.13)]
        tints = [starlight, mix(glow, pink, 0.5), glow, mix(glow, pink, 0.4), starlight]
        if step == 5:
            wing = [(rr, z - 0.06) for rr, z in wing]
        for offset in (90.0, -90.0):
            body.fin(wing, 0.07, glow, front(offset), mat=MAT_GLOW, colors=tints, root_dark=1.0,
                     inset=0.02)

    # The cloud: one Spin_ part, so the lumps drift round the tail.
    cloud = Part("Spin_Nebula")
    tones = [mix(glow, dark, 0.38), glow, mix(glow, pink, 0.55), lighten(pink, 0.42)]
    count, ring_r, size = NEBULA_CLOUD[step]
    for i in range(count):
        big = i % 2 == 0
        s = size if big else size * 0.8
        az = front(25.0 + 360.0 * i / count)
        loc = az_vec(az, ring_r if big else ring_r * 0.93, 0.8 * s + 0.015)
        if big:
            cloud.ball(s, tuple(loc), glow, segs=8, rings=4, mat=MAT_GLOW, scale=(1.0, 1.0, 0.8), rows=tones)
        else:
            cloud.ball(s, tuple(loc), glow, segs=6, rings=4, mat=MAT_GLOW, scale=(1.0, 1.0, 0.8), rows=tones)
    if step >= 3:
        for az, dist, z, s in NEBULA_ARM:
            cloud.ball(s, tuple(az_vec(front(az), dist, z)), glow, segs=6, rings=4, mat=MAT_GLOW,
                       scale=(1.0, 1.0, 0.85), rows=tones)
    movers = [(cloud, (0.0, 0.0, 0.2), (0.0, 0.0, 1.0), 0.45)]

    z_peak = z_top
    if step >= 4:
        stars = Part("Spin_Stars")
        z_orbit = 1.40 if step == 4 else 1.385     # step 5: they circle the beacon
        place = move(0.0, 0.0, z_orbit) @ rot_z(front()) @ rot_x(9.0)
        for i in range(3):
            gem(stars, (0.36, 0.0, 0.0), 0.065, 0.12, mix(glow, pink, 0.5), starlight,
                xf=place @ rot_z(40.0 + 120.0 * i))
        movers.append((stars, (0.0, 0.0, z_orbit), (0.0, 0.0, 1.0), -1.3))
    if step >= 5:
        # The beacon: two crossed bipyramids make a four-pointed star that faces the camera.
        beacon = Part("Pulse_Beacon")
        z_star = 1.385
        gem(beacon, (0.0, 0.0, z_star), 0.075, 0.20, starlight, rgb("white"))
        gem(beacon, (0.0, 0.0, 0.0), 0.075, 0.20, starlight, rgb("white"),
            xf=move(0.0, 0.0, z_star) @ rot_z(front(90.0)) @ rot_y(90.0))
        movers.append((beacon, (0.0, 0.0, z_star), (0.0, 0.0, 1.0), 0.0))
        z_peak = z_star + 0.20
    _finish(model, body, movers, k, z_peak, 0.02, 0.7)
    model.meta.update(tier=tier, name=t["name"], hover=0.12, family="nebula", step=step,
                      shadow_radius=round(0.40 + 0.025 * step, 3))
    return model


# --------------------------------------------------------------------------- 88-93 quantum

# A silver rocket whose hull is pinched in the middle round a column of light, inside flat
# square frames that turn in tilted planes. Each frame turns about its own normal, so its
# plane stays where it is and only its corners travel. Six steps:
#   0 (88) dome nose, one small frame
#   1 (89) pointed nose in the tier colour, the frame grows to the full width
#   2 (90) a second, smaller frame turns the other way inside the first: nested
#   3 (91) the fins become open frames too; the big frame carries two bright nodes
#   4 (92) a third frame turns round the nose
#   5 (93) the nose floats on a second column of light and carries an aerial with a gem
QUANTUM_SCALE = (0.86, 0.90, 0.94, 0.97, 1.0, 1.0)


def build_quantum(scene, tier):
    step = tier - 88
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    k = QUANTUM_SCALE[step]
    limit = RADIUS_LIMIT / k
    magenta, dark, pink, glow = (rgb(t[key]) for key in ("color", "color_secondary", "color_accent",
                                                         "glow_color"))
    silver_lo, silver_hi = lighten("steel", 0.18), lighten("steel", 0.62)
    light = lighten(glow, 0.45)
    r, rc = 0.25, 0.14                     # hull and light column
    z_c0, z_c1 = 0.60, 1.00                # the pinch
    zc = 0.80
    z_nose = 1.18
    split = step >= 5                      # the nose floats on a second column
    z_top, power = (1.40, 0.58) if step == 0 else (1.47, 0.85) if split else (1.57, 0.9)
    pts = [(0.13, 0.14), (0.21, 0.18), (r, 0.30), (r, 0.36), (r, 0.44), (r, 0.50), (r + 0.02, 0.51),
           (r + 0.02, 0.59), (rc, z_c0), (rc, z_c1), (r + 0.02, 1.01), (r + 0.02, 1.09), (r, 1.10)]
    i_core = 8
    if split:
        z_nose = 1.26
        pts += [(r, 1.15), (0.11, 1.16), (0.11, 1.25), (r, z_nose)]
    else:
        pts += [(r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=4, power=power)
    nose = silver_hi if step == 0 else magenta

    def colour(z):
        if z >= z_nose:
            return mix(nose, lighten(nose, 0.35), (z - z_nose) / (z_top - z_nose))
        if z >= z_c1:
            return dark if z < 1.095 else silver_hi
        if z > 0.505:
            return dark
        if 0.36 <= z <= 0.44:
            return magenta
        return mix(silver_lo, silver_hi, (z - 0.14) / 0.36)

    rows = rows_by_height(pts, colour)
    rows[i_core] = (light, MAT_GLOW)
    rows[i_core - 1] = lighten(dark, 0.15)
    if split:
        rows[14] = (light, MAT_GLOW)
        rows[13] = lighten(silver_hi, 0.1)
        rows[15] = darken(magenta, 0.25)
    if step == 0:
        rows[-1] = rows[-2] = mix(magenta, "white", 0.15)     # a cap in the tier colour
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard + 1)))
    nozzle(body, 0.18, 0.02, 0.12, 0.20, rgb("gunmetal"), glow=light)

    if step >= 3:
        # Open fins: three bars each, in full profile, with strakes front and back.
        outer = [(0.20, 0.05), (0.57, 0.05), (0.57, 0.38), (0.20, 0.57)]
        inner = [(0.20, 0.13), (0.495, 0.13), (0.495, 0.345), (0.20, 0.49)]
        for offset in (90.0, -90.0):
            for i in range(3):
                bar = [outer[i], outer[i + 1], inner[i + 1], inner[i]]
                body.slab(bar, 0.04, magenta, xf=rot_z(front(offset)), top_color=lighten(magenta, 0.25))
        strake = [(0.20, 0.18), (0.34, 0.05), (0.46, 0.05), (0.46, 0.16), (0.22, 0.48)]
        for offset in (0.0, 180.0):
            body.fin(scale_outline(strake, 0.45), 0.085, magenta, front(offset), colors=fin_tints(magenta))
    else:
        reach = min(0.44 + 0.03 * step, limit)
        outline = [(0.20, 0.18), (reach - 0.14, 0.04), (reach, 0.04), (reach, 0.15), (0.22, 0.48)]
        four_fins(body, outline, 0.085, magenta, fin_tints(magenta))

    # The frames. Tilted about the line that points at the camera; each turns about its normal.
    tints = (mix(glow, dark, 0.55), mix(glow, dark, 0.12), lighten(glow, 0.5), mix(glow, dark, 0.3))
    movers = []

    def add_frame(name, radius, z, tilt, speed, phase, nodes=False, half_w=0.045, half_h=0.05):
        part = Part(name)
        base = rot_z(front()) @ rot_x(tilt)
        place = move(0.0, 0.0, z) @ base
        frame_ring(part, radius, half_w, half_h, tints, segs=4, xf=place, phase=phase)
        if nodes:
            for turn in (0.0, 180.0):
                part.box((0.13, 0.13, 0.13), (radius, 0.0, 0.0), light, bevel=0.0, mat=MAT_GLOW,
                         xf=place @ rot_z(phase + turn), top_color=rgb("white"))
        normal = base @ az_vec(0.0, 0.0, 1.0)
        movers.append((part, (0.0, 0.0, z), tuple(normal), speed))

    big = 0.46 if step == 0 else min(0.555, limit - 0.05)
    add_frame("Spin_FrameA", big, zc, 14.0 if step == 0 else 20.0, 0.9, 90.0, nodes=step >= 3)
    if step >= 2:
        add_frame("Spin_FrameB", 0.33, zc, -24.0, -1.4, 45.0)
    if step >= 4:
        add_frame("Spin_FrameC", 0.40, 1.345 if not split else 1.40, 0.0, 0.7, 45.0, half_w=0.04,
                  half_h=0.04)
    z_peak = z_top
    if split:
        # Aerial: a short mast with a gem, so the outline ends in a point of its own.
        body.lathe([(0.035, z_top - 0.07), (0.03, z_top + 0.03)], [silver_hi], segs=6, mat=MAT_METAL)
        gem(body, (0.0, 0.0, z_top + 0.07), 0.055, 0.055, light, rgb("white"))
        z_peak = z_top + 0.125
    _finish(model, body, movers, k, z_peak, 0.02, zc)
    model.meta.update(tier=tier, name=t["name"], hover=0.12, family="quantum", step=step,
                      shadow_radius=round(0.42 + 0.02 * step, 3))
    return model


# --------------------------------------------------------------------------- 94-99 omega

# The last family: a fat white nuke with a gold skirt, a glowing belt and a gold spire for
# a nose. Crown rings of light turn round the spire. Six steps:
#   0 (94) short spire, one crown ring, small fins
#   1 (95) a gold collar with six crown points, a taller spire
#   2 (96) larger fins with gold tips, the omega sign on the hull
#   3 (97) a second crown ring above the first
#   4 (98) two gold blades sweep up from the shoulders
#   5 (99) a third crown ring and a glowing tip: the full regalia
OMEGA_SCALE = (0.88, 0.91, 0.94, 0.97, 1.0, 1.0)
# Crown rings round the spire: (radius, height, tilt in degrees, sides, speed)
OMEGA_RINGS = ((0.27, 1.20, 8.0, 14, 1.0), (0.20, 1.34, -9.0, 12, -1.3), (0.13, 1.465, 7.0, 10, 1.7))


def build_omega(scene, tier):
    step = tier - 94
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    k = OMEGA_SCALE[step]
    limit = RADIUS_LIMIT / k
    magenta, dark, pink, glow = (rgb(t[key]) for key in ("color", "color_secondary", "color_accent",
                                                         "glow_color"))
    white, gold = rgb("white"), rgb("gold")
    cream = mix(white, gold, 0.16)
    halo = lighten(gold, 0.42)
    crown = step >= 1
    z_top = 1.42 if step == 0 else 1.58
    pts = [(0.15, 0.18), (0.29, 0.25), (0.385, 0.42), (0.40, 0.50), (0.40, 0.62), (0.385, 0.74),
           (0.33, 0.90), (0.345, 0.905), (0.30, 0.975), (0.285, 0.98), (0.17, 1.08)]
    if step == 0:
        pts += [(0.10, 1.13), (0.07, 1.27), (0.0, z_top)]
    else:
        pts += [(0.105, 1.13), (0.085, 1.30), (0.06, 1.45), (0.0, z_top)]
    belt = mix(glow, pink, 0.25)
    rows = [(gold, MAT_METAL), (cream, mix(cream, white, 0.5)), (mix(cream, white, 0.5), white),
            (belt, MAT_GLOW), white, (white, lighten(white, 0.5)),
            white if not crown else (darken(gold, 0.2), MAT_METAL),
            white if not crown else (gold, MAT_METAL),
            white if not crown else (lighten(gold, 0.15), MAT_METAL), lighten(white, 0.5)]
    spire = len(pts) - 1 - len(rows)
    rows += [(mix(gold, lighten(gold, 0.25), i / max(1, spire - 1)), MAT_METAL) for i in range(spire)]
    if step >= 5:
        rows[-1] = (lighten(glow, 0.5), MAT_GLOW)
    surf = body.lathe(pts, rows, segs=12, sharp=(1, 3, 4, 6, 7, 8, 9, 10))
    nozzle(body, 0.21, 0.02, 0.15, 0.24, darken(gold, 0.15), glow=lighten(glow, 0.3))

    reach = min((0.52, 0.54, 0.60, 0.60, 0.61, 0.61)[step], limit)
    top = 0.56 if step < 2 else 0.66
    outline = [(0.24, 0.22), (reach - 0.15, 0.04), (reach, 0.04), (reach, 0.17), (0.33, top)]
    four_fins(body, outline, 0.09, white, fin_tints(white, gold if step >= 2 else cream))

    if crown:
        for i in range(6):
            spike(body, front(90.0 + 60.0 * i), 0.305, 0.95, 0.335, 1.17, 0.12, 0.09, gold)
    if step >= 2:
        body.decal(surf, front(), 0.78, omega_polys(0.085, 0.045), magenta, mat=MAT_GLOW)
    if step >= 4:
        blade = [(0.30, 0.80), (0.50, 0.90), (0.585, 1.22), (0.43, 1.02), (0.30, 0.97)]
        blade = [(min(rr, limit), z) for rr, z in blade]
        for offset in (90.0, -90.0):
            body.fin(blade, 0.08, gold, front(offset), mat=MAT_METAL, inset=0.025,
                     colors=[gold, gold, lighten(gold, 0.3), gold, gold])

    movers = []
    count = (1, 1, 1, 2, 2, 3)[step]
    for i in range(count):
        radius, z, tilt, sides, speed = OMEGA_RINGS[i]
        if step == 0:
            radius, z = 0.23, 1.19
        ring = Part("Spin_Crown%s" % "ABC"[i])
        place = move(0.0, 0.0, z) @ rot_z(front()) @ rot_x(tilt)
        ring.torus(radius, 0.032, halo, segs=sides, tube=4, xf=place)
        for turn in (60.0, 240.0):
            gem(ring, (radius, 0.0, 0.0), 0.06, 0.07, belt, lighten(belt, 0.5), xf=place @ rot_z(turn))
        movers.append((ring, (0.0, 0.0, z), (0.0, 0.0, 1.0), speed))
    _finish(model, body, movers, k, z_top, 0.02, 0.62)
    model.meta.update(tier=tier, name=t["name"], hover=0.12, family="omega", step=step,
                      shadow_radius=round(0.46 + 0.02 * step, 3))
    return model


# --------------------------------------------------------------------------- tier 100

# Drawn at the size of an ordinary bomb and scaled by this factor: it fills the tier-100
# envelope of data/art_layout.json (radius 0.62, height 1.9). The game must not scale it again.
SINGULARITY_SCALE = 1.3


def build_bomb_100(scene):
    """Tier 100 Singularity, the last bomb of the game: a black sphere held in a gimbal of
    three gold rings on a short white and gold rocket body.
    Moving parts (five): Spin_GimbalOuter, Spin_GimbalMid, Spin_GimbalInner (each ring
    tumbles about its own axis through the sphere), Hue_Seam (the rainbow seam of the
    sphere) and Spin_SingularityShards (four shards that circle the neck; a test of the
    game looks for this name)."""
    t = tier_data(100)
    model = Model("bombs/bomb_100", "tier_100", scene)
    body = Part("Body")
    s = SINGULARITY_SCALE
    white, gold, cyan = rgb(t["color"]), rgb(t["color_secondary"]), rgb(t["color_accent"])
    cream = mix(white, gold, 0.14)
    black = rgb("black")
    zc, rs = 0.950, 0.265                   # the sphere (its foot just clears the cup at 0.68)

    # Short rocket body with a glowing window band, a gold neck and a cup for the gimbal.
    r = 0.25
    pts = [(0.11, 0.13), (0.19, 0.16), (r, 0.27), (r, 0.33), (r + 0.014, 0.335), (r + 0.014, 0.395),
           (r, 0.40), (r, 0.47), (0.19, 0.54), (0.115, 0.57), (0.115, 0.61), (0.175, 0.65),
           (0.175, 0.68), (0.11, 0.68), (0.0, 0.655)]
    rows = [(darken(gold, 0.25), MAT_METAL), (gold, MAT_METAL), (cream, white), white, (cyan, MAT_GLOW),
            white, white, (white, lighten(white, 0.5)), (gold, MAT_METAL), (darken(gold, 0.2), MAT_METAL),
            (gold, MAT_METAL), (lighten(gold, 0.2), MAT_METAL), (lighten(gold, 0.1), MAT_METAL),
            (darken(gold, 0.45), MAT_METAL)]
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, 14)))
    nozzle(body, 0.15, 0.015, 0.11, 0.19, rgb("gunmetal"), glow=lighten(cyan, 0.3), lip=(cyan, MAT_GLOW))
    outline = [(0.19, 0.15), (0.33, 0.0), (0.468, 0.0), (0.468, 0.11), (0.21, 0.46)]
    four_fins(body, outline, 0.075, white, fin_tints(white, gold))
    for offset in (90.0, -90.0):
        body.box((0.07, 0.10, 0.085), (0.433, 0.0, 0.16), cyan, bevel=0.0, mat=MAT_GLOW,
                 xf=rot_z(front(offset)))

    # The sphere: black, a little lighter towards the top so that it reads as a ball.
    body.ball(rs, (0.0, 0.0, zc), black, segs=16, rings=8,
              rows=[mix(black, "#2A2F5A", i / 7.0 * 0.55) for i in range(8)])
    model_parts = []

    seam = Part("Hue_Seam")
    rainbow_band(seam, rs - 0.012, 0.05, 0.035, 16, move(0.0, 0.0, zc) @ rot_z(front()) @ rot_x(-16.0))
    model_parts.append((seam, (0.0, 0.0, zc), (0.0, 0.0, 1.0), 0.0))

    # The gimbal. Every ring lies in a plane through its own axis, so it tumbles as it turns.
    centre = move(0.0, 0.0, zc)
    outer = Part("Spin_GimbalOuter")         # upright, facing the camera; turns about the mast
    outer.torus(0.42, 0.023, gold, segs=24, tube=4, mat=MAT_METAL, xf=centre @ rot_z(front()) @ rot_y(90.0))
    # The gem sits right on the ring, so that x1.3 the model stays inside the 1.9 envelope.
    gem(outer, (0.0, 0.0, zc + 0.42 + 0.023 + 0.02), 0.035, 0.045, gold, lighten(gold, 0.3), mat=MAT_METAL)
    model_parts.append((outer, (0.0, 0.0, zc), (0.0, 0.0, 1.0), 0.5))
    mid = Part("Spin_GimbalMid")             # nearly level; tumbles about the left-right axis
    mid.torus(0.372, 0.022, lighten(gold, 0.08), segs=20, tube=4, mat=MAT_METAL,
              xf=centre @ rot_z(front(90.0)) @ rot_x(22.0))
    model_parts.append((mid, (0.0, 0.0, zc), tuple(az_vec(front(90.0))), -0.9))
    inner = Part("Spin_GimbalInner")         # steep; rolls about the line that points at the camera
    inner.torus(0.325, 0.021, lighten(gold, 0.16), segs=18, tube=4, mat=MAT_METAL,
                xf=centre @ rot_z(front()) @ rot_x(58.0))
    model_parts.append((inner, (0.0, 0.0, zc), tuple(az_vec(front())), 1.4))

    shards = Part("Spin_SingularityShards")
    z_orbit = 0.62
    for i in range(4):
        gem(shards, (0.40, 0.0, z_orbit + (0.03 if i % 2 else -0.02)), 0.045, 0.13, cyan,
            lighten(cyan, 0.6), xf=rot_z(front(90.0 * i + 90.0)))
    model_parts.append((shards, (0.0, 0.0, z_orbit), (0.0, 0.0, 1.0), 1.1))

    top = zc + 0.42 + 0.023 + 0.02 + 0.045
    _finish(model, body, model_parts, s, top, 0.015, 0.75)
    model.meta.update(tier=100, name=t["name"], hover=0.16, milestone=True, shadow_radius=0.6)
    return model


# --------------------------------------------------------------------------- table

def _family(builder, tier):
    return lambda scene: builder(scene, tier)


MODELS = {}
for _first, _builder in ((76, build_star_forge), (82, build_nebula), (88, build_quantum),
                         (94, build_omega)):
    for _tier in range(_first, _first + 6):
        MODELS["bomb_%03d" % _tier] = _family(_builder, _tier)
MODELS["bomb_100"] = build_bomb_100
