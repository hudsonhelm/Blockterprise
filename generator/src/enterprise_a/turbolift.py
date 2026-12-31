"""M5 turbolift geometry pass (Option A: teleport to an aligned static car).

Every M3/M4 turbolift stop gets a sealed static car on its own deck: a solid
car floor inside the 2x2 shaft, two closed iron doors across the 2x2 doorway,
a flush car light on the wall opposite the door, an exterior call button
beside the doorway and an in-car deck-selector button on the car wall.

All locations are derived from the shared :data:`enterprise_a.interior.SHAFTS`
table.  The datapack generator (:mod:`enterprise_a.datapack`) consumes this
same table, :data:`STOPS` and the resolved :class:`TurboliftLayout`, so
changing the shaft/stop definitions and regenerating updates the shaft carving,
floor numbers, buttons, doors and datapack coordinates together.
"""

from __future__ import annotations

from dataclasses import dataclass

from .exterior import AIR, LIT
from .interior import SHAFTS, Shaft, deck_label
from .rooms import BUTTON_WALL, IRON_BLOCK, build_rooms_context
from .ship import SilhouetteParams
from .world import World

CAR_FLOOR = IRON_BLOCK
CAR_LIGHT = LIT
DOOR_FACING = "east"

# Oak wall buttons: the selector uses the existing north-facing M4 state;
# call buttons mount on the opposite corridor wall and face south.
BUTTON_NORTH_OFF = BUTTON_WALL
BUTTON_SOUTH_OFF = "minecraft:oak_button[face=wall,facing=south,powered=false]"
BUTTON_QUERY_ON = "minecraft:oak_button[powered=true]"
BUTTON_QUERY_OFF = "minecraft:oak_button[powered=false]"


def button_state(facing: str, *, powered: bool = False) -> str:
    power = "true" if powered else "false"
    return f"minecraft:oak_button[face=wall,facing={facing},powered={power}]"


def door_state(half: str, hinge: str, *, open: bool = False) -> str:
    return (
        f"minecraft:iron_door[facing={DOOR_FACING},half={half},"
        f"hinge={hinge},open={'true' if open else 'false'},powered=false]"
    )


DOOR_STATES = frozenset(
    {
        door_state(half, hinge)
        for half in ("lower", "upper")
        for hinge in ("left", "right")
    }
)
# Runtime check used by tick_doors: keep the real door block and only test its
# open state (a newly pressed button can temporarily set powered=true too).
DOOR_OPEN_QUERY = "minecraft:iron_door[open=true]"
# The south-facing call-button state is new in M5; selector buttons reuse the
# existing north-facing M4 wall-button state.
M5_STATES = DOOR_STATES | {BUTTON_SOUTH_OFF}


@dataclass(frozen=True)
class Stop:
    """One served deck in one shaft, with stable datapack stop id."""

    id: int
    shaft: Shaft
    floor: int

    @property
    def shaft_name(self) -> str:
        return self.shaft.name

    @property
    def label(self) -> str:
        return f"{self.shaft.name} {deck_label(self.floor)}"

    @property
    def car_center(self) -> tuple[float, float, float]:
        return (
            float(self.shaft.x0 + 1),
            float(self.floor + 1),
            float(self.shaft.z0 + 1),
        )

    @property
    def car_spawn(self) -> tuple[float, float, float]:
        # Centre of the z0 interior cell; feet rest on the car floor top.
        return (
            float(self.shaft.x0) + 0.5,
            float(self.floor + 1),
            float(self.shaft.z0) + 0.5,
        )

    @property
    def indicator_pos(self) -> tuple[float, float, float]:
        cx, _cy, cz = self.car_center
        return (cx, float(self.floor) + 2.55, cz)

    def floor_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(
            (x, self.floor, z) for x, z in self.shaft.interior_cells()
        )

    def headroom_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(
            (x, self.floor + dy, z)
            for x, z in self.shaft.interior_cells()
            for dy in (1, 2, 3)
        )

    def door_states(
        self, *, open: bool = False
    ) -> tuple[tuple[tuple[int, int, int], str], ...]:
        states: list[tuple[tuple[int, int, int], str]] = []
        for z in (self.shaft.z0, self.shaft.z0 + 1):
            hinge = "left" if z == self.shaft.z0 else "right"
            for dy, half in ((1, "lower"), (2, "upper")):
                states.append(
                    (
                        (self.shaft.door_wall_x, self.floor + dy, z),
                        door_state(half, hinge, open=open),
                    )
                )
        return tuple(states)

    @property
    def open_door_check_state(self) -> str:
        for cell, state in self.door_states(open=True):
            if cell == self.door_check_cell:
                return state
        raise AssertionError(f"no lower open door state for {self.label}")

    @property
    def door_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(cell for cell, _state in self.door_states())

    @property
    def door_lower_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(
            cell for cell, state in self.door_states() if "half=lower" in state
        )

    @property
    def door_check_cell(self) -> tuple[int, int, int]:
        return self.door_lower_cells[0]

    @property
    def light_cell(self) -> tuple[int, int, int]:
        wall_x = (
            self.shaft.x0 - 1
            if self.shaft.door_side > 0
            else self.shaft.x0 + 2
        )
        return (wall_x, self.floor + 2, self.shaft.z0)


