"""M2 exterior shell for USS Enterprise NCC-1701-A (Constitution refit).

The M1 silhouette in :mod:`enterprise_a.ship` remains the dimensional basis:
this module only re-skins visible surface blocks, adds glowing glass over
recessed sea lanterns and carves one shallow deflector dish into the forward
secondary-hull face.  Every occupied block stays inside the confirmed
``305 x 71 x 141`` envelope and the silhouette is unchanged.

Features
--------
* Pearl-white aztec/panel plating across the saucer, engineering hull, neck,
  nacelles and pylons (white concrete / smooth quartz / light & gray concrete).
* Window bands: saucer rim, saucer top/underside rings, engineering-hull flank
  rows, neck rows and the bridge viewport band (dark + warm-white lit panes).
* ``NCC-1701-A`` registry in black concrete on the saucer underside and on the
  outer flanks of both nacelles (readable from each side).
* Recessed blue-glowing deflector dish with radial ribs in the secondary hull.
* Long blue-glowing warp grilles on the nacelles' inboard faces, and
  red/orange bussard collector caps at the nacelle bows.
* Red/orange impulse engine vents on the saucer's aft edge and a dark
  shuttlebay hatch at the stern of the secondary hull.
* Bridge viewport band/sensor cap, lower sensor dome glow, port/starboard/
  bow/aft navigation and running lights.

Block states are plain vanilla Java 26.4.1 names (no mods, no block entities).
"""

from __future__ import annotations

import math

from .ship import (
    DEFAULT,
    TORPEDO_MOUTH_Z,
    TORPEDO_X_MAX,
    TORPEDO_X_MIN,
    TORPEDO_Z_HALF,
    SilhouetteParams,
    block_stats,
    build_silhouette_parts,
)
from .world import World

AIR = "minecraft:air"

# --- Palette (vanilla Java 26.4.1) -----------------------------------------
WHITE = "minecraft:white_concrete"
QUARTZ = "minecraft:smooth_quartz"
LIGHT_GRAY = "minecraft:light_gray_concrete"
GRAY = "minecraft:gray_concrete"
BLACK = "minecraft:black_concrete"
SEA = "minecraft:sea_lantern"  # hidden glow behind glass / running lights
LIT = "minecraft:pearlescent_froglight"  # warm-white lit window pane

BLUE = "minecraft:blue_stained_glass"
LIGHT_BLUE = "minecraft:light_blue_stained_glass"
RED = "minecraft:red_stained_glass"
ORANGE = "minecraft:orange_stained_glass"
LIME = "minecraft:lime_stained_glass"

# Partial-block hull smoothing slabs (allowed since the 2026-12-30 user decision).
QUARTZ_SLAB_BOTTOM = "minecraft:smooth_quartz_slab[type=bottom]"
QUARTZ_SLAB_TOP = "minecraft:smooth_quartz_slab[type=top]"
STONE_SLAB_BOTTOM = "minecraft:smooth_stone_slab[type=bottom]"
STONE_SLAB_TOP = "minecraft:smooth_stone_slab[type=top]"

# Palette used by M2 (exports for tests/docs).
EXTERIOR_PALETTE = frozenset(
    {
        WHITE,
        QUARTZ,
        LIGHT_GRAY,
        GRAY,
        BLACK,
        SEA,
        LIT,
        BLUE,
        LIGHT_BLUE,
        RED,
        ORANGE,
        LIME,
        QUARTZ_SLAB_BOTTOM,
        QUARTZ_SLAB_TOP,
        STONE_SLAB_BOTTOM,
        STONE_SLAB_TOP,
    }
)

TWO_PI = 2.0 * math.pi
NEIGHBORS = (
    (1, 0, 0),
    (-1, 0, 0),
    (0, 1, 0),
    (0, -1, 0),
    (0, 0, 1),
    (0, 0, -1),
)
HORIZONTAL = ((1, 0), (-1, 0), (0, 1), (0, -1))

# --- 5x7 pixel font for the registry ---------------------------------------
FONT_5X7: dict[str, tuple[str, ...]] = {
    "N": (
        "10001",
        "11001",
        "10101",
        "10101",
        "10011",
        "10001",
        "10001",
    ),
    "C": (
        "01110",
        "10001",
        "10000",
        "10000",
        "10000",
        "10001",
        "01110",
    ),
    "-": (
        "00000",
        "00000",
        "00000",
        "01110",
        "00000",
        "00000",
        "00000",
    ),
    "1": (
        "00100",
        "01100",
        "00100",
        "00100",
        "00100",
        "00100",
        "01110",
    ),
    "7": (
        "11111",
        "00001",
        "00010",
        "00100",
        "01000",
        "01000",
        "01000",
    ),
    "0": (
        "01110",
        "10001",
        "10011",
        "10101",
        "11001",
        "10001",
        "01110",
    ),
    "A": (
        "01110",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ),
}


