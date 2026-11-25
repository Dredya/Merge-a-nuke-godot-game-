"""Era III "Exotic": tiers 51 to 74 in four families of six, and tier 75 Transcendent.

    51-56  plasma lance       an open frame of white rails around a glowing core rod
    57-62  ion drive          a ring fin with a glowing grid, turning emitter discs
    63-68  antimatter bottle  a pulsing core held between two cups by white clamps
    69-74  crystal spike      a faceted crystal warhead with shard fins
    75     Transcendent       a hull cut into floating slices around a core of light

What sets the era apart from eras I and II: about a quarter of the surface glows, every
model floats (meta hover; the model itself still starts at z = 0) and every model has an
orbiting or turning part. They are still rockets: a nose in another colour, a hull, fins
that stand clear, an engine bell underneath.

Each family is one function with the step (0 to 5) as its parameter. Every step changes
the outline and adds one big colour block, and the four families have four outlines:
tall and thin with rails (lance), a disc round the tail (ion drive), a ball in claws
(bottle), sharp facets (crystal).

Heights: a model's top plus its hover stays inside the height limit of its kind, so a
floating bomb reaches no higher on screen than one that stands on the pad.

Helpers that live here because mn_core has none (candidates for mn_core later):
duct, glow_disc, bar, bead, orbiters, crystal, shard, gear, bell, hull_slice, arc_plate.
"""
import math

from mathutils import Matrix, Vector

from mn_core import (CAM_FROM, MAT_GLOW, MAT_METAL, MAT_PAINT, SUN_FROM, Model, Part, az_vec,
                     bomb_markers, darken, four_fins, front, lighten, mix, move, nozzle, ogive,
                     rgb, rot_x, rot_y, rot_z, rows_by_height, tier_data)

HOVER = (0.10, 0.11, 0.12, 0.12, 0.13, 0.14)     # one number per step of a family
HOVER_MILESTONE = 0.16
# Painted facets (crystals) are lightest where they face this direction: the sun, a bit raised.
KEY_LIGHT = (SUN_FROM + Vector((0.0, 0.0, 0.35))).normalized()
GLOW_VIEW = (CAM_FROM + Vector((0.0, 0.0, 0.5))).normalized()


# --------------------------------------------------------------------------- helpers

def duct(part, r_in, r_out, z0, z1, outer, top, inner, bottom, segs=12, xf=None):
    """Ring fin: a short tube around the axis with four walls, each in its own colour."""
    pts = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]
    part.lathe(pts, [bottom, outer, top, inner], segs=segs, xf=xf, sharp=(0, 1, 2, 3))


def glow_disc(part, r_outer, r_inner, z, rim, centre, segs=12, xf=None):
    """Flat glowing ring that faces up: the grid in a ring fin, the top of an emitter."""
    part.lathe([(r_outer, z), (r_inner, z)], [(rim, centre)], segs=segs, mat=MAT_GLOW, xf=xf)


def bar(part, az_deg, outline, thick, color, mat=MAT_PAINT, colors=None):
    """A beam or plate in the plane through the axis: Part.fin without a root, so all of
    its edges are closed and chamfered. outline is (radius, height) points."""
    part.fin(outline, thick, color, az_deg, mat=mat, root=(), inset=0.012, colors=colors)


def bead(part, radius, loc, color, xf=None, mat=MAT_GLOW):
    """A 20-triangle ball for small things that orbit (orbit_ring's beads cost 48)."""
    low = rgb(color)
    high = lighten(low, 0.4)
    part.icoball(radius, loc, lambda d: mix(low, high, 0.5 + 0.5 * d.z), subdivisions=1, mat=mat,
                 xf=xf)


def orbiters(part, count, radius, z, bead_radius, color, tilt_deg=0.0, start_deg=0.0):
    """count beads on a circle round the axis, for a Spin_ part. tilt_deg tips the circle
    about the line to the camera, so the beads rise on one side of the screen."""
    place = move(0.0, 0.0, z) @ rot_z(front()) @ rot_x(tilt_deg)
    for k in range(count):
        bead(part, bead_radius, (radius, 0.0, 0.0), color,
             xf=place @ rot_z(start_deg + 360.0 * k / count))


def _tone(color, normal, depth):
    """Painted light for a flat facet: lighter towards KEY_LIGHT, darker away from it."""
    k = normal.normalized().dot(KEY_LIGHT)
    return lighten(color, depth * k) if k >= 0.0 else darken(color, -depth * 1.25 * k)


def crystal(part, r_base, r_wide, z_wide, z_tip, low, high, sides=6, xf=None, turn=0.0,
            tip_glow=None, tip_from=0.5, mat=MAT_PAINT, depth=0.26):
    """Faceted crystal along the local Z axis: a foot of radius r_base at z = 0, widest
    (r_wide) at z_wide, a point at z_tip. Flat facets, each with its own painted tone, and
    a gradient from `low` at the foot to `high` at the point. tip_glow puts the part of the
    point above tip_from (0 to 1) on the glow material. turn is the azimuth of one edge."""
    xf = Matrix.Identity(4) if xf is None else xf
    spin = xf.to_3x3()
    angles = [math.radians(turn) + math.tau * i / sides for i in range(sides)]

    def ring(r, z):
        return [part.vert((math.cos(a) * r, math.sin(a) * r, z), xf) for a in angles]

    base, wide = ring(r_base, 0.0), ring(r_wide, z_wide)
    cut = None
    if tip_glow is not None:
        cut = ring(r_wide * (1.0 - tip_from), z_wide + (z_tip - z_wide) * tip_from)
    tip = part.vert((0.0, 0.0, z_tip), xf)
    middle = mix(low, high, 0.45)
    for i in range(sides):
        j = (i + 1) % sides
        a = angles[i] + math.pi / sides
        out = Vector((math.cos(a), math.sin(a), 0.0))
        n_low = spin @ (out * z_wide + Vector((0.0, 0.0, r_base - r_wide)))
        n_top = spin @ (out * (z_tip - z_wide) + Vector((0.0, 0.0, r_wide)))
        c0, c1 = _tone(low, n_low, depth), _tone(middle, n_low, depth)
        part.face((base[i], base[j], wide[j], wide[i]), None, mat, smooth=False,
                  colors=(c0, c0, c1, c1))
        c1, c2 = _tone(middle, n_top, depth), _tone(high, n_top, depth)
        if cut is None:
            part.face((wide[i], wide[j], tip), None, mat, smooth=False, colors=(c1, c1, c2))
        else:
            c_cut = mix(c1, c2, tip_from)
            part.face((wide[i], wide[j], cut[j], cut[i]), None, mat, smooth=False,
                      colors=(c1, c1, c_cut, c_cut))
            g0 = _tone(tip_glow, n_top, depth * 0.6)
            part.face((cut[i], cut[j], tip), None, MAT_GLOW, smooth=False,
                      colors=(g0, g0, lighten(g0, 0.35)))
    part.face(base[::-1], darken(low, 0.3), mat, smooth=False)