@dataclass(frozen=True)
class ButtonSpec:
    """One validated wall-button placement (cell + facing)."""

    cell: tuple[int, int, int]
    facing: str

    @property
    def state(self) -> str:
        return button_state(self.facing)

    @property
    def on_state(self) -> str:
        return button_state(self.facing, powered=True)

    @property
    def support_cell(self) -> tuple[int, int, int]:
        dx, dz = _support_offset(self.facing)
        x, y, z = self.cell
        return (x + dx, y, z + dz)


@dataclass(frozen=True)
class TurboliftLayout:
    """Resolved button positions per stop id."""

    call: dict[int, ButtonSpec]
    selector: dict[int, ButtonSpec]


def _support_offset(facing: str) -> tuple[int, int]:
    # A wall button faces away from its supporting wall block.
    return {
        "north": (0, 1),
        "south": (0, -1),
        "east": (-1, 0),
        "west": (1, 0),
    }[facing]


def _build_stops() -> tuple[Stop, ...]:
    stops: list[Stop] = []
    next_id = 1
    for shaft in SHAFTS:
        for floor in shaft.stops:
            stops.append(Stop(next_id, shaft, floor))
            next_id += 1
    return tuple(stops)


STOPS: tuple[Stop, ...] = _build_stops()
STOPS_BY_ID: dict[int, Stop] = {stop.id: stop for stop in STOPS}
STOPS_BY_KEY: dict[tuple[str, int], Stop] = {
    (stop.shaft_name, stop.floor): stop for stop in STOPS
}
STOPS_BY_SHAFT: dict[str, tuple[Stop, ...]] = {
    shaft.name: tuple(stop for stop in STOPS if stop.shaft_name == shaft.name)
    for shaft in SHAFTS
}


def stop_for(shaft_name: str, floor: int) -> Stop:
    return STOPS_BY_KEY[(shaft_name, floor)]


def _call_candidates(stop: Stop) -> tuple[ButtonSpec, ...]:
    shaft = stop.shaft
    x_adj = shaft.threshold_x + shaft.door_side
    x_thr = shaft.threshold_x
    y = stop.floor + 2
    return (
        ButtonSpec((x_adj, y, shaft.z0), "south"),
        ButtonSpec((x_adj, y, shaft.z0 + 1), "north"),
        ButtonSpec((x_thr, y, shaft.z0), "south"),
        ButtonSpec((x_thr, y, shaft.z0 + 1), "north"),
    )


def _selector_candidates(stop: Stop) -> tuple[ButtonSpec, ...]:
    shaft = stop.shaft
    y = stop.floor + 2
    return (
        ButtonSpec((shaft.x0, y, shaft.z0 + 1), "north"),
        ButtonSpec((shaft.x0 + 1, y, shaft.z0 + 1), "north"),
        ButtonSpec((shaft.x0, y, shaft.z0), "south"),
        ButtonSpec((shaft.x0 + 1, y, shaft.z0), "south"),
    )


