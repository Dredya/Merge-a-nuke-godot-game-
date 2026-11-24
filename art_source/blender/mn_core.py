"""Shared building blocks for the Merge-a-Nuke art scripts.

Run only through build_assets.py (Blender in the background). Nothing here touches files.

Conventions
  * 1 Blender unit = 1 Godot unit. Blender Z is up; the exporter turns it into Godot Y.
  * The game camera never moves. It looks at the models from Blender (+X, -Y, +Z), so the
    azimuth FRONT_AZ (-45 degrees) faces the player. Emblems go there; two fins of a
    four-fin rocket go at FRONT_AZ +/- 90 so they are seen in full profile.
  * Every model stands on z = 0 with its long axis up and its origin at the bottom centre.
  * Colours are painted into the mesh (corner colour attribute "Col"), no textures. The game
    owns the materials and swaps them in by the Blender material name (MN_Paint, MN_Metal,
    MN_Glow, MN_Glass, MN_Shadow).
  * Object names are the contract with the game: Body, Spin_<Name>, Pulse_<Name>,
    Hue_<Name>, Mk_<Name>. PascalCase and underscores only.
"""
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_DIR, "assets", "models")
PREVIEW_DIR = os.path.join(PROJECT_DIR, "art_source", "previews")
BLEND_PATH = os.path.join(HERE, "merge_a_nuke_assets.blend")
TIERS_JSON = os.path.join(PROJECT_DIR, "data", "nuke_tiers.json")
LAYOUT_JSON = os.path.join(PROJECT_DIR, "data", "art_layout.json")

SCENE_NAME = "MergeANukeAssets"
COLOR_LAYER = "Col"
FRONT_AZ = -45.0

# Material slots. The game replaces all of them by name; the Blender versions only have to
# make the previews look like the game.
MAT_PAINT = "MN_Paint"    # lit, colour from vertices, roughness 0.45
MAT_METAL = "MN_Metal"    # the same, glossier; not truly metallic (see the art audit)
MAT_GLOW = "MN_Glow"      # unshaded bright colour, blooms when glow is on
MAT_GLASS = "MN_Glass"    # transparent, at most one part on a few tiers
MAT_SHADOW = "MN_Shadow"  # unshaded, alpha from vertex alpha; the blob shadow only
MATERIAL_NAMES = (MAT_PAINT, MAT_METAL, MAT_GLOW, MAT_GLASS, MAT_SHADOW)

# How a face's painted colour is finished in Part.finish().
BAKE_LIT = 0   # gradient from bottom to top and a soft baked highlight (lit materials)
BAKE_RAW = 1   # colour exactly as given (glow parts, emblems)
BAKE_FAKE = 2  # unshaded but with painted-in light and shade (effect meshes)

# Shared palette (sRGB hex), from section 3.5 of the art audit.
PALETTE = {
    "gunmetal": "#2B2F3A", "graphite": "#151A30", "steel": "#8A93A8", "white": "#F2F6FF",
    "olive": "#5A6B3A", "nose_red": "#E5392B", "hazard": "#FFC83D", "orange": "#FF6A3D",
    "lime": "#B6F23C", "cyan": "#4FE0FF", "purple": "#C77DFF", "concrete": "#7B8088",
    "tarmac": "#3A3F47", "sand": "#D6BF96", "gold": "#F2B632", "black": "#0B0E18",
}

# The baked highlight sits where the game's sun (LowPoly.create_sun, rotation -52/-38)
# reflects towards the fixed camera: the half vector between the two, in Blender axes.
_SUN_FROM = Vector((-0.379, -0.485, 0.788)).normalized()
_CAM_FROM = Vector((0.579, -0.579, 0.574)).normalized()
SHEEN_DIR = (_SUN_FROM + _CAM_FROM).normalized()
SUN_FROM = _SUN_FROM
CAM_FROM = _CAM_FROM


# --------------------------------------------------------------------------- data and colour

def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def tier_data(tier):
    """One entry of data/nuke_tiers.json (the single source for names and colours)."""
    for entry in load_json(TIERS_JSON):
        if int(entry["tier"]) == tier:
            return entry
    raise KeyError("tier %d is not in nuke_tiers.json" % tier)


