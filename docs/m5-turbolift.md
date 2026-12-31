# M5 — Turbolift datapack (Option A)

**Status:** Complete 2026-12-31, verified on the headless Minecraft Java 26.4.1
server (DataVersion 5141, Java 25). The default `build/starblock` now contains
the M5 static cars and the packaged vanilla datapack `turbolift`.
**Option A** (confirmed by the user 2026-12-31) is a teleport-into-an-aligned-car
illusion: there is no animated travel through the shaft.

## What M5 adds to the world

`generator/src/enterprise_a/turbolift.py` runs after the unchanged M4.1 room
pass (`build_rooms_context()`) and derives everything from the shared
`interior.SHAFTS`/`STOPS` table. The M4.1 world functions remain untouched so
the historical `--m3`, `--m2`, `--m1` gates keep their original worlds; `--m4`
writes the M4.1 world without M5 or the datapack.

At every one of the 19 stops:

- **Static car floor:** solid `iron_block` in the 2×2 shaft interior cells
  (the protected M2 keel skin at trunk floor 2 stays `white_concrete`, and the
  saucer floor-42 interior cells are replaced with iron).
- **Sealed car walls/headroom:** the 2×2×3 car interior (three clear blocks
  above the floor) is preserved except for the selector button; the M2 shell
  and all M3/M4 corridor/room blocks remain unchanged.
- **Closed iron doors:** a 2-wide, 2-high pair of full-state `iron_door`
  blocks across the doorway (`facing=east`, `open=false`, `powered=false`;
  `hinge=left` for `z=-1`, `hinge=right` for `z=0`).
- **Car light:** a flush `pearlescent_froglight` in the wall opposite the
  doorway (`trunk`: `X=15`, `saucer`: `X=83`, at `Y=floor+2, Z=-1`).
- **Exterior call button:** a south-facing `oak_button` on the corridor wall
  beside the threshold — trunk stops at `(20, floor+2, -1)`, saucer stops
  floors 42–58 at `(78, floor+2, -1)`, and bridge deck 62 at its fallback
  alcove cell `(79, 64, -1)`.
- **In-car selector button:** a north-facing `oak_button` on the car wall at
  `(shaft.x0, floor+2, 0)`.
- **Deck indicator:** a stationary `text_display` entity tagged `tl_indicator`
  and `tl_stop_<id>` at the car centre `(x0+1, floor+2.55, 0)` showing
  `DECK <floor>` in aqua.

The M5 pass changes **205 cells** relative to M4.1 and creates **5 new vanilla
block states** (4 closed iron-door states + the south-facing call button),
taking the default world from 41 to **46 states**. No protected M2 block is
changed (protected set remains 59,249). Default `build/starblock` stats now:
**1,027,980 blocks** (166,955 ship + 861,025 terrain), 704 chunks, 4 regions,
ship envelope unchanged **305 × 71 × 141**, whole-world bbox unchanged
`x[-252..252], y[-24..70], z[-170..170]`, no block entities. The **204-file**
datapack is written into `build/starblock/datapacks/turbolift` after
`world.write()`; the checked-in canonical copy lives in `datapacks/turbolift/`
and is regenerated with `python -m enterprise_a.datapack`.

## Stop table and layout

Stop IDs are stable and generated in shaft/floor order from the single table:

| Stops | Shaft | Floors | Door wall X | Threshold X | Spawn (per stop) |
|---|---|---|---|---|---|
| 1–13 | trunk (`X 16..17, Z -1..0`) | 2,6,…,50 | 18 | 19 | `(16.5, floor+1, -0.5)` |
| 14–19 | saucer (`X 81..82, Z -1..0`) | 42,46,…,62 | 80 | 79 | `(81.5, floor+1, -0.5)` |

Stop IDs map to `(shaft, floor)` in `enterprise_a.turbolift.STOPS_BY_ID`;
deck 50 is trunk stop **13** and saucer stop **16**, joined by the existing
`X 19..79` deck-50 corridor. Button sites are resolved by
`resolve_layout()` from candidate lists against the rooms world: each placed
button must be air, unprotected, not already taken and supported by a non-air
wall block; if a future stop relocation leaves no valid site, generation
raises a clear error instead of writing a broken datapack.

## Datapack design (`datapacks/turbolift/`)

Pack format is **129** (26.4.1). All `.mcfunction` content is generated from
`STOPS`, `TurboliftLayout` and `SHAFTS` by `enterprise_a.datapack` — no stop
coordinate is hand-written in a function file. The generator emits:

- `pack.mcmeta` and the `minecraft` `load`/`tick` function tags;
- top-level functions `load`, `boot`, `join`, `relog`, `reset_player`,
  `deny_cooldown`, `select`, `spawn_indicators`, `tick`, `tick_buttons`,
  `tick_doors`;
- per-stop directories `call`, `call_button`, `close`, `go`, `indicator`,
  `menu`, `open`, `selector`, `selector_button`, `travel` (19 × 10 + 11 + 3 =
  **204 files**).

### Scoreboards

- `tl_select` (trigger): clickable-menu destination id; consumed by `select`,
  then reset to 0.
- `tl_cd` (dummy): travel cooldown, set to 20 ticks after each successful go.
- `tl_stop` (dummy): last arrived stop id.
- `tl_latch` (dummy): `$call_<id>` / `$sel_<id>` button rising-edge latches.
- `tl_timer` (dummy): `$door_<id>` door auto-close countdown (80 ticks).
- `tl_boot` (dummy): boot countdown/state (`5` after load → runs `boot` at 0
  → `-1` done). The 5-tick delay lets the load function's `forceload` chunks
  load before the old indicator entities are killed and respawned, preventing
  duplicate indicators across server restarts.
- `tl_leave` (`minecraft.custom:minecraft.leave_game`) and `tl_seen` (dummy):
  detect a relog when the tracked leave count changes.

### Tick flow

`tick.mcfunction` runs, in order: boot countdown/boot; adds 0 scores for `@a`
on all five per-player objectives; joins new players (`tag=!tl_ready` → `join`,
which records `tl_leave` into `tl_seen`, adds `tl_ready` and resets scores);
resets relogged players when `tl_leave != tl_seen`; decrements `tl_cd` for
players with 1..; dispatches `tl_select=1..` through `select`; re-enables the
trigger objective for `@a`; then `tick_buttons` and `tick_doors`.

- **Travel:** `travel/<id>` denies if `tl_cd >= 1`, otherwise `go/<id>` calls
  `open/<id>`, teleports `@s` to the exact car spawn with
  `execute at @s run tp @s X Y Z ~ ~` (preserving yaw/pitch), sets
  `tl_cd=20`, `tl_stop=<id>`, and shows a player actionbar `Deck <floor> - <Shaft>`.
  Opening a destination also sets that stop's `tl_timer=80` and ensures its
  indicator exists.
- **Doors:** `open/<id>` explicitly sets all four door cells to air (both
  halves for both `z` columns) and removes any dropped door item entities near
  the thresholds; `close/<id>` restores the exact full-state closed doors and
  clears the timer. `tick_doors` counts down the 80-tick timer and, when it
  reaches 0 with the door still open and no player within 2.3 blocks of the
  car centre, closes the doors. Closed doors never leave dropped items.
- **Buttons:** `tick_buttons` watches each real button block state.
  `powered=false` clears the latch; `powered=true` with latch 0 fires
  `call_button/<id>` or `selector_button/<id>` and sets latch 1, so holding a
  button or a lingering powered state does not retrigger. A call button opens
  that stop's doors and shows a nearby player an actionbar. A selector button
  opens the doors and shows players within 2.0 blocks of the car centre the
  clickable `tellraw` menu.
- **Menu / trigger:** each menu lists only destinations in the same shaft as
  aqua `[ Deck N ]` links with
  `click_event:{action:"run_command",command:"/trigger tl_select set <id>"}`;
  the deck-50 menus add a yellow hint to exit and cross the deck-50 corridor
  to the other shaft. `select` maps `tl_select` ids to `travel/<id>` and resets
  the trigger to 0. Cross-shaft travel is intentionally a two-leg route via
  the deck-50 corridor (travel to deck 50, exit, cross, call the other shaft's
  car, select the final deck).
- **Join/relog:** `join` also adds `tl_ready`; `relog` resets cooldown,
  trigger and stop scores. Both show a player-only actionbar notice.
- **Indicators:** `boot` kills all `tl_indicator` text displays and respawns
  one per stop via `indicator/<id>`. `load` force-loads the compact chunk
  window covering every stop's floor/door/light/button/indicator cells:
  `forceload add 15 -1 20 0` (trunk) and `forceload add 78 -1 83 0` (saucer),
  covering all runtime cells in chunks `x=0..1` and `x=4..5`, `z=-1..0`.

### How to use in game

1. Outside a car, press the wall call button beside the doorway; the iron
   doors open for 80 ticks (or until you enter/leave the 2.3-block car radius
   after the timer expires).