def _button_fits(
    world: World,
    protected: set[tuple[int, int, int]],
    spec: ButtonSpec,
    taken: set[tuple[int, int, int]],
) -> bool:
    cell = spec.cell
    if cell in taken or cell in protected:
        return False
    if world.get_block(*cell) != AIR:
        return False
    support = world.get_block(*spec.support_cell)
    return support != AIR


def resolve_layout(
    world: World, protected: set[tuple[int, int, int]]
) -> TurboliftLayout:
    """Pick a supported, unobstructed button site for every stop.

    Raises a clear error if a future stop relocation leaves no supported wall
    cell for its call or selector button, so generation fails loudly rather
    than emitting a broken datapack.
    """
    call: dict[int, ButtonSpec] = {}
    selector: dict[int, ButtonSpec] = {}
    taken: set[tuple[int, int, int]] = set()
    for stop in STOPS:
        call_spec = next(
            (
                spec
                for spec in _call_candidates(stop)
                if _button_fits(world, protected, spec, taken)
            ),
            None,
        )
        if call_spec is None:
            raise RuntimeError(
                f"no supported call-button site for {stop.label}; "
                f"candidates={_call_candidates(stop)}"
            )
        call[stop.id] = call_spec
        taken.add(call_spec.cell)
        sel_spec = next(
            (
                spec
                for spec in _selector_candidates(stop)
                if _button_fits(world, protected, spec, taken)
            ),
            None,
        )
        if sel_spec is None:
            raise RuntimeError(
                f"no supported selector-button site for {stop.label}; "
                f"candidates={_selector_candidates(stop)}"
            )
        selector[stop.id] = sel_spec
        taken.add(sel_spec.cell)
    return TurboliftLayout(call=call, selector=selector)


def build_turbolift(
    world: World, protected: set[tuple[int, int, int]]
) -> TurboliftLayout:
    """Add M5 static cars, closed iron doors, wall lights and buttons."""
    layout = resolve_layout(world, protected)
    for stop in STOPS:
        # Car floor at every stop (skipping protected M2 keel skin at trunk 2).
        for cell in stop.floor_cells():
            if cell not in protected:
                world.set_block(*cell, CAR_FLOOR)
        # Flush light in the wall opposite the doorway.
        lx, ly, lz = stop.light_cell
        if (lx, ly, lz) not in protected:
            world.set_block(lx, ly, lz, CAR_LIGHT)
        # Closed 2x2 iron doors at the doorway.
        for (x, y, z), state in stop.door_states():
            if (x, y, z) not in protected:
                world.set_block(x, y, z, state)
        # Exterior call button and in-car selector button.
        call_spec = layout.call[stop.id]
        world.set_block(*call_spec.cell, call_spec.state)
        sel_spec = layout.selector[stop.id]
        world.set_block(*sel_spec.cell, sel_spec.state)
    return layout


def build_m5_context(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> tuple[
    World,
    set[tuple[int, int, int]],
    dict[int, frozenset[tuple[int, int]]],
    dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int, int]]]],
    TurboliftLayout,
]:
    """Build the default M5 world: M4.1 rooms plus static turbolift cars."""
    world, protected, footprints, corridors = build_rooms_context(
        params, name=name
    )
    layout = build_turbolift(world, protected)
    return world, protected, footprints, corridors, layout


def build_m5(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> World:
    world, _protected, _footprints, _corridors, _layout = build_m5_context(
        params, name=name
    )
    return world


__all__ = [
    "BUTTON_NORTH_OFF",
    "BUTTON_QUERY_OFF",
    "BUTTON_QUERY_ON",
    "BUTTON_SOUTH_OFF",
    "ButtonSpec",
    "CAR_FLOOR",
    "CAR_LIGHT",
    "DOOR_FACING",
    "DOOR_OPEN_QUERY",
    "DOOR_STATES",
    "M5_STATES",
    "STOPS",
    "STOPS_BY_ID",
    "STOPS_BY_KEY",
    "STOPS_BY_SHAFT",
    "Stop",
    "TurboliftLayout",
    "build_m5",
    "build_m5_context",
    "build_turbolift",
    "button_state",
    "door_state",
    "resolve_layout",
    "stop_for",
]
