# M4 — Rough signature rooms (Enterprise-A refit)

**Status:** complete 2026-12-30; **M4.1 review-fix pass complete 2026-12-31**. Unit
tests, headless-server RCON assertions and all review renders pass on the final build.
*Note:* the M5 follow-up (2026-12-31) supersedes the terrain dimensions and floor-number
labels recorded below — current land is 20,000 × 20,000 (prebuilt patch `X -256..255`,
`Z -176..175`), and floor glyphs show sequential `1`..`15` / bridge `BR`. See `README.md`,
`docs/coordinates.md` and `docs/m5-turbolift.md` for current state; the M4.1 numbers here
remain the historical M4.1 record.

> **M4.1 update (2026-12-31) — current state and superseding record.** The sections below
> from `M4 builds...` to `Known simplifications` are the **historical M4 record at commit
> `552622b`** (174,647 blocks, 20 states, 60,245 protected, 80 tests, 1,819 RCON probes);
> they are kept for history. Current default `build/starblock` is **M4.1**:
>
> - **World:** **1,027,798** blocks = **166,773 ship blocks** in the unchanged ship envelope
>   **305 × 71 × 141** (`x[-152..152], y[0..70], z[-70..70]`) + **861,025 terrain blocks**
>   (grass `Y=-20` 172,205; dirt `Y -21..-23` 516,615; stone `Y=-24` 172,205; columns
>   `X -252..252, Z -170..170`, 100 blocks past the ship footprint each side), 704 chunks,
>   4 regions, **41 vanilla states**, no block entities; whole-world bbox
>   `x[-252..252], y[-24..70], z[-170..170]` = 505 × 95 × 341.
>   Protected M2 set recomputed to **59,249**; 0 protected M2 blocks altered by M3/M4/M4.1
>   interiors. Historical M4 counts in the palette table below are superseded by these
>   current counts: `white_concrete` 71,389; `smooth_quartz` 61,873; `light_gray_concrete`
>   14,405; `gray_concrete` 6,935; `smooth_quartz_slab` 3,288 bottom + 2,920 top;
>   `sea_lantern` 1,368; `black_concrete` 670; `smooth_stone_slab` 934 top + 588 bottom;
>   `light_blue_stained_glass` 526; `blue_stained_glass` 526; `pearlescent_froglight` 531;
>   `yellow_concrete` 321; `iron_block` 128; `quartz_stairs` 61 east + 5 north + 5 south +
>   3 west; `blue_concrete` 47; `blue_carpet` 43; `cyan_concrete` 31; `orange_stained_glass`
>   30; `dark_oak_trapdoor` 56 across states; `red_stained_glass` 23; `light_blue_concrete`
>   14; `red_concrete` 14; `dark_oak_slab` 16; `bookshelf` 12; `oak_button` 9;
>   `gold_block` 1; `lime_stained_glass` 1.
> - **M4.1 features and anchors:** raised torpedo bay (exterior); corridor side walls/end
>   caps (`interior.py`, `Z=1`/`Z=-2`, openings at stops/rooms/connector); dense flush
>   `pearlescent_froglight` interior lighting (light >= 8 every reachable cell); enlarged
>   irregular main engineering `X 18..35, Z 1..13` (123 interior cells; warp core
>   `X 27..29, Z 6..8`, catwalk/railing, console bank) with partial-block furniture across
>   all rooms; circular six-pad transporter centre `(50,7)`, pads
>   `{(50,4),(53,6),(53,9),(50,11),(47,9),(47,6)}`, emitters
>   `{(54,8),(52,11),(48,11),(46,8),(48,4),(52,4)}`; bridge heightening/open centre ceiling
>   (`y66 r2<=20`, `y67 r2<=16`, `y68 r2<=9`, skipping protected skin and shaft cap),
>   apex lantern `(82,69,0)`, curved perimeter stations, split helm/nav at `X=88`,
>   7-wide viewscreen at `X=90`, turbolift alcove with top-slab header, flush ceiling
>   lights; shuttlebay extended to `X=-73` (static hatch doors, stepped floor at `Y=15`);
>   **livery lettering removed** (post-review user request): the saucer underside and both
>   nacelle outer flanks are continuous aztec plating, so the old saucer-underside exclusion
>   box no longer exists and normal ring windows/smoothing slabs resume there; nacelle
>   superellipse 2.4 and blue
>   bussards; hull smoothing slabs on pylon/saucer/hull (mirror-symmetric, torpedo zone
>   excluded); 3×3 floor numbers with white backing at all 19 stops (wall
>   signs mirrored on `Z=1`; bridge floor panel `X 75..81, Z 2..4, Y=62`); 15 temporary stair
>   flights (2->6 `X 14..17, Z=2`; trunk 6->50 `X 20..23, Z=-3`; saucer 50->62
>   `X 75..78, Z=-3`); hollow lit teleport-only nacelle interiors `X -147..-6, Y 59..62,
>   Z ±45..55` (ceiling raised one cube at user request) with `sea_lantern` lamps at
>   `Y=63`; terrain platform at `Y=-20..-24` extending 100 blocks past the ship footprint in
>   all directions (`TERRAIN_MARGIN = 100`; enlarged post-review).
> - **Current files/tests/gates:** `rooms.py` (all room builders, bridge, floor numbers,
>   terrain, stairs, nacelles, floor numbers), `interior.py` (corridor walls, lights,
>   shafts), `exterior.py`/`ship.py` (items 1/8/9/10 + livery removal), `anvil.py`
>   (5-bit-packed 26.4.1
>   chunk storage fix allowing 41-state palettes and Y down to -64), tests
>   `test_anvil.py` 13, `test_ship.py` 9, `test_exterior.py` 15, `test_interior.py` 13,
>   `test_rooms.py` 38, `test_verify_logs.py` 4 = **92 passed**. Server gates:
>   `verify_m4.py` **2,191/2,191**, historical `verify_m3.py` **1,190/1,190** on `--m3`,
>   `verify_m2.py` **72/72** on `--m2`, `verify_m1.py` **25/25** on `--m1`; no block/palette
>   log errors. The `oshi...0x00000057 (87)` log line is ignored only by shared log filter.
> - **Current renders:** M4.1 interior/exterior review set is `renders/m4-*.png`
>   (`m4-bridge`, `m4-bridge-dome`, `m4-floor-number-{bridge,trunk,saucer}`,
>   `m4-transporter`, `m4-sickbay`, `m4-crew-quarters`, `m4-cargo-bay`,
>   `m4-engineering-{lower,catwalk}`, `m4-ready-room`, `m4-conference-room`,
>   `m4-corridor-wall`, `m4-branch-corridor`, `m4-stairs-{deck2,trunk,saucer}`,
>   `m4-shuttlebay`, `m4-shuttlebay-aft`, `m4-shuttlebay-hatch`, `m4-nacelle-interior`
>   (re-rendered with taller ceiling), updated livery-free exterior/nacelle/underside views,
>   torpedo and full-platform terrain overview) plus historical before/after `m4-before-*.png` /
>   `m4-compare-*.png` captured before the livery removal, with the cited FSD and
>   Roddenberry Archive references. Review notes,
>   remaining defects, defaults and skips are in
>   [`m4-review-fixes.md`](m4-review-fixes.md). Old `m2-*`/`m3-*` renders predate M4.1.

