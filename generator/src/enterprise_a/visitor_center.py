"""Visitor center under the Enterprise-A in the M5 apron (Starblock world).

The visitor center is built entirely below the ship's keel (``y < 0``) in the
chunk-aligned M5 apron.  It provides a welcome plaza, info lobby, Enterprise
scale-model exhibit, briefing theater, gift shop, cafe, observation terrace and
a circular six-pad transporter room whose button beams the player aboard the
Enterprise on Deck 13 (physical floor Y=50, centre pad 50.5, 51.0, 7.5).

New lit paths connect the apron edge at the Westmere, Eastfold and Village
trails to the visitor-center plaza.  The overlay is applied after the M7
landscape pass and patches only the M5 chunks it changes; ship blocks
(``y >= 0``) and every other M5 chunk stay untouched.
"""

from __future__ import annotations

import math
from pathlib import Path

from nbtlib import tag as t

from . import m7_layout as L
from .anvil import AIR, read_region_file, update_chunk_blocks, write_region_file

# --- Shared layout constants ------------------------------------------------
CENTER_X = 82
CENTER_Z = 0
FLOOR_Y = L.BASE_Y          # -20: top terrain block / building floor
WALK_Y = L.WALK_Y           # -19: first air block above the ground / floor top
BUILDING = (60, 104, -24, 24)  # x0, x1, z0, z1 inclusive
PLAZA = (64, 100, 26, 45)
PLAZA_CENTER = (82, 36)
TERRACE = (76, 88, -30, -25)
APPROACH = (80, 84, 25, 28)  # entrance portico footprint

# Three apron-entry paths ending at the visitor-center plaza.
WESTMERE_PATH = (
    (-256, -60),
    (-200, -48),
    (-130, -28),
    (-60, -8),
    (0, 16),
    (40, 34),
    (64, 36),
)
EASTFOLD_PATH = (
    (255, 40),
    (200, 36),
    (150, 38),
    (100, 36),
)
VILLAGE_PATH = (
    (-240, 175),
    (-190, 130),
    (-120, 104),
    (-40, 90),
    (20, 72),
    (60, 58),
    (82, 46),
)
PATHS = (WESTMERE_PATH, EASTFOLD_PATH, VILLAGE_PATH)
PATH_WIDTH = 1.65

# Transporter room (east wing) - mirrors the ship's circular six-pad room.
TRANSPORTER_CENTER = (94, -14)
TRANSPORTER_PADS = (
    (94, -17),
    (97, -15),
    (97, -12),
    (94, -10),
    (91, -12),
    (91, -15),
)
TRANSPORTER_EMITTERS = (
    (98, -13),
    (96, -10),
    (92, -10),
    (90, -13),
    (92, -17),
    (96, -17),
)
TRANSPORTER_BUTTON = (94, -18, -6)
TRANSPORTER_BUTTON_FACING = "north"
SHIP_TRANSPORTER_DEST = (50.5, 51.0, 7.5)
SHIP_TRANSPORTER_CENTER = (50, 7)

# Text labels spawned by the visitor_center datapack (x, y, z, text, color).
LABELS = (
    (82.5, -11.6, 27.0, "USS ENTERPRISE VISITOR CENTER", "aqua"),
    (82.5, -15.6, 38.0, "WELCOME TO STARBLOCK", "gold"),
    (73.5, -16.4, 18.8, "INFORMATION", "aqua"),
    (70.5, -15.3, 10.5, "HOME REGION MAP", "gold"),
    (68.5, -14.9, -17.5, "USS ENTERPRISE NCC-1701-A SCALE MODEL", "gold"),
    (69.5, -15.3, 2.5, "BRIEFING THEATER", "aqua"),
    (94.5, -15.3, -10.5, "TRANSPORTER ROOM - DECK 13", "aqua"),
    (94.5, -16.4, -7.2, "PRESS BUTTON TO BEAM ABOARD", "gold"),
    (94.5, -15.3, 17.5, "GIFT SHOP", "aqua"),
    (94.5, -15.3, 2.0, "GALLEY CAFE", "aqua"),
    (82.5, -15.2, -27.5, "OBSERVATION TERRACE", "gold"),
)

# --- Block states (vanilla Java 26.4.1) -------------------------------------
PATH = "minecraft:dirt_path"
GRASS = "minecraft:grass_block[snowy=false]"
SAND = "minecraft:sand"
WHITE = "minecraft:white_concrete"
LIGHT_GRAY = "minecraft:light_gray_concrete"
GRAY = "minecraft:gray_concrete"
CYAN = "minecraft:cyan_concrete"
BLUE = "minecraft:blue_concrete"
LIGHT_BLUE = "minecraft:light_blue_concrete"
BLACK = "minecraft:black_concrete"
YELLOW = "minecraft:yellow_concrete"
RED = "minecraft:red_concrete"
GOLD = "minecraft:gold_block"
IRON = "minecraft:iron_block"
GLASS = "minecraft:glass"
GLOW = "minecraft:pearlescent_froglight"
SEA = "minecraft:sea_lantern"
STONE_BRICKS = "minecraft:stone_bricks"
BOOKSHELF = "minecraft:bookshelf"

