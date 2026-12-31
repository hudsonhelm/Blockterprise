# M2 — Exterior shell (Enterprise-A refit)

**Status:** complete 2026-12-30; revised in M4.1 (2026-12-31). Unit tests, headless-server
RCON assertions and all review renders pass on the final build.

> **M4.1 update (2026-12-31) — exterior revisions.** Review items 1, 6, 9 and 10 changed the
> exterior in `ship.py`/`exterior.py` (so the protected set recomputes; `rooms.py` never
> patches the skin):
>
> - **Torpedo bay (item 1):** raised `torpedo` part in `ship.py` above the forward secondary
>   hull, `X 29..35`, `Z -4..4`, roof `Y 32 → 30`; two distinct forward-facing 2×2 tube
>   mouths at `X = 35, Y 28..29, Z -3..-2` and `2..3`, black back walls at `X = 34`
>   (`Y 28..29`) with `sea_lantern` glow at `Y = 29, Z = ±2`, light-gray face plate and gray
>   lintel at `Y = 30`. Hull-slab planning skips the torpedo zone.
> - **Registry exclusion (item 6) and livery removal:** item 6 originally exported
>   `REGISTRY_UNDERSIDE_X0..X1 = 89..149` and `Z0..Z1 = -4..4` and skipped windows/slabs in
>   that box so only plating and `NCC-1701-A` lettering remained. **Post-review, at the
>   user's request, the livery lettering was removed completely** (`FONT_5X7`, `text_pixels`,
>   `REGISTRY_TEXT`, `_add_registry` and the box constants are gone): the saucer underside
>   and both nacelle outer flanks are now normal aztec plating, underside ring windows and
>   hull-smoothing slabs resume in the former box, and the exterior is mirror-symmetric
>   except the nav lights. `renders/m4-registry-underside.png` was re-rendered on the `--m2`
>   world showing the blended underside without text.
> - **Nacelle refinement (item 9):** `NACELLE_SUPERELLIPSE = 2.4` (was 4.0); bussard face at
>   `X = -1, Y 65..67, Z 46..53` is now blue/light-blue glass inside a light-gray border
>   (alternating by Z parity) with `sea_lantern` glow at `X = -2`. Before/after comparisons
>   and cited references: `renders/m4-compare-nacelle.png`,
>   `renders/m4-compare-bussard.png`, `docs/m4-review-fixes.md`.
> - **Hull smoothing slabs (item 10):** `smooth_quartz_slab` (bottom/top) and
>   `smooth_stone_slab` (bottom/top) smooth `pylon`, `saucer` and `hull` height steps via
>   `_plan_hull_slabs` (before details/windows) and `_apply_hull_slabs` (last; the old
>   registry box exclusion was removed with the livery). Slab mirror pairs are symmetric
>   (0 asymmetric pairs); no gaps or light leaks; envelope unchanged.
> - **Current `--m2` world:** **289,729 blocks**, 138 chunks, **16 states** (4 slab states
>   added), exact ship bbox `x[-152..152], y[0..70], z[-70..70]`; protected set **59,249**.
>   `tools/verify_m2.py` now has **72/72** assertions passing; `test_exterior.py` has 15
>   tests; total suite **92 passed**.
> - **Citations:** FSD *USS Enterprise NCC-1701 (2270-2271 Refit)*,
>   <http://fsd.trekships.org/enterprise/1701-refit.html> (*Star Trek: The Magazine*,
>   Dec 2001 Issue 32); Roddenberry Archive *2271 USS Enterprise NCC-1701 Major Refit*,
>   <https://roddenberry.x.io/2271-uss-enterprise-ncc-1701-major-refit/>.
>
> The tables below are the historical M2 record (including the `NCC-1701-A` registry
> lettering and its render descriptions, which are no longer present in the current
> livery-free build); the revised palette adds the four
> `smooth_quartz_slab`/`smooth_stone_slab` states and changes the counts/detail positions
> listed above. `m2-*.png` renders predate M4.1; current renders are the `m4-*` set.

M2 adds the exterior shell on top of the untouched **M1 dimensional basis**
([`m1-silhouette.md`](m1-silhouette.md), [`coordinates.md`](coordinates.md)): aztec plating,
windows, `NCC-1701-A` registry lettering, a glowing deflector dish, nacelle warp grilles and
bussard caps, impulse engine vents, a shuttlebay hatch, dome detail and navigation lights. The
silhouette, the **305 × 71 × 141** envelope and the void world layout are unchanged.

