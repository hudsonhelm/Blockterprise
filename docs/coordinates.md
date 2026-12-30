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
`Z → -Z`; in M2 every exterior detail is also mirror-symmetric except the readable
`NCC-1701-A` registry lettering and the red port / green starboard navigation lights (see
[`m2-exterior.md`](m2-exterior.md)).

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

## Occupied extents by part (M1 geometry)

| Part | X | Y | Z | Notes |
|---|---|---|---|---|
| Primary hull (saucer) | `12 .. 152` | `41 .. 65` | `-70 .. 70` | disc radius 70.5 at `X = 82`; rim band `Y 50..56`, domed top, hub sloped down to `Y 41` |
| Bridge dome | `70 .. 94` | `63 .. 70` | `-12 .. 12` | base radius 12 on the saucer top, apex at `Y = 70` |
| Lower sensor dome | `76 .. 88` | `39 .. 41` | `-6 .. 6` | hangs under the saucer hub |
| Secondary hull | `-74 .. 37` | `0 .. 33` | `-16 .. 16` | teardrop pod, forward deflector face at `X = 37` (radius ~10) |
| Dorsal neck | `-14 .. 62` | `31 .. 53` | `-12 .. 12` | swept fairing between hull top and saucer underside; upper part buried in the saucer |
| Pylons (each) | `-80 .. -10` | `26 .. 57` | `±(9 .. 44)` | swept blade; root buried in the hull, tip meets the nacelle inner wall |
| Nacelles (each) | `-152 .. -1` | `54 .. 69` | `±(44 .. 56)` | 13 wide × 16 tall superellipse; pen-nib aft taper, bottom-cut bow cap |

The generator source of truth is `generator/src/enterprise_a/ship.py` (profiles at the top of
the file). See [`m1-silhouette.md`](m1-silhouette.md) for the M1 design and verification record
and [`m2-exterior.md`](m2-exterior.md) for the M2 exterior shell built on top of these extents.
