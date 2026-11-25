"""Era I "Arsenal", second half of the named tiers and the first generated family.

  10 Solar Flare   gold rocket, a sun-ray collar under a white-hot nose, flame-shaped fins
  11 Void          matte black needle on four talons, a purple disc round the nose
  12 Quantum Nuke  fat violet hull, a glass warhead dome over a gem core in a turning cage
  13 Star Core     white-gold rocket whose outline is a five-point star, two mini planets
  14 Galaxy        dark blue fat nuke on a tail drum, a spiral band of stars that turns
  15 Omega Nuke    the largest: white and gold, a crown round the nose, a core window
  16 to 19         sounding rockets: thin, tall research rockets (one function, four steps)

They follow the approved tiers 1, 4 and 6 (bombs_era1.py) and lead into the approved
two-stage family 20 to 24. Names and colours come from data/nuke_tiers.json.

Moving parts (at most three per bomb):
  10 Spin_Corona    the eight sun rays of the collar
  11 Spin_Horizon   the purple disc; it turns about its own tilted axis
  12 Hue_Core       the gem under the glass (the game shifts its hue)
     Spin_Cage      the ring with two beads that turns round the gem
  13 Spin_Planets   a ringed planet and a moon
  14 Spin_Spiral    the star band, which climbs round the hull like a barber's pole
  15 Hue_Core       the core window in the hull (the game shifts its hue)
     Spin_Crown     the crown

Helpers that live here because mn_core has none (see the end of the stream log):
bell, spike, ray_ring, swirl_disc, gem, star_badge, helix_band, surface_star.
"""
import math

from mathutils import Vector

from mn_core import (BAKE_FAKE, FRONT_AZ, MAT_GLASS, MAT_GLOW, MAT_METAL, MAT_PAINT, Model, Part,
                     az_vec, bomb_markers, darken, egg_profile, fin_outline, fin_tints, four_fins,
                     front, lighten, mix, move, nozzle, ogive, porthole, rgb, rot_x, rot_y, rot_z,
                     rows_by_height, scale_outline, three_fins, tier_data)

UP = Vector((0.0, 0.0, 1.0))


# --------------------------------------------------------------------------- helpers

def bell(part, z_top, z_exit, r_throat, r_exit, color, glow, mat=MAT_PAINT, segs=12, wall=0.035,
         lip=None):
    """mn_core.nozzle() with the material as a parameter. nozzle() always uses MN_Metal;
    a Body that already carries paint, glow and glass (tier 12) has no slot left for it."""
    depth = z_top - z_exit
    z_in = z_exit + depth * 0.7
    r_in = max(r_throat - wall, 0.02)
    inside = darken(color, 0.55)
    pts = [(0.0, z_in), (r_in, z_in), (r_exit - wall, z_exit), (r_exit, z_exit),
           (r_exit, z_exit + depth * 0.18), (r_throat, z_top)]
    rows = [(rgb(glow), MAT_GLOW), (inside, darken(inside, 0.3)), lip if lip is not None else color,
            lip if lip is not None else color, (darken(color, 0.12), color)]
    part.lathe(pts, rows, segs=segs, mat=mat, sharp=(1, 2, 3, 4))


def spike(part, centre, half_u, half_v, tip, base_color, tip_color, mat=MAT_PAINT):
    """Four-sided spike: a base rectangle (centre +/- half_u +/- half_v) and a point at tip.
    The base is left open; sink it into something. Colours run from base to tip."""
    centre, half_u, half_v, tip = Vector(centre), Vector(half_u), Vector(half_v), Vector(tip)
    corners = [centre - half_u - half_v, centre + half_u - half_v, centre + half_u + half_v,
               centre - half_u + half_v]
    verts = [part.vert(p) for p in corners]
    apex = part.vert(tip)
    inside = centre + (tip - centre) * 0.25
    for i in range(4):
        j = (i + 1) % 4
        normal = (corners[j] - corners[i]).cross(tip - corners[i])
        middle = (corners[i] + corners[j] + tip) / 3.0
        tri = (verts[i], verts[j], apex) if normal.dot(middle - inside) > 0 else (verts[j], verts[i], apex)
        part.face(tri, None, mat, smooth=False, colors=(base_color, base_color, tip_color))


def ray_ring(part, count, r_base, tips, z, half_w, half_h, base_color, tip_color, mat=MAT_GLOW,
             phase=0.0, rise=0.0):
    """Ring of spikes that point away from the axis (sun rays). tips is a list of tip radii
    used in turn, so long and short rays can alternate. Offset 0 faces the camera."""
    for k in range(count):
        az = front(phase + 360.0 * k / count)
        out, along = az_vec(az), az_vec(az + 90.0)
        spike(part, out * r_base + UP * z, along * half_w, UP * half_h,
              out * tips[k % len(tips)] + UP * (z + rise), base_color, tip_color, mat)