## Files

| File | Purpose |
|---|---|
| `generator/src/enterprise_a/exterior.py` | M2 shell pass: `build_exterior()`, `Shell`, `EXTERIOR_PALETTE`, `text_pixels()`, feature builders |
| `generator/src/enterprise_a/ship.py` | M1 geometry unchanged; new `build_silhouette_parts()` returns the identical M1 world plus per-block part labels used by the shell pass |
| `generator/src/enterprise_a/starblock.py` | CLI: default now writes the M2 world into `build/starblock`; `--m1` still writes the plain M1 silhouette |
| `generator/tests/test_exterior.py` | 14 M2 tests: envelope, palette, air boundaries, each feature, registry pixels, symmetry, M1-part-helper equivalence |
| `tools/verify_m2.py` | Starts the headless server on `build/starblock`, runs **70** read-only RCON block assertions, scans the server log for block/palette parse errors, stops the server cleanly |
| `tools/render.py` | Chunky helper extended with `bottom`, `port`, `bow`, `iso-aft`, `iso-bow` views, exact perspective fit for quarter views and `--roll` |

## Design

`build_exterior()` starts from the M1 world and its part-label map. The shell pass only
re-skins **exposed** surface blocks (blocks with at least one air neighbour), carves one
shallow deflector bowl into the forward secondary-hull face, and hides `sea_lantern` glow
blocks one block behind glass.

- **No blocks are placed outside the M1 silhouette.** The pass only replaces existing M1
  blocks, including hidden blocks directly behind glass/panels that become `sea_lantern`
  glow; the bounding box stays `x[-152..152], y[0..70], z[-70..70]`.
- **Part-led plating:** the M1 part labels choose the surface treatment (saucer radial aztec
  rings, hull/neck/nacelle panel grids, pylon edge bands, dark keel strip, smooth metallic
  nacelle aft cap and bussard collar).
- **Mirror symmetry:** the pattern hashing folds Z to `|Z|` (and the saucer angle about the
  centreline) so every detail except the lettering and port/starboard nav colours is exactly
  symmetric under `Z → −Z`. `test_exterior.py` enforces this.
- **Lit panes:** `minecraft:pearlescent_froglight` is verified in 26.4.1 and renders as a
  warm-white glowing pane in Chunky; dark panes are black concrete.

### Palette (12 vanilla states, no block entities)

| Block | Count | Use |
|---|---:|---|
| `minecraft:white_concrete` | 182,308 | main pearl-white plating |
| `minecraft:light_gray_concrete` | 74,964 | secondary panels, frames, rims, domes |
| `minecraft:smooth_quartz` | 23,255 | aztec/panel accent plating |
| `minecraft:gray_concrete` | 4,586 | panel seams, ribs, keel strip, hatch |
| `minecraft:sea_lantern` | 1,068 | recessed glow behind glass, running/nav/sensor lights |
| `minecraft:black_concrete` | 701 | registry, dark window panes, bridge band, shuttlebay |
| `minecraft:blue_stained_glass` | 508 | deflector bowl, warp grilles |
| `minecraft:light_blue_stained_glass` | 434 | deflector inner bowl, lit grille centre row, lower dome |
| `minecraft:pearlescent_froglight` | 143 | lit window panes |
| `minecraft:red_stained_glass` | 67 | bussard rims, impulse vents, port nav light |
| `minecraft:orange_stained_glass` | 46 | bussard cores, impulse vents |
| `minecraft:lime_stained_glass` | 1 | starboard nav light |

### Features and anchor coordinates

