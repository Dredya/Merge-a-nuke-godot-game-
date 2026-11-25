"""Effect meshes: rocket exhaust, smoke puff, mushroom cloud, blob shadow.

All of them are one small Body with one material. The game scales, fades and places them.
"""
import math

from mn_core import BAKE_FAKE, BAKE_LIT, MAT_GLOW, MAT_PAINT, MAT_SHADOW, Model, Part, mix


def build_flame(scene):
    """Exhaust flame. The origin is where it leaves the nozzle; it points down the model's
    -Z axis (Godot -Y), 0.72 long, so it can be parented to a bomb's Mk_Nozzle as it is."""
    model = Model("fx/flame", "fx", scene)
    part = Part("Body")
    pts = [(0.0, -0.72), (0.085, -0.50), (0.15, -0.20), (0.115, 0.0), (0.0, 0.0)]
    rows = [("#FF3D1F", "#FF7A22"), ("#FF7A22", "#FFC83D"), ("#FFC83D", "#FFF3B0"),
            ("#FFF3B0", "#FFFFFF")]
    part.lathe(pts, rows, segs=8, mat=MAT_GLOW)
    model.add(part)
    model.meta.update(length=0.72, radius=0.15)
    return model


def build_smoke(scene):
    """Smoke puff for particles: a soft, slightly lumpy ball one unit across, light on top.
    80 triangles: with fewer a ball reads as a pebble (the first version had 36)."""
    model = Model("fx/smoke", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)

    def colour(d):
        return mix("#A9A097", "#FDFAF5", 0.5 + 0.5 * d.z)

    def lump(d):
        return 1.0 + 0.06 * math.sin(3.0 * d.x + 1.0) * math.cos(2.5 * d.y) + 0.04 * d.z

    part.icoball(0.5, (0.0, 0.0, 0.0), colour, subdivisions=2, mat=MAT_PAINT, bake=BAKE_LIT,
                 scale=(1.0, 1.0, 0.9), lump=lump)
    model.add(part)
    model.meta.update(radius=0.5)
    return model


def build_mushroom(scene):
    """Mushroom cloud for the raid impact: dust skirt, white-hot stem, rolled fireball cap.
    Stands on z = 0, 3.14 high, about 1.25 in radius. The cap is small and high on
    purpose: the camera looks down on it, and a wide low cap would hide the stem.
    Unshaded, with the light painted in. 16 sides and soft bumps instead of the first
    version's 12 sides with zig-zag bumps, which looked like a cut gem."""
    model = Model("fx/mushroom", "fx", scene)
    part = Part("Body")
    pts = [(1.14, 0.00), (1.26, 0.08), (1.22, 0.17), (0.98, 0.26), (0.62, 0.33), (0.42, 0.45),
           (0.34, 0.72), (0.30, 1.12), (0.30, 1.52), (0.35, 1.82), (0.52, 1.97), (0.80, 2.01),
           (1.00, 1.97), (1.13, 2.07), (1.17, 2.25), (1.13, 2.47), (1.00, 2.70), (0.78, 2.90),
           (0.48, 3.05), (0.20, 3.12), (0.0, 3.14)]
    dust, dust_hi = "#B39C80", "#E0CBA6"
    rows = [(dust, dust_hi), (dust_hi, "#E6C59A"), ("#E6C59A", "#EBB273"), ("#EBB273", "#F5A552"),
            ("#F5A552", "#FF9A3A"),                                                   # skirt
            ("#FF9A3A", "#FFD45A"), ("#FFD45A", "#FFF3B0"), ("#FFF3B0", "#FFF3B0"),
            ("#FFF3B0", "#FFE07A"),                                                   # stem
            ("#FFC23A", "#F2622A"), ("#F2622A", "#D9482B"), ("#D9482B", "#E2552A"),   # under the cap
            ("#E2552A", "#FF7A2A"), ("#FF7A2A", "#FF8E2E"),                           # rim
            ("#FF8E2E", "#FF9E34"), ("#FF9E34", "#FFAE3C"), ("#FFAE3C", "#FFBE48"),
            ("#FFBE48", "#FFCC58"), ("#FFCC58", "#FFD868"), ("#FFD868", "#FFE07A")]   # crown

    def wobble(seg, row):
        a = math.tau * seg / 16.0
        if row <= 3:                                  # soft waves in the dust skirt
            return 1.0 + 0.045 * math.sin(4.0 * a + 0.6 * row)
        if row >= 12:                                 # gentle bulges on the cap
            return 1.0 + 0.03 * math.sin(3.0 * a + 0.5 * row)
        return 1.0

    part.lathe(pts, rows, segs=16, mat=MAT_GLOW, bake=BAKE_FAKE, wobble=wobble)
    model.add(part)
    model.marker("Mk_Fx", (0.0, 0.0, 2.4))
    model.meta.update(height=3.14, radius=1.25)
    return model


def build_blob_shadow(scene):
    """Soft shadow disc: radius 1 (scale it to the manifest's shadow_radius), dark in the
    middle and fully transparent at the rim through vertex alpha. Needs MN_Shadow."""
    model = Model("fx/blob_shadow", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    ink = (0.01, 0.02, 0.05)
    part.lathe([(1.0, 0.0), (0.55, 0.0), (0.0, 0.0)], [ink, ink], segs=12, mat=MAT_SHADOW,
               alphas=[0.0, 0.40, 0.46])
    model.add(part)
    model.meta.update(radius=1.0)
    return model


# The table build_assets.py looks for: file name (without folder) -> builder.
def build_ring(scene):
    """Shockwave ring: radius 0.45, tube 0.05, lying flat. The game tints and fades it
    (its own material), so the mesh is white; only the shape comes from here."""
    model = Model("fx/ring", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    part.torus(0.45, 0.05, "#FFFFFF", segs=16, tube=3, mat=MAT_GLOW)
    model.add(part)
    model.meta.update(radius=0.45, tube=0.05)
    return model


def build_flash(scene):
    """Merge and impact flash: a ball of radius 0.38, white (the game tints it)."""
    model = Model("fx/flash", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    part.icoball(0.38, (0.0, 0.0, 0.0), lambda d: "#FFFFFF", subdivisions=2, mat=MAT_GLOW)
    model.add(part)
    model.meta.update(radius=0.38)
    return model


def build_spark(scene):
    """Particle spark: an octahedron of radius 1 (8 triangles), white (the game tints it)."""
    model = Model("fx/spark", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    pts = [(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0),
           (0.0, 0.0, -1.0)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    part.solid(pts, faces, lambda c, n: "#FFFFFF", mat=MAT_GLOW)
    model.add(part)
    model.meta.update(radius=1.0)
    return model


MODELS = {
    "ring": build_ring,
    "flash": build_flash,
    "spark": build_spark,
    "flame": build_flame,
    "smoke": build_smoke,
    "mushroom": build_mushroom,
    "blob_shadow": build_blob_shadow,
}
