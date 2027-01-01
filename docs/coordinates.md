# Coordinate convention and model envelope (confirmed)

**Status:** confirmed with the user on **2026-12-30**; final for M1 and later milestones.
**Units:** 1 block = 1 metre. Blocks at integer coordinates occupy `[x, x+1) × [y, y+1) × [z, z+1)`.

## Axes

| Axis | Meaning | Extent (world blocks) | Size |
|---|---|---|---|
| **+X** | forward / **bow** (saucer leading edge at `X = +152`) | `-152 .. +152` | **305** |
| **-X** | aft / **stern** (nacelle aft caps at `X = -152`) | | |
| **+Y** | up (keel / lowest hull block at `Y = 0`; top of bridge dome at `Y = 70`) | `0 .. 70` | **71** |
| **Z** | port / starboard, **mirrored about `Z = 0`** (saucer rim at `Z = ±70`) | `-70 .. +70` | **141** |

The bounding box is therefore exactly **305 × 141 × 71** blocks
(`x[-152..152]`, `y[0..70]`, `z[-70..70]`). The M1 silhouette is exactly symmetric under
`Z → -Z`; every M2 exterior detail is also mirror-symmetric except the red port / green
starboard navigation lights (the former `NCC-1701-A` livery lettering was removed on
2026-12-31; see [`m2-exterior.md`](m2-exterior.md)).

- "Top face at Y = 71" means the highest occupied block is `Y = 70`; its upper face is the plane
  `Y = 71`. Do not place air at `Y = 70` or blocks at `Y = 71` inside the envelope.
- World spawn is `(82, 72, 0)`, just above the bridge dome, facing along the ship.

## Working-figure revision (measured against reference orthographics)

The kickoff working figures ("Beam (nacelle span) ≈ 141", "saucer ≈ 125–130 across") were
re-checked against public side/top/front orthographic drawings of the refit, scaled to the
confirmed envelope. The **141-block beam is the saucer diameter** (radius 70.5 about `X = 82`),
not the nacelle span:

- saucer spans `Z = -70 .. +70` (141 blocks) and `X = +12 .. +152`;
- the nacelles sit **inboard of the saucer rim** at `Z ≈ ±49.7` (body `Z = ±44 .. ±56`, outer
  span ~113), level with the saucer's upper half (`Y = 54 .. 69`);
- the secondary hull spans `X = -74 .. +37`, diameter ~34, keel at `Y = 0`.

These are model dimensions derived from the reference drawings (not claimed as canon).
**M5 follow-up note (2026-12-31):** the hull envelope below is unchanged (`x[-152..152]`,
`y[0..70]`, `z[-70..70]`, **305 × 71 × 141**). The default world's flat terrain is grass top
at `Y = -20`, dirt at `Y -21..-23`, stone at `Y = -24`, across a **20,000 × 20,000**
world-bordered land area centred on the ship (`X/Z -10000..+10000`, `TERRAIN_SIZE = 20_000`;
border written to `dimensions/minecraft/overworld/data/minecraft/world_border.dat`). The
near-ship patch is prebuilt as full chunks `X -256..255`, `Z -176..175` (chunk-aligned,
at least 100 blocks past the ship footprint every side; 901,120 blocks; 180,224 columns × 5
layers), and the vanilla flat generator uses matching bottom-up layers
`[air 40, stone 1, dirt 3, grass_block 1]` to fill the rest of the border area on demand.
The **prebuilt world** bounding box is therefore
`x[-256..255], y[-24..70], z[-176..175]` = **512 × 95 × 352**; filter `y >= 0` for
ship-only checks. `--m1`/`--m2`/`--m3` worlds still have no terrain and stay at the ship
bbox. Since M4.1, partial blocks (slabs, stairs, trapdoors, carpets, buttons; no block
entities) are allowed for interior furniture and hull smoothing; concrete has no
slab/stair form, so smooth quartz / smooth stone slabs match white / gray tones.

## Occupied extents by part (M1 geometry, as revised in M4.1)

| Part | X | Y | Z | Notes |
|---|---|---|---|---|
| Primary hull (saucer) | `12 .. 152` | `41 .. 65` | `-70 .. 70` | disc radius 70.5 at `X = 82`; rim band `Y 50..56`, domed top, hub sloped down to `Y 41` |
| Bridge dome | `70 .. 94` | `63 .. 70` | `-12 .. 12` | base radius 12 on the saucer top, apex at `Y = 70` |
| Lower sensor dome | `76 .. 88` | `39 .. 41` | `-6 .. 6` | hangs under the saucer hub |
| Secondary hull | `-74 .. 37` | `0 .. 33` | `-16 .. 16` | teardrop pod, forward deflector face at `X = 37` (radius ~10) |
| Dorsal neck | `-14 .. 62` | `31 .. 53` | `-12 .. 12` | swept fairing between hull top and saucer underside; upper part buried in the saucer |
| Torpedo bay (M4.1) | `29 .. 35` | up to `32` | `-4 .. 4` | raised housing on the forward secondary-hull top ahead of the neck; two recessed 2×2 tube mouths at `X = 35`, `Y 28..29`, `Z -3..-2` and `2..3`, black back walls at `X = 34` with `sea_lantern` glow |
| Pylons (each) | `-80 .. -10` | `26 .. 57` | `±(9 .. 44)` | swept blade; root buried in the hull, tip meets the nacelle inner wall; top/bottom surfaces partly covered by quartz/stone smoothing slabs (M4.1) |
| Nacelles (each) | `-152 .. -1` | `54 .. 69` | `±(44 .. 56)` | 13 wide × 16 tall superellipse (power 2.4 as of M4.1, rounded from 4.0); pen-nib aft taper, bottom-cut bow cap; hollow lit interior strip at `Y 59..62` (ceiling raised one cube 2026-12-31), `Z ±(45..55)`, `X -147..-6` |

