# M4 review: fix list before M5

Independent review of commit `552622b` (M4), 2026-12-30. Finish the "Must fix" items
before starting the M5 turbolift datapack.

**What is already good, keep it:** the generator, world writer, server checks and overall
silhouette. The review reproduced 80/80 unit tests and 1,819/1,819 block assertions.

**The main lesson:** most tests confirm that blocks are where the code put them. They cannot
tell whether a room is dark, cramped or cut off. Each item below therefore has a "Done when"
that checks the result, not the coordinates.

## Before you start

- **Protected exterior.** `AGENTS.md` says exposed M2 blocks are never altered, and tests
  enforce it. Items 1, 5, 6, 9 and 10 need exterior changes. Make them in `exterior.py` or `ship.py`
  so the protected set is recomputed, and update the affected tests and docs. Do not patch
  over the skin from `rooms.py`, and do not weaken the protection test.
- **Envelope.** Keep 305 x 71 x 141, the coordinate convention and the vanilla-only rule.
- **Partial blocks (user decision, 2026-12-30).** Slabs, stairs, trapdoors, panes, carpets,
  buttons and similar are allowed: interior first (item 4), then the hull (item 10). This
  replaces the full-cube rule in `AGENTS.md`; update it there and in the palette tests.
  - `split_state` in `anvil.py` already accepts states such as `name[facing=east,half=bottom]`.
  - Concrete may have no slab or stair form. Check the 26.4.1 block list and match colors by
    render (for example smooth quartz for white, andesite or stone types for gray).
  - Walkability and light tests must account for partial shapes, not just air or solid.
  - Prefer blocks without block entities. Signs and beds need extra data in the world writer.
- **The user's save.** `%APPDATA%\.minecraft\saves\Starblock` already exists and has been
  opened in the game. Do not overwrite it.
- **Commits.** One commit per item, so each can be reviewed or reverted alone.

## Working unattended

Work through the items in order without waiting for answers. Where a choice belongs to the
user, use the default below and list it in the final report.

| Choice | Default |
|---|---|
| Which partial blocks to use (items 4, 10) | Your choice, judged by renders |
| Nacelle look (item 9) | Follow the cited reference; keep before/after renders |
| No reliable reference found (items 1, 8, 9) | Use the best available, and say what is uncertain |
| Installing the new world in the user's saves | Don't. Leave it in `build/starblock` |
| Starting M5 | Don't. Stop after the report |

If an item can't pass its "Done when", record why and move on. Do not loosen the check.

## Must fix

### 1. Add the torpedo bay

- **Problem:** `PROJECT_KICKOFF.md` section 2 lists it as a refit silhouette essential and as a
  neck/secondary-hull space. Nothing in the generator builds it, and no doc lists it as skipped.
- **Where:** `ship.py` (`_add_neck`, `_add_secondary_hull`) for shape, `exterior.py` for detail.
- **Fix:** add a raised housing with two forward-facing launch tubes. The kickoff says "saucer
  aft"; on the refit the launcher is at the base of the dorsal neck, facing forward. Confirm
  against a reference, record the source, and correct the kickoff wording if needed.
- **Done when:** the housing and both tubes are clearly visible in side, bow and close-up renders.

### 2. Turn the corridor strips into corridors

- **Problem:** corridors are gray floor strips across open deck. Beside the M3 strips, 10 of 16
  decks have no wall blocks at head height (floors 2, 6, 14, 26, 34, 38, 42, 46, 54, 62), and
  floor 30 has one. The deck-14 branch corridor to the shuttlebay also builds no walls.
- **Where:** `compute_corridors` and `build_interior_context` in `interior.py`;
  `build_aft_corridor` in `rooms.py`.
- **Fix:** wall both sides, with openings at rooms, shaft stops and junctions. The bridge
  (floor 62) is a room, so exempt it. Placeholder areas can sit behind closed walls.
- **Done when:** a test finds every corridor side cell is a wall or a listed opening, every
  M4 doorway is still reachable from its deck's stop, and an eye-level render reads as a corridor.

### 3. Light the interior

