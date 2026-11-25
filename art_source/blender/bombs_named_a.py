"""Era I "Arsenal", stream named_a: the hand-tuned named tiers 2, 3, 5, 7, 8 and 9.

They sit between the approved tier 1 (the icon's nuke), tier 4 (Gold Missile) and tier 6
(Neon Warhead). Each one is a different class of ordnance, so no two share an outline:

  2 Steel        aerial bomb: fat cigar body, blunt nose with a fuze, drum tail (tail ring)
  3 Tech         guided glide bomb: seeker dome with a lime lens, two square wings, a whip
                 antenna beside the dome, square tail fins
  5 Plasma Core  dark missile with a lantern at the waist: an orange core behind an open
                 cage, two coils that turn against each other
  7 Ion          chrome needle rocket with three emitter collars that get smaller upwards
  8 Crystal      short rocket carrying a large six-sided crystal point, fins cut as shards
  9 Antimatter   spindle rocket (the black and white test-rocket paint): left half black,
                 right half white, a purple seam towards the camera with a pulsing orb

Names and colours come from data/nuke_tiers.json (tier_data). Helpers that mn_core does
not have are at the top of this file; see the list in HELPERS at the end.
"""
import math

from mathutils import Vector

from mn_core import (CAM_FROM, FRONT_AZ, MAT_GLOW, MAT_METAL, MAT_PAINT, SUN_FROM, Model, Part,
                     az_vec, bomb_markers, darken, fin_tints, four_fins, front, lighten, mix, move,
                     nozzle, ogive, rgb, rot_y, rot_z, rows_by_height, three_fins, tier_data)


# --------------------------------------------------------------------------- helpers

def clamp01(value):
    return min(1.0, max(0.0, value))