The generator source of truth is `generator/src/enterprise_a/ship.py` (profiles at the top of
the file). See [`m1-silhouette.md`](m1-silhouette.md) for the M1 design and verification record
and [`m2-exterior.md`](m2-exterior.md) for the M2 exterior shell built on top of these extents.

## Interior grid and turbolift shafts (M3)

- **Deck grid:** 4 blocks floor-to-floor, with floor slabs at `Y = 2, 6, 10, ..., 62`
  (16 decks; `Y = f` slab, `Y = f+1..f+3` clear, `Y = f+4` next slab / cap).
  User-facing deck labels are sequential from the bottom: `Y=2` is **Deck 1**, `Y=6` is
  **Deck 2**, …, `Y=58` is **Deck 15**, and `Y=62` is **Bridge** (physical floor 50 is
  **Deck 13**). Helpers `deck_number`/`deck_label`/`deck_short_label` in `interior.py` are
  the single source for all datapack labels and 3x3 floor glyphs (`1`..`15`, bridge `BR`).
  Each deck
  footprint is the set of columns where the M2 solid spans `f..f+4` in the carvable parts
  (`saucer`, `hull`, `neck`, `bridge`) and the clear layers do not touch protected exterior
  skin or decorative glass/glow blocks. Nacelles and pylons stay solid.
- **Corridors:** 2 wide in rows `Z = -1..0`, running along X from each shaft stop threshold
  to the edge of the contiguous footprint run; deck 50 has the single spine `X = 19..79`
  joining both shafts.
- **Turbolift shafts:** 2×2 clear interior, 1-block sealed wall ring, continuous air column
  from the first stop's clear layer to the last stop's `f+3`; bottom closed at first stop,
  gray cap at `last_floor + 4`. Doorways are 2 wide × 2 high at `y = f+1..f+2` with a
  `sea_lantern` lintel at `f+3`, yellow concrete door jambs and threshold.

| Shaft | Interior X | Interior Z | Door wall / direction | Stops (floor Y) |
|---|---|---|---|---|
| Trunk | `16..17` | `-1..0` | `X = 18` (+X) | 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50 |
| Saucer / bridge | `81..82` | `-1..0` | `X = 80` (−X) | 42, 46, 50, 54, 58, 62 |

> **Stop layout note (2026-12-31):** these are the current M3/M4.1 physical-floor stops
> (their user-facing deck names are sequential: floor 2 = Deck 1 … floor 58 = Deck 15,
> floor 62 = Bridge; floor 50 = Deck 13). The user chose **Option A** for M5 (teleport into
> an aligned sealed car at the selected destination) and plans to add stops at new
> locations and relocate some existing stops in a later iteration. Shaft carving,
> doorways, floor glyphs, call buttons and datapack stop/target coordinates are all
> derived from the single stop/shaft table rather than hardcoded.

- **Protected exterior set (M4.1):** all **59,249** M2 blocks with an air neighbour plus all
  blocks in decorative glass/glow states are never modified by the interior/rooms passes.
  (The historical M3 figure was 60,245 before the M4.1 exterior revisions and livery removal
  recomputed the exposed set; all 59,249 protected M2 blocks are unchanged in the default
  world.) M3
  corridors now also have side walls and end caps in `interior.py` (`corridor_wall_cells`).
  Full design and per-deck footprint/corridor tables: [`m3-interior.md`](m3-interior.md).

## M7 Home Region (2026-12-31)

The default world now extends the prebuilt terrain into a vanilla **5,000 × 5,000**
Home Region around the unchanged ship and M5 apron:

- **Design area:** `X/Z -2500..2499` inclusive (5,000 columns per axis).
- **Full chunks written:** `cx/cz -157..156` (314 × 314 = 98,596 chunks: 97,892
  landscape chunks + the 704 protected M5 chunks; 100 region files `r.-5..4.-5..4.mca`).
- **Outer rim:** the 12-block band between the design bounds and chunk edge
  (`-2512..-2501`, `2500..2511`) stays exact flat base terrain (no water/trees),
  matching the vanilla flat generator. The seam probes `(256,0)`, `(-257,0)`,
  `(0,176)`, `(0,-177)` are flat base grass at `Y = -20`.
- **Prebuilt world bbox:** `x[-2512..2511]`, `y[-24..70]`, `z[-2512..2511]` =
  **5024 × 95 × 5024**; filter `y >= 0` for the unchanged **305 × 71 × 141** ship
  envelope. The protected M5 apron remains `X -256..255`, `Z -176..175` and the
  fresh-build M5 chunks are byte-identical to `--no-m7`.
- **Terrain/water:** surface range `Y -23..-12`; land grass/dirt/stone, hills capped
  at `+8.5` above base; river/lake water surface `Y = -20`, sand bed down to
  `Y = -23`, max depth 3; 12-block rim flat.
- **Anchors:** village centre `(-300, 575)` pad `(-385, -215, 500, 655)`; Westmere
  centre `(-500, -60)` pad `(-548, -452, -100, -20)`; Eastfold centre `(500, 40)` pad
  `(452, 548, 0, 80)`; bridge deck `X -301..-299, Z 420..460` with railings at
  `X = -302`/`-298`; cherry grove centre `(-80, 650)` radii `(135, 105)`.
- Design/verification record: [`m7-home-region.md`](m7-home-region.md).