PLANKS = {
    "oak": "minecraft:oak_planks",
    "spruce": "minecraft:spruce_planks",
    "dark_oak": "minecraft:dark_oak_planks",
}
SLABS_B = {
    "oak": "minecraft:oak_slab[type=bottom]",
    "spruce": "minecraft:spruce_slab[type=bottom]",
    "dark_oak": "minecraft:dark_oak_slab[type=bottom]",
}
LOG = "minecraft:spruce_log[axis=y]"
LEAVES = "minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]"
CARPET = "minecraft:blue_carpet"
BUTTON_NORTH_OFF = "minecraft:oak_button[face=wall,facing=north,powered=false]"
BUTTON_QUERY_ON = "minecraft:oak_button[powered=true]"
BUTTON_QUERY_OFF = "minecraft:oak_button[powered=false]"
CHEST_NORTH = "minecraft:chest[facing=north,type=single,waterlogged=false]"
BARREL_UP = "minecraft:barrel[facing=up,open=false]"
LECTERN_NORTH = "minecraft:lectern[facing=north,has_book=false,powered=false]"

# Entrance/room doorway openings: (axis, plane, a0, a1, b0, b1) rectangles of
# cells cleared to air after shell/partition walls are laid.
# Each entry is (x0, z0, x1, z1) inclusive footprint cleared at WALK_Y..WALK_Y+1
# (or custom heights handled in the builders).
DOORWAYS = (
    # lobby -> corridor (z=9 wall)
    (81, 9, 83, 9),
    # corridor -> exhibit hall (x=79 wall)
    (79, -16, 79, -15),
    # corridor -> theater (x=79 wall)
    (79, 3, 79, 4),
    # corridor -> transporter room (x=85 wall)
    (85, -14, 85, -13),
    # corridor -> cafe (x=85 wall)
    (85, 2, 85, 3),
    # lobby -> gift shop (x=85 wall)
    (85, 15, 85, 16),
    # corridor -> observation terrace (north outer wall z=-24)
    (81, -24, 83, -24),
)


def stair(wood: str, facing: str) -> str:
    return (
        f"minecraft:{wood}_stairs[facing={facing},half=bottom,"
        "shape=straight,waterlogged=false]"
    )


def fence_state(n: bool, s: bool, e: bool, w: bool) -> str:
    return (
        "minecraft:oak_fence[east="
        f"{'true' if e else 'false'},north={'true' if n else 'false'},"
        f"south={'true' if s else 'false'},waterlogged=false,"
        f"west={'true' if w else 'false'}]"
    )


class VisitorOverlay:
    """Sparse world overlay restricted to the M5 apron below the ship."""

    def __init__(self) -> None:
        self.blocks: dict[tuple[int, int, int], str] = {}
        self.bes_flat: list = []

    def set(self, x: int, y: int, z: int, state: str) -> None:
        if not (L.DESIGN_MIN <= x <= L.DESIGN_MAX and L.DESIGN_MIN <= z <= L.DESIGN_MAX):
            raise ValueError(f"visitor center block outside design bounds: {(x, y, z)}")
        if y >= 0:
            raise ValueError(f"visitor center must stay below ship keel: {(x, y, z)}")
        if not L.in_apron(x, z):
            raise ValueError(f"visitor center block outside apron: {(x, y, z)}")
        if state == AIR:
            self.blocks.pop((x, y, z), None)
        else:
            self.blocks[(x, y, z)] = state

    def get(self, x: int, y: int, z: int) -> str | None:
        return self.blocks.get((x, y, z))

    def fill(self, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, state: str) -> None:
        xs, xe = sorted((x0, x1))
        ys, ye = sorted((y0, y1))
        zs, ze = sorted((z0, z1))
        for x in range(xs, xe + 1):
            for y in range(ys, ye + 1):
                for z in range(zs, ze + 1):
                    self.set(x, y, z, state)

    def fill_rect(self, x0: int, z0: int, x1: int, z1: int, y: int, state: str) -> None:
        self.fill(x0, y, z0, x1, y, z1, state)

    def add_be(self, kind: str, x: int, y: int, z: int) -> None:
        tag = t.Compound(
            {
                "id": t.String(kind),
                "x": t.Int(x),
                "y": t.Int(y),
                "z": t.Int(z),
                "keepPacked": t.Byte(0),
            }
        )
        self.bes_flat.append(tag)

    def put_chest(self, x: int, y: int, z: int) -> None:
        self.set(x, y, z, CHEST_NORTH)
        self.add_be("minecraft:chest", x, y, z)

    def put_barrel(self, x: int, y: int, z: int) -> None:
        self.set(x, y, z, BARREL_UP)
        self.add_be("minecraft:barrel", x, y, z)

    def put_lectern(self, x: int, y: int, z: int) -> None:
        self.set(x, y, z, LECTERN_NORTH)
        self.add_be("minecraft:lectern", x, y, z)


# ---------------------------------------------------------------------------
# Paths and plaza
# ---------------------------------------------------------------------------
def _dist_to_segment(px: float, pz: float, x0, z0, x1, z1) -> float:
    dx = x1 - x0
    dz = z1 - z0
    l2 = dx * dx + dz * dz
    if l2 == 0:
        return math.hypot(px - x0, pz - z0)
    u = ((px - x0) * dx + (pz - z0) * dz) / l2
    u = max(0.0, min(1.0, u))
    return math.hypot(px - (x0 + u * dx), pz - (z0 + u * dz))