def swirl_disc(part, r_in, r_out, half_in, half_out, inner_color, outer_colors, sectors=12,
               mat=MAT_GLOW, xf=None, under=0.25):
    """Flat ring disc around the Z axis, thicker at the inner edge. outer_colors are used
    in turn round the rim, so a turning disc shows that it turns. The inner edge is open:
    it belongs inside a hull. The underside is `under` darker."""
    def ring(radius, z):
        return [part.vert((math.cos(math.tau * k / sectors) * radius,
                           math.sin(math.tau * k / sectors) * radius, z), xf) for k in range(sectors)]

    top_in, top_out = ring(r_in, half_in), ring(r_out, half_out)
    bot_in, bot_out = ring(r_in, -half_in), ring(r_out, -half_out)
    flat = mat != MAT_GLOW
    for k in range(sectors):
        n = (k + 1) % sectors
        outer = outer_colors[k % len(outer_colors)]
        part.face((top_in[k], top_out[k], top_out[n], top_in[n]), None, mat, smooth=not flat,
                  colors=(inner_color, outer, outer, inner_color))
        low_in, low_out = darken(inner_color, under), darken(outer, under)
        part.face((bot_in[k], bot_in[n], bot_out[n], bot_out[k]), None, mat, smooth=not flat,
                  colors=(low_in, low_in, low_out, low_out))
        part.face((bot_out[k], bot_out[n], top_out[n], top_out[k]), None, mat, smooth=False,
                  colors=(low_out, low_out, outer, outer))


def gem(part, radius, loc, color, height=1.35, sides=4, mat=MAT_GLOW, bake=BAKE_FAKE, turn=0.0):
    """Faceted double pyramid. On an unshaded material it gets painted light (BAKE_FAKE), so
    its facets show with glow off as well."""
    loc = Vector(loc)
    points = [(0.0, 0.0, -radius * height), (0.0, 0.0, radius * height)]
    for k in range(sides):
        a = math.radians(front(turn)) + math.tau * k / sides
        points.append((math.cos(a) * radius, math.sin(a) * radius, 0.0))
    faces = []
    for k in range(sides):
        n = (k + 1) % sides
        faces += [(0, 2 + n, 2 + k), (1, 2 + k, 2 + n)]
    light = lighten(color, 0.35)
    part.solid([tuple(Vector(p) + loc) for p in points], faces,
               lambda centre, normal: light if normal.z > 0 else rgb(color), mat=mat, bake=bake)


def star_badge(part, hull_radius, z, radius, color, points=5, inner=0.45, proud=0.03, mat=MAT_GLOW,
               az_deg=None, top_color=None):
    """Raised star plate on a hull, one point up, facing the camera. A solid plate, not a
    decal: it also works where a decal would sink into the corners of a narrow hull."""
    az_deg = FRONT_AZ if az_deg is None else az_deg
    face = hull_radius * math.cos(math.pi / 12.0)
    # rot_y(90): the plate's own z points out of the hull, its -x is up, its y runs along the hull.
    xf = move(0.0, 0.0, z) @ rot_z(az_deg) @ rot_y(90.0)
    poly = []
    for k in range(points * 2):
        rr = radius if k % 2 == 0 else radius * inner
        a = math.pi * k / points
        poly.append((-rr * math.cos(a), rr * math.sin(a)))
    sink = hull_radius - math.sqrt(max(hull_radius ** 2 - radius ** 2, 0.0)) + 0.02
    part.prism(poly, face - sink, face + proud, color, mat, xf, top_color=top_color, bottom=False)


def helix_band(part, surf, z0, z1, az0, turns, width, color, steps=24, lift=0.02, sink=0.035,
               mat=MAT_GLOW, taper=3, edge_color=None):
    """Ribbon that climbs round a turned hull from z0 to z1, starting at azimuth az0. It
    stands `lift` clear of the hull's corners and has side walls that reach into the hull,
    so it may turn about the axis without cutting through the facets. Returns a function
    f -> (azimuth, height) for placing things along the ribbon (f from 0 to 1)."""
    count = max(2, int(round(steps * abs(turns))))
    edge_color = color if edge_color is None else edge_color

    def spot(f):
        return az0 + 360.0 * turns * f, z0 + (z1 - z0) * f

    rings = []
    for i in range(count + 1):
        az, zc = spot(i / count)
        half = width * 0.5 * min(1.0, (min(i, count - i) + 0.35) / taper)
        row = []
        for z, depth in ((zc - half, -sink), (zc - half, lift), (zc + half, lift), (zc + half, -sink)):
            row.append(part.vert(az_vec(az, surf.radius(z) + depth, z)))
        rings.append(row)
    flip = turns < 0
    for a, b in zip(rings, rings[1:]):
        quads = [((a[1], b[1], b[2], a[2]), (color, color, color, color)),
                 ((a[0], b[0], b[1], a[1]), (edge_color,) * 4),
                 ((a[2], b[2], b[3], a[3]), (edge_color,) * 4)]
        for quad, cols in quads:
            part.face(quad[::-1] if flip else quad, None, mat, smooth=False, colors=cols)
    return spot


