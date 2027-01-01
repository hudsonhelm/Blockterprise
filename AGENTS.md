# Blockterprise — project rules

This file is the persistent context for every session working on this repo. Read it and
`PROJECT_KICKOFF.md` before doing anything. Global rules in
`C:\Users\Nelson\.config\opencode\AGENTS.md` still apply on top of these.

## What this is

A **Minecraft Java Edition** world whose centrepiece is the **USS Enterprise NCC-1701-A**
(Constitution-class refit, *Star Trek*) at **1 block = 1 metre**, built by an unattended
pipeline: Python generator → headless server validation → rendered PNG review → datapack.

The full vision, reference dimensions, room shortlist, pipeline design, milestones and open
questions live in [`PROJECT_KICKOFF.md`](PROJECT_KICKOFF.md). Do not duplicate them here.

## Locked decisions

| Topic | Decision |
|---|---|
| Ship | Enterprise-A refit Constitution class |
| Edition | Minecraft Java Edition |
| Scale | 1 block = 1 m; length ~305 blocks |
| World name | **Starblock** (`%APPDATA%\.minecraft\saves\Starblock` when delivered) |
| Minecraft version | Java Edition **26.4.1** (DataVersion 5141), requires Java 25 |
| Mods | None — target world must open in **vanilla Java** |
| World style | Creative; M7 Home Region **5,000 × 5,000** around the ship (temperate mixed forest, river/lakes, village + two farmsteads, cherry grove, hills) fading to the prebuilt flat apron / vanilla flat terrain at Y = -20..-24; outer land stays flat-on-demand plains inside the 20,000 × 20,000 border |
| First interior pass | 4-block floor-to-floor deck grid; rough signature rooms, rest placeholder shells |
| Home Region (M7) | **Implemented and verified 2026-12-31.** Design bounds `X/Z -2500..2499`, 98,596 prebuilt chunks in 100 region files, protected M5 apron unchanged; passive persistent entities only (54 cats, 126 chickens, 28 villagers, livestock), no hostiles |
| Visitor Center | **Implemented and verified 2027-01-01.** Ground-level complex under the saucer (`X 60..104, Z -24..24`, floor `Y=-20`), lit paths from Village/Westmere/Eastfold, rooms/plaza/terrace, and a button-driven transporter room beaming to the ship's Deck 13 centre pad `(50.5, 51.0, 7.5)` via the `visitor_center` datapack; default build only (not `--no-m7`) |
| Turbolifts | Vanilla datapack; **Option A (teleport into aligned sealed car at destination) chosen by the user 2026-12-31** and implemented in M5; user plans to add/relocate stops later, so keep stop/shaft definitions table-driven |
| Repository | `hudsonhelm/Blockterprise` on GitHub, branch `main` |

## Conventions

- **Coordinate convention (confirmed with the user 2026-12-30; final, see
  [`docs/coordinates.md`](docs/coordinates.md)):** ship long axis along **X** with the bow
  toward **+X** and stern toward **−X**, centreline at **Z = 0**, keel/lowest block at
  **Y = 0**, top of the bridge dome at **Y = 70** (top face `Y = 71`). Envelope is exactly
  **305 × 71 × 141** blocks: `x[-152..152]`, `y[0..70]`, `z[-70..70]`, symmetric about
  `Z = 0`. The 141-block beam is the saucer diameter; nacelles sit inboard at `Z ≈ ±50`.
- **Deck grid (implemented in M3):** 4 blocks floor-to-floor (1 floor slab + 3 clear blocks)
  on a global grid with floor slabs at `Y = 2, 6, ..., 62` (16 decks). Corridors are 2 wide
  in rows `Z = -1..0`; turbolift shafts are the 2×2 columns `X 16..17` (trunk, stops floors
  2–50) and `X 81..82` (saucer/bridge, stops floors 42–62), both `Z = -1..0`. All exposed M2
  surface blocks and decorative glass/glow blocks are protected and never altered. Details:
  [`docs/m3-interior.md`](docs/m3-interior.md).
- **Signature rooms (implemented in M4):** bridge (floor Y=62 = Bridge), ready room and
  conference room (floor Y=58 = Deck 15), transporter room, sickbay and sample crew quarters
  (floor Y=50 = Deck 13), cargo bay (floor Y=10 = Deck 3), main engineering (floors Y=18 + 22
  = Decks 5 + 6 around a warp core) and the two-deck-high shuttlebay (floors Y=14 + 18 =
  Decks 4 + 5, reached by a Deck 4 branch corridor from the trunk corridor). Rectangular
  rooms use 1-block perimeter walls, 2×2 doorways with yellow jambs/thresholds and lit lintels,
  and a 3-clear-block interior; all are lit and walkable. Details and anchors:
  [`docs/m4-rooms.md`](docs/m4-rooms.md).