def _in_rect(x: int, z: int, rect) -> bool:
    x0, x1, z0, z1 = rect
    return x0 <= x <= x1 and z0 <= z <= z1


def _lamp(b: VisitorOverlay, x: int, z: int) -> None:
    if not L.in_apron(x, z):
        return
    if _in_rect(x, z, BUILDING) or _in_rect(x, z, PLAZA) or _in_rect(x, z, TERRACE):
        return
    if (x, WALK_Y, z) in b.blocks or (x, WALK_Y + 1, z) in b.blocks:
        return
    b.set(x, WALK_Y, z, LOG)
    b.set(x, WALK_Y + 1, z, GLOW)


def _build_path(b: VisitorOverlay, points) -> None:
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        xa = int(math.floor(min(x0, x1) - PATH_WIDTH - 1))
        xb = int(math.ceil(max(x0, x1) + PATH_WIDTH + 1))
        za = int(math.floor(min(z0, z1) - PATH_WIDTH - 1))
        zb = int(math.ceil(max(z0, z1) + PATH_WIDTH + 1))
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if not L.in_apron(x, z):
                    continue
                if _dist_to_segment(x, z, x0, z0, x1, z1) <= PATH_WIDTH:
                    b.set(x, FLOOR_Y, z, PATH)


def _lamps_along_path(b: VisitorOverlay, points, spacing: float = 26.0) -> None:
    next_lamp = 14.0
    accum = 0.0
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        seg_len = math.hypot(x1 - x0, z1 - z0)
        if seg_len == 0:
            continue
        ux = (x1 - x0) / seg_len
        uz = (z1 - z0) / seg_len
        while next_lamp <= accum + seg_len:
            s = next_lamp - accum
            px = x0 + ux * s
            pz = z0 + uz * s
            for side in (1.0, -1.0):
                lx = int(round(px + (-uz) * 2.7 * side))
                lz = int(round(pz + ux * 2.7 * side))
                if (lx, FLOOR_Y, lz) in b.blocks and b.blocks[(lx, FLOOR_Y, lz)] == PATH:
                    continue
                if _in_rect(lx, lz, BUILDING) or _in_rect(lx, lz, PLAZA) or _in_rect(lx, lz, TERRACE):
                    continue
                _lamp(b, lx, lz)
                break
            next_lamp += spacing
        accum += seg_len


def _build_paths(b: VisitorOverlay) -> None:
    # Paths first so the plaza and building pave over their terminal cells.
    for path in PATHS:
        _build_path(b, path)
    for path in PATHS:
        _lamps_along_path(b, path)


def _build_plaza(b: VisitorOverlay) -> None:
    px0, px1, pz0, pz1 = PLAZA
    b.fill_rect(px0, pz0, px1, pz1, FLOOR_Y, STONE_BRICKS)
    # Light border ring.
    for x in range(px0, px1 + 1):
        b.set(x, FLOOR_Y, pz0, LIGHT_GRAY)
        b.set(x, FLOOR_Y, pz1, LIGHT_GRAY)
    for z in range(pz0, pz1 + 1):
        b.set(px0, FLOOR_Y, z, LIGHT_GRAY)
        b.set(px1, FLOOR_Y, z, LIGHT_GRAY)

    # Central Starblock emblem / compass.
    cx, cz = PLAZA_CENTER
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            r2 = dx * dx + dz * dz
            if r2 > 49:
                continue
            if r2 <= 4:
                state = GOLD
            elif r2 <= 24:
                state = CYAN
            elif r2 <= 40:
                state = WHITE
            else:
                state = LIGHT_GRAY
            b.set(cx + dx, FLOOR_Y, cz + dz, state)
    # Four compass points in cyan/gold around the emblem.
    for dx, dz in ((0, -8), (0, 8), (-8, 0), (8, 0)):
        b.set(cx + dx, FLOOR_Y, cz + dz, GOLD)

    # Entrance threshold from plaza to the portico.
    b.fill_rect(80, 25, 84, 25, FLOOR_Y, STONE_BRICKS)

    # Planters (stone rim with oak leaves).
    for x0, z0 in ((69, 40), (92, 40)):
        x1, z1 = x0 + 2, z0 + 2
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                edge = x in (x0, x1) or z in (z0, z1)
                b.set(x, WALK_Y, z, STONE_BRICKS if edge else LEAVES)
                if not edge:
                    b.set(x, WALK_Y - 1, z, GRASS)

    # Benches facing the plaza centre.
    for x, z, facing in (
        (67, 29, "east"), (68, 29, "east"),
        (96, 29, "west"), (95, 29, "west"),
        (67, 42, "east"), (68, 42, "east"),
        (96, 42, "west"), (95, 42, "west"),
    ):
        b.set(x, WALK_Y, z, stair("oak", facing))

    # Corner lamps.
    for x, z in ((65, 27), (99, 27), (65, 44), (99, 44)):
        b.set(x, WALK_Y, z, LOG)
        b.set(x, WALK_Y + 1, z, GLOW)

    # Two Starfleet-style flag pylons flanking the entrance.
    for base_x, flag_color in ((73, WHITE), (91, CYAN)):
        for y in range(WALK_Y, WALK_Y + 7):
            b.set(base_x, y, 27, IRON)
        b.set(base_x, WALK_Y + 7, 27, GOLD)
        for dx in (1, 2):
            b.set(base_x + dx, WALK_Y + 5, 27, flag_color)
            b.set(base_x + dx, WALK_Y + 6, 27, CYAN if dx == 1 else WHITE)


