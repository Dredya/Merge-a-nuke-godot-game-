# Merge-a-Nuke art pipeline: the artists' guide

Every 3D object of the game is a Python builder that Blender runs in the background. The
build exports one `.glb` per model into `assets/models/`, checks it, and records its facts
in the manifest. Nobody models by hand and nobody opens the Blender window.

Read sections 1 to 3 before you write a line. The rest is reference.

## 1. The 60-second version

1. Make your own module in this folder, for example `bombs_era2.py`. Never edit a file
   that is not yours (section 2).
2. Write one builder function per model, or one function for a whole family. Copy the
   worked example in section 6 and read `bombs_era1.py`, which is the approved slice.
3. List your builders in a `MODELS` table at the end of the module.
4. Build only your module, from the project folder:

   ```
   "D:\SteamLibrary\steamapps\common\Blender\blender.exe" --background --factory-startup --python art_source\blender\build_assets.py -- --module=bombs_era2 --preview
   ```

5. Open `art_source/previews/bombs_era2_sheet.png` and `bombs_era2_40px.png` and judge
   them hard (section 3). Change the code, build again. A build takes seconds.
6. Check the result in Godot (section 11):
   `python art_source\godot_check\run_check.py --name=bombs_era2 --shots`
7. Hand in: your module, your `.glb` files, your files in `manifest_parts/`, your sheets,
   and an honest list of what is still weak.

## 2. Working side by side

Seven artists build at the same time. These rules keep the builds from hurting each other.

**Yours:** the module files you create. Suggested names, one stream each:

| Stream | Module |
|---|---|
| Named tiers 2, 3, 5, 7, 8, 9 | `bombs_named_a.py` |
| Named tiers 10 to 15 and the family 16 to 19 | `bombs_named_b.py` |
| Era II: 26 to 49 and the tier 50 capstone | `bombs_era2.py` |
| Era III: 51 to 74 and the tier 75 capstone | `bombs_era3.py` |
| Era IV: 76 to 99 and tier 100 | `bombs_era4.py` |
| Base kit: props, sell bin, clouds, the other decks | `env_base_kit.py` |
| Raid kit and effects: targets, launcher, path dot, ring, flash, spark | `env_raid_kit.py`, `fx_kit.py` |

A module is found by its name: `bombs_*.py`, `env_*.py` or `fx*.py`. A capstone lives in
the module of its era, not in a file of its own.

**Not yours, do not edit:** `build_assets.py`, `mn_core.py`, `mn_glb.py`, `mn_manifest.py`,
`mn_preview.py`, `mn_sheets.py`, `data/art_layout.json`, `data/nuke_tiers.json`, and the
slice modules `bombs_era1.py`, `fx.py`, `env_base.py`, `env_raid.py`. You may import from
`mn_core` and from the slice modules (for example `from env_base import deck`). Do not
import from another artist's module. If you need a helper that others would also use, keep
it in your module and tell the coordinator; it can move into `mn_core.py` later.

**Always build with `--module=` or `--only=`.** That is a partial build. It:

- builds and exports only your models, and skips a module of somebody else that is broken;
- writes your `.glb` files, your `manifest_parts/<model>.json`, and then merges all parts
  into `assets/models/manifest.json` under a lock, so two builds cannot lose each other's
  entries;
- writes previews only to `<stream>_sheet.png` and `<stream>_40px.png` (the stream is your
  module name, or `--stream=name`);
- never touches `merge_a_nuke_assets.blend`, `slice_*.png` or `full_*.png`.

**Never run the full build** (no `--module`, no `--only`) and never pass `--prune`. The
coordinator runs the full build once at the end. Model names must be unique across all
modules; the build stops if two modules claim one name.

## 3. The style: "Toy Arsenal"

Chunky, glossy toy ordnance. Smooth round forms, a few crisp joints, strong blocks of
colour. Every one of the 100 tiers is a recognisable bomb, rocket or missile. The owner's
complaint about the old game was "rocket doesnt look like rockets", and the store icon
(`assets/icon.png`) is the taste to match.