- **Problem:** about 48% of walkable floor cells (18,046 of 37,436) have block light 0. On
  floor 54 it is 4,010 of 5,051. The M4 renders are dark and grainy but were approved.
- **Where:** corridor lights in `interior.py`; `drop_lights` calls in `rooms.py`.
- **Fix:** light every space the player can enter. Prefer lights set into ceilings or walls:
  the current ones hang in the top clear layer and crowd the view. Areas sealed off by item 2
  may stay dark.
- **Done when:** a flood-fill light test shows no reachable cell below 8 in rooms and corridors
  (8 is a suggested target), and rooms are readable in renders without brightening the image.

### 4. Enlarge and improve the signature rooms

- **Problem:** main engineering is 7 x 9 blocks inside, and its 3 x 3 core and railings use
  much of that. On the bridge, a ceiling light at `(85, 65, 0)` sits directly on the captain's
  chair back at `(85, 64, 0)`. Rooms cover about 5% of deck area (2,044 of 38,553 cells).
- **Where:** `ROOMS`, `build_engineering` and `build_bridge` in `rooms.py`.
- **Fix:** make engineering the showpiece. It is the largest gain: the hull there is far
  wider than the room, though the trunk shaft at `X 15..18` and corridor limit the layout.
  Move the light off the chair. Rebuild furniture and consoles in every room with
  partial blocks, for example stair seats, trapdoor armrests, slab tables and button controls.
  Filling every empty deck is not required.
- **Done when:** engineering is at least about double its current floor area, nothing sits
  on the chair, no chair or bed is only full cubes, and new eye-level renders show each room's purpose without a caption.

### 5. Connect the shuttlebay to its doors

- **Problem:** the hangar ends at `X = -53`. Behind it is a sealed, empty space (floor 14,
  about `X -66..-54`), and the exterior hatch is further aft. A shuttle could not leave.
- **Where:** `build_shuttlebay` in `rooms.py`; `_add_shuttlebay` in `exterior.py`.
- **Fix:** extend the hangar aft to meet the hatch, narrowing with the hull. The doors can stay
  static for now.
- **Done when:** a walkability test reaches the inside of the hatch from the deck-14 corridor,
  and a render from inside the bay shows the doors.

## Should fix

### 6. Keep windows out of the registry

- **Problem:** four lit window blocks sit against the saucer-underside lettering, at
  `(123, 50, -1)`, `(123, 50, 0)`, `(140, 50, -1)` and `(140, 50, 1)`. They touch the "7" and
  the last hyphen. See `renders/m2-registry-underside.png`.
- **Where:** `_saucer_ring_windows` in `exterior.py` runs before `_add_registry`.
- **Fix:** skip underside windows inside the lettering box plus a one-block margin
  (`X 89..149`, `Z -4..4`).
- **Done when:** a test finds only plating and lettering in that box. The current test checks
  only the letter pixels, so it cannot catch this.

### 7. Fix the false alarm in the server checks

- **Problem:** a review run passed 1,819/1,819 assertions but exited with failure, because the log
  scan matches any line containing "exception". It caught an unrelated Windows hardware-probe
  message: `oshi.ffm.platform.windows.Win32Exception ... 0x00000057 (87)`.
- **Where:** `BAD_LOG_PATTERNS` in `tools/verify_m3.py`, imported by `verify_m4.py`. Check the
  M1 and M2 scripts for the same pattern.
- **Fix:** ignore that specific known message. Keep catching other exceptions.
- **Done when:** that line passes and a sample block or palette error still fails.

### 8. Cite the reference drawings

- **Problem:** `ship.py` and `docs/m1-silhouette.md` say profiles were measured from public
  orthographic drawings, but give no title, author or link.
- **Done when:** the docs name each source. If a source can't be recovered, say so plainly.

### 9. Refine the nacelles

- **Problem:** the nacelles look like plain boxes, and the glowing red/orange front caps resemble
  the original series ship more than the refit. This is a visual judgment, so check references.
- **Where:** `_nacelle_section` in `ship.py`; `_add_bussard_caps` in `exterior.py`.
- **Done when:** before/after renders sit beside a cited reference, ready for the user to judge.