# ---------------------------------------------------------------------------
# Building shell / partitions
# ---------------------------------------------------------------------------
def _wall_column(b: VisitorOverlay, x: int, z: int) -> None:
    x0, x1, z0, z1 = BUILDING
    corner = x in (x0, x1) and z in (z0, z1)
    # Entrance opening on the south wall (z=z1), 3 high.
    if z == z1 and 80 <= x <= 84:
        b.set(x, -19, z, AIR)
        b.set(x, -18, z, AIR)
        b.set(x, -17, z, AIR)
        b.set(x, -16, z, CYAN)
        b.set(x, -15, z, WHITE)
        return
    # North terrace doorway.
    if z == z0 and 81 <= x <= 83:
        b.set(x, -19, z, AIR)
        b.set(x, -18, z, AIR)
        b.set(x, -17, z, WHITE)
        b.set(x, -16, z, CYAN)
        b.set(x, -15, z, WHITE)
        return
    if corner:
        b.set(x, -19, z, LIGHT_GRAY)
        b.set(x, -18, z, WHITE)
        b.set(x, -17, z, WHITE)
        b.set(x, -16, z, CYAN)
        b.set(x, -15, z, WHITE)
        return
    if z in (z0, z1):
        window = ((x - x0) % 4 == 2) and not (z == z1 and 79 <= x <= 85)
        window = window and not (z == z0 and 80 <= x <= 84)
        sconce = (x - x0) % 4 == 0
    else:
        window = (z - z0) % 4 == 2
        sconce = (z - z0) % 4 == 0
    b.set(x, -19, z, LIGHT_GRAY)
    if window:
        b.set(x, -18, z, GLASS)
        b.set(x, -17, z, GLASS)
    elif sconce:
        # Flush sea-lantern wall sconces keep the tall rooms bright.
        b.set(x, -18, z, WHITE)
        b.set(x, -17, z, SEA)
    else:
        b.set(x, -18, z, WHITE)
        b.set(x, -17, z, WHITE)
    b.set(x, -16, z, CYAN)
    b.set(x, -15, z, WHITE)


def _build_shell(b: VisitorOverlay) -> None:
    x0, x1, z0, z1 = BUILDING
    # Floor slab over the building footprint.
    b.fill_rect(x0, z0, x1, z1, FLOOR_Y, LIGHT_GRAY)
    # Roof.
    b.fill_rect(x0, z0, x1, z1, -14, GRAY)
    for x in range(x0, x1 + 1):
        b.set(x, -14, z0, CYAN)
        b.set(x, -14, z1, CYAN)
    for z in range(z0, z1 + 1):
        b.set(x0, -14, z, CYAN)
        b.set(x1, -14, z, CYAN)
    # Parapet coping.
    for x in range(x0, x1 + 1):
        b.set(x, -13, z0, WHITE)
        b.set(x, -13, z1, WHITE)
    for z in range(z0, z1 + 1):
        b.set(x0, -13, z, WHITE)
        b.set(x1, -13, z, WHITE)

    # Perimeter walls.
    for x in range(x0, x1 + 1):
        _wall_column(b, x, z0)
        _wall_column(b, x, z1)
    for z in range(z0 + 1, z1):
        _wall_column(b, x0, z)
        _wall_column(b, x1, z)

    # Partition walls: base light gray, white body, cyan stripe, with flush
    # sea-lantern sconces every 4 blocks.
    def partition_x(x: int, za: int, zb: int) -> None:
        for z in range(za, zb + 1):
            b.set(x, -19, z, LIGHT_GRAY)
            b.set(x, -18, z, WHITE)
            b.set(x, -17, z, SEA if (z - za) % 4 == 0 else WHITE)
            b.set(x, -16, z, CYAN)
            b.set(x, -15, z, WHITE)

    def partition_z(z: int, xa: int, xb: int) -> None:
        for x in range(xa, xb + 1):
            b.set(x, -19, z, LIGHT_GRAY)
            b.set(x, -18, z, WHITE)
            b.set(x, -17, z, SEA if (x - xa) % 4 == 0 else WHITE)
            b.set(x, -16, z, CYAN)
            b.set(x, -15, z, WHITE)

    partition_z(9, 61, 103)          # lobby / north wing
    partition_x(79, -23, 8)          # west wing / corridor
    partition_x(85, -23, 8)          # corridor / east wing
    partition_x(85, 10, 23)          # lobby / gift shop
    partition_z(-3, 61, 78)          # exhibit / theater
    partition_z(-5, 86, 103)         # transporter / cafe

    # Clear doorway openings (2 blocks high, except entrance already 3 high)
    # and light each interior doorway lintel.
    for x0d, z0d, x1d, z1d in DOORWAYS:
        for x in range(x0d, x1d + 1):
            for z in range(z0d, z1d + 1):
                for y in (WALK_Y, WALK_Y + 1):
                    b.set(x, y, z, AIR)
                b.set(x, WALK_Y + 2, z, SEA)

    # Entrance portico canopy (south side).
    for x in range(77, 88):
        for z in range(25, 29):
            edge = x in (77, 87) or z in (25, 28)
            b.set(x, -15, z, WHITE if edge else CYAN)
    for x in (77, 87):
        for z in (28,):
            for y in range(WALK_Y, -15):
                b.set(x, y, z, IRON)
    for x in (81, 82, 83):
        for z in (26, 27):
            b.set(x, -15, z, GLOW)
    # Cyan threshold line under the portico.
    b.fill_rect(80, 25, 84, 25, FLOOR_Y, STONE_BRICKS)
    b.set(80, FLOOR_Y, 26, CYAN)
    b.set(84, FLOOR_Y, 26, CYAN)

    # Ceiling lights (flush pearl froglight in the roof layer).
    def lights(xa: int, xb: int, za: int, zb: int) -> None:
        for x in range(xa + 2, xb - 1, 4):
            for z in range(za + 2, zb - 1, 4):
                b.set(x, -14, z, GLOW)

    lights(61, 84, 10, 23)    # lobby
    lights(86, 103, 10, 23)   # gift shop
    lights(61, 78, -23, -4)   # exhibit hall
    lights(61, 78, -2, 8)     # theater
    lights(86, 103, -23, -6)  # transporter room
    lights(86, 103, -4, 8)    # cafe
    for z in range(-21, 8, 5):
        b.set(82, -14, z, GLOW)  # corridor spine