def shard(part, radius, up, down, color, xf=None, sides=4, turn=0.0, mat=MAT_GLOW, depth=0.3):
    """A small crystal with a point at both ends (floating and orbiting shards)."""
    xf = Matrix.Identity(4) if xf is None else xf
    spin = xf.to_3x3()
    angles = [math.radians(turn) + math.tau * i / sides for i in range(sides)]
    ring = [part.vert((math.cos(a) * radius, math.sin(a) * radius, 0.0), xf) for a in angles]
    top = part.vert((0.0, 0.0, up), xf)
    bottom = part.vert((0.0, 0.0, -down), xf)
    for i in range(sides):
        j = (i + 1) % sides
        a = angles[i] + math.pi / sides
        out = Vector((math.cos(a), math.sin(a), 0.0))
        c_up = _tone(color, spin @ (out * up + Vector((0.0, 0.0, radius))), depth)
        c_down = _tone(color, spin @ (out * down - Vector((0.0, 0.0, radius))), depth)
        part.face((ring[i], ring[j], top), None, mat, smooth=False,
                  colors=(c_up, c_up, lighten(c_up, 0.3)))
        part.face((ring[j], ring[i], bottom), c_down, mat, smooth=False)


def gear(part, r_out, r_low, z0, z1, side, top, teeth=6, mat=MAT_GLOW):
    """A toothed disc round the axis, for a Spin_ part: the teeth show that it turns."""
    poly = []
    pitch = 360.0 / teeth
    for k in range(teeth):
        for share, r in ((-0.27, r_out), (0.27, r_out), (0.36, r_low), (0.64, r_low)):
            p = az_vec(front() + (k + share) * pitch, r)
            poly.append((p.x, p.y))
    part.prism(poly, z0, z1, side, mat=mat, top_color=top)


def bell(part, z_top, z_exit, r_throat, r_exit, color, hot, segs=12, wall=0.035):
    """mn_core.nozzle on the paint material: for a model that has no surface to spare
    for MN_Metal (the milestone's six draw items)."""
    depth = z_top - z_exit
    inside = darken(color, 0.55)
    pts = [(0.0, z_exit + depth * 0.7), (max(r_throat - wall, 0.02), z_exit + depth * 0.7),
           (r_exit - wall, z_exit), (r_exit, z_exit), (r_exit, z_exit + depth * 0.18),
           (r_throat, z_top)]
    rows = [(hot, MAT_GLOW), (inside, darken(inside, 0.3)), color, color,
            (darken(color, 0.12), color)]
    part.lathe(pts, rows, segs=segs, sharp=(1, 2, 3, 4))


def hull_slice(part, r_in, r_out, z0, z1, wall_at, trim, top, bottom, segs=12, bevel=0.028):
    """One floating slice of a hull. wall_at(index) gives the colour of each outer facet,
    so a slice that turns shows it. The inner wall is left out: the core fills the hole."""
    phase = math.radians(front() + 180.0 / segs)
    profile = [(r_in, z0), (r_out - bevel, z0), (r_out, z0 + bevel), (r_out, z1 - bevel),
               (r_out - bevel, z1), (r_in, z1)]
    rings = [[part.vert((math.cos(phase + math.tau * s / segs) * r,
                         math.sin(phase + math.tau * s / segs) * r, z)) for s in range(segs)]
             for r, z in profile]
    for s in range(segs):
        s2 = (s + 1) % segs
        tints = [bottom, trim, wall_at(s), trim, top]
        for i, tint in enumerate(tints):
            part.face((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]), tint)
    for ring in rings[1:5]:
        for s in range(segs):
            edge = part.bm.edges.get((ring[s], ring[(s + 1) % segs]))
            if edge is not None:
                edge.smooth = False


def arc_plate(part, r_in, r_out, z0, z1, az_deg, span_deg, color, top, steps=2):
    """A curved shell plate: a piece of hull that has come loose and orbits."""
    poly = []
    for i in range(steps + 1):
        p = az_vec(az_deg - span_deg * 0.5 + span_deg * i / steps, r_out)
        poly.append((p.x, p.y))
    for i in range(steps, -1, -1):
        p = az_vec(az_deg - span_deg * 0.5 + span_deg * i / steps, r_in)
        poly.append((p.x, p.y))
    part.prism(poly, z0, z1, color, top_color=top)


