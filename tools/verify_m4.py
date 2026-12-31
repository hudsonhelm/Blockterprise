#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and assert M4 state.

Starts the vanilla 26.4.1 server against ``build/starblock`` (universe
``build/``), waits for RCON on 127.0.0.1, checks:

* the M2 exterior shell is still intact (67 unchanged exterior probes);
* all 16 four-block deck levels, M3 corridors, ceiling lights and both sealed
  turbolift shafts with every stop marker are still intact;
* every M4 signature room is built as designed: bridge, transporter room,
  sickbay, sample crew quarters, cargo bay, ready room, conference/briefing
  room, main engineering (two levels, warp core, catwalk, railing) and the
  two-deck-high shuttlebay with its shuttle mockup, plus the new aft branch
  corridor on deck 14 connecting the trunk corridor to the hangar.

Then stops the server cleanly and scans the server log for block/palette
parse errors.  The RCON password is read from the git-ignored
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
    BAD_LOG_PATTERNS,
    G,
    K,
    L,
    LB,
    P,
    Q,
    R,
    S,
    W,
    Y,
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

# M4 palette additions
RC = "minecraft:red_concrete"
BC = "minecraft:blue_concrete"
LBC = "minecraft:light_blue_concrete"
CC = "minecraft:cyan_concrete"
IRON = "minecraft:iron_block"
GOLD = "minecraft:gold_block"
SHELF = "minecraft:bookshelf"

Check = tuple[str, int, int, int, str, bool]