def surface_star(part, surf, az_deg, z, radius, color, lift=0.03, points=4, inner=0.4, mat=MAT_GLOW):
    """Small star lying on a turned hull at (azimuth, height), `lift` above its corners."""
    out, along = az_vec(az_deg), az_vec(az_deg + 90.0)
    slope = (surf.radius(z + 0.03) - surf.radius(z - 0.03)) / 0.06
    up = (UP + out * slope).normalized()
    centre = az_vec(az_deg, surf.radius(z) + lift, z)
    hub = part.vert(centre)
    rim = []
    for k in range(points * 2):
        rr = radius if k % 2 == 0 else radius * inner
        a = math.pi * k / points
        rim.append(part.vert(centre + along * (rr * math.sin(a)) + up * (rr * math.cos(a))))
    for k in range(points * 2):
        part.face((hub, rim[(k + 1) % len(rim)], rim[k]), color, mat, smooth=False)


# --------------------------------------------------------------------------- tier 10

def build_bomb_010(scene):
    """Tier 10 Solar Flare: a gold rocket that burns. The nose is white-hot, a collar of
    eight sun rays sits under it (Spin_Corona, the one moving part), and the three fins
    are flames: each has three tongues that lick upwards, orange at the foot, pale at
    the tips. A sun disc faces the camera."""
    t = tier_data(10)
    model = Model("bombs/bomb_010", "bomb", scene)
    body = Part("Body")
    amber = rgb(t["color"])                          # #FFB300
    orange = rgb(t["color_secondary"])               # #FF6A3D
    pale = rgb(t["color_accent"])                    # #FFF3B0
    glow = rgb(t["glow_color"])                      # #FF9A3D
    r = 0.26
    rc = r + 0.045                                   # the collar the rays grow from
    z_band, z_collar, z_nose, z_top = 0.44, 0.93, 1.03, 1.57
    pts = [(0.15, 0.15), (0.23, 0.18), (r, 0.32), (r, z_band), (r + 0.016, z_band + 0.01),
           (r + 0.016, z_band + 0.10), (r, z_band + 0.11), (r, z_collar), (rc, z_collar + 0.015),
           (rc, z_nose - 0.015), (r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=5, power=0.95)
    hot = mix(amber, pale, 0.4)

    def colour(z):
        if z >= z_nose:
            return mix(hot, lighten(pale, 0.2), (z - z_nose) / (z_top - z_nose))
        if z >= z_collar:
            return orange
        if z_band + 0.008 <= z <= z_band + 0.105:
            return orange
        if z < 0.32:
            return darken(orange, 0.3)
        return mix(mix(amber, orange, 0.4), amber, (z - 0.32) / (z_collar - 0.32))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard)))
    nozzle(body, 0.19, 0.03, 0.13, 0.20, rgb("gunmetal"), glow=glow)
    # Flame fins: foot on the ground, then three tongues, each higher and further in.
    flame = [(0.19, 0.17), (0.40, 0.0), (0.56, 0.0), (0.615, 0.33), (0.515, 0.25), (0.555, 0.60),
             (0.435, 0.45), (0.43, 0.86), (0.235, 0.58)]
    ember, tip = mix(orange, amber, 0.35), mix(amber, pale, 0.4)
    tints = [darken(orange, 0.15), darken(orange, 0.12), orange, tip, ember, tip, ember, tip, orange]
    three_fins(body, flame, 0.10, orange, tints)
    # The sun disc towards the camera.
    porthole(body, r, 0.74, orange, lighten(pale, 0.2), frame_radius=0.10, pane_radius=0.068)
    model.add(body)

    corona = Part("Spin_Corona")
    z_ray = (z_collar + z_nose) * 0.5
    ray_ring(corona, 8, r, (0.53, 0.45), z_ray, 0.08, 0.04, mix(orange, glow, 0.35),
             mix(amber, pale, 0.6), rise=0.04)
    model.add_moving(corona, (0.0, 0.0, z_ray), axis=(0.0, 0.0, 1.0), speed=0.7)
    bomb_markers(model, z_top, 0.03, 0.68)
    model.meta.update(tier=10, name=t["name"], hover=0.0, shadow_radius=0.55)
    return model


# --------------------------------------------------------------------------- tier 11