- **M4.1 review-fix pass (2026-12-31):** partial vanilla blocks are now allowed (slabs,
  stairs, trapdoors, panes, carpets, buttons; no block entities, no rotated block displays):
  interior furniture first, then hull smoothing. M4.1 adds the raised forward torpedo bay,
  nacelle superellipse 2.4 with blue bussards, hull smoothing slabs (the old saucer-underside
  livery exclusion box was removed with the livery lettering), corridor side walls/end caps,
  dense flush `pearlescent_froglight` lighting (light >= 8 on reachable cells), enlarged
  engineering, circular six-pad transporter, shuttlebay extended to the exterior hatch,
  temporary stairs between all adjacent deck pairs, 3x3 deck-label glyphs at all 19 stops
  (white-backed; wall signs read from corridors; sequential `1`..`15` and `BR` for the
  bridge since the M5 follow-up), hollow lit teleport-only nacelle interiors
  (Y 59..62, ceiling lamps at Y 63), heightened/open dome bridge ceiling, and a
  grass/dirt/stone terrain platform at Y = -20..-24, expanded in the M5 follow-up to a
  **20,000 x 20,000** land area via flat generator layers + world border (chunk-aligned
  prebuilt patch `X -256..255`, `Z -176..175`; `TERRAIN_SIZE = 20_000`).
  The `NCC-1701-A` livery lettering was removed at the user's request so the saucer underside
  and both nacelle flanks blend into continuous hull plating. M4.1 historical stats: 1,027,798
  blocks (166,773 ship + 861,025 terrain), 704 chunks, 41 vanilla states; exact ship envelope
  remains **305 x 71 x 141** (filter `y >= 0`). Details and
  remaining defects: [`docs/m4-rooms.md`](docs/m4-rooms.md) and
  [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md).
- **Turbolift mechanic (implemented in M5 2026-12-31; Option A):** selecting a deck
  teleports the player into an aligned sealed car at the destination, preserving facing, with
  call buttons, doors and a deck indicator. It is intentionally a teleport illusion, not
  physical travel through the shaft. M5 adds static iron car floors (except protected
  white M2 keel skin at trunk floor 2 / Deck 1), closed 2x2 full-state `iron_door` pairs, flush
  `pearlescent_froglight` car lights, south-facing exterior call buttons, north-facing
  in-car selector buttons, and `text_display` deck indicators at all 19 stops. Datapack
  flow/geometry lives in `generator/src/enterprise_a/datapack.py` and
  `generator/src/enterprise_a/turbolift.py`; all 204 `.mcfunction`/tag files are generated
  from the shared `interior.SHAFTS` / `turbolift.STOPS` table (no hand-written stop
  coordinates). The canonical generated copy is checked in at `datapacks/turbolift/` and
  packaged into `build/starblock/datapacks/turbolift` by the default `starblock` build.
  Decks are labelled sequentially from **Deck 1** at the bottom (floor Y=2) through
  **Deck 15** (floor Y=58), with the top deck **Bridge** (floor Y=62); helper functions
  `deck_number`/`deck_label`/`deck_short_label` live in `interior.py`. Opening moves the
  real iron door blocks to `open=true` (never `air`/item drops); closing restores
  `open=false`. Call buttons open the stop's doors; the selector opens a clickable
  same-shaft `tellraw` menu; **Deck 13** (physical floor 50) is the corridor transfer
  between trunk stop 13 and saucer stop 16; travel has a 20-tick cooldown and 80-tick
  auto-close doors; join/relog resets scores. The user
  intends to **add stops in new locations and relocate some existing stops in a later
  iteration**; moving them requires updating the shared table plus `verify_m3.py`/
  `verify_m4.py`/`verify_m5.py` probes and generator tests, then importing a new save.
- **M7 Home Region (implemented 2026-12-31):** default `starblock` writes the M5 ship
  world and then overlays the M7 landscape outside the protected 704-chunk apron
  (fresh-build M5 chunks verified byte-identical to `--no-m7`). `m7_layout.py` holds the
  shared bounds/pads/trails/river/lake/bridge/cherry-grove anchors; `landscape.py`
  builds the deterministic numpy height/water fields, river/lakes (max depth 3),
  100,342 mixed trees and 98,596 chunks; `settlements.py` builds the riverside village
  at `(-300,575)`, mirrored farmsteads Westmere `(-500,-60)` and Eastfold `(500,40)`,
  trails/bridge, 20 buildings, 10 fenced pens, 40 block entities and 238 persistent
  passive entities (54 cats with 14 perched `NoAI`, 126 chickens, 28 villagers,
  12 sheep, 10 cows, 8 pigs; no hostiles). 26.4.1 has no `minecraft:bed` block-entity
  type, so the 28 beds are block-state-only. Design/verification record:
  [`docs/m7-home-region.md`](docs/m7-home-region.md).
