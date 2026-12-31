from __future__ import annotations

from collections import deque

import pytest

from enterprise_a.exterior import (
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
    build_exterior,
)
from enterprise_a.interior import (
    CORRIDOR_FLOOR,
    INTERIOR_PALETTE,
    SHAFTS,
    SHAFT_WALL,
    STOP_LIGHT,
    STOP_MARKER,
    compute_protected,
)
from enterprise_a.rooms import (
    BLUE_CONCRETE,
    BOOKSHELF,
    BRANCH_CORRIDOR_CONNECTOR,
    BRANCH_CORRIDOR_FLOOR,
    CYAN_CONCRETE,
    GOLD_BLOCK,
    IRON_BLOCK,
    LIGHT_BLUE_CONCRETE,
    RED_CONCRETE,
    ROOMS,
    ROOMS_PALETTE,
    build_rooms_context,
)
from enterprise_a.ship import (
    BEAM,
    HEIGHT,
    LENGTH,
    X_MAX,
    X_MIN,
    Y_MAX,
    Y_MIN,
    Z_MAX,
    Z_MIN,
    block_stats,
)


@pytest.fixture(scope="module")
def ctx():
    m2 = build_exterior()
    m2_blocks = dict(m2.blocks)
    world, protected, footprints, corridors = build_rooms_context()
    return {
        "m2": m2,
        "m2_blocks": m2_blocks,
        "world": world,
        "protected": protected,
        "footprints": footprints,
        "corridors": corridors,
    }


def _walk_ok(world, f: int, x: int, z: int) -> bool:
    return (
        world.get_block(x, f, z) != AIR
        and world.get_block(x, f + 1, z) == AIR
        and world.get_block(x, f + 2, z) == AIR
    )


def _bfs(world, f: int, start, allowed, targets):
    queue = deque([start])
    seen = {start}
    while queue:
        x, z = queue.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if (nx, nz) in allowed and (nx, nz) not in seen and _walk_ok(world, f, nx, nz):
                seen.add((nx, nz))
                queue.append((nx, nz))
    return [target for target in targets if target not in seen], len(seen)


def _rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def test_envelope_and_size_unchanged(ctx):
    world = ctx["world"]
    stats = block_stats(world)
    assert stats["bbox"] == {
        "x": [X_MIN, X_MAX],
        "y": [Y_MIN, Y_MAX],
        "z": [Z_MIN, Z_MAX],
    }
    assert stats["size"] == {"x": LENGTH, "y": HEIGHT, "z": BEAM}
    assert (LENGTH, HEIGHT, BEAM) == (305, 71, 141)
    assert 170_000 < stats["blocks"] < 185_000
    for x, y, z in world.blocks:
        assert X_MIN <= x <= X_MAX
        assert Y_MIN <= y <= Y_MAX
        assert Z_MIN <= z <= Z_MAX


def test_m2_exterior_protected_blocks_unchanged(ctx):
    m2_blocks = ctx["m2_blocks"]
    protected = ctx["protected"]
    world = ctx["world"]
    assert protected == compute_protected(m2_blocks)
    # M4 replaces existing M2 blocks in place; nothing enters outside M2 air.
    assert set(world.blocks) <= set(m2_blocks)
    changed = [k for k in protected if world.blocks.get(k) != m2_blocks[k]]
    assert not changed, f"{len(changed)} protected exterior blocks changed, e.g. {changed[:5]}"
    assert len(protected) > 60_000
    removed = set(m2_blocks) - set(world.blocks)
    assert len(removed) > 100_000
    assert not (removed & protected)


def test_air_boundaries_and_deflector_preserved(ctx):
    world = ctx["world"]
    assert world.get_block(153, 53, 0) == AIR
    assert world.get_block(-153, 61, 49) == AIR
    assert world.get_block(82, 53, 71) == AIR
    assert world.get_block(82, 71, 0) == AIR
    assert world.get_block(0, -1, 0) == AIR
    assert world.get_block(-80, 62, 43) == AIR
    assert world.get_block(0, 16, 17) == AIR
    assert world.get_block(37, 18, 0) == AIR
    assert world.get_block(33, 18, 0) == SEA