def split_lathe(part, pts, right_at, left_at, segs=12, mat=MAT_PAINT, sharp=()):
    """A turned hull painted in two halves, as the camera sees them: right_at(z) colours
    the half on the right of the screen, left_at(z) the one on the left. Unlike
    Part.lathe() an EDGE of the hull faces the camera, so the border between the halves
    is a clean line down the middle (put a seam_strip() on it).
    Write the profile bottom -> outside -> top; sharp lists the hard rings."""
    n = len(pts)
    half = segs // 2
    rings = []
    for r, z in pts:
        if r < 1e-6:
            rings.append([part.vert((0.0, 0.0, z))])
            continue
        ring = []
        for s in range(segs):
            a = math.radians(FRONT_AZ) + math.tau * s / segs
            ring.append(part.vert((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    for i in range(n - 1):
        lower, upper = rings[i], rings[i + 1]
        if len(lower) == 1 and len(upper) == 1:
            continue
        z0, z1 = pts[i][1], pts[i + 1][1]
        eps = (z1 - z0) * 0.02
        for s in range(segs):
            # Segments 0 .. half-1 run from the camera side round to the back through
            # front(+90), which is the right of the screen.
            at = right_at if s < half else left_at
            c_lo, c_hi = at(z0 + eps), at(z1 - eps)
            s2 = (s + 1) % segs
            if len(lower) == 1:
                part.face((lower[0], upper[s2], upper[s]), None, mat, colors=(c_lo, c_hi, c_hi))
            elif len(upper) == 1:
                part.face((lower[s], lower[s2], upper[0]), None, mat, colors=(c_lo, c_lo, c_hi))
            else:
                part.face((lower[s], lower[s2], upper[s2], upper[s]), None, mat,
                          colors=(c_lo, c_lo, c_hi, c_hi))
    for index in sharp:
        ring = rings[index]
        if len(ring) > 1:
            for s in range(segs):
                edge = part.bm.edges.get((ring[s], ring[(s + 1) % segs]))
                if edge is not None:
                    edge.smooth = False


def seam_strip(part, pts, az_deg, width, color, lift=0.014, mat=MAT_GLOW):
    """A flat ribbon that follows a turned profile at one azimuth, standing `lift` proud
    of it: a glowing seam, a painted stripe along a hull. It narrows where the hull does,
    so it ends in a point on a nose."""
    n = len(pts)
    radial = az_vec(az_deg)
    tangent = az_vec(az_deg + 90.0)
    left, right = [], []
    for i, (r, z) in enumerate(pts):
        r0, z0 = pts[max(i - 1, 0)]
        r1, z1 = pts[min(i + 1, n - 1)]
        d = Vector((r1 - r0, z1 - z0))
        d = d.normalized() if d.length > 1e-9 else Vector((0.0, 1.0))
        rr, zz = r + d.y * lift, z - d.x * lift      # outwards: the right-hand side of travel
        w = min(width, rr * 2.0 + 0.035) * 0.5
        centre = radial * rr + Vector((0.0, 0.0, zz))
        left.append(part.vert(centre - tangent * w))
        right.append(part.vert(centre + tangent * w))
    for i in range(n - 1):
        part.face((left[i], right[i], right[i + 1], left[i + 1]), color, mat, smooth=True)


def helix(part, radius, z0, z1, turns, radial, tall, color, start_deg=0.0, hand=1.0, steps=12,
          mat=MAT_GLOW):
    """A coil around the Z axis: a band `radial` deep and `tall` high that climbs from z0
    to z1 in `turns` turns. hand=-1 winds it the other way. A turning helix is seen to
    move (a barber's pole), which a turning ring is not."""
    n = max(2, int(round(steps * turns)))
    points, faces = [], []
    for i in range(n + 1):
        s = i / n
        a = math.radians(start_deg) + hand * math.tau * turns * s
        z = z0 + (z1 - z0) * s
        for dr, dz in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            rr = radius + dr * radial
            points.append((math.cos(a) * rr, math.sin(a) * rr, z + dz * tall))
    for i in range(n):
        a, b = i * 4, (i + 1) * 4
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append((a + k, a + k2, b + k2, b + k))
    faces.append((0, 1, 2, 3))
    faces.append((n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3))
    part.solid(points, faces, lambda centre, normal: color, mat=mat)


def facet_tint(dark, mid, light, xf=None, lift=0.0):
    """Colour rule for Part.solid(): every flat facet gets its colour from where it faces,
    light towards the sun, dark away from it. This is what makes a faceted shape read as
    a cut crystal. xf is the transform given to solid() (it reports facets untransformed);
    lift brightens everything by that much."""
    turn = xf.to_3x3() if xf is not None else None

    def colour(centre, normal):
        nrm = (turn @ normal).normalized() if turn is not None else normal
        lit = clamp01(nrm.dot(SUN_FROM) * 0.75 + nrm.dot(CAM_FROM) * 0.25 + lift)
        if lit < 0.5:
            return mix(dark, mid, lit / 0.5)
        return mix(mid, light, (lit - 0.5) / 0.5)

    return colour


def crystal_point(part, sides, r_base, z_base, r_wide, z_low, z_high, z_tip, color_at,
                  mat=MAT_PAINT):
    """A crystal point with flat facets: a foot that widens from r_base to r_wide, a short
    prism from z_low to z_high and a pyramid up to z_tip. An edge faces the camera, so two
    differently lit facets show. Returns the points of the camera-side facet on the
    sun side (left of the screen) of the pyramid: (lower left, lower right, tip)."""
    points = []
    for r, z in ((r_base, z_base), (r_wide, z_low), (r_wide, z_high)):
        for k in range(sides):
            a = math.radians(FRONT_AZ) + math.tau * k / sides
            points.append((math.cos(a) * r, math.sin(a) * r, z))
    tip = len(points)
    points.append((0.0, 0.0, z_tip))
    faces = [tuple(range(sides))]
    for k in range(sides):
        k2 = (k + 1) % sides
        faces.append((k, k2, sides + k2, sides + k))
        faces.append((sides + k, sides + k2, 2 * sides + k2, 2 * sides + k))
        faces.append((2 * sides + k, 2 * sides + k2, tip))
    part.solid(points, faces, color_at, mat=mat)
    last = 2 * sides + sides - 1
    return Vector(points[last]), Vector(points[2 * sides]), Vector(points[tip])


def shard_fin(part, outline, thick, az_deg, dark, mid, light, ridge=None, lift=0.0):
    """A fin cut like a crystal shard: the outline of (r, z) points is the knife edge all
    round, and the faces rise from it to a ridge point in the middle on either side, so
    every face is a flat facet. ridge is the (r, z) of the thickest place."""
    n = len(outline)
    if ridge is None:
        ridge = (sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n)
    points = [(r, 0.0, z) for r, z in outline]
    points += [(ridge[0], thick * 0.5, ridge[1]), (ridge[0], -thick * 0.5, ridge[1])]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n))
        faces.append((j, i, n + 1))
    xf = rot_z(az_deg)
    part.solid(points, faces, facet_tint(dark, mid, light, xf, lift), xf=xf)


def tail_ring(part, r_in, r_out, z0, z1, outside, rim, inside, segs=12, floor=None,
              mat=MAT_PAINT):
    """The drum tail of an aerial bomb: a ring with a wall, open at the top. floor is the
    colour of a disc that closes it near the bottom, so the outline has no hole in it."""
    pts = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]
    part.lathe(pts, [darken(outside, 0.3), (darken(outside, 0.12), outside), rim,
                     (inside, darken(inside, 0.25))], segs=segs, mat=mat, sharp=(0, 1, 2, 3))
    if floor is not None:
        part.lathe([(r_in, z0 + 0.035), (0.0, z0 + 0.035)], [floor], segs=segs, mat=mat)


