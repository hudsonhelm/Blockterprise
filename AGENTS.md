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
| World style | Creative, void/superflat, no terrain |
| First interior pass | 4-block floor-to-floor deck grid; rough signature rooms, rest placeholder shells |
| Turbolifts | Vanilla datapack; shafts/stops carved in initial build, logic in a later pass |
| Repository | `hudsonhelm/Blockterprise` on GitHub, branch `main` |

## Conventions

- **Coordinate convention (confirmed with the user 2026-12-30; final, see
  [`docs/coordinates.md`](docs/coordinates.md)):** ship long axis along **X** with the bow
  toward **+X** and stern toward **−X**, centreline at **Z = 0**, keel/lowest block at
  **Y = 0**, top of the bridge dome at **Y = 70** (top face `Y = 71`). Envelope is exactly
  **305 × 71 × 141** blocks: `x[-152..152]`, `y[0..70]`, `z[-70..70]`, symmetric about
  `Z = 0`. The 141-block beam is the saucer diameter; nacelles sit inboard at `Z ≈ ±50`.
- **Deck grid:** 4 blocks floor-to-floor (1 floor slab + 3 clear blocks).
- **Palette / style notes:** see `PROJECT_KICKOFF.md` §2; palette gets firmed up in `docs/`
  during M1–M2.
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

## Toolchain and commands (M2, verified 2026-12-30)

- Python venv: `generator\.venv\Scripts\python.exe` (`uv`-managed; numpy, nbtlib, Pillow,
  mcrcon, pytest). Tests: `& $py -m pytest generator/tests` (currently 35 tests).
- Ship generator: `& $py -m enterprise_a.starblock` writes the M2 exterior world into
  git-ignored `build\starblock` (overwrites); `--m1` writes the plain M1 silhouette.
  Geometry/profiles live in `generator\src\enterprise_a\ship.py`; the exterior shell pass
  lives in `generator\src\enterprise_a\exterior.py`.
- Java 25 portable JDK: `tools\java\bin\java.exe`.
- Official 26.4.1 server jar: `tools\server\server.jar`; config in git-ignored
  `tools\server\server.properties` (127.0.0.1, offline, RCON on 25575, creative, peaceful).
  Run from `tools\server` with `--universe D:\Projects\Blockterprise\build --world <name> nogui`.
- Server validation: `& $py tools\verify_m2.py` starts the server on `build\starblock`, runs
  70 read-only RCON block assertions, scans the server log for block/palette parse errors,
  then stops the server cleanly (temporary `forceload` of the ship chunks).
  `tools\verify_m1.py` is the historical M1 gate (25 assertions) and targets the `--m1`
  silhouette world. With no players online, manual RCON `execute if block` checks need
  `forceload add -160 -80 160 80` first.
- Renderer: `tools\render.py` wraps headless Chunky (`tools\chunky\`) and writes review PNGs
  to `renders/`; scratch goes to ignored `renders\_tmp\`. It sets `yClipMin`/`yClipMax` to
  cover the world — do not reuse hand-made scenes with those at 0 (renders come out blank).
  Standard views: `--view top|bottom|side|port|bow|front|iso|iso-aft|iso-bow` with
  `--bbox -152,0,-70,152,71,70` and optional `--roll <degrees>` (the camera helper fits
  screen/projected extents and adds depth radius so near geometry is not clipped).
- Format, camera-convention and gotcha details: [`docs/version-notes.md`](docs/version-notes.md).
- Never commit RCON passwords, world saves, server jars or `tools/` runtime downloads.

## Current status

- **2026-12-30 — M2 complete: exterior shell.** Repo at `D:\Projects\Blockterprise`,
  remote `https://github.com/hudsonhelm/Blockterprise` (`main`, SHA-256 object format).
  `exterior.py` builds on the untouched M1 geometry (`ship.py`, now exposing
  `build_silhouette_parts()` for per-block part labels) and writes the M2 world into
  `build\starblock` (288,081 blocks, 138 chunks, exact confirmed envelope **305 × 71 × 141**).
  Features: symmetric white/quartz/light-gray/gray aztec plating; blocky windows with
  `pearlescent_froglight` lit panes and black dark panes; `NCC-1701-A` registry on the
  saucer underside and both nacelle flanks; recessed blue-glowing deflector dish; blue
  inboard warp grilles over `sea_lantern`; red/orange bussard caps; red/orange impulse
  vents; bridge viewport band; lower sensor dome glow; stern shuttlebay hatch; port red /
  starboard lime / bow and tail white nav lights. Verified: **35/35** unit tests (12 world +
  9 M1 geometry + 14 M2 exterior), **70/70** RCON block assertions via `tools\verify_m2.py`
  with no server-log block/palette errors, and 14 `renders\m2-*.png` review renders inspected.
  Design/verification record: `docs\m2-exterior.md`. Next milestone: **M3 decks & shafts**
  (4-block deck grid, corridors, placeholder deck shells, turbolift shafts/stops).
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
