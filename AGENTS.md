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
| World style | Creative; flat grass/dirt/stone terrain platform at Y = -20..-24 under the ship; no natural terrain |
| First interior pass | 4-block floor-to-floor deck grid; rough signature rooms, rest placeholder shells |
| Turbolifts | Vanilla datapack; **Option A (teleport into aligned sealed car at destination) chosen by the user 2026-12-31**; shafts/stops carved by generator, logic is M5; user plans to add/relocate stops later, so keep stop/shaft definitions table-driven |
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
- **Signature rooms (implemented in M4):** bridge (deck 62), ready room and conference room
  (deck 58), transporter room, sickbay and sample crew quarters (deck 50), cargo bay (deck 10),
  main engineering (decks 18 + 22 around a warp core) and the two-deck-high shuttlebay
  (decks 14 + 18, reached by a deck-14 branch corridor from the trunk corridor). Rectangular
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
  temporary stairs between all adjacent deck pairs, 3x3 floor-number glyphs at all 19 stops
  (white-backed; wall signs read from corridors), hollow lit teleport-only nacelle interiors
  (Y 59..62 clear, ceiling lamps at Y 63), heightened/open dome bridge ceiling, and a
  grass/dirt/stone terrain platform at Y = -20..-24, expanded post-review to 100 blocks past
  the ship footprint in every direction (`X -252..252`, `Z -170..170`, `TERRAIN_MARGIN = 100`).
  The `NCC-1701-A` livery lettering was removed at the user's request so the saucer underside
  and both nacelle flanks blend into continuous hull plating. Current default world: 1,027,798
  blocks (166,773 ship + 861,025 terrain), 704 chunks, 41 vanilla states; exact ship envelope
  remains **305 x 71 x 141** (filter `y >= 0`). Details and
  remaining defects: [`docs/m4-rooms.md`](docs/m4-rooms.md) and
  [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md).
- **Turbolift mechanic (decided with user 2026-12-31; final for M5):** **Option A** —
  selecting a deck teleports the player into an aligned sealed car at the destination,
  preserving facing, with call buttons, doors and a deck indicator. It is intentionally a
  teleport illusion, not physical travel through the shaft. The user intends to **add stops
  in new locations and relocate some existing stops in a later iteration**, so M5 must define
  shafts/stops in one table and generate shaft carving, doorways, floor glyphs, call buttons
  and datapack coordinates from it (no hardcoded stop coordinates in `.mcfunction` files).
  Stop changes are deferred until after the M5 baseline is proven; moving them requires
  updating the generator plus `verify_m3.py`/`verify_m4.py` probes and importing a new save.
- **Palette / style notes:** firmed up in [`docs/m2-exterior.md`](docs/m2-exterior.md),
  [`docs/m3-interior.md`](docs/m3-interior.md) and [`docs/m4-rooms.md`](docs/m4-rooms.md):
  M2 exterior, M3 corridor/shaft palette, plus M4/M4.1 plain and partial states (concrete,
  iron/gold, bookshelf, carpet, slabs, stairs, trapdoors, buttons) - 41 states in the
  current default world (16 in the `--m2` historical world, 17 in `--m3`, 3 in `--m1`), no
  block entities, vanilla only.
- Do not invent reference dimensions as canon; treat kickoff figures as working numbers and
  verify against sources when geometry is finalised.

## Repository layout

```
Blockterprise/
├─ PROJECT_KICKOFF.md   ← full brief, reference, milestones, open questions
├─ AGENTS.md            ← this file
├─ README.md            ← short current status + how to build/run
├─ generator/           ← Python package (pyproject.toml, src/enterprise_a/...)
├─ datapacks/           ← turbolift datapack source (packaged into world)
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

## Toolchain and commands (M4.1, verified 2026-12-31)

- Python venv: `generator\.venv\Scripts\python.exe` (`uv`-managed; numpy, nbtlib, Pillow,
  mcrcon, pytest). Tests: `& $py -m pytest generator/tests` (currently 92 tests).
- Ship generator: `& $py -m enterprise_a.starblock` writes the M4.1 world (rooms, M4.1
  interiors, terrain) into git-ignored `build\starblock` (overwrites); `--m3` writes the M3
  interior world without rooms; `--m2` writes the exterior-only M2 world; `--m1` writes the
  plain M1 silhouette.
  Geometry/profiles live in `generator\src\enterprise_a\ship.py`; the exterior shell pass
  lives in `generator\src\enterprise_a\exterior.py`; the M3 interior pass (deck footprints,
  corridors, shafts and stop markers) lives in
  `generator\src\enterprise_a\interior.py` (exposes `build_interior_context()` for M4); the
  M4 rooms pass lives in `generator\src\enterprise_a\rooms.py`.
- Java 25 portable JDK: `tools\java\bin\java.exe`.
- Official 26.4.1 server jar: `tools\server\server.jar`; config in git-ignored
  `tools\server\server.properties` (127.0.0.1, offline, RCON on 25575, creative, peaceful).
  Run from `tools\server` with `--universe D:\Projects\Blockterprise\build --world <name> nogui`.
- Server validation: `& $py tools\verify_m4.py` starts the server on `build\starblock`, runs
  2,191 read-only RCON block assertions (M2 exterior probes + preserved M3 decks, corridors,
  shafts and stops + M4/M4.1 rooms, stairs, floor numbers, nacelle interiors, bridge, terrain
  probes and branch corridor), scans the server log for block/palette parse errors, then
  stops the server cleanly (temporary `forceload` of the ship chunks). The shared log scan in
  `tools/verify_m3.py` ignores only the known `oshi...Win32Exception ... 0x00000057 (87)`
  line. `tools\verify_m3.py` is the historical M3 gate (1,190 assertions) and requires an
  M3 world (`& $py -m enterprise_a.starblock --m3` first, then regenerate default M4.1).
  `tools\verify_m2.py` is the historical M2 gate (72 assertions) and requires an M2 world
  (`--m2`); `tools\verify_m1.py` is the historical M1 gate (25 assertions) and targets the
  `--m1` silhouette world. With no players online, manual RCON `execute if block` checks need
  `forceload add -160 -80 160 80` first.
- Renderer: `tools\render.py` wraps headless Chunky (`tools\chunky\`) and writes review PNGs
  to `renders/`; scratch goes to ignored `renders\_tmp\`. It sets `yClipMin`/`yClipMax` to
  cover the world — do not reuse hand-made scenes with those at 0 (renders come out blank).
  Standard views: `--view top|bottom|side|port|bow|front|iso|iso-aft|iso-bow` with
  `--bbox -152,0,-70,152,71,70` and optional `--roll <degrees>` (the camera helper fits
  screen/projected extents and adds depth radius so near geometry is not clipped). Interior
  views use explicit `--pos X Y Z --target X Y Z --fov`; eye height is ~1.6 blocks above the
  floor slab top (e.g. `Y = 52.6` on deck 50).
- Format, camera-convention and gotcha details: [`docs/version-notes.md`](docs/version-notes.md).
- Never commit RCON passwords, world saves, server jars or `tools/` runtime downloads.

## Current status

- **2026-12-31 — M4.1 complete: review fixes (items 1-10) + user requests; post-review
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