def _glow_share(model, *parts):
    """Notes how much of the surface is on the glow material (the era asks for a quarter)."""
    area = {}
    for part in parts:
        for face in part.bm.faces:
            name = part.mats[face.material_index]
            area[name] = area.get(name, 0.0) + face.calc_area()
    total = sum(area.values())
    share = area.get(MAT_GLOW, 0.0) / total if total > 0.0 else 0.0
    model.meta["glow_share"] = round(share, 3)
    print("MN_ERA3 %s glow %2.0f%% of the surface" % (model.key, share * 100.0))


def _colours(t):
    return (rgb(t["color"]), rgb(t["color_secondary"]), rgb(t["color_accent"]),
            rgb(t["glow_color"]))


# --------------------------------------------------------------------------- 51-56 plasma lance

# One function, six steps:
#   0 (51) short: a low cage, a short white nose, small blade fins
#   1 (52) tall: a long dark needle nose with a glowing point
#   2 (53) wide: large blade fins in the accent colour, a collar round the cage
#   3 (54) trident: two side prongs with glowing points
#   4 (55) long prongs that reach from the fins to the nose, the point pulses
#   5 (56) a guard disc under the nose with running lights, a third prong, an emitter ball
LANCE_CAGE_TOP = (0.74, 0.92, 0.92, 0.92, 0.96, 0.96)
LANCE_TIP = (1.10, 1.38, 1.38, 1.38, 1.42, 1.38)
LANCE_FIN = ((0.43, 0.44), (0.47, 0.50), (0.60, 0.62), (0.56, 0.56), (0.58, 0.56), (0.60, 0.58))


def _prong(part, az_deg, radius, z0, z1, point, shaft, foot, glow, strip=None):
    """A side lance: a thin six-sided shaft with a glowing point."""
    xf = rot_z(az_deg) @ move(radius, 0.0, 0.0)
    pts = [(0.0, z0), (0.058, z0 + 0.08)]
    rows = [foot]
    if strip is not None:
        z_a, z_b = z0 + (z1 - z0) * 0.38, z0 + (z1 - z0) * 0.72
        pts += [(0.058, z_a), (0.058, z_b)]
        rows += [shaft, (strip, MAT_GLOW)]
    pts += [(0.058, z1), (0.08, z1), (0.0, z1 + point)]
    rows += [shaft, foot, (glow, MAT_GLOW)]
    part.lathe(pts, rows, segs=6, xf=xf, sharp=tuple(range(1, len(pts) - 1)))


def build_plasma_lance(scene, tier):
    step = tier - 51
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    blue, dark, accent, glow = _colours(t)
    white = rgb("white")
    hot = lighten(glow, 0.6)
    spark = lighten(accent, 0.3)
    r = 0.22
    z_c0, z_c1 = 0.46, LANCE_CAGE_TOP[step]
    z_sh = z_c1 + 0.10
    z_tip = LANCE_TIP[step]
    z_mid = (z_c0 + z_c1) * 0.5

    # Engine block with a glowing band, closed on top where the cage starts.
    tail = [(0.12, 0.13), (0.19, 0.16), (r, 0.24), (r, 0.29), (r + 0.018, 0.30), (r + 0.018, 0.39),
            (r, 0.40), (r, z_c0), (0.08, z_c0)]
    body.lathe(tail, [darken(dark, 0.2), dark, (darken(blue, 0.12), blue), blue, (hot, MAT_GLOW),
                      blue, blue, dark], segs=12, sharp=(1, 2, 3, 4, 5, 6, 7))
    nozzle(body, 0.17, 0.0, 0.11, 0.18, rgb("gunmetal"), glow=glow)

    # Shoulder block and nose. From step 1 the point of the nose glows.
    n_rows = 6
    head = [(0.08, z_c1), (r, z_c1), (r, z_sh)]
    head += ogive(r, z_sh, z_tip, rows=n_rows, power=0.8 if step == 0 else 1.1)
    nose = white if step == 0 else darken(dark, 0.1)
    head_rows = [dark, blue]
    for i in range(n_rows):
        if step > 0 and i >= n_rows - 2:
            head_rows.append((spark, MAT_GLOW))
        else:
            head_rows.append((mix(nose, lighten(nose, 0.22), i / n_rows),
                              mix(nose, lighten(nose, 0.22), (i + 1) / n_rows)))
    body.lathe(head, head_rows, segs=12, sharp=(1, 2, n_rows))

    # The open frame: three white rails (the side towards the camera stays open) around
    # the core rod, which is brightest in the middle.
    rail = [(r - 0.05, z_c0 - 0.03), (r + 0.014, z_c0 - 0.03), (r + 0.014, z_c1 + 0.03),
            (r - 0.05, z_c1 + 0.03)]
    for offset in (90.0, -90.0, 180.0):
        bar(body, front(offset), rail, 0.085, white,
            colors=[darken(white, 0.12), darken(white, 0.12), white, white])
    edge = mix(glow, hot, 0.35)
    body.lathe([(0.088, z_c0 - 0.01), (0.108, z_mid), (0.088, z_c1 + 0.01)],
               [(edge, hot), (hot, edge)], segs=8, mat=MAT_GLOW)
    if step >= 2:
        duct(body, r - 0.04, r + 0.05, z_mid - 0.04, z_mid + 0.04, (darken(blue, 0.1), blue),
             lighten(blue, 0.15), dark, dark)

    reach, z_fin = LANCE_FIN[step]
    blade = [(r - 0.07, 0.18), (reach - 0.06, 0.0), (reach, 0.08), (r - 0.05, z_fin)]
    fin_col = dark if step < 2 else accent
    four_fins(body, blade, 0.085, fin_col,
              [fin_col, darken(fin_col, 0.12), lighten(fin_col, 0.25), fin_col])

    if step >= 3:
        long = step >= 4
        r_p = 0.41
        z0, z1, point = (0.44, 1.04, 0.18) if long else (0.62, 0.98, 0.16)
        # Two prongs, left and right as the camera sees them; a third one at the back
        # cost 300 triangles and could not be seen.
        for offset in (90.0, -90.0):
            az = front(offset)
            _prong(body, az, r_p, z0, z1, point, white, blue, spark, strip=hot if long else None)
            for z_a in (z_c1 - 0.04, z_c0 + 0.06) if long else (z_c1 - 0.06,):
                bar(body, az, [(r - 0.03, z_a - 0.04), (r_p, z_a - 0.07), (r_p, z_a + 0.02),
                               (r - 0.03, z_a + 0.08)], 0.065, blue)
    z_top = z_tip
    if step == 5:
        # Guard disc under the nose (the vamplate of a lance) and an emitter ball on the point.
        body.lathe([(r, z_c1 + 0.02), (0.33, z_c1 + 0.05), (0.33, z_c1 + 0.10), (r, z_sh + 0.05)],
                   [dark, accent, lighten(accent, 0.2)], segs=12, sharp=(1, 2))
        body.icoball(0.075, (0.0, 0.0, z_tip + 0.01), lambda d: mix(spark, (1.0, 1.0, 1.0),
                                                                  0.3 + 0.3 * d.z),
                     subdivisions=1, mat=MAT_GLOW)
        z_top = z_tip + 0.085

    moving = []
    coil = Part("Spin_Coil")                # sparks that climb the rod as the part turns
    n = 3 if step < 4 else 4
    for k in range(n):
        z = z_c0 + 0.05 + (z_c1 - z_c0 - 0.10) * k / (n - 1)
        p = az_vec(front(360.0 * k / n), 0.128, z)
        bead(coil, 0.047, tuple(p), spark)
    moving.append((coil, (0.0, 0.0, z_mid), 2.4))
    if step == 5:
        lights = Part("Spin_GuardLights")
        orbiters(lights, 3, 0.33, z_c1 + 0.125, 0.05, hot)
        moving.append((lights, (0.0, 0.0, z_c1 + 0.125), -1.5))
    _glow_share(model, body, *[m[0] for m in moving])
    model.add(body)
    for part, pivot, speed in moving:
        model.add_moving(part, pivot, axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, z_top, 0.0, z_mid)
    model.meta.update(tier=tier, name=t["name"], hover=HOVER[step], family="plasma_lance", step=step,
                      shadow_radius=round(0.42 + 0.02 * step, 3))
    return model


