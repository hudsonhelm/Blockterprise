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

- **Coordinate convention (proposal — confirm before M1 geometry is finalised):** ship long
  axis along **X**, centreline at **Z = 0**, keel/lowest point at **Y = 0**, top of saucer
  around Y ≈ 71. Record the final convention in `docs/`.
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

## Toolchain and commands (M0, verified 2026-12-30)

- Python venv: `generator\.venv\Scripts\python.exe` (`uv`-managed; numpy, nbtlib, Pillow,
  mcrcon, pytest). Tests: `& $py -m pytest generator/tests`.
- Java 25 portable JDK: `tools\java\bin\java.exe`.
- Official 26.4.1 server jar: `tools\server\server.jar`; config in git-ignored
  `tools\server\server.properties` (127.0.0.1, offline, RCON on 25575, creative, peaceful).
  Run from `tools\server` with `--universe D:\Projects\Blockterprise\build --world <name> nogui`.
- Renderer: `tools\render.py` wraps headless Chunky (`tools\chunky\`) and writes review PNGs
  to `renders/`; scratch goes to ignored `renders\_tmp\`. It sets `yClipMin`/`yClipMax` to
  cover the world — do not reuse hand-made scenes with those at 0 (renders come out blank).
- Format, camera-convention and gotcha details: [`docs/version-notes.md`](docs/version-notes.md).
- Never commit RCON passwords, world saves, server jars or `tools/` runtime downloads.

## Current status

- **2026-12-30 — M0 complete.** Repo at `D:\Projects\Blockterprise`, remote
  `https://github.com/hudsonhelm/Blockterprise` (`main`, SHA-256 object format). Target
  pinned to Minecraft Java **26.4.1** / Java 25. Python generator writes a void creative
  world (`generator\src\enterprise_a\{anvil,world,spike}.py`); 12/12 unit tests pass.
  M0 spike world (`build\spike`) passed 12/12 RCON block/state assertions on the headless
  server and rendered to `renders\spike.png` (visually checked). World name locked:
  **Starblock**. Next milestone: **M1 primitive silhouette** in `generator/`.
- **Earlier 2026-12-30:** Repo folder set up, kickoff doc moved in, git initialised and
  pushed. Minecraft Java + Bedrock are installed and signed in on this PC; no
  `.minecraft\saves` folder existed at audit time (final Starblock save is not delivered
  yet).