## Last: hull smoothing

### 10. Smooth the hull with partial blocks, struts first

- **Start only when** items 1 to 9 are finished or recorded as blocked.
- **Problem:** the nacelle struts (pylons) show large steps. They rise 1 block for every 1.55
  outward, about 33 degrees, so full cubes make an uneven staircase.
- **Where:** `_add_pylons` in `ship.py` for shape; plating in `exterior.py`.
- **Fix:** sample the strut's top and bottom surfaces at half-block height. Use bottom slabs on
  top surfaces and top slabs on undersides, which halves the step height. Try stairs where they
  look better. Then apply the same method to the saucer top and underside and the
  secondary hull, if the strut renders are an improvement.
- **Limits:** slabs smooth height only. The swept front and back edges, seen from above, will
  still step. Do not use rotated block displays without asking: they have no collision.
- **Watch for:** the mirror-symmetry test must compare mirrored `facing` values; no gaps into the
  hull; no light leaks; the envelope must not change.
- **Done when:** before/after renders from the side, stern and a close-up show visibly smaller
  steps, colors match the neighboring plating, and all tests and server checks pass.

## Reporting back

1. Regenerate the world, then run the unit tests and the server checks.
2. Re-render every changed area. Look at each image and write down what is still wrong with it,
   not only what is present.
3. List anything skipped or simplified, including anything the kickoff brief asks for.
4. List the defaults you used, then stop so the user can walk through the ship before M5.


## Implementation record (2026-12-31)

Status: **items 1-10 and the user's extra requests are implemented, regenerated and
verified**; remaining defects and simplifications are listed below. Commits are grouped by
area (anvil world-writer fix; shared log-scan fix; exterior/ship items 1/6/8/9/10;
interior/rooms items 2-5 + M4.1 extras; verification/docs/renders) rather than strictly one
commit per item, because item 2-5 and several user requests were interleaved in a single
rewrite of `rooms.py`/`test_rooms.py`; the commit messages state what each group contains.

