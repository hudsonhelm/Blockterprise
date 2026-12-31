# M3 — Decks, corridors & turbolift shafts (Enterprise-A refit)

**Status:** complete 2026-12-30; extended in M4.1 (2026-12-31). Unit tests, headless-server
RCON assertions and all review renders pass on the final build.

> **M4.1 update (2026-12-31) — corridor walls & protected-set figure.** Review item 2 added
> walled corridors to `interior.py`: `corridor_wall_cells()` computes side-wall cells at
> `Z = 1` and `Z = -2` (plus end-cap cells at the run ends) for every deck except the bridge
> deck 62, leaving openings at shaft stops/doors, room doorways and the deck-14 branch
> connector. The M4 pass cuts room doorways into those walls. `build_shafts(world, protected)`
> was factored out and is re-run after rooms/stairs so shafts, yellow jambs/thresholds and
> stop markers always win. Current `--m3` world: **175,930 blocks**, 138 chunks, **17 states**
> (includes the M4.1 hull-smoothing slab states, corridor walls and livery-free exterior),
> ship bbox unchanged
> **305 × 71 × 141**, protected set **59,249** (recomputed after the M4.1 exterior revisions
> and livery removal; 0 protected blocks changed by rooms). `tools/verify_m3.py` now runs **1,190/1,190**
> assertions and passes (shared log scan ignores only the known OSHI Win32 `0x00000057 (87)`
> exception; other exceptions still fail). The tables below remain the historical M3 record;
> the M4 corridor render is `renders/m4-corridor-wall.png` (the old `m3-*.png` renders were
> captured before side walls were added).

M3 is the first interior pass on top of the unchanged **M2 exterior shell**
([`m2-exterior.md`](m2-exterior.md)): a global **4-block deck grid** (16 decks, floor slabs at
`Y = 2, 6, ..., 62`), placeholder deck shells (1-block slab + 3 clear blocks), 2-wide corridors
with floor markers and ceiling lights, and **two vertical turbolift shafts** with marked stops
on every deck they serve. The envelope stays exactly **305 × 71 × 141** and every exposed M2
surface block and hidden glow/glass block is unchanged. Rough signature rooms are M4 and the
turbolift datapack logic is M5.

## Files

| File | Purpose |
|---|---|
| `generator/src/enterprise_a/interior.py` | M3 interior pass: `build_interior()`, `Shaft`, `SHAFTS` (`SHAFT_TRUNK`, `SHAFT_SAUCER`), `DECK_LEVELS`, `INTERIOR_PALETTE`, `compute_protected()`, `compute_deck_footprints()`, `compute_corridors()`; **M4.1 adds** `corridor_wall_cells()` and `build_shafts()` |
| `generator/src/enterprise_a/exterior.py` | M2 shell unchanged; only `AIR` re-exported in `__all__` for `interior.py` |
| `generator/src/enterprise_a/starblock.py` | CLI: default now writes the **M3** world into `build/starblock`; new `--m2` writes the exterior-only M2 world (historical `verify_m2.py` target); `--m1` still writes the plain M1 silhouette |
| `generator/tests/test_interior.py` | 13 M3 tests: envelope, M2 surface/glow preservation, deck shells, corridors, shafts, stop markers, part scope |
| `tools/verify_m3.py` | Starts the headless server on `build/starblock`, runs **1,188** read-only RCON assertions (67 unchanged M2 exterior probes + M3 deck/corridor/shaft checks), scans the server log for block/palette parse errors, stops the server cleanly |
| `renders/m3-*.png` | 6 interior review renders (see table below) |

## Design

`build_interior()` starts from `build_exterior()` and the M1 part-label map from
`build_silhouette_parts()`.

### Exterior protection

- **Protected set (60,245 blocks):** every M2 block with at least one air neighbour (exposed
  skin) **plus** every M2 block in a decorative state (`sea_lantern`, `pearlescent_froglight`
  and all blue/light-blue/red/orange/lime stained glass), which covers hidden glow blocks one
  block behind glass (deflector, warp grilles, bussards, impulse vents, nav lights).
- M3 only replaces existing M2 blocks, so `set(m3) <= set(m2)`: nothing is placed into the
  deflector bowl or any exterior air. A test and `verify_m3.py` confirm **0** protected blocks
  changed; because every M2 block touching exterior air stays solid, the hull remains sealed.
- Nacelles and pylons stay solid (`CARVE_PARTS = saucer, hull, neck, bridge`); the lower sensor
  dome is untouched.

### Deck grid and footprints

- Global grid: **4 blocks floor-to-floor** = 1 floor slab (`Y = f`) + 3 clear blocks
  (`f+1..f+3`) + next slab / hull cap (`f+4`). **16 decks** at `f = 2, 6, 10, ..., 62`.