def build_checks() -> list[Check]:
    # Start from the M3 gate (M2 exterior, 16 deck shells, corridors, shafts),
    # replacing the deck-62 shell sample that the bridge room now occupies.
    checks: list[Check] = [
        check for check in build_m3_checks() if not check[0].startswith("deck 62 ")
    ]

    def add(label: str, x: int, y: int, z: int, block: str, negate: bool = False) -> None:
        checks.append((label, x, y, z, block, negate))

    # --- Bridge (deck 62) ---------------------------------------------------
    add("bridge deck floor gray", 75, 62, 5, P)
    add("bridge floor clear +1", 75, 63, 5, AIR)
    add("bridge ceiling solid", 75, 66, 5, AIR, negate=True)
    add("bridge floor red zone", 85, 62, 0, RC)
    add("bridge floor red zone edge", 84, 62, -2, RC)
    add("bridge captain chair seat", 85, 63, 0, GOLD)
    add("bridge captain chair back", 85, 64, 0, RC)
    add("bridge captain armrest port", 85, 63, -1, P)
    add("bridge captain armrest starboard", 85, 63, 1, P)
    for z in range(-2, 3):
        add(f"bridge helm console body z={z}", 88, 63, z, P)
    add("bridge helm display -2", 88, 64, -2, LB)
    add("bridge helm display -1", 88, 64, -1, S)
    add("bridge helm display 0", 88, 64, 0, S)
    add("bridge helm display 1", 88, 64, 1, S)
    add("bridge helm display 2", 88, 64, 2, LB)
    for z in range(-3, 4):
        add(f"bridge viewscreen top z={z}", 90, 65, z, K)
    add("bridge viewscreen centre", 90, 64, 0, S)
    add("bridge viewscreen glass -2", 90, 64, -2, LB)
    add("bridge viewscreen glass 2", 90, 64, 2, LB)
    add("bridge viewscreen frame -3", 90, 64, -3, K)
    add("bridge viewscreen frame 3", 90, 64, 3, K)
    for z in (-5, 5):
        add(f"bridge wing console body a z={z}", 86, 63, z, P)
        add(f"bridge wing console body b z={z}", 87, 63, z, P)
        add(f"bridge wing console blue z={z}", 86, 64, z, LB)
        add(f"bridge wing console glow z={z}", 87, 64, z, S)
    for z in (-4, 4):
        add(f"bridge aft console body a z={z}", 75, 63, z, P)
        add(f"bridge aft console body b z={z}", 76, 63, z, P)
        add(f"bridge aft console blue z={z}", 75, 64, z, LB)
        add(f"bridge aft console glow z={z}", 76, 64, z, S)
    for x, z in ((86, 5), (86, -5), (88, 3), (88, -3), (85, 0), (77, 4), (77, -4)):
        add(f"bridge ceiling light ({x},{z})", x, 65, z, S)
    for x in range(80, 84):
        add(f"bridge shaft route floor ({x},2)", x, 62, 2, AIR, negate=True)
        add(f"bridge shaft route feet ({x},2)", x, 63, 2, AIR)
        add(f"bridge shaft route head ({x},2)", x, 64, 2, AIR)
    add("bridge saucer threshold kept -1", 79, 62, -1, Y)
    add("bridge saucer threshold kept 0", 79, 62, 0, Y)

    # --- Transporter room (deck 50) ----------------------------------------
    for x in (49, 50):
        add(f"transporter door feet x={x}", x, 51, 1, AIR)
        add(f"transporter door head x={x}", x, 52, 1, AIR)
        add(f"transporter door lintel x={x}", x, 53, 1, S)
        add(f"transporter threshold x={x}", x, 50, 1, Y)
    for x in (48, 51):
        for dy in (1, 2):
            add(f"transporter door jamb x={x} dy={dy}", x, 50 + dy, 1, Y)
    add("transporter pad border corner", 48, 50, 6, Y)
    add("transporter pad border far", 52, 50, 10, Y)
    add("transporter pad inner cyan", 50, 50, 7, CC)
    add("transporter pad inner cyan 2", 51, 50, 9, CC)
    add("transporter pad centre glow", 50, 50, 8, S)
    for x, z in ((48, 6), (48, 10), (52, 6), (52, 10)):
        add(f"transporter emitter base ({x},{z})", x, 51, z, P)
        add(f"transporter emitter light ({x},{z})", x, 52, z, S)
    for x in range(47, 54):
        add(f"transporter console body x={x}", x, 51, 13, P)
    add("transporter console display blue a", 47, 52, 13, LB)
    add("transporter console display black a", 48, 52, 13, K)
    add("transporter console display glow", 50, 52, 13, S)
    add("transporter console display black b", 52, 52, 13, K)
    add("transporter console display blue b", 53, 52, 13, LB)
    add("transporter wall strip port a", 43, 52, 4, S)
    add("transporter wall strip port b", 43, 52, 12, S)
    add("transporter wall strip starboard a", 57, 52, 4, S)
    add("transporter wall strip starboard b", 57, 52, 12, S)
    for x, z in ((50, 8), (48, 4), (52, 4), (47, 12), (53, 12)):
        add(f"transporter ceiling light ({x},{z})", x, 53, z, S)
    add("transporter protected floor M2", 43, 50, 10, Q)

    # --- Sickbay (deck 50) --------------------------------------------------
    for x in (49, 50):
        add(f"sickbay door feet x={x}", x, 51, -2, AIR)
        add(f"sickbay door head x={x}", x, 52, -2, AIR)
        add(f"sickbay door lintel x={x}", x, 53, -2, S)
        add(f"sickbay threshold x={x}", x, 50, -2, Y)
    add("sickbay aisle floor a", 49, 50, -5, LBC)
    add("sickbay aisle floor b", 50, 50, -9, LBC)
    for bx in (46, 50, 54):
        add(f"sickbay bed pillow x={bx}", bx, 51, -12, BC)
        add(f"sickbay bed sheet a x={bx}", bx, 51, -11, W)
        add(f"sickbay bed sheet b x={bx}", bx, 51, -10, W)
        add(f"sickbay monitor x={bx}", bx, 52, -14, S)
        add(f"sickbay monitor frame x={bx}", bx, 53, -14, K)
    for z in range(-9, -4):
        add(f"sickbay console body z={z}", 56, 51, z, P)
    add("sickbay console blue a", 56, 52, -9, LB)
    add("sickbay console glow a", 56, 52, -8, S)
    add("sickbay console black", 56, 52, -7, K)
    add("sickbay console glow b", 56, 52, -6, S)
    add("sickbay console blue b", 56, 52, -5, LB)
    for z in range(-7, -3):
        add(f"sickbay cabinet body z={z}", 44, 51, z, W)
        add(f"sickbay cabinet top z={z}", 44, 52, z, G)
    for x, z in ((46, -6), (50, -6), (54, -6), (49, -11), (51, -11)):
        add(f"sickbay ceiling light ({x},{z})", x, 53, z, S)
    add("sickbay ceiling warm light", 50, 53, -4, L)

    # --- Crew quarters (deck 50) -------------------------------------------
    for x in (65, 66):
        add(f"crew door feet x={x}", x, 51, 1, AIR)
        add(f"crew door head x={x}", x, 52, 1, AIR)
        add(f"crew door lintel x={x}", x, 53, 1, S)
        add(f"crew threshold x={x}", x, 50, 1, Y)
    add("crew rug corner", 63, 50, 4, BC)
    add("crew rug centre", 66, 50, 6, BC)
    add("crew rug far corner", 69, 50, 8, BC)
    for start in (61, 69):
        for y in (51, 52):
            add(f"crew bunk frame ({start},{y})", start, y, 10, IRON)
            add(f"crew bunk sheet ({start},{y})", start + 1, y, 10, W)
            add(f"crew bunk blanket ({start},{y})", start + 2, y, 10, BC)
    for z in range(4, 8):
        add(f"crew desk body z={z}", 60, 51, z, P)
        add(f"crew locker feet z={z}", 72, 51, z, G)
        add(f"crew locker head z={z}", 72, 52, z, G)
    add("crew desk terminal black a", 60, 52, 4, K)
    add("crew desk terminal glow", 60, 52, 5, S)
    add("crew desk terminal blue", 60, 52, 6, LB)
    add("crew desk terminal black b", 60, 52, 7, K)
    for x in range(65, 68):
        add(f"crew viewport x={x}", x, 52, 11, L)
    for x, z in ((64, 3), (70, 3), (66, 6), (68, 8)):
        add(f"crew ceiling light ({x},{z})", x, 53, z, L)

    # --- Cargo bay (deck 10) ------------------------------------------------
    for x in (24, 25):
        add(f"cargo door feet x={x}", x, 11, 1, AIR)
        add(f"cargo door head x={x}", x, 12, 1, AIR)
        add(f"cargo door lintel x={x}", x, 13, 1, S)
        add(f"cargo threshold x={x}", x, 10, 1, Y)
    add("cargo hazard border a", 24, 10, 2, Y)
    add("cargo hazard border b", 29, 10, 5, Y)
    add("cargo hazard border c", 20, 10, 5, Y)
    add("cargo hazard border d", 24, 10, 10, Y)
    add("cargo crate left a", 20, 11, 5, P)
    add("cargo crate left b", 20, 12, 5, P)
    add("cargo crate left c", 21, 11, 6, P)
    add("cargo crate left d", 20, 11, 8, G)
    add("cargo crate right a", 28, 11, 4, IRON)
    add("cargo crate right b", 28, 12, 4, IRON)
    add("cargo crate right c", 29, 11, 5, IRON)
    add("cargo crate right low", 28, 11, 8, P)
    add("cargo crate right low top air", 28, 12, 8, AIR)
    for x in range(23, 27):
        add(f"cargo container body x={x}", x, 11, 9, IRON)
        add(f"cargo container top x={x}", x, 12, 9, Y)
    for x, z in ((22, 4), (27, 4), (22, 8), (27, 8), (24, 6), (25, 6)):
        add(f"cargo ceiling light ({x},{z})", x, 13, z, S)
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
    add("ready centre panel blue b", 69, 59, -11, B)
    for x in range(67, 70):
        add(f"ready centre panel lit x={x}", x, 60, -11, L)
    add("ready desk top centre", 67, 59, -8, Q)
    add("ready desk side a", 66, 59, -8, P)
    add("ready desk side b", 68, 59, -8, P)
    add("ready terminal glow", 67, 60, -8, S)
    add("ready terminal blue a", 66, 60, -8, LB)
    add("ready terminal blue b", 68, 60, -8, LB)
    add("ready chair seat", 67, 59, -9, BC)
    add("ready chair back", 67, 60, -9, BC)
    for z in range(-7, -4):
        add(f"ready couch seat z={z}", 73, 59, z, BC)
        add(f"ready couch back z={z}", 73, 60, z, BC)
    for x, z in ((65, -6), (71, -6), (68, -5), (68, -9)):
        add(f"ready ceiling light ({x},{z})", x, 61, z, L)

    # --- Conference / briefing room (deck 58) ------------------------------
    for x in (69, 70):
        add(f"conference door feet x={x}", x, 59, 1, AIR)
        add(f"conference door head x={x}", x, 60, 1, AIR)
        add(f"conference door lintel x={x}", x, 61, 1, S)
        add(f"conference threshold x={x}", x, 58, 1, Y)
    add("conference aisle floor", 64, 58, 7, G)
    add("conference blue zone", 70, 58, 7, BC)
    for x in range(66, 75):
        add(f"conference table border a x={x}", x, 59, 6, P)
        add(f"conference table border b x={x}", x, 59, 8, P)
    add("conference table end a", 66, 59, 7, P)
    add("conference table end b", 74, 59, 7, P)
    add("conference table quartz a", 67, 59, 7, Q)
    add("conference table quartz b", 73, 59, 7, Q)
    add("conference table display blue a", 68, 59, 7, LB)
    add("conference table display glow a", 69, 59, 7, S)
    add("conference table display glow b", 70, 59, 7, S)
    add("conference table display glow c", 71, 59, 7, S)
    add("conference table display blue b", 72, 59, 7, LB)
    for z in (5, 9):
        for x in (67, 69, 71, 73):
            add(f"conference chair ({x},{z})", x, 59, z, BC)
    add("conference end chair a", 65, 59, 7, BC)
    add("conference end chair b", 75, 59, 7, BC)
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
    for x, z in ((67, 3), (73, 3), (67, 11), (73, 11)):
        add(f"conference ceiling light ({x},{z})", x, 61, z, L)
    add("conference table light", 70, 61, 7, S)

    # --- Main engineering (decks 18 + 22) -----------------------------------
    add("engineering lower floor", 19, 18, 3, P)
    add("engineering hazard sun a", 20, 18, 4, Y)
    add("engineering hazard black a", 20, 18, 5, K)
    add("engineering hazard sun b", 24, 18, 8, Y)
    for y in range(19, 26):
        add(f"engineering core centre y={y}", 22, y, 6, S)
        add(f"engineering core face -X y={y}", 21, y, 6, LB)
        add(f"engineering core face +X y={y}", 23, y, 6, LB)
        add(f"engineering core face -Z y={y}", 22, y, 5, LB)
        add(f"engineering core face +Z y={y}", 22, y, 7, LB)
        add(f"engineering core corner a y={y}", 21, y, 5, IRON)
        add(f"engineering core corner b y={y}", 23, y, 7, IRON)
    add("engineering catwalk slab a", 19, 22, 2, IRON)
    add("engineering catwalk slab b", 22, 22, 3, IRON)
    add("engineering catwalk slab c", 22, 22, 10, IRON)
    add("engineering void gap a", 21, 22, 4, AIR)
    add("engineering void gap b", 22, 22, 4, AIR)
    add("engineering void gap c", 23, 22, 8, AIR)
    for z in range(4, 9):
        add(f"engineering railing port z={z}", 20, 23, z, LB)
        add(f"engineering railing starboard z={z}", 24, 23, z, LB)
    for x in range(21, 24):
        add(f"engineering railing front x={x}", x, 23, 3, LB)
        add(f"engineering railing back x={x}", x, 23, 9, LB)
    for x in range(20, 25):
        add(f"engineering console body x={x}", x, 19, 10, P)
        add(f"engineering upper display top x={x}", x, 24, 11, K)
    add("engineering console blue a", 20, 20, 10, LB)
    add("engineering console black a", 21, 20, 10, K)
    add("engineering console glow", 22, 20, 10, S)
    add("engineering console black b", 23, 20, 10, K)
    add("engineering console blue b", 24, 20, 10, LB)
    add("engineering display frame a", 20, 23, 11, K)
    add("engineering display blue a", 21, 23, 11, LB)
    add("engineering display glow", 22, 23, 11, S)
    add("engineering display blue b", 23, 23, 11, LB)
    add("engineering display frame b", 24, 23, 11, K)
    for x in (18, 26):
        for y in (20, 24):
            add(f"engineering sconce ({x},{y})", x, y, 6, S)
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
    for f, cells in (
        (18, ((19, 2), (25, 2), (19, 10), (25, 10), (21, 2), (23, 2))),
        (22, ((19, 2), (25, 2), (19, 10), (25, 10), (22, 2), (22, 10))),
    ):
        for x, z in cells:
            add(f"engineering ceiling light {f} ({x},{z})", x, f + 3, z, S)

    # --- Shuttlebay + shuttle mockup (decks 14 + 18) + branch corridor -----
    add("shuttlebay floor base", -40, 14, 6, G)
    add("shuttlebay pad interior", -45, 14, 0, P)
    add("shuttlebay pad border a", -51, 14, 0, Y)
    add("shuttlebay pad border b", -41, 14, 0, Y)
    add("shuttlebay pad border c", -45, 14, 6, Y)
    add("shuttlebay deck-18 slab removed a", -51, 18, 0, AIR)
    add("shuttlebay deck-18 slab removed b", -40, 18, 0, AIR)
    add("shuttlebay roof solid", -45, 22, 0, AIR, negate=True)
    add("shuttlebay wall dado", -53, 15, 0, P)
    add("shuttlebay wall band 16", -53, 16, 0, G)
    add("shuttlebay wall band 17", -53, 17, 0, W)
    add("shuttlebay wall band 18", -53, 18, 0, G)
    add("shuttlebay wall band 19", -53, 19, 0, P)
    add("shuttlebay hazard band black", -53, 20, 0, K)
    add("shuttlebay hazard band yellow", -53, 20, 1, Y)
    add("shuttlebay trim band black", -53, 21, 0, K)
    add("shuttlebay trim band gray", -53, 21, 1, P)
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
    add("shuttle upper hull roof", -46, 18, 0, W)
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
        add(f"shuttle pod hull front side={side}", -44, 18, side, G)
        add(f"shuttle pod glow side={side}", -44, 17, side, S)
        for x in (-47, -46, -45, -44):
            add(f"shuttle skid side={side} x={x}", x, 15, side // 2, P)
    for x in (-46, -45):
        add(f"shuttle pylon starboard x={x}", x, 17, 3, P)
        add(f"shuttle pylon port x={x}", x, 17, -3, P)
    add("shuttlebay clear space around shuttle", -45, 17, 5, AIR)
    for x, z in ((-49, -4), (-49, 0), (-49, 4), (-44, -4), (-44, 0), (-44, 4), (-39, -4), (-39, 0), (-39, 4)):
        add(f"shuttlebay ceiling light ({x},{z})", x, 21, z, S)
    add("branch corridor floor a", -36, 14, 2, P)
    add("branch corridor floor b", -20, 14, 3, P)
    add("branch corridor floor c", 0, 14, 2, P)
    add("branch corridor floor d", 20, 14, 3, P)
    add("branch corridor connector a", 19, 14, 1, P)
    add("branch corridor connector b", 20, 14, 1, P)
    add("branch corridor headroom a", -20, 15, 2, AIR)
    add("branch corridor headroom b", -20, 16, 3, AIR)
    add("branch light a", -35, 18, 2, S)
    add("branch light b", -31, 18, 3, S)
    add("branch light c", 17, 18, 3, S)
    add("branch light skips engineering a", 18, 18, 2, AIR, negate=True)
    add("branch light skips engineering b", 20, 18, 3, AIR, negate=True)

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
            conn.command("forceload add -160 -80 160 80")
            waited = 0.0
            while waited < 60.0:
                probe = conn.command("execute if block 0 0 0 minecraft:gray_concrete")
                if "not loaded" not in probe:
                    break
                time.sleep(1.0)
                waited += 1.0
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
            conn.command("forceload remove -160 -80 160 80")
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
    bad_lines = [
        line
        for line in log_text.splitlines()
        if any(pattern in line.lower() for pattern in BAD_LOG_PATTERNS)
    ]
    if bad_lines:
        failures.append("server log reported block/palette problems: " + " | ".join(bad_lines[:5]))

    print(f"RCON block assertions: {passed}/{len(CHECKS)} passed")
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