- **Visitor Center (implemented 2027-01-01):** default `starblock` writes the visitor center
  after the M7 overlay and packages its 15-file `visitor_center` datapack; `--no-m7` and
  historical worlds exclude it. `visitor_center.py` holds the shared layout/paths/rooms/
  transporter anchors and builds a deterministic overlay of 10,660 non-air blocks in 86
  chunks, strictly in the apron and below the keel (`y < 0`). Building `X 60..104,
  Z -24..24` (floor `Y=-20`, roof `Y=-14`, parapet `Y=-13`, entrance `Z=24`, `X 80..84`),
  plaza `X 64..100, Z 26..45` center `(82,36)`, terrace `X 76..88, Z -30..-25`.
  Paths connect the M7 trail endpoints at the apron boundary:
  Westmere `(-256,-60)->(-200,-48)->(-130,-28)->(-60,-8)->(0,16)->(40,34)->(64,36)`,
  Eastfold `(255,40)->(200,36)->(150,38)->(100,36)`,
  Village `(-240,175)->(-190,130)->(-120,104)->(-40,90)->(20,72)->(60,58)->(82,46)`.
  Rooms: lobby/info desk + home-region map mosaic, Enterprise scale-model exhibit hall,
  briefing theater, galley cafe, gift shop, observation terrace, and circular six-pad
  transporter room `X 86..103, Z -23..-6` center `(94,-14)` mirroring the ship pads/
  emitters. Physical button `oak_button[face=wall,facing=north,powered=false]` at
  `(94,-18,-6)` on wall `Z=-5`; the datapack (`visitor_datapack.py`, canonical source
  `datapacks/visitor_center/`) uses a rising-edge latch (`vc_latch`), 40-tick cooldown
  (`vc_cd`), 5-tick boot, join/relog reset, forceload `48 -32 111 47`, 11 `text_display`
  labels tagged `vc_label` (distinct from turbolift `tl_indicator`; keep total at 19) and a
  `vc_probe` armor-stand test tag; pressing beams to `(50.5, 51.0, 7.5)` (Deck 13 floor
  `Y=50`) preserving facing. `apply_visitor_center()` patches only the 86 affected chunks
  with new `anvil.update_chunk_blocks()` helpers, preserving ship blocks `y >= 0`,
  existing entities/block entities and untouched chunk raw bytes while recomputing
  heightmaps. All rooms are 5 clear blocks high (`Y -19..-15`), lit with ceiling froglights,
  `sea_lantern` wall sconces/lit lintels/floor inlays and exhibit-plinth rim lights.
  Design/verification record: [`docs/visitor-center.md`](docs/visitor-center.md).
- **Palette / style notes:** firmed up in [`docs/m2-exterior.md`](docs/m2-exterior.md),
  [`docs/m3-interior.md`](docs/m3-interior.md), [`docs/m4-rooms.md`](docs/m4-rooms.md),
  [`docs/m7-home-region.md`](docs/m7-home-region.md) and
  [`docs/visitor-center.md`](docs/visitor-center.md): M2 exterior, M3 corridor/shaft
  palette, M4/M4.1 plain and partial states (concrete, iron/gold, bookshelf, carpet,
  slabs, stairs, trapdoors, buttons), M5 iron doors/call button states, M7 vanilla
  landscape/settlement states (logs/leaves, water/sand/gravel, dirt paths, crops,
  fences, beds, bells, chests/workstations), and visitor-center concrete/glass/
  sea-lantern/froglight/planks/stair/bookshelf/chest/barrel/lectern/oak-button states.
  The ship interior keeps its 46 states; M7 adds vanilla landscape and settlement states
  outside the ship; the visitor center adds its own states below the ship (`y < 0`).
  Vanilla only, no mods or resource packs; block entities exist in the M7 landscape (40)
  and the visitor center (5: lectern, 2 chests, 2 barrels); the M5 `text_display` deck
  indicators and visitor-center `text_display` labels are stationary entities, not block
  entities.
- Do not invent reference dimensions as canon; treat kickoff figures as working numbers and
  verify against sources when geometry is finalised.

## Repository layout

```
Blockterprise/
├─ PROJECT_KICKOFF.md   ← full brief, reference, milestones, open questions
├─ AGENTS.md            ← this file
├─ README.md            ← short current status + how to build/run
├─ generator/           ← Python package (pyproject.toml, src/enterprise_a/...)
├─ datapacks/           ← turbolift + visitor_center datapack sources (packaged into world)
├─ tools/               ← RCON test scripts, render scripts, server start scripts, server runtime
├─ build/               ← generated world / schematics (reproducible, git-ignored except .gitkeep)
├─ renders/             ← PNG previews for review
├─ docs/                ← deck plan, palette, coordinate conventions, version notes
└─ backups/             ← zipped copies of world saves before overwrites (git-ignored except .gitkeep)
```

## Safety rules specific to this project

- **Never overwrite an existing world in the user's saves folder.** Generate into `build/`;
  back up (into `backups/`) before copying anything into `.minecraft\saves`.
- The local test server is bound to `127.0.0.1`, `online-mode=false`, RCON enabled. Do not
  expose it.
- Accept the Minecraft EULA for the local test server (`eula=true`) only with the user's
  explicit approval.
- Keep generated artifacts and server jars out of git (see `.gitignore`).
- The GitHub repo was created with the **SHA-256 git object format**. The local repo must
  stay `sha256` (`git rev-parse --show-object-format`) or pushes fail with "receiving end
  does not support this repository's hash algorithm". Do not re-init as sha1.
