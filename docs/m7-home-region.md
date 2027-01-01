# M7 Home Region (Starblock landscape)

**Status:** complete and verified **2026-12-31**. The default `starblock` build now
writes the M5 Enterprise-A world **and** the M7 Home Region; `--no-m7` still writes
the M5-only world for historical comparison. M6 final packaging/handoff remains
pending, and the M7 build has **not** been imported into `%APPDATA%\.minecraft\saves`.

## Summary

The Home Region is a deterministic, vanilla-only **5,000 × 5,000** landscape around
the Enterprise-A and its protected flat apron:

- temperate mixed forest of oak, birch, spruce, dark oak and a cherry-grove accent;
- a shallow river flowing between two lakes, with a wooden bridge on the village
  approach; water is at most 3 blocks deep;
- rolling grass hills that fade gently to the flat base terrain at the region edge
  and into the open meadow around the ship;
- a living riverside village plus two mirrored outlying farmsteads, connected by
  lit dirt trails, with above-average numbers of **cats and chickens**;
- only passive entities are placed (persistent, tagged, no hostiles) in a peaceful
  creative world with mob spawning rules off;
- the protected M5 ship/apron chunks are left untouched: a fresh default build's
  704 M5 chunks are byte-identical to a fresh `--no-m7` build.

## Bounds and world envelope

| Item | Value |
|---|---|
| Design area | `X/Z -2500..2499` inclusive (5,000 × 5,000 columns) |
| Full chunks written | `cx/cz -157..156` (314 × 314 = **98,596** chunks, of which 97,892 are new M7 chunks and 704 are the existing M5 chunks) |
| Region files | 100 (`r.-5..4.-5..4.mca`), merging with the four overlapping M5 region files |
| Outer rim | 12 blocks between design bounds and chunk edge (`-2512..-2501`, `2500..2511`) kept exact flat base terrain |
| Base terrain | grass top at `Y = -20`, dirt `Y -21..-23`, stone `Y = -24` |
| Design surface range | `Y = -23` (deepest water bed) to `Y = -12` (highest hill top) |
| Prebuilt world bbox | `x[-2512..2511]`, `y[-24..70]`, `z[-2512..2511]` = **5024 × 95 × 5024**; filter `y >= 0` for the **305 × 71 × 141** ship envelope |
| Protected M5 apron | `X -256..255`, `Z -176..175` (unchanged, outside the M7 design overlay; overlay `set()` skips apron cells) |
| Outer world | the existing 20,000 × 20,000 world border and vanilla flat-generator layers still fill on demand beyond the prebuilt region |

Seam probes at `(256,0)`, `(-257,0)`, `(0,176)`, `(0,-177)` and the 12-block rim are
flat base grass with no water or trees, so the region blends into the stock flat
generator without a cliff or gap.

## Layout anchors (`m7_layout.py`)

All coordinates are inclusive `(x0, x1, z0, z1)` pad boxes or integer centre points.

| Feature | Anchor / pad |
|---|---|
| Main village | centre `(-300, 575)`, pad `(-385, -215, 500, 655)` |
| Westmere farmstead | centre `(-500, -60)`, pad `(-548, -452, -100, -20)` |
| Eastfold farmstead | centre `(500, 40)`, pad `(452, 548, 0, 80)` — mirrored Westmere geometry with `+100` Z shift |
| Bridge | `X = -300`, `Z 420..460`; 3-wide oak-plank deck `X -301..-299`, fence railings at `X -302` and `-298` |
| River | polyline from `(-1850, 420)` through `(-700, 400)`, `(-450, 425)`, `(-300, 440)`, `(150, 395)`, `(800, 470)`, `(1150, 500)` to `(1600, 520)`; half-width ≈ 12.5 ± 3 blocks |
| Lakes | ellipses at `(-1850, 420)` radii `(150, 110)` and `(1600, 520)` radii `(170, 125)`, irregular noise shoreline |
| Cherry grove | centre `(-80, 650)`, radii `(135, 105)`; all trees inside the grove ellipse are cherry |
| Trails | West trail `(-257,-60)..(-452,-60)`, East trail `(256,40)..(452,40)`, village north trail `(-240,176)..(-300,420)` and south bridge-to-village trail `(-300,460)..(-300,500)` |

### River, lakes and bridge

- River/lake **surface is `Y = -20`** (`minecraft:water[level=0]`); the bed is sand
  over stone, down to `Y = -23` (`MAX_WATER_DEPTH = 3`). Depth is clipped to 1..3.