2. Step into the 2×2 car and press the wall selector button; click a deck link
   in chat. You are teleported into the destination car with your facing
   preserved, and its doors open so you can step out.
3. To change shafts, ride to **deck 50**, exit, cross the deck-50 corridor to
   the other shaft's car, press that car's call button, then use its selector.
4. Wait about one second (20 ticks) between trips; a second selection during
   cooldown shows `Turbolift busy - wait a moment`. Relogging clears the
   cooldown and stale scores. If a door timer expires while a player is still
   inside the car radius, the door waits until they step away.

## Extensibility for later stop additions/relocations

The current baseline intentionally ships on the existing two shafts / 19 stops.
For a later iteration that moves or adds stops, edit the shared table in
`interior.py` (`SHAFTS` / stop floors), regenerate the world and
`datapacks/turbolift`, and update the verification probes (`tools/verify_m3.py`,
`tools/verify_m4.py`, `tools/verify_m5.py` and generator tests) as noted in
`PROJECT_KICKOFF.md`. The M5 geometry, layout resolver and datapack generator
derive doors, floors, lights, buttons, indicators, menus, forceload bounds and
teleport targets from that table; no M5 function file needs hand-editing.
Stop IDs are assigned sequentially from the table order, so coordinate changes
that keep the same shaft/floor ordering preserve IDs; changing order or adding
stops changes ids and menus automatically.

## Verification record

Run with the project venv (`generator\.venv\Scripts\python.exe`):

- **Unit tests:** `python -m pytest generator/tests` — **102/102 pass** after
  adding `generator/tests/test_turbolift.py` (stop table, layout/button
  resolution, exact M5 world changes and palette/protected checks, datapack
  structure/table-driven coordinates/menu/forceload checks, checked-in
  datapack matches generator, writer cleanup). The original 92 tests continue
  to cover M0–M4.1 and the shared log filter.
- **M5 gate:** `python tools/verify_m5.py` — **2,659/2,659 RCON checks pass**
  with no block/palette, datapack/function or command errors in the server
  log. It verifies on the live headless 26.4.1 server: datapack enabled; all 8
  objectives; all 19 static cars, floors, lights, exact closed door states,
  call/selector buttons and supports, headroom, thresholds/lintels; one
  indicator per stop with exact position and `DECK N` aqua text; every
  destination arrival's exact spawn/cooldown/stop/rotation and door open/close
  restoration; cooldown denial and reset; join/relog reset functions; all
  ordered same-shaft stop pairs; deck-50 corridor floor/clearance geometry; all
  13×6 and 6×13 cross-shaft pairs via deck 50; physical call/selector buttons
  (including bridge deck 62 fallback) rising-edge latch/open/release; 80-tick
  auto-close with exact door restoration and no item drops; cleanup and final
  indicator count.
- **M4 gate on the M5 default world:** `python tools/verify_m4.py` —
  **2,191/2,191 pass**. Inherited M3 air probes at intentional M5 cells are
  expected to be the exact M5 floor/door/button states; M4 room, exterior and
  envelope checks are unchanged.
- **Historical worlds:** `verify_m3.py` **1,190/1,190**, `verify_m2.py`
  **72/72**, `verify_m1.py` **25/25** on freshly regenerated `--m3`, `--m2`,
  `--m1` worlds (then the default world is regenerated again with M5).
- **Log scan:** shared block/palette scan plus M5 datapack/function/command
  patterns; only the known benign `oshi...Win32Exception 0x00000057 (87)`
  startup line is ignored.

### Known limitations / deferred items

- **No Node/mineflayer client bot** is installed in this workspace, so the
  automated gates drive the generated functions with a tagged armor stand and
  update real button block states to exercise the datapack's own tick handlers.
  A real client's mouse click on the `tellraw` menu and the player-only
  `leave_game` stat/relog path are generated/parsed-validated and covered by
  function tests, but not exercised through a live client connection. The
  generated tellraw `click_event` command was parsed on the live 26.4.1 server.
- The 15 temporary stair flights and the existing rooms/corridors are unchanged
  in M5. Whether the stairs stay after lifts work remains an open decision for
  M5/M6.
- Stop additions/relocations are deferred to the later iteration after this
  baseline; update the shared table, probes/tests and import a new save
  version when doing so.
- The M5 build has **not** been copied into `%APPDATA%\.minecraft\saves` yet;
  the existing `Starblock 12-31.1` save is preserved. Final delivery
  naming/packaging is M6.