**Open these pictures first:**

- `art_source/previews/slice_contact_sheet.png`: the approved look. Nine bombs, the board
  as a phone shows it, the raid flight, the impact.
- `art_source/previews/slice_bombs_40px.png`: the test every bomb must pass. Same bombs at
  phone size, in colour and as black outlines.
- `art_source/previews/slice_godot_check.png`: the same files in the game engine. The
  fourth tile shows what a wrong import looks like.

### The rules

1. **Outline first.** A bomb is about 40 pixels tall on a phone. It must be recognisable
   as a black shape at that size. Your `<stream>_40px.png` shows exactly that.
2. **One anatomy for all bombs:** nose cap, hull, band, emblem, tail, fins, nozzle or tail
   ring. Tiers differ in the shape and number of these parts, not in whether they have them.
3. **Five things make a rocket read as a rocket:** a pointed curved nose, a straight hull,
   fins that stand clear of the hull, a nozzle under the hull, and a nose in another colour.
4. **Chunky proportions.** Hulls are 1.4:1 (fat nukes) to 3:1 (missiles). Nose and fins are
   about 1.5 times larger than on a real rocket.
5. **Colour blocks, not lines.** Nothing narrower than 0.05 units. Roughly 60 percent hull
   colour, 30 percent second colour, 10 percent signal colour.
6. **Glow is a bonus.** A glowing part is a bright flat colour (`MAT_GLOW`) that still reads
   with glow switched off.
7. **Little motion, well placed.** At most 3 moving parts per bomb, 5 on a milestone, 8 on
   tier 100.
8. **The camera never moves.** The emblem and the best side face it. The back needs no detail.

### Do and do not

| Do | Do not |
|---|---|
| Change the outline between neighbours: nose shape, fin size, boosters, a fairing | Tell two tiers apart by a stripe or a small light only |
| Give each step of a family one new big colour block as well | Rely on the tier colours: neighbours differ by 1.5 degrees of hue |
| Put two fins in full profile (`four_fins`, `three_fins`) | Point a full-size fin at the camera: it hangs under the rocket like a pole |
| Draw taller than it should look: the camera squashes heights to 82 percent | Model real proportions: an 8:1 missile is 12 pixels wide |
| Keep the space around the hull clear | Put a ring with a gap around the hull: in the outline it becomes two handles |
| Use beads or lights on anything that turns (`orbit_ring`) | Spin a plain ring: nobody sees it move |
| Use `porthole`, raised bands and blocks for detail | Wrap a decal wider than one facet around a narrow hull: it sinks into the corners |
| Take colours from the tier's entry in `data/nuke_tiers.json` | Invent hull colours, or use gold trim on a bomb that is not a milestone |
| Use 80 or more triangles for anything round seen up close | Add zig-zag bumps to hide a low polygon count: it looks like a cut gem |

### What a tier-up must show

- A new outline at every family change, and a new visual language after every milestone.
- Parts pile up inside a family: band, bigger fins, boosters, fairing.
- Size grows inside a family and drops a little at the next one. Stay inside the limits of
  section 8: later eras fill the envelope, they do not exceed it.
- Glowing area: about 5 percent of the surface in era I, 10 in II, 25 in III, 40 in IV.
- Motion: era I stands still; era II has one turning part; eras III and IV have orbiting parts.
- Eras I and II stand on the pad (`hover=0.0`). Eras III and IV float (`hover` about 0.12).

### What to build

| Era | Tiers | Look |
|---|---|---|
| I Arsenal | 1 to 15, named | Real ordnance in each tier's theme. 1, 4, 6 are done |
| | 16 to 19 | Sounding rockets (one family, four steps) |
| | 20 to 24, 25 Hyper | Two-stage rockets; a glider on a booster. Done |
| II Strategic | 26 to 49 | Four families of six: medium-range missile; booster cluster; multi-warhead bus; heavy lifter with four nozzles |
| | 50 Apex | Gold-crowned heavy nuke with a turning halo |
| III Exotic | 51 to 74 | Four families of six: plasma lance; ion drive; antimatter bottle; crystal spike |
| | 75 Transcendent | Hull split into floating segments around a light core |
| IV Cosmic | 76 to 99 | Four families of six: star forge; nebula; quantum; omega |
| | 100 Singularity | Black sphere warhead in a three-ring gold gimbal on a short rocket body, rainbow seam, four orbiting shards |

