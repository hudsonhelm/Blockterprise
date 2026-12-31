"""M3 interior pass for USS Enterprise NCC-1701-A (Constitution refit).

Starts from the M2 exterior world and carves the game-friendly **4-block deck
grid** inside the primary hull (saucer), secondary (engineering) hull and the
dorsal neck, keeping every M2 exterior surface block untouched.

What this pass builds
---------------------
* **Deck shells** on every grid level ``Y = 2, 6, ..., 62`` (16 decks): each
  deck has a 1-block floor slab at ``Y = f``, 3 clear blocks ``f+1..f+3`` and
  the next slab / hull cap at ``f+4``.  Floor and ceiling blocks are only
  placed where the original M2 block is not part of the exterior skin.
* **Corridors** on every deck: a 2-wide (``Z = -1..0``) marked spine from each
  turbolift stop doorway extending into the deck shell, with ``gray_concrete``
  flooring (where not exterior skin) and ``sea_lantern`` ceiling lights every
  four blocks.  Because a ceiling light sits in the deck slab, wherever two
  decks' corridors stack (e.g. deck 50 over deck 46) the same ``sea_lantern``
  tile doubles as a lit floor tile of the deck above.
* **Two vertical turbolift shafts** with 2x2 clear interiors, sealed 1-block
  walls, door openings, lit lintels and yellow stop frames at every deck they
  serve:
    - *Trunk shaft* (secondary hull -> neck -> saucer rim): interior
      ``X 16..17, Z -1..0``, door on the +X wall, 13 stops (floors 2..50).
    - *Saucer / bridge shaft* (central saucer to bridge deck): interior
      ``X 81..82, Z -1..0``, door on the -X wall, 6 stops (floors 42..62).

Nothing is added outside the M2 occupied volume: every changed coordinate is
an existing M2 block (interior blocks become air or interior deck/shaft
blocks).  All exposed M2 surface blocks and hidden glow/glass blocks are
protected and verified unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass

from .exterior import (
    AIR as _EXTERIOR_AIR,
    BLUE,
    GRAY,
    LIGHT_BLUE,
    LIGHT_GRAY,
    LIME,
    ORANGE,
    QUARTZ,
    RED,
    SEA,
    LIT,
    WHITE,
    NEIGHBORS,
    build_exterior,
)
from .ship import (
    DEFAULT,
    X_MAX,
    X_MIN,
    Y_MAX,
    Y_MIN,
    Z_MAX,
    Z_MIN,
    SilhouetteParams,
    build_silhouette_parts,
)
from .world import World

AIR = _EXTERIOR_AIR

# ---------------------------------------------------------------------------
# Interior palette (vanilla Java 26.4.1, no block entities)
# ---------------------------------------------------------------------------
DECK_FLOOR = QUARTZ  # smooth_quartz slabs: floor of every deck / ceiling below
CORRIDOR_FLOOR = GRAY  # gray_concrete marked corridor paths
SHAFT_WALL = LIGHT_GRAY  # light_gray_concrete sealed shaft walls
SHAFT_CAP = GRAY  # gray_concrete shaft top cap
STOP_MARKER = "minecraft:yellow_concrete"  # door jamb + threshold stop markers
STOP_LIGHT = SEA  # sea_lantern door lintel marker
CORRIDOR_LIGHT = LIT  # pearlescent froglight ceiling light (brighter in renders)

INTERIOR_PALETTE = frozenset(
    {
        DECK_FLOOR,
        CORRIDOR_FLOOR,
        SHAFT_WALL,
        SHAFT_CAP,
        STOP_MARKER,
        STOP_LIGHT,
        CORRIDOR_LIGHT,
    }
)

# M2 decorative blocks (glass / glow) are never carved even when hidden behind
# an exterior pane (sea_lantern backing behind grilles, bussards, impulse vents).
_GLOW_STATES = frozenset({SEA, LIT, BLUE, LIGHT_BLUE, RED, ORANGE, LIME})

# M1 part labels we hollow into decks.  Nacelles and pylons stay solid in v1;
# bridge/lower domes become the bridge deck shell (floor 62) / lower cap.
CARVE_PARTS = frozenset({"saucer", "hull", "neck", "bridge"})

# Global deck grid: floor-slab Y levels, floor-to-floor 4 blocks.
DECK_LEVELS: tuple[int, ...] = tuple(range(2, 63, 4))  # 2, 6, ..., 62 (16 decks)
DECK_SPACING = 4
CLEAR_HEIGHT = 3
BRIDGE_FLOOR = DECK_LEVELS[-1]


def deck_number(floor: int) -> int:
    """Return the sequential deck number (1 at the bottom) for a grid floor."""
    if floor not in DECK_LEVELS:
        raise ValueError(f"floor {floor} is not on the deck grid {DECK_LEVELS}")
    return DECK_LEVELS.index(floor) + 1


def deck_label(floor: int) -> str:
    """User-facing label: ``Deck 1``..``Deck 15`` and ``Bridge`` for the top."""
    if floor not in DECK_LEVELS:
        raise ValueError(f"floor {floor} is not on the deck grid {DECK_LEVELS}")
    if floor == BRIDGE_FLOOR:
        return "Bridge"
    return f"Deck {deck_number(floor)}"


def deck_short_label(floor: int) -> str:
    """Compact floor-mark text: sequential digits, ``BR`` for the bridge."""
    if floor not in DECK_LEVELS:
        raise ValueError(f"floor {floor} is not on the deck grid {DECK_LEVELS}")
    if floor == BRIDGE_FLOOR:
        return "BR"
    return str(deck_number(floor))

# The two corridors run along X in the two central rows Z = -1 and Z = 0.
CORRIDOR_Z = (-1, 0)


@dataclass(frozen=True)
class Shaft:
    """One vertical turbolift shaft on the global deck grid."""

    name: str
    x0: int  # min X of the 2x2 interior
    z0: int  # min Z of the 2x2 interior
    door_side: int  # +1: door in +X wall; -1: door in -X wall
    first_floor: int
    last_floor: int

    @property
    def stops(self) -> tuple[int, ...]:
        return tuple(range(self.first_floor, self.last_floor + 1, DECK_SPACING))

    @property
    def first_air_y(self) -> int:
        return self.first_floor + 1

    @property
    def last_air_y(self) -> int:
        return self.last_floor + CLEAR_HEIGHT

    @property
    def cap_y(self) -> int:
        return self.last_floor + DECK_SPACING

    @property
    def door_wall_x(self) -> int:
        return self.x0 + 2 if self.door_side > 0 else self.x0 - 1

    @property
    def threshold_x(self) -> int:
        return self.door_wall_x + self.door_side

    def interior_cells(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (x, z) for x in (self.x0, self.x0 + 1) for z in (self.z0, self.z0 + 1)
        )

    def wall_cells(self) -> tuple[tuple[int, int], ...]:
        inner = set(self.interior_cells())
        return tuple(
            (x, z)
            for x in range(self.x0 - 1, self.x0 + 3)
            for z in range(self.z0 - 1, self.z0 + 3)
            if (x, z) not in inner
        )

    def door_cells(self, floor: int) -> tuple[tuple[int, int, int], ...]:
        """2 wide x 2 high doorway through the door wall at deck ``floor``."""
        return tuple(
            (self.door_wall_x, floor + dy, z)
            for z in (self.z0, self.z0 + 1)
            for dy in (1, 2)
        )

    def lintel_cells(self, floor: int) -> tuple[tuple[int, int, int], ...]:
        """Lit lintel row (y = floor + 3) above the doorway."""
        return tuple(
            (self.door_wall_x, floor + CLEAR_HEIGHT, z)
            for z in (self.z0, self.z0 + 1)
        )

    def jamb_cells(self, floor: int) -> tuple[tuple[int, int, int], ...]:
        """Yellow marker columns on both sides of the doorway."""
        return tuple(
            (self.door_wall_x, floor + dy, z)
            for z in (self.z0 - 1, self.z0 + 2)
            for dy in (1, 2)
        )

    def threshold_cells(self) -> tuple[tuple[int, int], ...]:
        """Floor cells just outside the doorway (stop marker on the deck)."""
        return tuple((self.threshold_x, z) for z in (self.z0, self.z0 + 1))


# Trunk shaft: secondary hull decks 2..30, neck decks 34..38, saucer/neck 42..50.
SHAFT_TRUNK = Shaft("trunk", x0=16, z0=-1, door_side=1, first_floor=2, last_floor=50)
# Central saucer shaft up to the bridge deck shell (floor 62).
SHAFT_SAUCER = Shaft("saucer", x0=81, z0=-1, door_side=-1, first_floor=42, last_floor=62)
SHAFTS: tuple[Shaft, ...] = (SHAFT_TRUNK, SHAFT_SAUCER)


def compute_protected(m2_blocks: dict[tuple[int, int, int], str]) -> set[tuple[int, int, int]]:
    """M2 blocks that must stay byte-for-byte identical in M3.

    Every exposed M2 block (at least one air neighbour) is exterior skin; all
    glass/froglight/sea_lantern blocks are decorative even when hidden one block
    behind an exterior pane.
    """
    protected: set[tuple[int, int, int]] = {
        key for key, _state in m2_blocks.items() if _state in _GLOW_STATES
    }
    for (x, y, z) in m2_blocks:
        for dx, dy, dz in NEIGHBORS:
            if (x + dx, y + dy, z + dz) not in m2_blocks:
                protected.add((x, y, z))
                break
    return protected


def compute_deck_footprints(
    m2_blocks: dict[tuple[int, int, int], str],
    parts: dict[tuple[int, int, int], str],
    protected: set[tuple[int, int, int]],
) -> dict[int, frozenset[tuple[int, int]]]:
    """Return the carved ``(x, z)`` cells for every deck floor level.

    A column belongs to deck ``f`` when the original M2 solid spans all five
    layers ``f..f+4`` in carvable parts (saucer/hull/neck/bridge), and the three
    clear layers ``f+1..f+3`` are not exterior skin or decorative glow blocks.
    """
    footprints: dict[int, frozenset[tuple[int, int]]] = {}
    for f in DECK_LEVELS:
        cells: list[tuple[int, int]] = []
        for x in range(X_MIN, X_MAX + 1):
            for z in range(Z_MIN, Z_MAX + 1):
                ok = True
                for y in range(f, f + DECK_SPACING + 1):
                    if (x, y, z) not in m2_blocks or parts.get((x, y, z)) not in CARVE_PARTS:
                        ok = False
                        break
                if not ok:
                    continue
                if any((x, y, z) in protected for y in (f + 1, f + 2, f + 3)):
                    continue
                cells.append((x, z))
        footprints[f] = frozenset(cells)
    return footprints


def compute_corridors(
    footprints: dict[int, frozenset[tuple[int, int]]],
) -> dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]]:
    """Return ``{floor: (corridor_floor_cells, ceiling_light_cells)}``.

    Corridors are 2-wide X-aligned segments (``Z = -1, 0``) from every shaft
    stop door threshold out across the connected footprint run.  When both
    shafts serve the same deck in one connected run (deck 50), the corridor
    connects the two thresholds.  Ceiling lights sit every four blocks along
    each segment, alternating between the two centre rows.
    """
    layout: dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]] = {}
    for f, cells in footprints.items():
        row = [
            x
            for x in range(X_MIN, X_MAX + 1)
            if all((x, z) in cells for z in CORRIDOR_Z)
        ]
        runs: list[list[int]] = []
        run_of: dict[int, tuple[int, int]] = {}
        for x in row:
            if runs and x == runs[-1][1] + 1:
                runs[-1][1] = x
            else:
                runs.append([x, x])
        for a, b in runs:
            for x in range(a, b + 1):
                run_of[x] = (a, b)

        floor_cells: set[tuple[int, int]] = set()
        light_cells: set[tuple[int, int, int]] = set()
        for shaft in SHAFTS:
            if f not in shaft.stops:
                continue
            thr = shaft.threshold_x
            if thr not in run_of:
                continue
            run_a, run_b = run_of[thr]
            if shaft.door_side > 0:
                lo, hi = thr, run_b
                for other in SHAFTS:
                    if other is shaft or f not in other.stops:
                        continue
                    other_thr = other.threshold_x
                    if other_thr in run_of and run_of[other_thr] == (run_a, run_b):
                        if other_thr > lo:
                            hi = min(hi, other_thr)
            else:
                lo, hi = run_a, thr
                for other in SHAFTS:
                    if other is shaft or f not in other.stops:
                        continue
                    other_thr = other.threshold_x
                    if other_thr in run_of and run_of[other_thr] == (run_a, run_b):
                        if other_thr < hi:
                            lo = max(lo, other_thr)
            for x in range(lo, hi + 1):
                for z in CORRIDOR_Z:
                    floor_cells.add((x, z))
            for index, x in enumerate(range(lo, hi + 1)):
                if index % 2 == 0:
                    if index % 4 == 2:
                        z = CORRIDOR_Z[0] if (index // 4) % 2 == 0 else CORRIDOR_Z[1]
                    else:
                        z = CORRIDOR_Z[1] if (index // 4) % 2 == 0 else CORRIDOR_Z[0]
                    light_cells.add((x, f + DECK_SPACING, z))
        layout[f] = (frozenset(floor_cells), frozenset(light_cells))
    return layout



def corridor_wall_cells(
    footprints: dict[int, frozenset[tuple[int, int]]],
    corridors: dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
) -> dict[int, set[tuple[int, int]]]:
    """Side-wall and end-cap (x, z) cells for each deck's 2-wide corridor."""
    walls: dict[int, set[tuple[int, int]]] = {}
    door_cells = {
        (x, y, z) for shaft in SHAFTS for f in shaft.stops for (x, y, z) in shaft.door_cells(f)
    }
    for f, (floor_cells, _lights) in corridors.items():
        cells = footprints[f]
        wall: set[tuple[int, int]] = set()
        if f == 62:  # bridge deck is a room, not a walled corridor
            walls[f] = wall
            continue
        for x, z in floor_cells:
            for wz in (-2, 1):
                if (x, wz) in cells:
                    wall.add((x, wz))
        if floor_cells:
            xs = [x for x, _z in floor_cells]
            lo, hi = min(xs), max(xs)
            for ex in (lo - 1, hi + 1):
                for z in CORRIDOR_Z:
                    if (ex, z) in cells and not any(
                        (ex, f + dy, z) in door_cells for dy in (1, 2, 3)
                    ):
                        wall.add((ex, z))
        walls[f] = wall
    return walls