# ---------------------------------------------------------------------------
# Room 1: lobby / information
# ---------------------------------------------------------------------------
def _build_lobby(b: VisitorOverlay) -> None:
    # Main lobby floor and guided cyan inlay from the entrance to the corridor,
    # with flush lit guide markers along the centre line.
    b.fill_rect(61, 10, 84, 23, FLOOR_Y, LIGHT_GRAY)
    b.fill_rect(81, 10, 83, 23, FLOOR_Y, CYAN)
    b.fill_rect(80, 24, 84, 24, FLOOR_Y, CYAN)
    for z in (11, 14, 17, 20, 23):
        b.set(82, FLOOR_Y, z, SEA)

    # Information desk with lectern (x 68..77 at z=18).
    for x in range(68, 78):
        b.set(x, -19, 18, GOLD if x in (68, 77) else WHITE)
        if x != 73:
            b.set(x, -18, 18, SLABS_B["dark_oak"])
    b.put_lectern(73, -18, 18)
    # Small cyan inlay around the desk front.
    for x in range(68, 78):
        b.set(x, FLOOR_Y, 19, CYAN)

    # Brochure shelves along the west wall.
    for z in range(12, 16):
        b.set(61, -19, z, BOOKSHELF)
        b.set(61, -18, z, BOOKSHELF if z % 2 == 0 else CYAN)

    # Home Region map mosaic on the north partition wall (z=10).
    for x in range(66, 75):
        for y in range(-19, -14):
            b.set(x, y, 10, BLACK)
    rows = (
        (-18, "ssgccgsss"),
        (-17, "sggbbggcs"),
        (-16, "gsggcggsg"),
        (-15, "ssgccgsss"),
    )
    palette = {"s": SAND, "g": GRASS, "c": CYAN, "b": BLUE}
    for y, row in rows:
        for i, ch in enumerate(row):
            if i == 0 or i == len(row) - 1:
                continue
            b.set(66 + i, y, 10, palette[ch])

    # Waiting benches.
    for x, facing in ((63, "east"), (64, "east")):
        b.set(x, WALK_Y, 21, stair("oak", facing))
    for z in (13, 14):
        b.set(65, WALK_Y, z, stair("dark_oak", "south"))


# ---------------------------------------------------------------------------
# Room 2: Enterprise scale-model exhibit hall
# ---------------------------------------------------------------------------
def _enterprise_model(b: VisitorOverlay) -> None:
    """Build a small stylized Enterprise-A model on the exhibit plinth."""
    cx, cz = 68, -18
    # Saucer top (y=-16) with cyan rim and light-gray underside (y=-17).
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            r2 = dx * dx + dz * dz
            if r2 <= 9:
                b.set(cx + dx, -16, cz + dz, CYAN if r2 == 9 else WHITE)
            if r2 <= 4:
                b.set(cx + dx, -17, cz + dz, LIGHT_GRAY)
    # Gold bridge dome accent at saucer centre.
    b.set(cx, -16, cz, GOLD)
    # Neck from the saucer rear to the secondary hull.
    for x in range(67, 70):
        b.set(x, -17, -15, LIGHT_GRAY)
    b.set(68, -18, -15, WHITE)
    # Secondary hull (z -14..-10) with deflector cyan front face.
    for x in range(67, 70):
        for z in range(-14, -9):
            state = LIGHT_GRAY if x in (67, 69) else WHITE
            b.set(x, -18, z, state)
    b.set(68, -18, -14, CYAN)
    b.set(68, -17, -13, WHITE)
    b.set(68, -17, -12, WHITE)
    b.set(68, -17, -11, LIGHT_GRAY)
    # Pylons and inboard nacelles (x=65 and x=71, z -14..-9).
    for side_x in (65, 71):
        b.set(side_x, -18, -12, GRAY)
        for z in range(-14, -8):
            b.set(side_x, -18, z, LIGHT_GRAY)
            b.set(side_x, -17, z, WHITE)
        b.set(side_x, -17, -14, RED)        # bussard collector
        b.set(side_x, -17, -12, CYAN)       # warp grille accent
        b.set(side_x, -17, -11, CYAN)
        b.set(side_x, -18, -9, GRAY)