M4 builds the first pass of recognisable **signature rooms** on the M3 deck grid
([`m3-interior.md`](m3-interior.md)) while leaving the **M2 exterior shell**
([`m2-exterior.md`](m2-exterior.md)) untouched. Every shortlist room is roughed out, lit
and walkable from the existing M3 corridors: bridge, ready room, conference/briefing room,
transporter room, sickbay, sample crew quarters, main engineering, shuttlebay and cargo bay.
The envelope stays exactly **305 × 71 × 141**; all 60,245 protected M2 exterior blocks are
unchanged and no block is placed outside the M2 occupied volume.

## Files

| File | Purpose |
|---|---|
| `generator/src/enterprise_a/rooms.py` | M4 pass: `RoomSpec`/`DoorSpec`/`ROOMS`, `ROOMS_PALETTE`, per-room builders, `build_rooms_context()` and `build_rooms()` |
| `generator/src/enterprise_a/interior.py` | M3 pass, refactored to expose `build_interior_context()` returning `(world, protected, footprints, corridors)`; `build_interior()` output is unchanged |
| `generator/src/enterprise_a/starblock.py` | CLI: default now writes the **M4** world into `build/starblock`; new `--m3` writes the M3 interior world (historical `verify_m3.py` target); `--m2` and `--m1` unchanged |
| `generator/tests/test_rooms.py` | 32 M4 test cases (22 test functions, including parametrised room-shell and walkability cases) |
| `generator/tests/test_interior.py` | M3 tests unchanged and still pass against `build_interior()` |
| `tools/verify_m4.py` | Starts the headless server on `build/starblock`, runs **1,819** read-only RCON assertions, scans the server log for block/palette parse errors, stops the server cleanly |
| `renders/m4-*.png` | 10 interior review renders (see table below) |