def _build_shaft(world: World, shaft: Shaft, protected: set[tuple[int, int, int]]) -> None:
    inner = shaft.interior_cells()
    wall = shaft.wall_cells()
    first_air = shaft.first_air_y
    last_air = shaft.last_air_y

    # Close the shaft bottom at its first stop (unless that is protected skin).
    for x, z in inner:
        if (x, shaft.first_floor, z) not in protected:
            world.set_block(x, shaft.first_floor, z, STOP_MARKER)

    # Carve the continuous 2x2 air column and build the sealed wall ring.
    for y in range(shaft.first_floor, last_air + 1):
        if y >= first_air:
            for x, z in inner:
                world.set_block(x, y, z, AIR)
        for x, z in wall:
            if (x, y, z) not in protected:
                world.set_block(x, y, z, SHAFT_WALL)

    # Solid cap above the top stop.
    for x, z in inner:
        if (x, shaft.cap_y, z) not in protected:
            world.set_block(x, shaft.cap_y, z, SHAFT_CAP)

    # Doorways, lit lintels and yellow stop frames at every served deck.
    for f in shaft.stops:
        for x, y, z in shaft.door_cells(f):
            world.set_block(x, y, z, AIR)
        for x, y, z in shaft.lintel_cells(f):
            if (x, y, z) not in protected:
                world.set_block(x, y, z, STOP_LIGHT)
        for x, y, z in shaft.jamb_cells(f):
            if (x, y, z) not in protected:
                world.set_block(x, y, z, STOP_MARKER)
        for x, z in shaft.threshold_cells():
            if (x, f, z) not in protected:
                world.set_block(x, f, z, STOP_MARKER)