The named tiers still to do: 2 Steel (silver-blue aerial bomb, band, tail ring), 3 Tech
(teal guided bomb, seeker dome with a lime light, square wings, antenna), 5 Plasma Core
(dark missile with a waist window on an orange core, two turning coils), 7 Ion (chrome
rocket with three ring emitters), 8 Crystal (crystal warhead, shard fins), 9 Antimatter
(hull split black and white, purple seam), 10 Solar Flare (gold rocket, flame-shaped fins,
corona collar), 11 Void (matte black, purple ring round the nose), 12 Quantum Nuke (glass
warhead dome over a turning core), 13 Star Core (white-gold, star-point fins, mini
planets), 14 Galaxy (dark blue fat nuke, spiral star band), 15 Omega Nuke (large white and
gold nuke with a crown ring).

Tier 100 must carry a moving part named `Spin_SingularityShards` (its four orbiting
shards): a test of the game checks that tier 100, and only tier 100, has it.

## 4. Axes, origin, camera

- 1 Blender unit is 1 Godot unit. Blender Z is up and becomes Godot Y.
- Every model stands on z = 0, origin at the bottom centre, long axis and nose up.
- The game camera looks from Blender (+X, -Y, +Z), 35 degrees down. `front()` is the
  azimuth that faces it; `front(90)` and `front(-90)` are the two profile directions,
  `front(180)` is the back. Use these, never raw angles.
- A hull made with `lathe` has a facet centre, not an edge, towards the camera.

## 5. The toolbox (`mn_core.py`)

### A model

```python
model = Model("bombs/bomb_030", "bomb", scene)   # path under assets/models, kind
body = Part("Body")                              # every model has exactly one Body
...                                              # add geometry to body
model.add(body)
model.meta.update(tier=30, name=t["name"], hover=0.0, shadow_radius=0.56)
return model
```

A `Part` collects painted geometry for one node. Everything static goes into `Body`. A
part that moves gets its own `Part("Spin_Name")` and `model.add_moving(...)`.

### Shapes

| Call | For |
|---|---|
| `part.lathe(pts, rows, segs=12, sharp=())` | Anything turned: hulls, bands, bells. `pts` are (radius, height) points. Returns a `Surface` for emblems |
| `ogive(radius, z_base, z_tip, rows, power)` | Points of a curved nose. `power` 0.5 is a dome, 1.0 a sharp parabola |
| `egg_profile(...)` | The fat teardrop of the icon's nuke |
| `rows_by_height(pts, colour_at)` | Row colours from a function of height: bands and gradients |
| `part.fin(outline, thick, color, az)` | One chamfered slab fin. `outline` is (radius, height) points |
| `fin_outline(r_root, reach, z_top)` | The usual swept fin a rocket stands on |
| `four_fins`, `three_fins` | The fin layouts the camera allows |
| `fin_tints(base, tip)` | Corner colours for a fin: darker foot, lighter tip |
| `nozzle(part, z_top, z_exit, r_throat, r_exit, color, glow)` | Engine bell with a hot disc inside |
| `booster(part, az, core_radius, ...)` | Strap-on booster with nose, bell and outer fin |
| `porthole(part, hull_radius, z, frame, pane)` | Round window that stands out of the hull |
| `part.trefoil(surf, az, z, radius, color)` | Radiation emblem on a hull |
| `part.plate(surf, az, z, w, h, color)`, `part.decal(...)` | Flat markings on a wide hull |
| `orbit_ring(part, radius, z, color, beads, ring=True)` | Halo with beads, or orbiting lights (`ring=False`) |
| `part.box`, `part.prism`, `part.slab`, `part.solid`, `part.poly` | Boxy and faceted shapes (buildings, wings, crystals) |
| `part.ball`, `part.icoball`, `part.torus` | Round things. `icoball` is rounder for the same triangles and takes a colour per vertex |
| `move`, `rot_x`, `rot_y`, `rot_z`, `front`, `az_vec` | Placing: every shape call takes `xf=` |