def lens(part, centre, az_deg, elev_deg, frame_radius, pane_radius, frame_color, pane_color,
         depth=0.07, bulge=0.03, segs=10):
    """A round lens that looks along (azimuth, elevation): a chunky frame and a glowing
    pane. mn_core.porthole() only looks sideways; this one can sit on a dome."""
    xf = move(*centre) @ rot_z(az_deg) @ rot_y(90.0 - elev_deg)
    part.lathe([(frame_radius, -depth), (frame_radius, 0.0), (pane_radius, 0.0), (0.0, bulge)],
               [(darken(frame_color, 0.15), frame_color), lighten(frame_color, 0.12),
                (pane_color, MAT_GLOW)], segs=segs, xf=xf, sharp=(1, 2))


# --------------------------------------------------------------------------- tier 2

def build_bomb_002(scene):
    """Tier 2 Steel: an aerial bomb. Longer than tier 1 and silver: a cigar body with a
    blue band, a blue nose cap with a red fuze, and a drum tail on four fin plates.
    It stands on the drum, where the other bombs stand on swept fins."""
    t = tier_data(2)
    model = Model("bombs/bomb_002", "bomb", scene)
    body = Part("Body")
    silver = rgb(t["color"])                         # #F2F6FF
    blue = rgb(t["color_secondary"])                 # #6C7BA8
    pale = rgb(t["color_accent"])                    # #BFC8E0
    red = rgb("nose_red")
    r = 0.36
    z_band, z_nose, z_tip = 0.86, 1.002, 1.50
    pts = [(0.0, 0.10), (0.11, 0.10), (0.135, 0.28), (0.215, 0.46), (0.29, 0.62), (0.34, 0.76),
           (r, z_band), (r + 0.018, z_band + 0.012), (r + 0.018, z_nose - 0.012), (r, z_nose)]
    band_top = len(pts) - 1
    pts += ogive(r, z_nose, z_tip, rows=7, power=0.62)[:5]
    shoulder = len(pts) - 1                          # the blunt end of the nose
    z_cap = pts[shoulder - 2][1]                     # colour steps sit on rings
    z_fuze = pts[shoulder][1]
    pts += [(0.125, z_fuze + 0.014), (0.105, z_fuze + 0.10), (0.0, z_fuze + 0.16)]
    z_top = pts[-1][1]

    def colour(z):
        if z >= z_fuze:
            return red
        if z >= z_cap:
            return mix(blue, lighten(blue, 0.2), (z - z_cap) / (z_fuze - z_cap))
        if z_band <= z <= z_nose:
            return blue
        low = mix(pale, blue, 0.35)
        return mix(low, silver, clamp01((z - 0.28) / 0.5))

    body.lathe(pts, rows_by_height(pts, colour), segs=12,
               sharp=(1, band_top - 3, band_top - 2, band_top - 1, band_top, shoulder - 2,
                      shoulder, shoulder + 1, shoulder + 2))
    # Drum tail: the ring, a dark floor inside it, and four plates that carry it.
    r_in, r_out, z_ring = 0.40, 0.46, 0.30
    tail_ring(body, r_in, r_out, 0.0, z_ring, blue, lighten(pale, 0.25), darken(blue, 0.3),
              floor=darken(blue, 0.55))
    plate = [(0.09, 0.07), (r_in + 0.03, 0.05), (r_in + 0.03, z_ring), (0.21, 0.56)]
    fin_col = mix(pale, silver, 0.4)
    for offset in (90.0, -90.0, 0.0, 180.0):
        body.fin(plate, 0.07, fin_col, front(offset), inset=0.025,
                 colors=[fin_col, darken(fin_col, 0.12), lighten(fin_col, 0.3), fin_col])
    model.add(body)
    bomb_markers(model, z_top, 0.02, 0.86)
    model.meta.update(tier=2, name=t["name"], hover=0.0, shadow_radius=0.46)
    return model


