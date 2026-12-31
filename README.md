# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M3 complete (2026-12-30) — decks, corridors & turbolift shafts.** The Enterprise-A now has
a 16-deck interior on the 4-block grid inside the unchanged M2 exterior shell, generated into
`build/starblock` and verified:

- **Envelope (confirmed convention):** 1 block = 1 m; bow +X, stern −X, centreline Z = 0,
  keel Y = 0; exactly **305 × 71 × 141** blocks (`x[-152..152]`, `y[0..70]`, `z[-70..70]`).
  See [`docs/coordinates.md`](docs/coordinates.md).
- **Interior (M3):** 16 placeholder deck shells at floor `Y = 2, 6, ..., 62` (1-block
  `smooth_quartz` slab + 3 clear blocks inside the saucer, secondary hull, neck and bridge
  deck); 2-wide `gray_concrete`-marked corridors (`Z = -1..0`) from every shaft stop with
  `sea_lantern` ceiling lights, including a 61-block spine on deck 50 (`X = 19..79`) linking
  both shafts; two sealed 2×2 vertical turbolift shafts — **trunk** (`X 16..17, Z -1..0`,
  13 stops on floors 2–50) and **saucer/bridge** (`X 81..82, Z -1..0`, 6 stops on floors
  42–62) — with 19 stop doorways (2×2 opening, yellow concrete jambs and thresholds, lit
  lintels). 172,962 blocks, 138 chunks on a fresh write, 13 vanilla states (only new state
  `yellow_concrete`), all 60,245 protected M2 exterior skin/glow blocks unchanged.
- **Verification:** **48/48** unit tests pass (12 Anvil/world + 9 M1 geometry + 14 M2
  exterior + 13 M3 interior); **1,188/1,188** RCON assertions pass on the headless 26.4.1
  server via `tools/verify_m3.py` with no block/palette parse errors in the server log.
- **Renders reviewed:** 6 `renders/m3-*.png` interior images (deck 50 corridor and open
  shell, trunk and saucer shaft doorways, bridge deck doorway, looking up the trunk shaft
  column) were inspected; details in [`docs/m3-interior.md`](docs/m3-interior.md).
- **Earlier — M2 complete:** exterior shell — 12 vanilla block states (no mods, no block
  entities): symmetric white/quartz/light-gray/gray aztec plating; window bands with warm-white
  `pearlescent_froglight` lit panes and black dark panes; `NCC-1701-A` registry on the saucer
  underside and both nacelle outer flanks; recessed blue-glowing deflector dish; blue inboard
  warp grilles over `sea_lantern`; red/orange bussard caps; red/orange impulse vent panels
  on the saucer's aft edge; dark bridge viewport band; lower sensor dome glow; stern
  shuttlebay hatch; red port / green starboard / white bow and tail navigation lights —
  288,081 blocks, 35/35 tests, 70/70 RCON assertions via `tools/verify_m2.py`, 14
  `renders/m2-*.png` reviewed; see [`docs/m2-exterior.md`](docs/m2-exterior.md).
- **Earlier — M1 complete:** parametric solid silhouette in `ship.py` (saucer, bridge/lower
  domes, swept neck, teardrop secondary hull, pylons, inboard nacelles), 288,527 blocks,
  21/21 tests, 25/25 RCON assertions via `tools/verify_m1.py`, `renders/m1-*.png` reviewed;
  see [`docs/m1-silhouette.md`](docs/m1-silhouette.md).
- **Earlier — M0 complete:** toolchain pinned to Minecraft Java **26.4.1** (DataVersion 5141),
  Java 25, official server jar, Chunky 2.5.0-SNAPSHOT.497.gfd83072; custom void-world writer
  and `renders/spike.png` verified (12/12 tests, 12/12 RCON checks).
- **Next:** M4 — rough signature rooms on the M3 deck grid (bridge, engineering, transporter,
  medbay, crew quarters, recreation, etc.), then M5 — turbolift datapack logic.

World name **Starblock** is locked; final delivery path will be
`%APPDATA%\.minecraft\saves\Starblock` (never overwrite an existing save; generated worlds
stay in `build/` until packaging).

## Layout

| Folder | Purpose |
|---|---|
| `generator/` | Python package (`enterprise_a`) that voxelises the ship and writes the world |
| `datapacks/` | Turbolift datapack source (vanilla Java) |
| `tools/` | `render.py`, local test-server runtime, portable Java 25 and Chunky (git-ignored) |
| `build/` | Generated world / schematic output (reproducible, not tracked) |
| `renders/` | Final PNG previews used for visual review (`_tmp/` is scratch, ignored) |
| `docs/` | Deck plan, palette, coordinate conventions, version and format notes |
| `backups/` | Zipped copies of world saves taken before overwrites (not tracked) |

## Building / running

Run from the repo root with the project venv (`generator\.venv\Scripts\python.exe`):

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"

# regenerate the M3 Enterprise-A interior world into build/starblock
& $py -m enterprise_a.starblock

# exterior-only M2 world (for the historical verify_m2.py gate) / plain M1 silhouette
& $py -m enterprise_a.starblock --m2
& $py -m enterprise_a.starblock --m1

# run the unit tests (48 tests)
& $py -m pytest generator/tests

# headless-server validation of build/starblock (1,188 RCON block assertions,
# server-log error scan; starts the local 26.4.1 server and stops it cleanly)
& $py tools/verify_m3.py

# exterior review renders still apply (M2 shell unchanged); helper discovers chunks
# and verifies the image isn't blank
& $py tools/render.py build/starblock renders/m2-side.png --view side --bbox -152,0,-70,152,71,70 --spp 16 --width 1200 --height 520

# M3 interior review render (full list of 6 in docs/m3-interior.md)
& $py tools/render.py build/starblock renders/m3-corridor-deck50.png --pos 22 52.6 0 --target 79 52.3 0 --fov 72 --width 800 --height 500 --spp 96

# M0 spike world (still supported)
& $py -m enterprise_a.spike
& $py tools/render.py build/spike renders/spike.png --pos 36 96 46 --target 6 65 6 --spp 16
```

Local test server (headless, `127.0.0.1`, offline mode, RCON enabled; see
`docs/version-notes.md` for the config, manual `forceload` note and the
`--universe`/`--world` invocation):

```powershell
Set-Location tools\server
& ..\java\bin\java.exe -Xmx4G -jar server.jar --universe D:\Projects\Blockterprise\build --world starblock nogui
```

## Key documents

- [`PROJECT_KICKOFF.md`](PROJECT_KICKOFF.md) — full brief: vision, reference dimensions,
  pipeline, environment audit, milestones.
- [`AGENTS.md`](AGENTS.md) — locked decisions, conventions and safety rules for sessions
  working in this repo.
- [`docs/coordinates.md`](docs/coordinates.md) — confirmed coordinate convention, envelope
  and part extents.
- [`docs/m1-silhouette.md`](docs/m1-silhouette.md) — M1 design, part profiles, generation and
  verification record, render review notes.
- [`docs/m2-exterior.md`](docs/m2-exterior.md) — M2 palette, exterior features and anchor
  coordinates, symmetry rules, verification record and render review notes.
- [`docs/m3-interior.md`](docs/m3-interior.md) — M3 deck grid, deck table, corridor rules,
  turbolift shaft/stop coordinates, palette delta, verification record and render review
  notes.
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  server notes, Chunky camera/scene gotchas and build commands.