### The profile rule

A `lathe` profile is written **bottom, then outside, then top**. The surface faces the
right-hand side of the direction of travel. Go the other way and the faces point inwards
and render black. A point with radius 0 closes the shape on the axis.

`sharp=(1, 2, ...)` lists the points whose ring is a hard edge. Put one at every joint
(tail to hull, hull to band, hull to nose). A colour change must sit exactly on a point of
the profile: read the height from the profile (`z_cap = pts[-3][1]`), do not guess it.

### Colours and materials

- `rgb("#RRGGBB")`, `rgb("gunmetal")` (a palette name), `mix(a, b, t)`, `lighten(c, t)`,
  `darken(c, t)`. Palette names: `gunmetal`, `graphite`, `steel`, `white`, `olive`,
  `nose_red`, `hazard`, `orange`, `lime`, `cyan`, `purple`, `concrete`, `tarmac`, `sand`,
  `gold`, `black`.
- A row colour may be one colour, a `(lower, upper)` pair for a gradient, or
  `(colour, MAT_GLOW)` to put that row on another material.
- Materials are names, the game owns the real ones: `MAT_PAINT` (lit), `MAT_METAL` (lit,
  glossier; nozzles and trim), `MAT_GLOW` (unshaded bright), `MAT_GLASS` (transparent, at
  most one part on a few tiers), `MAT_SHADOW` (the blob shadow only). A bomb's `Body` may
  use at most three of them.
- The build paints a bottom-to-top gradient and a soft highlight into lit faces. Effect
  meshes that are unshaded in the game use `bake=BAKE_FAKE` to get painted light.

## 6. A complete bomb, step by step

This is real, tested code. It makes a silver-blue bomb with a band and a red nose tip.

```python
from mn_core import (Model, Part, bomb_markers, darken, fin_outline, fin_tints, four_fins, mix,
                     nozzle, ogive, rgb, rows_by_height, tier_data)


def build_bomb_002(scene):
    """Tier 2 Steel: a long silver-blue bomb with a dark band and a red nose tip."""
    t = tier_data(2)                       # name and colours come from data/nuke_tiers.json
    model = Model("bombs/bomb_002", "bomb", scene)
    body = Part("Body")
    silver = rgb(t["color"])
    blue = rgb(t["color_secondary"])
    r, z_nose, z_top = 0.30, 0.95, 1.50

    # 1. Hull: (radius, height) points, written bottom -> outside -> top.
    pts = [(0.13, 0.15), (0.21, 0.18), (r, 0.34), (r, 0.60), (r + 0.016, 0.61), (r + 0.016, 0.72),
           (r, 0.73), (r, z_nose)] + ogive(r, z_nose, z_top, rows=6, power=0.8)
    z_cap = pts[-3][1]                     # a colour step must sit on a ring of the profile

    def colour(z):                         # one colour block per zone, by height
        if z >= z_cap:
            return rgb("nose_red")
        if 0.608 <= z <= 0.725:
            return blue
        if z < 0.34:
            return darken(blue, 0.2)
        return mix(darken(silver, 0.12), silver, (z - 0.34) / (z_cap - 0.34))

    body.lathe(pts, rows_by_height(pts, colour), segs=12, sharp=(1, 2, 3, 4, 5, 6, 7))
    # 2. Engine bell under the hull.
    nozzle(body, 0.19, 0.03, 0.12, 0.19, rgb("gunmetal"), glow=t["glow_color"])
    # 3. Fins: two in profile, two short strakes.
    four_fins(body, fin_outline(r, 0.60, 0.56), 0.085, blue, fin_tints(blue))
    model.add(body)
    # 4. Markers and the facts the manifest needs.
    bomb_markers(model, z_top, 0.03, 0.66)
    model.meta.update(tier=2, name=t["name"], hover=0.0, shadow_radius=0.56)
    return model


MODELS = {"bomb_002": build_bomb_002}
```