# --------------------------------------------------------------------------- tier 3

def build_bomb_003(scene):
    """Tier 3 Tech: a guided glide bomb. Teal hull, a dark seeker dome with a lime lens
    that looks at the camera, two square wings with lime tip lights, square tail fins and
    a whip antenna with a lime bead beside the dome."""
    t = tier_data(3)
    model = Model("bombs/bomb_003", "bomb", scene)
    body = Part("Body")
    teal = rgb(t["color"])                           # #3CD8C8
    deep = rgb(t["color_secondary"])                 # #0E3A4A
    lime = rgb(t["color_accent"])                    # #B6F23C
    collar = mix("white", teal, 0.18)
    r, r_dome = 0.27, 0.25
    z_hull, z_band0, z_band1, z_collar, z_dome, z_top = 0.32, 0.50, 0.60, 1.00, 1.09, 1.37
    pts = [(0.0, 0.06), (0.15, 0.06), (0.17, 0.16), (r, z_hull), (r, z_band0),
           (r + 0.016, z_band0 + 0.01), (r + 0.016, z_band1 - 0.01), (r, z_band1), (r, z_collar),
           (r + 0.024, z_collar + 0.01), (r + 0.024, z_dome - 0.01), (r_dome, z_dome)]
    hard = len(pts)
    pts += ogive(r_dome, z_dome, z_top, rows=5, power=0.5)

    def colour(z):
        if z >= z_dome:
            return mix(mix(deep, teal, 0.08), mix(deep, teal, 0.38), (z - z_dome) / (z_top - z_dome))
        if z >= z_collar:
            return collar
        if z_band0 <= z <= z_band1 or z < z_hull:
            return deep
        return mix(darken(teal, 0.1), teal, (z - z_hull) / (z_collar - z_hull))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard)))
    # The seeker's lens: on the dome, turned up to the camera.
    elev = 34.0
    spot = az_vec(front(), r_dome * math.cos(math.radians(elev)) * 0.95,
                  z_dome + (z_top - z_dome) * math.sin(math.radians(elev)) * 0.95)
    lens(body, tuple(spot), front(), elev, 0.125, 0.088, mix(deep, "steel", 0.35),
         lighten(lime, 0.1), depth=0.08)
    # Two square wings in full profile, each with a light bar on its tip.
    wing = [(0.20, 0.66), (0.545, 0.66), (0.545, 0.93), (0.20, 0.93)]
    wing_col = lighten(teal, 0.12)
    for offset in (90.0, -90.0):
        body.fin(wing, 0.075, wing_col, front(offset), inset=0.03,
                 colors=[deep, darken(teal, 0.05), lighten(teal, 0.25), deep])
        body.box((0.07, 0.085, 0.27), (0.575, 0.0, 0.795), lime, bevel=0.0, mat=MAT_GLOW,
                 xf=rot_z(front(offset)))
    # Square tail fins: the bomb stands on them.
    tail = [(0.12, 0.0), (0.47, 0.0), (0.47, 0.30), (0.12, 0.30)]
    fin_col = mix(deep, teal, 0.4)
    four_fins(body, tail, 0.085, fin_col,
              [darken(fin_col, 0.1), fin_col, lighten(fin_col, 0.22), fin_col], edge_on=0.5)
    # Whip antenna on the shoulder at the left of the screen, leaning out, lime bead on top.
    length, tilt = 0.42, 13.0
    xf = move(*az_vec(front(-90.0), 0.25, z_collar + 0.03)) @ rot_z(front(-90.0)) @ rot_y(tilt)
    steel = mix("steel", "white", 0.35)
    body.lathe([(0.0, -0.05), (0.055, -0.05), (0.055, 0.03), (0.03, 0.05), (0.026, length),
                (0.0, length)], [deep, deep, deep, (darken(steel, 0.15), steel), steel],
               segs=6, mat=MAT_METAL, xf=xf, sharp=(1, 2, 3))
    body.ball(0.062, (0.0, 0.0, length + 0.03), lime, segs=8, rings=4, mat=MAT_GLOW, xf=xf)
    top = z_collar + 0.03 + (length + 0.092) * math.cos(math.radians(tilt))
    model.add(body)
    bomb_markers(model, top, 0.04, 0.78)
    model.meta.update(tier=3, name=t["name"], hover=0.0, shadow_radius=0.50)
    return model


