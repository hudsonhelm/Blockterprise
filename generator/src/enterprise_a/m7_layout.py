"""Shared, data-driven layout for the M7 Home Region (Starblock landscape).

Everything that the terrain generator and the settlement builder both need to
agree on lives here: the 5,000 x 5,000 design bounds, the protected ship apron,
rivers/lakes, flattened pads, trail polylines and outpost centres.  Keeping the
anchors in one module means terrain flattening, tree exclusion, trail overlays
and structure placement can never drift apart.
"""

from __future__ import annotations

# --- Region bounds ---------------------------------------------------------
DESIGN_MIN = -2500
DESIGN_MAX = 2499
SIZE = DESIGN_MAX - DESIGN_MIN + 1  # 5000 design columns per axis
CHUNK_MIN = -157  # floor(-2500 / 16); full chunks x/z -2512..2511
CHUNK_MAX = 156
RIM = 12  # 12-block rim between design bounds and chunk edge stays flat base
BASE_Y = -20  # existing terrain top block (surface walk level is -19)
WALK_Y = BASE_Y + 1

# Prebuilt M5 patch that must remain byte-for-byte untouched.
APRON = (-256, 255, -176, 175)  # x0, x1, z0, z1 inclusive

# --- Settlement anchors ----------------------------------------------------
VILLAGE_CENTER = (-300, 575)
VILLAGE_PAD = (-385, -215, 500, 655)  # x0, x1, z0, z1 inclusive

WESTMERE_CENTER = (-500, -60)
WESTMERE_PAD = (-548, -452, -100, -20)

EASTFOLD_CENTER = (500, 40)
EASTFOLD_PAD = (452, 548, 0, 80)

PADS = (VILLAGE_PAD, WESTMERE_PAD, EASTFOLD_PAD)

# --- Trail centre lines (x, z) --------------------------------------------
# Trails start just outside the apron; overlays skip the apron rectangle.
WEST_TRAIL = (
    (-257, -60),
    (-310, -70),
    (-370, -52),
    (-425, -62),
    (-452, -60),
)
EAST_TRAIL = (
    (256, 40),
    (310, 48),
    (370, 32),
    (425, 42),
    (452, 40),
)
VILLAGE_TRAIL_NORTH = (
    (-240, 176),
    (-258, 240),
    (-285, 330),
    (-300, 420),
)
VILLAGE_TRAIL_SOUTH = (
    (-300, 460),
    (-300, 500),
)
TRAILS = (
    WEST_TRAIL,
    EAST_TRAIL,
    VILLAGE_TRAIL_NORTH,
    VILLAGE_TRAIL_SOUTH,
)

# --- River and lakes -------------------------------------------------------
BRIDGE_X = -300
BRIDGE_NORTH_Z = 420
BRIDGE_SOUTH_Z = 460
BRIDGE_DECK_X = (-301, -299)  # 3-wide walkable deck
BRIDGE_RAIL_X = (-302, -298)

RIVER_POINTS = (
    (-1850, 420),
    (-1400, 390),
    (-1000, 420),
    (-700, 400),
    (-450, 425),
    (-300, 440),
    (-100, 410),
    (150, 395),
    (450, 430),
    (800, 470),
    (1150, 500),
    (1600, 520),
)

# cx, cz, rx, rz
LAKES = (
    (-1850, 420, 150, 110),
    (1600, 520, 170, 125),
)

# Cherry grove accent east of the village.
CHERRY_GROVE_CENTER = (-80, 650)
CHERRY_GROVE_RADII = (135, 105)

# River/lake depth is capped at 3 blocks below the base surface.
MAX_WATER_DEPTH = 3


def in_apron(x: int, z: int) -> bool:
    x0, x1, z0, z1 = APRON
    return x0 <= x <= x1 and z0 <= z <= z1


def in_design(x: int, z: int) -> bool:
    return DESIGN_MIN <= x <= DESIGN_MAX and DESIGN_MIN <= z <= DESIGN_MAX


def in_pad(x: int, z: int, pad: tuple[int, int, int, int]) -> bool:
    x0, x1, z0, z1 = pad
    return x0 <= x <= x1 and z0 <= z <= z1
