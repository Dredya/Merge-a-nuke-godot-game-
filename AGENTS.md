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
   and exported as GLB into `assets/models/`. Original art only: nothing is downloaded. Until a
   model exists for an object, its old code-built version stays in the game as the fallback.
   UI and 2D assets are designed in Figma; tokens live in `data/ui_tokens.json`, icons in `assets/ui/icons/`.
4. After every change run `godot --headless --path . --quit` and fix **all** errors before continuing.
5. Commit after each phase with a descriptive message.

---

## 3D Visual Design Spec (authoritative)

> **Being replaced (2026-11-24).** The owner asked for a new look for the whole game ("rockets
> do not look like rockets"). Sections 1 and 2 below describe the code-built art that is still in
> the game; section 7 describes the current UI. A first slice of the new look (Blender models,
> Figma UI) is in work on the branch `claude/godot-project-mcp-755de2` and is **not approved yet**.
> These sections are rewritten once the owner approves it. Do not "restore" the game to this spec.

### 1. World and camera
- Fixed `Camera3D`, isometric-style: yaw 45°, pitch −35°, orthographic.
- Player plot: **4×3 grid of slots** on a blocky baseplate slab.
  - Slab top `#7B8088` (concrete), left side `#3E4450`, right side `#5A606B`.
  - Each slot is a flat diamond-aligned pad (thin BoxMesh) `#8A8F99`, small gap between pads.
- Environment: `ProceduralSkyMaterial` sky gradient `#6FA8D8` (top) → `#E8D4A8` (horizon);
  desert sand ground `#D6BF96`; a few floating white blocky clouds (BoxMesh) drifting slowly.
- One directional light (warm), no real-time shadows.
- `WorldEnvironment` with low-intensity glow so emissive parts glow.
- Every bomb has a cheap blob shadow (flat dark transparent disc).

### 2. Bomb tiers
Each bomb is built in code from primitives (`SphereMesh`, `CylinderMesh`, `CapsuleMesh`,
`BoxMesh`, `PrismMesh`, `TorusMesh`) with `StandardMaterial3D`. Glowing parts use emission.
Each bomb has a billboard `Label3D` showing the doubled value `2^(tier-1)` (white, dark outline), not the tier index. All bombs gently bob
and glow-pulse (looping Tweens). Budget: ≤ ~300 triangles per bomb.

**Tiers 1–15 (hand-tuned showcase):**
1. **Classic** — dark round body `#151A30`→`#5A6694`, gray cap, curved fuse, sparking yellow tip `#FFC83D` (CPUParticles3D).
2. **Steel** — silver-blue sphere `#F2F6FF`→`#6C7BA8`, metal band (Torus), two side fins, dark cap.
3. **Tech** — teal sphere `#3CD8C8`→`#0E3A4A`, emissive lime ring `#B6F23C`, antenna with glowing tip.
4. **Gold Missile** — upright gold capsule `#FFE58A`→`#A86A10`, cone nose, two fins, orange stripe `#FF9A3D`, gloss highlight.
5. **Plasma Core** — dark sphere `#14070F`, crossed orbiting orange/gold rings, glowing core `#FFF3B0`→`#FF6A3D`.
6. **Neon Warhead** — pink/purple rocket (`#FF7A9A`, `#C03A9A`, `#5A1FA0`), emissive cyan stripes, glowing cockpit, purple fins, cyan glow disc, two orbiting cyan lights.
7. **Ion** — chrome sphere inside a floating cage of three thin glowing rings.
8. **Crystal** — faceted blue crystal (prism meshes), bright core, floating shards.
9. **Antimatter** — split black/white halves, energy seam, swirling particles.
10. **Solar Flare** — golden sphere, animated fire corona, short flame particles.
11. **Void** — black sphere, purple event-horizon ring, inward-swirling particles.
12. **Quantum Nuke** — transparent shell, rotating inner geometric core, color-shifting emission.
13. **Star Core** — bright star, four rotating light beams, orbiting mini planets.
14. **Galaxy** — dark sphere with spiral galaxy swirl, drifting star particles.
15. **Omega Nuke** — rainbow-shifting core, crown of floating rings, trailing sparkles.

**Tiers 16–99 (procedural escalation):**
- One procedural builder scales with tier: body radius `0.45 → 0.70`, 2–4 rotating rings,
  growing emissive core, two fins, and orbiting shards from tier 50 upward.
- Body/glow colors progress cyan → blue → indigo → purple → magenta via HSV.
- Tier names for procedural tiers (16–99) are the formatted income value (e.g. `32.8K`, `4.19M`)
  via the same K/M/B/… suffix rules as `Economy.format_number`; milestones keep
  **25 Hyper**, **50 Apex**, **75 Transcendent**, **100 Singularity**. Tiers 1–15 keep showcase names.
- Reaching a milestone shows a temporary gold `MILESTONE` toast on the base.
- Still ≤ ~300 triangles per bomb.

**Tier 100 — Singularity:**
- Biggest and brightest: rainbow-shifting core, three crown rings, four orbiting shards,
  trailing sparkles, scale 1.3×, and a subtle rainbow **screen glow when merged**.
- Only tier 100 triggers the screen glow; tier 15 does not.

All tier data (name, colors, income/sec, build id) lives in `data/nuke_tiers.json`
and the `NukeTier` resource. `tools/generate_tiers.gd` rebuilds the full 100-tier file.
Bomb purchasing is removed; `buy_cost` is no longer part of the tier data.

### 3. Merge and gameplay feel
- 3D drag and drop: raycast from camera, lift bomb, follow the ground plane under the finger, snap to nearest slot.
- Same tier merges into next tier; different tier swaps; empty slot moves.
- Merge effect: bombs fly together, white flash, scale-pop, ring shockwave, particles in new tier color,
  sound hook, and `Input.vibrate_handheld(30)` (settings toggle).
- Pooled floating `+$` labels rise from bombs on each income tick.

### 4. Screen 1 — Base
2D Control UI over the 3D scene, safe-area aware.
- Top HUD: `CASH` (`#A9B6E0` small), gold amount `#FFC83D` (32px chunky),
  income `+$8.4K / sec` `#B6F23C`; right blue-outlined lock box (`#3A7BFF` border on `#0B1020`)
  with countdown and `BASE LOCKED`.
- Under plot: `Next free bomb` panel + progress bar (`#B6F23C` on `#0B1020`) + seconds left.
- Below it a muted merge hint: `MERGE TWO IDENTICAL BOMBS TO LEVEL UP`.
- Bombs arrive free on a timer; there is no Buy Bomb button or bomb shop.
- Bottom nav, 5 icon buttons: Base, Shop, Raid, Upgrades, Settings (active lime `#B6F23C`, inactive `#A9B6E0`, ≥48px tall).

### 5. Screen 2 — Raid
- Top 3D mini scene: player's biggest bomb (highest tier reached) arcs through the sky on a dotted white path
  toward a small enemy base plot (2×2).
- Target cards: colored avatar block, name, `Loot: $310K` gold, orange `Launch` button `#FF6A3D`;
  locked targets show a gray `Locked` tag.
- Gold `Revenge` section with green `Revenge` buttons.
- Raid animation: missile launch, flame trail, parabolic arc, explosion with particles + camera shake,
  then stolen-cash popup.

### 6. Screen 3 — Offline earnings popup
- Dark dim overlay over the base. Centered panel: `Welcome back!`,
  `Your nukes worked for 5h 12m`, huge gold `+$2.4M`,
  green `Claim x2 (watch ad)` button, smaller blue-gray `Claim` button below.

### 7. UI style rules
- Roblox-like chunky look: panels `#141C38` at 90% opacity, 3px `#0B1020` outlines, 14px rounded corners.
- Buttons: flat bright colors (green `#3DDC5A`, orange `#FF6A3D`, blue-gray `#3A4673`),
  thick darker bottom border (6px) that shrinks on press.
- Fonts: chunky rounded display font (Lilita One) + clean bold sans (Nunito Sans), bundled open-license.
  Bright button text is white with dark drop shadow.
- One shared `Theme` resource (`resources/ui_theme.tres`).

### 8. Performance
- Target 60 FPS on low-end phones.
- Low-poly meshes, cached/reused meshes + materials per tier, CPUParticles3D, no real-time reflections,
  at most one cheap shadow.
- Settings graphics quality option: **Low** disables glow, particles, and blob shadows.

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

## Implementation Notes
- `scenes/main.tscn` holds the safe-area shell, the five-button nav (its background runs under
  the bottom inset) and an `Overlay` layer above the nav: screens move their pop-ups and toasts
  there (the Base screen does, and frees them when it leaves). Safe insets are converted from
  physical pixels to canvas units. Each screen owns its own `SubViewport` with `own_world_3d`
  so 3D and Control UI compose cleanly.
- `scripts/low_poly.gd` caches primitive meshes/materials and caps tessellation for mobile.
- `scripts/bomb_factory.gd` builds all 100 tiers: bespoke 1–15, procedural 16–99, and the
  tier-100 Singularity. `scripts/bomb.gd` runs the bob, glow pulse, ring spinners,
  hue-shifting cores and vortex animation.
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
- Triangle budget is measured with `tools/count_tris.gd`; current total is 30,366 triangles
  across all 100 tiers, with the worst bomb at 356 triangles. Only 12 bombs are on the board.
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

Debug/visual scenes: `scenes/bomb_gallery.tscn` (1–15 plus milestone samples through 100) and
`godot --path . --resolution 540x960 --script tools/capture.gd -- res://scenes/main.tscn user://shot.png base`
(capture also accepts `shop`, `raid`, `upgrades`, `settings` as the third user argument, `-` for
none). A fourth argument `demo`, `selected` or `offline` sets up the Figma mock-up state with the
frames' safe insets, and a fifth such as `1080x2400` renders off-screen at that canvas size:
`godot --path . --resolution 1080x1000 --script tools/capture.gd -- res://scenes/main.tscn <png> - offline 1080x2400`.

## Notes
- Original names, art, and audio only. Fonts are SIL OFL licensed (license texts included in `assets/fonts/`).
- The 100-tier pass removes bomb purchasing; only free spawns, merging, raids and upgrades remain.
- Current QA findings (including the unreachable high-tier progression risk) live in `QA_REVIEW.md`.
- Android export and real-device testing remain.