def text_pixels(text: str) -> tuple[list[tuple[int, int]], int]:
    """Return lit ``(column, row)`` pixels and the total width for ``text``."""
    pixels: list[tuple[int, int]] = []
    cursor = 0
    for char in text:
        glyph = FONT_5X7[char]
        for row, line in enumerate(glyph):
            for col, ch in enumerate(line):
                if ch == "1":
                    pixels.append((cursor + col, row))
        cursor += 6  # 5-wide glyph + 1-column gap
    width = cursor - 1
    return pixels, width


REGISTRY_TEXT = "NCC-1701-A"


def _hash01(*values: int) -> float:
    """Deterministic pseudo-random value in [0, 1) from integer inputs."""
    h = 0x811C9DC5
    for value in values:
        h ^= (int(value) & 0xFFFFFFFF) + 0x9E3779B9 + ((h << 6) & 0xFFFFFFFF) + (h >> 2)
        h &= 0xFFFFFFFF
        h = (h * 0x01000193) & 0xFFFFFFFF
        h ^= h >> 13
        h = (h * 0x5BD1E995) & 0xFFFFFFFF
        h ^= h >> 15
    return (h & 0xFFFFFFFF) / 4294967296.0


class Shell:
    """Mutable M2 working view over the M1 world and its part-label map."""

    def __init__(self, world: World, parts: dict[tuple[int, int, int], str], params: SilhouetteParams):
        self.w = world
        self.parts = parts
        self.p = params
        self.cx = params.saucer_cx
        self.saucer_r = params.saucer_radius

    def occ(self, x: int, y: int, z: int) -> bool:
        return (x, y, z) in self.w.blocks

    def part(self, x: int, y: int, z: int) -> str | None:
        return self.parts.get((x, y, z))

    def set(self, x: int, y: int, z: int, state: str, part: str = "detail") -> None:
        self.w.set_block(x, y, z, state)
        if state == AIR:
            self.parts.pop((x, y, z), None)
        else:
            self.parts[(x, y, z)] = part

    def exposed(self, x: int, y: int, z: int) -> bool:
        blocks = self.w.blocks
        for dx, dy, dz in NEIGHBORS:
            if (x + dx, y + dy, z + dz) not in blocks:
                return True
        return False


# ---------------------------------------------------------------------------
# 1. Plating / aztec panels
# ---------------------------------------------------------------------------
def _plate_saucer(s: Shell, x: int, y: int, z: int) -> str | None:
    r = math.hypot(x - s.cx, z)
    q = r / s.saucer_r
    # Fold the angle about the centreline so the plating pattern is exactly
    # mirror-symmetric across Z = 0.
    theta = math.atan2(abs(z), x - s.cx)
    top = not s.occ(x, y + 1, z)
    bottom = not s.occ(x, y - 1, z)
    side = any(not s.occ(x + dx, y, z + dz) for dx, dz in HORIZONTAL)
    if side and not top and not bottom:
        # Saucer rim band: subtle angular panel variation.
        sector = int(theta / math.pi * 60)
        return QUARTZ if _hash01(sector, 3) < 0.34 else WHITE
    if q >= 0.93:
        # Outer structural ring: light-gray border around the saucer edge.
        if top or bottom:
            return LIGHT_GRAY
        # Rim corner blocks with side faces keep the rim white/quartz look.
        sector = int(theta / math.pi * 60)
        return QUARTZ if _hash01(sector, 3) < 0.34 else WHITE
    ring = int(q * 10)
    sector = int(theta / math.pi * 32)
    return QUARTZ if _hash01(ring, sector, 17) < 0.46 else WHITE