# --------------------------------------------------------------------------- 57-62 ion drive

# One function, six steps:
#   0 (57) short, a white dome nose, one ring fin with a glowing grid and running lights
#   1 (58) tall, a dark pointed nose, a glowing band, a wider ring
#   2 (59) a turning emitter disc round the middle of the hull, the nose in the accent colour
#   3 (60) two thruster pods on the ring
#   4 (61) a second emitter disc under the nose, four pods
#   5 (62) tall pods, a larger lower disc, an emitter mast on the nose
ION_NOSE = (0.72, 0.90, 0.92, 0.92, 0.96, 0.94)
ION_TIP = (1.02, 1.32, 1.36, 1.36, 1.40, 1.34)
ION_RING = (0.42, 0.47, 0.47, 0.47, 0.47, 0.47)


def _pod(part, az_deg, radius, z1, hull, trim, nose, r=0.082):
    """A thruster pod that sits on the outside of the ring fin."""
    xf = rot_z(az_deg) @ move(radius, 0.0, 0.0)
    pts = [(0.05, 0.02), (r, 0.07), (r, z1)] + ogive(r, z1, z1 + 0.17, rows=2, power=0.8)
    part.lathe(pts, [trim, (darken(hull, 0.08), hull), nose, nose], segs=6, xf=xf, sharp=(1, 2))


