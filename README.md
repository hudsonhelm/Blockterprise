# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M4.1 complete (2026-12-31) — M4 review fixes (items 1–10) plus user requests.** The
Enterprise-A world in `build/starblock` has been regenerated and verified:

- **Ship envelope (unchanged):** 1 block = 1 m; bow +X, stern −X, centreline Z = 0, keel
  Y = 0; exactly **305 × 71 × 141** blocks (`x[-152..152]`, `y[0..70]`, `z[-70..70]`).
  The default M4.1 world also has a flat **terrain platform** reaching 100 blocks past the
  ship footprint in every direction (grass at Y = −20, dirt at Y −21..−23, stone at Y −24,
  `X -252..252`, `Z -170..170`), so the whole-world bbox is
  `x[-252..252], y[-24..70], z[-170..170]` = **505 × 95 × 341**; filter `y >= 0` for
  ship-only checks. See [`docs/coordinates.md`](docs/coordinates.md).
- **World size:** **1,027,798** blocks (166,773 ship blocks + 861,025 terrain blocks), 704
  chunks, **41 vanilla states**, no block entities, no mods, no rotated block displays.
  Partial vanilla blocks (slabs, stairs, trapdoors, carpets, buttons) are now allowed and
  used for interior furniture and hull smoothing.
- **M4.1 changes:** raised forward **torpedo bay** with two tube mouths; **corridor side
  walls and end caps** with openings at rooms/shaft stops/branch junction; **light level ≥ 8**
  on all reachable interior cells with flush `pearlescent_froglight` ceiling lights;
  **enlarged hull-shaped main engineering** with partial-block furniture, **circular six-pad
  transporter**, rebuilt **bridge** (heightened/open centre ceiling, curved perimeter
  stations, split helm/nav, enlarged viewscreen, turbolift alcove, flush lights) and
  partial-block furniture in every room; **shuttlebay extended to the aft hatch** with static
  doors; **livery lettering removed** at the user's request, so the saucer underside and both
  nacelle outer flanks now blend into continuous aztec hull plating (old exclusion box resumed
  normal underside windows and hull-smoothing slabs); shared server-log scan now
  ignores only the known `oshi...Win32Exception 0x00000057 (87)` line; **cited references**
  recorded (original M1 sheets not preserved — stated plainly); **nacelles refined**
  (superellipse 2.4, blue/light-blue bussards) with before/after compares beside the cited
  references; **hull smoothing slabs** on pylons/saucer/hull (mirror-symmetric, no gaps or
  light leaks). User extras: **3×3 floor numbers** at all 19 stops (white-backed; wall signs
  read from corridors, bridge floor `62`), **temporary stair flights** between all 15
  adjacent deck pairs, **hollow lit nacelle interiors** (teleport-only, no pylon connection,
  static lamps; ceiling raised one block to `Y 59..62` with lamps at `Y 63`), and the
  **terrain platform** (enlarged to 100 blocks beyond the ship footprint on every side).
- **Verification:** **92/92** unit tests pass (13 Anvil/world + 9 M1 + 15 M2 + 13 M3 +
  38 M4/M4.1 rooms + 4 shared log-filter tests); **2,191/2,191** RCON assertions pass on the
  headless 26.4.1 server via `tools/verify_m4.py` with no block/palette parse errors. The
  historical gates pass on their own worlds: `tools/verify_m3.py` 1,190/1,190,
  `tools/verify_m2.py` 72/72, `tools/verify_m1.py` 25/25.
- **Renders reviewed:** `renders/m4-*.png` (rooms, bridge/dome/floor numbers, corridors,
  stairs, shuttlebay, taller nacelle interior, updated exterior without livery,
  torpedo/full-platform terrain) plus historical before/after
  `renders/m4-compare-*.png` and `m4-hull-smoothing-*.png` (nacelle, bussard and hull
  smoothing beside cited references; captured before the livery removal). Remaining
  defects, defaults and
  simplifications are recorded in
  [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md) and
  [`docs/m4-rooms.md`](docs/m4-rooms.md).
- **Earlier — M4 complete (2026-12-30):** rough signature rooms on the M3 deck grid;
  historical record in [`docs/m4-rooms.md`](docs/m4-rooms.md).
- **Earlier — M3 complete:** decks, corridors & turbolift shafts — 16-placeholder-deck
  grid, 2-wide corridors and two sealed 2×2 shafts with 19 marked stops; historical record
  in [`docs/m3-interior.md`](docs/m3-interior.md).
- **Earlier — M2 complete:** exterior shell — aztec plating, window bands, `NCC-1701-A`
  registry, deflector, warp grilles, bussards, impulse vents, bridge viewport, sensor dome,
  hatch, navigation lights; historical record in [`docs/m2-exterior.md`](docs/m2-exterior.md).