def rgb(value):
    """'#RRGGBB', a palette name or an (r, g, b) tuple -> sRGB floats."""
    if isinstance(value, str):
        text = PALETTE.get(value, value).lstrip("#")
        return tuple(int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(float(c) for c in value[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def lighten(c, t):
    return mix(c, (1.0, 1.0, 1.0), t)


def darken(c, t):
    return mix(c, (0.0, 0.0, 0.0), t)


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _store(c):
    """sRGB channel -> the linear value kept in the Blender mesh (Blender wants linear)."""
    return to_linear(min(1.0, max(0.0, c)))


def az_vec(az_deg, radius=1.0, z=0.0):
    a = math.radians(az_deg)
    return Vector((math.cos(a) * radius, math.sin(a) * radius, z))


def front(offset_deg=0.0):
    """Azimuth measured from the side that faces the game camera."""
    return FRONT_AZ + offset_deg


def rot_z(az_deg):
    return Matrix.Rotation(math.radians(az_deg), 4, "Z")


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def rot_y(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def move(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation(Vector((x, y, z)))


# --------------------------------------------------------------------------- profiles

def ogive(radius, z_base, z_tip, rows=5, power=0.8):
    """Curved nose above (radius, z_base): r = R * (1 - s^2)^power, ending in a point.
    power 0.5 is a dome, 1.0 a pointed parabola. Returns the points above the base ring,
    bottom -> top; the last one is the tip on the axis."""
    out = []
    for i in range(1, rows):
        s = i / rows
        out.append((radius * (1.0 - s * s) ** power, z_base + (z_tip - z_base) * s))
    out.append((0.0, z_tip))
    return out


class Surface:
    """A turned profile, remembered so emblems and plates can lie on it."""

    def __init__(self, pts, segs, phase_deg, xf):
        self.pts = [(float(r), float(z)) for r, z in pts]
        self.segs = segs
        self.phase = math.radians(phase_deg)
        self.xf = xf

    def radius(self, z, az_deg=None):
        """Radius of the hull at height z. With an azimuth it follows the flat facets."""
        best = 0.0
        for (r0, z0), (r1, z1) in zip(self.pts, self.pts[1:]):
            lo, hi = min(z0, z1), max(z0, z1)
            if lo - 1e-9 <= z <= hi + 1e-9:
                t = 0.0 if hi - lo < 1e-9 else (z - z0) / (z1 - z0)
                best = max(best, r0 + (r1 - r0) * t)
        if az_deg is None or best <= 0.0:
            return best
        step = math.tau / self.segs
        d = ((math.radians(az_deg) - self.phase) % step) - step * 0.5
        return best * math.cos(step * 0.5) / math.cos(d)


# --------------------------------------------------------------------------- mesh builder

class Part:
    """Collects painted geometry for one object (Body, or one moving part)."""

    def __init__(self, name, gradient=0.14, sheen=0.26):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new(COLOR_LAYER)
        self.bake = self.bm.faces.layers.int.new("mn_bake")
        self.mats = []
        self.gradient = gradient
        self.sheen = sheen

    # -- low level
    def _mat_index(self, mat):
        if mat not in MATERIAL_NAMES:
            raise ValueError("unknown material %r" % mat)
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, verts, color, mat=MAT_PAINT, bake=None, smooth=True, colors=None, alpha=1.0):
        """One face from BMVerts. colors gives one colour per corner instead of one for all."""
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None  # the same face twice (degenerate input); skip it
        f.material_index = self._mat_index(mat)
        f.smooth = smooth
        if bake is None:
            bake = BAKE_RAW if mat in (MAT_GLOW, MAT_SHADOW) else BAKE_LIT
        f[self.bake] = bake
        for i, loop in enumerate(f.loops):
            c = rgb(colors[i] if colors is not None else color)
            a = alpha[i] if isinstance(alpha, (list, tuple)) else alpha
            loop[self.col] = (c[0], c[1], c[2], a)
        return f

    def vert(self, co, xf=None):
        v = Vector(co)
        return self.bm.verts.new(xf @ v if xf is not None else v)

    # -- turned shapes
    def lathe(self, pts, rows, segs=12, mat=MAT_PAINT, xf=None, phase=None, sharp=(),
              bake=None, wobble=None, alphas=None):
        """Turns a profile of (r, z) points around the Z axis.

        The surface faces the right-hand side of the direction of travel, so write the
        profile bottom -> outside -> top. rows is one colour for everything, or one entry
        per row between two points; an entry may be a (lower, upper) pair for a gradient,
        or (colour, material). sharp lists point indices whose ring becomes a hard edge.
        wobble(seg_index, point_index) scales the radius (lumpy effect meshes).
        alphas gives one opacity per point (the blob shadow fades to its rim with it).
        By default a facet centre (not an edge) faces the camera.
        """
        if phase is None:
            phase = FRONT_AZ + 180.0 / segs
        n = len(pts)
        if not isinstance(rows, list):
            rows = [rows] * (n - 1)
        if len(rows) != n - 1:
            raise ValueError("lathe %s: %d points need %d row colours, got %d"
                             % (self.name, n, n - 1, len(rows)))
        closed = n > 2 and abs(pts[0][0] - pts[-1][0]) < 1e-9 and abs(pts[0][1] - pts[-1][1]) < 1e-9
        rings = []
        for pi, (r, z) in enumerate(pts):
            if closed and pi == n - 1:
                rings.append(rings[0])  # weld the seam of a closed profile (torus)
                continue
            if r < 1e-6:
                rings.append([self.vert((0.0, 0.0, z), xf)])
                continue
            ring = []
            for s in range(segs):
                a = math.radians(phase) + math.tau * s / segs
                rr = r * (wobble(s, pi) if wobble is not None else 1.0)
                ring.append(self.vert((math.cos(a) * rr, math.sin(a) * rr, z), xf))
            rings.append(ring)
        for i in range(n - 1):
            lower, upper = rings[i], rings[i + 1]
            if len(lower) == 1 and len(upper) == 1:
                continue
            entry = rows[i]
            row_mat = mat
            c_lo = c_hi = entry
            if isinstance(entry, tuple) and len(entry) == 2:
                if isinstance(entry[1], str) and entry[1] in MATERIAL_NAMES:
                    c_lo = c_hi = entry[0]
                    row_mat = entry[1]
                else:
                    c_lo, c_hi = entry
            a_lo = alphas[i] if alphas is not None else 1.0
            a_hi = alphas[i + 1] if alphas is not None else 1.0
            for s in range(segs):
                s2 = (s + 1) % segs
                if len(lower) == 1:
                    self.face((lower[0], upper[s2], upper[s]), None, row_mat, bake,
                              colors=(c_lo, c_hi, c_hi), alpha=(a_lo, a_hi, a_hi))
                elif len(upper) == 1:
                    self.face((lower[s], lower[s2], upper[0]), None, row_mat, bake,
                              colors=(c_lo, c_lo, c_hi), alpha=(a_lo, a_lo, a_hi))
                else:
                    self.face((lower[s], lower[s2], upper[s2], upper[s]), None, row_mat, bake,
                              colors=(c_lo, c_lo, c_hi, c_hi), alpha=(a_lo, a_lo, a_hi, a_hi))
        for index in sharp:
            ring = rings[index]
            if len(ring) > 1:
                for s in range(segs):
                    edge = self.bm.edges.get((ring[s], ring[(s + 1) % segs]))
                    if edge is not None:
                        edge.smooth = False
        return Surface(pts, segs, phase, xf)

    def ball(self, radius, loc, color, segs=8, rings=4, mat=MAT_PAINT, scale=(1, 1, 1), bake=None,
             xf=None, wobble=None, rows=None):
        """Sphere: segs sides, rings bands from pole to pole. rows replaces the single
        colour with one entry per band, bottom to top."""
        pts = []
        for i in range(rings + 1):
            a = -math.pi / 2 + math.pi * i / rings
            pts.append((0.0 if i in (0, rings) else radius * math.cos(a), radius * math.sin(a)))
        place = move(*loc) @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
        if xf is not None:
            place = xf @ place
        self.lathe(pts, rows if rows is not None else color, segs=segs, mat=mat, xf=place,
                   bake=bake, wobble=wobble)

    def icoball(self, radius, loc, color_at, subdivisions=2, mat=MAT_PAINT, scale=(1, 1, 1),
                lump=None, bake=None, xf=None):
        """Evenly faceted ball (20 triangles at subdivisions 1, 80 at 2, 320 at 3), rounder
        than ball() for the same triangle count. color_at(direction) gets a unit vector from
        the centre and returns the colour of that vertex, so gradients are smooth.
        lump(direction) scales the radius for soft bumps."""
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=1.0)
        place = move(*loc) @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
        if xf is not None:
            place = xf @ place
        tmp.verts.index_update()
        made, tint = {}, {}
        for v in tmp.verts:
            d = v.co.normalized()
            k = radius * (lump(d) if lump is not None else 1.0)
            made[v.index] = self.vert(d * k, place)
            tint[v.index] = color_at(d)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        for f in tmp.faces:
            self.face([made[v.index] for v in f.verts], None, mat, bake,
                      colors=[tint[v.index] for v in f.verts])
        tmp.free()

    def torus(self, ring_radius, tube_radius, color, segs=16, tube=4, mat=MAT_GLOW, xf=None,
              bake=None, flat=1.0):
        """Ring around the Z axis. flat < 1 squashes the tube into a band."""
        pts = []
        for i in range(tube + 1):
            a = -math.pi / 2 + math.tau * i / tube
            pts.append((ring_radius + tube_radius * math.cos(a), tube_radius * flat * math.sin(a)))
        pts[-1] = pts[0]  # exactly closed, so lathe() welds the seam
        self.lathe(pts, color, segs=segs, mat=mat, xf=xf, bake=bake)

    # -- flat and boxy shapes
    def fin(self, outline, thick, color, az_deg, mat=MAT_PAINT, edge=0.4, inset=0.035,
            root=(0, -1), root_dark=0.7, colors=None, xf=None, bake=None):
        """Chamfered slab fin. outline is a list of (r, z) points in the plane through the
        axis; the points named in root lie inside the hull and are painted darker. The fin
        is thick at its faces and thinner along its outline, which gives the chamfer."""
        n = len(outline)
        root_ids = {i % n for i in root}
        area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1]
                   for i in range(n))
        if area < 0:  # the faces below expect a counter-clockwise outline (r right, z up)
            outline = outline[::-1]
            root_ids = {n - 1 - i for i in root_ids}
            colors = colors[::-1] if colors is not None else None
        cx = sum(p[0] for p in outline) / n
        cz = sum(p[1] for p in outline) / n
        place = rot_z(az_deg)
        if xf is not None:
            place = xf @ place
        half = thick * 0.5

        def tint(i):
            c = rgb(colors[i] if colors is not None else color)
            return darken(c, 1.0 - root_dark) if i in root_ids else c

        rim = {+1: [], -1: []}
        top = {+1: [], -1: []}
        for side in (+1, -1):
            for i, (r, z) in enumerate(outline):
                if i in root_ids:
                    ir, iz = r, z
                else:
                    d = Vector((cx - r, cz - z))
                    d = d.normalized() * min(inset, d.length * 0.5) if d.length > 1e-6 else d
                    ir, iz = r + d.x, z + d.y
                rim[side].append(self.vert((r, side * half * edge, z), place))
                top[side].append(self.vert((ir, side * half, iz), place))
        tints = [tint(i) for i in range(n)]
        for side in (+1, -1):
            order = list(range(n)) if side < 0 else list(range(n - 1, -1, -1))
            self.face([top[side][i] for i in order], None, mat, bake, smooth=False,
                      colors=[tints[i] for i in order])
            for i in range(n):
                j = (i + 1) % n
                if i in root_ids and j in root_ids:
                    continue
                quad = (rim[side][i], rim[side][j], top[side][j], top[side][i])
                cols = (tints[i], tints[j], tints[j], tints[i])
                if side > 0:
                    quad, cols = quad[::-1], cols[::-1]
                self.face(quad, None, mat, bake, smooth=False, colors=cols)
        for i in range(n):
            j = (i + 1) % n
            if i in root_ids and j in root_ids:
                continue
            self.face((rim[+1][i], rim[+1][j], rim[-1][j], rim[-1][i]), None, mat, bake,
                      smooth=False, colors=(tints[i], tints[j], tints[j], tints[i]))

    def box(self, size, loc, color, bevel=0.03, mat=MAT_PAINT, xf=None, taper=(1.0, 1.0),
            bake=None, smooth=False, top_color=None):
        """Box centred on loc. taper scales the top face. bevel chamfers every edge."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co.x *= size[0]
            v.co.y *= size[1]
            v.co.z *= size[2]
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
        if bevel > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bevel, min(size) * 0.45),
                            segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        place = move(*loc)
        if xf is not None:
            place = xf @ place
        z_top = size[2] * 0.5 - 1e-4
        self._absorb(tmp, color, mat, place, smooth, bake, top_color, z_top)

    def prism(self, poly, z0, z1, color, mat=MAT_PAINT, xf=None, bake=None, top_color=None,
              smooth=False, top_scale=1.0, bottom=True):
        """Extrudes a flat polygon of (x, y) points (counter-clockwise seen from above)
        from z0 to z1. top_scale shrinks the top towards the polygon's centre."""
        n = len(poly)
        if sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1]
               for i in range(n)) < 0:
            poly = poly[::-1]
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        lo = [self.vert((x, y, z0), xf) for x, y in poly]
        hi = [self.vert((cx + (x - cx) * top_scale, cy + (y - cy) * top_scale, z1), xf)
              for x, y in poly]
        n = len(poly)
        self.face(hi, top_color if top_color is not None else color, mat, bake, smooth=smooth)
        if bottom:
            self.face(lo[::-1], color, mat, bake, smooth=smooth)
        for i in range(n):
            j = (i + 1) % n
            self.face((lo[i], lo[j], hi[j], hi[i]), color, mat, bake, smooth=smooth)

    def slab(self, outline, half, color, mat=MAT_PAINT, xf=None, bake=None, top_color=None):
        """Upright plate: a polygon of (x, z) points extruded from y = -half to y = +half."""
        place = rot_x(90.0) if xf is None else xf @ rot_x(90.0)
        self.prism(outline, -half, half, color, mat, place, bake, top_color)

    def solid(self, points, faces, color_at, mat=MAT_PAINT, xf=None, bake=None):
        """Closed faceted solid from points and faces (lists of point indices, any winding;
        the outside is worked out). color_at(centre, normal) returns the colour of a face."""
        tmp = bmesh.new()
        verts = [tmp.verts.new(p) for p in points]
        for face in faces:
            tmp.faces.new([verts[i] for i in face])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        tmp.normal_update()
        tmp.verts.index_update()
        made = {v.index: self.vert(v.co, xf) for v in tmp.verts}
        for f in tmp.faces:
            self.face([made[v.index] for v in f.verts], color_at(f.calc_center_median(), f.normal),
                      mat, bake, smooth=False)
        tmp.free()

    def poly(self, points, color, mat=MAT_PAINT, xf=None, bake=None, smooth=False, alpha=1.0):
        """One flat face from 3D points (counter-clockwise seen from its front)."""
        return self.face([self.vert(p, xf) for p in points], color, mat, bake, smooth=smooth,
                         alpha=alpha)

    def _absorb(self, tmp, color, mat, xf, smooth, bake, top_color=None, z_top=None):
        """Copies a temporary bmesh into this part."""
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        tmp.verts.index_update()
        made = {v.index: self.vert(v.co, xf) for v in tmp.verts}
        for f in tmp.faces:
            c = color
            if top_color is not None and all(v.co.z >= z_top for v in f.verts):
                c = top_color
            self.face([made[v.index] for v in f.verts], c, mat, bake, smooth=smooth)
        tmp.free()

    # -- things that lie on a hull
    def decal(self, surf, az_deg, z0, polys, color, mat=MAT_GLOW, offset=0.018, bake=BAKE_RAW):
        """Wraps flat polygons onto a turned hull. Each polygon is a list of (u, v) points:
        u to the right and v up as the camera sees them, in units, centred on (az, z0)."""
        r_ref = max(surf.radius(z0), 1e-4)
        for poly in polys:
            verts = []
            for u, v in poly:
                az = az_deg + math.degrees(u / r_ref)
                z = z0 + v
                r = surf.radius(z, az) + offset
                p = az_vec(az, r, z)
                verts.append(self.vert(p, surf.xf))
            self.face(verts, color, mat, bake, smooth=True)

    def trefoil(self, surf, az_deg, z0, radius, color, mat=MAT_GLOW, offset=0.018, steps=4):
        """Radiation emblem: centre disc and three blades (one points down, as on the icon)."""
        polys = []
        r_in, r_mid = radius * 0.30, radius * 0.66
        for centre in (30.0, 150.0, 270.0):
            for band in ((r_in, r_mid), (r_mid, radius)):
                for i in range(steps):
                    a0 = math.radians(centre - 30.0 + 60.0 * i / steps)
                    a1 = math.radians(centre - 30.0 + 60.0 * (i + 1) / steps)
                    polys.append([(band[0] * math.cos(a0), band[0] * math.sin(a0)),
                                  (band[1] * math.cos(a0), band[1] * math.sin(a0)),
                                  (band[1] * math.cos(a1), band[1] * math.sin(a1)),
                                  (band[0] * math.cos(a1), band[0] * math.sin(a1))])
        hub = radius * 0.19
        polys.append([(hub * math.cos(math.tau * i / 8), hub * math.sin(math.tau * i / 8))
                      for i in range(8)])
        self.decal(surf, az_deg, z0, polys, color, mat, offset)

    def plate(self, surf, az_deg, z0, width, height, color, mat=MAT_GLOW, offset=0.018,
              cols=2):
        """Rectangular plate on a hull (windows, lights, markings)."""
        polys = []
        for i in range(cols):
            u0 = -width / 2 + width * i / cols
            u1 = -width / 2 + width * (i + 1) / cols
            polys.append([(u0, -height / 2), (u1, -height / 2), (u1, height / 2), (u0, height / 2)])
        self.decal(surf, az_deg, z0, polys, color, mat, offset,
                   BAKE_RAW if mat == MAT_GLOW else BAKE_LIT)

    # -- finishing
    def scale_all(self, factor):
        bmesh.ops.scale(self.bm, vec=Vector((factor, factor, factor)), verts=self.bm.verts)

    def finish(self, collection, mesh_name, origin=(0.0, 0.0, 0.0), z_range=None):
        """Bakes the shading into the colours and creates the Blender object."""
        bm = self.bm
        if len(bm.faces) == 0:
            raise ValueError("part %s has no faces" % self.name)
        bm.normal_update()
        zs = [v.co.z for v in bm.verts]
        z_lo, z_hi = z_range if z_range is not None else (min(zs), max(zs))
        span = max(z_hi - z_lo, 1e-6)
        for f in bm.faces:
            mode = f[self.bake]
            for loop in f.loops:
                r, g, b, a = loop[self.col]
                if mode != BAKE_RAW:
                    normal = loop.vert.normal if f.smooth else f.normal
                    t = min(1.0, max(0.0, (loop.vert.co.z - z_lo) / span))
                    if mode == BAKE_LIT:
                        k = (1.0 - self.gradient) + self.gradient * t
                        k *= 0.95 + 0.05 * normal.z
                        r, g, b = r * k, g * k, b * k
                        s = max(0.0, normal.dot(SHEEN_DIR)) ** 14 * self.sheen
                        r, g, b = r + (1 - r) * s, g + (1 - g) * s, b + (1 - b) * s
                    else:  # BAKE_FAKE: the mesh is unshaded in the game, so paint the light in
                        k = 0.62 + 0.38 * max(0.0, normal.dot(SUN_FROM) * 0.6 + 0.4)
                        k *= 0.9 + 0.1 * normal.z
                        r, g, b = r * k, g * k, b * k
                loop[self.col] = (_store(r), _store(g), _store(b), a)
        if tuple(origin) != (0.0, 0.0, 0.0):
            bmesh.ops.translate(bm, vec=-Vector(origin), verts=bm.verts)
        mesh = bpy.data.meshes.new(mesh_name)
        bm.to_mesh(mesh)
        bm.free()
        for name in self.mats:
            mesh.materials.append(material(name))
        attr = mesh.color_attributes.get(COLOR_LAYER)
        mesh.color_attributes.active_color = attr
        mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(attr)
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        obj.location = origin
        if obj.name != self.name:
            raise RuntimeError("Blender renamed %r to %r: a stale object is in the way"
                               % (self.name, obj.name))
        return obj