def build_ion_drive(scene, tier):
    step = tier - 57
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    indigo, dark, accent, glow = _colours(t)
    white = rgb("white")
    hot = lighten(glow, 0.6)
    spark = lighten(accent, 0.3)
    r = 0.19
    z_nose, z_tip = ION_NOSE[step], ION_TIP[step]
    z_split = 0.50 if step == 0 else 0.56            # hull colour below, white above
    ring_r = ION_RING[step]
    z_r0, z_r1 = 0.05, 0.27

    pts = [(0.11, 0.14), (r, 0.19), (r, 0.34), (r, z_split)]
    band = None
    if step >= 1:                                     # raised glowing band at the colour split
        band = len(pts)
        pts += [(r + 0.018, z_split + 0.01), (r + 0.018, z_split + 0.08), (r, z_split + 0.09)]
    hard = len(pts)
    pts += [(r, z_nose)] + ogive(r, z_nose, z_tip, rows=5, power=0.5 if step == 0 else 0.95)
    nose = {0: white, 1: darken(dark, 0.1)}.get(step, accent)

    def colour(z):
        if z >= z_nose:
            return mix(nose, lighten(nose, 0.25), (z - z_nose) / (z_tip - z_nose))
        if z >= z_split:
            return white
        if z < 0.34:
            return dark
        return mix(darken(indigo, 0.1), indigo, (z - 0.34) / (z_split - 0.34))

    rows = rows_by_height(pts, colour)
    if band is not None:
        rows[band] = (hot, MAT_GLOW)
    body.lathe(pts, rows, segs=12, sharp=tuple(range(1, hard + 1)))
    nozzle(body, 0.17, 0.0, 0.10, 0.16, rgb("gunmetal"), glow=glow)

    # The ring fin: a white tube round the tail, a glowing grid inside it, three struts
    # that are the fins (none points at the camera).
    r_in = ring_r - 0.07
    duct(body, r_in, ring_r, z_r0, z_r1, (rgb("steel"), white), white, darken(dark, 0.1),
         darken(dark, 0.3))
    glow_disc(body, r_in, r - 0.02, 0.13, mix(glow, hot, 0.25), hot)
    strut = [(r - 0.04, 0.10), (ring_r - 0.04, 0.10), (ring_r - 0.04, z_r1 - 0.02), (r - 0.04, 0.50)]
    for offset in (90.0, -90.0, 180.0):
        body.fin(strut, 0.075, indigo, front(offset), root=(0, 3),
                 colors=[indigo, darken(indigo, 0.1), lighten(indigo, 0.2), indigo])

    if step >= 3:
        pods = (90.0, -90.0) if step == 3 else (90.0, -90.0, 0.0, 180.0)
        for offset in pods:
            _pod(body, front(offset), ring_r + 0.045, 0.52 if step == 5 else 0.36, white, dark, accent)
    z_top = z_tip
    if step == 5:
        # Emitter mast on the nose, with a ball.
        body.lathe([(0.035, z_tip - 0.06), (0.03, z_tip + 0.05)], [white], segs=6, mat=MAT_METAL)
        body.icoball(0.065, (0.0, 0.0, z_tip + 0.07), lambda d: mix(spark, (1.0, 1.0, 1.0),
                                                                  0.3 + 0.3 * d.z),
                     subdivisions=1, mat=MAT_GLOW)
        z_top = z_tip + 0.135

    moving = []
    lights = Part("Spin_Lights")            # running lights on the rim of the ring fin
    orbiters(lights, 3, ring_r - 0.035, z_r1 + 0.03, 0.058, spark, start_deg=40.0)
    moving.append((lights, (0.0, 0.0, z_r1 + 0.03), 1.8))
    if step >= 2:
        disc = Part("Spin_Emitter")
        r_disc = 0.34 if step == 5 else 0.31
        gear(disc, r_disc, r_disc - 0.07, 0.70, 0.77, mix(glow, hot, 0.2), hot)
        moving.append((disc, (0.0, 0.0, 0.735), -1.2))
    if step >= 4:
        disc = Part("Spin_EmitterTop")
        z_d = z_nose - 0.01
        gear(disc, 0.26, 0.20, z_d, z_d + 0.06, mix(glow, hot, 0.2), hot)
        moving.append((disc, (0.0, 0.0, z_d + 0.03), 1.6))
    _glow_share(model, body, *[m[0] for m in moving])
    model.add(body)
    for part, pivot, speed in moving:
        model.add_moving(part, pivot, axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, z_top, 0.0, 0.66)
    model.meta.update(tier=tier, name=t["name"], hover=HOVER[step], family="ion_drive", step=step,
                      shadow_radius=round(ring_r * 0.95 + (0.06 if step >= 3 else 0.0), 3))
    return model


# --------------------------------------------------------------------------- 63-68 antimatter bottle

# One function, six steps:
#   0 (63) small: the core between two cups, a white dome on top, stub fins
#   1 (64) a pointed nose with a glowing point
#   2 (65) large swept fins
#   3 (66) magnet coils on the clamps (two ears)
#   4 (67) a wide field brim over the core, a bigger core
#   5 (68) a second, smaller bottle on top of the first
BOTTLE_CORE = (0.26, 0.27, 0.28, 0.29, 0.31, 0.255)
BOTTLE_STRETCH = 1.25
BOTTLE_HOLD = 0.6            # the cups reach this far up the half height of the core


def _core_ball(part, radius, z, stretch, low, high, subdivisions=2):
    def tint(d):
        return mix(low, high, max(0.0, d.dot(GLOW_VIEW)) ** 1.6)

    part.icoball(radius, (0.0, 0.0, z), tint, subdivisions=subdivisions, mat=MAT_GLOW,
                 scale=(1.0, 1.0, stretch))


def _clamps(part, radius, half, z_centre, r_cup, z_rim, z_rim2, color, width=0.075, thick=0.045):
    """Three C-shaped clamps round a core (left, right, back; the camera side stays open).
    Returns the outer radius of the clamps."""
    r_i = radius * 1.07 + 0.03
    r_o = r_i + width
    a = half * 0.42
    foot = r_cup - 0.03
    outline = [(foot, z_rim - 0.10), (r_o, z_centre - a - 0.02), (r_o, z_centre + a + 0.02),
               (foot, z_rim2 + 0.10), (foot, z_rim2 + 0.01), (r_i, z_centre + a - 0.05),
               (r_i, z_centre - a + 0.05), (foot, z_rim - 0.01)]
    for offset in (90.0, -90.0, 180.0):
        part.slab(outline, thick, color, xf=rot_z(front(offset)), top_color=color)
    return r_o