- Every meaningful build step is verified (render/screenshot or RCON assertion); never claim
  success without checking.
- **No milestone is complete until GitHub is up to date:** commit all milestone work and push
  to `origin/main`, then confirm `git status -sb` shows no ahead/behind divergence.

## Toolchain and commands (M7 + visitor center, verified 2027-01-01)

- Python venv: `generator\.venv\Scripts\python.exe` (`uv`-managed; numpy, nbtlib, Pillow,
  mcrcon, pytest). Tests: `& $py -m pytest generator/tests` (currently 122 tests).
- Ship/world generator: `& $py -m enterprise_a.starblock` writes the default world
  (M5 ship/apron + M4.1 rooms + static turbolift cars + packaged `turbolift` datapack +
  M7 Home Region + visitor center + packaged `visitor_center` datapack) into git-ignored
  `build\starblock` (overwrites); `--no-m7` writes the M5-only world without the landscape
  overlay, visitor center or visitor datapack; `--m4` writes M4.1 without M5/datapack;
  `--m3` writes the M3 interior world without rooms; `--m2` writes the exterior-only M2
  world; `--m1` writes the plain M1 silhouette.
  `& $py -m enterprise_a.datapack --out datapacks/turbolift` refreshes the checked-in
  canonical turbolift datapack source (204 files) from the shared table.
  `& $py -m enterprise_a.visitor_datapack --out datapacks/visitor_center` refreshes the
  checked-in canonical visitor-center datapack source (15 files) from the shared layout
  constants.
  Geometry/profiles live in `generator\src\enterprise_a\ship.py`; the exterior shell pass
  lives in `generator\src\enterprise_a\exterior.py`; the M3 interior pass (deck footprints,
  corridors, shafts and stop markers) lives in
  `generator\src\enterprise_a\interior.py` (exposes `build_interior_context()` for M4); the
  M4 rooms pass lives in `generator\src\enterprise_a\rooms.py`; the M5 turbolift geometry/
  stop table lives in `generator\src\enterprise_a\turbolift.py`; the datapack generator lives
  in `generator\src\enterprise_a\datapack.py`; the M7 shared layout lives in
  `generator\src\enterprise_a\m7_layout.py`; the M7 terrain/tree/chunk overlay lives in
  `generator\src\enterprise_a\landscape.py`; the M7 settlement/entity/block-entity overlay
  lives in `generator\src\enterprise_a\settlements.py`; the visitor-center layout/overlay/
  chunk patcher lives in `generator\src\enterprise_a\visitor_center.py`; its datapack
  generator lives in `generator\src\enterprise_a\visitor_datapack.py`; chunk edit helpers
  (`decode_chunk_blocks`, `update_chunk_blocks`, heightmap recompute) live in
  `generator\src\enterprise_a\anvil.py`.
- Java 25 portable JDK: `tools\java\bin\java.exe`.
- Official 26.4.1 server jar: `tools\server\server.jar`; config in git-ignored
  `tools\server\server.properties` (127.0.0.1, offline, RCON on 25575, creative, peaceful).
  Run from `tools\server` with `--universe D:\Projects\Blockterprise\build --world <name> nogui`.
- Server validation: `& $py tools\verify_visitor_center.py` starts the server on
  `build\starblock` and runs 166 RCON checks (packaged visitor datapack enabled/booted,
  11 labels, overlay/room/path/plaza/terrace/transporter/block-entity anchors, ship pad
  destination, physical button + armor-stand teleport/facing/cooldown/latch/release/
  second-press, join/relog resets, all three apron path entries, no dropped items, clean
  log scan). `& $py tools\verify_m5.py` starts the server on `build\starblock`
  (default world) and runs 2,659 RCON checks (datapack enabled/booted, all 19 static cars/
  buttons/doors/indicators, every same-shaft pair, all cross-shaft pairs via floor 50 / Deck 13,
  cooldown/join/relog, physical button latches, auto-close, cleanup) plus block/palette and
  datapack/function/command log scans, then stops the server cleanly. `& $py tools\verify_m4.py`
  runs 2,236 RCON geometry/room/terrain assertions against the default world (inherited M3
  air probes at intentional M5 cells are updated to exact M5 blocks; added border/far-terrain
  probes confirm the 20,000 x 20,000 flat-generated land). `& $py tools\verify_m7.py` runs
  285 M7 checks on the default world (settlement blocks/block entities, entity totals and
  per-pad counts, perched `NoAI` cats, persistence, no hostiles, bridge/river/lake depth,
  hills/trails/rims/seams, each tree type, log scans). The shared log scan
  in `tools\verify_m3.py` ignores only the known `oshi...Win32Exception ... 0x00000057 (87)`
  line. `tools\verify_m3.py` is the historical M3 gate (1,190 assertions) and requires an
  M3 world (`& $py -m enterprise_a.starblock --m3` first, then regenerate the default world).
  `tools\verify_m2.py` is the historical M2 gate (72 assertions) and requires an M2 world
  (`--m2`); `tools\verify_m1.py` is the historical M1 gate (25 assertions) and targets the
  `--m1` silhouette world. With no players online, manual RCON `execute if block` checks need
  `forceload add -160 -80 160 80` first. Server log scans remain clean.