## Design

### Layering and protection

- `build_rooms_context()` calls `build_interior_context()` to get the M3 world, the protected
  M2 set, the deck footprints and the corridor manifest, then adds the M4 rooms in place.
- M4 only replaces blocks already inside the M2 occupied volume (`set(m4) <= set(m2)`), and
  never modifies a protected M2 cell or a protected floor tile. Protected floor cells inside a
  room rectangle simply stay their M2 state (for example transporter/sickbay perimeter and
  cargo/shuttlebay skin-floor tiles).
- All M3 corridors and both turbolift shafts are preserved cell-for-cell: solid room floors,
  three clear layers in corridors, air in the 2×2 shaft columns, all 19 stop doorways, lit
  lintels, yellow jambs and thresholds. The bridge floor repaint only recolours plain
  `smooth_quartz` deck tiles, so the M3 corridor light `(77,62,-1)`, the saucer thresholds
  `(79,62,-1/0)` and the shaft wall ring remain M3 states.
- Every block is a plain vanilla full-cube state (no block entities). M4 adds seven states
  to the palette: `red_concrete`, `blue_concrete`, `light_blue_concrete`, `cyan_concrete`,
  `iron_block`, `gold_block` and `bookshelf`, alongside existing quartz, concrete, glass and
  glow blocks.

### Room shells and doors

Rectangular rooms use a 1-block perimeter wall ring on the **outer** rectangle with a
three-layer wall treatment (gray dado at `f+1`, white field at `f+2`, light-gray trim at
`f+3`), replacing the M3 clear cell and keeping the room interior open. Each doorway is a
**2-wide × 2-high** opening cut through the corridor-side wall with a `sea_lantern` lintel at
`f+3`, yellow `concrete` jamb columns on both sides and a yellow threshold in the deck floor.
The bridge keeps the existing rounded bridge-dome shell and does not cut a new door (it is
reached through the M3 saucer shaft stop on deck 62).

| Room | Floor(s) | Outer `(x0,z0,x1,z1)` | Interior `(x0,z0,x1,z1)` | Doorway(s) |
|---|---|---|---|---|
| **Bridge** | 62 | `74,-8..90,8` | rounded dome shell | M3 saucer shaft stop, `X = 79` |
| **Transporter room** | 50 | `43,1..57,14` | `44,2..56,13` | Z-wall `Z = 1`, X `49..50` |
| **Sickbay** | 50 | `43,-14..57,-2` | `44,-13..56,-3` | Z-wall `Z = -2`, X `49..50` |
| **Crew quarters** | 50 | `59,1..73,11` | `60,2..72,10` | Z-wall `Z = 1`, X `65..66` |
| **Cargo bay** | 10 | `19,1..30,11` | `20,2..29,10` | Z-wall `Z = 1`, X `24..25` |
| **Ready room** | 58 | `62,-11..74,-2` | `63,-10..73,-3` | Z-wall `Z = -2`, X `67..68` |
| **Conference / briefing** | 58 | `63,1..77,13` | `64,2..76,12` | Z-wall `Z = 1`, X `69..70` |
| **Main engineering** | 18, 22 | `18,1..26,11` | `19,2..25,10` | Z-wall `Z = 1`, X `21..22` on both levels |
| **Shuttlebay** | 14, 18 | `-53,-8..-37,8` | `-52,-7..-38,7` | X-wall `X = -37`, Z `2..3` (deck 14) |