The raised band is the two profile points at `r + 0.016`. The hull ends at 0.15, inside
the nozzle, so there is no gap under it.

### A family: one function, many tiers

```python
def build_family(scene, tier):
    step = tier - 26                      # 0 to 5
    ...                                   # every step changes the outline (see bombs_era1.build_two_stage)
    model.meta.update(tier=tier, name=t["name"], hover=0.0, family="medium_range", step=step,
                      shadow_radius=0.5)
    return model


def _family(tier):
    return lambda scene: build_family(scene, tier)


MODELS = {"bomb_%03d" % tier: _family(tier) for tier in range(26, 32)}
```

Scale a whole step with `body.scale_all(factor)` just before `model.add(body)`, and
multiply the heights you pass to `bomb_markers` by the same factor.

### A moving part

```python
orbs = Part("Spin_Orbs")
orbit_ring(orbs, 0.47, 0.62, cyan, beads=2, tilt_deg=14.0, ring=False)
model.add_moving(orbs, (0.0, 0.0, 0.62), axis=(0.0, 0.0, 1.0), speed=1.6)
```

The second argument of `add_moving` is the pivot. `axis` is in Blender axes; the manifest
stores it in Godot axes for you. `speed` is radians per second, its sign the direction.
`Pulse_` and `Hue_` parts take only the pivot.

### A model that is not a bomb

```python
def build_crate(scene):
    model = Model("base/crate", "prop", scene)
    part = Part("Body", gradient=0.12, sheen=0.1)
    part.box((0.8, 0.8, 0.6), (0.0, 0.0, 0.3), "olive", bevel=0.05, top_color=lighten("olive", 0.1))
    model.add(part)
    return model
```

See `env_raid.py` (a whole village in one mesh, with a windmill as `Spin_Blades`) and
`env_base.py` (the deck; `deck(2, 4)` gives a table entry for any other layout).

## 7. Names and markers

Node names are the contract with the game. The build stops on anything else.

| Name | Meaning |
|---|---|
| `Body` | The one static mesh |
| `Spin_<Name>` | Turns about the axis in the manifest |
| `Pulse_<Name>` | Its scale pulses by 7 percent about its pivot |
| `Hue_<Name>` | Gets its own glow material and shifts hue |
| `Vortex_<Name>` | A pivot whose children the game moves on a spiral |
| `Mk_<Name>` | An empty marker: `model.marker("Mk_Name", (x, y, z))` |

- PascalCase and underscores only: `Spin_CrownRing`, not `spin_crown-ring`. Godot reads a
  hyphen suffix such as `-col` as an import command.
- File names: bombs are `bomb_NNN` (three digits, the tier). Other models are lower case
  with underscores: `target_city`, `sell_bin`.
- Every bomb has `Mk_Label`, `Mk_Nozzle` and `Mk_Fx`. `bomb_markers(model, height,
  nozzle_z, fx_z)` adds all three. `height` is the top of the model; the label sits 0.24
  above it. `nozzle_z` is where the exhaust leaves; `fx_z` is the middle of the body.
- A bomb's `meta` needs `tier`, `name`, `hover` and `shadow_radius` (the radius of its
  blob shadow, about 0.9 times the widest reach of its feet).

## 8. Kinds, folders, budgets

The bomb limits were raised on 2026-11-25 (from 900 and 1,200): the limit was set for
readability, the real cost is draw items, and a full 16-bomb board stays near 20,000
triangles. Aim low anyway.

The numbers live in `data/art_layout.json`.

