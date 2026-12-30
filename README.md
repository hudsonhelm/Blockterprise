# Blockterprise

A **Minecraft Java Edition** world named **Starblock** centred on the **USS Enterprise
NCC-1701-A** (Constitution-class refit) at **1 block = 1 metre** (~305 blocks long),
generated parametrically and validated headlessly so it opens in vanilla Minecraft with no
mods.

## Status

**M0 complete (2026-12-30).** Toolchain, custom world writer, headless server validation and
Chunky PNG rendering are working on a small spike world (`build/spike`):

- Target pinned: **Minecraft Java 26.4.1** (DataVersion 5141), **Java 25**, official Mojang
  server jar, **Chunky 2.5.0-SNAPSHOT.497.gfd83072**.
- Python generator writes a void creative world directly (`Anvil` chunks, `level.dat`,
  world-gen settings, game rules); **12/12** unit tests pass.
- Generated spike world loaded by the dedicated server; **12/12** RCON block/state
  assertions passed.
- `renders/spike.png` is the first visually verified render (platform, glass-windowed cube,
  corner light columns, oak stairs/slab).
- **Next:** M1 — parametric primitive silhouette of the Enterprise-A in `generator/`.

World name **Starblock** is locked; final test world path will be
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

# regenerate the M0 spike world into build/spike
& $py -m enterprise_a.spike

# run the unit tests
& $py -m pytest generator/tests

# render a review PNG (helper discovers chunks and verifies the image isn't blank)
& $py tools/render.py build/spike renders/spike.png --pos 36 96 46 --target 6 65 6 --spp 16

# standard views for M1 geometry checks
& $py tools/render.py build/starblock renders/m1-side.png --view side --bbox -152,0,-70,152,71,70
```

Local test server (headless, `127.0.0.1`, offline mode, RCON enabled; see
`docs/version-notes.md` for the config and the `--universe`/`--world` invocation):

```powershell
Set-Location tools\server
& ..\java\bin\java.exe -Xmx4G -jar server.jar --universe D:\Projects\Blockterprise\build --world spike nogui
```

## Key documents

- [`PROJECT_KICKOFF.md`](PROJECT_KICKOFF.md) — full brief: vision, reference dimensions,
  pipeline, environment audit, milestones.
- [`AGENTS.md`](AGENTS.md) — locked decisions, conventions and safety rules for sessions
  working in this repo.
- [`docs/version-notes.md`](docs/version-notes.md) — verified 26.4.1 world/chunk format,
  server notes, Chunky camera/scene gotchas and build commands.