def test_m4_palette_adds_only_plain_room_states(ctx):
    m2_states = set(ctx["m2_blocks"].values())
    states = set(ctx["world"].blocks.values())
    allowed = m2_states | INTERIOR_PALETTE | ROOMS_PALETTE
    assert states <= allowed
    assert ROOMS_PALETTE <= states
    counts = block_stats(ctx["world"])["by_state"]
    for state in ROOMS_PALETTE:
        assert counts[state] > 0, f"palette state unused: {state}"
    # No block-entity states: only plain full-cube blocks in the palette.
    for state in states:
        for forbidden in ("chest", "sign", "bed", "banner", "shulker", "lectern", "jukebox"):
            assert forbidden not in state


def test_m3_corridors_preserved(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    corridors = ctx["corridors"]
    for f, (floor_cells, light_cells) in corridors.items():
        for x, z in floor_cells:
            assert world.get_block(x, f, z) != AIR, f"corridor floor missing at {(x, f, z)}"
            for y in (f + 1, f + 2, f + 3):
                assert world.get_block(x, y, z) == AIR, (
                    f"corridor blocked at {(x, y, z)}: {world.get_block(x, y, z)}"
                )
        for x, y, z in light_cells:
            if (x, y, z) in protected:
                continue
            state = world.get_block(x, y, z)
            assert state in {STOP_LIGHT, STOP_MARKER}, (
                f"corridor light lost at {(x, y, z)}: {state}"
            )


def test_m3_shafts_preserved(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    for shaft in SHAFTS:
        for y in range(shaft.first_air_y, shaft.last_air_y + 1):
            for x, z in shaft.interior_cells():
                assert world.get_block(x, y, z) == AIR, (
                    f"{shaft.name} shaft blocked at {(x, y, z)}"
                )
        for f in shaft.stops:
            for x, y, z in shaft.door_cells(f):
                assert world.get_block(x, y, z) == AIR, f"{shaft.name} door blocked {(x, y, z)}"
            for x, y, z in shaft.lintel_cells(f):
                if (x, y, z) not in protected:
                    assert world.get_block(x, y, z) == STOP_LIGHT
            for x, y, z in shaft.jamb_cells(f):
                if (x, y, z) not in protected:
                    assert world.get_block(x, y, z) == STOP_MARKER
            for x, z in shaft.threshold_cells():
                if (x, f, z) not in protected:
                    assert world.get_block(x, f, z) == STOP_MARKER
        for y in range(shaft.first_floor, shaft.last_air_y + 1):
            for x, z in shaft.wall_cells():
                state = world.get_block(x, y, z)
                if state == AIR:
                    is_door = any((x, y, z) in shaft.door_cells(f) for f in shaft.stops)
                    assert is_door, f"{shaft.name} shaft wall leak at {(x, y, z)}"
                elif (x, y, z) not in protected:
                    assert state in {SHAFT_WALL, STOP_MARKER, STOP_LIGHT}, (
                        f"{shaft.name} shaft wall changed at {(x, y, z)}: {state}"
                    )


def test_room_manifest_fits_deck_footprints(ctx):
    footprints = ctx["footprints"]
    for room in ROOMS:
        x0, z0, x1, z1 = room.outer
        assert x0 < x1 and z0 < z1
        rect = _rect_cells(room.outer)
        if room.interior is None:
            # The bridge uses the rounded bridge-dome shell inside its bounding box.
            for f in room.floors:
                assert footprints[f] <= rect
            continue
        for f in room.floors:
            for x, z in rect:
                assert (x, z) in footprints[f], (
                    f"{room.name} cell {(x, z)} outside deck {f} footprint"
                )


SINGLE_FLOOR_ROOMS = [r for r in ROOMS if len(r.floors) == 1 and r.interior is not None]


@pytest.mark.parametrize("room", SINGLE_FLOOR_ROOMS, ids=lambda r: r.name)
def test_single_floor_rooms_enclosed_with_open_doorways(ctx, room):
    world = ctx["world"]
    protected = ctx["protected"]
    f = room.floors[0]
    x0, z0, x1, z1 = room.outer
    ix0, iz0, ix1, iz1 = room.interior
    door_cells = set()
    door_lintels = set()
    for door in room.doors:
        for v in range(door.span[0], door.span[1] + 1):
            for dy in (1, 2):
                if door.axis == "z":
                    door_cells.add((v, f + dy, door.wall))
                else:
                    door_cells.add((door.wall, f + dy, v))
            lk = (v, f + 3, door.wall) if door.axis == "z" else (door.wall, f + 3, v)
            door_lintels.add(lk)
            # Threshold floor, doorway air, lit lintel, jamb markers.
            tx, tz = (v, door.wall) if door.axis == "z" else (door.wall, v)
            assert world.get_block(tx, f, tz) == STOP_MARKER
            assert (world.get_block(tx, f + 1, tz), world.get_block(tx, f + 2, tz)) == (AIR, AIR)
            assert world.get_block(*lk) == SEA
        jamb_a = (door.span[0] - 1, door.span[1] + 1)
        for jv in jamb_a:
            for dy in (1, 2):
                jx, jz = (jv, door.wall) if door.axis == "z" else (door.wall, jv)
                assert world.get_block(jx, f + dy, jz) == STOP_MARKER

    # Perimeter walls are solid on all three clear layers except the doorways.
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
                continue
            for dy in (1, 2, 3):
                key = (x, f + dy, z)
                if (x, f + dy, z) in door_cells:
                    assert world.get_block(*key) == AIR
                else:
                    assert world.get_block(*key) != AIR, f"{room.name} wall hole at {key}"
    # Interior floor is solid everywhere (including protected M2 cells).
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            assert world.get_block(x, f, z) != AIR, f"{room.name} floor missing at {(x, f, z)}"
    # Protected floor cells inside the room rectangle keep their M2 state.
    m2_blocks = ctx["m2_blocks"]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, f, z) in protected:
                assert world.get_block(x, f, z) == m2_blocks[(x, f, z)]


WALK_CASES = [
    ("transporter", 50, (49, 2), [(50, 8), (50, 12), (47, 12), (53, 12), (44, 2), (56, 2)]),
    ("sickbay", 50, (49, -3), [(49, -9), (50, -9), (49, -13), (47, -9), (53, -9), (55, -3)]),
    (
        "crew_quarters",
        50,
        (65, 2),
        [(65, 7), (65, 9), (64, 9), (70, 9), (71, 2), (61, 8), (70, 8)],
    ),
    ("cargo_bay", 10, (24, 2), [(24, 8), (22, 9), (27, 9), (24, 4), (22, 2), (27, 2)]),
    ("ready_room", 58, (67, -3), [(67, -7), (67, -6), (69, -9), (72, -6), (64, -10), (72, -10)]),
    (
        "conference_room",
        58,
        (69, 2),
        [(69, 4), (64, 10), (76, 10), (64, 7), (70, 11), (71, 10)],
    ),
]


@pytest.mark.parametrize("name,floor,start,targets", WALK_CASES, ids=lambda v: str(v))
def test_room_interiors_walkable_from_doorway(ctx, name, floor, start, targets):
    room = next(r for r in ROOMS if r.name == name)
    allowed = _rect_cells(room.interior)
    assert start in allowed
    missed, reached = _bfs(ctx["world"], floor, start, allowed, targets)
    assert not missed, f"{name}: unreachable from doorway: {missed} (reached {reached})"


def test_doors_adjacent_to_corridors(ctx):
    world = ctx["world"]
    for room in SINGLE_FLOOR_ROOMS:
        for door in room.doors:
            f = door.floor
            corr_z = 0 if door.wall == 1 else -1
            for v in range(door.span[0], door.span[1] + 1):
                assert world.get_block(v, f, corr_z) != AIR
                for y in (f + 1, f + 2):
                    assert world.get_block(v, y, corr_z) == AIR
                # interior cell just past the door
                inner_z = door.wall + (1 if door.wall > 0 else -1)
                assert world.get_block(v, f, inner_z) != AIR
                assert world.get_block(v, f + 1, inner_z) == AIR
                assert world.get_block(v, f + 2, inner_z) == AIR


def test_bridge_layout_and_walkability(ctx):
    world = ctx["world"]
    # Floor and red command zone.
    assert world.get_block(75, 62, 5) == GRAY
    assert world.get_block(85, 62, 0) == RED_CONCRETE
    assert world.get_block(84, 62, -2) == RED_CONCRETE
    assert world.get_block(86, 62, 2) == RED_CONCRETE
    # Captain chair, helm console and main viewscreen.
    assert world.get_block(85, 63, 0) == GOLD_BLOCK
    assert world.get_block(85, 64, 0) == RED_CONCRETE
    assert world.get_block(85, 63, -1) == GRAY
    assert world.get_block(85, 63, 1) == GRAY
    for z in range(-2, 3):
        assert world.get_block(88, 63, z) == GRAY
    assert world.get_block(88, 64, -2) == LIGHT_BLUE
    assert world.get_block(88, 64, -1) == SEA
    assert world.get_block(88, 64, 0) == SEA
    assert world.get_block(88, 64, 1) == SEA
    assert world.get_block(88, 64, 2) == LIGHT_BLUE
    for z in range(-3, 4):
        assert world.get_block(90, 65, z) == BLACK
        if z == 0:
            assert world.get_block(90, 64, z) == SEA
        elif abs(z) <= 2:
            assert world.get_block(90, 64, z) == LIGHT_BLUE
        else:
            assert world.get_block(90, 64, z) == BLACK
    # Wing and aft consoles.
    for z in (-5, 5):
        assert world.get_block(86, 63, z) == GRAY
        assert world.get_block(87, 63, z) == GRAY
        assert world.get_block(86, 64, z) == LIGHT_BLUE
        assert world.get_block(87, 64, z) == SEA
    for z in (-4, 4):
        assert world.get_block(75, 63, z) == GRAY
        assert world.get_block(76, 63, z) == GRAY
        assert world.get_block(75, 64, z) == LIGHT_BLUE
        assert world.get_block(76, 64, z) == SEA
    # Ceiling lights and clear route around the shaft ring.
    assert world.get_block(86, 65, 5) == SEA
    assert world.get_block(77, 65, -4) == SEA
    for x in range(80, 84):
        for y in (63, 64):
            assert world.get_block(x, y, 2) == AIR
        assert world.get_block(x, 62, 2) != AIR
    # M3 saucer shaft stop 62 thresholds stayed intact on the floor layer.
    assert world.get_block(79, 62, -1) == STOP_MARKER
    assert world.get_block(79, 62, 0) == STOP_MARKER
    allowed = set(ctx["footprints"][62])
    targets = [(84, 0), (87, 0), (84, 4), (84, -4), (77, 4), (77, -4), (89, 1), (89, -1)]
    missed, reached = _bfs(world, 62, (79, 0), allowed, targets)
    assert not missed, f"bridge unreachable from corridor: {missed} (reached {reached})"


def test_transporter_room_details(ctx):
    world = ctx["world"]
    # Pad floor pattern and corner emitter posts.
    assert world.get_block(48, 50, 6) == STOP_MARKER
    assert world.get_block(50, 50, 7) == CYAN_CONCRETE
    assert world.get_block(50, 50, 8) == SEA
    assert world.get_block(52, 50, 10) == STOP_MARKER
    assert world.get_block(48, 51, 6) == GRAY
    assert world.get_block(48, 52, 6) == SEA
    assert world.get_block(52, 52, 10) == SEA
    # Operator console and wall strips.
    for x in range(47, 54):
        assert world.get_block(x, 51, 13) == GRAY
    assert world.get_block(47, 52, 13) == LIGHT_BLUE
    assert world.get_block(48, 52, 13) == BLACK
    assert world.get_block(50, 52, 13) == SEA
    assert world.get_block(53, 52, 13) == LIGHT_BLUE
    assert world.get_block(43, 52, 4) == SEA
    assert world.get_block(57, 52, 12) == SEA
    assert world.get_block(50, 53, 8) == SEA
    # Protected exterior floor tile near the room corner stays M2.
    assert world.get_block(43, 50, 10) == ctx["m2_blocks"][(43, 50, 10)]


def test_sickbay_details(ctx):
    world = ctx["world"]
    assert world.get_block(49, 50, -5) == LIGHT_BLUE_CONCRETE
    assert world.get_block(50, 50, -9) == LIGHT_BLUE_CONCRETE
    for bx in (46, 50, 54):
        assert world.get_block(bx, 51, -12) == BLUE_CONCRETE
        assert world.get_block(bx, 51, -11) == WHITE
        assert world.get_block(bx, 51, -10) == WHITE
        assert world.get_block(bx, 52, -14) == SEA
        assert world.get_block(bx, 53, -14) == BLACK
    for z in range(-9, -4):
        assert world.get_block(56, 51, z) == GRAY
    assert world.get_block(56, 52, -9) == LIGHT_BLUE
    assert world.get_block(56, 52, -8) == SEA
    assert world.get_block(56, 52, -7) == BLACK
    assert world.get_block(56, 52, -5) == LIGHT_BLUE
    for z in range(-7, -3):
        assert world.get_block(44, 51, z) == WHITE
        assert world.get_block(44, 52, z) == LIGHT_GRAY
    assert world.get_block(50, 53, -6) == SEA
    assert world.get_block(50, 53, -4) == LIT


def test_crew_quarters_details(ctx):
    world = ctx["world"]
    for x in range(63, 70):
        for z in range(4, 9):
            assert world.get_block(x, 50, z) == BLUE_CONCRETE
    for start in (61, 69):
        for y in (51, 52):
            assert world.get_block(start, y, 10) == IRON_BLOCK
            assert world.get_block(start + 1, y, 10) == WHITE
            assert world.get_block(start + 2, y, 10) == BLUE_CONCRETE
    for z in range(4, 8):
        assert world.get_block(60, 51, z) == GRAY
        assert world.get_block(72, 51, z) == LIGHT_GRAY
        assert world.get_block(72, 52, z) == LIGHT_GRAY
    assert world.get_block(60, 52, 4) == BLACK
    assert world.get_block(60, 52, 5) == SEA
    assert world.get_block(60, 52, 6) == LIGHT_BLUE
    assert world.get_block(60, 52, 7) == BLACK
    for x in range(65, 68):
        assert world.get_block(x, 52, 11) == LIT
    for x, z in ((64, 3), (70, 3), (66, 6), (68, 8)):
        assert world.get_block(x, 53, z) == LIT


def test_cargo_bay_details(ctx):
    world = ctx["world"]
    assert world.get_block(24, 10, 2) == STOP_MARKER
    assert world.get_block(29, 10, 5) == STOP_MARKER
    assert world.get_block(20, 10, 5) == STOP_MARKER
    # Crate stacks and container.
    assert world.get_block(20, 11, 5) == GRAY
    assert world.get_block(20, 12, 5) == GRAY
    assert world.get_block(21, 11, 6) == GRAY
    assert world.get_block(20, 11, 8) == LIGHT_GRAY
    assert world.get_block(28, 11, 4) == IRON_BLOCK
    assert world.get_block(28, 12, 4) == IRON_BLOCK
    assert world.get_block(29, 11, 5) == IRON_BLOCK
    assert world.get_block(28, 11, 8) == GRAY
    assert world.get_block(28, 12, 8) == AIR
    for x in range(23, 27):
        assert world.get_block(x, 11, 9) == IRON_BLOCK
        assert world.get_block(x, 12, 9) == STOP_MARKER
    for x, z in ((22, 4), (27, 4), (22, 8), (27, 8), (24, 6), (25, 6)):
        assert world.get_block(x, 13, z) == SEA
    assert world.get_block(30, 10, 11) == ctx["m2_blocks"][(30, 10, 11)]


def test_ready_room_details(ctx):
    world = ctx["world"]
    for x in (64, 65, 66, 70, 71, 72):
        for y in (59, 60):
            assert world.get_block(x, y, -11) == BOOKSHELF
    assert world.get_block(67, 59, -11) == BLUE
    assert world.get_block(68, 59, -11) == SEA
    assert world.get_block(69, 59, -11) == BLUE
    for x in range(67, 70):
        assert world.get_block(x, 60, -11) == LIT
    assert world.get_block(67, 59, -8) == QUARTZ
    assert world.get_block(66, 59, -8) == GRAY
    assert world.get_block(68, 59, -8) == GRAY
    assert world.get_block(67, 60, -8) == SEA
    assert world.get_block(66, 60, -8) == LIGHT_BLUE
    assert world.get_block(68, 60, -8) == LIGHT_BLUE
    assert world.get_block(67, 59, -9) == BLUE_CONCRETE
    assert world.get_block(67, 60, -9) == BLUE_CONCRETE
    for z in range(-7, -4):
        assert world.get_block(73, 59, z) == BLUE_CONCRETE
        assert world.get_block(73, 60, z) == BLUE_CONCRETE
    for x, z in ((65, -6), (71, -6), (68, -5), (68, -9)):
        assert world.get_block(x, 61, z) == LIT
    assert world.get_block(68, 58, -6) == QUARTZ


def test_conference_room_details(ctx):
    world = ctx["world"]
    assert world.get_block(64, 58, 7) == LIGHT_GRAY
    assert world.get_block(70, 58, 7) == BLUE_CONCRETE
    for x in range(66, 75):
        assert world.get_block(x, 59, 6) == GRAY
        assert world.get_block(x, 59, 8) == GRAY
    assert world.get_block(66, 59, 7) == GRAY
    assert world.get_block(74, 59, 7) == GRAY
    assert world.get_block(67, 59, 7) == QUARTZ
    assert world.get_block(73, 59, 7) == QUARTZ
    assert world.get_block(68, 59, 7) == LIGHT_BLUE
    assert world.get_block(69, 59, 7) == SEA
    assert world.get_block(70, 59, 7) == SEA
    assert world.get_block(71, 59, 7) == SEA
    assert world.get_block(72, 59, 7) == LIGHT_BLUE
    for z in (5, 9):
        for x in (67, 69, 71, 73):
            assert world.get_block(x, 59, z) == BLUE_CONCRETE
    assert world.get_block(65, 59, 7) == BLUE_CONCRETE
    assert world.get_block(75, 59, 7) == BLUE_CONCRETE
    for x in range(66, 75):
        assert world.get_block(x, 61, 13) == BLACK
    assert world.get_block(66, 60, 13) == BLACK
    assert world.get_block(74, 60, 13) == BLACK
    assert world.get_block(67, 60, 13) == LIGHT_BLUE
    assert world.get_block(70, 60, 13) == SEA
    assert world.get_block(73, 60, 13) == LIGHT_BLUE
    for x, z in ((67, 3), (73, 3), (67, 11), (73, 11)):
        assert world.get_block(x, 61, z) == LIT
    assert world.get_block(70, 61, 7) == SEA


def test_engineering_details(ctx):
    world = ctx["world"]
    # Lower floor and hazard ring.
    assert world.get_block(19, 18, 3) == GRAY
    assert world.get_block(20, 18, 4) == STOP_MARKER
    assert world.get_block(20, 18, 5) == BLACK
    assert world.get_block(24, 18, 8) == STOP_MARKER
    # Warp core spanning both decks.
    for y in range(19, 26):
        assert world.get_block(22, y, 6) == SEA
        assert world.get_block(21, y, 6) == LIGHT_BLUE
        assert world.get_block(23, y, 6) == LIGHT_BLUE
        assert world.get_block(22, y, 5) == LIGHT_BLUE
        assert world.get_block(22, y, 7) == LIGHT_BLUE
        assert world.get_block(21, y, 5) == IRON_BLOCK
        assert world.get_block(23, y, 7) == IRON_BLOCK
    # Catwalk slab, open void and glass railing.
    assert world.get_block(19, 22, 2) == IRON_BLOCK
    assert world.get_block(22, 22, 3) == IRON_BLOCK
    assert world.get_block(22, 22, 10) == IRON_BLOCK
    assert world.get_block(21, 22, 4) == AIR
    assert world.get_block(22, 22, 4) == AIR
    assert world.get_block(23, 22, 8) == AIR
    for z in range(4, 9):
        assert world.get_block(20, 23, z) == LIGHT_BLUE
        assert world.get_block(24, 23, z) == LIGHT_BLUE
    for x in range(21, 24):
        assert world.get_block(x, 23, 3) == LIGHT_BLUE
        assert world.get_block(x, 23, 9) == LIGHT_BLUE
    # Lower console bank and upper wall display.
    for x in range(20, 25):
        assert world.get_block(x, 19, 10) == GRAY
    assert world.get_block(20, 20, 10) == LIGHT_BLUE
    assert world.get_block(21, 20, 10) == BLACK
    assert world.get_block(22, 20, 10) == SEA
    assert world.get_block(24, 20, 10) == LIGHT_BLUE
    for x in range(20, 25):
        assert world.get_block(x, 24, 11) == BLACK
    assert world.get_block(20, 23, 11) == BLACK
    assert world.get_block(21, 23, 11) == LIGHT_BLUE
    assert world.get_block(22, 23, 11) == SEA
    assert world.get_block(24, 23, 11) == BLACK
    # Sconces and doors on both levels; shaft corner column stays M3.
    for x in (18, 26):
        for y in (20, 24):
            assert world.get_block(x, y, 6) == SEA
    for f in (18, 22):
        for x in (21, 22):
            assert world.get_block(x, f + 1, 1) == AIR
            assert world.get_block(x, f + 2, 1) == AIR
            assert world.get_block(x, f + 3, 1) == SEA
            assert world.get_block(x, f, 1) == STOP_MARKER
        for x in (20, 23):
            for dy in (1, 2):
                assert world.get_block(x, f + dy, 1) == STOP_MARKER
    assert world.get_block(18, 19, 1) == STOP_MARKER
    assert world.get_block(18, 20, 1) == STOP_MARKER
    assert world.get_block(18, 21, 1) == SHAFT_WALL
    # Ceiling lights.
    for f, cells in (
        (18, ((19, 2), (25, 2), (19, 10), (25, 10), (21, 2), (23, 2))),
        (22, ((19, 2), (25, 2), (19, 10), (25, 10), (22, 2), (22, 10))),
    ):
        for x, z in cells:
            assert world.get_block(x, f + 3, z) == SEA


def test_engineering_walkability(ctx):
    world = ctx["world"]
    allowed = _rect_cells((19, 2, 25, 10))
    missed, reached = _bfs(
        world,
        18,
        (21, 2),
        allowed,
        [(19, 2), (25, 2), (19, 9), (25, 9), (22, 9), (22, 3)],
    )
    assert not missed, f"engineering lower deck unreachable: {missed} (reached {reached})"
    assert reached == 49  # 7x9 interior minus 3x3 core and 5-cell lower console
    missed, reached = _bfs(
        world,
        22,
        (21, 2),
        allowed,
        [(22, 2), (19, 7), (25, 7), (22, 10), (19, 2), (25, 10), (19, 10), (25, 2)],
    )
    assert not missed, f"engineering catwalk unreachable: {missed} (reached {reached})"
    assert reached == 32  # 48 catwalk cells minus 16 railing cells
    for f in (18, 22):
        assert world.get_block(21, f, 0) != AIR
        for y in (f + 1, f + 2):
            assert world.get_block(21, y, 0) == AIR


def test_shuttlebay_structure_and_shuttle(ctx):
    world = ctx["world"]
    # Floor: base, pad interior and yellow border; protected tiles keep M2.
    assert world.get_block(-40, 14, 6) == LIGHT_GRAY
    assert world.get_block(-45, 14, 0) == GRAY
    assert world.get_block(-51, 14, 0) == STOP_MARKER
    assert world.get_block(-41, 14, 0) == STOP_MARKER
    assert world.get_block(-45, 14, 6) == STOP_MARKER
    assert world.get_block(-52, 14, -7) == ctx["m2_blocks"][(-52, 14, -7)]
    # Two-deck-high volume: deck-18 slab removed inside, roof at Y=22 intact.
    assert world.get_block(-51, 18, 0) == AIR
    assert world.get_block(-40, 18, 0) == AIR
    assert world.get_block(-45, 22, 0) != AIR
    # Wall bands around the hangar perimeter.
    assert world.get_block(-53, 15, 0) == GRAY
    assert world.get_block(-53, 16, 0) == LIGHT_GRAY
    assert world.get_block(-53, 17, 0) == WHITE
    assert world.get_block(-53, 18, 0) == LIGHT_GRAY
    assert world.get_block(-53, 19, 0) == GRAY
    assert world.get_block(-53, 20, 0) == BLACK
    assert world.get_block(-53, 20, 1) == STOP_MARKER
    assert world.get_block(-53, 21, 0) == BLACK
    assert world.get_block(-53, 21, 1) == GRAY
    # Doorway through X = -37 wall.
    for z in (2, 3):
        assert world.get_block(-37, 14, z) == STOP_MARKER
        assert world.get_block(-37, 15, z) == AIR
        assert world.get_block(-37, 16, z) == AIR
        assert world.get_block(-37, 17, z) == SEA
    for z in (1, 4):
        for y in (15, 16):
            assert world.get_block(-37, y, z) == STOP_MARKER
    # Shuttle body, nose, windows, rear glow.
    for x in range(-49, -42):
        for z in range(-2, 3):
            assert world.get_block(x, 16, z) == GRAY
            assert world.get_block(x, 17, z) == WHITE
    assert world.get_block(-46, 18, 0) == WHITE
    for z in (-1, 0, 1):
        assert world.get_block(-42, 17, z) == WHITE
        assert world.get_block(-42, 18, z) == LIGHT_BLUE
        assert world.get_block(-50, 17, z) == SEA
    for x in (-47, -46, -45):
        assert world.get_block(x, 18, 2) == LIGHT_BLUE
        assert world.get_block(x, 18, -2) == LIGHT_BLUE
    # Side pods, pylons and landing skids.
    for side in (-4, 4):
        for x in (-47, -46, -45):
            assert world.get_block(x, 17, side) == LIGHT_GRAY
        assert world.get_block(-47, 18, side) == LIGHT_GRAY
        assert world.get_block(-46, 18, side) == BLUE
        assert world.get_block(-45, 18, side) == BLUE
        assert world.get_block(-44, 18, side) == LIGHT_GRAY
        assert world.get_block(-44, 17, side) == SEA
    for x in (-46, -45):
        assert world.get_block(x, 17, 3) == GRAY
        assert world.get_block(x, 17, -3) == GRAY
    for x in (-47, -46, -45, -44):
        assert world.get_block(x, 15, 2) == GRAY
        assert world.get_block(x, 15, -2) == GRAY
    # Hangar clear space around the shuttle and ceiling lights.
    assert world.get_block(-45, 17, 5) == AIR
    for x, z in ((-49, -4), (-49, 0), (-49, 4), (-44, -4), (-44, 0), (-44, 4), (-39, -4), (-39, 0), (-39, 4)):
        assert world.get_block(x, 21, z) == SEA


def test_shuttlebay_walkability(ctx):
    world = ctx["world"]
    # Interior from the doorway around the shuttle.
    allowed = _rect_cells((-52, -7, -38, 7))
    missed, reached = _bfs(
        world,
        14,
        (-38, 2),
        allowed,
        [(-38, 3), (-51, 3), (-45, 3), (-45, 5), (-40, 6), (-51, -6), (-38, -2)],
    )
    assert not missed, f"shuttlebay unreachable from doorway: {missed} (reached {reached})"


def test_aft_branch_corridor_and_connection(ctx):
    world = ctx["world"]
    f = BRANCH_CORRIDOR_FLOOR
    # Floor markers along the branch and the Z=1 connector.
    assert world.get_block(-37, f, 2) == STOP_MARKER  # shuttlebay threshold
    for x in (-36, -20, 0, 18, 20):
        for z in (2, 3):
            assert world.get_block(x, f, z) in {CORRIDOR_FLOOR, STOP_MARKER}
            for y in (f + 1, f + 2):
                assert world.get_block(x, y, z) == AIR
    for x, z in BRANCH_CORRIDOR_CONNECTOR:
        assert world.get_block(x, f, z) == CORRIDOR_FLOOR
        for y in (f + 1, f + 2):
            assert world.get_block(x, y, z) == AIR
    # Branch ceiling lights (in the deck-18 slab, every four blocks).
    assert world.get_block(-35, 18, 2) == SEA
    assert world.get_block(-31, 18, 3) == SEA
    assert world.get_block(17, 18, 3) == SEA
    # Lights skip the main-engineering footprint above (X 18..26, Z 1..11).
    for x in (18, 19, 20):
        for z in (1, 2, 3):
            assert world.get_block(x, 18, z) != SEA
    # BFS from the existing M3 corridor through the connector and branch into the hangar.
    allowed = (
        {(x, z) for x in range(-37, 21) for z in (2, 3)}
        | set(BRANCH_CORRIDOR_CONNECTOR)
        | {(20, 0), (20, -1)}
        | {(-38, 2), (-38, 3)}
        | _rect_cells((-52, -7, -38, 7))
    )
    missed, reached = _bfs(world, f, (20, 0), allowed, [(-37, 2), (-37, 3), (-51, 3), (-45, 5), (-40, 6), (-51, -6)])
    assert not missed, f"corridor-to-hangar route broken: {missed} (reached {reached})"
