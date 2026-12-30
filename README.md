# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M1 complete (2026-12-30) — primitive silhouette.** The parametric Enterprise-A refit
silhouette is generated into `build/starblock` and verified:

- **Envelope (confirmed convention):** 1 block = 1 m; bow +X, stern −X, centreline Z = 0,
  keel Y = 0; exactly **305 × 71 × 141** blocks (`x[-152..152]`, `y[0..70]`, `z[-70..70]`).
  See [`docs/coordinates.md`](docs/coordinates.md).
- **Geometry:** lenticular saucer (radius 70.5, full 141-block beam), bridge and lower sensor
  domes, swept dorsal neck, teardrop secondary hull with forward deflector face, two swept
  pylon blades and two inboard warp nacelles (`Z ≈ ±50`); solid blocks in three concrete
  tones (white / light gray / gray) — 288,527 blocks, 138 chunks, 4 regions.
- **Verification:** **21/21** unit tests pass (12 Anvil/world + 9 silhouette geometry);
  **25/25** RCON block assertions pass on the headless 26.4.1 server via
  `tools/verify_m1.py`.
- **Renders reviewed:** `renders/m1-side.png`, `renders/m1-top.png`, `renders/m1-front.png`
  (Chunky, 16 spp) show refit side, top and front proportions; details in
  [`docs/m1-silhouette.md`](docs/m1-silhouette.md).
- **Earlier — M0 complete:** toolchain pinned to Minecraft Java **26.4.1** (DataVersion 5141),
  Java 25, official server jar, Chunky 2.5.0-SNAPSHOT.497.gfd83072; custom void-world writer
  and `renders/spike.png` verified (12/12 tests, 12/12 RCON checks).
- **Next:** M2 — exterior shell (plating palette, windows, registry, deflector dish, nacelle
  grilles, lights).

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

# regenerate the M1 Enterprise-A silhouette world into build/starblock
& $py -m enterprise_a.starblock

# run the unit tests (21 tests)
& $py -m pytest generator/tests

# headless-server validation of build/starblock (25 RCON block assertions;
# starts the local 26.4.1 server and stops it cleanly)
& $py tools/verify_m1.py

# review renders (helper discovers chunks and verifies the image isn't blank)
& $py tools/render.py build/starblock renders/m1-side.png --view side --bbox -152,0,-70,152,71,70 --spp 16 --width 960 --height 420
& $py tools/render.py build/starblock renders/m1-top.png --view top --bbox -152,0,-70,152,71,70 --spp 16 --width 960 --height 480
& $py tools/render.py build/starblock renders/m1-front.png --view front --bbox -152,0,-70,152,71,70 --spp 16 --width 640 --height 480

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
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  server notes, Chunky camera/scene gotchas and build commands.