- The river and lakes have gently tapered surrounding valleys; the bridge crosses
  the river near `X = -300, Z ≈ 440` and its deck remains above water at `Y = -20`.
- Water is excluded from all three settlement pads, so pads are flat, dry base grass.

## Terrain generation (`landscape.py`)

`generate_fields()` builds two deterministic numpy `5000 × 5000` arrays (`top_y`,
`water_depth`):

1. Vectorised value-noise/fBm broad shapes and hills; elevation is capped at
   `+8.5` blocks and rounded to integer block tops (measured prebuilt range
   `Y = -23..-12`, grass top on land, highest hill `Y = -12`).
2. Smooth fades near the 5,000 boundary (`edge_fade`) and away from the apron
   (`apron_fade`: open meadow around the ship). The 12-block rim is forced to base.
3. Flattened settlement pads (blend 24 blocks) and trail corridors (half-width 1.8,
   blend 12) applied before water carving.
4. River/lake carve below `Y = -20`, then water is cleared from settlement pads.

`plan_trees()` uses a deterministic 4-block hash grid with forest-density noise,
apron-meadow fade, edge fade, cherry-grove override and exclusions for pads (+5),
trails (4.5 blocks), water and the apron (+16 safety ring). Five vanilla tree types
are emitted with per-chunk canopy clipping:

| Type | Trees |
|---|---:|
| oak | 16,697 |
| birch | 24,845 |
| spruce | 23,866 |
| dark oak | 34,267 |
| cherry | 667 |
| **Total** | **100,342** |

Water columns total **195,997** in the design area (river + two lakes). The design
area is written by region workers in about 20 seconds on the project machine.

## Settlements (`settlements.py`)

`build_overlay()` returns deterministic block, block-entity and entity records.
It produces **29,644** overlay blocks across **20** buildings and **10** fenced pens,
all outside the protected apron.

| Settlement | Buildings | Beds | Villagers | Cats | Chickens | Livestock | Notes |
|---|---:|---:|---:|---:|---:|---|---|
| Village (`-300,575`) | 12 houses (13×13, 15×15 and two 21×21) | 18 | 18 | 26 (6 perched) | 58 | — | plaza bell at `(-306, -19, 569)`, crop field, two fenced chicken yards with coops, lamp-lit paths, cat perches |
| Westmere (`-500,-60`) | 4 (3 houses + 21×17 barn) | 5 | 5 | 14 (4 perched) | 34 | 6 sheep, 5 cows, 4 pigs | crop field, four fenced pens (sheep/cow/pig/chicken) + coop, lamps, perches |
| Eastfold (`500,40`) | 4 (mirrored Westmere twin) | 5 | 5 | 14 (4 perched) | 34 | 6 sheep, 5 cows, 4 pigs | mirrored geometry with +100 Z shift |
| **Total** | **20** | **28** | **28** | **54** | **126** | **12 sheep, 10 cows, 8 pigs** | **238 persistent passive entities** |

- Every placed entity has `PersistenceRequired: 1b`, a deterministic UUID, `Tags:
  ["m7_living"]` and (for perched cats) `NoAI: 1b` with extra tag `m7_perch`.
  Perched cats sit on the top plank of cat trees at `Y = -16` (`WALK_Y + 3`).
- Villagers use `minecraft:plains` type and vanilla professions (farmer, librarian,
  butcher, armorer, fisherman, toolsmith, nitwit); levels are 1..5.
- Safety: all placed mobs are passive (cat, chicken, villager, sheep, cow, pig);
  world difficulty is peaceful and the game rules disable natural mob spawning,
  monsters, phantoms, patrols, wandering traders and wardens. No lava, fire, magma,
  cactus, sweet berry bushes, powder snow, campfires, TNT or other hazard blocks
  are in the overlay or tree palette.
- Block entities: **40** total — 25 chests, 5 lecterns, 4 barrels, 4 smokers,
  1 blast furnace and 1 bell — all matching an actual block entity block.
  **Beds are block-state only**: 26.4.1 has no `minecraft:bed` block-entity type
  (the server logs `Unknown registry key ... minecraft:bed` if one is emitted), and
  bed colour is carried by the block state id. The 28 beds are all present as
  block states.
- The generator `set()` skips coordinates inside the M5 apron and outside the
  design bounds; all overlay blocks were verified outside the apron.

## Generator integration

- `anvil.py`: `build_chunk_nbt()` accepts optional `block_entities` and `entities`;
  `read_region_file()` reads existing region chunks for merging.