def build_antimatter_bottle(scene, tier):
    step = tier - 63
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    violet, dark, accent, glow = _colours(t)
    white = rgb("white")
    hot = lighten(glow, 0.6)
    core_low, core_high = accent, lighten(accent, 0.75)
    rc = BOTTLE_CORE[step]
    half = rc * BOTTLE_STRETCH
    z_blk = 0.30                                    # top of the engine block
    z_rim = z_blk + 0.10                            # rim of the lower cup
    zc = z_rim + BOTTLE_HOLD * half                 # centre of the core
    z_rim2 = zc + BOTTLE_HOLD * half                # rim of the upper cup
    r_cup = rc * 0.8 * 1.09 + 0.045

    # Engine block and lower cup.
    cup = [(0.11, 0.13), (0.17, 0.16), (0.19, 0.21), (0.19, z_blk), (r_cup, z_rim - 0.03),
           (r_cup, z_rim), (r_cup - 0.045, z_rim), (0.0, z_rim - 0.10)]
    body.lathe(cup, [dark, dark, (darken(violet, 0.15), violet), (violet, lighten(violet, 0.1)),
                     white, white, darken(dark, 0.3)], segs=12, sharp=(1, 2, 3, 4, 5, 6))
    nozzle(body, 0.17, 0.0, 0.10, 0.17, rgb("gunmetal"), glow=glow)

    # Upper cup and nose, or (step 5) a waist that carries the second bottle.
    moving = []
    if step == 5:
        r2 = 0.165
        half2 = r2 * 1.1
        z_w = z_rim2 + 0.15
        zc2 = z_w + BOTTLE_HOLD * half2
        z_rim3 = zc2 + BOTTLE_HOLD * half2
        r_cup2 = r2 * 0.8 * 1.09 + 0.04
        waist = [(0.0, z_rim2 + 0.10), (r_cup - 0.045, z_rim2), (r_cup, z_rim2), (r_cup, z_rim2 + 0.04),
                 (r_cup2, z_w - 0.02), (r_cup2, z_w), (r_cup2 - 0.04, z_w), (0.0, z_w - 0.07)]
        body.lathe(waist, [darken(dark, 0.3), white, white, (violet, lighten(violet, 0.1)), white,
                           white, darken(dark, 0.3)], segs=12, sharp=(1, 2, 3, 4, 5, 6))
        z_cap, r_cap = z_rim3, r_cup2
        z_tip = z_rim3 + 0.34
        _clamps(body, r2, half2, zc2, r_cup2, z_w, z_rim3, white, width=0.06, thick=0.04)
        core_b = Part("Pulse_CoreB")
        # The small upper core is 80 triangles, not 320: the model has to stay inside 1,100.
        _core_ball(core_b, r2, zc2, 1.1, core_low, core_high, subdivisions=1)
        moving.append((core_b, (0.0, 0.0, zc2), None))
    else:
        z_cap, r_cap = z_rim2, r_cup
        z_tip = z_rim2 + (0.27 if step == 0 else 0.50)
    n_rows = 5
    cap = [(0.0, z_cap + 0.10), (r_cap - 0.045, z_cap), (r_cap, z_cap), (r_cap, z_cap + 0.05)]
    cap += ogive(r_cap, z_cap + 0.05, z_tip, rows=n_rows, power=0.55 if step == 0 else 0.95)
    nose = white if step == 0 else violet
    cap_rows = [darken(dark, 0.3), white, white]
    for i in range(n_rows):
        if step > 0 and i >= n_rows - 2:
            cap_rows.append((hot, MAT_GLOW))
        elif step > 0 and i == n_rows - 3:
            cap_rows.append(dark)
        else:
            cap_rows.append((mix(nose, lighten(nose, 0.2), i / n_rows),
                             mix(nose, lighten(nose, 0.2), (i + 1) / n_rows)))
    body.lathe(cap, cap_rows, segs=12, sharp=(1, 2, 3, n_rows, n_rows + 1))

    r_o = _clamps(body, rc, half, zc, r_cup, z_rim, z_rim2, white)
    if step >= 3:
        # Magnet coils on the two clamps the camera sees side-on.
        for offset in (90.0, -90.0):
            xf = rot_z(front(offset)) @ move(r_o - 0.01, 0.0, zc) @ rot_y(90.0)
            body.lathe([(0.115, 0.0), (0.115, 0.09), (0.08, 0.12), (0.0, 0.12)],
                       [(darken(violet, 0.1), violet), white, (hot, MAT_GLOW)], segs=8, xf=xf,
                       sharp=(1, 2))
    if step >= 4:
        # Field brim: a glowing disc round the foot of the nose (or the waist).
        z_b = z_rim2 + 0.06
        body.lathe([(r_cup - 0.01, z_b - 0.035), (r_cup + 0.10, z_b - 0.035), (r_cup + 0.10, z_b + 0.035)],
                   [dark, white], segs=12, sharp=(1,))
        glow_disc(body, r_cup + 0.10, r_cup - 0.01, z_b + 0.035, mix(glow, hot, 0.3), hot)

    stub = [(0.14, 0.15), (0.34, 0.0), (0.44, 0.0), (0.44, 0.08), (0.15, 0.30)]
    wide = [(0.14, 0.15), (0.44, 0.0), (0.59, 0.0), (0.59, 0.10), (0.15, 0.30)]
    fin_col = dark if step < 2 else violet
    four_fins(body, stub if step < 2 else wide, 0.085, fin_col,
              [fin_col, darken(fin_col, 0.1), lighten(fin_col, 0.25), lighten(fin_col, 0.35), fin_col])

    core = Part("Pulse_Core")
    _core_ball(core, rc, zc, BOTTLE_STRETCH, core_low, core_high)
    moving.insert(0, (core, (0.0, 0.0, zc), None))
    orbs = Part("Spin_Orbs")                # two or three sparks on a tilted orbit
    orbiters(orbs, 2 if step < 3 else 3, min(r_o + 0.085, 0.56), zc, 0.058, hot, tilt_deg=24.0,
             start_deg=30.0)
    moving.append((orbs, (0.0, 0.0, zc), 1.7))
    _glow_share(model, body, *[m[0] for m in moving])
    model.add(body)
    for part, pivot, speed in moving:
        if speed is None:
            model.add_moving(part, pivot)
        else:
            model.add_moving(part, pivot, axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, z_tip, 0.0, zc)
    model.meta.update(tier=tier, name=t["name"], hover=HOVER[step], family="antimatter_bottle",
                      step=step, shadow_radius=0.42 if step < 2 else 0.54)
    return model


# --------------------------------------------------------------------------- 69-74 crystal spike