| Kind | Folder | Triangles | Draw items | Also |
|---|---|---|---|---|
| `bomb` (tiers 1 to 99) | `bombs/` | 1,250, aim for 600 to 900 | Body with up to 3 surfaces, plus up to 3 moving parts | radius 0.62, height 1.6 |
| `milestone` (25, 50, 75) | `bombs/` | 1,400 | 6 in all, up to 5 moving parts | height 1.75 |
| `tier_100` | `bombs/` | 1,500 | 8 in all, up to 8 moving parts | height 1.9 |
| `deck` | `base/` | 2,500 | 2 | |
| `prop` | `base/` | 1,200 each | 3 each | all props together: 6,000 triangles, and the plan asks for 12 draw items |
| `raid_target` | `raid/` | 3,000 | 4 | footprint 6 x 6, ground at z = 0.06 |
| `launcher` | `raid/` | 1,200 | 2 | |
| `raid_prop` | `raid/` | 600 | 2 | |
| `fx` | `fx/` | flame 48, smoke 80, mushroom 640, blob_shadow 36, ring 96, flash 80, spark 8 | always 1 | any other effect: `model.meta.update(budget=N)`, N at most 400 |

A draw item is one surface of one node. Radius is the largest distance from the axis,
fins included. A bomb stands on z = 0; one with `hover` above 0 may start up to 0.3 higher.
Triangles are cheap at this scale, draw items are not: merge, do not split.

## 9. Colours come from the data

`tier_data(tier)` returns the tier's entry of `data/nuke_tiers.json`: `name`, `color`
(hull), `color_secondary`, `color_accent`, `glow_color`. That file stays the single source;
do not edit it and do not hardcode a tier's colours.

- The 15 named tiers keep their names and colours.
- Tiers 16 to 99 run cyan, blue, indigo, purple, magenta in tiny steps. Two neighbours
  have almost the same colours, so the shape must carry the difference.
- Neutral colours are free: `white`, `gunmetal`, `steel` for hull sections and engines.
  `gold` is the milestone colour. `nose_red` is a signal colour for small caps.
- Very dark paint is fine: the colours are stored exactly (section 12, mistake 1).

## 10. Building and looking

Run everything from the project folder. The lines below are for `cmd`. In PowerShell put
`&` in front of the quoted Blender path; in Git Bash write the path as
`"/d/SteamLibrary/steamapps/common/Blender/blender.exe"` and use forward slashes.

```
set B="D:\SteamLibrary\steamapps\common\Blender\blender.exe"
set A=--background --factory-startup --python art_source\blender\build_assets.py --

%B% %A% --module=bombs_era2 --preview            all your models, export, sheets
%B% %A% --only=bomb_030,bomb_031 --preview       only these two
%B% %A% --module=bombs_era2 --no-export --preview   look without writing any model file
%B% %A% --module=bombs_era2 --blend              also save a private .blend in the temp folder
%B% %A% --only=bomb_030 --stream=try_a --preview name the sheets yourself: try_a_sheet.png
%B% %A% --list                                   every module and its models
```

Always pass `--background --factory-startup`: the build then never touches a Blender
window that happens to be open.

Your sheets, in `art_source/previews/`:

- `<stream>_sheet.png`: your bombs in rows of ten with name, triangles, draw items and
  moving parts; then your other models, one tile each, framed to their size.
- `<stream>_40px.png`: your bombs at phone size (28 pixels per unit) on deck concrete, on
  the pad floor, on sand, and as black outlines, then the same pixels four times larger.

Open them with an image viewer and ask, for every bomb: does the outline alone say rocket
or bomb? Can I tell it from both neighbours in the outline row? Does it sink into the pad
floor? Then change the code and build again. The previews have no bloom; glow parts are
flat bright colours there, as on a phone with glow off.

A rebuild without changes writes nothing: files are replaced only when their bytes differ.

## 11. The checks, and the Godot check

**The build checks every model** after exporting it to a temp file, and installs it only
if all pass. Nothing in `assets/models` changes when one model of your build fails.

- Node names: exactly one `Body`; only `Body`, `Spin_`, `Pulse_`, `Hue_`, `Vortex_`,
  `Mk_`; PascalCase; no duplicate, no Blender `.001`; all at top level; no rotation or
  scale on a node.
