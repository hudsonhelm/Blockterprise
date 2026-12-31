"""M4/M4.1 signature rooms, temporary stairs, floor numbers and details.

Builds on the M3 interior world and adds the bridge, circular six-pad
transporter room, sickbay, crew quarters, cargo bay, ready room, conference
room, enlarged hull-shaped main engineering, and a shuttlebay extended aft to
the exterior hatch.  M4.1 also adds partial-block furniture, flush ceiling
lighting, temporary stairs between every adjacent deck pair, 3x3 floor-number
glyphs at all 19 turbolift stops, hollow lit nacelle interiors (teleport-only),
and a grass/dirt/stone ground layer under the ship.

All states are vanilla Java 26.4.1 block states; no block entities are used.
"""

from __future__ import annotations

from dataclasses import dataclass

from .exterior import (
    AIR,
    BLACK,
    BLUE,
    GRAY,
    LIGHT_BLUE,
    LIGHT_GRAY,
    LIT,
    QUARTZ,
    SEA,
    WHITE,
)
from .anvil import MIN_Y
from .interior import (
    CORRIDOR_FLOOR,
    DECK_FLOOR,
    CORRIDOR_Z,
    DECK_LEVELS,
    SHAFTS,
    STOP_LIGHT,
    STOP_MARKER,
    build_interior_context,
    build_shafts,
    deck_short_label,
)
from .ship import DEFAULT, SilhouetteParams, X_MAX, X_MIN, Z_MAX, Z_MIN
from .world import World

# ---------------------------------------------------------------------------
# Palette additions (vanilla Java 26.4.1, no block entities)
# ---------------------------------------------------------------------------
RED_CONCRETE = "minecraft:red_concrete"
BLUE_CONCRETE = "minecraft:blue_concrete"
LIGHT_BLUE_CONCRETE = "minecraft:light_blue_concrete"
CYAN_CONCRETE = "minecraft:cyan_concrete"
IRON_BLOCK = "minecraft:iron_block"
GOLD_BLOCK = "minecraft:gold_block"
BOOKSHELF = "minecraft:bookshelf"

GRASS = "minecraft:grass_block[snowy=false]"
DIRT = "minecraft:dirt"
STONE = "minecraft:stone"

Y = STOP_MARKER


def stair(material: str, facing: str = "east") -> str:
    return (
        f"minecraft:{material}_stairs[facing={facing},half=bottom,"
        "shape=straight,waterlogged=false]"
    )


def slab(material: str, kind: str = "bottom") -> str:
    return f"minecraft:{material}_slab[type={kind}]"


def trapdoor(material: str = "dark_oak", facing: str = "north", *, open_: bool = False) -> str:
    return (
        f"minecraft:{material}_trapdoor[facing={facing},half=bottom,"
        f"open={'true' if open_ else 'false'},powered=false,waterlogged=false]"
    )


Q_STAIR = {d: stair("quartz", d) for d in ("east", "west", "north", "south")}
Q_SLAB_B = slab("smooth_quartz", "bottom")
Q_SLAB_T = slab("smooth_quartz", "top")
S_SLAB_B = slab("smooth_stone", "bottom")
S_SLAB_T = slab("smooth_stone", "top")
D_SLAB_B = slab("dark_oak", "bottom")
D_SLAB_T = slab("dark_oak", "top")
TRAP_N = trapdoor("dark_oak", "north")
TRAP_S = trapdoor("dark_oak", "south")
TRAP_E = trapdoor("dark_oak", "east")
TRAP_W = trapdoor("dark_oak", "west")
TRAP_OPEN = trapdoor("dark_oak", "north", open_=True)
BLUE_CARPET = "minecraft:blue_carpet"
BUTTON_FLOOR = "minecraft:oak_button[face=floor,facing=north,powered=false]"
BUTTON_WALL = "minecraft:oak_button[face=wall,facing=north,powered=false]"

PARTIAL_STATES = frozenset(
    {
        *Q_STAIR.values(),
        Q_SLAB_B,
        Q_SLAB_T,
        S_SLAB_B,
        S_SLAB_T,
        D_SLAB_B,
        D_SLAB_T,
        TRAP_N,
        TRAP_S,
        TRAP_E,
        TRAP_W,
        TRAP_OPEN,
        BLUE_CARPET,
        BUTTON_FLOOR,
        BUTTON_WALL,
    }
)

ROOMS_PALETTE = frozenset(
    {
        RED_CONCRETE,
        BLUE_CONCRETE,
        LIGHT_BLUE_CONCRETE,
        CYAN_CONCRETE,
        IRON_BLOCK,
        GOLD_BLOCK,
        BOOKSHELF,
        GRASS,
        DIRT,
        STONE,
        *PARTIAL_STATES,
    }
)

WALL_STATES = frozenset({WHITE, LIGHT_GRAY, GRAY})


@dataclass(frozen=True)
class DoorSpec:
    floor: int
    axis: str
    wall: int
    span: tuple[int, int]


@dataclass(frozen=True)
class RoomSpec:
    name: str
    floors: tuple[int, ...]
    outer: tuple[int, int, int, int]
    interior: tuple[int, int, int, int] | None
    doors: tuple[DoorSpec, ...]


ROOMS: tuple[RoomSpec, ...] = (
    RoomSpec("bridge", (62,), (74, -8, 90, 8), None, ()),
    RoomSpec(
        "transporter",
        (50,),
        (43, 1, 57, 14),
        (44, 2, 56, 13),
        (DoorSpec(50, "z", 1, (49, 50)),),
    ),
    RoomSpec(
        "sickbay",
        (50,),
        (43, -14, 57, -2),
        (44, -13, 56, -3),
        (DoorSpec(50, "z", -2, (49, 50)),),
    ),
    RoomSpec(
        "crew_quarters",
        (50,),
        (59, 1, 73, 11),
        (60, 2, 72, 10),
        (DoorSpec(50, "z", 1, (65, 66)),),
    ),
    RoomSpec(
        "cargo_bay",
        (10,),
        (19, 1, 30, 11),
        (20, 2, 29, 10),
        (DoorSpec(10, "z", 1, (24, 25)),),
    ),
    RoomSpec(
        "ready_room",
        (58,),
        (62, -11, 74, -2),
        (63, -10, 73, -3),
        (DoorSpec(58, "z", -2, (67, 68)),),
    ),
    RoomSpec(
        "conference_room",
        (58,),
        (63, 1, 77, 13),
        (64, 2, 76, 12),
        (DoorSpec(58, "z", 1, (69, 70)),),
    ),
    RoomSpec(
        "main_engineering",
        (18, 22),
        (18, 1, 35, 13),
        None,
        (DoorSpec(18, "z", 1, (21, 22)), DoorSpec(22, "z", 1, (21, 22))),
    ),
    RoomSpec(
        "shuttlebay",
        (14, 18),
        (-53, -8, -37, 8),
        (-52, -7, -38, 7),
        (DoorSpec(14, "x", -37, (2, 3)),),
    ),
)

BRANCH_CORRIDOR_FLOOR = 14
BRANCH_CORRIDOR_X = (-37, 20)
BRANCH_CORRIDOR_Z = (2, 3)
BRANCH_CORRIDOR_CONNECTOR = ((19, 1), (20, 1))

ENGINEERING_X_MAX = 35
ENGINEERING_Z_MAX = 13


# ---------------------------------------------------------------------------
# Shared building helpers
# ---------------------------------------------------------------------------
def _floor(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    x: int,
    z: int,
    state: str,
) -> None:
    key = (x, f, z)
    if key in protected or (x, z) not in footprints[f] or key not in world.blocks:
        return
    world.set_block(x, f, z, state)


def paint_floor(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    state: str,
) -> None:
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            _floor(world, protected, footprints, f, x, z, state)


def place(
    world: World,
    protected: set[tuple[int, int, int]],
    x: int,
    y: int,
    z: int,
    state: str,
) -> None:
    if (x, y, z) not in protected:
        world.set_block(x, y, z, state)


def build_wall_shell(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    outer: tuple[int, int, int, int],
    *,
    dado: str = GRAY,
    wall: str = WHITE,
    trim: str = LIGHT_GRAY,
) -> None:
    x0, z0, x1, z1 = outer
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
                continue
            if (x, z) not in footprints[f]:
                continue
            for dy, state in ((1, dado), (2, wall), (3, trim)):
                key = (x, f + dy, z)
                if key in protected:
                    continue
                world.set_block(x, f + dy, z, state)