# One function, six steps:
#   0 (69) one crystal on a short engine, small shard fins, two orbiting shards
#   1 (70) a taller crystal with a glowing point, two small spurs at its foot
#   2 (71) large glowing shard fins
#   3 (72) the spurs grow into two side crystals: a crown of three points
#   4 (73) a third crystal at the back, three orbiting shards, a pulsing gem in the collar
#   5 (74) five crystals, a second ring of shards that turns the other way
CRYSTAL_TIP = (1.12, 1.34, 1.36, 1.38, 1.42, 1.46)
CRYSTAL_WIDE = (0.25, 0.26, 0.26, 0.27, 0.28, 0.28)
CRYSTAL_FIN = ((0.44, 0.40), (0.46, 0.42), (0.60, 0.50), (0.58, 0.50), (0.60, 0.50), (0.60, 0.50))
#               offset, length, radius, tilt for each side crystal of a step
CRYSTAL_SIDES = (
    (),
    ((90.0, 0.34, 0.10, 34.0), (-90.0, 0.34, 0.10, 34.0)),
    ((90.0, 0.34, 0.10, 34.0), (-90.0, 0.34, 0.10, 34.0)),
    ((90.0, 0.62, 0.13, 26.0), (-90.0, 0.62, 0.13, 26.0)),
    ((90.0, 0.64, 0.13, 26.0), (-90.0, 0.64, 0.13, 26.0), (180.0, 0.56, 0.12, 24.0)),
    ((90.0, 0.66, 0.135, 27.0), (-90.0, 0.66, 0.135, 27.0), (180.0, 0.58, 0.12, 24.0),
     (38.0, 0.38, 0.10, 40.0), (-38.0, 0.38, 0.10, 40.0)),
)


def build_crystal_spike(scene, tier):
    step = tier - 69
    t = tier_data(tier)
    model = Model("bombs/bomb_%03d" % tier, "bomb", scene)
    body = Part("Body")
    violet, dark, accent, glow = _colours(t)
    white = rgb("white")
    hot = lighten(glow, 0.6)
    spark = lighten(accent, 0.3)
    low, high = mix(violet, dark, 0.3), lighten(violet, 0.32)
    z_foot = 0.47

    # Short engine block; its collar is the setting the crystal sits in.
    base = [(0.11, 0.13), (0.18, 0.16), (0.215, 0.22), (0.215, 0.34), (0.275, 0.42), (0.275, 0.49),
            (0.19, 0.52)]
    body.lathe(base, [darken(dark, 0.2), dark, (darken(dark, 0.05), lighten(dark, 0.08)), white,
                      (hot, MAT_GLOW), white], segs=12, sharp=(1, 2, 3, 4, 5))
    nozzle(body, 0.17, 0.0, 0.10, 0.17, rgb("gunmetal"), glow=glow)

    # The spike: six sides, one edge towards the camera, so a light and a dark facet show.
    crystal(body, 0.19, CRYSTAL_WIDE[step], 0.30, CRYSTAL_TIP[step] - z_foot, low, high,
            xf=move(0.0, 0.0, z_foot), turn=front(), tip_glow=spark if step >= 1 else None,
            tip_from=0.45)
    for offset, length, radius, tilt in CRYSTAL_SIDES[step]:
        az = front(offset)
        xf = rot_z(az) @ move(0.17, 0.0, 0.46) @ rot_y(tilt)
        crystal(body, radius * 0.75, radius, length * 0.42, length, low, high, sides=5, xf=xf,
                turn=front() - az, tip_glow=spark, tip_from=0.5)

    reach, z_fin = CRYSTAL_FIN[step]
    kite = [(0.15, 0.17), (reach - 0.10, 0.0), (reach, 0.14), (0.17, z_fin)]
    if step < 2:
        four_fins(body, kite, 0.08, dark, [dark, darken(dark, 0.1), lighten(dark, 0.3), dark])
    else:
        fin_glow = mix(accent, glow, 0.25)
        tints = [darken(fin_glow, 0.2), fin_glow, lighten(fin_glow, 0.45), darken(fin_glow, 0.1)]
        for offset in (90.0, -90.0, 0.0, 180.0):
            shape = kite if abs(offset) == 90.0 else [(p[0] if i in (0, 3) else 0.15 + (p[0] - 0.15) * 0.45,
                                                      p[1]) for i, p in enumerate(kite)]
            body.fin(shape, 0.08, fin_glow, front(offset), mat=MAT_GLOW, colors=tints, root_dark=1.0)

    moving = []
    shards = Part("Spin_Shards")
    n = 2 if step < 3 else 3 if step < 5 else 4
    r_orbit, z_orbit = (0.40, 0.66) if step < 3 else (0.53, 0.84)
    for k in range(n):
        az = front(45.0 + 360.0 * k / n)
        xf = rot_z(az) @ move(r_orbit, 0.0, z_orbit + (0.05 if k % 2 else -0.05)) @ rot_y(18.0)
        shard(shards, 0.06, 0.16, 0.11, spark, xf=xf, turn=45.0)
    moving.append((shards, (0.0, 0.0, z_orbit), 1.3))
    if step >= 4:
        gem = Part("Pulse_Gem")             # a faceted gem in the collar, towards the camera
        spot = az_vec(front(), 0.265, 0.455)
        shard(gem, 0.085, 0.085, 0.085, lighten(hot, 0.2), sides=6,
              xf=move(*spot) @ rot_z(front()) @ rot_y(90.0), depth=0.2)
        moving.append((gem, tuple(spot), None))
    if step == 5:
        upper = Part("Spin_ShardsHigh")
        for k in range(3):
            az = front(360.0 * k / 3)
            xf = rot_z(az) @ move(0.34, 0.0, 1.22) @ rot_y(12.0)
            shard(upper, 0.05, 0.13, 0.09, lighten(hot, 0.15), xf=xf, turn=45.0)
        moving.append((upper, (0.0, 0.0, 1.22), -1.9))
    _glow_share(model, body, *[m[0] for m in moving])
    model.add(body)
    for part, pivot, speed in moving:
        if speed is None:
            model.add_moving(part, pivot)
        else:
            model.add_moving(part, pivot, axis=(0.0, 0.0, 1.0), speed=speed)
    bomb_markers(model, CRYSTAL_TIP[step], 0.0, 0.72)
    model.meta.update(tier=tier, name=t["name"], hover=HOVER[step], family="crystal_spike", step=step,
                      shadow_radius=0.42 if step < 2 else 0.54)
    return model


