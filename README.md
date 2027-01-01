# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M7 Home Region complete and verified (2026-12-31).** The default world in
`build/starblock` now contains the M5 Enterprise-A ship/apron **and** a vanilla
**5,000 × 5,000** Home Region around it:

- **Home Region:** design bounds `X/Z -2500..2499`, written as 314 × 314 = **98,596 full
  chunks** in 100 region files, with a 12-block flat rim at the chunk edge; prebuilt bbox
  `x/z[-2512..2511], y[-24..70]`. Temperate mixed forest (100,342 trees: oak, birch,
  spruce, dark oak, plus a cherry grove at `(-80,650)`), a river between two lakes
  (195,997 water columns, surface `Y=-20`, max depth 3), rolling hills (surface `Y -23..-12`)
  fading to the flat meadow/rim, and the existing 20,000 × 20,000 border/flat generator
  beyond. The protected M5 apron `X[-256..255], Z[-176..175]` is unchanged; fresh-build M5
  chunks are byte-identical to `--no-m7` (704/704).
- **Living settlements:** riverside village at `(-300,575)` (12 houses, 18 beds, bell,
  crop field, 2 chicken yards/coops, 18 villagers, 26 cats, 58 chickens), plus mirrored
  farmsteads Westmere `(-500,-60)` and Eastfold `(500,40)` (4 buildings each, 5 beds,
  crop field, sheep/cow/pig/chicken pens, 5 villagers, 14 cats, 34 chickens and livestock
  each), connected by lit trails and an oak bridge at `X=-300, Z 420..460`. Totals:
  20 buildings, 10 pens, 29,644 overlay blocks, 40 block entities, **238 persistent passive
  entities** — **54 cats** (14 perched `NoAI`), **126 chickens**, 28 villagers, 12 sheep,
  10 cows, 8 pigs. No hostiles; world stays creative/peaceful with mob-spawning rules off.
  Beds are block states only (26.4.1 has no `minecraft:bed` block-entity type).
  Details: [`docs/m7-home-region.md`](docs/m7-home-region.md).
- **Ship/core (M5 follow-up, unchanged):** ship envelope exactly **305 × 71 × 141** blocks
  (`x[-152..152]`, `y[0..70]`, `z[-70..70]`); M5 apron has **1,068,075** blocks (166,955
  ship + 901,120 terrain), 704 chunks, 46 vanilla states, 204 datapack files, static lift
  cars at all 19 stops and the `datapacks/turbolift` datapack (Deck 1..15 + Bridge,
  Option A teleport-to-car, 20-tick cooldown, 80-tick auto-close, real `iron_door[open=true]`
  state changes). Details: [`docs/m5-turbolift.md`](docs/m5-turbolift.md) and
  [`docs/coordinates.md`](docs/coordinates.md).
- **Verification:** **114/114** unit tests pass (104 prior + 10 new M7 tests);
  **285/285** `tools/verify_m7.py` RCON checks pass (settlement blocks/block entities,
  entity totals/perched cats/persistence, no hostiles, bridge/river/lake depth, hills,
  trails, rim/seams, tree types, server-log scan); **2,236/2,236** `tools/verify_m4.py`
  and **2,659/2,659** `tools/verify_m5.py` pass on the M7 default world; all logs clean;
  historical gates `verify_m3.py` 1,190/1,190, `verify_m2.py` 72/72, `verify_m1.py` 25/25
  pass on their own worlds.
- **Render review:** M7 renders `renders/m7-village-iso.png`, `m7-village-top.png`,
  `m7-westmere-iso.png`, `m7-eastfold-iso.png`, `m7-bridge-river.png`,
  `m7-cherry-forest.png`, `m7-ship-meadow.png`; historical `renders/m4-*.png` and
  `m4-compare-*` / `m4-hull-smoothing-*` remain. Remaining M4/M5/M7 notes:
  [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md), [`docs/m4-rooms.md`](docs/m4-rooms.md),
  [`docs/m5-turbolift.md`](docs/m5-turbolift.md), [`docs/m7-home-region.md`](docs/m7-home-region.md).
- **Known limitations:** no Node/mineflayer bot is installed, so headless tests use a
  tagged armor stand and real button block-state changes rather than a mouse-driven client
  session; the 15 temporary stair flights remain; turbolift stop additions/relocations are
  deferred to a later iteration; M7 is not imported into saves yet.