# --------------------------------------------------------------------------- tier 5

def build_bomb_005(scene):
    """Tier 5 Plasma Core: a dark missile with a lantern at its waist. The hull opens into
    a cage (two collars, three bars at the sides and the back), and the window towards the
    camera shows the glowing orange core.
    Moving parts: Spin_CoilUpper and Spin_CoilLower, two yellow coils round the core that
    turn against each other."""
    t = tier_data(5)
    model = Model("bombs/bomb_005", "bomb", scene)
    body = Part("Body")
    dark = rgb(t["color"])                           # #14070F
    orange = rgb(t["color_secondary"])               # #FF9A3D
    yellow = rgb(t["color_accent"])                  # #FFC83D
    hot = rgb(t["glow_color"])                       # #FF6A3D
    hull_lo = mix(dark, "steel", 0.10)
    hull_hi = mix(dark, "steel", 0.30)
    metal = mix(dark, "steel", 0.55)
    r, r_cage, r_up = 0.24, 0.35, 0.235
    z_win0, z_win1 = 0.60, 0.96                       # the open window
    z_nose, z_top = 1.14, 1.60

    # Lower hull, flaring into the lower collar; a deck closes it under the core.
    low = [(0.13, 0.15), (0.20, 0.18), (r, 0.31), (r, 0.45), (r_cage - 0.015, 0.535),
           (r_cage, 0.55), (r_cage, z_win0), (0.19, z_win0)]
    body.lathe(low, [darken(hull_lo, 0.2), hull_lo, (hull_lo, hull_hi), (hull_hi, metal),
                     metal, lighten(metal, 0.12), darken(metal, 0.45)],
               segs=12, sharp=(1, 2, 3, 4, 5, 6))
    # Upper collar, the neck and the nose.
    up = [(0.19, z_win1), (r_cage, z_win1), (r_cage, z_win1 + 0.05), (r_cage - 0.015, z_win1 + 0.065),
          (r_up, 1.10), (r_up, z_nose)]
    hard = len(up)
    up += ogive(r_up, z_nose, z_top, rows=5, power=1.0)
    z_cap = up[hard][1]                              # the orange cap starts one ring up

    def skin(z):
        if z >= z_cap:
            return mix(orange, lighten(orange, 0.22), (z - z_cap) / (z_top - z_cap))
        if z <= z_win1 + 0.066:
            return metal
        return mix(hull_lo, hull_hi, clamp01((z - 1.0) / 0.3))

    rows = rows_by_height(up, skin)
    rows[0] = darken(metal, 0.5)                      # the underside of the collar
    body.lathe(up, rows, segs=12, sharp=tuple(range(1, hard + 1)))
    # The core: a hot barrel, brightest in the middle.
    z_mid = (z_win0 + z_win1) * 0.5
    bright = lighten(yellow, 0.35)
    core = [(0.20, z_win0), (0.228, z_win0 + 0.09), (0.238, z_mid), (0.228, z_win1 - 0.09),
            (0.20, z_win1)]
    body.lathe(core, [(hot, mix(hot, orange, 0.7)), (mix(orange, yellow, 0.5), bright),
                      (bright, mix(orange, yellow, 0.5)), (mix(hot, orange, 0.7), hot)],
               segs=12, mat=MAT_GLOW)
    # Cage bars: both profile sides and the back; the camera side stays open.
    for offset in (90.0, -90.0, 180.0):
        body.box((0.07, 0.10, z_win1 - z_win0 + 0.02), (r_cage - 0.04, 0.0, z_mid), metal,
                 bevel=0.018, xf=rot_z(front(offset)), top_color=metal)
    nozzle(body, 0.19, 0.02, 0.12, 0.20, mix(dark, "steel", 0.4), glow=hot)
    outline = [(0.16, 0.16), (0.38, 0.0), (0.565, 0.0), (0.565, 0.12), (0.20, 0.47)]
    three_fins(body, outline, 0.09, orange, fin_tints(darken(orange, 0.12), lighten(yellow, 0.1)))
    model.add(body)

    # Two coils between the core and the bars. They wind and turn in opposite directions.
    span = 0.10
    for name, z_c, hand, speed in (("Spin_CoilUpper", z_mid + 0.085, 1.0, 2.4),
                                   ("Spin_CoilLower", z_mid - 0.085, -1.0, -2.4)):
        coil = Part(name)
        helix(coil, 0.277, z_c - span * 0.5, z_c + span * 0.5, 1.0, 0.05, 0.068, yellow,
              start_deg=front(180.0), hand=hand)
        model.add_moving(coil, (0.0, 0.0, z_c), axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, z_top, 0.02, z_mid)
    model.meta.update(tier=5, name=t["name"], hover=0.0, shadow_radius=0.52)
    return model