def cut_door_z(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    z_wall: int,
    xs: tuple[int, ...],
    *,
    jamb: str = Y,
    lintel: str = SEA,
    threshold: str = Y,
) -> None:
    for x in xs:
        for dy in (1, 2):
            key = (x, f + dy, z_wall)
            if (x, z_wall) in footprints[f] and key not in protected:
                world.set_block(x, f + dy, z_wall, AIR)
        lk = (x, f + 3, z_wall)
        if (x, z_wall) in footprints[f] and lk not in protected:
            world.set_block(*lk, lintel)
        _floor(world, protected, footprints, f, x, z_wall, threshold)
    for x in (min(xs) - 1, max(xs) + 1):
        for dy in (1, 2):
            key = (x, f + dy, z_wall)
            if (
                (x, z_wall) in footprints[f]
                and key not in protected
                and world.get_block(*key) != STOP_MARKER
            ):
                world.set_block(*key, jamb)


def cut_door_x(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    x_wall: int,
    zs: tuple[int, ...],
    *,
    jamb: str = Y,
    lintel: str = SEA,
    threshold: str = Y,
) -> None:
    for z in zs:
        for dy in (1, 2):
            key = (x_wall, f + dy, z)
            if (x_wall, z) in footprints[f] and key not in protected:
                world.set_block(x_wall, f + dy, z, AIR)
        lk = (x_wall, f + 3, z)
        if (x_wall, z) in footprints[f] and lk not in protected:
            world.set_block(*lk, lintel)
        _floor(world, protected, footprints, f, x_wall, z, threshold)
    for z in (min(zs) - 1, max(zs) + 1):
        for dy in (1, 2):
            key = (x_wall, f + dy, z)
            if (
                (x_wall, z) in footprints[f]
                and key not in protected
                and world.get_block(*key) != STOP_MARKER
            ):
                world.set_block(*key, jamb)


def drop_lights(
    world: World,
    protected: set[tuple[int, int, int]],
    f: int,
    cells: tuple[tuple[int, int], ...],
    state: str = SEA,
) -> None:
    """Place lights flush in the ceiling slab (y=f+4), falling back to y=f+3."""
    for x, z in cells:
        key = (x, f + 4, z)
        if key not in protected and world.get_block(*key) not in (AIR, ""):
            world.set_block(*key, state)
            continue
        key3 = (x, f + 3, z)
        if key3 not in protected and world.get_block(*key3) == AIR:
            world.set_block(*key3, state)


def light_grid(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f: int,
    ix0: int,
    iz0: int,
    ix1: int,
    iz1: int,
    state: str = SEA,
    step: int = 4,
) -> None:
    cells: list[tuple[int, int]] = []
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            if (x - ix0) % step == 1 and (z - iz0) % step == 1:
                if (x, z) in footprints[f]:
                    cells.append((x, z))
    drop_lights(world, protected, f, tuple(cells), state)


# ---------------------------------------------------------------------------
# Bridge (deck 62, inside the bridge dome)
# ---------------------------------------------------------------------------
BRIDGE_CENTER = (82, 0)
# Stepped open dome above the bridge centre (carved only into non-protected M2
# fill).  y=69 keeps its 3x3 non-protected ceiling patch with a flush lantern.
BRIDGE_DOME_OPEN_R2 = {66: 20, 67: 16, 68: 9}
BRIDGE_DOME_TOP_LIGHT = (82, 69, 0)
BRIDGE_SHAFT_TOP = frozenset(
    (x, z) for x in range(80, 84) for z in range(-2, 2)
)
BRIDGE_CEILING_LIGHTS = (
    (76, 66, 0),
    (88, 66, 0),
    (82, 66, 6),
    (82, 66, -6),
    (78, 66, -1),
    (75, 66, 0),
    (89, 66, 0),
    (75, 66, 1),
    (89, 66, 1),
    (75, 66, -1),
    (89, 66, -1),
    (75, 66, 2),
    (89, 66, 2),
    (75, 66, -2),
    (89, 66, -2),
    (76, 66, 3),
    (88, 66, 3),
    (76, 66, -3),
    (88, 66, -3),
    (77, 66, 3),
    (87, 66, 3),
    (77, 66, -3),
    (87, 66, -3),
    (78, 66, 4),
    (86, 66, 4),
    (78, 66, -4),
    (86, 66, -4),
    (77, 66, 4),
    (87, 66, 4),
    (77, 66, -4),
    (87, 66, -4),
    (78, 66, 5),
    (86, 66, 5),
    (78, 66, -5),
    (86, 66, -5),
    (79, 66, 6),
    (85, 66, 6),
    (79, 66, -6),
    (85, 66, -6),
    (80, 66, 7),
    (84, 66, 7),
    (80, 66, -7),
    (84, 66, -7),
)
BRIDGE_CORE_LIGHTS = (
    (80, 66, -2),
    (83, 66, -2),
    (80, 66, 1),
    (83, 66, 1),
)
BRIDGE_ALCOVE_PILLAR_Z = (-2, 1)
def bridge_perimeter_stations(
    footprint: frozenset[tuple[int, int]],
) -> tuple[tuple[int, int], ...]:
    """Curved port/starboard perimeter cells (boundary ring, ends excluded)."""
    out: list[tuple[int, int]] = []
    for x in range(75, 90):
        for z in range(-8, 9):
            if (x, z) not in footprint:
                continue
            # The deck-62 stairwell wall occupies the port-aft run z = -4.
            if z == -4 and 74 <= x <= 79:
                continue
            # Keep the deck-62 floor-number glyph (x 75..81, z 2..4) clear.
            if 75 <= x <= 81 and 2 <= z <= 4:
                continue
            if any(
                (x + dx, z + dz) not in footprint
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ):
                out.append((x, z))
    return tuple(sorted(out))