def _plate_surface_pattern(
    s: Shell,
    x: int,
    y: int,
    z: int,
    *,
    sx: int,
    sy: int,
    sz: int,
    seed: int,
    weights: tuple[float, float, float, float],
) -> str:
    h = _hash01(x // sx, y // sy, (abs(z) // sz) if sz else 0, seed)
    a, b, c, _d = weights
    if h < a:
        return WHITE
    if h < a + b:
        return QUARTZ
    if h < a + b + c:
        return LIGHT_GRAY
    return GRAY


def _apply_plating(s: Shell) -> None:
    # Precompute pylon leading / trailing edges per (y, |z|).
    pylon_lead: dict[tuple[int, int], int] = {}
    pylon_trail: dict[tuple[int, int], int] = {}
    for (x, y, z), label in s.parts.items():
        if label != "pylon":
            continue
        key = (y, abs(z))
        if key not in pylon_lead or x > pylon_lead[key]:
            pylon_lead[key] = x
        if key not in pylon_trail or x < pylon_trail[key]:
            pylon_trail[key] = x

    for key, label in list(s.parts.items()):
        x, y, z = key
        if not s.exposed(x, y, z):
            continue
        state: str | None = None
        if label == "saucer":
            state = _plate_saucer(s, x, y, z)
        elif label == "hull":
            if y <= 1:
                state = GRAY  # dark keel shadow strip
            else:
                state = _plate_surface_pattern(
                    s, x, y, z, sx=8, sy=4, sz=6, seed=23, weights=(0.42, 0.78, 0.99, 1.0)
                )
        elif label == "neck":
            state = _plate_surface_pattern(
                s, x, y, z, sx=7, sy=4, sz=0, seed=31, weights=(0.36, 0.70, 0.99, 1.0)
            )
        elif label == "nacelle":
            if x <= s.p.nacelle_back_x + s.p.nacelle_aft_taper_len:
                # Smooth metallic aft taper cap with a single shadow seam ring.
                state = LIGHT_GRAY
                if x <= s.p.nacelle_back_x + 1 or x == s.p.nacelle_back_x + s.p.nacelle_aft_taper_len:
                    state = GRAY
            elif x in (-10, -9):
                # Forward collar before the bussard cap.
                state = LIGHT_GRAY
            elif x == -8:
                state = GRAY
            else:
                state = _plate_surface_pattern(
                    s,
                    x,
                    y,
                    z,
                    sx=14,
                    sy=4,
                    sz=0,
                    seed=41,
                    weights=(0.46, 0.84, 0.98, 1.0),
                )
        elif label == "pylon":
            edge_key = (y, abs(z))
            if x == pylon_lead.get(edge_key):
                state = GRAY
            elif x == pylon_trail.get(edge_key):
                state = WHITE
            else:
                h = _hash01((x + 100) // 8, y // 6, 61)
                state = WHITE if h < 0.28 else LIGHT_GRAY
        if state is not None:
            s.set(x, y, z, state, label)


# ---------------------------------------------------------------------------
# 1b. Torpedo bay at the forward base of the dorsal neck
# ---------------------------------------------------------------------------
def _add_torpedo_bay(s: Shell) -> None:
    """Skin the raised launcher housing and its two forward-facing tubes.

    The forward plate at ``x = TORPEDO_X_MAX`` frames two separate 2x2 dark
    recesses (``z = -3..-2`` and ``z = 2..3``, ``y = 28..29``) with light-gray
    jambs, a centre pier and a solid lintel.  Each recess shows a black back
    panel at ``x - 1`` with one sea-lantern glow cell inside.
    """
    torp_cells = [
        (x, y, z)
        for (x, y, z), label in s.parts.items()
        if label == "torpedo"
    ]
    top_y_by_col: dict[tuple[int, int], int] = {}
    for x, y, z in torp_cells:
        top_y_by_col[(x, z)] = max(top_y_by_col.get((x, z), y), y)

    # Paint the recess back wall first (overwrites the underlying hull
    # surface in the lower row as well as the housing blocks above it).
    back_x = TORPEDO_X_MAX - 1
    for z in TORPEDO_MOUTH_Z:
        for y in (28, 29):
            state = SEA if (y == 29 and z in (-2, 2)) else BLACK
            s.set(back_x, y, z, state, "torpedo_tube")

    for x, y, z in torp_cells:
        if x == back_x and y in (28, 29) and z in TORPEDO_MOUTH_Z:
            continue
        if not s.exposed(x, y, z):
            continue
        if x == TORPEDO_X_MAX:
            # Light-gray forward plate framing the two dark mouth recesses.
            state = GRAY if y == 30 else LIGHT_GRAY
        elif x == back_x:
            state = LIGHT_GRAY
        elif y == top_y_by_col.get((x, z)):
            state = LIGHT_GRAY if (x + abs(z)) % 3 == 0 else WHITE
        else:
            state = WHITE if (x + abs(z)) % 4 else LIGHT_GRAY
        s.set(x, y, z, state, "torpedo")


# ---------------------------------------------------------------------------
# 2. Deflector dish (recessed glowing bowl in the forward secondary hull)
# ---------------------------------------------------------------------------
DEFLECTOR_X = 37
DEFLECTOR_Y = 17.5
DEFLECTOR_R = 7.5
DEFLECTOR_HOUSING_R = 9.3
DEFLECTOR_MAX_DEPTH = 4


def _add_deflector(s: Shell) -> None:
    # Structural housing ring on the existing X=37 face (not carved).
    for y in range(8, 28):
        for z in range(-12, 13):
            if s.part(DEFLECTOR_X, y, z) != "hull":
                continue
            r = math.hypot(y - DEFLECTOR_Y, z)
            if r <= DEFLECTOR_HOUSING_R:
                state = GRAY if r <= DEFLECTOR_R + 0.9 else LIGHT_GRAY
                s.set(DEFLECTOR_X, y, z, state, "deflector_housing")

    # Carve the concave bowl and line it with glass/glow/ribs.
    for y in range(8, 28):
        for z in range(-12, 13):
            if s.part(DEFLECTOR_X, y, z) not in ("hull", "deflector_housing"):
                continue
            r = math.hypot(y - DEFLECTOR_Y, z)
            if r > DEFLECTOR_R:
                continue
            depth = int(round(1.0 + (DEFLECTOR_MAX_DEPTH - 1) * (1.0 - (r / DEFLECTOR_R) ** 2)))
            depth = max(1, min(DEFLECTOR_MAX_DEPTH, depth))
            xs = DEFLECTOR_X - depth
            if not s.occ(xs, y, z):
                continue
            for x in range(xs + 1, DEFLECTOR_X + 1):
                if s.occ(x, y, z):
                    s.set(x, y, z, AIR, "deflector")
            theta = math.atan2(y - DEFLECTOR_Y, z)
            spoke = abs(math.sin(4.0 * theta)) < 0.17
            ring_rib = 2.75 <= r <= 3.25
            outer_rib = r >= 6.95
            if r <= 1.55:
                state = SEA
                glow = False
            elif r <= 2.75:
                state = LIGHT_BLUE
                glow = True
            elif ring_rib or outer_rib:
                state = LIGHT_GRAY if outer_rib else GRAY
                glow = False
            elif spoke:
                state = LIGHT_GRAY
                glow = False
            else:
                state = BLUE
                glow = True
            s.set(xs, y, z, state, "deflector")
            if glow and s.occ(xs - 1, y, z):
                s.set(xs - 1, y, z, SEA, "deflector_glow")


# ---------------------------------------------------------------------------
# 3. Shuttlebay hatch at the stern of the secondary hull
# ---------------------------------------------------------------------------
def _add_shuttlebay(s: Shell) -> None:
    for (x, y, z), label in list(s.parts.items()):
        if label != "hull" or x > -58 or not (-5 <= z <= 5 and 12 <= y <= 22):
            continue
        # Aft-facing surface block (air behind it toward -X).
        if s.occ(x - 1, y, z):
            continue
        if abs(z) <= 3 and 14 <= y <= 20:
            state = GRAY if z == 0 and y % 2 == 0 else BLACK
        else:
            state = LIGHT_GRAY
        s.set(x, y, z, state, "shuttlebay")


# ---------------------------------------------------------------------------
# 4. Impulse engine vents on the saucer's aft edge
# ---------------------------------------------------------------------------
def _add_impulse_engines(s: Shell) -> None:
    for sign in (1, -1):
        for y in range(52, 56):
            for az in range(12, 27):
                z = az * sign
                xs = [x for x in range(10, 40) if s.part(x, y, z) == "saucer"]
                if not xs:
                    continue
                x = min(xs)
                if s.occ(x - 1, y, z):
                    continue
                inner = 13 <= az <= 25 and 53 <= y <= 54
                if inner:
                    s.set(x, y, z, ORANGE if az in (14, 24) or y == 54 else RED, "impulse")
                    if s.occ(x + 1, y, z) and s.part(x + 1, y, z) == "saucer":
                        s.set(x + 1, y, z, SEA, "impulse_glow")
                else:
                    s.set(x, y, z, GRAY, "impulse")


# ---------------------------------------------------------------------------
# 5. Windows
# ---------------------------------------------------------------------------
def _window_state(slot: int, seed: int, lit_p: float = 0.5) -> str:
    return LIT if _hash01(slot, seed) < lit_p else BLACK


def _add_saucer_windows(s: Shell) -> None:
    # Rim band at Y=53: paired-window clusters around the circumference.
    slots = 110
    for (x, y, z), label in list(s.parts.items()):
        if label != "saucer" or y != 53:
            continue
        r = math.hypot(x - s.cx, z)
        if r < 68.8:
            continue
        if not any(not s.occ(x + dx, y, z + dz) for dx, dz in HORIZONTAL):
            continue
        theta = math.atan2(abs(z), x - s.cx)
        slot = int(theta / math.pi * slots) % slots
        if slot % 4 != 0:
            continue
        s.set(x, y, z, _window_state(slot, 101, 0.48), "window")


REGISTRY_UNDERSIDE_X0, REGISTRY_UNDERSIDE_X1 = 89, 149
REGISTRY_UNDERSIDE_Z0, REGISTRY_UNDERSIDE_Z1 = -4, 4


def _saucer_ring_windows(
    s: Shell,
    ring_q: float,
    slots: int,
    keep_period: int,
    seed: int,
    *,
    top: bool,
    lit_p: float = 0.48,
) -> None:
    # Choose the best block per (angular slot, side) so both sides of the
    # centreline get identical, mirror-symmetric ring windows.
    best: dict[tuple[int, int], tuple[float, int, int, int]] = {}
    for (x, y, z), label in list(s.parts.items()):
        if label != "saucer":
            continue
        if top:
            if s.occ(x, y + 1, z):
                continue
        else:
            if s.occ(x, y - 1, z):
                continue
            # Keep the saucer-underside registry box clear of ring windows.
            if REGISTRY_UNDERSIDE_X0 <= x <= REGISTRY_UNDERSIDE_X1 and (
                REGISTRY_UNDERSIDE_Z0 <= z <= REGISTRY_UNDERSIDE_Z1
            ):
                continue
        r = math.hypot(x - s.cx, z)
        q = r / s.saucer_r
        score = abs(q - ring_q)
        if score > 0.022:
            continue
        theta = math.atan2(abs(z), x - s.cx)
        slot = int(theta / math.pi * slots) % slots
        if slot % keep_period != 0:
            continue
        side_key = 0 if z == 0 else (1 if z > 0 else -1)
        key = (slot, side_key)
        if key not in best or score < best[key][0]:
            best[key] = (score, x, y, z)
        elif score == best[key][0] and (x, y, z) < best[key][1:]:
            # Deterministic tie-break independent of iteration order.
            best[key] = (score, x, y, z)
    for (slot, _side), (_score, x, y, z) in best.items():
        s.set(x, y, z, _window_state(slot, seed, lit_p), "window")


def _flank_surface(
    s: Shell, x: int, y: int, label: str, side: int, z_max: int = 24
) -> int | None:
    """Outermost exposed block z on ``side`` (+1/-1) for the given part."""
    for az in range(z_max, 0, -1):
        z = az * side
        if s.part(x, y, z) == label and not s.occ(x, y, z + side):
            return z
    return None


def _add_hull_windows(s: Shell) -> None:
    # Engineering hull flank rows (both sides).
    hull_rows = (
        # (y, x_min, x_max, period, width, offset, seed, lit_p)
        (18, -60, 26, 9, 4, 0, 111, 0.50),
        (22, -56, 24, 11, 3, 5, 113, 0.42),
    )
    for y, x_min, x_max, period, width, offset, seed, lit_p in hull_rows:
        for side in (1, -1):
            for x in range(x_min, x_max + 1):
                local = (x - x_min + offset) % period
                if local >= width:
                    continue
                z = _flank_surface(s, x, y, "hull", side)
                if z is None:
                    continue
                state = _window_state((x + 100) // 2, seed, lit_p)
                s.set(x, y, z, state, "window")

    # Dorsal neck flank rows.
    neck_rows = (
        (37, 1, 36, 8, 3, 1, 121, 0.46),
        (43, 4, 42, 10, 2, 3, 123, 0.40),
    )
    for y, x_min, x_max, period, width, offset, seed, lit_p in neck_rows:
        for side in (1, -1):
            for x in range(x_min, x_max + 1):
                local = (x - x_min + offset) % period
                if local >= width:
                    continue
                z = _flank_surface(s, x, y, "neck", side, z_max=14)
                if z is None:
                    continue
                state = _window_state((x + 50) // 2, seed, lit_p)
                s.set(x, y, z, state, "window")


# ---------------------------------------------------------------------------
# 6. Nacelle warp grilles (inboard faces)
# ---------------------------------------------------------------------------
GRILLE_X0, GRILLE_X1 = -136, -17
GRILLE_Y0, GRILLE_Y1 = 59, 64


def _add_nacelle_grilles(s: Shell) -> None:
    for side in (1, -1):
        center_z = s.p.nacelle_z * side
        for x in range(GRILLE_X0, GRILLE_X1 + 1):
            for y in range(GRILLE_Y0, GRILLE_Y1 + 1):
                # Innermost block of this nacelle at (x, y).
                if side > 0:
                    zs = [z for z in range(40, 50) if s.part(x, y, z) == "nacelle"]
                    if not zs:
                        continue
                    z = min(zs)
                    out_air = not s.occ(x, y, z - 1)
                    behind = z + 1  # toward nacelle centre
                else:
                    zs = [z for z in range(-50, -40) if s.part(x, y, z) == "nacelle"]
                    if not zs:
                        continue
                    z = max(zs)
                    out_air = not s.occ(x, y, z + 1)
                    behind = z - 1
                if not out_air:
                    # Pylon or something else covers the inner wall here.
                    continue
                frame = y in (GRILLE_Y0, GRILLE_Y1) or x in (GRILLE_X0, GRILLE_X1)
                rib = (x - GRILLE_X0) % 6 == 0
                if frame or rib:
                    state = LIGHT_GRAY if frame and y in (GRILLE_Y0, GRILLE_Y1) else GRAY
                    s.set(x, y, z, state, "grille_frame")
                else:
                    state = LIGHT_BLUE if y in (61, 62) else BLUE
                    s.set(x, y, z, state, "grille")
                    if s.occ(x, y, behind) and s.part(x, y, behind) == "nacelle":
                        s.set(x, y, behind, SEA, "grille_glow")


# ---------------------------------------------------------------------------
# 7. Bussard collector caps at the nacelle bows
# ---------------------------------------------------------------------------
def _add_bussard_caps(s: Shell) -> None:
    """Refit-era blue radiator-grille nacelle caps with a light-gray frame."""
    for side in (1, -1):
        face: list[tuple[int, int, int]] = []
        for (x, y, z), label in s.parts.items():
            if x == s.p.nacelle_front_x and label == "nacelle" and (z > 0) == (side > 0):
                face.append((x, y, z))
        if not face:
            continue
        ys = [y for _, y, _ in face]
        zs = [z for _, _, z in face]
        cy = 0.5 * (min(ys) + max(ys))
        cz = 0.5 * (min(zs) + max(zs))
        min_y, max_y = min(ys), max(ys)
        min_z, max_z = min(zs), max(zs)
        for x, y, z in face:
            border = y in (min_y, max_y) or z in (min_z, max_z)
            if border:
                state = LIGHT_GRAY
            elif (z % 2 == 0):
                state = LIGHT_BLUE
            else:
                state = BLUE
            s.set(x, y, z, state, "bussard")
            if state != LIGHT_GRAY and s.occ(x - 1, y, z) and s.part(x - 1, y, z) == "nacelle":
                s.set(x - 1, y, z, SEA, "bussard_glow")


# ---------------------------------------------------------------------------
# 7b. Partial-block hull smoothing (item 10)
# ---------------------------------------------------------------------------
PLATING_STATES = frozenset({WHITE, QUARTZ, LIGHT_GRAY, GRAY})
SMOOTH_PARTS = frozenset({"pylon", "saucer", "hull"})


def _slab_for(state: str, top_side: bool) -> str:
    if state in (WHITE, QUARTZ):
        return QUARTZ_SLAB_BOTTOM if top_side else QUARTZ_SLAB_TOP
    return STONE_SLAB_BOTTOM if top_side else STONE_SLAB_TOP


def _plan_hull_slabs(s: Shell) -> list[tuple[int, int, int, str]]:
    """Plan half-height slabs on top/bottom steps of pylon, saucer and hull.

    Computed from the base plating before windows/lettering so the additions
    are mirror-symmetric and never overwrite detail blocks.  The registry
    underside box is kept clear of smoothing slabs.
    """
    additions: list[tuple[int, int, int, str]] = []
    seen: set[tuple[int, int, int]] = set()
    snapshot = list(s.w.blocks.items())
    for (x, y, z), state in snapshot:
        label = s.parts.get((x, y, z))
        if label not in SMOOTH_PARTS or state not in PLATING_STATES:
            continue
        if not s.exposed(x, y, z):
            continue
        in_registry_box = (
            label == "saucer"
            and REGISTRY_UNDERSIDE_X0 <= x <= REGISTRY_UNDERSIDE_X1
            and REGISTRY_UNDERSIDE_Z0 <= z <= REGISTRY_UNDERSIDE_Z1
        )

        def in_torpedo_zone(cx: int, cy: int, cz: int) -> bool:
            return (
                TORPEDO_X_MIN <= cx <= TORPEDO_X_MAX
                and 27 <= cy <= 32
                and abs(cz) <= TORPEDO_Z_HALF
            )

        # Top surface: fill half of the air cell above when a horizontal
        # neighbour column is one block higher.
        if not s.occ(x, y + 1, z) and y + 1 <= 70 and not in_registry_box:
            for dx, dz in HORIZONTAL:
                if s.part(x + dx, y + 1, z + dz) == label and s.occ(x + dx, y + 1, z + dz):
                    key = (x, y + 1, z)
                    if key not in seen and not in_torpedo_zone(*key):
                        seen.add(key)
                        additions.append((*key, _slab_for(state, True)))
                    break
        # Underside: extend half a block down when a neighbour is lower.
        if not s.occ(x, y - 1, z) and y - 1 >= 0 and not in_registry_box:
            for dx, dz in HORIZONTAL:
                if s.part(x + dx, y - 1, z + dz) == label and s.occ(x + dx, y - 1, z + dz):
                    key = (x, y - 1, z)
                    if key not in seen and not in_torpedo_zone(*key):
                        seen.add(key)
                        additions.append((*key, _slab_for(state, False)))
                    break
    return additions


def _apply_hull_slabs(s: Shell, additions: list[tuple[int, int, int, str]]) -> None:
    for x, y, z, state in additions:
        if not s.occ(x, y, z):
            s.set(x, y, z, state, "hull_slab")


# ---------------------------------------------------------------------------
# 8. Bridge and lower sensor dome detail
# ---------------------------------------------------------------------------
def _add_domes_detail(s: Shell) -> None:
    # Bridge dome body: pearl panels, light-gray sensor cap at the apex.
    for (x, y, z), label in list(s.parts.items()):
        if label != "bridge" or not s.exposed(x, y, z):
            continue
        if y >= 70:
            state = LIGHT_GRAY
        elif y == 69:
            state = LIGHT_GRAY if _hash01(x // 2, abs(z) // 2, 71) < 0.6 else QUARTZ
        elif y == 63:
            state = LIGHT_GRAY
        else:
            h = _hash01(x // 2, y // 2, abs(z) // 2, 73)
            state = WHITE if h < 0.52 else QUARTZ if h < 0.94 else LIGHT_GRAY
        s.set(x, y, z, state, "bridge")

    # Dark viewport band around the exposed dome ring at Y=65 (lit windows on
    # the bow arc); Y=64 is mostly buried inside the saucer top.
    for (x, y, z), label in list(s.parts.items()):
        if label != "bridge" or y != 65:
            continue
        if not any(not s.occ(x + dx, y, z + dz) for dx, dz in HORIZONTAL):
            continue
        theta = math.atan2(abs(z), x - s.cx)
        slot = int(theta / math.pi * 32) % 32
        state = BLACK
        if math.cos(theta) > 0.2 and slot % 3 == 0:
            state = LIT
        s.set(x, y, z, state, "window")

    # Lower sensor dome: dark housing with a blue-white glowing sensor eye.
    eye: set[tuple[int, int, int]] = set()
    for (x, y, z), label in list(s.parts.items()):
        if label != "lower_dome":
            continue
        if y == 41:
            s.set(x, y, z, LIGHT_GRAY, "lower_dome")
        elif y == 40:
            s.set(x, y, z, GRAY, "lower_dome")
        elif y == 39:
            if (x - int(s.cx), z) == (0, 0):
                s.set(x, y, z, SEA, "lower_dome")
            else:
                s.set(x, y, z, LIGHT_BLUE, "lower_dome")
                eye.add((x, y, z))
    for x, y, z in eye:
        if s.part(x, y + 1, z) == "lower_dome":
            s.set(x, y + 1, z, SEA, "lower_dome_glow")


# ---------------------------------------------------------------------------
# 9. Registry lettering (saucer underside + nacelle outer flanks)
# ---------------------------------------------------------------------------
REGISTRY_NACELLE_X0 = -110
REGISTRY_NACELLE_Y_TOP = 64
REGISTRY_SAUCER_X0 = 90


def _add_registry(s: Shell) -> None:
    pixels, width = text_pixels(REGISTRY_TEXT)

    # Nacelle outer flanks: readable from each side (mirrored in X on port).
    for side in (1, -1):
        for col, row in pixels:
            x = REGISTRY_NACELLE_X0 + (col if side > 0 else width - 1 - col)
            y = REGISTRY_NACELLE_Y_TOP - row
            if side > 0:
                zs = [z for z in range(60, 42, -1) if s.part(x, y, z) == "nacelle"]
                if not zs:
                    continue
                z = zs[0]
                if s.occ(x, y, z + 1):
                    continue
            else:
                zs = [z for z in range(-60, -42) if s.part(x, y, z) == "nacelle"]
                if not zs:
                    continue
                z = zs[0]
                if s.occ(x, y, z - 1):
                    continue
            s.set(x, y, z, BLACK, "registry")

    # Saucer underside, forward of the lower sensor dome.  Viewed from below
    # with the bow to the right, +Z is up, so glyph row 0 (top) maps to +Z.
    for col, row in pixels:
        x = REGISTRY_SAUCER_X0 + col
        z = 3 - row  # rows 0..6 -> z +3..-3
        # Ring windows may already have re-labelled a surface block; accept
        # both so lettering always lands cleanly on the hull skin.
        ys = [y for y in range(38, 58) if s.part(x, y, z) in ("saucer", "window")]
        if not ys:
            continue
        y = min(ys)
        if s.occ(x, y - 1, z):
            continue
        s.set(x, y, z, BLACK, "registry")


# ---------------------------------------------------------------------------
# 10. Navigation / running lights
# ---------------------------------------------------------------------------
def _add_nav_lights(s: Shell) -> None:
    # Saucer rim port (red, -Z) and starboard (lime/green, +Z).
    for sign, state in ((-1, RED), (1, LIME)):
        x, y, z = int(s.cx), 54, 70 * sign
        if s.part(x, y, z) == "saucer":
            s.set(x, y, z, state, "nav_light")
            if s.occ(x, y, z - sign):
                s.set(x, y, z - sign, SEA, "nav_light_glow")

    # Bow white running light at the saucer leading edge.
    if s.part(152, 54, 0) == "saucer":
        s.set(152, 54, 0, SEA, "nav_light")

    # Aft white tail lights on the two nacelle stern tips.
    for side in (1, -1):
        tips = [
            (x, y, z)
            for (x, y, z), label in s.parts.items()
            if label == "nacelle" and x == s.p.nacelle_back_x and (z > 0) == (side > 0)
        ]
        if not tips:
            continue
        cy = 0.5 * (min(y for _, y, _ in tips) + max(y for _, y, _ in tips))
        cz = 0.5 * (min(z for _, _, z in tips) + max(z for _, _, z in tips))
        best = min(tips, key=lambda t: (t[1] - cy) ** 2 + (t[2] - cz) ** 2)
        s.set(*best, SEA, "nav_light")


# ---------------------------------------------------------------------------
# Public builder
# ---------------------------------------------------------------------------
def build_exterior(params: SilhouetteParams | None = None, *, name: str = "Starblock") -> World:
    """Build the M2 Enterprise-A world (M1 silhouette + exterior shell)."""
    p = params or DEFAULT
    world, parts = build_silhouette_parts(p, name=name)
    shell = Shell(world, parts, p)

    _apply_plating(shell)
    slab_additions = _plan_hull_slabs(shell)
    _add_torpedo_bay(shell)
    _add_deflector(shell)
    _add_shuttlebay(shell)
    _add_impulse_engines(shell)
    _add_saucer_windows(shell)
    _saucer_ring_windows(shell, 0.85, 60, 3, 131, top=True, lit_p=0.46)
    _saucer_ring_windows(shell, 0.82, 75, 3, 133, top=False, lit_p=0.46)
    _saucer_ring_windows(shell, 0.58, 50, 3, 135, top=False, lit_p=0.42)
    _add_hull_windows(shell)
    _add_nacelle_grilles(shell)
    _add_bussard_caps(shell)
    _add_domes_detail(shell)
    _add_registry(shell)
    _add_nav_lights(shell)
    _apply_hull_slabs(shell, slab_additions)
    return world


__all__ = [
    "AIR",
    "EXTERIOR_PALETTE",
    "QUARTZ_SLAB_BOTTOM",
    "QUARTZ_SLAB_TOP",
    "STONE_SLAB_BOTTOM",
    "STONE_SLAB_TOP",
    "REGISTRY_UNDERSIDE_X0",
    "REGISTRY_UNDERSIDE_X1",
    "REGISTRY_UNDERSIDE_Z0",
    "REGISTRY_UNDERSIDE_Z1",
    "REGISTRY_TEXT",
    "Shell",
    "block_stats",
    "build_exterior",
    "text_pixels",
]