# --------------------------------------------------------------------------- materials

def material(name):
    """The shared preview material for one slot name. Colours come from the vertices.

    The game replaces these by name, but they are written so that the file also looks
    right on its own: lit slots export as plain PBR, MN_Glow exports as an unlit material
    (KHR_materials_unlit), everything single-sided.
    """
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.use_backface_culling = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    attr = tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = COLOR_LAYER
    if name == MAT_GLOW:
        # Emission seen only by camera rays: the glTF exporter recognises this pattern and
        # writes an unlit material; in a Blender render it is plain emission.
        emission = tree.nodes.new("ShaderNodeEmission")
        emission.inputs["Strength"].default_value = 1.0
        tree.links.new(attr.outputs["Color"], emission.inputs["Color"])
        path = tree.nodes.new("ShaderNodeLightPath")
        clear = tree.nodes.new("ShaderNodeBsdfTransparent")
        shader = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(path.outputs["Is Camera Ray"], shader.inputs[0])
        tree.links.new(clear.outputs[0], shader.inputs[1])
        tree.links.new(emission.outputs[0], shader.inputs[2])
    else:
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        tree.links.new(attr.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Metallic"].default_value = 0.0
        shader.inputs["Roughness"].default_value = {MAT_PAINT: 0.45, MAT_METAL: 0.3,
                                                    MAT_GLASS: 0.1, MAT_SHADOW: 1.0}[name]
        if name == MAT_GLASS:
            shader.inputs["Alpha"].default_value = 0.4
        if name == MAT_SHADOW:
            shader.inputs["Specular IOR Level"].default_value = 0.0
            tree.links.new(attr.outputs["Alpha"], shader.inputs["Alpha"])
        if name in (MAT_GLASS, MAT_SHADOW):
            try:
                mat.surface_render_method = "BLENDED"
            except Exception:
                pass
    tree.links.new(shader.outputs[0], out.inputs["Surface"])
    return mat


# --------------------------------------------------------------------------- models

class Model:
    """One exported file: a Body, optional moving parts, and empty markers.

    path is relative to assets/models without the extension, e.g. "bombs/bomb_004".
    Everything is built at the world origin with the names the game expects; after the
    export build_assets.py renames the objects (prefix) and moves them to their place in
    the .blend, so the next model can use the same names again.
    """

    def __init__(self, path, kind, scene):
        self.path = path
        self.kind = kind  # see KINDS in build_assets.py and the folders in data/art_layout.json
        self.key = os.path.basename(path)
        self.collection = bpy.data.collections.new("MN_" + self.key)
        scene.collection.children.link(self.collection)
        self.objects = []
        self.local = {}   # object -> its place inside the model (before the .blend layout)
        self.moving = []
        self.markers = {}
        self.meta = {}

    def add(self, part, origin=(0.0, 0.0, 0.0), z_range=None):
        obj = part.finish(self.collection, "%s_%s" % (self.key, part.name), origin, z_range)
        self.objects.append(obj)
        self.local[obj] = Vector(origin)
        return obj

    def add_moving(self, part, origin, axis=(0.0, 0.0, 1.0), speed=1.0, z_range=None):
        """A Spin_/Pulse_/Hue_ part. axis is given in Blender axes and stored for the game
        in Godot axes (x, z, -y). speed is radians per second for Spin_ parts."""
        prefix = part.name.split("_")[0]
        if prefix not in ("Spin", "Pulse", "Hue", "Vortex"):
            raise ValueError("moving part %r needs a Spin_/Pulse_/Hue_/Vortex_ name" % part.name)
        obj = self.add(part, origin, z_range)
        entry = {"node": part.name, "kind": prefix.lower()}
        if prefix == "Spin":
            a = Vector(axis).normalized()
            entry["axis"] = [round(a.x, 4) + 0.0, round(a.z, 4) + 0.0, round(-a.y, 4) + 0.0]
            entry["speed"] = speed
        self.moving.append(entry)
        return obj

    def marker(self, name, loc):
        """Empty marker (Mk_Label, Mk_Nozzle, Mk_Fx, ...). Becomes a plain Node3D."""
        if not name.startswith("Mk_"):
            raise ValueError("marker %r must start with Mk_" % name)
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_type = "PLAIN_AXES"
        obj.empty_display_size = 0.12
        obj.location = loc
        self.collection.objects.link(obj)
        if obj.name != name:
            raise RuntimeError("Blender renamed marker %r to %r" % (name, obj.name))
        self.objects.append(obj)
        self.local[obj] = Vector(loc)
        self.markers[name] = tuple(loc)
        return obj

    def expected_nodes(self):
        return [obj.name for obj in self.objects]

    def rename_for_blend(self):
        """Frees the contract names (Body, Mk_Label, ...) for the next model."""
        for obj in self.objects:
            obj.name = "%s__%s" % (self.key, obj.name)

    def place(self, offset):
        """Moves the whole model to its spot in the .blend."""
        for obj in self.objects:
            obj.location = self.local[obj] + Vector(offset)

    def instance(self, matrix, collection, tag):
        """Linked copies of the mesh objects, placed by a 4x4 matrix (preview scenes)."""
        out = []
        for obj in self.objects:
            if obj.type != "MESH":
                continue
            dup = obj.copy()
            dup.name = "%s_%s" % (tag, obj.name)
            collection.objects.link(dup)
            dup.matrix_world = matrix @ Matrix.Translation(self.local[obj])
            out.append(dup)
        return out


# --------------------------------------------------------------------------- scene and export

def window():
    """The Blender window, or None when running with --background."""
    if bpy.context.window is not None:
        return bpy.context.window
    windows = bpy.context.window_manager.windows
    return windows[0] if len(windows) > 0 else None


def override(scene, layer):
    win = window()
    if win is not None:
        return bpy.context.temp_override(window=win, scene=scene, view_layer=layer)
    return bpy.context.temp_override(scene=scene, view_layer=layer)


def fresh_scene():
    """A clean scene of our own. A background run starts from the factory file, whose
    Cube, Camera and Light must never reach an export."""
    scene = bpy.data.scenes.get(SCENE_NAME) or bpy.data.scenes.new(SCENE_NAME)
    win = window()
    if win is not None:
        win.scene = scene
    for other in list(bpy.data.scenes):
        if other != scene:
            bpy.data.scenes.remove(other)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights, bpy.data.materials,
                  bpy.data.collections, bpy.data.curves):
        for item in list(block):
            if item.users == 0 or block is bpy.data.collections:
                block.remove(item)
    return scene