def build_bomb_011(scene):
    """Tier 11 Void: a matte black needle. It stands on four talons with an open arch under
    each, so the purple engine shows between them. The purple disc round the nose is the
    one moving part, Spin_Horizon: a disc with no gap to the hull (a ring with a gap gives
    the outline two handles), painted in sectors so that its turning shows."""
    t = tier_data(11)
    model = Model("bombs/bomb_011", "bomb", scene)
    body = Part("Body", sheen=0.07)                  # matte: almost no painted highlight
    black = rgb(t["color"])                          # #050008
    purple = rgb(t["color_secondary"])               # #6A1B9A
    violet = rgb(t["color_accent"])                  # #C77DFF
    glow = rgb(t["glow_color"])                      # #C77DFF
    r = 0.235
    z_band, z_nose, z_top = 0.76, 0.84, 1.58
    pts = [(0.14, 0.17), (0.20, 0.20), (r, 0.34), (r, z_band), (r + 0.02, z_band + 0.01),
           (r + 0.02, z_nose - 0.01), (r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=6, power=1.05)
    soot = mix(black, purple, 0.2)

    def colour(z):
        if z < 0.34:
            return darken(purple, 0.4)
        return mix(black, soot, (z - 0.34) / (z_top - 0.34))

    rows = rows_by_height(pts, colour)
    rows[4] = (violet, MAT_GLOW)                     # the raised band under the disc glows
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard)))
    nozzle(body, 0.20, 0.03, 0.12, 0.19, darken(purple, 0.5), glow=glow, lip=(violet, MAT_GLOW))
    talon = [(0.18, 0.34), (0.34, 0.25), (0.50, 0.0), (0.61, 0.0), (0.60, 0.13), (0.20, 0.74)]
    tints = [darken(purple, 0.3), darken(purple, 0.15), purple, mix(purple, violet, 0.55), violet, purple]
    four_fins(body, talon, 0.09, purple, tints)
    # An eye towards the camera.
    porthole(body, r, 0.55, purple, lighten(violet, 0.25), frame_radius=0.10, pane_radius=0.066)
    model.add(body)

    disc = Part("Spin_Horizon")
    z_disc = 1.13                                    # high on the nose, so the hull shows under it
    tilt = rot_z(front()) @ rot_x(16.0)              # tipped about the line of sight, like Saturn
    swirl_disc(disc, 0.11, 0.385, 0.04, 0.018, lighten(violet, 0.5), (violet, purple), sectors=12,
               xf=move(0.0, 0.0, z_disc) @ tilt)
    axis = tilt @ Vector((0.0, 0.0, 1.0))            # it turns in its own plane: no wobble
    model.add_moving(disc, (0.0, 0.0, z_disc), axis=tuple(axis), speed=-0.9)
    bomb_markers(model, z_top, 0.03, 0.60)
    model.meta.update(tier=11, name=t["name"], hover=0.0, shadow_radius=0.55)
    return model


# --------------------------------------------------------------------------- tier 12