def build_shafts(world: World, protected: set[tuple[int, int, int]]) -> None:
    """(Re)build both turbolift shafts, stopping rooms from overwriting them."""
    for shaft in SHAFTS:
        _build_shaft(world, shaft, protected)


def build_interior_context(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> tuple[
    World,
    set[tuple[int, int, int]],
    dict[int, frozenset[tuple[int, int]]],
    dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
]:
    """Build the M3 world and return it with the M3 layout context.

    Returns ``(world, protected, footprints, corridors)`` so later passes
    (M4 rooms) can reuse the M2 surface protection set, deck footprints and
    corridor layout without rebuilding or re-deriving them.
    """
    p = params or DEFAULT
    world = build_exterior(p, name=name)
    m2_blocks = dict(world.blocks)
    _m1_world, parts = build_silhouette_parts(p, name=name)

    protected = compute_protected(m2_blocks)
    footprints = compute_deck_footprints(m2_blocks, parts, protected)
    corridors = compute_corridors(footprints)

    # 1. Carve every deck shell: 3 clear blocks above the floor slab, interior
    #    deck slab blocks at f (floor) and f+4 (ceiling / next deck floor).
    for f, cells in footprints.items():
        for x, z in cells:
            for y in (f + 1, f + 2, f + 3):
                world.set_block(x, y, z, AIR)
            if (x, f, z) not in protected:
                world.set_block(x, f, z, DECK_FLOOR)
            if (x, f + DECK_SPACING, z) not in protected:
                world.set_block(x, f + DECK_SPACING, z, DECK_FLOOR)

    # 2. Mark corridors: first every gray_concrete floor strip, then the
    #    sea_lantern ceiling lights (a ceiling block is also the floor of the
    #    deck above, so lights must win over a corridor floor on that slab).
    for f, (floor_cells, _light_cells) in corridors.items():
        for x, z in floor_cells:
            if (x, f, z) not in protected:
                world.set_block(x, f, z, CORRIDOR_FLOOR)
    for _f, (_floor_cells, light_cells) in corridors.items():
        for x, y, z in light_cells:
            key = (x, y, z)
            if key in world.blocks and key not in protected:
                world.set_block(x, y, z, CORRIDOR_LIGHT)

    # 2b. Turn each corridor strip into a proper walled corridor.  Room walls
    #     and doorways built by the M4 pass later cut their own openings.
    walls = corridor_wall_cells(footprints, corridors)
    for f, wall_cells in walls.items():
        for x, z in wall_cells:
            for dy, state in ((1, GRAY), (2, WHITE), (3, LIGHT_GRAY)):
                key = (x, f + dy, z)
                if key in protected or key not in m2_blocks:
                    continue
                world.set_block(*key, state)

    # 3. Build the two vertical turbolift shafts (doors/markers on top).
    for shaft in SHAFTS:
        _build_shaft(world, shaft, protected)

    return world, protected, footprints, corridors


def build_interior(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> World:
    """Build the M3 world: M2 exterior shell + deck shells, corridors, shafts."""
    world, _protected, _footprints, _corridors = build_interior_context(
        params, name=name
    )
    return world


__all__ = [
    "AIR",
    "BRIDGE_FLOOR",
    "CARVE_PARTS",
    "CLEAR_HEIGHT",
    "CORRIDOR_FLOOR",
    "CORRIDOR_LIGHT",
    "CORRIDOR_Z",
    "DECK_FLOOR",
    "DECK_LEVELS",
    "DECK_SPACING",
    "deck_label",
    "deck_number",
    "deck_short_label",
    "INTERIOR_PALETTE",
    "SHAFTS",
    "SHAFT_CAP",
    "SHAFT_SAUCER",
    "SHAFT_TRUNK",
    "SHAFT_WALL",
    "STOP_LIGHT",
    "STOP_MARKER",
    "Shaft",
    "build_interior",
    "build_interior_context",
    "build_shafts",
    "compute_corridors",
    "corridor_wall_cells",
    "compute_deck_footprints",
    "compute_protected",
]
