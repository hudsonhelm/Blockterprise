# M5 — Turbolift datapack (Option A)

**Status:** Complete 2026-12-31, verified on the headless Minecraft Java 26.4.1
server (DataVersion 5141, Java 25). The default `build/starblock` contains the M5
static cars and the packaged vanilla datapack `turbolift`.
**Option A** (confirmed by the user 2026-12-31) is a teleport-into-an-aligned-car
illusion: there is no animated travel through the shaft. The 2026-12-31 follow-up
adds sequential deck labels (**Deck 1**..**Deck 15**, **Bridge**), preserves real
doors when opening (`iron_door[open=true]`), and expands the land area to
**20,000 × 20,000** via flat generator layers + world border.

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
- **Iron doors:** a 2-wide, 2-high pair of full-state `iron_door` blocks across
  the doorway (`facing=east`, `powered=false`; `hinge=left` for `z=-1`,
  `hinge=right` for `z=0`). They start closed (`open=false`); opening sets the
  same door blocks to `open=true` in place, and closing restores `open=false`.
- **Car light:** a flush `pearlescent_froglight` in the wall opposite the
  doorway (`trunk`: `X=15`, `saucer`: `X=83`, at `Y=floor+2, Z=-1`).
- **Exterior call button:** a south-facing `oak_button` on the corridor wall
  beside the threshold — trunk stops at `(20, floor+2, -1)`, saucer stops
  floors 42–58 at `(78, floor+2, -1)`, and bridge deck 62 at its fallback
  alcove cell `(79, 64, -1)`.
- **In-car selector button:** a north-facing `oak_button` on the car wall at
  `(shaft.x0, floor+2, 0)`.
- **Deck indicator:** a stationary `text_display` entity tagged `tl_indicator`
  and `tl_stop_<id>` at the car centre `(x0+1, floor+2.55, 0)` showing the
  sequential label in aqua: `DECK 1`..`DECK 15` or `BRIDGE`.

Deck names are sequential from the bottom: floor `Y=2` is **Deck 1**, `Y=6` is
**Deck 2**, …, `Y=58` is **Deck 15**, `Y=62` is **Bridge**, and physical floor
50 is **Deck 13**. The same labels are used in indicators, actionbars, menus and
3x3 floor glyphs (`1`..`15`, bridge `BR`).

The M5 pass changes **205 cells** relative to M4.1 and creates **5 new vanilla
block states** (4 iron-door states + the south-facing call button), taking the
default world from 41 to **46 states**. No protected M2 block is changed
(protected set remains 59,249). Default fresh `build/starblock` stats now:
**1,068,075 blocks** (166,955 ship + 901,120 prebuilt terrain), 704 chunks, 4
regions, ship envelope unchanged **305 × 71 × 141**, prebuilt world bbox
`x[-256..255], y[-24..70], z[-176..175]`. Terrain is a **20,000 × 20,000**
world-bordered land area (`X/Z -10000..+10000`); the near-ship patch is
chunk-aligned and the rest is generated on demand by matching flat layers, so
there are no terrain holes at chunk seams. No block entities. The **204-file**
datapack is written into `build/starblock/datapacks/turbolift` after
`world.write()`; the checked-in canonical copy lives in `datapacks/turbolift/`
and is regenerated with `python -m enterprise_a.datapack`.

## Stop table and layout

Stop IDs are stable and generated in shaft/floor order from the single table:

| Stops | Shaft | Floors | Deck labels | Door wall X | Threshold X | Spawn (per stop) |
|---|---|---|---|---|---|---|
| 1–13 | trunk (`X 16..17, Z -1..0`) | 2,6,…,50 | Deck 1..Deck 13 | 18 | 19 | `(16.5, floor+1, -0.5)` |
| 14–19 | saucer (`X 81..82, Z -1..0`) | 42,46,…,62 | Deck 11..Deck 15, Bridge | 80 | 79 | `(81.5, floor+1, -0.5)` |

Stop IDs map to `(shaft, floor)` in `enterprise_a.turbolift.STOPS_BY_ID`;
**Deck 13** (physical floor 50) is trunk stop **13** and saucer stop **16**,
joined by the existing `X 19..79` floor-50 corridor. Button sites are resolved by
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
  `tl_cd=20`, `tl_stop=<id>`, and shows a player actionbar such as
  `Deck 1 - Trunk` or `Bridge - Saucer`. Opening a destination also sets that
  stop's `tl_timer=80` and ensures its indicator exists.