def build_bomb_012(scene):
    """Tier 12 Quantum Nuke: a fat violet hull whose warhead is a glass dome. Under the glass
    a gem stands on a pedestal (Hue_Core, the game shifts its hue) inside a tilted ring
    with two beads that turns round it (Spin_Cage). A white collar holds the glass and a
    white cap with a lit finial closes it. The Body uses paint, glow and glass, so the
    engine bell is painted (bell) instead of metal."""
    t = tier_data(12)
    model = Model("bombs/bomb_012", "bomb", scene)
    body = Part("Body")
    violet = rgb(t["color"])                         # #8A2BE2
    cyan = rgb(t["color_secondary"])                 # #4FE0FF
    white = rgb(t["color_accent"])                   # #FFFFFF
    glow = rgb(t["glow_color"])                      # #4FE0FF
    r = 0.33
    rc = r + 0.025
    rd = r - 0.015                                   # the glass
    z_band, z_collar, z_deck = 0.42, 0.62, 0.71
    # Hull, collar, the deck under the glass and the pedestal, in one turned profile.
    pts = [(0.17, 0.15), (0.26, 0.18), (r, 0.33), (r, z_band), (r + 0.016, z_band + 0.01),
           (r + 0.016, z_band + 0.09), (r, z_band + 0.10), (r, z_collar), (rc, z_collar + 0.015),
           (rc, z_deck), (rd - 0.02, z_deck + 0.02), (0.11, z_deck + 0.03), (0.07, z_deck + 0.13),
           (0.0, z_deck + 0.13)]

    def colour(z):
        if z > z_deck + 0.03:
            return white                             # pedestal
        if z > z_deck + 0.02:
            return darken(violet, 0.55)              # deck under the glass
        if z >= z_collar:
            return white
        if z < 0.33:
            return darken(violet, 0.32)
        return mix(darken(violet, 0.1), lighten(violet, 0.08), (z - 0.33) / (z_collar - 0.33))

    rows = rows_by_height(pts, colour)
    rows[4] = (cyan, MAT_GLOW)                       # raised glow band
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, len(pts) - 1)))
    # The glass: a straight wall, then a dome up to the ring that carries the cap.
    z_wall, z_dome = 0.90, 1.46
    dome = [(rd, z_deck + 0.005), (rd, z_wall)] + ogive(rd, z_wall, z_dome, rows=6, power=0.5)[:-1]
    body.lathe(dome, mix(white, cyan, 0.3), segs=12, mat=MAT_GLASS, sharp=(1,))
    r_cap, z_cap = dome[-1]
    cap = [(0.0, z_cap - 0.02), (r_cap + 0.014, z_cap - 0.02), (r_cap + 0.014, z_cap + 0.02),
           (0.10, z_cap + 0.07), (0.045, z_cap + 0.09), (0.04, z_cap + 0.15), (0.0, z_cap + 0.18)]
    z_top = cap[-1][1]
    body.lathe(cap, [darken(white, 0.3), white, white, white, (cyan, MAT_GLOW), (cyan, MAT_GLOW)],
               segs=12, sharp=(1, 2, 3, 4))
    bell(body, 0.19, 0.03, 0.15, 0.23, darken(violet, 0.5), glow, lip=(cyan, MAT_GLOW))
    four_fins(body, fin_outline(r, 0.61, 0.50, tip=0.15), 0.10, cyan, fin_tints(cyan, lighten(cyan, 0.35)))
    model.add(body)

    z_core = 1.07
    core = Part("Hue_Core")
    # Painted light, nearly white: the game lays its changing hue over this.
    gem(core, 0.125, (0.0, 0.0, z_core), lighten(glow, 0.45), height=1.4)
    model.add_moving(core, (0.0, 0.0, z_core))

    cage = Part("Spin_Cage")
    place = move(0.0, 0.0, z_core) @ rot_z(front()) @ rot_x(24.0)
    cage.torus(0.215, 0.027, white, segs=12, tube=3, xf=place)
    for k in range(2):
        cage.ball(0.052, (0.215, 0.0, 0.0), cyan, segs=6, rings=3, mat=MAT_GLOW,
                  xf=place @ rot_z(90.0 + 180.0 * k))
    model.add_moving(cage, (0.0, 0.0, z_core), axis=(0.0, 0.0, 1.0), speed=1.4)
    bomb_markers(model, z_top, 0.03, 0.60)
    model.meta.update(tier=12, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


# --------------------------------------------------------------------------- tier 13

def build_bomb_013(scene):
    """Tier 13 Star Core: a white-gold rocket drawn as a five-point star. The sharp gold nose
    is the top point, two star points stand out at the shoulders and it stands on four
    more. A gold star faces the camera. One moving part, Spin_Planets: a ringed planet
    and a moon on a tilted orbit round the nose."""
    t = tier_data(13)
    model = Model("bombs/bomb_013", "bomb", scene)
    body = Part("Body")
    gold = rgb(t["color"])                           # #FFE082
    amber = rgb(t["color_secondary"])                # #FFB300
    cream = rgb(t["color_accent"])                   # #FFFDE7
    glow = rgb(t["glow_color"])                      # #FFF176
    r = 0.25
    z_band, z_nose, z_top = 0.42, 1.04, 1.58
    pts = [(0.14, 0.15), (0.21, 0.18), (r, 0.32), (r, z_band), (r + 0.016, z_band + 0.01),
           (r + 0.016, z_band + 0.09), (r, z_band + 0.10), (r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=5, power=1.0)

    def colour(z):
        if z >= z_nose:
            return mix(amber, lighten(amber, 0.3), (z - z_nose) / (z_top - z_nose))
        if z_band + 0.008 <= z <= z_band + 0.095:
            return amber
        if z < 0.32:
            return darken(amber, 0.25)
        return mix(mix(cream, gold, 0.55), cream, (z - 0.32) / (z_nose - 0.32))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=tuple(range(1, hard)))
    nozzle(body, 0.19, 0.03, 0.12, 0.19, rgb("gunmetal"), glow=glow)
    # The lower star points: straight spikes, each standing on a blunt tip.
    leg = [(0.18, 0.18), (0.54, 0.0), (0.615, 0.0), (0.61, 0.07), (0.21, 0.66)]
    four_fins(body, leg, 0.09, amber, [amber, darken(amber, 0.12), mix(amber, gold, 0.5), gold, amber])
    # The shoulder star points, two in profile and two short ones front and back.
    arm = [(0.20, 0.76), (0.58, 0.99), (0.20, 1.05)]
    for offset in (90.0, -90.0, 0.0, 180.0):
        reach = 1.0 if abs(offset) == 90.0 else 0.32
        body.fin(scale_outline(arm, reach), 0.085, amber, front(offset), inset=0.03,
                 colors=[amber, lighten(gold, 0.25), amber])
    star_badge(body, r, 0.72, 0.125, amber, points=5, top_color=mix(amber, glow, 0.35))
    model.add(body)

    planets = Part("Spin_Planets")
    z_orbit = 1.25
    place = move(0.0, 0.0, z_orbit) @ rot_z(front()) @ rot_x(9.0)
    spot = place @ rot_z(84.0) @ move(0.455, 0.0, 0.0)
    planets.ball(0.088, (0.0, 0.0, 0.0), cream, segs=8, rings=4, xf=spot,
                 rows=[mix(gold, amber, 0.4), cream, gold, cream])
    ring = darken(amber, 0.12)
    swirl_disc(planets, 0.075, 0.155, 0.012, 0.012, ring, (ring,), sectors=8, mat=MAT_PAINT,
               xf=spot @ rot_x(32.0), under=0.2)
    planets.ball(0.062, (0.41, 0.0, 0.0), amber, segs=6, rings=3, xf=place @ rot_z(250.0),
                 rows=[darken(amber, 0.25), amber, mix(amber, gold, 0.6)])
    model.add_moving(planets, (0.0, 0.0, z_orbit), axis=(0.0, 0.0, 1.0), speed=1.2)
    bomb_markers(model, z_top, 0.03, 0.70)
    model.meta.update(tier=13, name=t["name"], hover=0.0, shadow_radius=0.55)
    return model


# --------------------------------------------------------------------------- tier 14

def build_bomb_014(scene):
    """Tier 14 Galaxy: the fat nuke again, but as night sky. A dark blue egg, wider than
    tier 1, standing on a tail drum instead of swept fins (the outline of the first atom
    bombs). Slate nose cap, pink tip. One moving part, Spin_Spiral: a band of stars that
    winds round the hull and climbs like a barber's pole as it turns."""
    t = tier_data(14)
    model = Model("bombs/bomb_014", "bomb", scene)
    body = Part("Body")
    night = rgb(t["color"])                          # #0B0B1E
    slate = rgb(t["color_secondary"])                # #6A5ACD
    pink = rgb(t["color_accent"])                    # #FF7AD9
    glow = rgb(t["glow_color"])                      # #8F7CFF
    z_bot, z_wide, z_top = 0.30, 0.86, 1.52
    pts = [(0.13, 0.17), (0.19, 0.21)] + egg_profile(0.50, z_bot, z_wide, z_top, 0.22, rows_low=4,
                                                     rows_up=6, p_up=0.72)
    z_cap, z_tip = pts[2 + 4 + 2][1], pts[2 + 4 + 4][1]   # second and fourth ring above the widest
    dusk = mix(night, slate, 0.38)

    def colour(z):
        if z >= z_tip:
            return mix(pink, lighten(pink, 0.25), (z - z_tip) / (z_top - z_tip))
        if z >= z_cap:
            return mix(slate, lighten(slate, 0.18), (z - z_cap) / (z_tip - z_cap))
        return mix(night, dusk, max(0.0, z - z_bot) / (z_cap - z_bot))

    surf = body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(2, 2 + 4 + 2, 2 + 4 + 4))
    nozzle(body, 0.20, 0.03, 0.12, 0.18, rgb("gunmetal"), glow=glow)
    # Tail drum: a short tube the bomb stands on, held by four plates.
    r_in, r_out, z_drum = 0.35, 0.43, 0.29
    drum = mix(night, slate, 0.75)
    body.lathe([(r_in, 0.0), (r_out, 0.0), (r_out, z_drum), (r_in, z_drum), (r_in, 0.0)],
               [darken(drum, 0.35), (darken(drum, 0.12), drum), lighten(drum, 0.22), darken(drum, 0.45)],
               segs=12, sharp=(0, 1, 2, 3))
    body.lathe([(r_out + 0.012, 0.10), (r_out + 0.012, 0.18)], [(pink, MAT_GLOW)], segs=12)
    plate = [(0.15, 0.20), (r_in + 0.03, 0.03), (r_in + 0.03, z_drum - 0.03), (0.30, 0.50)]
    for offset in (90.0, -90.0, 0.0, 180.0):
        body.fin(plate, 0.07, slate, front(offset), colors=[slate, darken(slate, 0.2), slate, slate])
    model.add(body)

    spiral = Part("Spin_Spiral")
    z_pivot = 0.85
    ribbon = mix(slate, glow, 0.55)
    spot = helix_band(spiral, surf, 0.50, 1.13, front(-170.0), 1.3, 0.13, ribbon,
                      edge_color=darken(ribbon, 0.3))
    stars = 11
    for k in range(stars):
        az, z = spot((k + 0.6) / stars)
        big = k % 2 == 0
        surface_star(spiral, surf, az, z, 0.062 if big else 0.045,
                     lighten(glow, 0.75) if big else pink, lift=0.032)
    model.add_moving(spiral, (0.0, 0.0, z_pivot), axis=(0.0, 0.0, 1.0), speed=0.6)
    bomb_markers(model, z_top, 0.03, z_wide)
    model.meta.update(tier=14, name=t["name"], hover=0.0, shadow_radius=0.50)
    return model