def _build_exhibit(b: VisitorOverlay) -> None:
    # Floor base in cool gray with a light-gray runway and cyan ring.
    b.fill_rect(61, -23, 78, -4, FLOOR_Y, GRAY)
    for x in range(62, 78):
        for z in range(-23, -3):
            if (x in (61, 78)) or (z in (-23, -4)):
                b.set(x, FLOOR_Y, z, LIGHT_GRAY)
    for x in range(63, 74):
        for z in range(-22, -8):
            if (x in (63, 73)) or (z in (-22, -9)):
                b.set(x, FLOOR_Y, z, CYAN)

    # Exhibit plinth with a cyan rim and alternating flush sea-lantern
    # edge lights that illuminate the model from below.
    b.fill_rect(64, -21, 72, -9, WALK_Y, LIGHT_GRAY)
    edge_lights = {
        (x, z)
        for z in range(-21, -8, 4)
        for x in (64, 72)
    } | {
        (x, z)
        for x in range(66, 72, 4)
        for z in (-21, -9)
    }
    for x in range(64, 73):
        for z in (-21, -9):
            b.set(x, WALK_Y, z, SEA if (x, z) in edge_lights else CYAN)
    for z in range(-21, -8):
        for x in (64, 72):
            b.set(x, WALK_Y, z, SEA if (x, z) in edge_lights else CYAN)

    _enterprise_model(b)

    # Wall display panels along the west wall (x=61).
    for z in range(-22, -5):
        if z in (-22, -5):
            b.set(61, -18, z, BLACK)
            b.set(61, -17, z, BLACK)
            continue
        b.set(61, -18, z, SEA if z % 4 == 0 else CYAN)
        b.set(61, -17, z, BLACK if z % 4 != 0 else SEA)

    # Benches along the south side facing the model.
    for x in (66, 67, 70, 71):
        b.set(x, WALK_Y, -6, stair("dark_oak", "north"))


# ---------------------------------------------------------------------------
# Room 3: briefing theater
# ---------------------------------------------------------------------------
def _build_theater(b: VisitorOverlay) -> None:
    b.fill_rect(61, -2, 78, 8, FLOOR_Y, GRAY)
    # Blue aisle carpet along the entry side, with flush lit aisle markers.
    b.fill_rect(76, -2, 78, 8, WALK_Y, CARPET)
    for z in (-1, 3, 7):
        b.set(77, FLOOR_Y, z, SEA)
        b.set(77, WALK_Y, z, AIR)
    # Centre-aisle step lights between the seat rows.
    for z in (1, 3, 5, 7):
        b.set(68, FLOOR_Y, z, SEA)

    # Screen on the north wall (z=-2), 10 wide x 3 high, starfield / ship motif.
    for x in range(64, 74):
        for y in (-18, -17, -16):
            b.set(x, y, -2, BLACK)
    for x, y, state in (
        (66, -18, CYAN), (69, -17, SEA), (72, -18, WHITE),
        (67, -17, WHITE), (71, -17, WHITE), (68, -16, CYAN),
        (70, -16, CYAN), (73, -16, SEA), (65, -17, SEA),
    ):
        b.set(x, y, -2, state)
    b.set(68, -17, -2, WHITE)
    b.set(69, -18, -2, LIGHT_GRAY)
    b.set(70, -17, -2, WHITE)

    # Four rows of seats facing the screen.
    for row_z in (0, 2, 4, 6):
        for seat_x in range(62, 75, 2):
            b.set(seat_x, WALK_Y, row_z, stair("dark_oak", "north"))

    # Side wall light sconces.
    for z in (1, 5):
        b.set(61, -17, z, SEA)
        b.set(78, -17, z, SEA)


# ---------------------------------------------------------------------------
# Room 4: visitor-center transporter room
# ---------------------------------------------------------------------------
def _build_transporter(b: VisitorOverlay) -> None:
    b.fill_rect(86, -23, 103, -6, FLOOR_Y, GRAY)
    cx, cz = TRANSPORTER_CENTER
    # Circular platform: yellow rim, cyan deck, glowing centre/pads.
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            r2 = dx * dx + dz * dz
            if r2 > 42:
                continue
            if r2 <= 2:
                state = SEA
            elif r2 >= 28:
                state = YELLOW
            else:
                state = CYAN
            b.set(cx + dx, FLOOR_Y, cz + dz, state)
    for px, pz in TRANSPORTER_PADS:
        b.set(px, FLOOR_Y, pz, SEA)
    for ex, ez in TRANSPORTER_EMITTERS:
        b.set(ex, WALK_Y, ez, GRAY)
        b.set(ex, WALK_Y + 1, ez, SEA)

    # Operator console along the south partition (z=-6; wall z=-5).
    for x in range(90, 99):
        b.set(x, WALK_Y, -6, GRAY)
    displays = {
        90: BLACK, 91: LIGHT_BLUE, 92: BLACK, 93: SEA,
        95: SEA, 96: BLACK, 97: LIGHT_BLUE, 98: BLACK,
    }
    for x, state in displays.items():
        b.set(x, -18, -6, state)
    bx, by, bz = TRANSPORTER_BUTTON
    b.set(bx, by, bz, BUTTON_NORTH_OFF)

    # Glowing wall strips on the east wall.
    for z in (-20, -18, -10, -8):
        b.set(103, -17, z, SEA)