- **Doors:** `open/<id>` sets all four door cells (both halves for both `z`
  columns) to the exact full-state `iron_door[...,open=true,powered=false]`
  blocks in place; the real door blocks are never replaced with air and no
  dropped items are created. `close/<id>` restores the exact full-state
  `open=false` doors and clears the timer. `tick_doors` counts down the 80-tick
  timer and, when it reaches 0 with a door still `iron_door[open=true]` and no
  player within 2.3 blocks of the car centre, closes the doors. Because the
  destination door is moved to its open state rather than destroyed, selecting
  a deck never removes the door at the arrival car.
- **Buttons:** `tick_buttons` watches each real button block state.
  `powered=false` clears the latch; `powered=true` with latch 0 fires
  `call_button/<id>` or `selector_button/<id>` and sets latch 1, so holding a
  button or a lingering powered state does not retrigger. A call button opens
  that stop's doors and shows a nearby player an actionbar. A selector button
  opens the doors and shows players within 2.0 blocks of the car centre the
  clickable `tellraw` menu.
- **Menu / trigger:** each menu lists only destinations in the same shaft as
  aqua `[ Deck N ]` / `[ Bridge ]` links with
  `click_event:{action:"run_command",command:"/trigger tl_select set <id>"}`;
  the Deck 13 (floor 50) menus add a yellow hint to exit and cross the Deck 13
  corridor to the other shaft. `select` maps `tl_select` ids to `travel/<id>`
  and resets the trigger to 0. Cross-shaft travel is intentionally a two-leg
  route via the Deck 13 (floor 50) corridor (travel to Deck 13, exit, cross,
  call the other shaft's car, select the final deck).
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
3. To change shafts, ride to **Deck 13** (physical floor 50), exit, cross the
   Deck 13 corridor to the other shaft's car, press that car's call button, then
   use its selector.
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

- **Unit tests:** `python -m pytest generator/tests` — **104/104 pass**
  (14 Anvil/world + 9 M1 + 15 M2 + 13 M3 + 38 M4/M4.1 rooms + 4 log-filter +
  11 M5 turbolift, including sequential deck labels and flat-generator/world
  border round-trip). `generator/tests/test_turbolift.py` covers the stop
  table, layout/button resolution, exact M5 world changes and
  palette/protected checks, datapack structure/table-driven
  coordinates/menu/forceload checks, checked-in datapack matches generator,
  and writer cleanup.
- **M5 gate:** `python tools/verify_m5.py` — **2,659/2,659 RCON checks pass**
  with no block/palette, datapack/function or command errors in the server
  log. It verifies on the live headless 26.4.1 server: datapack enabled; all 8
  objectives; all 19 static cars, floors, lights, exact closed door states,
  call/selector buttons and supports, headroom, thresholds/lintels; one
  indicator per stop with exact position and sequential `DECK 1`..`DECK 15` /
  `BRIDGE` aqua text; every destination arrival's exact spawn/cooldown/stop/
  rotation and exact `open=true`/closed door restoration (destinations stay
  real iron doors, never air); cooldown denial and reset; join/relog reset
  functions; all ordered same-shaft stop pairs; Deck 13 (floor 50) corridor
  floor/clearance geometry; all 13×6 and 6×13 cross-shaft pairs via floor 50;
  physical call/selector buttons (including bridge fallback) rising-edge
  latch/open/release; 80-tick auto-close with exact door restoration and no
  item drops; cleanup and final indicator count.
- **M4 gate on the M5 default world:** `python tools/verify_m4.py` —
  **2,236/2,236 pass**. Inherited M3 air probes at intentional M5 cells are
  expected to be the exact M5 floor/door/button states; added probes confirm
  the prebuilt chunk-aligned terrain corners, seamless generated adjacent
  chunks, far generated terrain near all four border corners, and
  `worldborder get` = 20000. M4 rooms, exterior and envelope checks are
  unchanged.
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
- This follow-up build has **not** been copied into `%APPDATA%\.minecraft\saves`
  yet; existing saves (`Starblock 12-31.1`, `Starblock 12-31.2`) are preserved.
  Final delivery naming/packaging is M6.
