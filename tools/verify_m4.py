#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and assert M4.1 state.

Starts the vanilla 26.4.1 server against ``build/starblock`` (universe
``build/``), waits for RCON on 127.0.0.1, checks:

* the M2 exterior shell is still intact (skin, windows, deflector, grilles,
  bussards, former livery areas blended as plating, nav lights, domes,
  shuttlebay, envelope), including the
  M4.1 torpedo bay, refined nacelle caps and partial-block hull smoothing;
* all 16 four-block deck levels, M3 corridors (with side walls) and both
  sealed turbolift shafts with every stop marker are still intact;
* every M4/M4.1 signature room is built as designed: high-domed bridge,
  circular six-pad transporter, sickbay, sample crew quarters, cargo bay,
  ready room, conference/briefing room, enlarged two-level main engineering,
  and the two-deck-high shuttlebay extended to the exterior hatch, plus the
  deck-14 aft branch corridor;
* all 15 temporary stair flights, 3x3 floor-number glyphs at all 19 stops,
  hollow lit nacelle interiors, and the ground layer below the keel.

The default world is now M5, so inherited M3 shaft-air, doorway-air and
corridor-head probes at the intentional M5 static-car floor, iron-door, call
button and selector button cells are updated to the expected M5 blocks.  Full
M5 datapack and functional checks live in ``tools/verify_m5.py``.

Then stops the server cleanly and scans the server log for block/palette
parse errors (ignoring only the known benign OSHI Win32 0x57 startup
exception).  The RCON password is read from the git-ignored
``tools/server/server.properties`` and never printed.

Run with the project venv:
    python tools/verify_m4.py
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from mcrcon import MCRcon