# ---------------------------------------------------------------------------
# Room 5: galley cafe
# ---------------------------------------------------------------------------
def _build_cafe(b: VisitorOverlay) -> None:
    b.fill_rect(86, -4, 103, 8, FLOOR_Y, PLANKS["oak"])
    # Counter at x=100 with dark oak top, leaving a staff aisle to the east.
    for z in range(-2, 6):
        b.set(100, WALK_Y, z, PLANKS["dark_oak"])
        b.set(100, -18, z, SLABS_B["dark_oak"])
    b.put_barrel(103, WALK_Y, -2)
    b.put_barrel(103, WALK_Y, 0)

    # Menu board on the east wall above the staff aisle.
    for z in range(-1, 3):
        for y in (-17, -16):
            b.set(103, y, z, BLACK)
    for z, y, state in (
        (-1, -17, CYAN), (0, -17, SEA), (1, -17, WHITE), (2, -17, CYAN),
        (0, -16, CYAN), (2, -16, SEA),
    ):
        b.set(103, y, z, state)

    # Tables and chairs.
    tables = ((91, 0), (95, 5), (91, 5), (96, -2))
    for tx, tz in tables:
        b.set(tx, WALK_Y, tz, PLANKS["spruce"])
        b.set(tx, -18, tz, SLABS_B["spruce"])
        b.set(tx - 1, WALK_Y, tz, stair("oak", "east"))
        b.set(tx + 1, WALK_Y, tz, stair("oak", "west"))
        b.set(tx, WALK_Y, tz - 1, stair("oak", "south"))
        b.set(tx, WALK_Y, tz + 1, stair("oak", "north"))

    # Wall bench and small planter near the entrance.
    b.set(86, WALK_Y, 7, stair("spruce", "east"))
    b.set(87, WALK_Y, 7, stair("spruce", "east"))
    b.set(102, WALK_Y, 8, LEAVES)


# ---------------------------------------------------------------------------
# Room 6: gift shop
# ---------------------------------------------------------------------------
def _build_gift_shop(b: VisitorOverlay) -> None:
    b.fill_rect(86, 10, 103, 23, FLOOR_Y, PLANKS["oak"])
    # Shelving along the north wall (z=10) and east wall (x=103).
    for x in range(88, 102):
        b.set(x, WALK_Y, 10, BOOKSHELF if x % 2 == 0 else CYAN)
        b.set(x, -18, 10, BOOKSHELF if x % 3 else GOLD)
    for z in range(12, 23):
        b.set(103, WALK_Y, z, BOOKSHELF if z % 2 == 0 else WHITE)
        b.set(103, -18, z, BOOKSHELF if z % 3 == 0 else CYAN)

    # Checkout counter.
    for x in range(88, 92):
        b.set(x, WALK_Y, 20, PLANKS["dark_oak"])
        b.set(x, -18, 20, SLABS_B["dark_oak"])
    b.set(90, -18, 20, GOLD)

    # Stock chests against the south wall.
    b.put_chest(88, WALK_Y, 23)
    b.put_chest(89, WALK_Y, 23)


# ---------------------------------------------------------------------------
# Observation terrace and landscaping
# ---------------------------------------------------------------------------
def _build_terrace(b: VisitorOverlay) -> None:
    tx0, tx1, tz0, tz1 = TERRACE  # 76, 88, -30, -25
    b.fill_rect(tx0, tz0, tx1, tz1, FLOOR_Y, STONE_BRICKS)
    # Edge trim.
    for x in range(tx0, tx1 + 1):
        b.set(x, FLOOR_Y, tz0, LIGHT_GRAY)
    for z in range(tz0, tz1 + 1):
        b.set(tx0, FLOOR_Y, z, LIGHT_GRAY)
        b.set(tx1, FLOOR_Y, z, LIGHT_GRAY)

    # Railings on west, east and north edges (entry is from the south).
    # Corner posts carry both the north-edge and side-edge arms.
    for x in range(tx0, tx1 + 1):
        e = x < tx1
        w = x > tx0
        s = x in (tx0, tx1)
        b.set(x, WALK_Y, tz0, fence_state(False, s, e, w))
    for side_x in (tx0, tx1):
        for z in range(tz0 + 1, tz1 + 1):
            b.set(side_x, WALK_Y, z, fence_state(True, z < tz1, False, False))

    # Benches facing north toward the open apron.
    for x in (78, 79, 83, 84):
        b.set(x, WALK_Y, -28, stair("oak", "north"))
    for x, z in ((77, -27), (87, -27)):
        b.set(x, WALK_Y, z, LOG)
        b.set(x, WALK_Y + 1, z, GLOW)