# --------------------------------------------------------------------------- tier 15

def build_bomb_015(scene):
    """Tier 15 Omega Nuke, the last and largest named tier: a wide white hull with gold
    bands, gold fins that fill the pad and a round white nose with a gold tip. A gold
    crown with six points and blue jewels turns round the nose (Spin_Crown). In the hull a
    big core window in a gold frame faces the camera (Hue_Core, the game shifts its hue).
    Gold is this tier's own second colour in the tier data, not milestone trim."""
    t = tier_data(15)
    model = Model("bombs/bomb_015", "bomb", scene)
    body = Part("Body")
    white = rgb(t["color"])                          # #FFFFFF
    gold = rgb(t["color_secondary"])                 # #FFC83D
    cyan = rgb(t["color_accent"])                    # #4FE0FF
    glow = rgb(t["glow_color"])                      # #FFFFFF
    r = 0.40
    z_band, z_lamp, z_nose, z_top = 0.40, 0.95, 1.03, 1.49
    pts = [(0.17, 0.15), (0.28, 0.18), (r, 0.36), (r, z_band), (r + 0.018, z_band + 0.01),
           (r + 0.018, z_band + 0.10), (r, z_band + 0.11), (r, z_lamp), (r + 0.016, z_lamp + 0.01),
           (r + 0.016, z_nose - 0.01), (r, z_nose)]
    hard = len(pts)
    pts += ogive(r, z_nose, z_top, rows=5, power=0.6)
    ivory = mix(white, gold, 0.1)

    def colour(z):
        if z >= z_nose:
            return white
        if z_band + 0.008 <= z <= z_band + 0.105:
            return gold
        if z < 0.36:
            return darken(gold, 0.18)
        return mix(ivory, white, (z - 0.36) / (z_nose - 0.36))

    rows = rows_by_height(pts, colour)
    rows[8] = (cyan, MAT_GLOW)                       # light band under the nose
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard)))
    # A gold ball on the very top, as on a crown.
    body.ball(0.075, (0.0, 0.0, z_top + 0.03), gold, segs=8, rings=4,
              rows=[darken(gold, 0.2), gold, lighten(gold, 0.15), lighten(gold, 0.35)])
    z_top += 0.105
    nozzle(body, 0.19, 0.03, 0.16, 0.25, darken(gold, 0.4), glow=glow, lip=(cyan, MAT_GLOW))
    fin = [(0.30, 0.17), (0.43, 0.0), (0.615, 0.0), (0.615, 0.17), (0.36, 0.72)]
    four_fins(body, fin, 0.105, gold, fin_tints(gold, lighten(gold, 0.4)))
    # The core window: a gold frame with a dark pane; the core itself is the Hue_ part.
    z_core = 0.72
    proud = 0.035
    porthole(body, r, z_core, gold, darken(cyan, 0.6), frame_radius=0.19, pane_radius=0.14, proud=proud)
    model.add(body)

    core = Part("Hue_Core")
    xf = rot_z(front(90.0))                          # the part's -y faces the camera
    face = r * math.cos(math.pi / 12.0) + proud
    spot = tuple(xf @ Vector((0.0, -face, z_core)))
    pale = lighten(cyan, 0.55)                       # nearly white: the game lays its hue over it
    core.ball(0.128, (0.0, 0.0, 0.0), pale, segs=8, rings=4, mat=MAT_GLOW, scale=(1.0, 0.42, 1.0),
              xf=move(*spot) @ xf, rows=[mix(pale, cyan, 0.5), mix(pale, cyan, 0.2), pale,
                                         lighten(pale, 0.6)])
    model.add_moving(core, spot)

    crown = Part("Spin_Crown")
    z_crown = 1.25
    rich = mix(gold, "orange", 0.12)
    crown.lathe([(0.30, z_crown - 0.04), (0.392, z_crown - 0.05), (0.402, z_crown + 0.035),
                 (0.30, z_crown + 0.035), (0.30, z_crown - 0.04)],
                [darken(rich, 0.3), (rich, lighten(gold, 0.15)), lighten(gold, 0.3), darken(rich, 0.3)],
                segs=12, mat=MAT_METAL, sharp=(0, 1, 2, 3))
    for k in range(6):
        az = front(30.0 + 60.0 * k)
        out, along = az_vec(az), az_vec(az + 90.0)
        tip = out * 0.425 + UP * (z_crown + 0.20)
        spike(crown, out * 0.365 + UP * (z_crown + 0.02), along * 0.095, out * 0.034, tip,
              rich, lighten(gold, 0.35), MAT_METAL)
        gem(crown, 0.042, tip, cyan, height=1.1, mat=MAT_METAL, bake=None)
    model.add_moving(crown, (0.0, 0.0, z_crown), axis=(0.0, 0.0, 1.0), speed=0.8)
    bomb_markers(model, z_top, 0.03, 0.70)
    model.meta.update(tier=15, name=t["name"], hover=0.0, shadow_radius=0.58)
    return model