| Feature | Location / construction |
|---|---|
| Deflector dish | Carved into the forward secondary-hull face at `X = 37`, centre `Y 17.5, Z 0`: `r ≤ 7.5` bowl up to 4 blocks deep (air at `(37,18,0)`, glow `sea_lantern` at `(33,18,0)`, blue/light-blue glass lining plus gray ribs), surrounded by a gray/light-gray housing ring on the `X = 37` face out to `r ≤ 9.3`. |
| Warp grilles | Inboard nacelle faces, `X −136..−17`, `Y 59..64` on both nacelles: gray/light-gray frame ribs with blue glass (`Y 60/63`) and light-blue glass (`Y 61/62`) over a hidden `sea_lantern` backing at `Z = ±45`. |
| Bussard caps | Nacelle bow faces at `X = −1`: **M4.1** blue/light-blue glass face inside a light-gray border (alternating by Z parity), backed by `sea_lantern` at `X = −2` (historical M2: red/orange glass; before/after in `renders/m4-compare-bussard.png`). |
| Impulse engines | Red/orange glass vent panels on the saucer's aft edge either side of the neck (`Y 53..54`, `Z ±13..±25`, 52 glass blocks) with `sea_lantern` glow one block inside. |
| Windows | Saucer rim band (`Y 53`, clustered panes every 4th slot), saucer top and underside accent rings, engineering-hull flank rows (`Y 18, 22`), dorsal-neck rows (`Y 37, 43`), and the bridge viewport band around the exposed dome at `Y 65` (dark panes with lit bow panes). |
| Registry `NCC-1701-A` | 5×7 pixel font, 118 glyph pixels, 59 columns: saucer underside forward of the lower dome (`X 90..148`, `Z −3..+3`, top glyph row at `+Z`, reads upright from below with the bow to the right) and both nacelle outer flanks (`X −110..−51`, `Y 58..64`, `Z ±56`), port flank mirrored in X so both sides read left-to-right. **M4.1:** the saucer-underside window/lab box `X 89..149, Z -4..4` is kept clear of non-registry windows (item 6). |
| Bridge / lower dome | Bridge dome body re-plated white/quartz with a light-gray sensor cap (`Y 69..70`); lower sensor dome gets a gray housing, `sea_lantern` eye and light-blue glass ring at `Y 39`, with backing glow at `Y 40`. |
| Shuttlebay | Dark hatch panels on the stern-facing secondary hull (`X ≤ −58`, `|Z| ≤ 3`, `Y 14..20`, with gray centre seam) framed by light-gray panels at the aft face. **M4.1** extends the interior hangar from `X = -53` to the hatch (`X = -73..-54`) with static doors. |
| Torpedo bay (M4.1) | Raised light-gray housing at the forward secondary-hull top `X 29..35, Z -4..4`, roof `Y 32 → 30`; two recessed forward-facing 2×2 tube mouths at `X = 35, Y 28..29, Z ±(2..3)` with black back wall and `sea_lantern` glow. |
| Hull smoothing slabs (M4.1) | `smooth_quartz_slab` / `smooth_stone_slab` bottom/top slabs on pylon, saucer and hull height steps; registry underside box and torpedo zone excluded; 0 asymmetric mirror pairs. |
| Navigation lights | Port red at `(82, 54, −70)`, starboard lime/green at `(82, 54, 70)` (both with hidden glow at `Z = ±69`), white bow light at `(152, 54, 0)`, white tail lights on both nacelle tips at `(−152, 61, ±49)`. |

### Intentional asymmetries

Only two things break exact `Z → −Z` mirror symmetry:

1. **Registry lettering** must read left-to-right on both nacelle flanks and on the saucer
   underside (the port nacelle text is mirrored in X).
2. **Port/starboard nav lights** are red on port (`−Z`) and lime/green on starboard (`+Z`).

`test_overall_z_symmetry_except_lettering_and_nav` checks every other block pair.

