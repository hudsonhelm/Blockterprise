# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M2 complete (2026-12-30) — exterior shell.** The Enterprise-A refit now has its exterior
detail on top of the unchanged M1 silhouette, generated into `build/starblock` and verified:

- **Envelope (confirmed convention):** 1 block = 1 m; bow +X, stern −X, centreline Z = 0,
  keel Y = 0; exactly **305 × 71 × 141** blocks (`x[-152..152]`, `y[0..70]`, `z[-70..70]`).
  See [`docs/coordinates.md`](docs/coordinates.md).
- **Exterior shell:** 12 vanilla block states (no mods, no block entities) — symmetric
  white/quartz/light-gray/gray aztec plating; window bands with warm-white
  `pearlescent_froglight` lit panes and black dark panes; `NCC-1701-A` registry on the saucer
  underside and both nacelle outer flanks; recessed blue-glowing deflector dish; blue inboard
  warp grilles over `sea_lantern`; red/orange bussard caps; red/orange impulse vent panels
  on the saucer's aft edge; dark bridge viewport band; lower sensor dome glow; stern
  shuttlebay hatch; red port / green
  starboard / white bow and tail navigation lights — 288,081 blocks, 138 chunks on a fresh
  write, exact envelope preserved.
- **Verification:** **35/35** unit tests pass (12 Anvil/world + 9 M1 geometry + 14 M2
  exterior); **70/70** RCON block assertions pass on the headless 26.4.1 server via
  `tools/verify_m2.py`, with no block/palette parse errors in the server log.
- **Renders reviewed:** 14 `renders/m2-*.png` images (side, port, top, bottom, bow, stern
  `front`, bow/aft isometric quarters and deflector/nacelle/bridge/stern/impulse/underside
  registry close-ups) were inspected; details in [`docs/m2-exterior.md`](docs/m2-exterior.md).
- **Earlier — M1 complete:** parametric solid silhouette in `ship.py` (saucer, bridge/lower
  domes, swept neck, teardrop secondary hull, pylons, inboard nacelles), 288,527 blocks,
  21/21 tests, 25/25 RCON assertions via `tools/verify_m1.py`, `renders/m1-*.png` reviewed;
  see [`docs/m1-silhouette.md`](docs/m1-silhouette.md).
- **Earlier — M0 complete:** toolchain pinned to Minecraft Java **26.4.1** (DataVersion 5141),
  Java 25, official server jar, Chunky 2.5.0-SNAPSHOT.497.gfd83072; custom void-world writer
  and `renders/spike.png` verified (12/12 tests, 12/12 RCON checks).
- **Next:** M3 — interior (4-block deck grid, corridors, placeholder deck shells, turbolift
  shafts with stops).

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

# regenerate the M2 Enterprise-A exterior world into build/starblock
& $py -m enterprise_a.starblock

# plain M1 silhouette only (for the historical verify_m1.py gate)
& $py -m enterprise_a.starblock --m1

# run the unit tests (35 tests)
& $py -m pytest generator/tests

# headless-server validation of build/starblock (70 RCON block assertions,
# server-log error scan; starts the local 26.4.1 server and stops it cleanly)
& $py tools/verify_m2.py

# review renders (helper discovers chunks and verifies the image isn't blank)
& $py tools/render.py build/starblock renders/m2-side.png --view side --bbox -152,0,-70,152,71,70 --spp 16 --width 1200 --height 520
& $py tools/render.py build/starblock renders/m2-bottom.png --view bottom --roll 90 --bbox -152,0,-70,152,71,70 --spp 16 --width 1200 --height 640
& $py tools/render.py build/starblock renders/m2-iso-bow.png --view iso-bow --bbox -152,0,-70,152,71,70 --spp 16 --width 1200 --height 760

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
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  server notes, Chunky camera/scene gotchas and build commands.