### Room contents

| Room | Rough-out contents |
|---|---|
| **Bridge** | Dark-gray bridge floor with red command zone; gold-framed captain's chair with red back and gray armrests; helm console with light-blue/sea-lantern display; black-framed main viewscreen with glowing centre; wing consoles at `Z = ±5`, aft consoles at `Z = ±4`; ceiling `sea_lantern` lights; clear walking route around the shaft wall ring. |
| **Transporter room** | 5×5 landing pad with yellow border, cyan pad field and central glow, four emitter posts with `sea_lantern` heads; operator console with blue/black display and glowing centre; wall light strips; six ceiling lights. |
| **Sickbay** | Light-blue central aisle; three biobeds along the aft wall with blue pillows, white sheets and black-framed wall monitors; chief medical console; supply cabinets; ceiling lights. |
| **Crew quarters** | Blue rug; two two-high bunk units (iron frames, white sheets, blue blankets); desk with terminal; four locker columns; warm lit aft viewport panel; ceiling lights. |
| **Cargo bay** | Hazard-striped yellow floor border; stacked gray/iron crates and a yellow-topped container; industrial ceiling lights. |
| **Ready room** | Desk with glowing terminal; captain's chair; bookcase wall with central display; warm lit viewport panel; couch; ceiling lights. |
| **Conference / briefing room** | Long conference table with quartz/blue/glowing display insets; ten blue chairs; large black-framed wall display; central ceiling light plus four corner lights. |
| **Main engineering** | Two levels around a 3×3 blue-glowing `sea_lantern`/light-blue/iron warp core spanning both decks; lower hazard ring and console bank; upper `iron_block` catwalk ring around open slots with light-blue glass railing; inset upper wall display; wall sconces; doors on both levels. The shaft corner column at `(18,*,1)` keeps its M3 state. |
| **Shuttlebay** | Two-deck-high hangar (`Y = 15..21`): gray/white/light-gray wall bands with black/yellow hazard band; light-gray floor with a yellow-bordered gray landing pad; rough shuttlecraft with gray/white hull, blue windshield and side windows, side pods, glowing rear and landing skids; nine ceiling lights. Reached by the new deck-14 branch corridor. |
| **Branch corridor (deck 14)** | 2-wide floor strip `X = -37..20`, `Z = 2..3`, plus connector `(19..20, Z = 1)` joining the existing M3 corridor at `Z = 0/-1`; gray floor, ceiling lights alternating rows every four blocks, skipping the main-engineering footprint; ends at the shuttlebay doorway. |

### Palette (20 vanilla states, no block entities)