# --------------------------------------------------------------------------- tier 75

def build_bomb_075(scene):
    """Tier 75 Transcendent, the capstone of era III: a rocket whose hull has come apart
    into slices that float round a core of light. From the ground up: engine block with
    gold-edged fins, a lens of light, a turning slice, the core's bulb with three loose
    shell plates in orbit, a second slice turning the other way, a second lens, and the
    nose, which floats on its own. Gold trim marks the milestone.
    Moving parts: Pulse_Core (column, bulb and both lenses), Spin_SliceLow, Spin_SliceHigh,
    Spin_Plates. Body uses two surfaces (paint and glow), so the model is six draw items."""
    t = tier_data(75)
    model = Model("bombs/bomb_075", "milestone", scene)
    body = Part("Body")
    purple, dark, accent, glow = _colours(t)
    white = rgb("white")
    gold = rgb("gold")
    hot = lighten(glow, 0.6)
    light = lighten(accent, 0.55)
    r = 0.26

    # Engine block, closed on top.
    tail = [(0.12, 0.13), (0.20, 0.16), (r, 0.23), (r, 0.27), (r + 0.018, 0.28), (r + 0.018, 0.35),
            (r, 0.36), (r, 0.40), (0.07, 0.40)]
    body.lathe(tail, [darken(dark, 0.2), dark, purple, gold, gold, gold, purple, darken(dark, 0.2)],
               segs=12, sharp=(1, 2, 3, 4, 5, 6, 7))
    bell(body, 0.17, 0.0, 0.11, 0.18, rgb("gunmetal"), glow)
    outline = [(r - 0.07, 0.16), (0.42, 0.0), (0.61, 0.0), (0.61, 0.12), (r - 0.05, 0.40)]
    four_fins(body, outline, 0.085, accent, [accent, darken(accent, 0.1), mix(accent, gold, 0.6), gold,
                                             accent])

    # The nose floats on its own: white, with a gold point and a gold foot.
    z_n0, z_n1, z_tip = 1.27, 1.33, 1.59
    r_n = 0.225
    nose = [(0.07, z_n0), (r_n - 0.02, z_n0), (r_n, z_n0 + 0.02), (r_n, z_n1)]
    nose += ogive(r_n, z_n1, z_tip, rows=6, power=0.95)
    z_cap = nose[-3][1]

    def skin(z):
        if z >= z_cap:
            return gold
        if z < z_n1:
            return gold
        return mix(lighten(purple, 0.7), white, (z - z_n1) / (z_cap - z_n1))

    rows = rows_by_height(nose, skin)
    rows[0] = darken(dark, 0.2)
    body.lathe(nose, rows, segs=12, sharp=(1, 2, 3, len(nose) - 3))

    # The core of light: a column, a bulb between the two slices, and a lens in each of
    # the narrow gaps. The lenses are wider than the hull, so light shows all round.
    core = Part("Pulse_Core")
    z_bulb = 0.82
    rim = mix(glow, hot, 0.4)
    for z_lens, r_lens in ((0.45, 0.35), (1.225, 0.31)):
        core.lathe([(0.07, z_lens - 0.035), (r_lens, z_lens), (0.07, z_lens + 0.035)],
                   [(hot, rim), (rim, light)], segs=12, mat=MAT_GLOW)
    core.lathe([(0.085, 0.66), (0.085, 1.06)], [(hot, light)], segs=8, mat=MAT_GLOW)
    _core_ball(core, 0.19, z_bulb, 1.0, accent, lighten(accent, 0.8))

    # Two slices of hull that turn against each other. Three facets in four are white,
    # the fourth is purple: the stripes show the turning.
    low = Part("Spin_SliceLow")
    hull_slice(low, 0.10, 0.27, 0.50, 0.68, lambda s: purple if s % 4 == 0 else white, gold,
               lighten(purple, 0.25), dark)
    high = Part("Spin_SliceHigh")
    hull_slice(high, 0.10, 0.235, 1.02, 1.18, lambda s: white if s % 4 == 0 else purple, gold,
               lighten(purple, 0.25), dark)
    # Three plates of the middle hull, loose and in orbit round the bulb.
    plates = Part("Spin_Plates")
    for k in range(3):
        arc_plate(plates, 0.35, 0.41, 0.70, 0.98, front(60.0 + 120.0 * k), 46.0, purple, gold)

    _glow_share(model, body, core, low, high, plates)
    model.add(body)
    model.add_moving(core, (0.0, 0.0, z_bulb))
    model.add_moving(low, (0.0, 0.0, 0.59), axis=(0.0, 0.0, 1.0), speed=0.9)
    model.add_moving(high, (0.0, 0.0, 1.10), axis=(0.0, 0.0, 1.0), speed=-0.9)
    model.add_moving(plates, (0.0, 0.0, 0.84), axis=(0.0, 0.0, 1.0), speed=0.6)
    bomb_markers(model, z_tip, 0.0, z_bulb)
    model.meta.update(tier=75, name=t["name"], hover=HOVER_MILESTONE, milestone=True,
                      shadow_radius=0.58)
    return model


# --------------------------------------------------------------------------- table

def _family(builder, tier):
    return lambda scene: builder(scene, tier)


MODELS = {}
for _first, _builder in ((51, build_plasma_lance), (57, build_ion_drive),
                         (63, build_antimatter_bottle), (69, build_crystal_spike)):
    for _tier in range(_first, _first + 6):
        MODELS["bomb_%03d" % _tier] = _family(_builder, _tier)
MODELS["bomb_075"] = build_bomb_075
