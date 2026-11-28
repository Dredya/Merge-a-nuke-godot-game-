# AGENTS.md — Merge-a-Nuke

## Game Concept
Android idle merge-and-raid game (Godot 4.7, GDScript, Mobile renderer, 3D, Roblox-style).

- Merge bombs on a board into **100 tiers** of increasingly powerful bombs.
- The top tier (Singularity) generates **cash per second**, including while the game is closed.
- Bombs arrive from a free spawn timer; there is no bomb purchasing system.
- **Raid** AI bases to steal their cash.
- **Lock** your base with a **timed shield** to protect it from raids.
- **Daily rewards** for returning players.

## Folder Structure
- `scenes/` — Godot scenes (`.tscn`).
- `scripts/` — GDScript source (`.gd`).
- `resources/` — Godot `Resource` files (`.tres`) for game data and the shared UI theme.
- `data/` — JSON data files (tiers, upgrades, codes, missions, balance).
- `assets/` — Original art and audio only. Fonts are open-license (SIL OFL) files in `assets/fonts/`.
- `addons/` — Editor plugins.

## Coding Rules (all future work)
1. Use **static typing** in GDScript; comment non-obvious logic.
2. Keep game data (tiers, upgrades, codes, missions, balance) in **Resources or JSON**, never hardcoded in scripts.
3. **Model every 3D object in Blender** (owner's decision, 2026-11-24; this replaces the old
   "primitives and code only" rule). Models are built by the Python scripts in `art_source/blender/`
   and exported as GLB into `assets/models/`. Original art only: nothing is downloaded. The
   code-built fallbacks were removed on 2026-11-25: a new 3D object needs its model.
   UI and 2D assets are designed in Figma; tokens live in `data/ui_tokens.json`, icons in `assets/ui/icons/`.
4. After every change run `godot --headless --path . --quit` and fix **all** errors before continuing.
5. Commit after each phase with a descriptive message.

---

## Visual Design Spec (authoritative): "Toy Arsenal"