- A column `(x, z)` belongs to deck `f` only when the original M2 solid spans all five layers
  `f..f+4` in carvable parts and none of the three clear layers `f+1..f+3` is protected.
- Carving sets `f+1..f+3` to air. The floor (`f`) and ceiling (`f+4`) become
  `minecraft:smooth_quartz`, except on protected cells which keep their M2 block (for example
  the exterior keel skin at deck 2 and the saucer underside skin at deck 50).
- Every column of every footprint, plus every shaft, corridor and stop described below, is
  generated deterministically from the M2 world and M1 parts map.

### Turbolift shafts and stops

Both shafts have a **2×2 clear interior**, a sealed 1-block wall ring (4×4 outer footprint,
`light_gray_concrete` where not protected), a continuous open air column through every deck
slab, a closed bottom at the first stop, and a `gray_concrete` cap at `last_floor + 4`.
Every stop has a **2-wide × 2-high doorway**, a `sea_lantern` lintel at `y = f+3`, yellow
`concrete` door jamb columns on both sides of the opening, and a yellow threshold strip in
the deck floor just outside the doorway (protected cells keep M2 blocks).

| Shaft | Interior (X, Z) | Wall ring (X, Z) | Air column Y | Door wall / direction | Threshold X | Stops (floors) |
|---|---|---|---|---|---|---|
| **Trunk** (`SHAFT_TRUNK`) | `16..17, -1..0` | `15..18, -2..1` | `3..53` (bottom `Y=2` closed) | `X = 18` (+X) | `19` | 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50 (**13**) |
| **Saucer / bridge** (`SHAFT_SAUCER`) | `81..82, -1..0` | `80..83, -2..1` | `43..65` (bottom `Y=42` closed) | `X = 80` (−X) | `79` | 42, 46, 50, 54, 58, 62 (**6**) |

- **19 stops total.** At `f=2` the trunk bottom closure and thresholds `(19, 2, -1/0)` are
  protected exterior keel skin, so they stay white concrete; the saucer shaft bottom cells at
  `Y=42` are yellow concrete.
- Yellow door-frame / threshold blocks: **116** = trunk jambs 52 + trunk thresholds 24 +
  saucer jambs 24 + saucer thresholds 12 + saucer bottom floor 4.
- The trunk shaft runs through the secondary hull and neck into the saucer hub; the saucer
  shaft is centred on `(82, 0)` and continues up to the bridge deck shell (floor 62).

### Corridors and lights

- On every deck a 2-wide (`Z = -1, 0`) X-aligned corridor strip starts at each shaft stop
  threshold and extends across that deck's contiguous footprint run in the door direction
  (trunk: `+X`; saucer: `−X`).
- On deck 50 the two corridors meet, forming a single spine **`X = 19..79`** that connects both
  shafts. On decks 42 and 46 the neck/hull and saucer footprint components are disconnected,
  giving two separate runs per deck.
- Floor tiles become `gray_concrete` on non-protected cells (deck 2's corridor floor is all
  protected keel skin and stays white concrete).
- Ceiling lights are `sea_lantern` in the `y = f+4` slab, every 4 blocks along each run,
  alternating between `Z = -1` and `Z = 0`; a light is skipped where the slab cell is
  protected, and a saucer-shaft threshold marker wins where it shares `(79, 50, -1)` with a
  light cell. Because the slab is shared, wherever two decks' corridors stack the same
  `sea_lantern` tile also reads as a lit floor tile of the deck above (clearly visible on
  deck 50 over deck 46).
- **115** `sea_lantern` blocks are added in total: **77** corridor ceiling lights (applied
  count) + **38** doorway lintels (19 stops × 2).

### Deck table

Footprint cells are the carved `(x, z)` columns; corridor counts are non-protected floor
markers applied (`gray` / `yellow` thresholds) and corridor ceiling lights actually applied.

