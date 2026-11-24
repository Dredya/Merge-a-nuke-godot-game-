"""Effect meshes: rocket exhaust, smoke puff, mushroom cloud, blob shadow.

All of them are one small Body. The game scales, fades and places them.
"""
from mn_core import BAKE_FAKE, BAKE_LIT, MAT_GLOW, MAT_PAINT, MAT_SHADOW, Model, Part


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
    model.meta.update(budget=48, length=0.72, radius=0.15)
    return model


def build_smoke(scene):
    """Smoke puff for particles: a slightly lumpy ball one unit across, light on top."""
    model = Model("fx/smoke", "fx", scene)
    part = Part("Body", gradient=0.0, sheen=0.0)
    lump = (1.0, 0.93, 1.05, 0.96, 1.03, 0.95)

    def wobble(seg, row):
        return lump[(seg + 2 * row) % 6]

    part.ball(0.5, (0.0, 0.0, 0.0), None, segs=6, rings=4, mat=MAT_PAINT, bake=BAKE_LIT,
              scale=(1.0, 1.0, 0.9), wobble=wobble,
              rows=["#A39A91", ("#C2B9AF", "#E2DBD1"), ("#E2DBD1", "#F6F1EA"), "#FDFAF5"])
    model.add(part)
    model.meta.update(budget=40, radius=0.5)
    return model


def build_mushroom(scene):
    """Mushroom cloud for the raid impact: dust skirt, white-hot stem, rolled fireball cap.
    Stands on z = 0, 3.14 high, 1.25 in radius. The cap is small and high on purpose: the
    camera looks down on it, and a wide low cap would hide the stem. Unshaded, with the
    light painted in."""
    model = Model("fx/mushroom", "fx", scene)
    part = Part("Body")
    pts = [(1.12, 0.00), (1.24, 0.10), (0.95, 0.27), (0.50, 0.37), (0.33, 0.70), (0.29, 1.30),
           (0.33, 1.82), (0.62, 2.00), (0.98, 1.95), (1.14, 2.15), (1.10, 2.50), (0.88, 2.84),
           (0.50, 3.05), (0.0, 3.14)]
    dust, dust_hi = "#B39C80", "#E0CBA6"
    rows = [(dust, dust_hi), (dust_hi, "#EBB273"), ("#EBB273", "#FF9A3A"),            # skirt
            ("#FF9A3A", "#FFD45A"), ("#FFD45A", "#FFF3B0"), ("#FFF3B0", "#FFE98A"),   # stem
            ("#FFC23A", "#F2622A"), ("#F2622A", "#D9482B"),                           # under the cap
            ("#D9482B", "#FF7A2A"), ("#FF7A2A", "#FF9A32"),                           # rim
            ("#FF9A32", "#FFB640"), ("#FFB640", "#FFD45A"), ("#FFD45A", "#FFE9A0")]   # crown

    def wobble(seg, row):
        if row <= 2:                                  # ragged dust skirt
            return 1.0 + 0.045 * (1.0 if seg % 2 == 0 else -1.0)
        if row >= 8:                                  # gentle lumps on the cap
            return 1.0 + 0.035 * (1.0 if (seg + row) % 3 == 0 else -0.5)
        return 1.0

    part.lathe(pts, rows, segs=12, mat=MAT_GLOW, bake=BAKE_FAKE, wobble=wobble)
    model.add(part)
    model.marker("Mk_Fx", (0.0, 0.0, 2.4))
    model.meta.update(budget=320, height=3.14, radius=1.25)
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
    model.meta.update(budget=36, radius=1.0)
    return model