# --------------------------------------------------------------------------- tier 7

def build_bomb_007(scene):
    """Tier 7 Ion: a chrome needle rocket with three emitter collars, each smaller than
    the one below. A collar is a solid disc on the hull (no gap, so no handles in the
    outline) with a glowing cyan rim.
    Moving part: Spin_Ions, one bright spark running round each collar."""
    t = tier_data(7)
    model = Model("bombs/bomb_007", "bomb", scene)
    body = Part("Body")
    chrome = rgb(t["color"])                         # #D7E3FF
    blue = rgb(t["color_secondary"])                 # #6C7BA8
    cyan = rgb(t["color_accent"])                    # #5AE0FF
    z_foot, z_neck, z_top = 0.30, 1.12, 1.60
    r_foot, r_neck = 0.26, 0.19
    emitters = ((0.44, 0.150), (0.74, 0.125), (1.02, 0.100))   # (height, reach beyond the hull)
    seat = 0.07

    def hull_r(z):
        return r_foot + (r_neck - r_foot) * (z - z_foot) / (z_neck - z_foot)

    pts = [(0.13, 0.15), (0.20, 0.18), (r_foot, z_foot)]
    for z, _ in emitters:                            # a dark seat under every collar
        pts += [(hull_r(z - seat), z - seat), (hull_r(z + seat), z + seat)]
    pts.append((r_neck, z_neck))
    hard = len(pts)
    pts += ogive(r_neck, z_neck, z_top, rows=5, power=0.9)
    z_tip = pts[-2][1]

    def colour(z):
        if z >= z_tip:
            return cyan
        if z >= z_neck:
            return mix(blue, lighten(blue, 0.15), (z - z_neck) / (z_tip - z_neck))
        if z < z_foot:
            return darken(blue, 0.2)
        for ze, _ in emitters:
            if ze - seat <= z <= ze + seat:
                return darken(blue, 0.25)
        return mix(mix(blue, chrome, 0.6), lighten(chrome, 0.35), (z - z_foot) / (z_neck - z_foot))

    rows = rows_by_height(pts, colour)
    rows[-1] = (lighten(cyan, 0.2), MAT_GLOW)         # the needle's tip glows
    body.lathe(pts, rows, segs=12, mat=MAT_METAL, sharp=tuple(range(1, hard)) + (len(pts) - 2,))
    for z, reach in emitters:
        rh = hull_r(z)
        edge = rh + reach
        body.lathe([(rh - 0.02, z - 0.05), (edge - 0.03, z - 0.05), (edge, z - 0.018),
                    (edge, z + 0.018), (edge - 0.03, z + 0.05), (rh - 0.02, z + 0.05)],
                   [darken(blue, 0.35), (cyan, MAT_GLOW), (lighten(cyan, 0.25), MAT_GLOW),
                    (cyan, MAT_GLOW), (mix(blue, chrome, 0.35), mix(blue, chrome, 0.75))],
                   segs=12, mat=MAT_METAL, sharp=(1, 2, 3, 4))
    nozzle(body, 0.19, 0.02, 0.12, 0.20, rgb("gunmetal"), glow=cyan)
    outline = [(0.17, 0.16), (0.40, 0.0), (0.585, 0.0), (0.585, 0.11), (0.22, 0.34)]
    three_fins(body, outline, 0.085, blue, fin_tints(blue, mix(blue, cyan, 0.7)))
    model.add(body)

    ions = Part("Spin_Ions")
    spark = lighten(cyan, 0.65)
    for k, (z, reach) in enumerate(emitters):
        ions.ball(0.062, (hull_r(z) + reach + 0.01, 0.0, z), spark, segs=8, rings=4, mat=MAT_GLOW,
                  xf=rot_z(front(120.0 * k + 60.0)))
    z_pivot = emitters[1][0]
    model.add_moving(ions, (0.0, 0.0, z_pivot), axis=(0.0, 0.0, 1.0), speed=2.2)
    bomb_markers(model, z_top, 0.02, 0.74)
    model.meta.update(tier=7, name=t["name"], hover=0.0, shadow_radius=0.52)
    return model