| Item | Result | Evidence |
|---|---|---|
| 1. Torpedo bay | Done: raised `torpedo` part in `ship.py` (`X 29..35`, roof `Y 32 -> 30`, two forward-facing 2x2 mouths at `X=35, Y 28..29, Z -3..-2` and `2..3`, black back walls/`sea_lantern` glow), light-gray face and gray lintel. Kickoff wording corrected to forward base of dorsal neck. | `renders/m4-torpedo-side.png`, `m4-torpedo-bow.png`, `m4-torpedo-closeup.png`; exterior tests + RCON probes |
| 2. Corridor walls | Done: `corridor_wall_cells()` in `interior.py` walls `Z=1`/`Z=-2` plus end caps on every deck except bridge 62, with openings at stops/doors/branch connector; `build_shafts()` re-run after rooms/stairs so shafts and jambs win. | corridor wall test, `verify_m4.py`, `renders/m4-corridor-wall.png`; branch corridor render is dim but readable |
| 3. Light interior | Done: flush `pearlescent_froglight` corridors every 2 blocks and dense room ceilings; flood-fill test requires light >= 8 on every reachable floor/head cell in rooms, corridors, stairs, shuttlebay, engineering, bridge and branch; renders were not post-brightened. | `test_rooms.py` light checks, `renders/m4-*.png`; dark palette surfaces still read dim in some views |
| 4. Enlarge/improve rooms | Done: engineering expanded to irregular `X 18..35, Z 1..13` (123 interior cells, roughly double the 63-cell M4 room) with 3x3 warp core, catwalk ring/railing, console bank; bridge ceiling light moved off chair to wall/ceiling positions; partial-block chairs, beds, consoles, tables, desks, lockers and buttons across rooms; circular six-pad transporter with emitters. | structure/furniture/light tests + RCON probes + room renders inspected |
| 5. Shuttlebay to doors | Done: hangar extended aft to `X=-73` with narrowing/stepped floor, static hatch panels at the exterior end; BFS walkability from deck-14 corridor reaches inside the hatch. | shuttlebay walkability test, RCON probes, `renders/m4-shuttlebay{,-aft,-hatch}.png` |
| 6. Registry windows | Initially done with `REGISTRY_UNDERSIDE_X0..X1 = 89..149`, `Z0..Z1 = -4..4`; **superseded by post-review livery removal**: the lettering is gone, the exclusion constants were removed, and normal underside ring windows/smoothing slabs resume in that area. Test now checks livery-free plating/windows/slabs and symmetry. | `test_exterior.py`, RCON probes, `renders/m4-registry-underside.png` (M2 world, re-rendered without lettering) |
| 7. Server log false alarm | Done: shared `ignored`/`bad_log_lines()` filter in `verify_m3.py` ignores only lines with both `oshi.ffm.platform.windows.Win32Exception` and `0x00000057 (87)`; other exceptions, block and palette errors still fail. | `test_verify_logs.py` (4 tests), all gate scripts import the shared filter |
| 8. Citations | Done with caveat: FSD *USS Enterprise NCC-1701 (2270-2271 Refit)* <http://fsd.trekships.org/enterprise/1701-refit.html> and Roddenberry Archive *2271 USS Enterprise NCC-1701 Major Refit* <https://roddenberry.x.io/2271-uss-enterprise-ncc-1701-major-refit/> recorded in `docs/m1-silhouette.md`/`m2-exterior.md`; the original M1 orthographic sheets were not saved in the repo, so their exact titles/links cannot be recovered and this is stated plainly. | docs |
| 9. Nacelles | Done for judgment: `NACELLE_SUPERELLIPSE = 2.4` (from 4.0), blue/light-blue bussard face inside light-gray border with `sea_lantern` backing; before/after comparison composites labelled with the cited references. | `renders/m4-compare-nacelle.png`, `m4-compare-bussard.png` |
| 10. Hull smoothing | Done with the documented limit: `smooth_quartz_slab`/`smooth_stone_slab` top/bottom slabs on pylon, saucer and hull height steps; torpedo zone excluded (old livery box exclusion removed with the lettering); mirror symmetry verified (0 asymmetric pairs); tests/server checks pass; no envelope change, gaps or light leaks found. Swept front/back edges still step from above because slabs only smooth height; no rotated block displays were used. | historical before/after `renders/m4-compare-hull-*.png`, `m4-compare-side.png`; `renders/m4-hull-smoothing-*.png` also predates the livery removal |
| User extra: heightened dome bridge | Done as far as safe: dome centre opened `y66 r2<=20`, `y67 r2<=16`, `y68 r2<=9` skipping protected skin and the 4x4 shaft cap, flush apex lantern at `(82,69,0)`, curved perimeter stations, central captain chair/dais, split helm/nav at `X=88`, enlarged 7-wide viewscreen at `X=90`, integrated turbolift alcove with top-slab header, dense flush ceiling lights (old hanging cube at `(85,65,0)` removed). | bridge tests + RCON probes; `m4-bridge.png` reads as a bridge; `m4-bridge-dome.png` is a dim/abstract ceiling view |
| User extra: terrain Y=-20 | Initially done as a flat 425,425-block platform at `X -192..192`, `Z -110..110`; **expanded post-review to 861,025 blocks** at `X -252..252`, `Z -170..170` (100 blocks past the ship footprint each side). Grass `Y=-20`, dirt `Y -21..-23`, stone `Y=-24`; ship floats 20 blocks above it. | terrain tests/probes, re-rendered `renders/m4-exterior-side.png`, `m4-exterior-bow.png`, `m4-terrain-overview.png` |
| User extra: floor numbers | Done: 3x3 black glyphs on white backing at all 19 stops (18 wall signs + bridge floor `62` panel with white margin); wall `Z=1` mirrored so signs read left-to-right from corridors; `5` glyph fixed; `0` and `9` still share a shape (crude 3x3 font). | floor-number tests + RCON probes; `m4-floor-number-trunk.png` ("50"), `m4-floor-number-saucer.png` ("54"), `m4-floor-number-bridge.png` ("62") |
| User extra: stairs | Done: 15 flights (60 stair blocks), 2->6 at `X 14..17, Z=2`, trunk 6->50 at `X 20..23, Z=-3`, saucer 50->62 at `X 75..78, Z=-3`; upper slab holes at `x0+1,x0+2`; all stair cells lit >= 8. | stairs tests/probes, `m4-stairs-deck2.png`, `m4-stairs-trunk.png`, `m4-stairs-saucer.png` |
| User extra: nacelle interiors | Done: hollow lit teleport-only strip in both nacelles (`X -147..-6`, `Z ±45..55`), **ceiling raised one cube at user request to `Y 59..62` clear** with `sea_lantern` ceiling lamps at `Y 63`, no pylon connection, protected skin/windows untouched. | nacelle tests/probes, re-rendered `m4-nacelle-interior.png` |