def _encode_for_godot(mesh):
    """Rewrites the colour attribute from linear to sRGB values and returns the original.

    glTF says COLOR_0 is linear, and Godot's Mobile renderer reads it that way. But the
    OpenGL (Compatibility) renderer, which phones without Vulkan fall back to, always
    treats vertex colours as sRGB, whatever the material says (measured in 4.7.2: a linear
    #808080 came out as #363636). So the files carry sRGB values and the game's materials
    set vertex_color_is_srgb = true: both renderers then show the same, correct colour.
    Godot also keeps vertex colours in 8 bits and cuts the fraction off, so half a step is
    added to make the stored value the nearest one.
    """
    attr = mesh.color_attributes[COLOR_LAYER]
    original = np.empty(len(attr.data) * 4, dtype=np.float32)
    attr.data.foreach_get("color", original)
    rgba = original.copy().reshape(-1, 4)
    lin = np.clip(rgba[:, :3], 0.0, 1.0)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    rgba[:, :3] = np.clip(srgb + 0.5 / 255.0, 0.0, 1.0)
    attr.data.foreach_set("color", rgba.ravel())
    return original


def export_glb(scene, model, path):
    """Writes one model. Only its own objects are selected, so nothing else can leak in.

    Godot names the scene root after the glTF scene and its mesh resources
    "<scene>_<mesh>", so for the time of the export the Blender scene carries the model's
    name and each mesh the name of its object: bomb_004.glb arrives as a root "bomb_004"
    with a mesh "bomb_004_Body". The vertex colours are sRGB-encoded for the same span of
    time (see _encode_for_godot).
    """
    layer = scene.view_layers[0]
    layer.update()
    for obj in scene.objects:
        if obj.name in layer.objects:
            obj.select_set(False, view_layer=layer)
    for obj in model.objects:
        obj.select_set(True, view_layer=layer)
    layer.objects.active = model.objects[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene_name = scene.name
    scene.name = model.key
    mesh_names, colours = {}, {}
    for obj in model.objects:
        if obj.type == "MESH":
            mesh_names[obj] = obj.data.name
            obj.data.name = obj.name
            if obj.data.name != obj.name:
                raise RuntimeError("mesh name %r is taken" % obj.name)
            colours[obj] = _encode_for_godot(obj.data)
    try:
        with override(scene, layer):
            # EXEC_DEFAULT: never open a file dialog, just write the file.
            # export_vertex_color="ACTIVE" is what carries the painted colours; the default
            # ("MATERIAL") would drop them. Do not pass export_loglevel (it crashes in 5.3).
            bpy.ops.export_scene.gltf(
                "EXEC_DEFAULT",
                filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                export_yup=True, export_animations=False, export_cameras=False,
                export_lights=False, export_extras=False, export_texcoords=False,
                export_tangents=False, export_vertex_color="ACTIVE")
    finally:
        scene.name = scene_name
        for obj, name in mesh_names.items():
            obj.data.name = name
            obj.data.color_attributes[COLOR_LAYER].data.foreach_set("color", colours[obj])
            obj.data.update()
    for obj in model.objects:
        obj.select_set(False, view_layer=layer)
    return path


# --------------------------------------------------------------------------- rocket parts

def egg_profile(radius, z_bottom, z_wide, z_top, r_tail, rows_low=4, rows_up=6,
                p_low=0.8, p_up=0.68):
    """Fat teardrop hull (the nuke of the store icon): tail radius at z_bottom, widest at
    z_wide, a rounded point at z_top. Returns points bottom -> top; the last is the tip."""
    pts = []
    for i in range(rows_low + 1):
        s = 1.0 - i / rows_low
        r = r_tail + (radius - r_tail) * (1.0 - s * s) ** p_low
        pts.append((r, z_wide - (z_wide - z_bottom) * s))
    for i in range(1, rows_up + 1):
        s = math.sin(math.pi * 0.5 * i / rows_up)
        r = 0.0 if i == rows_up else radius * (1.0 - s * s) ** p_up
        pts.append((r, z_wide + (z_top - z_wide) * s))
    return pts


def rows_by_height(pts, color_at):
    """Row colours for lathe(): color_at(z) is asked at both ends of every row, so a
    function that changes smoothly gives gradients and one with steps gives hard bands
    (put a profile point exactly on each step)."""
    rows = []
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        mid = (z0 + z1) * 0.5
        eps = (z1 - z0) * 0.02
        lower = color_at(z0 + eps) if abs(z1 - z0) > 1e-6 else color_at(mid)
        upper = color_at(z1 - eps) if abs(z1 - z0) > 1e-6 else color_at(mid)
        rows.append((lower, upper))
    return rows


def nozzle(part, z_top, z_exit, r_throat, r_exit, color, glow=None, segs=12, wall=0.035,
           lip=None):
    """Engine bell under a hull, open downwards. The inside is dark with a hot disc at the
    top (glow colour) that shows when the rocket flies nose first across the screen."""
    depth = z_top - z_exit
    z_in = z_exit + depth * 0.7
    r_in = max(r_throat - wall, 0.02)
    inside = darken(color, 0.55)
    hot = glow if glow is not None else inside
    hot_mat = MAT_GLOW if glow is not None else MAT_METAL
    pts = [(0.0, z_in), (r_in, z_in), (r_exit - wall, z_exit), (r_exit, z_exit),
           (r_exit, z_exit + depth * 0.18), (r_throat, z_top)]
    rows = [(hot, hot_mat), (inside, darken(inside, 0.3)), lip if lip is not None else color,
            lip if lip is not None else color, (darken(color, 0.12), color)]
    part.lathe(pts, rows, segs=segs, mat=MAT_METAL, sharp=(1, 2, 3, 4))


LABEL_GAP = 0.24
# A fin that points at the camera is seen edge-on and, drawn full size, hangs below the
# rocket like a pole. Fins towards and away from the camera are drawn this much shorter.
EDGE_ON_FIN = 0.45


def bomb_markers(model, height, nozzle_z, fx_z):
    """The three markers every bomb carries: Mk_Label above the nose, Mk_Nozzle where the
    exhaust leaves, Mk_Fx at the centre of the body."""
    model.marker("Mk_Label", (0.0, 0.0, round(height + LABEL_GAP, 4)))
    model.marker("Mk_Nozzle", (0.0, 0.0, round(nozzle_z, 4)))
    model.marker("Mk_Fx", (0.0, 0.0, round(fx_z, 4)))


def fin_outline(r_root, reach, z_top, z_root=0.16, foot=0.19, tip=0.13, sink=0.04):
    """The usual swept fin a rocket stands on, as five (r, z) points for Part.fin():
    root at the tail, foot on the ground from reach - foot to reach, an outer edge `tip`
    high, and a leading edge that sweeps back up to the hull at z_top. r_root is the hull
    radius; the two root points sink into the hull."""
    return [(r_root - sink - 0.02, z_root), (reach - foot, 0.0), (reach, 0.0), (reach, tip),
            (r_root - sink, z_top)]


def scale_outline(outline, reach, keep=(0, -1)):
    """Pulls a fin outline towards the hull (the root points stay)."""
    n = len(outline)
    fixed = {i % n for i in keep}
    r_root = min(outline[i][0] for i in fixed)
    return [(r, z) if i in fixed else (r_root + (r - r_root) * reach, z)
            for i, (r, z) in enumerate(outline)]


def fin_tints(base, tip=None):
    """Five corner colours for a fin_outline(): darker at the foot, lighter (or the tip
    colour) at the outer corner."""
    tip = lighten(base, 0.2) if tip is None else tip
    return [rgb(base), darken(base, 0.1), mix(base, tip, 0.6), rgb(tip), rgb(base)]


def four_fins(part, outline, thick, color, colors=None, edge_on=EDGE_ON_FIN, skip=()):
    """Two fins in full profile to the camera and two short strakes front and back.
    skip lists the offsets (90, -90, 0, 180) to leave out, for example where boosters sit."""
    for offset in (90.0, -90.0, 0.0, 180.0):
        if offset in skip:
            continue
        shape = outline if abs(offset) == 90.0 else scale_outline(outline, edge_on)
        part.fin(shape, thick, color, front(offset), colors=colors)


def three_fins(part, outline, thick, color, colors=None):
    """Three full fins: two in profile, the third at the back. Nothing points at the camera."""
    for offset in (90.0, -90.0, 180.0):
        part.fin(outline, thick, color, front(offset), colors=colors)


def booster(part, az, core_radius, hull, trim, nose, glow, reach, tall=False, radius=0.115):
    """Strap-on booster leaning on a stage of radius core_radius at azimuth az, with its
    own nose, engine bell and one outer fin that reaches out to `reach`."""
    r = radius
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


def orbit_ring(part, ring_radius, z, color, beads=2, bead_color=None, bead_radius=0.065,
               tube=0.034, tilt_deg=0.0, ring=True):
    """Glowing ring around the Z axis with beads on it, for a Spin_ part: without beads a
    turning ring does not look as if it moved. ring=False leaves only the beads (orbiting
    lights). tilt_deg tips the ring about the axis that points at the camera, so it
    wobbles as it turns. Build it into its own Part and add it with Model.add_moving()
    at origin (0, 0, z)."""
    place = move(0.0, 0.0, z) @ rot_z(front()) @ rot_x(tilt_deg)
    if ring:
        part.torus(ring_radius, tube, color, segs=16, tube=4, xf=place)
    bead_color = lighten(color, 0.4) if bead_color is None else bead_color
    for k in range(beads):
        part.ball(bead_radius, (ring_radius, 0.0, 0.0), bead_color, segs=8, rings=4, mat=MAT_GLOW,
                  xf=place @ rot_z(360.0 * k / beads))


def porthole(part, hull_radius, z, frame_color, pane_color, frame_radius=0.105, pane_radius=0.07,
             az_deg=None, proud=0.03, segs=10):
    """Round window that stands out of the hull towards the camera: a chunky frame with a
    glowing pane. It is a solid disc, not a decal, so it also works where a decal would
    sink into the facets of a narrow hull. hull_radius is the radius of the hull at z."""
    az_deg = FRONT_AZ if az_deg is None else az_deg
    face = hull_radius * math.cos(math.pi / 12.0) + proud
    xf = move(0.0, 0.0, z) @ rot_z(az_deg) @ rot_y(90.0) @ move(0.0, 0.0, face)
    depth = proud + hull_radius * 0.35
    part.lathe([(frame_radius, -depth), (frame_radius, 0.0), (pane_radius, 0.0), (0.0, 0.0)],
               [(darken(frame_color, 0.15), frame_color), lighten(frame_color, 0.1),
                (pane_color, MAT_GLOW)], segs=segs, xf=xf, sharp=(1, 2))