- **Earlier — M4.1 complete (2026-12-31):** M4 review fixes plus user requests; historical
  record in [`docs/m4-review-fixes.md`](docs/m4-review-fixes.md) and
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
- **Next:** M6 — final packaging and handoff (final save name/import decision, README/how-to-play,
  package, optional gallery) remains pending; M7 Home Region is already implemented and
  verified on top of M5. Planned later iteration: add/relocate turbolift stops.

World name **Starblock** is locked; the current deliverable is in `build/starblock` with
the datapack at `build/starblock/datapacks/turbolift` and its checked-in source at
`datapacks/turbolift`. The current M7 build has **not** been copied into
`%APPDATA%\.minecraft\saves`; existing saves (including `Starblock 12-31.1` and
`Starblock 12-31.2`) are preserved. `tools\import_world.ps1` refuses to replace an existing
save unless `-Force` is passed, and with `-Force` it first backs the old save up into
`backups\` as a `.zip`.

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

# regenerate the default M7 world (M5 ship/apron + rooms + turbolift cars + datapack
# + M7 Home Region landscape/settlements) -> build/starblock
& $py -m enterprise_a.starblock

# M5-only world without the M7 landscape overlay (for comparison/historical runs)
& $py -m enterprise_a.starblock --no-m7

# refresh the checked-in canonical datapack source from the shared stop table
& $py -m enterprise_a.datapack --out datapacks/turbolift

# historical worlds: M4.1 without M5/datapack, M3 interior (verify_m3.py target),
# exterior-only M2, plain M1
& $py -m enterprise_a.starblock --m4
& $py -m enterprise_a.starblock --m3
& $py -m enterprise_a.starblock --m2
& $py -m enterprise_a.starblock --m1

# run the unit tests (114 tests)
& $py -m pytest generator/tests

# M7 Home Region headless-server validation of build/starblock (285 checks: settlements,
# entities/cats/chickens, no hostiles, river/lake/bridge, hills/trails/rims, trees, logs)
& $py tools/verify_m7.py

# M5 headless-server validation of build/starblock (2,659 RCON checks: datapack load,
# all stops, every same/cross-shaft pair, buttons/open-state doors/cooldown/relog,
# starts the local 26.4.1 server and stops it cleanly)
& $py tools/verify_m5.py

# M4.1 geometry/room gate on the default world (2,236 RCON block assertions,
# including the 20,000 x 20,000 world border and generated far-terrain probes)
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

# future save import (not done for this follow-up yet): backs up an existing target,
# then copies build/starblock into %APPDATA%\.minecraft\saves\<Name>; pick a fresh name
# unless you intentionally pass -Force
powershell -NoProfile -ExecutionPolicy Bypass -File tools\import_world.ps1 -Name "Starblock 12-31.3"

# exterior review render (use the ship bbox; terrain sits below Y=0)
& $py tools/render.py build/starblock renders/m4-exterior-side.png --view side --bbox -152,0,-70,152,71,70 --spp 64 --width 1200 --height 520

# M4.1 bridge review render (more cameras in docs/m4-rooms.md)
& $py tools/render.py build/starblock renders/m4-bridge.png --pos 84.0 64.6 -3.5 --target 88.5 64.2 0.5 --fov 85 --width 800 --height 500 --spp 128

# M7 Home Region review render (use --memory and --chunk-area on the large world;
# more M7 scenes in docs/m7-home-region.md)
& $py tools/render.py build/starblock renders/m7-ship-meadow.png --view iso --bbox "-380,-25,-230,380,75,290" --spp 16 --width 1400 --height 900 --chunk-area -448 -320 448 384 --memory 8G --threads 10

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
- [`docs/m5-turbolift.md`](docs/m5-turbolift.md) — M5 Option A turbolift cars, stop table,
  datapack design/controls, usage, extensibility, verification record and limitations.
- [`docs/m7-home-region.md`](docs/m7-home-region.md) — M7 Home Region bounds, terrain/tree
  generation, water/bridge, village/farmstead anchors, entities/block entities, safety,
  verification record and limitations.
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  anvil packing fix, server notes, Chunky camera/scene gotchas and build commands.