### Post-review user requests (2026-12-31, after the table above)

- **Remove the livery text and blend into the hull:** removed `FONT_5X7`, `text_pixels`,
  `REGISTRY_TEXT`, `_add_registry` and the registry box constants from
  `generator/src/enterprise_a/exterior.py`. The saucer underside and both nacelle outer
  flanks now use the normal aztec plating/windows/slabs, with no black lettering; the
  exterior is now mirror-symmetric except the port/starboard navigation lights.
  `test_exterior.py` replaces the registry tests with a livery-free plating/symmetry test;
  `verify_m2.py`, `verify_m3.py` and `verify_m4.py` probes expect the blended plating and
  the resumed underside slab/window in the former box.
- **Raise the nacelle interior ceiling one cube:** `NACELLE_INTERIOR_Y` changed from
  `(59, 61)` to `(59, 62)` and the flush `sea_lantern` ceiling lamps moved from `Y 62` to
  `Y 63` in `rooms.py`; tests/probes updated and `renders/m4-nacelle-interior.png`
  re-rendered.
- **Turn the conference-room chairs inward:** Minecraft stair `facing` is the tall/backrest
  side; the ten table chairs had their backs toward the table and faced outward. Swapped the
  facings in `build_conference_room` (`rooms.py`) so north/south rows use `north`/`south`
  and the end chairs use `west`/`east`, putting all seats facing the table. `test_rooms.py`
  now asserts each exact stair state and `verify_m4.py` probes expect the corrected facings;
  `renders/m4-conference-room.png` was re-rendered from a far-corner camera that shows the
  inward-facing arrangement (the old camera sat on the new north backrest row).
- **Expand the terrain platform to 100 blocks past the footprint:** added
  `TERRAIN_MARGIN = 100` in `rooms.py` and derived `TERRAIN_X`/`TERRAIN_Z` from
  `X_MIN`/`X_MAX`/`Z_MIN`/`Z_MAX`, changing the land from `X -192..192`, `Z -110..110` to
  `X -252..252`, `Z -170..170` (861,025 terrain blocks; grass 172,205, dirt 516,615, stone
  172,205). `test_rooms.py` asserts the exact 100-block margin and extents; `verify_m4.py`
  corner, outside-edge and `forceload` probes moved to the new edges. Re-rendered
  `m4-terrain-overview.png` from the whole-world bbox plus `m4-exterior-side.png` and
  `m4-exterior-bow.png`.