_FLOOR_LIGHT_BASE_STATES = frozenset(
    {
        LIGHT_GRAY,
        GRAY,
        BLACK,
        STONE_BRICKS,
        PLANKS["oak"],
        PLANKS["spruce"],
        PLANKS["dark_oak"],
    }
)


def _add_floor_lights(b: VisitorOverlay) -> None:
    """Embed a regular grid of flush sea-lantern floor lights in open floor.

    The visitor center rooms are 5 blocks tall; ceiling lights alone only
    reach light level ~10 at the floor.  Flush floor inlays bring the floor
    and work surfaces up to a bright interior level without adding furniture
    or obstructing movement.
    """
    x0, x1, z0, z1 = BUILDING
    for x in range(x0 + 2, x1 - 1, 4):
        for z in range(z0 + 2, z1 - 1, 4):
            pos = (x, FLOOR_Y, z)
            if b.blocks.get(pos) not in _FLOOR_LIGHT_BASE_STATES:
                continue
            if any(
                (x, y, z) in b.blocks
                for y in (WALK_Y, WALK_Y + 1, WALK_Y + 2)
            ):
                continue
            b.set(x, FLOOR_Y, z, SEA)


def _build_landscaping(b: VisitorOverlay) -> None:
    # Small trees/shrubs outside the plaza corners but inside the apron.
    for x, z in ((62, 29), (62, 42), (102, 29), (102, 42)):
        if (x, FLOOR_Y, z) in b.blocks:
            continue
        b.set(x, FLOOR_Y, z, GRASS)
        b.set(x, WALK_Y, z, LOG)
        b.set(x, WALK_Y + 1, z, LEAVES)
        b.set(x, WALK_Y + 2, z, LEAVES)


def build_overlay() -> VisitorOverlay:
    b = VisitorOverlay()
    _build_paths(b)
    _build_plaza(b)
    _build_shell(b)
    _build_lobby(b)
    _build_exhibit(b)
    _build_theater(b)
    _build_transporter(b)
    _build_cafe(b)
    _build_gift_shop(b)
    _build_terrace(b)
    _build_landscaping(b)
    _add_floor_lights(b)
    # Every block must remain below the ship and inside the apron.
    for (x, y, z), state in b.blocks.items():
        if y >= 0 or not L.in_apron(x, z) or state == AIR:
            raise AssertionError(f"invalid visitor center block {(x, y, z)} {state}")
    return b


def apply_visitor_center(world_dir: str) -> dict:
    """Patch the visitor-center blocks into the M5 chunks of ``world_dir``."""
    world_path = Path(world_dir)
    region_dir = world_path / "dimensions" / "minecraft" / "overworld" / "region"
    overlay = build_overlay()

    by_chunk: dict[tuple[int, int], dict[tuple[int, int, int], str]] = {}
    for (x, y, z), state in overlay.blocks.items():
        cx, cz = x >> 4, z >> 4
        by_chunk.setdefault((cx, cz), {})[(x & 15, y, z & 15)] = state
    bes_by_chunk: dict[tuple[int, int], list] = {}
    for be in overlay.bes_flat:
        x, z = int(be["x"]), int(be["z"])
        bes_by_chunk.setdefault((x >> 4, z >> 4), []).append(be)

    by_region: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for cx, cz in sorted(by_chunk):
        by_region.setdefault((cx >> 5, cz >> 5), []).append((cx, cz))

    chunks_patched = 0
    for (rx, rz), chunk_keys in sorted(by_region.items()):
        region_path = region_dir / f"r.{rx}.{rz}.mca"
        region_chunks = read_region_file(str(region_path))
        for cx, cz in chunk_keys:
            key = (cx & 31, cz & 31)
            if key not in region_chunks:
                raise FileNotFoundError(
                    f"missing M5 chunk ({cx}, {cz}) in {region_path}"
                )
            region_chunks[key] = update_chunk_blocks(
                region_chunks[key],
                by_chunk[(cx, cz)],
                block_entities=bes_by_chunk.get((cx, cz)),
            )
            chunks_patched += 1
        write_region_file(str(region_path), region_chunks)

    return {
        "visitor_center_blocks": len(overlay.blocks),
        "visitor_center_chunks": chunks_patched,
        "visitor_center_block_entities": len(overlay.bes_flat),
    }


__all__ = [
    "APPROACH",
    "BUILDING",
    "CENTER_X",
    "CENTER_Z",
    "DOORWAYS",
    "EASTFOLD_PATH",
    "FLOOR_Y",
    "LABELS",
    "PATHS",
    "PLAZA",
    "PLAZA_CENTER",
    "SHIP_TRANSPORTER_CENTER",
    "SHIP_TRANSPORTER_DEST",
    "TERRACE",
    "TRANSPORTER_BUTTON",
    "TRANSPORTER_BUTTON_FACING",
    "TRANSPORTER_CENTER",
    "TRANSPORTER_EMITTERS",
    "TRANSPORTER_PADS",
    "VILLAGE_PATH",
    "WALK_Y",
    "WESTMERE_PATH",
    "VisitorOverlay",
    "apply_visitor_center",
    "build_overlay",
]