# --------------------------------------------------------------------------- family 16-19

# Sounding rockets: thin, tall research rockets. One function, four steps. Every step adds
# one mass to the outline and one colour block, so two neighbours never differ in a detail
# only:
#   0 (tier 16) a short pencil: long white nose cone, four small clipped fins
#   1 (tier 17) taller, with a hammerhead: a payload fairing wider than the tube (accent)
#   2 (tier 18) taller again, a second set of fins half-way up, a dark nose cone
#   3 (tier 19) the tallest, on a fat white booster with large fins; a lit window band
#               round the fairing and a probe on the nose. The booster leads into the
#               two-stage rockets of tiers 20 to 24.
# The tube stays thin in all four (radius 0.15 to 0.165): that is what sets the family
# apart from the chunky rockets before and after it.
SOUNDING = (
    # tube radius, where the nose starts, tip, fin reach, top of the fin on the hull
    {"r": 0.150, "z_nose": 0.74, "z_top": 1.16, "reach": 0.40, "fin_top": 0.42},
    {"r": 0.155, "z_nose": 0.98, "z_top": 1.32, "reach": 0.44, "fin_top": 0.45},
    {"r": 0.160, "z_nose": 1.10, "z_top": 1.46, "reach": 0.50, "fin_top": 0.48},
    {"r": 0.165, "z_nose": 1.19, "z_top": 1.49, "reach": 0.60, "fin_top": 0.56},
)


