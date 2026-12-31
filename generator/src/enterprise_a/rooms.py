"""M4 rough signature rooms for USS Enterprise NCC-1701-A (Constitution refit).

Starts from the M3 interior world (M2 exterior shell + 16 hollow deck shells,
corridors and two sealed turbolift shafts) and builds the first pass of
recognisable rooms on the deck grid:

* **Bridge** (deck 62, inside the bridge dome): viewscreen, helm console,
  captain's chair, wing and aft stations, red command zone and ceiling lights.
* **Transporter room** (deck 50, starboard): 5x5 pad with yellow border,
  cyan pad surface, emitter posts, operator console and wall light strips.
* **Sickbay** (deck 50, port): three biobeds with wall monitors, chief
  medical console, supply cabinets and a marked central aisle.
* **Crew quarters** (deck 50, starboard): two bunk units, desk/terminal,
  lockers, rug and a warm lit viewport panel.
* **Cargo bay** (deck 10, starboard): stacked crates, a container, hazard
  floor border and industrial ceiling lights.
* **Ready room** (deck 58, port): desk with terminal, captain's chair, lit
  wall viewport, bookshelves, couch and warm ceiling lights.
* **Conference / briefing room** (deck 58, starboard): long conference table,
  ten chairs, large lit wall display and side aisles.
* **Main engineering** (decks 18 + 22, starboard): two-level room around a
  3x3 blue-glowing warp core column; lower deck with a hazard ring and console
  bank, upper catwalk ring with glass railing, inset wall display and doors on
  both levels.
* **Shuttlebay** (decks 14 + 18, stern): two-deck-high hangar with a rough
  shuttlecraft (hull, cockpit, side pods, landing skids), landing pad
  markings, hazard wall band and ceiling lights, reached by a new branch
  corridor on deck 14 from the trunk corridor.

Nothing is placed outside the M2 occupied volume or changes a protected M2
exterior block, M3 corridor row, or turbolift shaft.  All blocks are plain
vanilla full-cube states (no block entities).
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
from .interior import (
    CORRIDOR_FLOOR,
    DECK_FLOOR,
    STOP_LIGHT,
    STOP_MARKER,
    build_interior_context,
)
from .ship import (
    DEFAULT,
    SilhouetteParams,
)
from .world import World

# ---------------------------------------------------------------------------
# M4 palette additions (plain vanilla full-cube states, no block entities)
# ---------------------------------------------------------------------------
RED_CONCRETE = "minecraft:red_concrete"
BLUE_CONCRETE = "minecraft:blue_concrete"
LIGHT_BLUE_CONCRETE = "minecraft:light_blue_concrete"
CYAN_CONCRETE = "minecraft:cyan_concrete"
IRON_BLOCK = "minecraft:iron_block"
GOLD_BLOCK = "minecraft:gold_block"
BOOKSHELF = "minecraft:bookshelf"

Y = STOP_MARKER  # minecraft:yellow_concrete

ROOMS_PALETTE = frozenset(
    {
        RED_CONCRETE,
        BLUE_CONCRETE,
        LIGHT_BLUE_CONCRETE,
        CYAN_CONCRETE,
        IRON_BLOCK,
        GOLD_BLOCK,
        BOOKSHELF,
    }
)


@dataclass(frozen=True)
class DoorSpec:
    """One 2-wide x 2-high doorway cut through a room wall."""

    floor: int
    axis: str  # "z" (wall at constant Z, spans X) or "x" (wall at X, spans Z)
    wall: int
    span: tuple[int, int]


@dataclass(frozen=True)
class RoomSpec:
    """Geometry manifest for a rectangular room shell.

    ``outer`` and ``interior`` are inclusive ``(x0, z0, x1, z1)`` rectangles.
    ``interior`` is ``None`` for the bridge, whose walls are the bridge-dome
    shell rather than a rectangular wall ring.
    """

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
        (18, 1, 26, 11),
        (19, 2, 25, 10),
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
    """Build a 3-block-high perimeter wall ring on the outer rectangle."""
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
    """Cut a 2-wide x 2-high doorway into a wall at constant Z."""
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
    """Cut a 2-wide x 2-high doorway into a wall at constant X."""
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
    """Place flush top-layer (y = f+3) ceiling lights where still air."""
    for x, z in cells:
        key = (x, f + 3, z)
        if key in protected:
            continue
        if world.get_block(x, f + 3, z) == AIR:
            world.set_block(x, f + 3, z, state)


# ---------------------------------------------------------------------------
# Bridge (deck 62, inside the bridge dome)
# ---------------------------------------------------------------------------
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

    # Floor: gray bridge deck, red command zone around the centre.
    # Only plain quartz deck tiles are repainted so M3 corridor lights, stop
    # markers and shaft walls sharing the floor layer stay intact.
    for x in range(74, 91):
        for z in range(-8, 9):
            if (x, z) in cells and world.get_block(x, f, z) == DECK_FLOOR:
                _floor(world, protected, footprints, f, x, z, GRAY)
    for x in range(84, 87):
        for z in range(-2, 3):
            if world.get_block(x, f, z) == GRAY:
                _floor(world, protected, footprints, f, x, z, RED_CONCRETE)

    # Main viewscreen on the bow bulkhead (X = 90).
    for z in range(-3, 4):
        put(90, 65, z, BLACK)
    put(90, 64, -3, BLACK)
    put(90, 64, 3, BLACK)
    for z in range(-2, 3):
        put(90, 64, z, SEA if z == 0 else LIGHT_BLUE)

    # Helm console athwartships at X = 88.
    for z in range(-2, 3):
        put(88, 63, z, GRAY)
        put(88, 64, z, SEA if abs(z) <= 1 else LIGHT_BLUE)

    # Captain's chair at X = 85, Z = 0 with armrests.
    put(85, 63, 0, GOLD_BLOCK)
    put(85, 64, 0, RED_CONCRETE)
    put(85, 63, -1, GRAY)
    put(85, 63, 1, GRAY)

    # Wing consoles (2x1) at Z = +-5, X 86..87.
    for z in (-5, 5):
        for x in (86, 87):
            put(x, 63, z, GRAY)
        put(86, 64, z, LIGHT_BLUE)
        put(87, 64, z, SEA)

    # Aft consoles (2x1) at Z = +-4, X 75..76.
    for z in (-4, 4):
        for x in (75, 76):
            put(x, 63, z, GRAY)
        put(75, 64, z, LIGHT_BLUE)
        put(76, 64, z, SEA)

    # Ceiling drop lights at Y = 65 (keeping the route around the shaft clear).
    drop_lights(
        world,
        protected,
        f,
        ((86, 5), (86, -5), (88, 3), (88, -3), (85, 0), (77, 4), (77, -4)),
        SEA,
    )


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

    # Ceiling lights in the deck-18 slab every four blocks, alternating rows.
    for index, x in enumerate(range(-35, 18, 4)):
        z = BRANCH_CORRIDOR_Z[0] if index % 2 == 0 else BRANCH_CORRIDOR_Z[1]
        key = (x, f + 4, z)
        if key in protected or (x, z) not in footprints[f]:
            continue
        if world.get_block(*key) == AIR:
            continue
        world.set_block(*key, SEA)


# ---------------------------------------------------------------------------
# Transporter room (deck 50, starboard)
# ---------------------------------------------------------------------------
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

    # 5x5 pad flush in the floor: yellow border, cyan inner field, sea lantern centre.
    for x in range(48, 53):
        for z in range(6, 11):
            border = x in (48, 52) or z in (6, 10)
            if border:
                state = Y
            elif x == 50 and z == 8:
                state = SEA
            else:
                state = CYAN_CONCRETE
            _floor(world, protected, footprints, f, x, z, state)

    # Corner emitter posts (gray base + lit emitter).
    for x in (48, 52):
        for z in (6, 10):
            place(world, protected, x, f + 1, z, GRAY)
            place(world, protected, x, f + 2, z, SEA)

    # Operator console along the far wall (Z = 13).
    for x in range(47, 54):
        place(world, protected, x, f + 1, 13, GRAY)
    displays = {
        47: LIGHT_BLUE,
        48: BLACK,
        49: SEA,
        50: SEA,
        51: SEA,
        52: BLACK,
        53: LIGHT_BLUE,
    }
    for x, state in displays.items():
        place(world, protected, x, f + 2, 13, state)

    # Glowing wall strips inset in both side walls.
    for x in (43, 57):
        for z in (4, 6, 8, 10, 12):
            place(world, protected, x, f + 2, z, SEA)

    # Ceiling drop lights over the pad and room.
    drop_lights(
        world,
        protected,
        f,
        ((50, 8), (48, 4), (52, 4), (47, 12), (53, 12)),
        SEA,
    )


# ---------------------------------------------------------------------------
# Sickbay (deck 50, port)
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

    # Marked light-blue central aisle from the door to the bed row.
    for x in (49, 50):
        for z in range(-9, -2):
            _floor(world, protected, footprints, f, x, z, LIGHT_BLUE_CONCRETE)

    # Three biobeds with blue pillows, plus wall monitors aligned with each bed.
    for bx in (46, 50, 54):
        place(world, protected, bx, f + 1, -12, BLUE_CONCRETE)
        place(world, protected, bx, f + 1, -11, WHITE)
        place(world, protected, bx, f + 1, -10, WHITE)
        place(world, protected, bx, f + 2, -14, SEA)
        place(world, protected, bx, f + 3, -14, BLACK)

    # Chief medical console on the +X wall (X = 56, Z -9..-5).
    for z in range(-9, -4):
        place(world, protected, 56, f + 1, z, GRAY)
    console_displays = {
        -9: LIGHT_BLUE,
        -8: SEA,
        -7: BLACK,
        -6: SEA,
        -5: LIGHT_BLUE,
    }
    for z, state in console_displays.items():
        place(world, protected, 56, f + 2, z, state)

    # Supply cabinets along the -X wall (X = 44, Z -7..-4).
    for z in range(-7, -3):
        place(world, protected, 44, f + 1, z, WHITE)
        place(world, protected, 44, f + 2, z, LIGHT_GRAY)

    # Bright ceiling lights over the beds and aisle.
    drop_lights(
        world,
        protected,
        f,
        ((46, -6), (50, -6), (54, -6), (49, -11), (51, -11)),
        SEA,
    )
    drop_lights(world, protected, f, ((50, -4),), LIT)


# ---------------------------------------------------------------------------
# Crew quarters (sample, deck 50, starboard)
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

    # Blue central rug zone.
    for x in range(63, 70):
        for z in range(4, 9):
            _floor(world, protected, footprints, f, x, z, BLUE_CONCRETE)

    # Two 2-high bunk units on the far wall row (Z = 10).
    for start in (61, 69):
        for y in (f + 1, f + 2):
            place(world, protected, start, y, 10, IRON_BLOCK)
            place(world, protected, start + 1, y, 10, WHITE)
            place(world, protected, start + 2, y, 10, BLUE_CONCRETE)

    # Desk and terminal against the -X wall (X = 60, Z 4..7).
    for z in range(4, 8):
        place(world, protected, 60, f + 1, z, GRAY)
    place(world, protected, 60, f + 2, 4, BLACK)
    place(world, protected, 60, f + 2, 5, SEA)
    place(world, protected, 60, f + 2, 6, LIGHT_BLUE)
    place(world, protected, 60, f + 2, 7, BLACK)

    # Storage lockers against the +X wall (X = 72, Z 4..7).
    for z in range(4, 8):
        place(world, protected, 72, f + 1, z, LIGHT_GRAY)
        place(world, protected, 72, f + 2, z, LIGHT_GRAY)

    # Warm lit viewport panel on the far wall (Z = 11, X 65..67, Y 52).
    for x in range(65, 68):
        place(world, protected, x, f + 2, 11, LIT)

    # Warm ceiling drop lights.
    drop_lights(
        world,
        protected,
        f,
        ((64, 3), (70, 3), (66, 6), (68, 8)),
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
    paint_floor(world, protected, footprints, f, 20, 2, 29, 10, GRAY)
    build_wall_shell(
        world, protected, footprints, f, outer, dado=GRAY, wall=LIGHT_GRAY, trim=GRAY
    )
    cut_door_z(world, protected, footprints, f, 1, (24, 25))

    # Yellow hazard border just inside the wall ring.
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

    # Crate stacks on both sides, leaving the central aisle open.
    crate(20, 5, 2, 2, 2, GRAY, LIGHT_GRAY)
    crate(20, 8, 2, 2, 2, LIGHT_GRAY, GRAY)
    crate(28, 4, 2, 2, 2, IRON_BLOCK, GRAY)
    crate(28, 8, 2, 2, 1, GRAY, LIGHT_GRAY)

    # Long container across the back, 4 wide x 1 deep x 2 high.
    for x in range(23, 27):
        for dy in (1, 2):
            state = Y if dy == 2 else IRON_BLOCK
            place(world, protected, x, f + dy, 9, state)

    # Industrial ceiling drop lights.
    drop_lights(
        world,
        protected,
        f,
        ((22, 4), (27, 4), (22, 8), (27, 8), (24, 6), (25, 6)),
        SEA,
    )


# ---------------------------------------------------------------------------
# Ready room (deck 58, port: captain's office / briefing nook)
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

    # Bookshelf panels on the far wall (Z = -11), two columns high.
    for x in (64, 65, 66, 70, 71, 72):
        place(world, protected, x, f + 1, -11, BOOKSHELF)
        place(world, protected, x, f + 2, -11, BOOKSHELF)

    # Center viewport/display panel X 67..69: blue/sea frame with warm lit top.
    place(world, protected, 67, f + 1, -11, BLUE)
    place(world, protected, 68, f + 1, -11, SEA)
    place(world, protected, 69, f + 1, -11, BLUE)
    for x in range(67, 70):
        place(world, protected, x, f + 2, -11, LIT)

    # Desk and terminal at Z = -8.
    for x in (66, 68):
        place(world, protected, x, f + 1, -8, GRAY)
    place(world, protected, 67, f + 1, -8, QUARTZ)
    place(world, protected, 67, f + 2, -8, SEA)
    place(world, protected, 66, f + 2, -8, LIGHT_BLUE)
    place(world, protected, 68, f + 2, -8, LIGHT_BLUE)

    # Captain's chair at Z = -9.
    place(world, protected, 67, f + 1, -9, BLUE_CONCRETE)
    place(world, protected, 67, f + 2, -9, BLUE_CONCRETE)

    # Couch along the +X wall (X = 73, Z -7..-5).
    for z in range(-7, -4):
        place(world, protected, 73, f + 1, z, BLUE_CONCRETE)
        place(world, protected, 73, f + 2, z, BLUE_CONCRETE)

    # Warm ceiling drop lights.
    drop_lights(
        world,
        protected,
        f,
        ((65, -6), (71, -6), (68, -5), (68, -9)),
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

    # Blue central zone under the table (side aisles X = 64 and 76 stay light gray).
    for x in range(66, 75):
        for z in range(5, 10):
            _floor(world, protected, footprints, f, x, z, BLUE_CONCRETE)

    # 9x3 conference table at Y = 59: gray border, quartz inner row with display strip.
    for x in range(66, 75):
        for z in range(6, 9):
            border = x in (66, 74) or z in (6, 8)
            if border:
                state = GRAY
            elif x in (67, 73):
                state = QUARTZ
            elif x in (68, 72):
                state = LIGHT_BLUE
            else:
                state = SEA
            place(world, protected, x, f + 1, z, state)

    # Ten chairs: four per long side plus one at each end.
    for z in (5, 9):
        for x in (67, 69, 71, 73):
            place(world, protected, x, f + 1, z, BLUE_CONCRETE)
    place(world, protected, 65, f + 1, 7, BLUE_CONCRETE)
    place(world, protected, 75, f + 1, 7, BLUE_CONCRETE)

    # Large lit wall display on the far wall (Z = 13, X 66..74, Y 60..61).
    for x in range(66, 75):
        place(world, protected, x, f + 3, 13, BLACK)
    place(world, protected, 66, f + 2, 13, BLACK)
    place(world, protected, 74, f + 2, 13, BLACK)
    for x in (67, 68, 72, 73):
        place(world, protected, x, f + 2, 13, LIGHT_BLUE)
    for x in (69, 70, 71):
        place(world, protected, x, f + 2, 13, SEA)

    # Ceiling drop lights: warm corners, sea lantern over the table.
    drop_lights(
        world,
        protected,
        f,
        ((67, 3), (73, 3), (67, 11), (73, 11)),
        LIT,
    )
    drop_lights(world, protected, f, ((70, 7),), SEA)


# ---------------------------------------------------------------------------
# Main engineering (decks 18 + 22, starboard)
# ---------------------------------------------------------------------------
def build_engineering(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f_low, f_high = 18, 22
    x0, z0, x1, z1 = 18, 1, 26, 11
    ix0, iz0, ix1, iz1 = 19, 2, 25, 10
    core_x = range(21, 24)
    core_z = range(5, 8)
    void_x = range(21, 24)
    void_z = range(4, 9)

    # Lower floor: gray deck with a 5x5 hazard ring around the core.
    paint_floor(world, protected, footprints, f_low, ix0, iz0, ix1, iz1, GRAY)
    for x in range(20, 25):
        for z in range(4, 9):
            if x in (20, 24) or z in (4, 8):
                state = Y if (x + z) % 2 == 0 else BLACK
                _floor(world, protected, footprints, f_low, x, z, state)

    # Upper deck slab: open the void around the core and surface the catwalk ring.
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            key = (x, 22, z)
            if key in protected:
                continue
            in_void = x in void_x and z in void_z
            in_core = x in core_x and z in core_z
            if in_void and not in_core:
                world.set_block(x, 22, z, AIR)
            elif not in_void:
                world.set_block(x, 22, z, IRON_BLOCK)

    # Continuous two-deck wall ring (Y 19..25) except the shaft corner (18, *, 1).
    wall_plan = {
        19: GRAY,
        20: WHITE,
        21: LIGHT_GRAY,
        22: GRAY,
        23: GRAY,
        24: WHITE,
        25: LIGHT_GRAY,
    }
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
                continue
            if (x, z) == (18, 1):
                continue
            if (x, z) not in footprints[f_low]:
                continue
            for y, state in wall_plan.items():
                key = (x, y, z)
                if key in protected:
                    continue
                world.set_block(x, y, z, state)

    # Warp core: 3x3 column spanning Y 19..25 (sea lantern core, blue glass faces, iron frame).
    for y in range(19, 26):
        for x in core_x:
            for z in core_z:
                if x == 22 and z == 6:
                    state = SEA
                elif (x == 22 and z in (5, 7)) or (z == 6 and x in (21, 23)):
                    state = LIGHT_BLUE
                else:
                    state = IRON_BLOCK
                place(world, protected, x, y, z, state)

    # Glass railing at Y = 23 along the inner border of the catwalk ring.
    for z in range(4, 9):
        place(world, protected, 20, 23, z, LIGHT_BLUE)
        place(world, protected, 24, 23, z, LIGHT_BLUE)
    for x in range(21, 24):
        place(world, protected, x, 23, 3, LIGHT_BLUE)
        place(world, protected, x, 23, 9, LIGHT_BLUE)

    # Lower console bank against the Z = 10 wall (X 20..24).
    for x in range(20, 25):
        place(world, protected, x, 19, 10, GRAY)
    for x, state in {
        20: LIGHT_BLUE,
        21: BLACK,
        22: SEA,
        23: BLACK,
        24: LIGHT_BLUE,
    }.items():
        place(world, protected, x, 20, 10, state)

    # Upper wall display panels inset on the far wall (Z = 11, X 20..24, Y 23..24).
    for x in range(20, 25):
        place(world, protected, x, 24, 11, BLACK)
    for x, state in {
        20: BLACK,
        21: LIGHT_BLUE,
        22: SEA,
        23: LIGHT_BLUE,
        24: BLACK,
    }.items():
        place(world, protected, x, 23, 11, state)

    # Inset wall sconces on both side walls (X = 18 and X = 26, Z = 6).
    for x in (18, 26):
        for y in (20, 24):
            place(world, protected, x, y, 6, SEA)

    # Doors on both deck levels (Z = 1, X 21..22).
    cut_door_z(world, protected, footprints, f_low, 1, (21, 22))
    cut_door_z(world, protected, footprints, f_high, 1, (21, 22))

    # Ceiling drop lights on both levels over the outer walkable ring.
    drop_lights(
        world,
        protected,
        f_low,
        ((19, 2), (25, 2), (19, 10), (25, 10), (21, 2), (23, 2)),
        SEA,
    )
    drop_lights(
        world,
        protected,
        f_high,
        ((19, 2), (25, 2), (19, 10), (25, 10), (22, 2), (22, 10)),
        SEA,
    )


# ---------------------------------------------------------------------------
# Shuttlebay (decks 14 + 18, stern; two-deck-high hangar)
# ---------------------------------------------------------------------------
def build_shuttlebay(
    world: World,
    protected: set[tuple[int, int, int]],
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> None:
    f = 14
    x0, z0, x1, z1 = -53, -8, -37, 8
    ix0, iz0, ix1, iz1 = -52, -7, -38, 7

    # Hangar floor: light gray deck, darker landing pad with a yellow border.
    paint_floor(world, protected, footprints, f, ix0, iz0, ix1, iz1, LIGHT_GRAY)
    for x in range(-51, -40):
        for z in range(-6, 7):
            border = x in (-51, -41) or z in (-6, 6)
            _floor(world, protected, footprints, f, x, z, Y if border else GRAY)

    # Open the two-deck hangar volume (remove the deck-18 slab inside the bay).
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            for y in range(15, 22):
                if (x, y, z) not in protected:
                    world.set_block(x, y, z, AIR)

    # Perimeter walls: gray dado, white/light gray upper, hazard band, dark trim.
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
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

    # Doorway through the +X wall (X = -37, Z 2..3, Y 15..16) from the branch corridor.
    cut_door_x(world, protected, footprints, f, -37, (2, 3))

    # Shuttlecraft mockup, nose toward +X, sitting on the pad.
    # Main body.
    for x in range(-49, -42):
        for z in range(-2, 3):
            place(world, protected, x, 16, z, GRAY)
            place(world, protected, x, 17, z, WHITE)
            place(world, protected, x, 18, z, WHITE)
    # Tapered nose with light-blue windshield.
    for z in range(-1, 2):
        place(world, protected, -42, 17, z, WHITE)
        place(world, protected, -42, 18, z, LIGHT_BLUE)
    # Side windows.
    for x in (-47, -46, -45):
        place(world, protected, x, 18, 2, LIGHT_BLUE)
        place(world, protected, x, 18, -2, LIGHT_BLUE)
    # Rear glow (impulse/exhaust).
    for z in (-1, 0, 1):
        place(world, protected, -50, 17, z, SEA)
    # Side pods with blue/sea accents and pylons.
    for side in (-4, 4):
        for x in range(-47, -43):
            place(world, protected, x, 17, side, LIGHT_GRAY)
        for x, state in zip(range(-47, -43), (LIGHT_GRAY, BLUE, BLUE, LIGHT_GRAY)):
            place(world, protected, x, 18, side, state)
        place(world, protected, -44, 17, side, SEA)
    for x in (-46, -45):
        place(world, protected, x, 17, 3, GRAY)
        place(world, protected, x, 17, -3, GRAY)
    # Landing skids under the belly on both sides.
    for x in (-47, -46, -45, -44):
        place(world, protected, x, 15, 2, GRAY)
        place(world, protected, x, 15, -2, GRAY)

    # Ceiling drop lights in the top hangar layer (Y = 21).
    drop_lights(
        world,
        protected,
        18,
        ((-49, -4), (-49, 0), (-49, 4), (-44, -4), (-44, 0), (-44, 4), (-39, -4), (-39, 0), (-39, 4)),
        SEA,
    )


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
    """Build the M4 world and return it with its layout context."""
    world, protected, footprints, corridors = build_interior_context(
        params, name=name
    )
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
    return world, protected, footprints, corridors


def build_rooms(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> World:
    """Build the M4 world: M3 interior plus the rough signature rooms."""
    world, _protected, _footprints, _corridors = build_rooms_context(
        params, name=name
    )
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
    "GOLD_BLOCK",
    "IRON_BLOCK",
    "LIGHT_BLUE_CONCRETE",
    "RED_CONCRETE",
    "ROOMS",
    "ROOMS_PALETTE",
    "RoomSpec",
    "build_aft_corridor",
    "build_bridge",
    "build_cargo_bay",
    "build_conference_room",
    "build_crew_quarters",
    "build_engineering",
    "build_ready_room",
    "build_rooms",
    "build_rooms_context",
    "build_shuttlebay",
    "build_sickbay",
    "build_transporter",
]
