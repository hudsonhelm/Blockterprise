# Blockterprise

A **Minecraft Java Edition** world centred on the **USS Enterprise NCC-1701-A**
(Constitution-class refit) at **1 block = 1 metre** (~305 blocks long), generated
parametrically and validated headlessly so it opens in vanilla Minecraft with no mods.

## Status

**Setup only.** Repository structure, kickoff brief and project rules are in place.
Toolchain (Python generator venv, Java 21, official server jar, headless renderer) and the
first generated world are next — see the milestones in [`PROJECT_KICKOFF.md`](PROJECT_KICKOFF.md) §8.

## Layout

| Folder | Purpose |
|---|---|
| `generator/` | Python package (`enterprise_a`) that voxelises the ship and writes the world |
| `datapacks/` | Turbolift datapack source (vanilla Java) |
| `tools/` | Server start/stop, RCON assertions, render scripts, local test-server runtime |
| `build/` | Generated world / schematic output (reproducible, not tracked) |
| `renders/` | PNG previews used for visual review |
| `docs/` | Deck plan, palette, coordinate conventions, version notes |
| `backups/` | Zipped copies of world saves taken before overwrites (not tracked) |

## Key documents

- [`PROJECT_KICKOFF.md`](PROJECT_KICKOFF.md) — full brief: vision, reference dimensions,
  pipeline, environment audit, open questions, milestones.
- [`AGENTS.md`](AGENTS.md) — locked decisions, conventions and safety rules for sessions
  working in this repo.

## Building / running

Not wired up yet. M0 will pin the Minecraft target version and add the generator
environment, test-server scripts and renderer commands here.