## Generated world

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"
& $py -m enterprise_a.starblock --m2   # M2 exterior-only world (M3+ made this a flag; --m2)
& $py -m enterprise_a.starblock --m1   # plain M1 silhouette
```

- Output: `build/starblock` (git-ignored, overwritten on each run)
- 288,081 blocks, 138 chunks, 4 regions on a fresh write
- Bounding box `x[-152..152], y[0..70], z[-70..70]` → **305 × 71 × 141**
- Materials as in the palette table above; spawn unchanged `(82, 72, 0)`

## Verification (2026-12-30)

- **Unit tests:** `& $py -m pytest generator/tests` → **35/35 passed**: 12 Anvil/world tests,
  the 9 M1 geometry tests (unchanged) and 14 M2 `test_exterior.py` tests.
- **Headless server / RCON:** `& $py tools/verify_m2.py` → **70/70 block assertions passed**
  on the official 26.4.1 server (loopback only, temporary `forceload`, clean stop), covering
  air boundaries, plating, deflector bowl/glow/housing, both warp grilles, both bussard caps,
  impulse vents and glow, windows, bridge band, registry pixels on saucer and both
  nacelles, nav/tail/bow lights, domes and shuttlebay. The server log contains no
  block/palette parse errors for any of the 12 states (including `pearlescent_froglight` and
  `lime_stained_glass`).
  `tools/verify_m1.py` remains the historical M1 gate and targets the `--m1` silhouette world.
- **Renders reviewed:** `tools/render.py` (Chunky, 16 spp for the standard set, 12 spp for
  close-ups) produced the final PNGs below; every image was inspected.

| Render | Command (from repo root) | Review |
|---|---|---|
| `renders/m2-side.png` (1200×520) | `--view side --bbox -152,0,-70,152,71,70` | Starboard profile: clean white hull, nacelle registry `NCC-1701-A` reads correctly, warp grille glow, rim windows, bridge dome, deflector/impulse detail visible; silhouette matches M1. |
| `renders/m2-port.png` (1200×520) | `--view port --bbox -152,0,-70,152,71,70` | Port profile: port registry also reads left-to-right, red port nav light, grille glow. |
| `renders/m2-top.png` (1200×600) | `--view top --bbox -152,0,-70,152,71,70` | Circular saucer plating + ring windows, clean pylons/nacelles, no stray blocks. |
| `renders/m2-bottom.png` (1200×640) | `--view bottom --roll 90 --bbox -152,0,-70,152,71,70` | Underside plan view with saucer `NCC-1701-A` upright and readable, lower dome glow, rim window ring. |
| `renders/m2-bow.png` (1000×600) | `--view bow --bbox -152,0,-70,152,71,70` | Head-on deflector dish glow, rim window ring, bridge dome. |
| `renders/m2-front.png` (1000×600) | `--view front --bbox -152,0,-70,152,71,70` | Stern view: nacelle tail caps, shuttlebay hatch, impulse vent glow. |
| `renders/m2-iso-bow.png` (1200×760) | `--view iso-bow --bbox -152,0,-70,152,71,70` | Bow-starboard quarter: overall refit read, aztec top, nacelle registry and grille strip. |
| `renders/m2-iso-aft.png` (1200×760) | `--view iso-aft --bbox -152,0,-70,152,71,70` | Aft-starboard quarter: grilles, registry, shuttlebay and impulse vents visible; no floating parts. |
| `renders/m2-deflector.png` (900×660) | `--pos 95 38 55 --target 31 18 0 --fov 42` | Close-up of the recessed blue/white glowing dish, housing ring and surrounding hull windows. |
| `renders/m2-nacelle.png` (1100×680) | `--pos 55 78 12 --target -25 62 49 --fov 48` | Close-up of bussard cap, warp grille strip and pylon junction. |
| `renders/m2-bridge.png` (1000×680) | `--pos 150 84 52 --target 82 64 0 --fov 34` | Bridge dome cap and dark viewport band with lit bow panes on the saucer top. |
| `renders/m2-stern.png` (1000×680) | `--pos -138 42 48 --target -62 17 0 --fov 42` | Shuttlebay hatch at the secondary-hull stern and saucer impulse vents. |
| `renders/m2-impulse.png` (1000×680) | `--pos -48 72 44 --target 17 53 16 --fov 36` | Impulse vent panels and neck/saucer junction close-up. |
| `renders/m2-registry-underside.png` (1100×500) | `--pos 119 -45 0 --target 119 45 0 --fov 40 --roll 90` | Close-up of the saucer-underside `NCC-1701-A` lettering; all glyphs intact and upright. |

## Known simplifications (intentional for M2)

- The M1 silhouette is still solid; M2 only changes surface blocks and one shallow deflector
  bowl. Interiors, decks and turbolift shafts are M3.
- Glow is built from stained glass over hidden `sea_lantern` blocks (vanilla, no mods or block
  entities); no custom models or emissive textures.
- The registry is a 5×7 block pixel font sized to read at render/screenshot distance, not a
  canon stroke font; on the curved saucer underside each pixel sits on the lowest hull block
  in its column.
- Aztec plating is a deterministic symmetric panel hash rather than a hand-authored decal
  layout; close-up it reads as blocky light/white panel variation, which is expected at
  1 block resolution.

## Next

**M3 (complete — see [`m3-interior.md`](m3-interior.md)):** hollow decks on the 4-block
floor-to-floor grid, corridors and turbolift shafts/stops, keeping the M2 exterior intact.
**M4:** rough signature rooms on the M3 deck grid. **M5:** turbolift datapack logic.