- Contents: vertex colours on every surface; only `MN_` materials, single-sided; no UVs,
  cameras, lights, animations or images.
- Budgets of section 8; the folder matches the kind.
- Bombs: file name, tier and kind agree; the three markers; `meta` complete; inside the
  radius and height limits; standing on the ground.

The full build adds: every tier built once only, the base props within their shared
budget, no `.glb` that no builder makes.

**The Godot check** imports your files in a scratch project outside the game folder and
compares what arrives with the manifest. Never run Godot on the game folder for this.

```
python art_source\godot_check\run_check.py --name=bombs_era2           import check
python art_source\godot_check\run_check.py --name=bombs_era2 --shots   and render your module
```

Use your module name as `--name`: it names your private scratch project in the temp
folder, and with `--shots` the module whose models are rendered (or pass `--module=`).
The sheet goes to `art_source/previews/<name>_godot.png`. Add `--gl` to render with the
OpenGL fallback renderer as well. `CHECK models: N  problems: 0` is the result you need.
The two `CHECK notes` lines are known and harmless (tangent arrays; imported materials
without the vertex colour flag, which the game replaces).

## 12. Mistakes already made, so you do not repeat them

1. **Vertex colours and the two renderers.** glTF wants linear vertex colours, but Godot's
   OpenGL renderer reads them as sRGB whatever the material says: everything came out far
   too dark there. The export therefore writes sRGB values and the game sets
   `vertex_color_is_srgb`. You never handle this; just never bypass `export_glb`.
2. **A fin pointing at the camera** hung under every rocket like a pole. Use `four_fins`
   or `three_fins`.
3. **The squash.** The first tier 1 looked like a ball: the camera squashes heights to 82
   percent. Draw taller.
4. **A halo with a gap** (tier 6) gave the outline two handles. It became two orbiting
   lights. A ring is fine when it hugs the hull (tier 25's collar: 0.31 on a 0.17 hull).
5. **Telling neighbours apart by detail.** Tiers 20 and 21 differed by nose colour, 23
   and 24 by booster height: not enough at 40 pixels. Now 20 is short and round with a
   porthole, 21 tall with a dark point; 24 has a bulging fairing. Change the outline.
6. **An arrowhead is not a glider.** Tier 25 read as an arrow until it got what a space
   plane has: a hull with a dark nose cap, a canopy, delta wings. Give a design the two
   or three features people know it by.
7. **A decal on a narrow hull** sinks into the corners of the 12-sided hull once it is
   wider than one facet. Use `porthole` or raised geometry there. Decals are fine on a
   fat hull (the trefoil of tier 1).
8. **Too few triangles on round things seen up close.** The 36-triangle smoke puff looked
   like a pebble, the 12-sided mushroom with zig-zag bumps like a cut gem. Round effect
   meshes get 80 triangles or more and soft bumps (`icoball`, a smooth `wobble`).
9. **A dark model on a dark pad.** Tier 1 vanished on the first pad floor. Check the "on
   pad floor" strip of your 40-pixel sheet.
10. **Colour steps between rings** give a blurred edge. Put the step on a profile point.
11. **Profile written top to bottom:** faces point inwards. Bottom, outside, top.
12. **Names.** Blender renames a second `Body` to `Body.001`. The build handles one model
    at a time for that reason; never create Blender objects yourself, use `Part` and `Model`.
13. **Budgets found late.** The first tier 24 had 1,218 triangles. Boosters and other
    repeated parts get 6 sides; drop detail that other parts cover.
14. **Rendering text through a second Blender scene** crashes Blender 5.3 in the
    background. The sheets use a small built-in pixel font; do not add text objects.
15. **Running Godot in the game folder** while the tests run there damages the import
    cache. Use `run_check.py`.
16. **Shell quoting.** A here-document that contains an apostrophe broke several commands.
    Write files with an editor tool, not with `cat <<EOF`.