- `starblock.py`: default build writes the M5 world + `turbolift` datapack, then
  calls `landscape.apply_landscape(args.out)`. `--no-m7` writes M5-only;
  `--m4/--m3/--m2/--m1` are unchanged.
- `landscape.py`: deterministic fields/tree planning, chunk builder, multiprocessing
  region-writer tasks, merge into overlapping region files. M5 chunks are skipped
  when writing, so the apron is preserved; a fresh default build matches a fresh
  `--no-m7` build for all 704 M5 chunks byte-for-byte.
- `m7_layout.py`: shared bounds, pads, trails, river/lake points, bridge and cherry
  grove anchors so terrain, tree exclusion, structure placement and verification
  cannot drift apart.

## Verification record (2026-12-31)

- **Unit tests:** `114/114` pass (`& $py -m pytest generator/tests`), including
  **10 new M7 tests** in `generator/tests/test_m7.py`: layout bounds/chunk coverage,
  height/water/pad/rim/seam field checks, max water depth and bridge crossing, trail
  flattening, deterministic tree exclusions/types/heights, overlay anchors/no-apron,
  vanilla-safe block states and block-entity consistency, entity counts/NBT
  grounding/perched cats, chunk builder entity + block-entity embedding and region
  merge round-trip. Existing 104 tests are unchanged and pass.
- **`tools/verify_m7.py`:** **285 passed, 0 failures** on the local 26.4.1 server
  (server log clean): sampled overlay block states per settlement pad, all overlay
  block entities, entity totals and per-pad counts, `NoAI` perched cats, persistence,
  no hostiles, bridge deck/railings, river/lake depth <= 3, hill dirt/grass, trails,
  rim/seam flatness, log/leaves per tree type, and server log scans.
- **Historical gates on the M7 default world:** `tools/verify_m4.py`
  **2,236/2,236 passed** (including world border and far-terrain probes) and
  `tools/verify_m5.py` **2,659/2,659 passed**, both with clean server logs.
- **Fresh-build M5 preservation:** comparing freshly generated `--no-m7` and default
  M7 worlds, **704/704 M5 chunks are byte-identical** (NBT equal).
- **Render review:** `renders/m7-village-iso.png`, `renders/m7-village-top.png`,
  `renders/m7-westmere-iso.png`, `renders/m7-eastfold-iso.png`,
  `renders/m7-bridge-river.png`, `renders/m7-cherry-forest.png` and
  `renders/m7-ship-meadow.png`. Inspected: village layout, paths, crop field, pens
  and cherry grove read clearly; outposts are coherent mirrored twins; bridge spans
  the river with railings; forest/hills show normal block-terrace contours; the ship
  and apron sit in the open meadow with forest and trails beyond.

## Build / verify commands

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"

# default: M5 ship world + M7 Home Region -> build/starblock
& $py -m enterprise_a.starblock

# M5-only world without the landscape overlay (for comparison/historical gates)
& $py -m enterprise_a.starblock --no-m7

# unit tests (114)
& $py -m pytest generator/tests

# M7 generator + RCON verification (starts/stops the local 26.4.1 server)
& $py tools/verify_m7.py

# M4.1/M5 gates still pass against the M7 default world
& $py tools/verify_m4.py
& $py tools/verify_m5.py

# M7 review renders (limit chunks and set heap for the large world)
& $py tools/render.py build/starblock renders/m7-ship-meadow.png --view iso --bbox "-380,-25,-230,380,75,290" --spp 16 --width 1400 --height 900 --chunk-area -448 -320 448 384 --memory 8G --threads 10
& $py tools/render.py build/starblock renders/m7-village-iso.png --view iso --bbox "-400,-25,490,-215,15,665" --spp 16 --width 1400 --height 900 --chunk-area -512 384 -128 800 --memory 6G --threads 6
```

## Known notes / limits

- Server validation rewrites loaded chunks with lighting data (expected; the
  project's normal workflow regenerates `build/starblock` fresh before packaging).
  The fresh-build M5 byte-identity check above was run before any server load.
- No Node/mineflayer bot is installed; M7 entity checks use RCON selectors/NBT on
  the dedicated server and deterministic generator expectations.
- The landscape does not add hostile mobs or structure blocks; it is a temperature/
  forest/village biome-as-plains-style custom landscape in the overworld's single
  `minecraft:plains` biome (all vanilla 26.4.1 block states only).
- Existing saves (`Starblock 12-31.1`, `Starblock 12-31.2`) are preserved; M7 has not
  been copied into `%APPDATA%\.minecraft\saves`. M6 packaging/handoff and the planned
  turbolift stop additions/relocations remain separate follow-ups.