- Renderer: `tools\render.py` wraps headless Chunky (`tools\chunky\`) and writes review PNGs
  to `renders/`; scratch goes to ignored `renders\_tmp\`. It sets `yClipMin`/`yClipMax` to
  cover the world — do not reuse hand-made scenes with those at 0 (renders come out blank).
  Standard views: `--view top|bottom|side|port|bow|front|iso|iso-aft|iso-bow` with
  `--bbox -152,0,-70,152,71,70` and optional `--roll <degrees>` (the camera helper fits
  screen/projected extents and adds depth radius so near geometry is not clipped). Interior
  views use explicit `--pos X Y Z --target X Y Z --fov`; eye height is ~1.6 blocks above the
  floor slab top (e.g. `Y = 52.6` on floor 50 / Deck 13). Since M7 the helper launches
  `se.llbit.chunky.main.Chunky` directly with the chosen `--memory` heap and accepts
  `--chunk-area X0 Z0 X1 Z1`; for large M7 scenes use `--memory 4G`/`6G`/`8G` and a chunk
  area around the camera/scene (without it all 98,596 chunks load). M7 review renders live in
  `renders/m7-*.png` (details in [`docs/m7-home-region.md`](docs/m7-home-region.md));
  visitor-center review renders live in `renders/visitor-center-*.png` (exterior, lobby,
  exhibit, model, theater, transporter, cafe, gift shop, terrace; details in
  [`docs/visitor-center.md`](docs/visitor-center.md)). Visitor interior cameras use
  `--chunk-area 48 -32 112 48 --memory 4G --threads 10`; eye height on the `Y=-20` floor
  is `Y=-17.4`.
- Format, camera-convention and gotcha details: [`docs/version-notes.md`](docs/version-notes.md).
- Never commit RCON passwords, world saves, server jars or `tools/` runtime downloads.

## Current status

- **2027-01-01 — Visitor Center complete and verified.** The default `build\starblock`
  world now contains the ground-level visitor center under the saucer on top of the M5 ship
  and M7 Home Region: 10,660 non-air overlay blocks in 86 chunks, all `y < 0` and inside
  the apron; building `X 60..104, Z -24..24` (floor `Y=-20`, roof `Y=-14`, parapet
  `Y=-13`), entrance at `Z=24` (`X 80..84`, 3 clear), plaza `X 64..100, Z 26..45`, terrace
  `X 76..88, Z -30..-25`, lobby/info + map mosaic, Enterprise model exhibit, briefing
  theater, galley cafe, gift shop, circular six-pad transporter room
  (`X 86..103, Z -23..-6`, center `(94,-14)`), 5 block entities (lectern, 2 chests,
  2 barrels), 3 lit `dirt_path` routes joining Westmere/Eastfold/Village trail endpoints
  to the plaza, and the 15-file `visitor_center` datapack (canonical source
  `datapacks\visitor_center\`) with 11 `vc_label` text displays, 40-tick cooldown,
  rising-edge button latch, 5-tick boot, join/relog reset, forceload `48 -32 111 47`, and
  the physical wall button `(94,-18,-6)` beaming players to the ship's Deck 13 centre pad
  `(50.5, 51.0, 7.5)` while preserving facing. Only the 86 affected M5/M7 chunks are
  patched via `anvil.update_chunk_blocks()`; `y >= 0` ship blocks, existing entities/BEs
  and untouched chunk raw bytes are preserved, heightmaps recomputed. Verified on the final
  world: **122/122** unit tests (8 new `generator/tests/test_visitor_center.py`),
  `tools/verify_visitor_center.py` **166/166**, `tools/verify_m7.py` **285/285**,
  `tools/verify_m5.py` **2,659/2,659**, `tools/verify_m4.py` **2,236/2,236**, all logs
  clean; 9 visitor-center review renders inspected (`renders/visitor-center-*.png`).
  Details: [`docs/visitor-center.md`](docs/visitor-center.md). Current build not yet
  imported into `%APPDATA%\.minecraft\saves`; existing saves preserved. Next milestone
  remains **M6 final packaging and handoff** (plus the planned later turbolift stop
  additions/relocations).
- **Earlier 2026-12-31 — M7 Home Region complete and verified.** The default `build\starblock`
  world now contains the M5 ship/apron plus the **5,000 × 5,000** M7 Home Region
  (`X/Z -2500..2499`; 314 × 314 = 98,596 full chunks, 100 region files; 12-block flat rim;
  prebuilt bbox `x/z[-2512..2511], y[-24..70]`; ship envelope 305 × 71 × 141 unchanged;
  M5 apron `X[-256..255], Z[-176..175]` with 1,068,075 blocks / 704 chunks / 46 states
  unchanged and byte-identical to `--no-m7` on a fresh build). M7 adds mixed oak/birch/
  spruce/dark-oak forest + cherry grove (100,342 trees), river between two lakes
  (195,997 water columns, max depth 3, water surface Y=-20), rolling hills (surface
  Y -23..-12) fading to flat rim/meadow, main village `(-300,575)`, mirrored farmsteads
  Westmere `(-500,-60)` and Eastfold `(500,40)`, lit trails, bridge, 20 buildings,
  10 fenced pens, 29,644 overlay blocks, 40 block entities (no `minecraft:bed` BEs —
  unsupported in 26.4.1; 28 beds are block states) and 238 persistent passive entities
  (54 cats — 14 perched `NoAI`, 126 chickens, 28 villagers, 12 sheep, 10 cows, 8 pigs;
  no hostiles). Verified on the final world: **114/114** unit tests (10 new M7 tests in
  `generator/tests/test_m7.py`), `tools/verify_m7.py` **285/285**, `tools/verify_m4.py`
  **2,236/2,236**, `tools/verify_m5.py` **2,659/2,659**, all logs clean; fresh-build M5
  chunk byte-identity 704/704; seven M7 review renders inspected
  (`renders/m7-village-iso.png`, `m7-village-top.png`, `m7-westmere-iso.png`,
  `m7-eastfold-iso.png`, `m7-bridge-river.png`, `m7-cherry-forest.png`,
  `m7-ship-meadow.png`). Details: [`docs/m7-home-region.md`](docs/m7-home-region.md).
  M7 build not yet imported into `%APPDATA%\.minecraft\saves`; existing saves preserved.
  Next milestone remains **M6 final packaging and handoff** (plus the planned later
  turbolift stop additions/relocations).
- **Earlier 2026-12-31 — M5 follow-up complete: sequential deck labels, destination-door fix,
  20,000 x 20,000 land.** Default `build\starblock` now has **1,068,075 blocks** (166,955
  ship + 901,120 chunk-aligned prebuilt terrain), 704 chunks, **46 vanilla states**, 204
  datapack files, ship envelope **305 x 71 x 141**, prebuilt world bbox
  `x[-256..255], y[-24..70], z[-176..175]`; flat generator layers + overworld
  `world_border.dat` give a 20,000 x 20,000 land area (`X/Z -10000..10000`, generated on
  demand). Decks are now **Deck 1**..**Deck 15** + **Bridge** across indicators, menus,
  actionbars and 3x3 floor glyphs (`1`..`15`, `BR`); physical floor 50 is **Deck 13**.
  Opening a turbolift sets real `iron_door[open=true]` states instead of replacing doors
  with air/killing items, so destination doors are preserved and auto-close restores
  `open=false`; `tick_doors` tests `iron_door[open=true]`. Verified: **104/104** unit tests
  (14 Anvil/world + 9 M1 + 15 M2 + 13 M3 + 38 M4/M4.1 rooms + 4 log-filter + 11 M5
  turbolift), **2,659/2,659** `verify_m5.py` RCON checks, **2,236/2,236** `verify_m4.py`
  RCON checks (including world border and generated far terrain), historical
  `verify_m3.py` 1,190/1,190, `verify_m2.py` 72/72, `verify_m1.py` 25/25, all with no
  block/palette/datapack/function/command log errors. Current follow-up build not yet
  imported into saves; existing saves preserved. Next milestone remains **M6 packaging
  and handoff**.
- **Earlier 2026-12-31 — M5 complete: vanilla turbolift datapack (Option A).** Default
  `build\starblock` now contains the M5 static cars and packaged `datapacks/turbolift`
  datapack: **1,027,980 blocks** (166,955 ship + 861,025 terrain), 704 chunks, 4 regions,
  **46 vanilla states** (5 new M5 states over M4.1's 41), **204 datapack files** (pack
  format 129), ship envelope unchanged **305 x 71 x 141**, whole-world bbox unchanged
  `x[-252..252], y[-24..70], z[-170..170]`, protected M2 set **59,249** with 0 protected
  cells altered (205 changed cells vs M4.1, all intentional M5 interior changes). Every
  stop has a solid iron car floor (protected white M2 keel skin kept at trunk deck 2),
  closed 2x2 full-state `iron_door` pair, flush `pearlescent_froglight` car light,
  south-facing exterior call button, north-facing in-car selector button and one stationary
  `text_display` indicator (`DECK N`, aqua). All 204 datapack files are generated from the
  shared `interior.SHAFTS`/`turbolift.STOPS` table (table-driven; no hardcoded stop
  coordinates in `.mcfunction`); canonical source is checked in at `datapacks\turbolift\`.
  Travel is Option A teleport-to-aligned-car preserving facing; the selector shows a
  clickable same-shaft `tellraw` menu; deck 50 is the corridor transfer between trunk stop
  13 and saucer stop 16; cooldown 20 ticks, door auto-close 80 ticks (waits while a player
  is within 2.3 blocks), join/relog resets; boot waits 5 ticks after load's forceloads
  before respawning indicators so restarts do not duplicate them. Verified: **102/102**
  unit tests (10 new M5 tests), **2,659/2,659** `verify_m5.py` RCON checks (all 19 stops,
  every same-shaft pair, both directions of every cross-shaft pair via deck 50, buttons,
  auto-close, cooldown, join/relog, datapack enabled, log scan), **2,191/2,191**
  `verify_m4.py` on the M5 default world, **1,190/1,190** `verify_m3.py` (M3 world),
  **72/72** `verify_m2.py` (M2 world), **25/25** `verify_m1.py` (M1 world), all with no
  block/palette/datapack/function/command log errors. Known limits: no Node/mineflayer
  client bot is installed, so automated tests use a tagged armor stand and real button
  block-state changes; temporary stair flights remain (stay/remove decision open);
  stop additions/relocations deferred; M5 build not yet imported into
  `%APPDATA%\.minecraft\saves` (M4.1 save `Starblock 12-31.1` preserved). Design/
  verification record: [`docs/m5-turbolift.md`](docs/m5-turbolift.md). Next milestone:
  **M6 packaging and handoff**.
- **Earlier 2026-12-31 — M4.1 complete: review fixes (items 1-10) + user requests; post-review
  livery removal, taller nacelle ceiling, inward-facing conference chairs and expanded
  terrain.** Default `build\starblock`: 1,027,798 blocks (166,773 ship blocks in the unchanged
  **305 x 71 x 141** envelope + 861,025 terrain blocks on the `Y = -20` grass platform,
  `X -252..252`, `Z -170..170`, 100 blocks past the ship footprint each side, whole-world
  bbox `x[-252..252], y[-24..70], z[-170..170]`), 704 chunks, 41 vanilla states, no block
  entities; protected M2 set recomputed to **59,249** and 0 protected blocks altered by
  interiors. Imported as `%APPDATA%\.minecraft\saves\Starblock 12-31.1` via
  `tools\import_world.ps1`. Implemented: raised torpedo bay; corridor side
  walls/end caps with room/shaft/branch openings; light >= 8 on all reachable interior cells
  (flush `pearlescent_froglight`); enlarged hull-shaped engineering with partial-block
  furniture, circular six-pad transporter, bridge heightening/rebuild with flush lights and
  curved perimeter stations, floor-number glyphs at all 19 stops (white-backed; wall signs
  read from corridors; bridge floor '62' panel), temporary stair flights between all 15
  adjacent deck pairs, shuttlebay extended to the aft hatch with static doors, teleport-only
  lit nacelle interiors raised to 4 clear blocks (`Y 59..62`, ceiling lamps at `Y 63`),
  hull smoothing slabs on pylon/saucer/hull (no old livery exclusion box; underside windows
  and slabs resume there), nacelle superellipse 2.4 + blue bussards + cited references,
  shared log-scan false-alarm fix, **removal of the `NCC-1701-A` livery lettering** so
  the saucer underside and both nacelle flanks blend into continuous aztec plating,
  conference-room chairs turned to face the table (backrests away from it), and the terrain
  platform enlarged to 100 blocks beyond the ship footprint on every side.
  Verified: **92/92** unit tests, **2,191/2,191**
  `verify_m4.py`, **1,190/1,190** `verify_m3.py` (M3 world), **72/72** `verify_m2.py` (M2
  world), **25/25** `verify_m1.py` (M1 world), all with no block/palette log errors.
  Historical before/after comparisons `renders/m4-compare-*.png` and
  `renders/m4-hull-smoothing-*.png` (pre-livery-removal);
  current review renders `renders/m4-*.png` (interior rooms, bridge/dome/floor numbers,
  corridors, stairs, shuttlebay, taller nacelle interior, livery-free exterior/nacelle/
  underside/torpedo and full-platform terrain overview) inspected; remaining
  defects and defaults recorded in `docs/m4-review-fixes.md` and `docs/m4-rooms.md`.
  Next milestone: **M5 turbolift datapack logic** (not started; Option A teleport-to-car
  confirmed 2026-12-31; keep stop table data-driven for the later stop-addition/relocation
  iteration).
- **2026-12-30 — M4 complete: rough signature rooms.** Repo at `D:\Projects\Blockterprise`,
  remote `https://github.com/hudsonhelm/Blockterprise` (`main`, SHA-256 object format).
  `rooms.py` builds on `build_interior_context()` from `interior.py` and writes the M4 world
  into `build\starblock` (174,647 blocks, 138 chunks, exact envelope **305 × 71 × 141**,
  20 vanilla states, no block entities). Features: bridge on deck 62 (red command zone, gold
  captain's chair, helm console, glowing viewscreen, wing and aft stations, lights); ready
  room (desk/terminal, bookshelves, viewport, couch) and conference/briefing room (10-chair
  display table, wall display) on deck 58; transporter room (yellow-bordered cyan pad with
  emitter posts, operator console), sickbay (3 biobeds with monitors, medical console,
  cabinets) and sample crew quarters (2 bunks, desk, lockers, viewport) on deck 50; cargo bay
  (crates, container, hazard border) on deck 10; two-level main engineering on decks 18/22
  (3×3 glowing warp core spanning both decks, upper iron catwalk ring with glass railing,
  lower console bank, doors on both levels); two-deck-high shuttlebay on decks 14/18 with
  rough shuttlecraft mockup, marked landing pad, hazard wall band and ceiling lights, reached
  by a new deck-14 branch corridor from the trunk corridor. All 60,245 protected M2 exterior
  blocks unchanged, all M3 corridors and both shafts/stops intact. Verified: **80/80** unit
  tests (12 world + 9 M1 + 14 M2 + 13 M3 + 32 M4 rooms), **1,819/1,819** RCON block assertions
  via `tools\verify_m4.py` with no server-log block/palette errors, and 10 `renders\m4-*.png`
  review renders inspected. The `--m3` world still passes the historical
  `tools\verify_m3.py` gate 1,188/1,188. Design/verification record: `docs\m4-rooms.md`.
  Next milestone: **M5 turbolift datapack logic**.
- **Earlier 2026-12-30 — M3 complete: decks, corridors & turbolift shafts.** Repo at
  `D:\Projects\Blockterprise`, remote `https://github.com/hudsonhelm/Blockterprise` (`main`,
  SHA-256 object format). `interior.py` starts from the untouched M2 shell (`exterior.py`)
  and M1 parts map and writes the M3 world into `build\starblock` (172,962 blocks, 138
  chunks, exact confirmed envelope **305 × 71 × 141**, 13 vanilla states). Features: 16
  placeholder deck shells on the 4-block grid (`Y = 2, 6, ..., 62`, 1-block quartz slab + 3
  clear blocks), 2-wide `gray_concrete`-marked corridors (`Z = -1..0`) with `sea_lantern`
  lights from every stop (deck 50 spine `X = 19..79` links both shafts), and two sealed 2×2
  turbolift shafts — trunk (`X 16..17`, 13 stops floors 2–50) and saucer/bridge (`X 81..82`,
  6 stops floors 42–62) — with 19 doorways (2×2 opening, yellow `concrete` jambs and
  thresholds, lit lintels). All 60,245 protected M2 exterior skin/glow blocks unchanged and
  no blocks placed outside the M2 volume. Verified: **48/48** unit tests (12 world + 9 M1 +
  14 M2 + 13 M3 interior), **1,188/1,188** RCON block assertions via `tools\verify_m3.py`
  with no server-log block/palette errors, and 6 `renders\m3-*.png` review renders inspected.
  Design/verification record: `docs\m3-interior.md`.
- **Earlier 2026-12-30 — M2 complete: exterior shell.** `exterior.py` built on the untouched
  M1 geometry (`ship.py`, exposing `build_silhouette_parts()` for per-block part labels) and
  wrote the M2 world into `build\starblock` (288,081 blocks, 138 chunks, exact confirmed
  envelope **305 × 71 × 141**). Features: symmetric white/quartz/light-gray/gray aztec
  plating; blocky windows with `pearlescent_froglight` lit panes and black dark panes;
  `NCC-1701-A` registry on the saucer underside and both nacelle flanks; recessed
  blue-glowing deflector dish; blue inboard warp grilles over `sea_lantern`; red/orange
  bussard caps; red/orange impulse vents; bridge viewport band; lower sensor dome glow; stern
  shuttlebay hatch; port red / starboard lime / bow and tail white nav lights. Verified:
  **35/35** unit tests, **70/70** RCON block assertions via `tools\verify_m2.py` (historical
  gate, run against a `--m2` world), no server-log block/palette errors, and 14
  `renders\m2-*.png` review renders inspected. Design/verification record:
  `docs\m2-exterior.md`.
- **Earlier 2026-12-30 — M1 complete: primitive silhouette.** `ship.py` builds the solid
  Enterprise-A refit silhouette (saucer, bridge/lower domes, swept neck, teardrop secondary
  hull with deflector face, swept pylons, inboard nacelles) in three concrete tones;
  `build\starblock` has 288,527 blocks in 138 chunks and the exact confirmed envelope
  **305 × 71 × 141**. Verified: **21/21** unit tests, **25/25** RCON block assertions via
  `tools\verify_m1.py` on the headless 26.4.1 server, and `renders\m1-{side,top,front}.png`
  reviewed against reference orthographics (`docs\m1-silhouette.md`).
- **Earlier 2026-12-30 — M0 complete.** Target pinned to Minecraft Java 26.4.1 / Java 25;
  direct Anvil void-world writer, headless Chunky renderer, M0 spike world (12/12 tests,
  12/12 RCON assertions, `renders\spike.png`). World name locked: **Starblock**. Repo folder
  set up, kickoff doc moved in, git initialised and pushed. Minecraft Java + Bedrock are
  installed and signed in on this PC; no `.minecraft\saves` folder existed at audit time
  (final Starblock save is not delivered yet).