| Floor Y | Part region | Cells | X extent | Z extent | Corridor X runs | Markers gray / yellow | Lights |
|---:|---|---:|---|---|---|---|---:|
| 2 | hull | 475 | −16..22 | ±9 | 19..21 | 0 / 0 (floor all protected) | 1 |
| 6 | hull | 1,423 | −35..33 | ±12 | 19..33 | 24 / 2 | 4 |
| 10 | hull | 1,951 | −43..35 | ±14 | 19..32 | 23 / 2 | 3 |
| 14 | hull | 2,490 | −66..36 | ±15 | 19..31 | 21 / 2 | 3 |
| 18 | hull | 2,599 | −71..36 | ±15 | 19..31 | 21 / 2 | 3 |
| 22 | hull | 2,107 | −68..35 | ±13 | 19..33 | 24 / 2 | 4 |
| 26 | hull | 1,078 | −35..30 | ±10 | 19..30 | 19 / 2 | 2 (1 protected skip) |
| 30 | hull + neck | 680 | −10..27 | ±10 | 19..27 | 14 / 2 | 2 |
| 34 | neck | 630 | −4..31 | ±10 | 19..31 | 19 / 2 | 3 |
| 38 | neck | 565 | 0..36 | ±8 | 19..36 | 29 / 2 | 4 |
| 42 | neck + saucer | 959 | 4..93 | ±11 | 19..43, 71..79 | 44 / 4 | 8 |
| 46 | neck + saucer | 1,953 | 9..103 | ±21 | 19..49, 61..79 | 78 / 4 | 12 (1 threshold overrides a light) |
| 50 | saucer | 14,636 | 13..150 | ±68 | **19..79** (connects both shafts) | 106 / 4 | 15 |
| 54 | saucer | 5,065 | 42..122 | ±40 | 42..79 | 65 / 2 | 8 (1 protected skip) |
| 58 | saucer | 1,701 | 59..105 | ±23 | 59..79 | 35 / 2 | 4 (1 protected skip) |
| 62 | bridge | 241 | 74..90 | ±8 | 74..79 | 9 / 2 | 1 |

### Palette (13 vanilla states, no block entities)

M3 reuses the M2 palette and adds only `minecraft:yellow_concrete` for stop frames, thresholds
and the saucer shaft bottom seal. Total M3 blocks: **172,962**; 115,119 M2 interior blocks
became air and the remaining blocks were re-shaped in place. The black concrete, all stained
glass states and `pearlescent_froglight` keep their exact M2 counts; the hull materials
(`white_concrete`, `light_gray_concrete`, `smooth_quartz`, `gray_concrete`) and `sea_lantern`
change as shown below.

| Block | M3 count | M3 use |
|---|---:|---|
| `minecraft:white_concrete` | 86,384 | remaining exterior plating (was 182,308 in M2) |
| `minecraft:smooth_quartz` | 64,564 | deck floor/ceiling slabs (41,309 added) + retained exterior aztec |
| `minecraft:light_gray_concrete` | 13,690 | sealed shaft walls + retained exterior frames/detail (was 74,964) |
| `minecraft:gray_concrete` | 5,125 | 531 corridor floor markers + 8 shaft caps + retained exterior (was 4,586) |
| `minecraft:sea_lantern` | 1,183 | 77 corridor ceiling lights + 38 stop lintels + retained exterior glow/lights (was 1,068) |
| `minecraft:yellow_concrete` | 116 | 76 door jambs, 36 thresholds, 4 saucer shaft bottom cells |
| `minecraft:black_concrete` | 701 | unchanged M2 registry/windows/hatch |
| `minecraft:blue_stained_glass` | 508 | unchanged M2 |
| `minecraft:light_blue_stained_glass` | 434 | unchanged M2 |
| `minecraft:pearlescent_froglight` | 143 | unchanged M2 lit window panes |
| `minecraft:red_stained_glass` | 67 | unchanged M2 |
| `minecraft:orange_stained_glass` | 46 | unchanged M2 |
| `minecraft:lime_stained_glass` | 1 | unchanged M2 |