# --------------------------------------------------------------------------- tier 8

def build_bomb_008(scene):
    """Tier 8 Crystal: a short deep-blue rocket whose warhead is a large six-sided crystal
    point, wider than the hull, held in a silver setting. Its three fins are cut as
    shards that point up and out. Flat facets, here and nowhere else in this stream."""
    t = tier_data(8)
    model = Model("bombs/bomb_008", "bomb", scene)
    body = Part("Body")
    sky = rgb(t["color"])                            # #4FC3F7
    deep = rgb(t["color_secondary"])                 # #1565C0
    ice = rgb(t["color_accent"])                     # #B3E5FC
    glow = rgb(t["glow_color"])                      # #4FE0FF
    silver = mix("white", ice, 0.25)
    r = 0.24
    z_set, z_deck = 0.66, 0.80
    pts = [(0.13, 0.15), (0.20, 0.18), (r, 0.30), (r, 0.43), (r + 0.016, 0.44), (r + 0.016, 0.53),
           (r, 0.54), (r, z_set), (0.30, z_set + 0.08), (0.315, z_set + 0.09), (0.315, z_deck),
           (0.20, z_deck)]

    def colour(z):
        if z >= z_set:
            return silver
        if z < 0.30:
            return darken(deep, 0.25)
        return mix(darken(deep, 0.08), mix(deep, sky, 0.22), (z - 0.30) / (z_set - 0.30))

    rows = rows_by_height(pts, colour)
    rows[4] = (glow, MAT_GLOW)                        # the raised band glows
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, len(pts))))
    # The crystal point.
    tint = facet_tint(mix(deep, sky, 0.15), sky, lighten(ice, 0.35))
    z_tip = 1.60
    a, b, tip = crystal_point(body, 6, 0.21, z_deck - 0.03, 0.37, 1.00, 1.13, z_tip, tint)
    # A bright flash inside the sunlit facet: it still reads as a crystal with glow off.
    centre = (a + b + tip) / 3.0
    normal = (b - a).cross(tip - a).normalized()
    flash = [centre + (p - centre) * 0.52 + normal * 0.012 for p in (a, b, tip)]
    body.poly(flash, lighten(ice, 0.75), mat=MAT_GLOW)
    nozzle(body, 0.19, 0.02, 0.12, 0.20, rgb("gunmetal"), glow=glow)
    # Shard fins: a foot on the ground, a long point up and out.
    shard = [(0.15, 0.13), (0.37, 0.0), (0.49, 0.0), (0.605, 0.60), (0.19, 0.47)]
    for offset in (90.0, -90.0, 180.0):
        shard_fin(body, shard, 0.15, front(offset), mix(deep, sky, 0.2), sky, lighten(ice, 0.3),
                  ridge=(0.40, 0.27), lift=0.12)
    model.add(body)
    bomb_markers(model, z_tip, 0.02, 0.70)
    model.meta.update(tier=8, name=t["name"], hover=0.0, shadow_radius=0.50)
    return model