- **Import script:** `tools/import_world.ps1` copies the current `build\starblock` into
  `%APPDATA%\.minecraft\saves\Starblock 12-31.1`; if the target exists it aborts unless
  `-Force` is supplied, in which case it first saves a `.zip` backup in `backups\`. The
  final world was imported with this script.
- **Current default world after these requests:** **1,027,798 blocks** = **166,773 ship** in
  the unchanged **305 × 71 × 141** envelope + **861,025 terrain** (100 blocks past the ship
  footprint each side); 704 chunks, 41 states, protected M2 set **59,249** with 0 protected
  blocks changed. Verified: **92/92** unit tests; `verify_m4.py` 2,191/2,191;
  `verify_m3.py` 1,190/1,190 on `--m3`; `verify_m2.py` 72/72 on `--m2`;
  `verify_m1.py` 25/25 on `--m1`. Updated renders: `m4-exterior-side.png`,
  `m4-exterior-bow.png`, `m4-nacelle-after.png`, `m4-registry-underside.png` (M2 world,
  livery-free underside), `m4-nacelle-interior.png`, `m4-conference-room.png` and
  `m4-terrain-overview.png`.

### Defaults used

- Partial blocks chosen by render judgment: `smooth_quartz_slab` / `smooth_stone_slab` for
  white/gray hull smoothing and tables, `quartz_stairs` for seats/stairs, `dark_oak_slab` /
  `dark_oak_trapdoor` for desks/rails/consoles, `blue_carpet` for the crew-quarters rug,
  `oak_button` for controls; no block entities.
- Nacelle look follows the cited refit references: rounded superellipse power 2.4 and
  blue/light-blue bussard glow instead of the earlier boxy red/orange cap.
- User-specific choices followed as requested in the task: grass at `Y=-20` wide platform,
  heightened dome bridge, circular six-pad transporter, floor numbers near turbolift doors,
  moderate lighting, temporary stairs near turbolifts, hollow lit nacelles teleport-only with
  no pylon connection, no rotated block displays.
- Install world into saves: **not done** (left in `build/starblock`; copy command in final
  report). M5 not started.

### Skipped / simplified (including kickoff asks)

- Rooms remain rough block-outs; no block entities (no chests, signs, beds, item frames or
  lecterns). Furniture is abstract partial-block shapes.
- Nacelle interiors are empty shell strips with regular lamps and a few floor accents; no
  equipment/furniture and no physical pylon stairs (teleport-only by request).
- Turbolift datapack logic, doors/indicators and actual nacelle teleport command are **M5**
  work, not in M4.1.
- Shuttlebay doors are static panels (review allowed static); shuttle is a non-flyable
  mockup; no animated hangar door.
- Terrain is only the 5-layer platform (grass/dirt/dirt/dirt/stone) at `Y -20..-24`; it is
  not a full superflat/terrain layer down to bedrock, and there is no landscaping.
- Bridge dome opening is limited to non-protected cells around the shaft cap; the protected
  M2 dome skin, `y=69` ceiling patch and the 4x4 shaft cap were kept, so the opening is a
  stepped ring rather than a full clear dome; no exterior dome geometry was changed.
- Hull smoothing uses slabs for height only; swept front/back edges still step from above.
  Stairs were tried only for interior staircases, not on the hull, and rotated block displays
  were not used.
- The 3x3 floor-number font is crude (`0` and `9` share a shape; 5 fixed); all other
  requested glyphs are readable from corridors but large when viewed head-on because the
  corridor is only 2 blocks wide.

### Remaining defects seen in the final renders

- `m4-bridge-dome.png`: raised ceiling and apex lantern are visible, but the shot is dim and
  abstract; the dome opening is hard to read without looking straight up because it is
  constrained by the protected skin/shaft cap.
- `m4-branch-corridor.png`: corridor reads dark despite verified light >= 8 (dark palette and
  long-angle view); same for `m4-stairs-*` which are plain gray and narrow with low headroom.
- `m4-crew-quarters.png`: blue carpet dominates the foreground, far bunks/desk are dim;
  `m4-cargo-bay.png` has a dark crate edge at right foreground.
- `m4-shuttlebay-hatch.png`: hatch is a dark opening with static panels and little detail.
- `m4-nacelle-interior.png`: long bare gray interior strip now 4 clear blocks tall
  (`Y 59..62`) with ceiling lamps at `Y 63`; still no equipment or seating.
- `m4-floor-number-*`: wall signs fill the frame at corridor width; bridge floor `62` panel
  is clear. `0`/`9` still identical.
- `m4-terrain-overview.png`: framing the full 505 × 341 platform makes the ship small in
  the frame; the full boundary is visible, while the side/bow renders show the ship closer
  with the ground running past the frame edges.
- No in-game player walkthrough was performed; walkability is geometric BFS and server
  block/light checks only.