- **Earlier — M1 complete:** parametric solid silhouette in `ship.py`; record in
  [`docs/m1-silhouette.md`](docs/m1-silhouette.md).
- **Earlier — M0 complete:** toolchain pinned to Minecraft Java **26.4.1** (DataVersion 5141),
  Java 25, official server jar, Chunky 2.5.0-SNAPSHOT.497.gfd83072; direct Anvil void-world
  writer verified.
- **Next:** M5 — turbolift datapack logic in vanilla Java (not started; **Option A**
  teleport-to-aligned-car selected 2026-12-31, with a data-driven stop table so stops can be
  added/relocated later), then M6 — packaging and handoff.

World name **Starblock** is locked; the M4.1 deliverable is in `build/starblock`, and the
current build has been imported as `%APPDATA%\.minecraft\saves\Starblock 12-31.1` with
`tools\import_world.ps1`. The script refuses to replace an existing save unless `-Force` is
passed, and with `-Force` it first backs the old save up into `backups\` as a `.zip`.

## Layout

| Folder | Purpose |
|---|---|
| `generator/` | Python package (`enterprise_a`) that voxelises the ship and writes the world |
| `datapacks/` | Turbolift datapack source (vanilla Java) |
| `tools/` | `render.py`, `import_world.ps1`, verification scripts, local test-server runtime, portable Java 25 and Chunky (git-ignored) |
| `build/` | Generated world / schematic output (reproducible, not tracked) |
| `renders/` | Final PNG previews used for visual review (`_tmp/` is scratch, ignored) |
| `docs/` | Deck plan, palette, coordinate conventions, version notes, review record |
| `backups/` | Zipped copies of world saves taken before overwrites (not tracked) |

## Building / running

Run from the repo root with the project venv (`generator\.venv\Scripts\python.exe`):

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"

# regenerate the M4.1 Enterprise-A world (rooms, terrain, fixes) into build/starblock
& $py -m enterprise_a.starblock

# historical worlds: M3 interior (verify_m3.py target), exterior-only M2, plain M1
& $py -m enterprise_a.starblock --m3
& $py -m enterprise_a.starblock --m2
& $py -m enterprise_a.starblock --m1

# run the unit tests (92 tests)
& $py -m pytest generator/tests

# headless-server validation of build/starblock (2,191 RCON block assertions,
# server-log error scan; starts the local 26.4.1 server and stops it cleanly)
& $py tools/verify_m4.py

# historical M3 gate: needs an M3 world, then re-run the default build
& $py -m enterprise_a.starblock --m3
& $py tools/verify_m3.py
& $py -m enterprise_a.starblock

# M2/M1 historical gates: regenerate --m2 / --m1 first, then default again
& $py -m enterprise_a.starblock --m2
& $py tools/verify_m2.py
& $py -m enterprise_a.starblock --m1
& $py tools/verify_m1.py
& $py -m enterprise_a.starblock

# import build/starblock into %APPDATA%\.minecraft\saves\Starblock 12-31.1
powershell -NoProfile -ExecutionPolicy Bypass -File tools\import_world.ps1

# exterior review render (use the ship bbox; terrain sits below Y=0)
& $py tools/render.py build/starblock renders/m4-exterior-side.png --view side --bbox -152,0,-70,152,71,70 --spp 64 --width 1200 --height 520

# M4.1 bridge review render (more cameras in docs/m4-rooms.md)
& $py tools/render.py build/starblock renders/m4-bridge.png --pos 84.0 64.6 -3.5 --target 88.5 64.2 0.5 --fov 85 --width 800 --height 500 --spp 128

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
- [`docs/coordinates.md`](docs/coordinates.md) — confirmed coordinate convention, envelope,
  terrain and part extents.
- [`docs/m1-silhouette.md`](docs/m1-silhouette.md) — M1 design, part profiles, citations,
  verification record.
- [`docs/m2-exterior.md`](docs/m2-exterior.md) — M2 palette, exterior features, M4.1 exterior
  revisions, symmetry rules, verification record.
- [`docs/m3-interior.md`](docs/m3-interior.md) — M3 deck grid, corridor rules, turbolift
  shaft/stop coordinates, M4.1 corridor walls, verification record.
- [`docs/m4-rooms.md`](docs/m4-rooms.md) — M4/M4.1 room manifest, anchors, palette, terrain,
  verification record and render review notes (with remaining defects).
- [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md) — the M4 review checklist, M4.1
  implementation record, defaults used, skipped/simplified items and remaining render defects.
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  anvil packing fix, server notes, Chunky camera/scene gotchas and build commands.