# --------------------------------------------------------------------------- tier 9

def build_bomb_009(scene):
    """Tier 9 Antimatter: a spindle rocket with a long nose and four tall fins, painted
    like a test rocket: the left half black, the right half white, each fin in the colour
    of the other half. A purple seam runs up the middle towards the camera.
    Moving part: Pulse_Core, the purple orb in its socket on the seam."""
    t = tier_data(9)
    model = Model("bombs/bomb_009", "bomb", scene)
    body = Part("Body")
    ink = rgb(t["color"])                            # #111111
    white = rgb(t["color_secondary"])                # #F5F5F5
    purple = rgb(t["color_accent"])                  # #C77DFF
    glow = rgb(t["glow_color"])                      # #C77DFF
    r, z_wide, z_top = 0.32, 0.80, 1.58
    pts = [(0.13, 0.14), (0.19, 0.17), (0.25, 0.30), (0.298, 0.48), (r, 0.66), (r, z_wide)]
    pts += ogive(r, z_wide, z_top, rows=7, power=0.8)

    def black(z):
        return mix(ink, mix(ink, "steel", 0.22), clamp01(z / z_top))

    def chalk(z):
        return mix(mix(white, purple, 0.2), white, clamp01(z / 0.9))

    split_lathe(body, pts, chalk, black, segs=12, sharp=(1,))
    seam_strip(body, pts[1:], front(), 0.085, glow)
    seam_strip(body, pts[1:], front(180.0), 0.085, glow)
    # A purple point on the nose, a little larger than the hull under it.
    z_cap = pts[-2][1]
    body.lathe([(pts[-2][0] + 0.012, z_cap - 0.01), (0.0, z_top + 0.012)], [(glow, MAT_GLOW)], segs=12)
    nozzle(body, 0.18, 0.02, 0.12, 0.20, rgb("gunmetal"), glow=glow)
    # Tall fins with upright outer edges. Each has the colour of the other half.
    outline = [(0.15, 0.16), (0.38, 0.0), (0.60, 0.0), (0.60, 0.30), (0.26, 0.66)]
    body.fin(outline, 0.09, white, front(-90.0), colors=fin_tints(mix(white, purple, 0.15), white))
    dusk = mix(ink, "steel", 0.12)
    body.fin(outline, 0.09, dusk, front(90.0), colors=fin_tints(dusk, mix(ink, "steel", 0.4)))
    grey = mix(ink, white, 0.45)
    body.fin(outline, 0.09, grey, front(180.0), colors=fin_tints(grey))
    # Socket for the orb, on the seam at the widest place.
    z_orb = 0.70
    socket = move(0.0, 0.0, z_orb) @ rot_z(front()) @ rot_y(90.0) @ move(0.0, 0.0, r + 0.02)
    frame = mix(ink, purple, 0.45)
    body.lathe([(0.155, -0.10), (0.155, 0.0), (0.10, 0.0), (0.10, -0.04)],
               [(darken(frame, 0.2), frame), lighten(frame, 0.15), darken(frame, 0.4)],
               segs=10, xf=socket, sharp=(1, 2))
    model.add(body)

    orb = Part("Pulse_Core")
    spot = tuple(az_vec(front(), r - 0.01, z_orb))
    orb.ball(0.115, spot, lighten(glow, 0.3), segs=8, rings=5, mat=MAT_GLOW)
    model.add_moving(orb, spot)
    bomb_markers(model, z_top + 0.012, 0.02, z_orb)
    model.meta.update(tier=9, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


# The helpers this module adds to what mn_core offers (candidates for mn_core later).
HELPERS = ("split_lathe", "seam_strip", "helix", "facet_tint", "crystal_point", "shard_fin",
           "tail_ring", "lens")

# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {
    "bomb_002": build_bomb_002,
    "bomb_003": build_bomb_003,
    "bomb_005": build_bomb_005,
    "bomb_007": build_bomb_007,
    "bomb_008": build_bomb_008,
    "bomb_009": build_bomb_009,
}