def build_bridge(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 62
    cells = footprints[f]

    def put(x: int, y: int, z: int, state: str) -> None:
        if (x, z) in cells and (x, y, z) not in protected:
            world.set_block(x, y, z, state)

    # 1. Open the centre ceiling into the existing dome space, carving only
    #    non-protected M2 fill in a narrowing stepped profile.  Protected dome
    #    skin, the y=69 top ceiling patch and the turbolift core cap stay.
    cx, cz = BRIDGE_CENTER
    for y, r2max in BRIDGE_DOME_OPEN_R2.items():
        for x in range(74, 91):
            for z in range(-8, 9):
                if (x, z) not in cells:
                    continue
                dx, dz = x - cx, z - cz
                if dx * dx + dz * dz > r2max:
                    continue
                key = (x, y, z)
                if key in protected:
                    continue
                if y == 66 and (x, z) in BRIDGE_SHAFT_TOP:
                    continue
                if key in world.blocks and world.get_block(*key) != AIR:
                    world.set_block(x, y, z, AIR)
    # Flush lantern set into the surviving 3x3 ceiling patch at the dome apex.
    put(*BRIDGE_DOME_TOP_LIGHT, LIT)

    # 2. Floor: gray bridge deck, red command zone/dais around the chair.
    for x in range(74, 91):
        for z in range(-8, 9):
            if (x, z) in cells and world.get_block(x, f, z) == DECK_FLOOR:
                _floor(world, protected, footprints, f, x, z, GRAY)
    for x in range(84, 87):
        for z in range(-2, 3):
            if world.get_block(x, f, z) == GRAY:
                _floor(world, protected, footprints, f, x, z, RED_CONCRETE)

    # 3. Big viewscreen on the bow bulkhead (X = 90): 7-wide frame with a
    #    5x2 screen field above a black sill.
    for z in range(-3, 4):
        put(90, 63, z, BLACK)
        put(90, 64, z, BLACK if abs(z) == 3 else (SEA if z == 0 else LIGHT_BLUE))
        put(90, 65, z, BLACK if abs(z) == 3 else (SEA if z == 0 else LIGHT_BLUE))

    # 4. Forward helm (port, z -2..-1) and navigation (starboard, z 1..2)
    #    consoles at X = 88, split by a centre aisle at z = 0.
    for z in (-2, -1, 1, 2):
        put(88, 63, z, GRAY)
    put(88, 64, -2, TRAP_S)
    put(88, 64, -1, SEA)
    put(88, 64, 1, SEA)
    put(88, 64, 2, TRAP_N)

    # 5. Captain's chair/dais at X = 85, Z = 0: gold pedestal, quartz stair
    #    seat facing the viewscreen, trapdoor armrests/backrest.
    put(85, 62, 0, GOLD_BLOCK)
    put(85, 63, 0, Q_STAIR["west"])
    put(85, 63, -1, TRAP_W)
    put(85, 63, 1, TRAP_E)
    put(85, 64, -1, TRAP_OPEN)
    put(85, 64, 1, TRAP_OPEN)

    # 6. Curved perimeter stations following the oval boundary ring (port and
    #    starboard); gray bodies with alternating flush displays and partial
    #    trapdoor decks facing inward.  Bow/stern flat ends stay open.
    for x, z in bridge_perimeter_stations(cells):
        put(x, 63, z, GRAY)
        if x % 4 == 2:
            put(x, 64, z, SEA)
        else:
            put(x, 64, z, TRAP_N if z > 0 else TRAP_S)

    # 7. Flush ceiling lights in the intact y=66 ceiling ring (none directly
    #    above the captain's chair), the four core-collor lights on the
    #    turbolift cap ring, plus the dome apex lantern above.
    for x, y, z in BRIDGE_CEILING_LIGHTS:
        put(x, y, z, LIT)
    for x, y, z in BRIDGE_CORE_LIGHTS:
        put(x, y, z, LIT)
    # Keep the old y=65 light cell above the captain's chair clear.
    if (85, 65, 0) not in protected:
        world.set_block(85, 65, 0, AIR)


def build_bridge_alcove(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    """Frame the bridge turbolift door on the shaft's west side.

    Runs after the stairwell and shaft builders so the two portal pillars stay
    in place; the shaft builder owns the door air, yellow jambs, lit lintel,
    threshold and cap.  The header is a partial top slab in the top clear
    layer so the deck-62 corridor head-height check stays clear.
    """
    f = 62
    cells = footprints[f]
    for z in BRIDGE_ALCOVE_PILLAR_Z:
        for y, state in ((f + 1, WHITE), (f + 2, LIGHT_GRAY), (f + 3, WHITE)):
            if (79, z) in cells:
                place(world, protected, 79, y, z, state)
    for z in (-1, 0):
        place(world, protected, 79, f + 3, z, Q_SLAB_T)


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
    # Compact bridge mark ("BR") replacing the old raw floor number 62.
    "B": ("111", "110", "111"),
    "R": ("111", "110", "101"),
}


# ---------------------------------------------------------------------------
# Aft branch corridor on deck 14 (connects trunk corridor to the shuttlebay)
# ---------------------------------------------------------------------------
def build_aft_corridor(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = BRANCH_CORRIDOR_FLOOR
    x0, x1 = BRANCH_CORRIDOR_X
    for x in range(x0, x1 + 1):
        for z in BRANCH_CORRIDOR_Z:
            _floor(world, protected, footprints, f, x, z, CORRIDOR_FLOOR)
    for x, z in BRANCH_CORRIDOR_CONNECTOR:
        _floor(world, protected, footprints, f, x, z, CORRIDOR_FLOOR)
        # Open the old corridor side wall into the branch connector.
        for dy in (1, 2, 3):
            key = (x, f + dy, 1)
            if key not in protected:
                world.set_block(*key, AIR)

    # Wall both sides of the branch corridor (z=1 and z=4), except the connector.
    for x in range(x0 + 1, x1 + 1):
        for z in (1, 4):
            if z == 1 and x in (19, 20):
                continue
            if (x, z) not in footprints[f]:
                continue
            for dy, state in ((1, GRAY), (2, WHITE), (3, LIGHT_GRAY)):
                key = (x, f + dy, z)
                if key in protected:
                    continue
                world.set_block(*key, state)
    # Small connector side walls at x=18 and x=21, z=1.  Keep the trunk
    # shaft's yellow jamb marker at x=18.
    for x in (18, 21):
        if (x, 1) in footprints[f]:
            for dy, state in ((1, GRAY), (2, WHITE), (3, LIGHT_GRAY)):
                key = (x, f + dy, 1)
                if key in protected or world.get_block(*key) == STOP_MARKER:
                    continue
                world.set_block(*key, state)

    # Bright ceiling lights every two blocks, alternating rows (the original
    # every-four phase is retained for the verified sample positions).
    for index, x in enumerate(range(-35, 18, 2)):
        if index % 2 == 0:
            z = BRANCH_CORRIDOR_Z[0] if (index // 2) % 2 == 0 else BRANCH_CORRIDOR_Z[1]
        else:
            z = BRANCH_CORRIDOR_Z[1] if (index // 2) % 2 == 0 else BRANCH_CORRIDOR_Z[0]
        key = (x, f + 4, z)
        if key in protected or (x, z) not in footprints[f]:
            continue
        if world.get_block(*key) == AIR:
            continue
        world.set_block(*key, LIT)


# ---------------------------------------------------------------------------
# Transporter room (deck 50, starboard) — circular six-pad layout
# ---------------------------------------------------------------------------
TRANSPORTER_CENTER = (50, 7)
TRANSPORTER_PADS = ((50, 4), (53, 6), (53, 9), (50, 11), (47, 9), (47, 6))
TRANSPORTER_EMITTERS = ((54, 8), (52, 11), (48, 11), (46, 8), (48, 4), (52, 4))


def build_transporter(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 50
    outer = (43, 1, 57, 14)
    paint_floor(world, protected, footprints, f, 44, 2, 56, 13, GRAY)
    build_wall_shell(world, protected, footprints, f, outer, dado=GRAY, wall=WHITE, trim=LIGHT_GRAY)
    cut_door_z(world, protected, footprints, f, 1, (49, 50))

    cx, cz = TRANSPORTER_CENTER
    # Circular platform: yellow outer ring, cyan inner disk, bright centre.
    for x in range(44, 57):
        for z in range(2, 14):
            r2 = (x - cx) ** 2 + (z - cz) ** 2
            if r2 > 22:
                continue
            if r2 <= 2:
                state = SEA
            elif r2 >= 13:
                state = Y
            else:
                state = CYAN_CONCRETE
            _floor(world, protected, footprints, f, x, z, state)
    # Six distinct pads arranged in a circle.
    for x, z in TRANSPORTER_PADS:
        _floor(world, protected, footprints, f, x, z, CYAN_CONCRETE)
        place(world, protected, x, f, z, CYAN_CONCRETE)

    # Six emitter posts around the pad ring.
    for x, z in TRANSPORTER_EMITTERS:
        place(world, protected, x, f + 1, z, GRAY)
        place(world, protected, x, f + 2, z, SEA)

    # Operator console along the far wall (Z = 13) using slabs/trapdoors/buttons.
    for x in range(47, 54):
        place(world, protected, x, f + 1, 13, GRAY)
    displays = {47: LIGHT_BLUE, 48: BLACK, 49: SEA, 50: SEA, 51: SEA, 52: BLACK, 53: LIGHT_BLUE}
    for x, state in displays.items():
        place(world, protected, x, f + 2, 13, state)
    for x in (48, 50, 52):
        place(world, protected, x, f + 2, 12, TRAP_N if x == 50 else D_SLAB_T)
        place(world, protected, x, f + 2, 13, BUTTON_WALL if x == 50 else displays[x])

    # Glowing wall strips inset in both side walls.
    for x in (43, 57):
        for z in (4, 6, 8, 10, 12):
            place(world, protected, x, f + 2, z, SEA)

    drop_lights(
        world,
        protected,
        f,
        (
            (50, 6), (48, 9), (52, 9), (50, 12),
            (46, 4), (54, 4), (46, 12), (54, 12),
            (50, 9), (44, 7), (56, 7), (50, 3),
        ),
        LIT,
    )


# ---------------------------------------------------------------------------
# Sickbay (deck 50, port) — partial-block biobeds and consoles
# ---------------------------------------------------------------------------
def build_sickbay(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 50
    outer = (43, -14, 57, -2)
    paint_floor(world, protected, footprints, f, 44, -13, 56, -3, QUARTZ)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=LIGHT_GRAY, wall=WHITE, trim=LIGHT_GRAY
    )
    cut_door_z(world, protected, footprints, f, -2, (49, 50))

    for x in (49, 50):
        for z in range(-9, -2):
            _floor(world, protected, footprints, f, x, z, LIGHT_BLUE_CONCRETE)

    # Three biobeds: slab frame/mattress, carpet pillow/blanket, trapdoor headboard.
    for bx in (46, 50, 54):
        place(world, protected, bx, f + 1, -12, BLUE_CARPET)
        place(world, protected, bx, f + 1, -11, Q_SLAB_B)
        place(world, protected, bx, f + 1, -10, Q_SLAB_B)
        place(world, protected, bx, f + 2, -13, TRAP_N)
        place(world, protected, bx, f + 2, -14, SEA)
        place(world, protected, bx, f + 3, -14, BLACK)

    # Chief medical console on the +X wall (X = 56, Z -9..-5) with partial keys.
    for z in range(-9, -4):
        place(world, protected, 56, f + 1, z, GRAY)
    console_displays = {-9: LIGHT_BLUE, -8: SEA, -7: BLACK, -6: SEA, -5: LIGHT_BLUE}
    for z, state in console_displays.items():
        place(world, protected, 56, f + 2, z, state)
    for z in (-9, -8, -6, -5):
        place(world, protected, 55, f + 1, z, TRAP_W if z % 2 else BUTTON_FLOOR)

    # Supply cabinets along the -X wall (X = 44, Z -7..-4) with slab shelves.
    for z in range(-7, -3):
        place(world, protected, 44, f + 1, z, WHITE)
        place(world, protected, 44, f + 2, z, LIGHT_GRAY)
        place(world, protected, 45, f + 1, z, D_SLAB_T)

    drop_lights(
        world,
        protected,
        f,
        (
            (46, -6), (50, -6), (54, -6),
            (49, -11), (51, -11), (46, -10), (54, -10),
            (50, -4), (44, -4), (48, -4), (52, -4),
            (48, -8), (52, -8), (44, -12), (56, -12),
        ),
        LIT,
    )


# ---------------------------------------------------------------------------
# Crew quarters (sample, deck 50, starboard) — partial-block bunk beds
# ---------------------------------------------------------------------------
def build_crew_quarters(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 50
    outer = (59, 1, 73, 11)
    paint_floor(world, protected, footprints, f, 60, 2, 72, 10, LIGHT_GRAY)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=LIGHT_GRAY, wall=WHITE, trim=LIGHT_GRAY
    )
    cut_door_z(world, protected, footprints, f, 1, (65, 66))

    # Blue carpet rug (partial block, walkable) over the floor.
    for x in range(63, 70):
        for z in range(4, 9):
            place(world, protected, x, f + 1, z, BLUE_CARPET)

    # Two bunk units on the far wall row (Z = 10): slab mattresses, carpet pillows.
    for start in (61, 69):
        for dy, state in ((1, Q_SLAB_B), (2, D_SLAB_B)):
            place(world, protected, start, f + dy, 10, IRON_BLOCK)
            place(world, protected, start + 1, f + dy, 10, state)
            place(world, protected, start + 2, f + dy, 10, BLUE_CARPET)
        place(world, protected, start, f + 1, 9, TRAP_E)
        place(world, protected, start + 1, f + 3, 10, TRAP_OPEN)

    # Desk and terminal against the -X wall (X = 60, Z 4..7), partial top/slabs.
    for z in range(4, 8):
        place(world, protected, 60, f + 1, z, GRAY)
        place(world, protected, 61, f + 1, z, D_SLAB_T)
    place(world, protected, 60, f + 2, 4, BLACK)
    place(world, protected, 60, f + 2, 5, SEA)
    place(world, protected, 60, f + 2, 6, LIGHT_BLUE)
    place(world, protected, 60, f + 2, 7, BLACK)
    place(world, protected, 61, f + 1, 5, BUTTON_FLOOR)

    # Storage lockers against the +X wall (X = 72, Z 4..7).
    for z in range(4, 8):
        place(world, protected, 72, f + 1, z, LIGHT_GRAY)
        place(world, protected, 72, f + 2, z, LIGHT_GRAY)
        place(world, protected, 71, f + 1, z, TRAP_W)

    # Warm lit viewport panel on the far wall (Z = 11, X 65..67, Y 52).
    for x in range(65, 68):
        place(world, protected, x, f + 2, 11, LIT)

    # Stair-seat at the desk (partial chair).
    place(world, protected, 61, f + 1, 3, Q_STAIR["north"])

    drop_lights(
        world,
        protected,
        f,
        (
            (64, 3), (70, 3), (66, 6), (68, 8), (62, 8), (70, 8),
            (64, 8), (70, 5), (62, 4), (72, 4), (62, 6), (72, 6),
        ),
        LIT,
    )


# ---------------------------------------------------------------------------
# Cargo bay (deck 10, starboard)
# ---------------------------------------------------------------------------
def build_cargo_bay(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 10
    outer = (19, 1, 30, 11)
    paint_floor(world, protected, footprints, f, 20, 2, 29, 10, LIGHT_GRAY)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=GRAY, wall=WHITE, trim=LIGHT_GRAY
    )
    cut_door_z(world, protected, footprints, f, 1, (24, 25))

    for x in range(20, 30):
        _floor(world, protected, footprints, f, x, 2, Y)
        _floor(world, protected, footprints, f, x, 10, Y)
    for z in range(2, 11):
        _floor(world, protected, footprints, f, 20, z, Y)
        _floor(world, protected, footprints, f, 29, z, Y)

    def crate(x0: int, z0: int, w: int, d: int, h: int, frame: str, panel: str) -> None:
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + d):
                for dy in range(1, h + 1):
                    state = frame if (dy == h or x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1)) else panel
                    place(world, protected, x, f + dy, z, state)
        # Partial trapdoor lid/label on top of the crate.
        place(world, protected, x0, f + h + 1, z0, TRAP_OPEN)

    crate(20, 5, 2, 2, 2, GRAY, LIGHT_GRAY)
    crate(20, 8, 2, 2, 2, LIGHT_GRAY, GRAY)
    crate(28, 4, 2, 2, 2, IRON_BLOCK, GRAY)
    crate(28, 8, 2, 2, 1, GRAY, LIGHT_GRAY)

    for x in range(23, 27):
        for dy in (1, 2):
            state = Y if dy == 2 else IRON_BLOCK
            place(world, protected, x, f + dy, 9, state)
        place(world, protected, x, f + 3, 9, S_SLAB_T)

    drop_lights(
        world,
        protected,
        f,
        (
            (22, 4), (27, 4), (22, 8), (27, 8),
            (24, 6), (25, 6), (22, 6), (27, 6),
            (24, 3), (25, 3), (20, 4), (29, 4),
        ),
        LIT,
    )


# ---------------------------------------------------------------------------
# Ready room (deck 58, port)
# ---------------------------------------------------------------------------
def build_ready_room(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 58
    outer = (62, -11, 74, -2)
    paint_floor(world, protected, footprints, f, 63, -10, 73, -3, QUARTZ)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=GRAY, wall=WHITE, trim=LIGHT_GRAY
    )
    cut_door_z(world, protected, footprints, f, -2, (67, 68))

    for x in (64, 65, 66, 70, 71, 72):
        place(world, protected, x, f + 1, -11, BOOKSHELF)
        place(world, protected, x, f + 2, -11, BOOKSHELF)

    place(world, protected, 67, f + 1, -11, BLUE)
    place(world, protected, 68, f + 1, -11, SEA)
    place(world, protected, 69, f + 1, -11, BLUE)
    for x in range(67, 70):
        place(world, protected, x, f + 2, -11, LIT)

    # Desk: slab/trapdoor table surface with partial legs and button controls.
    for x in (66, 67, 68):
        place(world, protected, x, f + 1, -8, S_SLAB_T)
        place(world, protected, x, f + 2, -8, SEA if x == 67 else D_SLAB_T)
    place(world, protected, 66, f + 2, -8, LIGHT_BLUE)
    place(world, protected, 68, f + 2, -8, LIGHT_BLUE)
    place(world, protected, 67, f + 1, -8, BUTTON_FLOOR)

    # Captain's chair at Z = -9: stair seat + trapdoor back/armrests.
    place(world, protected, 67, f + 1, -9, Q_STAIR["south"])
    place(world, protected, 67, f + 2, -9, TRAP_S)
    place(world, protected, 66, f + 1, -9, TRAP_W)
    place(world, protected, 68, f + 1, -9, TRAP_E)

    # Couch along the +X wall (X = 73, Z -7..-5): slabs + stairs/trapdoors.
    for z in range(-7, -4):
        place(world, protected, 73, f + 1, z, BLUE_CONCRETE)
        place(world, protected, 73, f + 2, z, Q_SLAB_B)
        place(world, protected, 72, f + 1, z, D_SLAB_T)
    place(world, protected, 73, f + 1, -6, Q_STAIR["west"])
    place(world, protected, 73, f + 3, -6, BLUE_CARPET)

    drop_lights(
        world,
        protected,
        f,
        (
            (65, -6), (71, -6), (68, -5), (68, -9),
            (65, -9), (71, -9), (68, -7), (65, -4), (71, -4),
        ),
        LIT,
    )


# ---------------------------------------------------------------------------
# Conference / briefing room (deck 58, starboard)
# ---------------------------------------------------------------------------
def build_conference_room(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 58
    outer = (63, 1, 77, 13)
    paint_floor(world, protected, footprints, f, 64, 2, 76, 12, LIGHT_GRAY)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=GRAY, wall=WHITE, trim=LIGHT_GRAY
    )
    cut_door_z(world, protected, footprints, f, 1, (69, 70))

    for x in range(66, 75):
        for z in range(5, 10):
            _floor(world, protected, footprints, f, x, z, BLUE_CONCRETE)

    # 9x3 conference table: partial slab top/edges, glowing display strip.
    for x in range(66, 75):
        for z in range(6, 9):
            if x in (66, 74) or z in (6, 8):
                if (x in (66, 74)) and z == 7:
                    place(world, protected, x, f + 1, z, D_SLAB_T)
                else:
                    place(world, protected, x, f + 1, z, S_SLAB_T)
            elif x in (67, 73):
                place(world, protected, x, f + 1, z, Q_SLAB_B)
            else:
                place(world, protected, x, f + 1, z, SEA if x in (69, 70, 71) else LIGHT_BLUE)

    # Ten stair chairs around the table (4 per long side, 1 at each end).
    # Stair `facing` is the tall/backrest side, so backs sit away from the table.
    for x in (67, 69, 71, 73):
        place(world, protected, x, f + 1, 5, Q_STAIR["north"])
        place(world, protected, x, f + 1, 9, Q_STAIR["south"])
    place(world, protected, 65, f + 1, 7, Q_STAIR["west"])
    place(world, protected, 75, f + 1, 7, Q_STAIR["east"])

    for x in range(66, 75):
        place(world, protected, x, f + 3, 13, BLACK)
    place(world, protected, 66, f + 2, 13, BLACK)
    place(world, protected, 74, f + 2, 13, BLACK)
    for x in (67, 68, 72, 73):
        place(world, protected, x, f + 2, 13, LIGHT_BLUE)
    for x in (69, 70, 71):
        place(world, protected, x, f + 2, 13, SEA)

    drop_lights(
        world,
        protected,
        f,
        (
            (67, 3), (73, 3), (67, 11), (73, 11),
            (70, 4), (70, 10), (65, 7), (75, 7),
            (64, 5), (76, 5), (64, 9), (76, 9), (70, 6), (70, 8),
        ),
        LIT,
    )
    drop_lights(world, protected, f, ((70, 7),), SEA)


# ---------------------------------------------------------------------------
# Main engineering (decks 18 + 22, starboard) — enlarged hull-shaped room
# ---------------------------------------------------------------------------
def engineering_cells(
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Return (region_cells, interior_cells) for the enlarged engineering room."""
    common = footprints[18] & footprints[22]
    region = {
        (x, z)
        for x in range(18, ENGINEERING_X_MAX + 1)
        for z in range(1, ENGINEERING_Z_MAX + 1)
        if (x, z) in common
    }
    interior = {
        c
        for c in region
        if all((c[0] + dx, c[1] + dz) in region for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    }
    return region, interior


def build_engineering(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f_low, f_high = 18, 22
    region, interior = engineering_cells(footprints)
    boundary = region - interior

    # Lower floor: gray deck with a hazard ring around the warp core.
    paint_floor(world, protected, footprints, f_low, 19, 2, 34, 12, GRAY)
    for x, z in interior:
        _floor(world, protected, footprints, f_low, x, z, GRAY)

    core_x = range(27, 30)
    core_z = range(6, 9)
    void_x = range(25, 30)
    void_z = range(5, 10)
    for x in range(24, 33):
        for z in range(3, 12):
            if x in (24, 32) or z in (3, 11):
                state = Y if (x + z) % 2 == 0 else BLACK
                _floor(world, protected, footprints, f_low, x, z, state)

    # Upper deck slab: open the void around the core, surface catwalk ring.
    for x, z in interior:
        key = (x, f_high, z)
        if key in protected:
            continue
        in_void = x in void_x and z in void_z
        in_core = x in core_x and z in core_z
        if in_void and not in_core:
            world.set_block(x, f_high, z, AIR)
        elif not in_void:
            world.set_block(x, f_high, z, IRON_BLOCK)

    # Two-level wall ring on boundary cells (Y 19..25).
    for x, z in boundary:
        for y, state in {
            19: GRAY,
            20: WHITE,
            21: LIGHT_GRAY,
            22: GRAY,
            23: GRAY,
            24: WHITE,
            25: LIGHT_GRAY,
        }.items():
            key = (x, y, z)
            if key in protected:
                continue
            world.set_block(x, y, z, state)

    # Warp core: 3x3 column spanning Y 19..25.
    for y in range(19, 26):
        for x in core_x:
            for z in core_z:
                if x == 28 and z == 7:
                    state = SEA
                elif (x == 28 and z in (6, 8)) or (z == 7 and x in (27, 29)):
                    state = LIGHT_BLUE
                else:
                    state = IRON_BLOCK
                place(world, protected, x, y, z, state)

    # Glass railing at Y = 23 along the inner border of the catwalk ring.
    for x, z in interior:
        if x in void_x and z in void_z:
            continue
        if any((x + dx, z + dz) in interior and (x + dx in void_x and z + dz in void_z) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            place(world, protected, x, 23, z, LIGHT_BLUE)

    # Lower console bank along the north wall (z = 2), keeping the main floor
    # clear from the door to the warp core.
    console_cells = sorted((x, 2) for x in range(25, 33) if (x, 2) in interior)
    for i, (x, z) in enumerate(console_cells):
        place(world, protected, x, 19, z, GRAY)
        place(world, protected, x, 20, z, (LIGHT_BLUE, BLACK, SEA)[i // 2 % 3])
        place(world, protected, x, 21, z, TRAP_N if i % 4 == 0 else BUTTON_FLOOR)

    # Upper wall display panels on the boundary interior-facing run.
    display_cells = sorted(
        (x, z) for x, z in boundary if z >= 10 and 22 <= x <= 28
    )
    for i, (x, z) in enumerate(display_cells):
        if (x, z) in boundary:
            for y, state in ((24, BLACK), (23, (LIGHT_BLUE, SEA, BLACK)[i % 3])):
                if (x, y, z) not in protected:
                    world.set_block(x, y, z, state)

    # Lower doors on both deck levels (Z = 1, X 21..22).
    cut_door_z(world, protected, footprints, f_low, 1, (21, 22))
    cut_door_z(world, protected, footprints, f_high, 1, (21, 22))

    # Wall sconce rings on every boundary cell at both levels illuminate the
    # whole two-deck volume (the shaft pass restores its own wall cells).
    for x, z in sorted(boundary):
        for y in (21, 25):
            key = (x, y, z)
            if key not in protected and world.get_block(*key) != AIR:
                world.set_block(*key, SEA)

    # Dense bright ceiling lights on the upper deck (y=26 slab) and the lower
    # catwalk ring (y=22 slab), on a 3-block grid.
    upper_light_cells = [
        (x, z)
        for x, z in interior
        if (x, z) in footprints[f_high]
        and (x - 20) % 4 == 0
        and (z - 2) % 2 == 0
    ]
    drop_lights(world, protected, f_high, tuple(upper_light_cells), LIT)
    lower_light_cells = [
        (x, z)
        for x, z in interior
        if not (x in void_x and z in void_z)
        and (x - 20) % 4 == 0
        and (z - 2) % 2 == 0
    ]
    drop_lights(world, protected, f_low, tuple(lower_light_cells), LIT)


# ---------------------------------------------------------------------------
# Shuttlebay (decks 14 + 18 + aft hull extension to the exterior hatch)
# ---------------------------------------------------------------------------
SHUTTLEBAY_EXTENSION_X0 = -73
SHUTTLEBAY_EXTENSION_Z = 6


def _hanger_light(
    world: World,
    protected: set[tuple[int, int, int]],
    x: int,
    y: int,
    z: int,
    state: str = SEA,
) -> None:
    """Place a ceiling light flush in the roof slab or against its underside."""
    key = (x, y, z)
    if key not in protected and world.get_block(*key) != AIR:
        world.set_block(*key, state)
        return
    below = (x, y - 1, z)
    if key in protected and below not in protected and world.get_block(*below) == AIR:
        # Roof skin is protected exterior plating: mount the light directly
        # beneath it at the top of the clear volume.
        world.set_block(*below, state)
def build_shuttlebay(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 14
    x0, z0, x1, z1 = -53, -8, -37, 8
    ix0, iz0, ix1, iz1 = -52, -7, -38, 7

    paint_floor(world, protected, footprints, f, ix0, iz0, ix1, iz1, LIGHT_GRAY)
    for x in range(-51, -40):
        for z in range(-6, 7):
            border = x in (-51, -41) or z in (-6, 6)
            _floor(world, protected, footprints, f, x, z, Y if border else GRAY)

    # Open the two-deck hangar volume in the original bay (remove deck-18 slab).
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            for y in range(15, 22):
                if (x, y, z) not in protected:
                    world.set_block(x, y, z, AIR)

    # Extend the hangar aft through the hull to the hatch: carve every
    # unprotected hull cell in the extension volume, keeping the protected
    # exterior skin and hatch intact.
    glow_states = (
        SEA,
        LIT,
        BLUE,
        LIGHT_BLUE,
        "minecraft:orange_stained_glass",
        "minecraft:lime_stained_glass",
        "minecraft:red_stained_glass",
    )
    for x in range(SHUTTLEBAY_EXTENSION_X0, x0):
        for z in range(-8, 9):
            for y in range(15, 22):
                key = (x, y, z)
                if key in protected or key not in world.blocks:
                    continue
                if world.get_block(*key) not in glow_states:
                    world.set_block(*key, AIR)
    # Remove the old aft bay wall at X=-53 where it separates the extension.
    for z in range(-8, 9):
        for y in range(15, 22):
            key = (x0, y, z)
            if key not in protected and key in world.blocks:
                world.set_block(*key, AIR)

    # Finish the extension floor (deck 14) and add a half-slab step where the
    # narrowing hull floor rises one block to the protected underside at Y=15.
    for x in range(SHUTTLEBAY_EXTENSION_X0, x0):
        for z in range(-8, 9):
            if (x, z) not in footprints[f]:
                continue
            key = (x, f, z)
            if key in protected:
                continue
            if world.get_block(*key) != AIR:
                world.set_block(*key, GRAY if z in (-1, 0) else LIGHT_GRAY)
    for x in range(SHUTTLEBAY_EXTENSION_X0 + 1, x0):
        for z in range(-8, 9):
            if (x - 1, 15, z) not in protected:
                continue
            if world.get_block(x, 14, z) == AIR:
                continue
            key = (x, 15, z)
            if key in protected or world.get_block(*key) != AIR:
                continue
            if world.get_block(x, 16, z) != AIR or world.get_block(x - 1, 16, z) != AIR:
                continue
            world.set_block(*key, Q_SLAB_B)

    # Perimeter walls of the original bay, except the open aft side at x=-53.
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
                continue
            if x == x0:
                continue
            if (x, z) not in footprints[f]:
                continue
            wall_states = {
                15: GRAY,
                16: LIGHT_GRAY,
                17: WHITE,
                18: LIGHT_GRAY,
                19: GRAY,
                20: Y if (x + z) % 2 == 0 else BLACK,
                21: GRAY if (x + z) % 2 == 0 else BLACK,
            }
            for y, state in wall_states.items():
                key = (x, y, z)
                if key in protected:
                    continue
                world.set_block(x, y, z, state)

    cut_door_x(world, protected, footprints, f, -37, (2, 3))

    # Shuttlecraft mockup, nose toward +X, sitting on the pad.
    for x in range(-49, -42):
        for z in range(-2, 3):
            place(world, protected, x, 16, z, GRAY)
            place(world, protected, x, 17, z, WHITE)
            place(world, protected, x, 18, z, WHITE)
    for z in range(-1, 2):
        place(world, protected, -42, 17, z, WHITE)
        place(world, protected, -42, 18, z, LIGHT_BLUE)
    for x in (-47, -46, -45):
        place(world, protected, x, 18, 2, LIGHT_BLUE)
        place(world, protected, x, 18, -2, LIGHT_BLUE)
    for z in (-1, 0, 1):
        place(world, protected, -50, 17, z, SEA)
    for side in (-4, 4):
        for x in range(-47, -43):
            place(world, protected, x, 17, side, LIGHT_GRAY)
        for x, state in zip(range(-47, -43), (LIGHT_GRAY, BLUE, BLUE, LIGHT_GRAY)):
            place(world, protected, x, 18, side, state)
        place(world, protected, -44, 17, side, SEA)
    for x in (-46, -45):
        place(world, protected, x, 17, 3, GRAY)
        place(world, protected, x, 17, -3, GRAY)
    for x in (-47, -46, -45, -44):
        place(world, protected, x, 15, 2, GRAY)
        place(world, protected, x, 15, -2, GRAY)
    # Partial cockpit/cargo detail on the shuttle.
    place(world, protected, -45, 18, 0, S_SLAB_T)
    place(world, protected, -44, 18, -1, TRAP_OPEN)

    # Ceiling lights across the bay and extension (flush in the roof slab).
    for x, z in (
        (-51, -6), (-51, -2), (-51, 2), (-51, 6),
        (-47, -6), (-47, -2), (-47, 2), (-47, 6),
        (-43, -6), (-43, -2), (-43, 2), (-43, 6),
        (-39, -6), (-39, -2), (-39, 2), (-39, 6),
        (-49, -4), (-49, 0), (-49, 4), (-44, 0), (-44, 4),
    ):
        _hanger_light(world, protected, x, 22, z)
    # The hangar is a tall two-deck space (feet at Y=15..16, roof at Y=22).
    # A roof-slab light is seven blocks above the floor, so its light would
    # fall below 8 between fixtures.  Use a suspended 3-block grid at Y=20
    # over the whole bay and aft extension instead; it stays well above head
    # height and gives every reachable floor cell at least light level 8.
    for x in range(-72, -37):
        for z in range(-8, 9):
            if not (world.get_block(x, 20, z) == AIR):
                continue
            # Only hang lights where there is an open floor below.
            if not any(world.get_block(x, y, z) == AIR for y in (15, 16, 17)):
                continue
            if any((x, y, z) in protected for y in (17, 18, 19, 20)):
                continue
            if (x + 72) % 3 == 1 and (
                (-7 <= z <= 7 and (z + 8) % 3 == 1) or z in (-7, 7)
            ):
                world.set_block(x, 20, z, SEA)
    if world.get_block(-44, 20, 0) == AIR and (-44, 20, 0) not in protected:
        world.set_block(-44, 20, 0, SEA)


# ---------------------------------------------------------------------------
# Temporary stairs across every adjacent deck transition
# ---------------------------------------------------------------------------
def _stair_flight(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    f_low: int,
    x0: int,
    z: int,
) -> None:
    """Build one +X-ascending flight from deck f_low to f_low+4 at z."""
    f_high = f_low + 4
    material = "quartz"
    facing = "east"
    state = stair(material, facing)
    for k in range(4):
        x = x0 + k
        y = f_low + 1 + k
        key = (x, y, z)
        if key in protected or (x, z) not in footprints[f_low]:
            continue
        world.set_block(x, y, z, state)
    # Headroom holes in the upper floor slab at x0+1 and x0+2.
    for x in (x0 + 1, x0 + 2):
        key = (x, f_high, z)
        if key in protected or (x, z) not in footprints[f_high]:
            continue
        if key in world.blocks:
            world.set_block(x, f_high, z, AIR)


def _stairwell_wall(
    world: World,
    protected: set[tuple[int, int, int]],
    f: int,
    x: int,
    z: int,
) -> None:
    for dy, state in ((1, GRAY), (2, WHITE), (3, LIGHT_GRAY)):
        key = (x, f + dy, z)
        if key not in protected:
            world.set_block(*key, state)


def _open_wall(
    world: World,
    protected: set[tuple[int, int, int]],
    f: int,
    x: int,
    z: int,
) -> None:
    for dy in (1, 2, 3):
        key = (x, f + dy, z)
        if key not in protected:
            world.set_block(*key, AIR)


def _enclose_box_walls(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    deck: int,
    cells: set[tuple[int, int]],
) -> None:
    """Wall every listed (x,z) cell on one deck (flush wall bands)."""
    for x, z in cells:
        if (x, z) not in footprints[deck]:
            continue
        for dy, state in ((1, GRAY), (2, WHITE), (3, LIGHT_GRAY)):
            key = (x, deck + dy, z)
            if key not in protected:
                world.set_block(*key, state)


def build_stairs(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    transitions = [(f, f + 4) for f in DECK_LEVELS[:-1]]
    assert len(transitions) == 15

    # 1. Special flight 2 -> 6 at x14..17, z=2.  A small enclosed stair
    #    chamber (x13..19, z2..3 plus connector x19,z1) is reached through
    #    the deck-2/6 corridor side wall at x19,z1.  On deck 2 the route
    #    steps around the flight via z=3 to its low side at x13,z2.
    for deck in (2, 6):
        _open_wall(world, protected, deck, 19, 1)
        for xz in ((19, 1), (19, 2)):
            _floor(world, protected, footprints, deck, xz[0], xz[1], CORRIDOR_FLOOR)
        for x in range(13, 20):
            for z in (2, 3):
                if (x, z) in footprints[deck]:
                    _floor(world, protected, footprints, deck, x, z, CORRIDOR_FLOOR)
        wall_cells = set()
        for x in range(13, 19):
            wall_cells.add((x, 4))  # north wall
        for x in range(12, 15):
            wall_cells.add((x, 1))  # south wall beside shaft
        for z in (2, 3):
            wall_cells.add((12, z))  # west end
        wall_cells.add((19, 3))
        wall_cells.add((20, 2))
        _enclose_box_walls(world, protected, footprints, deck, wall_cells)
        for x in (13, 15, 17):
            key = (x, deck + 2, 4)
            if key not in protected:
                world.set_block(*key, LIT)
    # Place the flight after the floor pass so its top step at deck 6 is not
    # overwritten by the stairwell floor.
    _stair_flight(world, protected, footprints, 2, 14, 2)

    # 2. Trunk port flights 6 -> 50 at x20..23, z=-3 (11 transitions).
    for f in range(6, 50, 4):
        _stair_flight(world, protected, footprints, f, 20, -3)
        _open_wall(world, protected, f, 19, -2)
        _open_wall(world, protected, f + 4, 24, -2)
        for deck, xx in ((f, 19), (f + 4, 24)):
            _floor(world, protected, footprints, deck, xx, -3, CORRIDOR_FLOOR)
        for deck in (f, f + 4):
            for x in range(19, 25):
                _stairwell_wall(world, protected, deck, x, -4)
            _stairwell_wall(world, protected, deck, 18 if deck == f else 25, -3)
            for x in (19, 21, 23):
                key = (x, deck + 2, -4)
                if key not in protected:
                    world.set_block(*key, LIT)

    # 3. Saucer port flights 50 -> 62 at x75..78, z=-3 (3 transitions).
    for f in (50, 54, 58):
        _stair_flight(world, protected, footprints, f, 75, -3)
        _open_wall(world, protected, f, 74, -2)
        _open_wall(world, protected, f + 4, 79, -2)
        for deck, xx in ((f, 74), (f + 4, 79)):
            _floor(world, protected, footprints, deck, xx, -3, CORRIDOR_FLOOR)
        for deck in (f, f + 4):
            for x in range(74, 80):
                _stairwell_wall(world, protected, deck, x, -4)
            _stairwell_wall(world, protected, deck, 73 if deck == f else 80, -3)
            if deck != 62:  # preserve the bridge stairwell wall trim
                for x in (75, 77, 79):
                    key = (x, deck + 2, -4)
                    if key not in protected:
                        world.set_block(*key, LIT)


# ---------------------------------------------------------------------------
# 3x3 floor-number glyphs at all 19 turbolift stops
# ---------------------------------------------------------------------------
def _glyph_offsets(text: str) -> list[tuple[int, int]]:
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for ch in text:
        rows = _GLYPHS[ch]
        for row_idx, row in enumerate(rows):
            for col_idx, bit in enumerate(row):
                if bit == "1":
                    offsets.append((cursor + col_idx, row_idx))
        cursor += 4
    return offsets


def floor_number_width(text: str) -> int:
    return len(text) * 4 - 1


def _number_wall_cells(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    corridors: dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
    f: int,
    threshold: int,
    text: str,
) -> list[tuple[int, int, int]] | None:
    floor_cells, _lights = corridors[f]
    xs = [x for x, _z in floor_cells]
    if not xs:
        return None
    lo, hi = min(xs), max(xs)
    width = floor_number_width(text)
    offsets = _glyph_offsets(text)
    best: tuple[int, list[tuple[int, int, int]]] | None = None
    candidates: list[int] = []
    for start in range(lo, hi - width + 2):
        candidates.append(start)
    for z in (1, -2):
        for start in candidates:
            if abs(start + width // 2 - threshold) > 12:
                continue
            ok = True
            for x in range(start, start + width):
                for dy in (1, 2, 3):
                    key = (x, f + dy, z)
                    state = world.get_block(*key)
                    if key in protected or (x, z) not in footprints[f] or state not in WALL_STATES:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            # Wall z=1 faces the corridor toward -z: a viewer in the
            # corridor looking +z sees +x on their left, so mirror the glyph
            # horizontally there; wall z=-2 is read unmirrored.
            cells = [
                (
                    start + (width - 1 - col) if z == 1 else start + col,
                    f + 3 - row,
                    z,
                )
                for col, row in offsets
            ]
            score = abs(start + width // 2 - threshold) + (0 if z == 1 else 1)
            if best is None or score < best[0]:
                best = (score, cells)
    return None if best is None else best[1]


def build_floor_numbers(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
    corridors: dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
) -> dict[tuple[str, int], list[tuple[int, int, int]]]:
    """Paint 3x3 deck-label glyphs near every turbolift stop (19 entrances)."""
    placed: dict[tuple[str, int], list[tuple[int, int, int]]] = {}
    for shaft in SHAFTS:
        for f in shaft.stops:
            text = deck_short_label(f)
            if f == 62:
                offsets = _glyph_offsets(text)
                width = floor_number_width(text)
                start_x = 75
                cells: list[tuple[int, int, int]] = []
                ok = True
                for dx in range(width):
                    for dz in range(3):
                        if (start_x + dx, 2 + dz) not in footprints[62]:
                            ok = False
                if ok:
                    # White backing panel with a one-block margin around the
                    # glyph so black digits read clearly on the gray deck.
                    # Only existing gray floor cells are repainted (the light
                    # gray door trim at z=1 stays untouched).
                    for px in range(start_x - 1, start_x + width + 1):
                        for pz in range(1, 6):
                            if (px, pz) not in footprints[62]:
                                continue
                            key = (px, f, pz)
                            if key not in protected and world.get_block(*key) == GRAY:
                                world.set_block(*key, WHITE)
                    for col, row in offsets:
                        # A viewer on the bridge looking down toward -z has
                        # +x on their right, so the glyph is placed unmirrored.
                        x = start_x + col
                        z = 4 - row
                        key = (x, f, z)
                        if key not in protected:
                            world.set_block(*key, BLACK)
                            cells.append(key)
                    placed[(shaft.name, f)] = cells
                continue
            cells = _number_wall_cells(
                world, protected, footprints, corridors, f, shaft.threshold_x, text
            )
            if cells is None:
                continue
            # White backing panel behind the black glyph (keeps the sign
            # readable against the banded corridor wall).
            xs = [key[0] for key in cells]
            ys = [key[1] for key in cells]
            z_wall = cells[0][2]
            for px in range(min(xs), max(xs) + 1):
                for py in range(min(ys), max(ys) + 1):
                    key = (px, py, z_wall)
                    if key not in protected:
                        world.set_block(*key, WHITE)
            for key in cells:
                if key not in protected:
                    world.set_block(*key, BLACK)
            placed[(shaft.name, f)] = cells
    return placed


# ---------------------------------------------------------------------------
# Hollowed, lit nacelle interiors (teleport-only access)
# ---------------------------------------------------------------------------
NACELLE_INTERIOR_X = (-147, -6)
NACELLE_INTERIOR_Y = (59, 62)
NACELLE_INTERIOR_Z = (45, 55)


def build_nacelle_interiors(
    world: World,
    protected: set[tuple[int, int, int]],
) -> None:
    """Carve an internal single-deck strip in both nacelles, leaving skin intact."""
    for side in (1, -1):
        for x in range(NACELLE_INTERIOR_X[0], NACELLE_INTERIOR_X[1] + 1):
            for z in range(NACELLE_INTERIOR_Z[0], NACELLE_INTERIOR_Z[1] + 1):
                zz = z * side
                cells = [(x, y, zz) for y in range(NACELLE_INTERIOR_Y[0], NACELLE_INTERIOR_Y[1] + 1)]
                if not all(key in world.blocks for key in cells):
                    continue
                if any(key in protected for key in cells):
                    continue
                # Only carve plain concrete/quartz hull blocks (never glow/glass).
                if any(world.get_block(*key).startswith("minecraft:sea_lantern") or "glass" in world.get_block(*key) for key in cells):
                    continue
                for key in cells:
                    world.set_block(*key, AIR)
        # Flush ceiling lights inside the nacelle just above the carved strip.
        for x in range(NACELLE_INTERIOR_X[0] + 2, NACELLE_INTERIOR_X[1] - 1, 9):
            zz = 50 * side
            key = (x, 63, zz)
            if key in world.blocks and key not in protected:
                world.set_block(*key, SEA)
        # A couple of floor accent strips using existing safe full blocks.
        for x in range(NACELLE_INTERIOR_X[0] + 6, NACELLE_INTERIOR_X[1] - 5, 18):
            key = (x, 58, 50 * side)
            if key in world.blocks and key not in protected:
                world.set_block(*key, GRAY)


# ---------------------------------------------------------------------------
# Ground layer underneath the ship
# ---------------------------------------------------------------------------
# The full world's land area is a 20,000 x 20,000 block world border centred on
# the ship (x/z -10000..+10000).  Chunks beyond the prebuilt region are generated
# by the vanilla flat generator with the same Y -24..-20 layers; the prebuilt
# patch is rounded out to full 16x16 chunks so it joins generated chunks with no
# holes or seams (and stays >= TERRAIN_MARGIN beyond the ship footprint).
TERRAIN_SIZE = 20_000
TERRAIN_MARGIN = 100  # minimum blocks of land beyond the ship footprint
TERRAIN_TOP_Y = -20
TERRAIN_LAYERS = (
    (0, GRASS),
    (-1, DIRT),
    (-2, DIRT),
    (-3, DIRT),
    (-4, STONE),
)


def _floor_chunk(value: int) -> int:
    return (value // 16) * 16


def _ceil_chunk(value: int) -> int:
    return ((value + 15) // 16) * 16


TERRAIN_X = (
    _floor_chunk(X_MIN - TERRAIN_MARGIN),
    _ceil_chunk(X_MAX + TERRAIN_MARGIN) - 1,
)
TERRAIN_Z = (
    _floor_chunk(Z_MIN - TERRAIN_MARGIN),
    _ceil_chunk(Z_MAX + TERRAIN_MARGIN) - 1,
)


def _build_flat_generator_layers() -> tuple[tuple[str, int], ...]:
    """Bottom-up vanilla flat-generator layers matching TERRAIN_LAYERS."""
    by_y = {
        TERRAIN_TOP_Y + dy: state.split("[", 1)[0]
        for dy, state in TERRAIN_LAYERS
    }
    bottom_y = min(by_y)
    layers: list[tuple[str, int]] = []
    air_height = bottom_y - MIN_Y
    if air_height > 0:
        layers.append(("minecraft:air", air_height))
    for y in range(bottom_y, max(by_y) + 1):
        block = by_y[y]
        if layers and layers[-1][0] == block:
            layers[-1] = (block, layers[-1][1] + 1)
        else:
            layers.append((block, 1))
    return tuple(layers)


TERRAIN_FLAT_LAYERS = _build_flat_generator_layers()


def build_terrain(world: World) -> None:
    """Add the chunk-aligned prebuilt terrain patch around the ship."""
    for x in range(TERRAIN_X[0], TERRAIN_X[1] + 1):
        for z in range(TERRAIN_Z[0], TERRAIN_Z[1] + 1):
            for dy, state in TERRAIN_LAYERS:
                world.set_block(x, TERRAIN_TOP_Y + dy, z, state)


# ---------------------------------------------------------------------------
# World assembly
# ---------------------------------------------------------------------------
def build_rooms_context(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> tuple[
    World,
    set[tuple[int, int, int]],
    dict[int, frozenset[tuple[int, int]]],
    dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
]:
    world, protected, footprints, corridors = build_interior_context(params, name=name)
    build_aft_corridor(world, protected, footprints)
    build_bridge(world, protected, footprints)
    build_transporter(world, protected, footprints)
    build_sickbay(world, protected, footprints)
    build_crew_quarters(world, protected, footprints)
    build_cargo_bay(world, protected, footprints)
    build_ready_room(world, protected, footprints)
    build_conference_room(world, protected, footprints)
    build_engineering(world, protected, footprints)
    build_shuttlebay(world, protected, footprints)
    build_stairs(world, protected, footprints)
    build_shafts(world, protected)
    build_bridge_alcove(world, protected, footprints)
    build_floor_numbers(world, protected, footprints, corridors)
    build_nacelle_interiors(world, protected)
    build_terrain(world)
    # Generated chunks beyond the prebuilt region continue the same terrain
    # layers and the world border caps the full land area at 20,000 x 20,000.
    world.world_gen_layers = list(TERRAIN_FLAT_LAYERS)
    world.world_border = (0.0, 0.0, float(TERRAIN_SIZE))
    return world, protected, footprints, corridors


def build_rooms(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> World:
    world, _protected, _footprints, _corridors = build_rooms_context(params, name=name)
    return world


__all__ = [
    "AIR",
    "BOOKSHELF",
    "BRANCH_CORRIDOR_CONNECTOR",
    "BRANCH_CORRIDOR_FLOOR",
    "BRANCH_CORRIDOR_X",
    "BRANCH_CORRIDOR_Z",
    "BLUE_CONCRETE",
    "CYAN_CONCRETE",
    "DoorSpec",
    "ENGINEERING_X_MAX",
    "ENGINEERING_Z_MAX",
    "GOLD_BLOCK",
    "IRON_BLOCK",
    "LIGHT_BLUE_CONCRETE",
    "PARTIAL_STATES",
    "RED_CONCRETE",
    "ROOMS",
    "ROOMS_PALETTE",
    "RoomSpec",
    "TERRAIN_FLAT_LAYERS",
    "TERRAIN_LAYERS",
    "TERRAIN_MARGIN",
    "TERRAIN_SIZE",
    "TERRAIN_TOP_Y",
    "TERRAIN_X",
    "TERRAIN_Z",
    "TRANSPORTER_CENTER",
    "TRANSPORTER_EMITTERS",
    "TRANSPORTER_PADS",
    "build_aft_corridor",
    "build_bridge",
    "build_cargo_bay",
    "build_conference_room",
    "build_crew_quarters",
    "build_engineering",
    "build_floor_numbers",
    "build_nacelle_interiors",
    "build_ready_room",
    "build_rooms",
    "build_rooms_context",
    "build_shuttlebay",
    "build_sickbay",
    "build_stairs",
    "build_terrain",
    "build_transporter",
    "engineering_cells",
    "floor_number_width",
]
