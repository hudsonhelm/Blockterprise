# M1 — Primitive silhouette (Enterprise-A refit)

**Status:** complete 2026-12-30. Side, top and front renders reviewed; proportions read as the
Constitution-refit Enterprise-A.

M1 replaces the M0 spike with a parametric, untextured silhouette of the whole ship at
1 block = 1 metre inside the confirmed envelope (`305 × 71 × 141`; see
[`coordinates.md`](coordinates.md)). It is deliberately **solid primitives with tonal
separation only** — no windows, registry, grilles, deflector dish, impulse engines or
interiors yet (M2 adds exterior detail, M3 hollows decks and shafts).

## Files

| File | Purpose |
|---|---|
| `generator/src/enterprise_a/ship.py` | Parametric silhouette: measured profiles, `SilhouetteParams`, `build_silhouette()`, `block_stats()` |
| `generator/src/enterprise_a/starblock.py` | CLI: writes `build/starblock` (`python -m enterprise_a.starblock`) |
| `generator/tests/test_ship.py` | 9 geometry tests: envelope, symmetry, palette, part positions, gaps |
| `tools/verify_m1.py` | Starts the headless server on `build/starblock`, runs 25 read-only RCON block assertions, stops it |
| `tools/render.py` | Orthographic camera helper fixed: fits screen-plane extents, then adds the bbox depth radius so near geometry is not clipped |

## Design

Profiles were measured from public side/top/front orthographic drawings of the refit, scaled
to the 305 × 71 × 141 envelope, and encoded as piecewise-linear lookup tables at the top of
`ship.py`. Build order matters: connectors (neck, pylons) are placed first, then the hull,
nacelles, saucer and domes overwrite any overlap so visible surfaces belong to the right part.

| Part | Block | Shape summary |
|---|---|---|
| Primary hull (saucer) | `minecraft:white_concrete` | Lenticular disc, radius 70.5 centred at `X = 82, Z = 0`: thin rim (`Y 50..56` at `Z = ±70`), top domes from `Y 56.5` at the rim to `Y 65` at the centre, underside drops from `Y 50` at the rim to `Y 41` at the hub. Rim bevel 0.8 blocks. |
| Bridge dome | `minecraft:light_gray_concrete` | Rounded cap, base radius 12 at `Y 63.2`, apex at `Y 70` (sets the top of the envelope). |
| Lower sensor dome | `minecraft:light_gray_concrete` | Small boss hanging under the hub (`Y 39..41`). |
| Secondary hull | `minecraft:light_gray_concrete` | Teardrop pod `X -74..37`: upper half and planform follow the measured half-width (max ±16.8 around `X = -2..12`); belly sweeps up to the aft tip at `Y ≈ 17`; forward shoulder narrows to the round deflector face at `X = 37` (radius ~10). |
| Dorsal neck | `minecraft:light_gray_concrete` | Forward-swept fairing from hull top (`Y 31`) to saucer underside (`Y 53`): side chord grows from ~42 to ~50 blocks and shifts forward with height, Z half-width narrows from 12.5 to 7.5. |
| Pylons (×2) | `minecraft:gray_concrete` | Swept blades mirrored about `Z = 0`: root buried in the hull side/top, band rising outward from `(Y 30, Z 15)` to the nacelle inner wall at `Z 44`; planform leading edge `X = -37 - 1.55·(Z-16)`, trailing edge `X = -22 - 1.02·(Z-16.4)` (chord ~15 at the hull to ~27 at the nacelle). |
| Warp nacelles (×2) | `minecraft:white_concrete` | Long pods `X -152..-1`, centre `Y 61.5, Z ±49.7`, 13 wide × 16 tall superellipse (power 4). Aft 10 blocks taper to a pen-nib rounded tip; bow 7 blocks are cut from below (bottom rises 10.2 blocks, top drops ~1, planform rounds over the last third). |

## Generated world

```powershell
$py = "D:\Projects\Blockterprise\generator\.venv\Scripts\python.exe"
& $py -m enterprise_a.starblock
```

- Output: `build/starblock` (git-ignored, overwritten on each run)
- 288,527 blocks, 138 chunks, 4 regions
- Bounding box `x[-152..152], y[0..70], z[-70..70]` → size **305 × 71 × 141**; mirror-symmetric
  about `Z = 0`
- Materials: white concrete 202,901; light gray concrete 78,100; gray concrete 7,526
- Spawn `(82, 72, 0)`

## Verification (2026-12-30)

- **Unit tests:** `& $py -m pytest generator/tests` → **21/21 passed** (12 existing Anvil/world
  tests + 9 `test_ship.py` tests covering the exact envelope, Z symmetry, three-material
  palette, keel/top, saucer rim and disc, hull keel/aft tip/deflector face, neck, pylon blades
  and gaps, nacelle sections and caps).
- **Headless server / RCON:** `& $py tools/verify_m1.py` → **25/25 block assertions passed**.
  The script starts the official 26.4.1 server against `build/starblock` (universe `build/`,
  loopback only), force-loads the ship's chunks, checks positive points for every part and
  air just outside all six envelope faces and at internal gaps, removes the force-load and
  stops the server cleanly.
- **Renders:** `tools/render.py` (Chunky, 16 spp) produced the review images below with the
  fixed camera helper:

| Render | Command (from repo root) | Review |
|---|---|---|
| `renders/m1-side.png` (960×420) | `--view side --bbox -152,0,-70,152,71,70 --width 960 --height 420` | Nacelle high against the upper-left, saucer lens at right with bridge bump and lower dome, teardrop hull at the bottom, swept pylon and dorsal neck joining all three. Matches the reference side proportions. |
| `renders/m1-top.png` (960×480) | `--view top --bbox -152,0,-70,152,71,70 --width 960 --height 480` | Circular saucer full beam at the bow, nacelles inboard of the saucer rim, swept pylon blades from hull flank to nacelle, hull centred on the axis. Matches the reference planform. |
| `renders/m1-front.png` (640×480) | `--view front --bbox -152,0,-70,152,71,70 --width 640 --height 480` | Saucer rim spans the full 141-block beam, nacelles at `Z ≈ ±50` level with the rim, V-shaped pylons from the round hull/deflector face, narrow central neck and bridge dome at the top. Matches the reference front proportions. |

An additional isometric check (`--view iso`, scratch output) confirmed no floating parts:
saucer–neck–hull and hull–pylon–nacelle junctions are solid.

## Known simplifications (intentional for M1)

- Surfaces are solid and untextured; blocky stair-stepping on the saucer rim and domes is
  expected at 1 block resolution.
- Nacelle bow/aft caps, the deflector face, bridge dome and hull are simplified convex shapes,
  not the detailed M2 hardware.
- Side/top/front reference drawings disagree by ~2–5 blocks on the pylon leading-edge sweep
  and the saucer's aft edge; the model uses a consistent compromise that matches the planform
  and front-view extents closely.
- The reference front drawing is artistically viewed from slightly above; the rendered front
  view is a true low perspective, so the saucer top surface reads thin there while the rim
  width, nacelle height and bridge dome still verify the silhouette.

## Next

**M2 — Exterior shell:** hull plating palette, windows, `NCC-1701-A` registry lettering,
bridge/lower dome detail, deflector dish, impulse engines, nacelle grilles/bussard caps,
running lights; renders reviewed. M1 geometry/profiles in `ship.py` stay the dimensional
basis.