from verify_m3 import (
    AIR,
    B,
    G,
    K,
    L,
    LB,
    P,
    Q,
    S,
    W,
    Y,
    bad_log_lines,
    build_checks as build_m3_checks,
    read_properties,
    wait_for_rcon,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = REPO_ROOT / "tools" / "server"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / "java.exe"
WORLD_ROOT = REPO_ROOT / "build"
WORLD_NAME = "starblock"
LOG_PATH = WORLD_ROOT / "_verify_m4_server.log"

# M4/M4.1 palette additions and partial states.
RC = "minecraft:red_concrete"
BC = "minecraft:blue_concrete"
LBC = "minecraft:light_blue_concrete"
CC = "minecraft:cyan_concrete"
IRON = "minecraft:iron_block"
GOLD = "minecraft:gold_block"
SHELF = "minecraft:bookshelf"
DIRT = "minecraft:dirt"
STONE = "minecraft:stone"
GRASS = "minecraft:grass_block[snowy=false]"
BLUE_CARPET = "minecraft:blue_carpet"
LG = "minecraft:light_gray_concrete"

Q_SLAB_T = "minecraft:smooth_quartz_slab[type=top]"
Q_SLAB_B = "minecraft:smooth_quartz_slab[type=bottom]"
S_SLAB_T = "minecraft:smooth_stone_slab[type=top]"
S_SLAB_B = "minecraft:smooth_stone_slab[type=bottom]"
D_SLAB_T = "minecraft:dark_oak_slab[type=top]"
D_SLAB_B = "minecraft:dark_oak_slab[type=bottom]"
BUTTON_WALL = "minecraft:oak_button[face=wall,facing=north,powered=false]"
BUTTON_FLOOR = "minecraft:oak_button[face=floor,facing=north,powered=false]"


def q_stair(facing: str) -> str:
    return (
        f"minecraft:quartz_stairs[facing={facing},half=bottom,"
        "shape=straight,waterlogged=false]"
    )


def trap(facing: str, *, half: str = "bottom", open_: bool = False) -> str:
    return (
        f"minecraft:dark_oak_trapdoor[facing={facing},half={half},"
        f"open={'true' if open_ else 'false'},powered=false,waterlogged=false]"
    )


Check = tuple[str, int, int, int, str, bool]

# Corridor/deck M3 probes that intentionally changed in M4.1 (terrain below
# the keel, and the shuttlebay extension opening the deck-14/18 hull there).
STALE_M3_LABELS = {
    "M2 below keel",
    "M2 bridge dome ring",
    "deck 14 floor",
    "deck 14 ceiling solid",
    "deck 18 floor",
}

# 3x3 glyphs used for the floor-number markers (mirrors the generator).
_GLYPHS = {
    "0": ("111", "101", "111"),
    "1": ("010", "110", "010"),
    "2": ("111", "001", "111"),
    "3": ("111", "011", "111"),
    "4": ("101", "111", "001"),
    "5": ("111", "100", "111"),
    "6": ("111", "110", "111"),
    "7": ("111", "001", "010"),
    "8": ("111", "111", "111"),
    "9": ("111", "101", "111"),
    "B": ("111", "110", "111"),
    "R": ("111", "110", "101"),
}

DECK_LEVELS = tuple(range(2, 63, 4))
BRIDGE_FLOOR = DECK_LEVELS[-1]


def deck_short_label(floor: int) -> str:
    return "BR" if floor == BRIDGE_FLOOR else str(DECK_LEVELS.index(floor) + 1)


def _glyph_offsets(text: str) -> list[tuple[int, int]]:
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for ch in text:
        for row_idx, row in enumerate(_GLYPHS[ch]):
            for col_idx, bit in enumerate(row):
                if bit == "1":
                    offsets.append((cursor + col_idx, row_idx))
        cursor += 4
    return offsets


def _floor_number_cells(text: str, start: int, f: int, z: int) -> list[tuple[int, int, int]]:
    width = len(text) * 4 - 1
    return [
        (
            start + (width - 1 - col) if z == 1 else start + col,
            f + 3 - row,
            z,
        )
        for col, row in _glyph_offsets(text)
    ]


# Actual wall-plane placement (z, start_x) chosen by the generator for the
# 18 turbolift-stop sequential deck marks (1..15); the bridge floor mark is BR.
TRUNK_NUMBERS = {
    2: (-2, 19),
    6: (1, 20),
    10: (1, 19),
    14: (1, 21),
    18: (-2, 20),
    22: (-2, 20),
    26: (1, 19),
    30: (1, 19),
    34: (1, 19),
    38: (1, 19),
    42: (1, 19),
    46: (1, 19),
    50: (1, 19),
}
SAUCER_NUMBERS = {
    42: (1, 73),
    46: (1, 73),
    50: (1, 73),
    54: (1, 73),
    58: (1, 73),
}


BUTTON_SOUTH = "minecraft:oak_button[face=wall,facing=south,powered=false]"
M5_DOOR_FACING = "east"


def m5_door_state(half: str, hinge: str) -> str:
    return (
        f"minecraft:iron_door[facing={M5_DOOR_FACING},half={half},"
        f"hinge={hinge},open=false,powered=false]"
    )


def build_m5_overrides() -> dict[tuple[int, int, int], str]:
    """Expected M5 blocks at cells that inherited M3 probes treated as air."""
    overrides: dict[tuple[int, int, int], str] = {}
    # Mirrors the current shared interior.SHAFTS table.  Stop changes require
    # updating this verifier together with the generator and verify_m3/m5.
    for name, x0, z0, door_x, thr_x, first, last in (
        ("trunk", 16, -1, 18, 19, 2, 50),
        ("saucer", 81, -1, 80, 79, 42, 62),
    ):
        for f in range(first, last + 1, 4):
            for x in (x0, x0 + 1):
                for z in (z0, z0 + 1):
                    # Trunk deck 2 floor is protected M2 keel skin (white).
                    if not (name == "trunk" and f == 2):
                        overrides[(x, f, z)] = IRON
            for z in (z0, z0 + 1):
                hinge = "left" if z == z0 else "right"
                overrides[(door_x, f + 1, z)] = m5_door_state("lower", hinge)
                overrides[(door_x, f + 2, z)] = m5_door_state("upper", hinge)
            # In-car selector button on the wall opposite the doorway.
            overrides[(x0, f + 2, z0 + 1)] = BUTTON_WALL
            # Exterior call button beside the threshold (south-facing).
            if name == "trunk":
                call = (thr_x + 1, f + 2, z0)
            elif f == last:
                # Saucer bridge deck 62 has no side support at thr_x - 1.
                call = (thr_x, f + 2, z0)
            else:
                call = (thr_x - 1, f + 2, z0)
            overrides[call] = BUTTON_SOUTH
    return overrides


def build_checks() -> list[Check]:
    # Start from the M3 gate (M2 exterior, 16 deck shells, corridors, shafts),
    # replacing the deck-62 shell sample that the bridge room now occupies and
    # the four deck/keel probes intentionally changed by M4.1.  M5 cells that
    # were intentionally changed from air are updated below.
    m5_overrides = build_m5_overrides()
    checks: list[Check] = []
    for check in build_m3_checks():
        label, x, y, z, block, negate = check
        if label.startswith("deck 62 ") or label in STALE_M3_LABELS:
            continue
        if not negate and (x, y, z) in m5_overrides:
            block = m5_overrides[(x, y, z)]
        checks.append((label, x, y, z, block, negate))

    def add(label: str, x: int, y: int, z: int, block: str, negate: bool = False) -> None:
        checks.append((label, x, y, z, block, negate))

    # --- Ground layer under the ship (M4.1; 20,000 x 20,000 world) ---------
    # The prebuilt patch is chunk-aligned X -256..255, Z -176..175 and uses the
    # same Y -24..-20 layers as the flat generator that fills the rest of the
    # 20,000-block world border (-10000..+10000 on both axes).
    for x, z in ((0, 0), (255, 175), (-256, -176), (255, -176), (-256, 175)):
        add(f"terrain grass ({x},{z})", x, -20, z, GRASS)
        add(f"terrain dirt -21 ({x},{z})", x, -21, z, DIRT)
        add(f"terrain dirt -22 ({x},{z})", x, -22, z, DIRT)
        add(f"terrain dirt -23 ({x},{z})", x, -23, z, DIRT)
        add(f"terrain stone -24 ({x},{z})", x, -24, z, STONE)
        add(f"terrain air above ({x},{z})", x, -19, z, AIR)
        add(f"terrain air below ({x},{z})", x, -25, z, AIR)
    # Adjacent generated chunks join the prebuilt patch with no seams/holes.
    for x, z in ((256, 0), (-257, 0), (0, 176), (0, -177)):
        add(f"terrain seam grass ({x},{z})", x, -20, z, GRASS)
        add(f"terrain seam dirt ({x},{z})", x, -21, z, DIRT)
        add(f"terrain seam stone ({x},{z})", x, -24, z, STONE)
        add(f"terrain seam air above ({x},{z})", x, -19, z, AIR)
        add(f"terrain seam air below ({x},{z})", x, -25, z, AIR)
    # Far terrain inside the border is produced on demand by the flat generator.
    for x, z in ((9990, 9990), (-9990, -9990), (9990, -9990), (-9990, 9990)):
        add(f"far terrain grass ({x},{z})", x, -20, z, GRASS)
        add(f"far terrain dirt -21 ({x},{z})", x, -21, z, DIRT)
        add(f"far terrain dirt -22 ({x},{z})", x, -22, z, DIRT)
        add(f"far terrain dirt -23 ({x},{z})", x, -23, z, DIRT)
        add(f"far terrain stone -24 ({x},{z})", x, -24, z, STONE)
        add(f"far terrain air above ({x},{z})", x, -19, z, AIR)
        add(f"far terrain air below ({x},{z})", x, -25, z, AIR)

    # --- Refined exterior details (M4.1 items 1, 6, 9, 10) ------------------
    # Torpedo launcher housing at the forward base of the dorsal neck: a
    # solid lintel/plate framing two distinct 2x2 forward tube recesses.
    add("torpedo housing top solid", 33, 30, 0, G)
    add("torpedo housing top white", 33, 30, 2, W)
    add("torpedo forward lintel centre", 35, 30, 0, P)
    add("torpedo forward lintel starboard", 35, 30, 2, P)
    add("torpedo forward lintel port", 35, 30, -2, P)
    add("torpedo forward outer jamb +4", 35, 28, 4, G)
    add("torpedo forward outer jamb -4", 35, 28, -4, G)
    add("torpedo forward centre pier z0", 35, 28, 0, G)
    add("torpedo forward centre pier z1", 35, 29, 1, G)
    add("torpedo mouth starboard lower open", 35, 28, 2, AIR)
    add("torpedo mouth starboard upper open", 35, 29, 3, AIR)
    add("torpedo mouth port lower open", 35, 28, -2, AIR)
    add("torpedo mouth port upper open", 35, 29, -3, AIR)
    add("torpedo tube starboard back black", 34, 28, 2, K)
    add("torpedo tube starboard glow", 34, 29, 2, S)
    add("torpedo tube starboard back black b", 34, 29, 3, K)
    add("torpedo tube port back black", 34, 28, -2, K)
    add("torpedo tube port glow", 34, 29, -2, S)
    add("torpedo tube port back black b", 34, 29, -3, K)
    # Former livery areas blend into plating, and the old exclusion box now
    # carries normal hull smoothing and underside ring windows again.
    add("former livery saucer N", 90, 42, 3, W)
    add("former livery saucer A", 148, 50, 0, G)
    add("former livery box plating", 110, 49, -2, W)
    add("former livery box smoothing slab", 123, 49, 0, Q_SLAB_T)
    add("former livery box window resumed", 140, 50, 1, L)
    # Blue bussard collector caps with light-gray frame (both sides).
    add("bussard starboard frame", -1, 65, 52, G)
    add("bussard starboard blue", -1, 66, 47, B)
    add("bussard starboard light blue", -1, 66, 48, LB)
    add("bussard starboard glow", -2, 66, 47, S)
    add("bussard port frame", -1, 65, -52, G)
    add("bussard port blue", -1, 66, -47, B)
    add("bussard port light blue", -1, 66, -48, LB)
    add("bussard port glow", -2, 66, -47, S)
    # Partial-block hull smoothing (mirror-symmetric slab pairs).
    add("hull slab pylon top port", -75, 47, 42, S_SLAB_T)
    add("hull slab pylon top starboard", -75, 47, -42, S_SLAB_T)
    add("hull slab saucer under port", 45, 56, 60, S_SLAB_B)
    add("hull slab saucer under starboard", 45, 56, -60, S_SLAB_B)
    add("hull slab saucer top port", 45, 50, 58, S_SLAB_T)
    add("hull slab saucer top starboard", 45, 50, -58, S_SLAB_T)
    add("shuttlebay step slab aft", -73, 15, 0, Q_SLAB_T)
    add("shuttlebay step slab port", -67, 15, 0, Q_SLAB_B)
    add("shuttlebay step slab pair", -70, 15, 5, Q_SLAB_T)
    add("shuttlebay step slab mirror", -70, 15, -5, Q_SLAB_T)

    # --- Bridge (deck 62) ---------------------------------------------------
    add("bridge deck floor gray", 77, 62, 6, P)
    add("bridge aisle clear", 75, 63, 0, AIR)
    add("bridge floor red zone", 84, 62, 2, RC)
    add("bridge floor red zone port", 84, 62, -2, RC)
    # Raised stepped dome over the centre; protected skin and y=69 cap kept.
    add("bridge dome open centre 85/66", 85, 66, 0, AIR)
    add("bridge dome open centre 85/67", 85, 67, 0, AIR)
    add("bridge dome open centre 85/68", 85, 68, 0, AIR)
    add("bridge dome open centre 82/67", 82, 67, 0, AIR)
    add("bridge dome open centre 82/68", 82, 68, 0, AIR)
    add("bridge dome cap solid", 85, 69, 0, AIR, negate=True)
    add("bridge dome apex lantern", 82, 69, 0, L)
    add("bridge shaft core cap solid a", 81, 66, -1, AIR, negate=True)
    add("bridge shaft core cap solid b", 82, 66, 0, AIR, negate=True)
    add("bridge core collar light a", 80, 66, -2, L)
    add("bridge core collar light b", 83, 66, -2, L)
    add("bridge core collar light c", 80, 66, 1, L)
    add("bridge core collar light d", 83, 66, 1, L)
    # Captain's chair/dais.
    add("bridge captain pedestal", 85, 62, 0, GOLD)
    add("bridge captain chair seat", 85, 63, 0, q_stair("west"))
    add("bridge captain armrest port", 85, 63, -1, trap("west"))
    add("bridge captain armrest starboard", 85, 63, 1, trap("east"))
    add("bridge captain backrest port", 85, 64, -1, trap("north", open_=True))
    add("bridge captain backrest starboard", 85, 64, 1, trap("north", open_=True))
    add("bridge captain chair clear", 85, 64, 0, AIR)
    add("bridge old light cell clear", 85, 65, 0, AIR)
    add("bridge above chair open", 85, 66, 0, AIR)
    # Flush ceiling ring lights, none over the captain's chair.
    for x, z in ((76, 0), (88, 0), (82, 6), (82, -6), (78, 4), (78, -4),
                 (86, 4), (86, -4), (76, 3), (76, -3), (88, 3), (88, -3)):
        add(f"bridge ceiling light ({x},{z})", x, 66, z, L)
    # Split forward helm and navigation consoles.
    for z in (-2, -1, 1, 2):
        add(f"bridge helm/nav body z={z}", 88, 63, z, P)
    add("bridge helm trap port", 88, 64, -2, trap("south"))
    add("bridge helm display port", 88, 64, -1, S)
    add("bridge console aisle", 88, 64, 0, AIR)
    add("bridge nav display starboard", 88, 64, 1, S)
    add("bridge nav trap starboard", 88, 64, 2, trap("north"))
    # Enlarged viewscreen.
    for z in range(-3, 4):
        add(f"bridge viewscreen sill z={z}", 90, 63, z, K)
        expected = K if abs(z) == 3 else (S if z == 0 else LB)
        add(f"bridge viewscreen row1 z={z}", 90, 64, z, expected)
        add(f"bridge viewscreen row2 z={z}", 90, 65, z, expected)
    # Curved perimeter stations around the oval ring (selected probes).
    for x, z, top in (
        (75, 5, trap("north")),
        (89, 5, trap("north")),
        (78, 7, S),
        (86, 7, S),
        (82, 8, S),
        (82, -8, S),
        (85, 8, trap("north")),
        (85, -8, trap("south")),
        (75, -5, trap("south")),
    ):
        add(f"bridge perimeter body ({x},{z})", x, 63, z, P)
        add(f"bridge perimeter top ({x},{z})", x, 64, z, top)
    # Stairwell wall on the port-aft bridge edge.
    add("bridge stairwell wall dado", 75, 63, -4, P)
    add("bridge stairwell wall trim", 75, 64, -4, W)
    # Integrated turbolift alcove framing and door route.
    for z in (-2, 1):
        add(f"bridge alcove pillar base z={z}", 79, 63, z, W)
        add(f"bridge alcove pillar mid z={z}", 79, 64, z, LG)
        add(f"bridge alcove pillar top z={z}", 79, 65, z, W)
    add("bridge alcove header port", 79, 65, -1, Q_SLAB_T)
    add("bridge alcove header starboard", 79, 65, 0, Q_SLAB_T)
    add("bridge shaft door iron a", 80, 63, -1, m5_door_state("lower", "left"))
    add("bridge shaft door iron b", 80, 64, 0, m5_door_state("upper", "right"))
    add("bridge shaft lintel a", 80, 65, -1, S)
    add("bridge shaft lintel b", 80, 65, 0, S)
    for x in range(80, 84):
        add(f"bridge shaft route floor ({x},2)", x, 62, 2, AIR, negate=True)
        add(f"bridge shaft route feet ({x},2)", x, 63, 2, AIR)
        add(f"bridge shaft route head ({x},2)", x, 64, 2, AIR)
    add("bridge saucer threshold kept -1", 79, 62, -1, Y)
    add("bridge saucer threshold kept 0", 79, 62, 0, Y)

    # --- Transporter room (deck 50, circular six-pad) ----------------------
    for x in (49, 50):
        add(f"transporter door feet x={x}", x, 51, 1, AIR)
        add(f"transporter door head x={x}", x, 52, 1, AIR)
        add(f"transporter door lintel x={x}", x, 53, 1, S)
        add(f"transporter threshold x={x}", x, 50, 1, Y)
    for x in (48, 51):
        for dy in (1, 2):
            add(f"transporter door jamb x={x} dy={dy}", x, 50 + dy, 1, Y)
    add("transporter pad centre glow", 50, 50, 7, S)
    add("transporter pad outer ring bow", 50, 50, 3, Y)
    add("transporter pad outer ring aft", 50, 50, 11, CC)
    for idx, (x, z) in enumerate(
        ((50, 4), (53, 6), (53, 9), (50, 11), (47, 9), (47, 6))
    ):
        add(f"transporter circular pad {idx}", x, 50, z, CC)
    for idx, (x, z) in enumerate(
        ((54, 8), (52, 11), (48, 11), (46, 8), (48, 4), (52, 4))
    ):
        add(f"transporter emitter base {idx}", x, 51, z, P)
        add(f"transporter emitter light {idx}", x, 52, z, S)
    for x in range(47, 54):
        add(f"transporter console body x={x}", x, 51, 13, P)
    add("transporter console display blue a", 47, 52, 13, LB)
    add("transporter console display black a", 48, 52, 13, K)
    add("transporter console display glow b", 49, 52, 13, S)
    add("transporter console key", 50, 52, 13, BUTTON_WALL)
    add("transporter console trapdoor", 50, 52, 12, trap("north"))
    add("transporter console slab a", 48, 52, 12, D_SLAB_T)
    add("transporter console slab b", 52, 52, 12, D_SLAB_T)
    add("transporter console display black b", 52, 52, 13, K)
    add("transporter console display blue b", 53, 52, 13, LB)
    add("transporter wall strip a", 43, 52, 4, S)
    add("transporter wall strip b", 43, 52, 12, S)
    add("transporter wall strip c", 57, 52, 12, S)
    for x, z in (
        (50, 6),
        (48, 9),
        (52, 9),
        (50, 12),
        (46, 4),
        (54, 4),
        (46, 12),
        (54, 12),
    ):
        add(f"transporter ceiling light ({x},{z})", x, 54, z, L)
    add("transporter protected floor M2", 43, 50, 10, Q)

    # --- Sickbay (deck 50, partial-block biobeds) ---------------------------
    for x in (49, 50):
        add(f"sickbay door feet x={x}", x, 51, -2, AIR)
        add(f"sickbay door head x={x}", x, 52, -2, AIR)
        add(f"sickbay door lintel x={x}", x, 53, -2, S)
        add(f"sickbay threshold x={x}", x, 50, -2, Y)
    add("sickbay aisle floor a", 49, 50, -5, LBC)
    add("sickbay aisle floor b", 50, 50, -9, LBC)
    for bx in (46, 50, 54):
        add(f"sickbay bed pillow x={bx}", bx, 51, -12, BLUE_CARPET)
        add(f"sickbay bed sheet a x={bx}", bx, 51, -11, Q_SLAB_B)
        add(f"sickbay bed sheet b x={bx}", bx, 51, -10, Q_SLAB_B)
        add(f"sickbay headboard x={bx}", bx, 52, -13, trap("north"))
        add(f"sickbay monitor x={bx}", bx, 52, -14, S)
        add(f"sickbay monitor frame x={bx}", bx, 53, -14, K)
    for z in range(-9, -4):
        add(f"sickbay console body z={z}", 56, 51, z, P)
    add("sickbay console blue a", 56, 52, -9, LB)
    add("sickbay console glow a", 56, 52, -8, S)
    add("sickbay console black", 56, 52, -7, K)
    add("sickbay console glow b", 56, 52, -6, S)
    add("sickbay console blue b", 56, 52, -5, LB)
    add("sickbay console partial trapdoor", 55, 51, -9, trap("west"))
    add("sickbay console button", 55, 51, -8, BUTTON_FLOOR)
    for z in range(-7, -3):
        add(f"sickbay cabinet body z={z}", 44, 51, z, W)
        add(f"sickbay cabinet top z={z}", 44, 52, z, G)
        add(f"sickbay cabinet shelf z={z}", 45, 51, z, D_SLAB_T)
    for x, z in ((46, -6), (50, -6), (54, -6), (49, -11), (51, -11), (44, -4)):
        add(f"sickbay ceiling light ({x},{z})", x, 54, z, L)
    add("sickbay ceiling warm light", 50, 54, -4, L)

    # --- Crew quarters (deck 50, partial-block bunk beds) -------------------
    for x in (65, 66):
        add(f"crew door feet x={x}", x, 51, 1, AIR)
        add(f"crew door head x={x}", x, 52, 1, AIR)
        add(f"crew door lintel x={x}", x, 53, 1, S)
        add(f"crew threshold x={x}", x, 50, 1, Y)
    add("crew rug floor edge", 64, 50, 4, G)
    for x, z in ((63, 4), (66, 6), (69, 8)):
        add(f"crew rug carpet ({x},{z})", x, 51, z, BLUE_CARPET)
    for start in (61, 69):
        for dy, slab in ((1, Q_SLAB_B), (2, D_SLAB_B)):
            add(f"crew bunk frame ({start},{dy})", start, 50 + dy, 10, IRON)
            add(f"crew bunk mattress ({start},{dy})", start + 1, 50 + dy, 10, slab)
            add(f"crew bunk blanket ({start},{dy})", start + 2, 50 + dy, 10, BLUE_CARPET)
        add(f"crew bunk side trapdoor ({start})", start, 51, 9, trap("east"))
        add(f"crew bunk top trapdoor ({start})", start + 1, 53, 10, trap("north", open_=True))
    for z in range(4, 8):
        add(f"crew desk body z={z}", 60, 51, z, P)
        if z != 5:
            add(f"crew desk top z={z}", 61, 51, z, D_SLAB_T)
        add(f"crew locker feet z={z}", 72, 51, z, G)
        add(f"crew locker head z={z}", 72, 52, z, G)
        add(f"crew locker trapdoor z={z}", 71, 51, z, trap("west"))
    add("crew desk terminal black a", 60, 52, 4, K)
    add("crew desk terminal glow", 60, 52, 5, S)
    add("crew desk terminal blue", 60, 52, 6, LB)
    add("crew desk terminal black b", 60, 52, 7, K)
    add("crew desk button", 61, 51, 5, BUTTON_FLOOR)
    for x in range(65, 68):
        add(f"crew viewport x={x}", x, 52, 11, L)
    add("crew chair stair", 61, 51, 3, q_stair("north"))
    for x, z in (
        (64, 3),
        (70, 3),
        (66, 6),
        (68, 8),
        (62, 8),
        (70, 8),
        (64, 8),
        (70, 5),
    ):
        add(f"crew ceiling light ({x},{z})", x, 54, z, L)

    # --- Cargo bay (deck 10, partial crates) --------------------------------
    for x in (24, 25):
        add(f"cargo door feet x={x}", x, 11, 1, AIR)
        add(f"cargo door head x={x}", x, 12, 1, AIR)
        add(f"cargo door lintel x={x}", x, 13, 1, S)
        add(f"cargo threshold x={x}", x, 10, 1, Y)
    add("cargo hazard border a", 24, 10, 2, Y)
    add("cargo hazard border b", 29, 10, 5, Y)
    add("cargo hazard border c", 20, 10, 5, Y)
    add("cargo crate left a", 20, 11, 5, P)
    add("cargo crate left b", 20, 12, 5, P)
    add("cargo crate left lid", 20, 13, 5, trap("north", open_=True))
    add("cargo crate left c", 21, 11, 6, P)
    add("cargo crate left d", 20, 11, 8, G)
    add("cargo crate left lid 2", 20, 13, 8, trap("north", open_=True))
    add("cargo crate right a", 28, 11, 4, IRON)
    add("cargo crate right b", 28, 12, 4, IRON)
    add("cargo crate right lid", 28, 13, 4, trap("north", open_=True))
    add("cargo crate right low", 28, 11, 8, P)
    add("cargo crate right low lid", 28, 12, 8, trap("north", open_=True))
    for x in range(23, 27):
        add(f"cargo container body x={x}", x, 11, 9, IRON)
        add(f"cargo container top x={x}", x, 12, 9, Y)
        add(f"cargo container lid x={x}", x, 13, 9, S_SLAB_T)
    for x, z in (
        (22, 4),
        (27, 4),
        (22, 8),
        (27, 8),
        (24, 6),
        (25, 6),
        (22, 6),
        (27, 6),
    ):
        add(f"cargo ceiling light ({x},{z})", x, 14, z, L)
    add("cargo protected floor M2", 30, 10, 11, Q)

    # --- Ready room (deck 58) ----------------------------------------------
    for x in (67, 68):
        add(f"ready door feet x={x}", x, 59, -2, AIR)
        add(f"ready door head x={x}", x, 60, -2, AIR)
        add(f"ready door lintel x={x}", x, 61, -2, S)
        add(f"ready threshold x={x}", x, 58, -2, Y)
    for x in (64, 65, 66, 70, 71, 72):
        add(f"ready bookshelf low x={x}", x, 59, -11, SHELF)
        add(f"ready bookshelf high x={x}", x, 60, -11, SHELF)
    add("ready centre panel blue a", 67, 59, -11, B)
    add("ready centre panel glow", 68, 59, -11, S)
    add("ready centre panel lit a", 67, 60, -11, L)
    add("ready centre panel lit b", 68, 60, -11, L)
    add("ready centre panel lit c", 69, 60, -11, L)
    add("ready desk slab a", 66, 59, -8, S_SLAB_T)
    add("ready desk button", 67, 59, -8, BUTTON_FLOOR)
    add("ready desk slab b", 68, 59, -8, S_SLAB_T)
    add("ready terminal glow", 67, 60, -8, S)
    add("ready terminal blue a", 66, 60, -8, LB)
    add("ready terminal blue b", 68, 60, -8, LB)
    add("ready chair seat", 67, 59, -9, q_stair("south"))
    add("ready chair back", 67, 60, -9, trap("south"))
    add("ready chair arm a", 66, 59, -9, trap("west"))
    add("ready chair arm b", 68, 59, -9, trap("east"))
    for z in (-7, -5):
        add(f"ready couch base z={z}", 73, 59, z, BC)
        add(f"ready couch back z={z}", 73, 60, z, Q_SLAB_B)
        add(f"ready couch side z={z}", 72, 59, z, D_SLAB_T)
    add("ready couch seat z=-6", 73, 59, -6, q_stair("west"))
    add("ready couch back z=-6", 73, 60, -6, Q_SLAB_B)
    add("ready couch side z=-6", 72, 59, -6, D_SLAB_T)
    add("ready couch cushion", 73, 61, -6, BLUE_CARPET)
    for x, z in ((65, -6), (71, -6), (68, -5), (68, -9), (71, -9), (68, -7)):
        add(f"ready ceiling light ({x},{z})", x, 62, z, L)

    # --- Conference / briefing room (deck 58) ------------------------------
    for x in (69, 70):
        add(f"conference door feet x={x}", x, 59, 1, AIR)
        add(f"conference door head x={x}", x, 60, 1, AIR)
        add(f"conference door lintel x={x}", x, 61, 1, S)
        add(f"conference threshold x={x}", x, 58, 1, Y)
    add("conference aisle floor", 64, 58, 7, G)
    add("conference blue zone", 70, 58, 7, BC)
    for x in range(66, 75):
        add(f"conference table border a x={x}", x, 59, 6, S_SLAB_T)
        add(f"conference table border b x={x}", x, 59, 8, S_SLAB_T)
    add("conference table end a", 66, 59, 7, D_SLAB_T)
    add("conference table end b", 74, 59, 7, D_SLAB_T)
    add("conference table quartz a", 67, 59, 7, Q_SLAB_B)
    add("conference table quartz b", 73, 59, 7, Q_SLAB_B)
    add("conference table display blue a", 68, 59, 7, LB)
    add("conference table display glow a", 69, 59, 7, S)
    add("conference table display glow b", 70, 59, 7, S)
    add("conference table display glow c", 71, 59, 7, S)
    add("conference table display blue b", 72, 59, 7, LB)
    for x in (67, 69, 71, 73):
        add(f"conference chair north x={x}", x, 59, 5, q_stair("north"))
        add(f"conference chair south x={x}", x, 59, 9, q_stair("south"))
    add("conference end chair a", 65, 59, 7, q_stair("west"))
    add("conference end chair b", 75, 59, 7, q_stair("east"))
    for x in range(66, 75):
        add(f"conference display frame x={x}", x, 61, 13, K)
    add("conference display frame side a", 66, 60, 13, K)
    add("conference display frame side b", 74, 60, 13, K)
    add("conference display blue a", 67, 60, 13, LB)
    add("conference display glare a", 68, 60, 13, LB)
    add("conference display glow a", 69, 60, 13, S)
    add("conference display glow b", 70, 60, 13, S)
    add("conference display glow c", 71, 60, 13, S)
    add("conference display glare b", 72, 60, 13, LB)
    add("conference display blue b", 73, 60, 13, LB)
    for x, z in ((67, 3), (73, 3), (73, 11), (70, 4), (70, 10), (65, 7), (75, 7)):
        add(f"conference ceiling light ({x},{z})", x, 62, z, L)
    add("conference table light", 70, 62, 7, S)

    # --- Main engineering (decks 18 + 22, enlarged) -------------------------
    add("engineering lower floor", 19, 18, 3, P)
    add("engineering hazard yellow", 24, 18, 4, Y)
    add("engineering hazard black a", 24, 18, 5, K)
    add("engineering hazard black b", 24, 18, 3, K)
    add("engineering hazard black c", 32, 18, 11, K)
    add("engineering hazard black d", 24, 18, 7, K)
    for y in range(19, 26):
        add(f"engineering core centre y={y}", 28, y, 7, S)
        add(f"engineering core face -Z y={y}", 28, y, 6, LB)
        add(f"engineering core face +Z y={y}", 28, y, 8, LB)
        add(f"engineering core face -X y={y}", 27, y, 7, LB)
        add(f"engineering core face +X y={y}", 29, y, 7, LB)
        add(f"engineering core corner -X-Z y={y}", 27, y, 6, IRON)
        add(f"engineering core corner +X+Z y={y}", 29, y, 8, IRON)
    add("engineering catwalk slab a", 19, 22, 2, IRON)
    add("engineering catwalk slab b", 22, 22, 3, IRON)
    add("engineering catwalk slab c", 22, 22, 10, IRON)
    add("engineering void gap a", 27, 22, 5, AIR)
    add("engineering void gap b", 28, 22, 5, AIR)
    add("engineering core floor face a", 28, 22, 6, LB)
    add("engineering core floor glow", 28, 22, 7, S)
    add("engineering core floor face b", 28, 22, 8, LB)
    for x, z in sorted(
        {
            (24, 5),
            (24, 6),
            (24, 7),
            (24, 8),
            (24, 9),
            (25, 4),
            (25, 10),
            (26, 4),
            (26, 10),
            (27, 4),
            (27, 10),
            (28, 4),
            (29, 4),
            (30, 5),
            (30, 6),
            (30, 7),
            (30, 8),
        }
    ):
        add(f"engineering railing ({x},{z})", x, 23, z, LB)
    for x in range(25, 31):
        add(f"engineering console body x={x}", x, 19, 2, P)
    add("engineering console blue a", 25, 20, 2, LB)
    add("engineering console black a", 27, 20, 2, K)
    add("engineering console glow a", 29, 20, 2, S)
    add("engineering console glow b", 30, 20, 2, S)
    add("engineering console trapdoor", 25, 21, 2, trap("north"))
    add("engineering console button a", 26, 21, 2, BUTTON_FLOOR)
    add("engineering console button b", 27, 21, 2, BUTTON_FLOOR)
    add("engineering console button c", 29, 21, 2, trap("north"))
    add("engineering upper display blue a", 22, 23, 13, LB)
    add("engineering upper display frame a", 22, 24, 13, K)
    add("engineering upper display glow a", 23, 23, 12, S)
    add("engineering upper display frame b", 24, 23, 12, K)
    add("engineering upper display blue b", 25, 23, 12, LB)
    add("engineering upper display glow b", 26, 23, 11, S)
    add("engineering upper display frame c", 27, 23, 11, K)
    add("engineering upper display blue c", 28, 23, 10, LB)
    add("engineering sconce a", 18, 25, 2, S)
    add("engineering sconce b", 18, 21, 4, S)
    add("engineering sconce c", 18, 25, 5, S)
    add("engineering sconce d", 18, 21, 7, S)
    for f in (18, 22):
        for x in (21, 22):
            add(f"engineering door {f} feet x={x}", x, f + 1, 1, AIR)
            add(f"engineering door {f} head x={x}", x, f + 2, 1, AIR)
            add(f"engineering door {f} lintel x={x}", x, f + 3, 1, S)
            add(f"engineering door {f} threshold x={x}", x, f, 1, Y)
        for x in (20, 23):
            for dy in (1, 2):
                add(f"engineering door {f} jamb x={x} dy={dy}", x, f + dy, 1, Y)
    add("engineering shaft corner jamb a", 18, 19, 1, Y)
    add("engineering shaft corner jamb b", 18, 20, 1, Y)
    add("engineering shaft corner wall", 18, 21, 1, G)
    for x, z in ((20, 10), (24, 10), (28, 2)):
        add(f"engineering upper ceiling light ({x},{z})", x, 26, z, L)
    for x, z in ((20, 10), (24, 10), (32, 6), (24, 2)):
        add(f"engineering lower ceiling light ({x},{z})", x, 22, z, L)

    # --- Shuttlebay (extended to hatch) + branch corridor -------------------
    add("shuttlebay floor base", -40, 14, 6, G)
    add("shuttlebay pad interior", -45, 14, 0, P)
    add("shuttlebay pad border a", -51, 14, 0, Y)
    add("shuttlebay pad border b", -41, 14, 0, Y)
    add("shuttlebay pad border c", -45, 14, 6, Y)
    add("shuttlebay deck-18 slab removed a", -51, 18, 0, AIR)
    add("shuttlebay deck-18 slab removed b", -40, 18, 0, AIR)
    add("shuttlebay roof solid", -45, 22, 0, AIR, negate=True)
    add("shuttlebay original wall bands kept", -37, 15, 6, P)
    add("shuttlebay original wall band 16 kept", -37, 16, 6, G)
    add("shuttlebay original wall band 17 kept", -37, 17, 6, W)
    add("shuttlebay extension open at old wall a", -53, 15, 0, AIR)
    add("shuttlebay extension open at old wall b", -53, 17, 0, AIR)
    add("shuttlebay extension volume open a", -60, 16, 0, AIR)
    add("shuttlebay extension volume open b", -60, 20, 0, AIR)
    add("shuttlebay extension floor deck 14 a", -54, 14, 0, P)
    add("shuttlebay extension floor deck 14 b", -54, 14, -2, G)
    add("shuttlebay extension floor protected a", -60, 14, 0, Q)
    add("shuttlebay extension floor protected b", -60, 14, -2, Q)
    add("shuttlebay extension step slab bottom", -67, 15, 0, Q_SLAB_B)
    add("shuttlebay extension step slab top", -73, 15, 0, Q_SLAB_T)
    add("shuttlebay extension step slab port", -70, 15, 5, Q_SLAB_T)
    add("shuttlebay extension step slab starboard", -70, 15, -5, Q_SLAB_T)
    add("shuttlebay far end under hatch open", -73, 14, 0, AIR)
    add("shuttlebay far end clear", -72, 15, 0, K)
    add("shuttlebay hatch exterior intact", -74, 17, 0, K)
    add("shuttlebay hatch inner panel intact", -73, 17, 2, K)
    for z in (2, 3):
        add(f"shuttlebay door {z} threshold", -37, 14, z, Y)
        add(f"shuttlebay door {z} feet", -37, 15, z, AIR)
        add(f"shuttlebay door {z} head", -37, 16, z, AIR)
        add(f"shuttlebay door {z} lintel", -37, 17, z, S)
    for z in (1, 4):
        for y in (15, 16):
            add(f"shuttlebay door jamb z={z} y={y}", -37, y, z, Y)
    for x in range(-49, -42):
        for z in range(-2, 3):
            add(f"shuttle belly ({x},{z})", x, 16, z, P)
            add(f"shuttle upper hull ({x},{z})", x, 17, z, W)
    for z in (-1, 0, 1):
        add(f"shuttle nose hull z={z}", -42, 17, z, W)
        add(f"shuttle windshield z={z}", -42, 18, z, LB)
        add(f"shuttle rear glow z={z}", -50, 17, z, S)
    for x in (-47, -46, -45):
        add(f"shuttle side window starboard x={x}", x, 18, 2, LB)
        add(f"shuttle side window port x={x}", x, 18, -2, LB)
    for side in (-4, 4):
        for x in (-47, -46, -45):
            add(f"shuttle pod hull side={side} x={x}", x, 17, side, G)
        add(f"shuttle pod blue a side={side}", -46, 18, side, B)
        add(f"shuttle pod blue b side={side}", -45, 18, side, B)
        add(f"shuttle pod glow side={side}", -44, 17, side, S)
    add("shuttle partial cargo slab", -45, 18, 0, S_SLAB_T)
    add("shuttle partial trapdoor", -44, 18, -1, trap("north", open_=True))
    add("shuttlebay clear space around shuttle", -45, 17, 5, AIR)
    for x, z in ((-71, -4), (-68, -7), (-68, 2), (-44, 0), (-53, -4)):
        add(f"shuttlebay hanging light ({x},{z})", x, 20, z, S)
    # Branch corridor.
    add("branch corridor floor a", -36, 14, 2, P)
    add("branch corridor floor b", -20, 14, 3, P)
    add("branch corridor floor c", 0, 14, 2, P)
    add("branch corridor floor d", 20, 14, 3, P)
    add("branch corridor connector a", 19, 14, 1, P)
    add("branch corridor connector b", 20, 14, 1, P)
    add("branch corridor headroom a", -20, 15, 2, AIR)
    add("branch corridor headroom b", -20, 16, 3, AIR)
    add("branch corridor north wall", -36, 15, 4, P)
    add("branch corridor north wall 16", -36, 16, 4, W)
    add("branch corridor north wall 17", -36, 17, 4, G)
    add("branch light a", -35, 18, 2, L)
    add("branch light b", -31, 18, 3, L)
    add("branch light c", 17, 18, 3, L)
    add("branch light skips engineering a", 18, 18, 2, AIR, negate=True)
    add("branch light skips engineering b", 20, 18, 3, AIR, negate=True)

    # --- Corridor side walls and openings (M4.1 item 2) ---------------------
    for x, y, z, state in (
        (32, 11, 1, P),
        (32, 12, 1, W),
        (32, 13, 1, G),
        (30, 51, 1, P),
        (30, 52, 1, W),
        (30, 53, 1, G),
        (32, 11, -2, P),
        (32, 12, -2, W),
        (32, 13, -2, G),
    ):
        add(f"corridor wall ({x},{y},{z})", x, y, z, state)
    for x, y, z in (
        (19, 7, -2),
        (19, 8, -2),
        (19, 9, -2),
        (24, 11, -2),
        (24, 12, -2),
    ):
        add(f"corridor stairwell opening ({x},{y},{z})", x, y, z, AIR)
    add("branch connector opening a", 19, 15, 1, AIR)
    add("branch connector opening b", 19, 16, 1, AIR)
    add("branch connector opening c", 20, 17, 1, AIR)

    # --- Temporary stairs across all 15 deck transitions --------------------
    flights = [(2, 14, 2)]
    flights += [(f, 20, -3) for f in range(6, 50, 4)]
    flights += [(f, 75, -3) for f in (50, 54, 58)]
    stair_state = q_stair("east")
    for f_low, x0, z in flights:
        f_high = f_low + 4
        for k in range(4):
            add(
                f"stair {f_low}->{f_high} step {k}",
                x0 + k,
                f_low + 1 + k,
                z,
                stair_state,
            )
        for x in (x0 + 1, x0 + 2):
            add(f"stair {f_low}->{f_high} slab hole x={x}", x, f_high, z, AIR)

    # --- 3x3 sequential deck marks at all 19 turbolift stops ----------------
    for f in range(2, 51, 4):
        z, start = TRUNK_NUMBERS[f]
        cells = _floor_number_cells(deck_short_label(f), start, f, z)
        for idx in sorted({0, len(cells) // 2, len(cells) - 1}):
            add(f"deck mark trunk {f} cell {idx}", *cells[idx], K)
    for f in (42, 46, 50, 54, 58):
        z, start = SAUCER_NUMBERS[f]
        cells = _floor_number_cells(deck_short_label(f), start, f, z)
        for idx in sorted({0, len(cells) // 2, len(cells) - 1}):
            add(f"deck mark saucer {f} cell {idx}", *cells[idx], K)
    bridge_cells = [
        (75 + col, 62, 4 - row)
        for col, row in _glyph_offsets("BR")
    ]
    for idx in sorted({0, len(bridge_cells) // 2, len(bridge_cells) - 1}):
        add(f"deck mark bridge BR cell {idx}", *bridge_cells[idx], K)

    # --- Hollow lit nacelle interiors (teleport-only) -----------------------
    for x, y, z in (
        (-60, 60, 50),
        (-100, 62, 50),
        (-140, 60, 50),
        (-60, 59, 50),
        (-60, 60, -50),
        (-100, 62, -50),
        (-140, 60, -50),
        (-46, 60, 50),
        (-46, 60, -50),
    ):
        add(f"nacelle interior hollow ({x},{y},{z})", x, y, z, AIR)
    for x, z in ((-145, 50), (-136, 50), (-46, 50), (-19, 50), (-145, -50), (-136, -50), (-46, -50), (-19, -50)):
        add(f"nacelle interior light ({x},{z})", x, 63, z, S)
    for x, y, z, state in (
        (-141, 58, 50, P),
        (-123, 58, 50, P),
        (-145, 64, 50, W),
        (-80, 62, 56, Q),
        (-80, 62, 44, LB),
        (-141, 58, -50, P),
        (-123, 58, -50, P),
        (-145, 64, -50, W),
        (-80, 62, -56, Q),
        (-80, 62, -44, LB),
    ):
        add(f"nacelle skin intact ({x},{y},{z})", x, y, z, state)

    return checks


CHECKS = build_checks()


def main() -> int:
    props_path = SERVER_DIR / "server.properties"
    if not props_path.is_file():
        print(f"missing {props_path}", file=sys.stderr)
        return 2
    props = read_properties(props_path)
    if props.get("enable-rcon", "").lower() != "true":
        print("RCON is not enabled in tools/server/server.properties", file=sys.stderr)
        return 2
    host = props.get("server-ip", "127.0.0.1") or "127.0.0.1"
    if host not in {"127.0.0.1", "localhost"}:
        print(f"refusing to start: server-ip={host} is not loopback", file=sys.stderr)
        return 2
    port = int(props.get("rcon.port", "25575"))
    password = props["rcon.password"]
    if not (WORLD_ROOT / WORLD_NAME / "level.dat").is_file():
        print(
            f"missing world {WORLD_ROOT / WORLD_NAME} (run python -m enterprise_a.starblock)",
            file=sys.stderr,
        )
        return 2
    if not JAVA_EXE.is_file() or not (SERVER_DIR / "server.jar").is_file():
        print("missing tools/java/bin/java.exe or tools/server/server.jar", file=sys.stderr)
        return 2

    command = [
        str(JAVA_EXE),
        "-Xmx4G",
        "-jar",
        "server.jar",
        "--universe",
        str(WORLD_ROOT),
        "--world",
        WORLD_NAME,
        "nogui",
    ]
    log_file = LOG_PATH.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        command,
        cwd=str(SERVER_DIR),
        stdin=subprocess.DEVNULL,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    failures: list[str] = []
    passed = 0
    conn = None
    try:
        conn = wait_for_rcon(proc, port, password)
        try:
            border_response = conn.command("worldborder get")
            border_ok = "20000" in border_response.replace(",", "")
            # Vanilla caps force-loaded chunks at 256 per dimension: the
            # 21x11 ship window is 231 chunks; add the terrain probes (prebuilt
            # corners, generated seams, far border corners) individually.
            forceload_ranges = (
                (-160, -80, 160, 80),
                (255, 175, 255, 175),
                (-256, -176, -256, -176),
                (255, -176, 255, -176),
                (-256, 175, -256, 175),
                (256, 0, 256, 0),
                (-257, 0, -257, 0),
                (0, 176, 0, 176),
                (0, -177, 0, -177),
                (9990, 9990, 9990, 9990),
                (-9990, -9990, -9990, -9990),
                (9990, -9990, 9990, -9990),
                (-9990, 9990, -9990, 9990),
            )
            for x0, z0, x1, z1 in forceload_ranges:
                conn.command(f"forceload add {x0} {z0} {x1} {z1}")
            waited = 0.0
            while waited < 120.0:
                probe = conn.command("execute if block 0 0 0 minecraft:gray_concrete")
                far_probe = conn.command(
                    "execute if block 9990 -20 9990 minecraft:grass_block"
                )
                if "not loaded" not in probe and "test passed" in far_probe:
                    break
                time.sleep(1.0)
                waited += 1.0
            if border_ok:
                passed += 1
            else:
                failures.append(
                    f"world border expected 20000 blocks wide: {border_response!r}"
                )
            for label, x, y, z, block, negate in CHECKS:
                if negate:
                    response = conn.command(f"execute unless block {x} {y} {z} {block}")
                else:
                    response = conn.command(f"execute if block {x} {y} {z} {block}")
                ok = "test passed" in response.strip().lower()
                if ok:
                    passed += 1
                else:
                    failures.append(
                        f"{label} ({x},{y},{z}) expected "
                        f"{'not ' if negate else ''}{block}: {response!r}"
                    )
            for x0, z0, x1, z1 in forceload_ranges:
                conn.command(f"forceload remove {x0} {z0} {x1} {z1}")
            conn.command("stop")
        finally:
            conn.disconnect()
        deadline = time.time() + 60.0
        while proc.poll() is None and time.time() < deadline:
            time.sleep(0.5)
        if proc.poll() is None:
            proc.terminate()
            failures.append("server did not stop within 60 s")
    except Exception as exc:
        failures.append(f"verification error: {exc}")
        if proc.poll() is None:
            proc.terminate()
    finally:
        try:
            proc.wait(timeout=30.0)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()

    log_text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
    bad_lines = bad_log_lines(log_text)
    if bad_lines:
        failures.append("server log reported block/palette problems: " + " | ".join(bad_lines[:5]))

    print(f"RCON block assertions: {passed}/{len(CHECKS) + 1} passed")
    if failures:
        for failure in failures[:40]:
            print(f"FAIL: {failure}")
        if len(failures) > 40:
            print(f"... and {len(failures) - 40} more failures")
        print(f"server log tail ({LOG_PATH}):")
        tail = log_text.splitlines()[-15:]
        print("\n".join(tail))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