def build_sounding(scene, tier):
    step = tier - 16
    spec = SOUNDING[step]
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    cyan = rgb(t["color"])
    navy = rgb(t["color_secondary"])
    accent = rgb(t["color_accent"])
    glow = rgb(t["glow_color"])
    white = rgb("white")
    r, z_nose, z_top = spec["r"], spec["z_nose"], spec["z_top"]
    r_fair = r + 0.062                               # the hammerhead fairing
    r_boost = 0.235
    z_tube = 0.27                                    # where the tube starts
    if step == 3:                                    # booster, then a taper down to the tube
        z_stripe, z_boost, z_tube = 0.33, 0.50, 0.61
        pts = [(0.13, 0.14), (0.19, 0.17), (r_boost, 0.27), (r_boost, z_stripe), (r_boost, z_stripe + 0.09),
               (r_boost, z_boost), (r, z_tube)]
    else:
        z_stripe, z_boost = 0.27, 0.0
        pts = [(0.09, 0.14), (0.125, 0.17), (r, z_tube), (r, z_tube + 0.07)]
    z_fair = z_nose - 0.19                           # the fairing starts to widen here
    r_nose = r
    if step >= 1:
        pts += [(r, z_fair - 0.08), (r, z_fair), (r_fair, z_fair + 0.06)]
        r_nose = r_fair
        if step == 3:                                # two more rings: the lit window band
            pts += [(r_fair, z_nose - 0.10), (r_fair, z_nose - 0.03)]
    hard = len(pts)
    pts += [(r_nose, z_nose)] + ogive(r_nose, z_nose, z_top, rows=5, power=1.0 if step == 0 else 0.85)
    nose_col = {0: white, 1: accent}.get(step, darken(navy, 0.1))

    def colour(z):
        if z >= z_nose:
            return mix(nose_col, lighten(nose_col, 0.25), (z - z_nose) / (z_top - z_nose))
        if step >= 1 and z >= z_fair:
            return mix(accent, lighten(accent, 0.12), (z - z_fair) / (z_nose - z_fair))
        if step >= 1 and z >= z_fair - 0.08:
            return white                             # collar under the fairing
        if step == 3:
            if z < 0.27:
                return navy
            if z < z_boost:
                return navy if z_stripe <= z <= z_stripe + 0.09 else white
            if z < z_tube:
                return navy                          # the taper between booster and tube
        elif z < z_tube + 0.07:
            return navy                              # tail and a band at the foot of the tube
        return mix(darken(cyan, 0.08), cyan, (z - z_tube) / (z_nose - z_tube))

    rows = rows_by_height(pts, colour)
    if step == 3:
        rows[hard - 2] = (lighten(glow, 0.2), MAT_GLOW)
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard + 1)))
    if step == 3:
        nozzle(body, 0.19, 0.03, 0.13, 0.20, rgb("gunmetal"), glow=glow)
        # A probe on the nose.
        body.lathe([(0.036, z_top - 0.06), (0.03, z_top + 0.08), (0.0, z_top + 0.11)], [white, white],
                   segs=6, mat=MAT_METAL)
        z_top += 0.11
    else:
        nozzle(body, 0.19, 0.03, 0.095, 0.145, rgb("gunmetal"), glow=glow)

    # Tail fins: clipped, with a tall outer edge, unlike the sharp swept fins of tiers 20 to 24.
    root = r_boost if step == 3 else r
    reach = spec["reach"]
    outline = [(root - 0.05, 0.15), (reach - 0.13, 0.0), (reach, 0.0), (reach, 0.20 + 0.03 * step),
               (root - 0.035, spec["fin_top"])]
    fin_col = accent if step == 3 else navy
    four_fins(body, outline, 0.08, fin_col, fin_tints(fin_col, white if step == 3 else None))
    if step >= 2:
        # The second set, half-way up the tube: two in profile, two short ones front and back.
        z_mid = z_fair - 0.36
        mid = [(r - 0.03, z_mid), (r + 0.18, z_mid - 0.02), (r + 0.18, z_mid + 0.06), (r - 0.03, z_mid + 0.20)]
        for offset in (90.0, -90.0, 0.0, 180.0):
            scale = 1.0 if abs(offset) == 90.0 else 0.3
            body.fin(scale_outline(mid, scale), 0.065, accent, front(offset), inset=0.02,
                     colors=[darken(accent, 0.1), accent, lighten(accent, 0.2), accent])
    model.add(body)
    bomb_markers(model, z_top, 0.03, 0.62 if step < 3 else 0.74)
    model.meta.update(tier=tier, name=t["name"], hover=0.0, family="sounding", step=step,
                      shadow_radius=round(0.9 * reach, 3))
    return model


def _family(tier):
    return lambda scene: build_sounding(scene, tier)


# The table build_assets.py looks for: file name (without folder) -> builder.
MODELS = {
    "bomb_010": build_bomb_010,
    "bomb_011": build_bomb_011,
    "bomb_012": build_bomb_012,
    "bomb_013": build_bomb_013,
    "bomb_014": build_bomb_014,
    "bomb_015": build_bomb_015,
    "bomb_016": _family(16),
    "bomb_017": _family(17),
    "bomb_018": _family(18),
    "bomb_019": _family(19),
}