Approved by the owner on 2026-11-24 (3D look after the first Blender slice; UI style A,
cobalt). Every 3D object is a Blender model built by script; the UI follows the Figma
file "Merge-a-Nuke - UI Kit" (https://www.figma.com/design/db5QxnR8G5dGZ9bRnaZVQk).
The art direction, pipeline and budgets in full: `art_source/blender/README.md`.

### 1. World and camera
- Fixed orthographic `Camera3D`, yaw 45°, pitch −35°; the base camera frames the deck in the
  free area between the top bar and the spawn timer (`BaseWorld.fit_camera`).
- `ProceduralSkyMaterial` sky (`#6FA8D8` → `#E8D4A8`), one warm directional light without
  real-time shadows, low glow so emissive parts glow. These stay engine settings.
- Base: a sand island with dunes and mesas, the launch deck of the current board layout
  (2x3, 2x4, 2x5, 3x4, 2x7, 4x4; round pads with a yellow ring), and the installation around
  it: apron, chain-link fence with beacon posts, two guard towers, a quonset hangar, a radar
  with a turning dish, a runway, a warning sign, the red sell bin with its $ coin, crates,
  sandbags, an antenna, fuel tanks, and drifting clouds. Models: `assets/models/base/`.
- Raid: the raid island, the player's launch site with a gantry, the dotted arc, and the
  target of the player's rank: village (tier < 25), city (25+), country (50+), planet (75+),
  galaxy (100). Each target shows the one before it in small. Models: `assets/models/raid/`.
- Every bomb has a blob shadow (`fx/blob_shadow`).

### 2. Bomb tiers
- 100 models, `assets/models/bombs/bomb_001.glb` … `bomb_100.glb`, one anatomy (nose,
  hull, band, emblem, fins, nozzle) in four eras: I Arsenal (1–25: 15 named tiers redone as
  real ordnance, then sounding rockets 16–19 and two-stage rockets 20–24), II Strategic
  (26–49 in four families, tier 50 Apex), III Exotic (51–74, tier 75 Transcendent),
  IV Cosmic (76–99, tier 100 Singularity in a gold gimbal, scale 1.3, rainbow seam).
- Names and colours come from `data/nuke_tiers.json`; tier 1 is the store icon's nuke.
- Inside a family parts accumulate step by step; the outline changes at each family; eras
  III and IV float above the pad and have orbiting parts.
- Moving parts are named in the model (`Spin_`, `Pulse_`, `Hue_`) with their axis and speed in
  `assets/models/manifest.json`; `BombFactory` registers them with `Bomb`.
- Each bomb has a billboard `Label3D` with the doubled value `2^(tier-1)` (white, dark outline)
  at the manifest's label height. All bombs bob and glow-pulse (looping tweens).
- Budget per bomb: 1,250 triangles (milestones 1,400, tier 100 1,500), body ≤ 3 surfaces,
  ≤ 3 moving parts. Draw items matter more than triangles.
- Reaching a milestone (25 Hyper, 50 Apex, 75 Transcendent, 100 Singularity) shows the gold
  milestone toast; only tier 100 triggers the rainbow screen glow.
- `tools/generate_tiers.gd` rebuilds the 100-tier data file. Bomb purchasing is removed.

### 3. Merge and gameplay feel
- 3D drag and drop: raycast from camera, lift bomb, follow the ground plane under the finger,
  snap to nearest slot. Picking uses a capsule as tall as the model.
- Same tier merges into next tier; different tier swaps; empty slot moves.
- Merge effect: bombs fly together, flash (`fx/flash`), scale-pop, ring shockwave (`fx/ring`),
  sparks (`fx/spark`) in the new tier's colour, sound hook, `Input.vibrate_handheld(30)`
  (settings toggle). The raid missile flies nose-first with `fx/flame` at its nozzle, `fx/smoke`
  puffs behind it, and `fx/mushroom` at the impact.
- Pooled floating `+$` labels rise from bombs on each income tick.

### 4. Screen 1 — Base (Figma 01, 02, 04–09)
2D Control UI over the full-bleed 3D world, safe-area aware, 1080-wide canvas.
- Top bar: cash pill (coin, cash, `+$X / sec`) and the shield widget (blue LOCK BASE with its
  price, or the BASE LOCKED countdown). Under it the event chip and the toasts (milestone gold,
  "YOU WERE RAIDED", info), as wide as the top bar.
- Bottom: the NEXT BOMB spawn timer and the SELL tray; the five-tab nav (Base, Shop, Raid,
  Upgrades, Settings) with a raised active tab and a Shop badge.
- Pop-ups on the shell overlay: offline earnings (ribbon, CLAIM x2 with the ad icon, CLAIM,
  close), daily reward (streak, a week of pips, the amount in a well, CLAIM), and the tutorial
  as a cream coach card (step counter, dots, SKIP, NEXT).

### 5. Sub-screens — Raid, Upgrades, Shop, Settings (Figma 10–16)
- All share `scripts/ui_kit.gd` (`UiKit`): the blue banded backdrop, the top bar (cash pill and
  the screen's title with its icon), section panels with a header and caption, row cards,
  price buttons, tags, switches, segmented controls and the confirm pop-up.
- Raid: the diorama in a framed panel; ENEMY BASES (time to the next refresh) and REVENGE rows
  with avatar and emblem, what the player gets (20% of the loot), LAUNCH / WAIT / LOCKED;
  LAUNCH opens the full-screen raid view (on the shell overlay, over the nav: RAIDING header,
  the diorama with bigger sites and a corner-to-corner camera, LAUNCHING... / DIRECT HIT!
  ribbon) where the missile flies; the RAID SUCCESS pop-up closes it. `RaidWorld.fit_camera`
  frames the model bounds and the arc.
- Upgrades: level, the effect now and after the next level, progress, price button or MAXED;
  PRESTIGE row with its confirm pop-up.
- Shop: DAILY REWARD and MISSIONS (debug builds also show the stub BUY CASH section).
- Settings: sound, music, vibration switches; quality LOW/HIGH and frame rate 30/60; save,
  reset (confirm pop-up), terms (`data/terms.json`). There is no ads switch.

### 6. UI style rules
- Tokens in `data/ui_tokens.json` (record of truth, mirrored by the Figma variables);
  `tools/build_theme.gd` turns them into `resources/ui_theme.tres` and the theme type `Tokens`.
  Scripts read colours and sizes from the theme, never hex literals.
- Cobalt panels, ink outlines, hard shadows, hazard gold; buttons are the Figma 9-slice tinted
  per colour, with a lip that shrinks on press. Lilita One + Nunito Sans (SIL OFL).
- Nothing tappable under 132 px and no text under 33 px on the 1080 canvas (checked by
  `test_phase9`). Icons: `assets/ui/icons/*.svg` from the Figma kit, drawn by `UiIcon`.

### 7. Performance
- Target 60 FPS on low-end phones. Shared meshes and materials per model (`Models` cache),
  vertex colours and five shared materials, CPUParticles3D, no real-time reflections or
  shadows. 3D renders at the screen's pixel size.
- Settings graphics quality Low disables glow, particles and blob shadows and renders 3D at 0.75.

---

## Implementation Checklist (3D visual rebuild)
- [x] Spec added to AGENTS.md.
- [x] Step 1 — Environment, camera, baseplate, slots.
- [x] Step 2 — Tier 1–6 bomb builders + debug gallery scene for all 15 tiers.
- [x] Step 3 — Tier 7–15 bomb builders.
- [x] Step 4 — 3D drag and drop, merge effects, bobbing/glow.
- [x] Step 5 — Shared theme, HUD, nav bar.
- [x] Step 6 — Raid screen and 3D raid animation.
- [x] Step 7 — Offline earnings popup.
- [x] Step 8 — Performance pass, final validation.
- [x] Phase 9 — 100-tier expansion: generated data, procedural tiers 16–99, tier-100 Singularity, milestones, buying system removed.
- [x] Phase 10 (2026-11-24/25) — code audit fixes (tests isolated from the real save, overflows,
  offline earnings, ads, prestige, daily streak, balance data), every 3D object modelled in
  Blender (100 bombs, 6 decks, 17 base props, 5 raid targets, launch site, effects), all
  screens rebuilt to the Figma kit, code-built art removed.

## Implementation Notes
- `scenes/main.tscn` holds the safe-area shell, the five-button nav (its background runs under
  the bottom inset) and an `Overlay` layer above the nav: screens move their pop-ups and toasts
  there (the Base screen does, and frees them when it leaves). Safe insets are converted from
  physical pixels to canvas units. Each screen owns its own `SubViewport` with `own_world_3d`
  so 3D and Control UI compose cleanly.
- `scripts/models.gd` (`Models`) loads the Blender GLBs once, swaps in the game's five shared
  materials by name (vertex colours, sRGB) and reads `assets/models/manifest.json`.
- `scripts/bomb_factory.gd` builds a bomb of any tier from its model (node tree `Bomb > Bob >
  Visual, TierLabel` and `BlobShadow`); `scripts/bomb.gd` runs the bob, glow pulse, spinners
  and hue shift. `BaseWorld` and `RaidWorld` place their models with the numbers the old code
  used. `scripts/low_poly.gd` remains for the environment, the slot highlight, the dotted arc
  and effect fallbacks.
- Models are rebuilt by Blender from `art_source/blender/` (one command per module, see its
  README); `data/art_layout.json` holds the numbers the scripts and the game share.
- `data/nuke_tiers.json` is generated by `tools/generate_tiers.gd`; edit the existing
  tiers or the generator, then rerun it to rebuild all 100 entries.
- Shop now contains daily reward and missions only. Bombs spawn free on the
  base timer; the Buy Bomb button and bomb purchases were removed. Debug builds also
  show a "BUY CASH" section backed by the stub `IAPService` (it grants cash for free);
  release builds hide it until real Google Play Billing exists.
- Base screen (first slice of the Figma UI kit, `art_source/previews/ui/`): the 3D world is
  full-bleed behind the HUD; top bar with the cash pill and the shield widget (open = blue LOCK
  BASE button with its price, locked = countdown panel); bottom row with the NEXT BOMB spawn
  timer and the sell tray; nav items with a raised active tab and a Shop badge when a daily
  reward or finished mission waits. The offline pop-up has the gold CLAIM x2 (ad) button, the
  green CLAIM and a close button that claims x1. Tap targets are at least 132 px and text at
  least 33 px on the 1080 canvas (checked by `test_phase9`).
- Selling a bomb has two paths: drag it onto the 3D sell bin, or tap it to select
  (lime ring) and press the SELL tray button next to the spawn timer. The payout is
  `income_per_sec × sell_income_seconds` from `data/balance.json`.
- New games and the Settings Reset button start on the 6-slot (2x3) base board.
  Board size is derived from the Grid Size upgrade level whenever the save loads,
  so legacy saves cannot grant unearned slots.
- `resources/ui_theme.tres` is generated by `tools/build_theme.gd` from `data/ui_tokens.json`
  (the record of truth, mirrored in the Figma file "Merge-a-Nuke - UI Kit"); edit the JSON and
  rerun the builder rather than hand-editing the serialized theme. Every token colour and number
  is also on the theme type `Tokens` (names use `_`: `cash_deep`, `size_touch_min`, `space_4`), so
  scripts call `get_theme_color(&"cash", &"Tokens")` instead of using hex colours.
- Triangle budget is measured with `tools/count_tris.gd`: 100 of 100 tiers are models, 76,523
  triangles in all, the worst tier 100 at 1,432. At most 16 bombs are on the board.
- Graphics quality Low disables environment glow, bomb/merge/raid particles and blob shadows,
  and renders 3D at 0.75 scale. Both 3D SubViewports render at the screen's pixel size
  (`scaling_3d_scale`), not the 1080-wide layout size.
  Settings are persisted in `user://settings.cfg`, separately from game progress.
- `SaveManager` loads the newest valid file: `save.json`, or `save.json.bak` when the
  primary is missing or corrupt.
- Income-based amounts (tick, offline, raid loot, sell value) use `Economy.income_per_second()`
  (event and prestige multipliers applied); daily and mission rewards apply the prestige
  multiplier themselves. `GameState.add_cash()` adds exactly the amount shown.
- Prestige and the Settings reset share `GameState.reset_run()`, which also regenerates raid targets.
- Offline earnings require at least 60 seconds away and are capped by the offline-cap upgrade.
  An unclaimed amount is saved and later absences add to it.
- Raid loot scales with the player's income (≈15s of income per raid, ~half of idle income per
  120s refresh cycle), not with current cash, to prevent exponential compounding.

## Validation Commands
```bash
godot --headless --path . --quit
godot --headless --path . --quit-after 600
godot --headless --path . tools/test_merge.tscn
godot --headless --path . tools/test_raid.tscn
godot --headless --path . tools/test_offline.tscn
godot --headless --path . tools/test_low_quality.tscn
godot --headless --path . tools/test_tutorial.tscn
godot --headless --path . tools/test_phase9.tscn
godot --headless --path . tools/test_logic.tscn
godot --headless --path . --script tools/count_tris.gd
godot --headless --path . --script tools/build_theme.gd
godot --headless --path . --script tools/generate_tiers.gd
```
Every headless run, and any scene or script under `tools/`, uses throwaway
`user://test_save.json` and `user://test_settings.cfg` (wiped at start), never the player's
save. Each test refuses to run otherwise. Keep new tests under `tools/` so this holds.

Debug/visual scenes: `scenes/bomb_gallery.tscn` (sample tiers) and
`godot --path . --resolution 540x960 --script tools/capture.gd -- res://scenes/main.tscn user://shot.png base`
(capture also accepts `shop`, `raid`, `upgrades`, `settings` as the third user argument, `-` for
none). A fourth argument `demo`, `selected`, `offline`, `models`, `daily`, `tutorial`, `toasts`,
`launch` or `impact` sets up a Figma mock-up state with the
frames' safe insets, and a fifth such as `1080x2400` renders off-screen at that canvas size:
`godot --path . --resolution 1080x1000 --script tools/capture.gd -- res://scenes/main.tscn <png> - offline 1080x2400`.

## Notes
- Original names, art, and audio only. Fonts are SIL OFL licensed (license texts included in `assets/fonts/`).
- The 100-tier pass removes bomb purchasing; only free spawns, merging, raids and upgrades remain.
- `QA_REVIEW.md` predates the 2026-11-24 audit; its high-tier blocker is obsolete (the Spawn Tier
  upgrade makes tier 100 reachable).
- Android export and real-device testing remain.
