"""Dev check only: a row of flat squares with known colours, exported through the same
code path as the game models. Usage:
blender --background --factory-startup --python make_swatch.py -- <art_source/blender dir> <output.glb>
"""
import sys
sys.dont_write_bytecode = True
args = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, args[0])
import mn_core as core
import mn_glb

COLOURS = ["#E5392B", "#FFC83D", "#151A30", "#F2F6FF", "#4FE0FF", "#808080"]
scene = core.fresh_scene()
model = core.Model("dev/swatch", "fx", scene)
part = core.Part("Body", gradient=0.0, sheen=0.0)
for row, mat in enumerate((core.MAT_GLOW, core.MAT_PAINT)):
    for i, colour in enumerate(COLOURS):
        x, y = i * 1.2, -row * 1.2          # Blender y = -Godot z
        part.poly([(x - 0.5, y - 0.5, 0.0), (x + 0.5, y - 0.5, 0.0), (x + 0.5, y + 0.5, 0.0),
                   (x - 0.5, y + 0.5, 0.0)], colour, mat=mat, bake=core.BAKE_RAW)
model.add(part)
core.export_glb(scene, model, args[1])
info = mn_glb.inspect(args[1])
print("SWATCH", info["triangles"], info["materials"], info["color_format"], mn_glb.check(info, ["Body"]))