## Generated world

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"
& $py -m enterprise_a.starblock        # M3 interior world (default)
& $py -m enterprise_a.starblock --m2   # M2 exterior shell only
& $py -m enterprise_a.starblock --m1   # plain M1 silhouette
```

- Output: `build/starblock` (git-ignored, overwritten on each run)
- 172,962 blocks, 138 chunks, 4 regions on a fresh write
- Bounding box `x[-152..152], y[0..70], z[-70..70]` → **305 × 71 × 141**
- Spawn unchanged `(82, 72, 0)`

## Verification (2026-12-30)

- **Unit tests:** `& $py -m pytest generator/tests` → **48/48 passed**: the 12 Anvil/world
  tests, the 9 M1 geometry tests, the 14 M2 exterior tests (all unchanged) and 13 M3
  `test_interior.py` tests. M3 tests assert the envelope, `set(m3) <= set(m2)`, zero protected
  blocks changed, the palette delta (`yellow_concrete` only), 16 four-block decks with 3 clear
  layers and solid slabs, walkable corridors (solid floor and 3 clear blocks on both rows),
  the deck-50 shaft-to-shaft corridor, continuous sealed 2×2 shaft columns, and all 19 stops
  with 2×2 doorways, lit lintels, yellow jambs and thresholds.
- **Headless server / RCON:** `& $py tools/verify_m3.py` → **1,188/1,188 assertions passed**
  on the official 26.4.1 server (loopback only, temporary `forceload`, clean stop):
  - **67 M2 exterior regression probes** — the 70 original `verify_m2.py` checks minus the 3
    that changed as designed (`(82,54,0)`, `(82,56,40)`, `(36,17,8)`), which were hidden
    interior blocks rather than exposed skin.
  - **16 deck shells** × 5 probes: quartz floor, air at `+1/+2/+3`, solid ceiling `+4`.
  - **Corridors:** for every segment endpoint and midpoint on both centre rows, floor solid
    and feet/head/top air; one floor marker and one ceiling `sea_lantern` per deck.
  - **Shafts:** every `(x, y, z)` of both 2×2 air columns from first to last air layer, bottom
    closures, top caps, every stop's 2×2 doorway air, lit lintel, yellow jamb frame columns,
    yellow threshold (white concrete on protected floor 2) and a sealed wall probe on the
    wall opposite the doorway at every stop.
  - Server log contains no block/palette parse errors; `minecraft:yellow_concrete` loads and
    renders correctly in 26.4.1.
  - `--m2` mode regenerates the M2 exterior-only world so the historical `tools/verify_m2.py`
    gate (70 assertions) still has its original target; `tools/verify_m1.py` remains the M1
    gate on `--m1`.

### Renders reviewed

All images were produced with `tools/render.py` (Chunky 2.5.0 snapshot, 26.4.1 resources) from
explicit interior camera positions and inspected.

| Render | Command (from repo root) | Review |
|---|---|---|
| `renders/m3-corridor-deck50.png` (800×500, 96 spp) | `--pos 22 52.6 0 --target 79 52.3 0 --fov 72` | Deck 50 main spine corridor from just outside the trunk shaft toward the saucer shaft (61-block run): floor and ceiling `sea_lantern` guide tiles alternating rows recede to the vanishing point, 3 clear blocks of headroom, no obstructions. |
| `renders/m3-trunk-door-deck22.png` (800×500, 64 spp) | `--pos 24 24.6 -0.5 --target 18 24.0 -0.5 --fov 70` | Trunk shaft stop on deck 22: yellow jamb columns, yellow threshold strip, 2-wide × 2-high doorway into the gray shaft interior, glowing `sea_lantern` lintel; lit floor/ceiling tiles in the corridor. |
| `renders/m3-saucer-door-deck54.png` (800×500, 64 spp) | `--pos 62 56.6 -0.5 --target 80 56.2 -0.5 --fov 72` | Deck 54 saucer corridor looking toward the saucer shaft stop at `X = 80`: repeating floor/ceiling light rhythm and the yellow-framed, lit-lintel doorway at the far end. |
| `renders/m3-bridge-door-deck62.png` (800×500, 64 spp) | `--pos 75.5 64.6 -0.5 --target 80 64.2 -0.5 --fov 72` | Bridge deck shell (floor 62) inside the bridge dome: deck corridor, yellow door frame, lit lintel and threshold, with the protected M2 bridge viewport glow visible to either side. |
| `renders/m3-shaft-trunk-column.png` (600×600, 64 spp) | `--pos 17.2 5.5 -0.4 --target 17.0 45 0.0 --fov 85` | Looking straight up the 2×2 trunk shaft: repeated glowing lintels and yellow frames recede up the sealed column toward the top cap; column is continuous and unobstructed. |
| `renders/m3-deck50-shell.png` (800×500, 96 spp) | `--pos 36 52.6 4 --target 54 52.2 -0.5 --fov 74` | Wide side view across the hollowed deck 50 saucer shell: dark open placeholder volume with quartz slab floor/ceiling and the lit corridor strip leading to the saucer shaft doorway (scale of the unpartitioned shell). |

## Known simplifications (intentional for M3)

- Placeholder deck shells are empty open volumes (no bulkheads, rooms or furniture); rough
  signature rooms are M4.
- Corridors are only the 2-wide X-aligned strips (`Z = -1, 0`) from each stop to the local
  footprint run edge; there are no cross corridors, doors or windows yet.
- Only the two turbolift shafts are cut through decks; nacelles and pylons remain solid, and
  no turbolift car, call button or datapack movement logic exists yet (M5).
- Several slab, floor and corridor-light cells fall on protected exterior skin and keep their
  M2 block: deck 2 corridor floor is white concrete, trunk stop 2 floor/thresholds stay white,
  and three corridor light positions (decks 26, 54, 58) are skipped.
- Corridor lighting is block-based (`sea_lantern` in the shared slab); where corridors stack
  the same block lights both the deck below and the deck above.
- Deck 62 is a 241-cell shell inside the bridge dome; the finished bridge is part of M4.

## Next

**M4 — rough signature rooms** on the M3 deck grid and corridors (bridge, engineering,
transporter, medbay, crew quarters, recreation, etc.), followed by **M5 — turbolift datapack
logic** in vanilla Java.