M4 reuses the M3 palette and adds the seven plain full-cube states listed above. Total M4
blocks: **174,647** (up 1,685 from M3's 172,962); chunks remain **138**. No protected M2
block changed.

| Block | M4 count | M3 count | M4 use |
|---|---:|---:|---|
| `minecraft:white_concrete` | 86,774 | 86,384 | exterior plating + room walls/furniture |
| `minecraft:smooth_quartz` | 63,022 | 64,564 | deck slabs, exterior aztec, room tables |
| `minecraft:light_gray_concrete` | 14,520 | 13,690 | exterior frames, walls, shuttlebay floor/pods |
| `minecraft:gray_concrete` | 6,343 | 5,125 | corridors, walls, consoles, crates, shuttle hull |
| `minecraft:sea_lantern` | 1,318 | 1,183 | corridor/room lights, displays, warp core, emitters |
| `minecraft:black_concrete` | 810 | 701 | registry/windows, room displays, monitors |
| `minecraft:blue_stained_glass` | 514 | 508 | exterior glass |
| `minecraft:light_blue_stained_glass` | 514 | 434 | exterior glass |
| `minecraft:yellow_concrete` | 308 | 116 | stop markers, thresholds, hazard/pad borders, skids |
| `minecraft:pearlescent_froglight` | 162 | 143 | exterior lit panes |
| `minecraft:blue_concrete` | 105 | — | chairs, bunks, sickbay pillows, couch, shuttle pods |
| `minecraft:iron_block` | 92 | — | catwalk, bunk frames, crates/container |
| `minecraft:red_stained_glass` | 67 | 67 | exterior glass |
| `minecraft:orange_stained_glass` | 46 | 46 | exterior glass |
| `minecraft:red_concrete` | 16 | — | bridge command zone, captain chair back |
| `minecraft:light_blue_concrete` | 14 | — | sickbay aisle, railing, console/display accents |
| `minecraft:bookshelf` | 12 | — | ready-room bookcase wall |
| `minecraft:cyan_concrete` | 8 | — | transporter pad field |
| `minecraft:gold_block` | 1 | — | captain's chair seat |
| `minecraft:lime_stained_glass` | 1 | 1 | starboard nav light |

## Generated world

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"
& $py -m enterprise_a.starblock        # M4 world with rooms (default)
& $py -m enterprise_a.starblock --m3   # M3 interior world (no rooms; historical verify_m3.py target)
& $py -m enterprise_a.starblock --m2   # M2 exterior shell only
& $py -m enterprise_a.starblock --m1   # plain M1 silhouette
```

- Output: `build/starblock` (git-ignored, overwritten on each run)
- 174,647 blocks, 138 chunks, 4 regions on a fresh write
- Bounding box `x[-152..152], y[0..70], z[-70..70]` → **305 × 71 × 141**
- Spawn unchanged `(82, 72, 0)`

## Verification (2026-12-30)

- **Unit tests:** `& $py -m pytest generator/tests` → **80/80 passed**: 12 Anvil/world +
  9 M1 geometry + 14 M2 exterior + 13 M3 interior + **32 M4 room tests**, with all earlier
  suites unchanged and passing. The M4 tests assert the envelope, unchanged protected M2
  blocks, `set(m4) <= set(m2)`, the exact M4 palette delta, preserved M3 corridors and shafts,
  room-rectangle fit inside deck footprints, enclosed walls with open 2×2 doorways and lit
  lintels, preserved protected floor tiles, room-specific anchor blocks, BFS walkability from
  each doorway through all single-floor rooms, bridge and engineering levels, shuttlebay
  around the shuttle, and the corridor-to-hangar branch route.
- **Headless server / RCON:** `& $py tools/verify_m4.py` → **1,819/1,819 assertions passed**
  on the official 26.4.1 server (loopback only, temporary `forceload`, clean stop):
  - 1,157 retained probes from the M3 gate — **67 M2 exterior regression probes** plus M3
    deck/corridor/shaft checks — with only the 31 deck-62 placeholder-shell probes replaced by
    bridge checks.
  - **662 new M4 probes** covering every room doorway, wall, floor, console, display,
    furniture anchor, light, glass railing, warp core, shuttle block, hangar band, pad marking
    and branch corridor cell.
  - Server log contains no block/palette parse errors; all 20 states load in 26.4.1.
- **Historical gate:** `& $py -m enterprise_a.starblock --m3` then
  `& $py tools/verify_m3.py` still passes **1,188/1,188** assertions; the default M4 world was
  regenerated afterwards. `tools/verify_m2.py` and `tools/verify_m1.py` keep their `--m2` and
  `--m1` targets.

### Renders reviewed

All images were produced with `tools/render.py` (Chunky 2.5.0 snapshot, 26.4.1 resources) from
explicit interior camera positions, 800×500 at 64 spp, and inspected.

| Render | Command camera (from repo root) | Review |
|---|---|---|
| `renders/m4-bridge.png` | `--pos 83.5 64.6 4.5 --target 88.0 64.0 0.3 --fov 76` | Bridge from the starboard-aft quarter: red command zone and gold captain's chair, helm console with glowing displays, viewscreen, wing/aft stations and clear route around the shaft ring. |
| `renders/m4-transporter.png` | `--pos 49.5 52.6 2.4 --target 50 52.0 10.5 --fov 80` | Transporter room from the doorway: yellow-bordered cyan pad with emitter posts, operator console and wall light strips. |
| `renders/m4-sickbay.png` | `--pos 49.5 52.6 -3.2 --target 50 52.0 -11.5 --fov 85` | Sickbay from the doorway: three biobeds with monitors, marked central aisle, medical console and cabinets. |
| `renders/m4-crew-quarters.png` | `--pos 70.5 52.6 4.5 --target 64.0 51.8 8.8 --fov 82` | Sample crew quarters: blue rug, two bunk units, desk/terminal, lockers and warm lit viewport panel. |
| `renders/m4-cargo-bay.png` | `--pos 24.5 12.6 2.2 --target 24.8 12.0 9.0 --fov 84` | Cargo bay from the doorway: hazard floor border, stacked crates/container and industrial ceiling lights. |
| `renders/m4-ready-room.png` | `--pos 67.5 60.6 -3.2 --target 68 60.0 -10 --fov 84` | Ready room: desk and glowing terminal, bookcase wall with display, lit viewport and couch. |
| `renders/m4-conference-room.png` | `--pos 76.0 60.8 11.5 --target 69.8 59.8 7.0 --fov 80` | Conference/briefing room from the far corner: long display table, ten inward-facing blue chairs and large wall display. |
| `renders/m4-engineering-lower.png` | `--pos 22.0 20.6 3.4 --target 22.0 20.9 8.5 --fov 86` | Main engineering lower deck: glowing warp core column, hazard ring, console bank and catwalk above. |
| `renders/m4-engineering-catwalk.png` | `--pos 21.5 24.6 2.4 --target 22 24.0 9.5 --fov 82` | Main engineering upper catwalk: iron walkway around the open core slots, glass railing, warp core and upper wall display. |
| `renders/m4-shuttlebay.png` | `--pos -38.2 16.6 2.3 --target -46 17.2 0 --fov 88` | Shuttlebay from the branch-corridor doorway: two-deck-high hangar, marked landing pad with rough shuttlecraft, hazard-banded walls and ceiling lights. |

## Known simplifications (intentional for M4)

- Rooms are rough block-outs, not final interior layouts: furniture and consoles are abstract
  stacks of plain blocks and there are no block entities (no chests, signs, beds, item frames
  or lecterns).
- All rooms except main engineering and the shuttlebay are single-storey 3-clear-block
  shells; main engineering spans decks 18/22 around its warp core and the shuttlebay removes
  the deck-18 slab to make a two-deck-high hangar.
- No new windows are cut into the M2 exterior shell; interior lighting is block-based.
- The warp core, displays and shuttle glow are static block states (no animation or logic).
  The shuttle is a non-flyable rough mockup and there is no animated hangar door.
- The only new corridor is the deck-14 branch to the shuttlebay; all other rooms open off the
  existing M3 shaft corridors. Unlisted rooms remain empty M3 deck shells.
- No NPCs, mobs or items are spawned.

## Next

**M5 — turbolift datapack logic** in vanilla Java: **Option A** confirmed by the user
2026-12-31 — call buttons/deck selector, reliable teleport into an aligned sealed car at the
destination (no animated travel through the shaft), doors/indicator and RCON tests for every
stop pair. Keep shaft/stop definitions in one table so the user can add stops at new
locations and relocate existing stops in a later iteration.
