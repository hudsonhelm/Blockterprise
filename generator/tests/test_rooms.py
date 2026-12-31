from __future__ import annotations

import math
from collections import Counter, deque

import pytest

from enterprise_a.exterior import (
    AIR,
    BLACK,
    BLUE,
    GRAY,
    LIGHT_BLUE,
    LIGHT_GRAY,
    LIME,
    LIT,
    ORANGE,
    QUARTZ,
    RED,
    SEA,
    WHITE,
    build_exterior,
)
from enterprise_a.interior import (
    CORRIDOR_FLOOR,
    DECK_LEVELS,
    INTERIOR_PALETTE,
    SHAFTS,
    SHAFT_WALL,
    STOP_LIGHT,
    CORRIDOR_LIGHT,
    STOP_MARKER,
    compute_protected,
    corridor_wall_cells,
    deck_short_label,
)
from enterprise_a.rooms import (
    BLUE_CONCRETE,
    BOOKSHELF,
    BRANCH_CORRIDOR_CONNECTOR,
    BRANCH_CORRIDOR_FLOOR,
    BRANCH_CORRIDOR_X,
    BRANCH_CORRIDOR_Z,
    CYAN_CONCRETE,
    GOLD_BLOCK,
    IRON_BLOCK,
    LIGHT_BLUE_CONCRETE,
    NACELLE_INTERIOR_X,
    NACELLE_INTERIOR_Y,
    NACELLE_INTERIOR_Z,
    PARTIAL_STATES,
    Q_STAIR,
    RED_CONCRETE,
    ROOMS,
    ROOMS_PALETTE,
    SHUTTLEBAY_EXTENSION_X0,
    TERRAIN_FLAT_LAYERS,
    TERRAIN_LAYERS,
    TERRAIN_MARGIN,
    TERRAIN_SIZE,
    TERRAIN_TOP_Y,
    TERRAIN_X,
    TERRAIN_Z,
    bridge_perimeter_stations,
    TRANSPORTER_CENTER,
    TRANSPORTER_EMITTERS,
    TRANSPORTER_PADS,
    _glyph_offsets,
    build_rooms_context,
    engineering_cells,
    floor_number_width,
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

WALL_STATES = {GRAY, WHITE, LIGHT_GRAY}
GLASS_STATES = {BLUE, LIGHT_BLUE, RED, ORANGE, LIME}
TRANSPARENT = set(PARTIAL_STATES) | {AIR, LIT, SEA} | GLASS_STATES


@pytest.fixture(scope="module")
def ctx():
    m2 = build_exterior()
    m2_blocks = dict(m2.blocks)
    world, protected, footprints, corridors = build_rooms_context()
    levels = _compute_light_levels(world)
    return {
        "m2": m2,
        "m2_blocks": m2_blocks,
        "world": world,
        "protected": protected,
        "footprints": footprints,
        "corridors": corridors,
        "walls": corridor_wall_cells(footprints, corridors),
        "levels": levels,
    }


def _compute_light_levels(world) -> dict[tuple[int, int, int], int]:
    levels: dict[tuple[int, int, int], int] = {}
    queue: deque[tuple[int, int, int]] = deque()
    for key, state in world.blocks.items():
        if state in (SEA, LIT):
            levels[key] = 15
            queue.append(key)
    while queue:
        x, y, z = queue.popleft()
        level = levels[(x, y, z)]
        if level <= 1:
            continue
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            nx, ny, nz = x + dx, y + dy, z + dz
            if not (-160 <= nx <= 160 and -5 <= ny <= 75 and -80 <= nz <= 80):
                continue
            if (nx, ny, nz) in levels:
                continue
            state = world.get_block(nx, ny, nz)
            if state != AIR and state not in TRANSPARENT:
                continue
            levels[(nx, ny, nz)] = level - 1
            queue.append((nx, ny, nz))
    return levels


def _light(ctx, x: int, y: int, z: int) -> int:
    return ctx["levels"].get((x, y, z), 0)


def _walk_ok(world, f: int, x: int, z: int) -> bool:
    floor = world.get_block(x, f, z)
    feet = world.get_block(x, f + 1, z)
    head = world.get_block(x, f + 2, z)
    return (
        floor != AIR
        and (feet == AIR or feet in PARTIAL_STATES)
        and (head == AIR or head in PARTIAL_STATES)
    )


def _bfs(world, f: int, start, allowed):
    queue = deque([start])
    seen = {start}
    while queue:
        x, z = queue.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if (nx, nz) in allowed and (nx, nz) not in seen and _walk_ok(world, f, nx, nz):
                seen.add((nx, nz))
                queue.append((nx, nz))
    return seen


def _rect_cells(rect):
    x0, z0, x1, z1 = rect
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def _room_door_inner(room):
    door = room.doors[0]
    v = door.span[0]
    if door.axis == "z":
        return (v, door.wall + (1 if door.wall > 0 else -1))
    return (door.wall + (1 if door.wall > 0 else -1), v)


def _stair_openings() -> set[tuple[int, int, int]]:
    """Wall cells opened by the temporary stairwells (x, y, z)."""
    opened: set[tuple[int, int, int]] = set()
    for deck in (2, 6):
        for dy in (1, 2, 3):
            opened.add((19, deck + dy, 1))
    for f in range(6, 50, 4):
        for dy in (1, 2, 3):
            opened.add((19, f + dy, -2))
            opened.add((24, f + 4 + dy, -2))
    for f in (50, 54, 58):
        for dy in (1, 2, 3):
            opened.add((74, f + dy, -2))
            opened.add((79, f + 4 + dy, -2))
    return opened


# ---------------------------------------------------------------------------
# Envelope, terrain, protection and palette
# ---------------------------------------------------------------------------
def test_envelope_and_size_unchanged(ctx):
    world = ctx["world"]
    ship_blocks = {k: s for k, s in world.blocks.items() if k[1] >= 0}
    xs = [x for x, y, z in ship_blocks]
    ys = [y for x, y, z in ship_blocks]
    zs = [z for x, y, z in ship_blocks]
    assert (min(xs), max(xs)) == (X_MIN, X_MAX)
    assert (min(ys), max(ys)) == (Y_MIN, Y_MAX)
    assert (min(zs), max(zs)) == (Z_MIN, Z_MAX)
    assert (LENGTH, HEIGHT, BEAM) == (305, 71, 141)
    for (x, y, z) in ship_blocks:
        assert X_MIN <= x <= X_MAX
        assert Y_MIN <= y <= Y_MAX
        assert Z_MIN <= z <= Z_MAX
    tx0, tx1 = TERRAIN_X
    tz0, tz1 = TERRAIN_Z
    y_terrain_min = TERRAIN_TOP_Y + min(dy for dy, _state in TERRAIN_LAYERS)
    for (x, y, z) in world.blocks:
        assert y_terrain_min <= y <= Y_MAX
        if y < 0:
            assert tx0 <= x <= tx1
            assert tz0 <= z <= tz1


def test_terrain_layer_below_keel(ctx):
    world = ctx["world"]
    terrain = {k: s for k, s in world.blocks.items() if k[1] < 0}
    ys = [dy for dy, _state in TERRAIN_LAYERS]
    assert TERRAIN_TOP_Y == -20
    assert all(min(ys) <= y - TERRAIN_TOP_Y <= max(ys) for x, y, z in terrain)
    x0, x1 = TERRAIN_X
    z0, z1 = TERRAIN_Z
    assert TERRAIN_MARGIN == 100
    assert TERRAIN_SIZE == 20_000
    assert x0 <= X_MIN - TERRAIN_MARGIN and x1 >= X_MAX + TERRAIN_MARGIN
    assert z0 <= Z_MIN - TERRAIN_MARGIN and z1 >= Z_MAX + TERRAIN_MARGIN
    # The prebuilt patch is chunk-aligned so generated flat chunks join it cleanly.
    assert (x0 % 16, x1 % 16, z0 % 16, z1 % 16) == (0, 15, 0, 15)
    assert len(terrain) == (x1 - x0 + 1) * (z1 - z0 + 1) * len(TERRAIN_LAYERS)
    for x in (x0, 0, x1):
        for z in (z0, 0, z1):
            assert world.get_block(x, -20, z) == "minecraft:grass_block[snowy=false]"
            assert world.get_block(x, -21, z) == "minecraft:dirt"
            assert world.get_block(x, -22, z) == "minecraft:dirt"
            assert world.get_block(x, -23, z) == "minecraft:dirt"
            assert world.get_block(x, -24, z) == "minecraft:stone"
            assert world.get_block(x, -25, z) == AIR
            assert world.get_block(x, -19, z) == AIR

    # Generated chunks beyond the patch use the same bottom-up flat layers,
    # and the full land area is capped by a 20,000 x 20,000 world border.
    assert world.world_gen_layers == list(TERRAIN_FLAT_LAYERS)
    assert TERRAIN_FLAT_LAYERS == (
        ("minecraft:air", 40),
        ("minecraft:stone", 1),
        ("minecraft:dirt", 3),
        ("minecraft:grass_block", 1),
    )
    assert world.world_border == (0.0, 0.0, 20_000.0)


def test_m2_exterior_protected_blocks_unchanged(ctx):
    m2_blocks = ctx["m2_blocks"]
    protected = ctx["protected"]
    world = ctx["world"]
    assert protected == compute_protected(m2_blocks)
    # M4 replaces existing M2 blocks in place; terrain is the only addition below y=0.
    ship_keys = {k for k in world.blocks if k[1] >= 0}
    assert ship_keys <= set(m2_blocks)
    changed = [k for k in protected if world.blocks.get(k) != m2_blocks[k]]
    assert not changed, f"{len(changed)} protected exterior blocks changed, e.g. {changed[:5]}"
    assert len(protected) > 59_000
    removed = set(m2_blocks) - ship_keys
    assert len(removed) > 100_000
    assert not (removed & protected)


def test_air_boundaries_and_deflector_preserved(ctx):
    world = ctx["world"]
    assert world.get_block(153, 53, 0) == AIR
    assert world.get_block(-153, 61, 49) == AIR
    assert world.get_block(82, 53, 71) == AIR
    assert world.get_block(82, 71, 0) == AIR
    assert world.get_block(0, -5, 0) == AIR
    assert world.get_block(-80, 62, 43) == AIR
    assert world.get_block(0, 16, 17) == AIR
    assert world.get_block(37, 18, 0) == AIR
    assert world.get_block(33, 18, 0) == SEA


def test_m41_palette_adds_partial_and_terrain_states(ctx):
    m2_states = set(ctx["m2_blocks"].values())
    states = set(ctx["world"].blocks.values())
    allowed = m2_states | INTERIOR_PALETTE | ROOMS_PALETTE
    assert states <= allowed
    assert ROOMS_PALETTE <= states
    counts = block_stats(ctx["world"])["by_state"]
    for state in ROOMS_PALETTE:
        assert counts[state] > 0, f"palette state unused: {state}"
    assert PARTIAL_STATES <= states
    assert len(set(PARTIAL_STATES) & states) >= 12
    for state in states:
        for forbidden in ("chest", "sign", "bed", "banner", "shulker", "lectern", "jukebox"):
            assert forbidden not in state


# ---------------------------------------------------------------------------
# M3 structure preserved and corridor walls
# ---------------------------------------------------------------------------
def test_m3_corridors_and_walls_preserved(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    corridors = ctx["corridors"]
    walls = ctx["walls"]
    stair_openings = _stair_openings()
    room_openings = {
        (v, f + dy, door.wall)
        for room in ROOMS
        for door in room.doors
        for f in room.floors
        for v in range(door.span[0], door.span[1] + 1)
        for dy in (1, 2)
        if door.axis == "z"
    }
    branch_openings = {
        (x, BRANCH_CORRIDOR_FLOOR + dy, 1)
        for x in (19, 20)
        for dy in (1, 2, 3)
    }
    openings = room_openings | stair_openings | branch_openings
    allowed_wall_states = WALL_STATES | {BLACK, SHAFT_WALL, STOP_MARKER, STOP_LIGHT}
    for f, (floor_cells, light_cells) in corridors.items():
        assert floor_cells
        for x, z in floor_cells:
            assert world.get_block(x, f, z) != AIR, f"corridor floor missing at {(x, f, z)}"
            for y in (f + 1, f + 2, f + 3):
                state = world.get_block(x, y, z)
                assert state in (AIR, *PARTIAL_STATES), (
                    f"corridor blocked at {(x, y, z)}: {state}"
                )
        for x, y, z in light_cells:
            if (x, y, z) in protected:
                continue
            state = world.get_block(x, y, z)
            assert state in {CORRIDOR_LIGHT, STOP_MARKER}, (
                f"corridor light lost at {(x, y, z)}: {state}"
            )
        for x, z in walls[f]:
            for dy in (1, 2, 3):
                key = (x, f + dy, z)
                state = world.get_block(x, f + dy, z)
                if state == AIR:
                    assert key in openings, (
                        f"deck {f} corridor wall hole at {key} (not a listed opening)"
                    )
                else:
                    assert state in allowed_wall_states or state == SEA, (
                        f"deck {f} corridor side not a wall at {key}: {state}"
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


# ---------------------------------------------------------------------------
# Room shells, doors and walkability
# ---------------------------------------------------------------------------
def test_room_manifest_fits_deck_footprints(ctx):
    footprints = ctx["footprints"]
    for room in ROOMS:
        x0, z0, x1, z1 = room.outer
        assert x0 < x1 and z0 < z1
        if room.name == "main_engineering":
            continue
        rect = _rect_cells(room.outer)
        for f in room.floors:
            if room.name == "bridge":
                # The bridge occupies the whole deck-62 footprint, whose
                # rounded corners lie inside the nominal rectangular outer.
                assert footprints[f] <= rect
                continue
            for x, z in rect:
                assert (x, z) in footprints[f], (
                    f"{room.name} cell {(x, z)} outside deck {f} footprint"
                )
    region, interior = engineering_cells(footprints)
    assert region <= footprints[18] & footprints[22]
    assert len(region) == 170
    assert len(interior) == 123


SINGLE_FLOOR_ROOMS = [r for r in ROOMS if len(r.floors) == 1 and r.interior is not None]


@pytest.mark.parametrize("room", SINGLE_FLOOR_ROOMS, ids=lambda r: r.name)
def test_single_floor_rooms_enclosed_with_open_doorways(ctx, room):
    world = ctx["world"]
    protected = ctx["protected"]
    f = room.floors[0]
    x0, z0, x1, z1 = room.outer
    door_cells = set()
    for door in room.doors:
        for v in range(door.span[0], door.span[1] + 1):
            for dy in (1, 2):
                if door.axis == "z":
                    door_cells.add((v, f + dy, door.wall))
                else:
                    door_cells.add((door.wall, f + dy, v))
            lk = (v, f + 3, door.wall) if door.axis == "z" else (door.wall, f + 3, v)
            # Threshold floor, doorway air, lit lintel, jamb markers.
            tx, tz = (v, door.wall) if door.axis == "z" else (door.wall, v)
            assert world.get_block(tx, f, tz) == STOP_MARKER
            assert (world.get_block(tx, f + 1, tz), world.get_block(tx, f + 2, tz)) == (AIR, AIR)
            assert world.get_block(*lk) == SEA
        for jv in (door.span[0] - 1, door.span[1] + 1):
            for dy in (1, 2):
                jx, jz = (jv, door.wall) if door.axis == "z" else (door.wall, jv)
                assert world.get_block(jx, f + dy, jz) == STOP_MARKER

    stair_openings = _stair_openings()
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x0 < x < x1 and z0 < z < z1:
                continue
            for dy in (1, 2, 3):
                key = (x, f + dy, z)
                if key in door_cells or key in stair_openings:
                    continue
                assert world.get_block(*key) != AIR, f"{room.name} wall hole at {key}"
    ix0, iz0, ix1, iz1 = room.interior
    for x in range(ix0, ix1 + 1):
        for z in range(iz0, iz1 + 1):
            assert world.get_block(x, f, z) != AIR, f"{room.name} floor missing at {(x, f, z)}"
    m2_blocks = ctx["m2_blocks"]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, f, z) in protected:
                assert world.get_block(x, f, z) == m2_blocks[(x, f, z)]


@pytest.mark.parametrize("room", SINGLE_FLOOR_ROOMS, ids=lambda r: r.name)
def test_room_interiors_all_open_cells_walkable_from_doorway(ctx, room):
    world = ctx["world"]
    f = room.floors[0]
    allowed = _rect_cells(room.interior)
    start = _room_door_inner(room)
    if start not in allowed:
        start = (room.doors[0].span[1], start[1])
    open_cells = {cell for cell in allowed if _walk_ok(world, f, cell[0], cell[1])}
    assert open_cells
    reached = _bfs(world, f, start, allowed)
    missed = sorted(open_cells - reached)
    assert not missed, f"{room.name}: {len(missed)} open cells unreachable: {missed[:10]}"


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
                inner_z = door.wall + (1 if door.wall > 0 else -1)
                assert world.get_block(v, f, inner_z) != AIR
                assert world.get_block(v, f + 1, inner_z) == AIR
                assert world.get_block(v, f + 2, inner_z) == AIR


# ---------------------------------------------------------------------------
# Bridge and room details
# ---------------------------------------------------------------------------
def test_bridge_layout_and_walkability(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    assert world.get_block(77, 62, 6) == GRAY
    # Raised stepped dome: non-protected centre opened up to y=68, y=69 ceiling
    # patch kept with a flush apex lantern; protected dome skin intact.
    assert world.get_block(85, 66, 0) == AIR
    assert world.get_block(85, 67, 0) == AIR
    assert world.get_block(85, 68, 0) == AIR
    assert world.get_block(85, 69, 0) != AIR
    assert world.get_block(82, 68, 0) == AIR
    assert world.get_block(82, 67, 0) == AIR
    assert world.get_block(82, 69, 0) == LIT
    # Shaft core cap remains solid at y=66 under the vault.
    for x, z in ((81, -1), (81, 0), (82, -1), (82, 0)):
        assert world.get_block(x, 66, z) != AIR
    # Every protected dome block is unchanged.
    m2_blocks = ctx["m2_blocks"]
    for key in protected:
        assert world.get_block(*key) == m2_blocks[key]
    # Captain's chair/dais.
    assert world.get_block(85, 62, 0) == GOLD_BLOCK
    assert world.get_block(85, 63, 0) == "minecraft:quartz_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]"
    assert world.get_block(85, 63, -1) in PARTIAL_STATES
    assert world.get_block(85, 63, 1) in PARTIAL_STATES
    assert world.get_block(85, 64, 0) == AIR
    assert world.get_block(85, 65, 0) == AIR
    # Split forward helm (port) and navigation (starboard) consoles.
    for z in (-2, -1, 1, 2):
        assert world.get_block(88, 63, z) == GRAY
    assert world.get_block(88, 64, -2) in PARTIAL_STATES
    assert world.get_block(88, 64, 2) in PARTIAL_STATES
    assert world.get_block(88, 64, -1) == SEA
    assert world.get_block(88, 64, 1) == SEA
    assert world.get_block(88, 64, 0) == AIR
    # Enlarged viewscreen.
    for z in range(-3, 4):
        assert world.get_block(90, 63, z) == BLACK
        assert world.get_block(90, 64, z) == (BLACK if abs(z) == 3 else (SEA if z == 0 else LIGHT_BLUE))
        assert world.get_block(90, 65, z) == (BLACK if abs(z) == 3 else (SEA if z == 0 else LIGHT_BLUE))
    # Curved perimeter stations follow the oval boundary (excluding flat ends).
    stations = bridge_perimeter_stations(ctx["footprints"][62])
    assert len(stations) >= 20
    assert (75, 5) in stations and (89, 5) in stations
    assert (85, 8) in stations and (85, -8) in stations
    assert (75, -4) not in stations  # deck-62 stairwell wall takes this cell
    assert (75, 4) not in stations  # deck-62 floor-number glyph stays visible
    for x, z in stations:
        assert 75 <= x <= 89
        assert world.get_block(x, 63, z) == GRAY
        top = world.get_block(x, 64, z)
        assert top in (SEA, LIGHT_BLUE) or top in PARTIAL_STATES
    # Integrated turbolift alcove framing (door wall itself is rebuilt by shaft pass).
    for z in (-2, 1):
        assert world.get_block(79, 63, z) == WHITE
        assert world.get_block(79, 64, z) == LIGHT_GRAY
        assert world.get_block(79, 65, z) == WHITE
    # Header uses partial top slabs in the top clear layer (clearance rule).
    for z in (-1, 0):
        assert world.get_block(79, 65, z) == "minecraft:smooth_quartz_slab[type=top]"
    assert world.get_block(80, 63, -1) == AIR
    assert world.get_block(80, 64, 0) == AIR
    assert world.get_block(79, 62, -1) == STOP_MARKER
    assert world.get_block(79, 62, 0) == STOP_MARKER
    # Flush ceiling lights in the intact ring; none over the captain's chair.
    for x, y, z in ((76, 66, 0), (88, 66, 0), (82, 66, 6), (82, 66, -6),
                    (78, 66, 4), (78, 66, -4), (86, 66, 4), (86, 66, -4),
                    (76, 66, 3), (76, 66, -3), (88, 66, 3), (88, 66, -3)):
        assert world.get_block(x, y, z) == LIT
    for x, y, z in ((80, 66, -2), (83, 66, -2), (80, 66, 1), (83, 66, 1)):
        assert world.get_block(x, y, z) == LIT
    assert world.get_block(85, 65, 0) == AIR
    allowed = set(ctx["footprints"][62])
    open_cells = {c for c in allowed if _walk_ok(world, 62, c[0], c[1])}
    reached = _bfs(world, 62, (79, 0), allowed)
    assert not (open_cells - reached)
    for x, z in open_cells:
        assert _light(ctx, x, 63, z) >= 8, f"bridge floor light < 8 at {(x, z)}"
        assert _light(ctx, x, 64, z) >= 8, f"bridge eye light < 8 at {(x, z)}"


def test_transporter_room_details(ctx):
    world = ctx["world"]
    cx, cz = TRANSPORTER_CENTER
    assert world.get_block(cx, 50, cz) == SEA
    assert len(TRANSPORTER_PADS) == 6
    assert len(TRANSPORTER_EMITTERS) == 6
    for x, z in TRANSPORTER_PADS:
        assert world.get_block(x, 50, z) == CYAN_CONCRETE
        assert 2 <= (x - cx) ** 2 + (z - cz) ** 2 <= 22
    for x, z in TRANSPORTER_EMITTERS:
        assert world.get_block(x, 51, z) == GRAY
        assert world.get_block(x, 52, z) == SEA
    yellow_ring = [
        (x, z)
        for x in range(44, 57)
        for z in range(2, 14)
        if world.get_block(x, 50, z) == STOP_MARKER
    ]
    assert len(yellow_ring) >= 20
    # Operator console uses partial trapdoors/slabs/buttons.
    assert world.get_block(50, 52, 12) == "minecraft:dark_oak_trapdoor[facing=north,half=bottom,open=false,powered=false,waterlogged=false]"
    assert world.get_block(48, 52, 12) in PARTIAL_STATES
    assert world.get_block(50, 52, 13) in PARTIAL_STATES
    for x in range(47, 54):
        assert world.get_block(x, 51, 13) == GRAY
    assert world.get_block(43, 52, 4) == SEA
    assert world.get_block(57, 52, 12) == SEA
    assert world.get_block(43, 50, 10) == ctx["m2_blocks"][(43, 50, 10)]


def test_sickbay_details(ctx):
    world = ctx["world"]
    assert world.get_block(49, 50, -5) == LIGHT_BLUE_CONCRETE
    assert world.get_block(50, 50, -9) == LIGHT_BLUE_CONCRETE
    for bx in (46, 50, 54):
        assert world.get_block(bx, 51, -12) == "minecraft:blue_carpet"
        assert world.get_block(bx, 51, -11) in PARTIAL_STATES
        assert world.get_block(bx, 51, -10) in PARTIAL_STATES
        assert world.get_block(bx, 52, -13) in PARTIAL_STATES
        assert world.get_block(bx, 52, -14) == SEA
        assert world.get_block(bx, 53, -14) == BLACK
    for z in range(-9, -4):
        assert world.get_block(56, 51, z) == GRAY
    assert world.get_block(56, 52, -8) == SEA
    for z in range(-7, -3):
        assert world.get_block(44, 51, z) == WHITE
        assert world.get_block(44, 52, z) == LIGHT_GRAY
        assert world.get_block(45, 51, z) in PARTIAL_STATES
    assert world.get_block(50, 54, -6) == LIT
    assert world.get_block(50, 54, -4) == LIT


def test_crew_quarters_details(ctx):
    world = ctx["world"]
    for x in range(63, 70):
        for z in range(4, 9):
            assert world.get_block(x, 50, z) == LIGHT_GRAY
            assert world.get_block(x, 51, z) == "minecraft:blue_carpet"
    for start in (61, 69):
        for dy in (1, 2):
            assert world.get_block(start, 51 + dy - 1, 10) == IRON_BLOCK
            assert world.get_block(start + 1, 50 + dy, 10) in PARTIAL_STATES
            assert world.get_block(start + 2, 50 + dy, 10) == "minecraft:blue_carpet"
        assert world.get_block(start, 51, 9) in PARTIAL_STATES
        assert world.get_block(start + 1, 53, 10) in PARTIAL_STATES
    for z in range(4, 8):
        assert world.get_block(60, 51, z) == GRAY
        assert world.get_block(61, 51, z) in PARTIAL_STATES
        assert world.get_block(72, 51, z) == LIGHT_GRAY
        assert world.get_block(71, 51, z) in PARTIAL_STATES
    assert world.get_block(60, 52, 4) == BLACK
    assert world.get_block(60, 52, 5) == SEA
    assert world.get_block(60, 52, 6) == LIGHT_BLUE
    assert world.get_block(61, 51, 3) in PARTIAL_STATES  # stair-seat chair
    for x in range(65, 68):
        assert world.get_block(x, 52, 11) == LIT


def test_cargo_bay_details(ctx):
    world = ctx["world"]
    assert world.get_block(24, 10, 2) == STOP_MARKER
    assert world.get_block(29, 10, 5) == STOP_MARKER
    assert world.get_block(20, 10, 5) == STOP_MARKER
    assert world.get_block(20, 11, 5) == GRAY
    assert world.get_block(20, 12, 5) == GRAY
    assert world.get_block(20, 13, 5) in PARTIAL_STATES
    assert world.get_block(28, 11, 4) == IRON_BLOCK
    assert world.get_block(28, 12, 4) == IRON_BLOCK
    assert world.get_block(28, 13, 4) in PARTIAL_STATES
    for x in range(23, 27):
        assert world.get_block(x, 11, 9) == IRON_BLOCK
        assert world.get_block(x, 12, 9) == STOP_MARKER
        assert world.get_block(x, 13, 9) in PARTIAL_STATES
    assert world.get_block(30, 10, 11) == ctx["m2_blocks"][(30, 10, 11)]


def test_ready_room_details(ctx):
    world = ctx["world"]
    for x in (64, 65, 66, 70, 71, 72):
        for y in (59, 60):
            assert world.get_block(x, y, -11) == BOOKSHELF
    assert world.get_block(67, 59, -11) == BLUE
    assert world.get_block(68, 59, -11) == SEA
    for x in range(67, 70):
        assert world.get_block(x, 60, -11) == LIT
    for x in (66, 67, 68):
        assert world.get_block(x, 59, -8) in PARTIAL_STATES
    assert world.get_block(67, 60, -8) == SEA
    assert world.get_block(66, 60, -8) == LIGHT_BLUE
    assert world.get_block(67, 60, -8) == SEA
    assert world.get_block(68, 60, -8) == LIGHT_BLUE
    for x, z in ((67, -9), (66, -9), (68, -9)):
        assert world.get_block(x, 59, z) in PARTIAL_STATES
        assert world.get_block(x, 60, z) in PARTIAL_STATES or world.get_block(x, 60, z) == AIR
    for z in (-7, -5):
        assert world.get_block(73, 59, z) == BLUE_CONCRETE
        assert world.get_block(73, 60, z) in PARTIAL_STATES
        assert world.get_block(72, 59, z) in PARTIAL_STATES
    assert world.get_block(73, 59, -6) in PARTIAL_STATES
    assert world.get_block(73, 60, -6) in PARTIAL_STATES
    assert world.get_block(72, 59, -6) in PARTIAL_STATES


def test_conference_room_details(ctx):
    world = ctx["world"]
    for x in range(66, 75):
        for z in range(6, 9):
            state = world.get_block(x, 59, z)
            if x in (69, 70, 71) and z == 7:
                assert state == SEA
            elif x in (68, 72) and z == 7:
                assert state == LIGHT_BLUE
            else:
                assert state in PARTIAL_STATES
    # Chair backrests face away from the table, so the seats face inward.
    for x in (67, 69, 71, 73):
        assert world.get_block(x, 59, 5) == Q_STAIR["north"]
        assert world.get_block(x, 59, 9) == Q_STAIR["south"]
    assert world.get_block(65, 59, 7) == Q_STAIR["west"]
    assert world.get_block(75, 59, 7) == Q_STAIR["east"]
    for x in range(66, 75):
        assert world.get_block(x, 61, 13) == BLACK
    assert world.get_block(70, 60, 13) == SEA
    assert world.get_block(67, 60, 13) == LIGHT_BLUE
    assert world.get_block(70, 62, 7) == SEA


def test_partial_block_furniture_used_in_every_room(ctx):
    world = ctx["world"]
    # Every signature room except the cargo shell has partial furniture.
    for room in ROOMS:
        if room.interior is None:
            continue
        f = room.floors[0]
        if room.name == "main_engineering":
            region, interior = engineering_cells(ctx["footprints"])
            cells = interior
        else:
            x0, z0, x1, z1 = room.interior
            cells = {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
        partial = sum(
            1
            for x, z in cells
            for dy in (1, 2, 3, 4)
            if world.get_block(x, f + dy, z) in PARTIAL_STATES
        )
        assert partial > 0, f"{room.name} has no partial-block furniture"


# ---------------------------------------------------------------------------
# Main engineering
# ---------------------------------------------------------------------------
def test_engineering_details(ctx):
    world = ctx["world"]
    footprints = ctx["footprints"]
    region, interior = engineering_cells(footprints)
    assert len(interior) == 123
    assert len(region) == 170
    # Lower floor and hazard ring around the warp core.
    assert world.get_block(19, 18, 3) == GRAY
    assert world.get_block(24, 18, 3) in (STOP_MARKER, BLACK)
    assert world.get_block(32, 18, 11) in (STOP_MARKER, BLACK)
    assert world.get_block(24, 18, 7) in (STOP_MARKER, BLACK)
    # Warp core spanning both decks at X 27..29, Z 6..8.
    for y in range(19, 26):
        assert world.get_block(28, y, 7) == SEA
        assert world.get_block(28, y, 6) == LIGHT_BLUE
        assert world.get_block(28, y, 8) == LIGHT_BLUE
        assert world.get_block(27, y, 7) == LIGHT_BLUE
        assert world.get_block(29, y, 7) == LIGHT_BLUE
        assert world.get_block(27, y, 6) == IRON_BLOCK
        assert world.get_block(29, y, 8) == IRON_BLOCK
    # Catwalk, open void and glass railing.
    assert world.get_block(22, 22, 3) == IRON_BLOCK
    assert world.get_block(27, 22, 5) == AIR
    assert world.get_block(28, 22, 7) in (SEA, LIGHT_BLUE, IRON_BLOCK)
    void = {(x, z) for x in range(25, 30) for z in range(5, 10)}
    rail_cells = {
        (x, z)
        for x, z in interior
        if (x, z) not in void
        and any(
            (x + dx, z + dz) in interior and (x + dx, z + dz) in void
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )
    }
    assert len(rail_cells) == 17
    for x, z in rail_cells:
        assert world.get_block(x, 23, z) == LIGHT_BLUE
    # Lower console bank along the north wall (z = 2), with partial controls.
    consoles = [
        x
        for x in range(25, 33)
        if world.get_block(x, 19, 2) == GRAY
        and world.get_block(x, 20, 2) in (LIGHT_BLUE, BLACK, SEA)
    ]
    assert len(consoles) >= 5
    assert any(world.get_block(x, 21, 2) in PARTIAL_STATES for x in consoles)
    # Upper wall display, sconces and doors on both levels.
    for f in (18, 22):
        for x in (21, 22):
            assert world.get_block(x, f + 1, 1) == AIR
            assert world.get_block(x, f + 2, 1) == AIR
            assert world.get_block(x, f + 3, 1) == SEA
            assert world.get_block(x, f, 1) == STOP_MARKER
        for x in (20, 23):
            for dy in (1, 2):
                assert world.get_block(x, f + dy, 1) == STOP_MARKER
    # Ceiling lights exist in both rooms.
    assert any(
        world.get_block(x, 22, z) == LIT for x, z in interior if not (25 <= x <= 29 and 5 <= z <= 9)
    )
    assert any(world.get_block(x, 26, z) == LIT for x, z in interior)
    assert world.get_block(18, 19, 1) == STOP_MARKER
    assert world.get_block(18, 20, 1) == STOP_MARKER
    assert world.get_block(18, 21, 1) == SHAFT_WALL


def test_engineering_walkability(ctx):
    world = ctx["world"]
    region, interior = engineering_cells(ctx["footprints"])
    for f, min_open in ((18, 100), (22, 75)):
        assert world.get_block(21, f, 0) != AIR
        for y in (f + 1, f + 2):
            assert world.get_block(21, y, 0) == AIR
        open_cells = {cell for cell in interior if _walk_ok(world, f, cell[0], cell[1])}
        assert len(open_cells) >= min_open
        reached = _bfs(world, f, (21, 2), interior)
        missed = sorted(open_cells - reached)
        assert not missed, f"engineering deck {f} unreachable: {missed[:10]}"
    # Check the catwalk ring is connected on every side of the core.
    reached_upper = _bfs(world, 22, (21, 2), interior)
    for target in ((22, 2), (19, 7), (31, 3), (31, 7), (22, 12), (19, 12)):
        assert target in reached_upper, f"catwalk point {target} unreachable"


# ---------------------------------------------------------------------------
# Shuttlebay (extended to hatch) and branch corridor
# ---------------------------------------------------------------------------
def test_shuttlebay_structure_and_shuttle(ctx):
    world = ctx["world"]
    assert world.get_block(-40, 14, 6) == LIGHT_GRAY
    assert world.get_block(-45, 14, 0) == GRAY
    assert world.get_block(-51, 14, 0) == STOP_MARKER
    assert world.get_block(-41, 14, 0) == STOP_MARKER
    assert world.get_block(-45, 14, 6) == STOP_MARKER
    assert world.get_block(-52, 14, -7) == ctx["m2_blocks"][(-52, 14, -7)]
    # Two-deck-high volume open aft to the hatch extension.
    assert world.get_block(-51, 18, 0) == AIR
    assert world.get_block(-40, 18, 0) == AIR
    assert world.get_block(-45, 22, 0) != AIR
    assert world.get_block(-53, 15, 0) == AIR
    assert world.get_block(-53, 17, 0) == AIR
    assert world.get_block(-60, 16, 0) == AIR
    assert world.get_block(-60, 20, 0) == AIR
    # Original side/front wall bands remain.
    assert world.get_block(-37, 15, 6) == GRAY
    assert world.get_block(-37, 16, 6) == LIGHT_GRAY
    assert world.get_block(-37, 17, 6) == WHITE
    # Doorway through X = -37 wall.
    for z in (2, 3):
        assert world.get_block(-37, 14, z) == STOP_MARKER
        assert world.get_block(-37, 15, z) == AIR
        assert world.get_block(-37, 16, z) == AIR
        assert world.get_block(-37, 17, z) == SEA
    for z in (1, 4):
        for y in (15, 16):
            assert world.get_block(-37, y, z) == STOP_MARKER
    # Shuttle body, nose, windows, rear glow and partial detail.
    for x in range(-49, -42):
        for z in range(-2, 3):
            assert world.get_block(x, 16, z) == GRAY
            assert world.get_block(x, 17, z) == WHITE
    for z in (-1, 0, 1):
        assert world.get_block(-42, 17, z) == WHITE
        assert world.get_block(-42, 18, z) == LIGHT_BLUE
        assert world.get_block(-50, 17, z) == SEA
    for x in (-47, -46, -45):
        assert world.get_block(x, 18, 2) == LIGHT_BLUE
        assert world.get_block(x, 18, -2) == LIGHT_BLUE
    for side in (-4, 4):
        for x in (-47, -46, -45):
            assert world.get_block(x, 17, side) == LIGHT_GRAY
        assert world.get_block(-46, 18, side) == BLUE
        assert world.get_block(-45, 18, side) == BLUE
        assert world.get_block(-44, 17, side) == SEA
    assert world.get_block(-45, 18, 0) in PARTIAL_STATES
    assert world.get_block(-44, 18, -1) in PARTIAL_STATES
    # Suspended hanging lights inside the bay and extension.
    lights = [
        k
        for k, state in world.blocks.items()
        if state == SEA and -72 <= k[0] <= -38 and 15 <= k[1] <= 21 and -8 <= k[2] <= 8
    ]
    assert len(lights) >= 20
    # Hatch exterior skin is intact (protected).
    assert world.get_block(-74, 17, 0) == BLACK


def test_shuttlebay_walkability_to_hatch(ctx):
    world = ctx["world"]

    def stand_height(x, z):
        for y in (15, 14):
            state = world.get_block(x, y, z)
            if state != AIR:
                return y + 0.5 if state in PARTIAL_STATES else y + 1.0
        return None

    def clear(x, z, h):
        for y in range(int(h + 0.01), int(h + 1.9) + 1):
            state = world.get_block(x, y, z)
            if state != AIR and not (y == int(h) and state in PARTIAL_STATES):
                return False
        return True

    def flood(start):
        queue = deque([start])
        seen = {start}
        while queue:
            x, z = queue.popleft()
            hx = stand_height(x, z)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if not (SHUTTLEBAY_EXTENSION_X0 <= nx <= -38 and -8 <= nz <= 8):
                    continue
                if (nx, nz) in seen:
                    continue
                nh = stand_height(nx, nz)
                if nh is None or nh - hx > 0.6 or nh - hx < -3:
                    continue
                if not clear(nx, nz, nh):
                    continue
                seen.add((nx, nz))
                queue.append((nx, nz))
        return seen

    seen = flood((-38, 2))
    assert len(seen) > 400
    # Reaches the inside of the exterior hatch at the far aft end.
    assert (-72, 0) in seen
    assert (-73, 0) in seen
    assert min(x for x, _z in seen) == SHUTTLEBAY_EXTENSION_X0
    # Room around the shuttle to the bay's side aisles.
    for target in ((-51, -6), (-51, 6), (-45, 5), (-40, -6), (-65, 0)):
        assert target in seen, f"shuttlebay point {target} unreachable"
    # Every reachable standing cell is lit >= 8 at feet and head.
    for x, z in seen:
        h = stand_height(x, z)
        feet = math.ceil(h)
        assert _light(ctx, x, feet, z) >= 8, f"shuttlebay dark at {(x, feet, z)}"
        assert _light(ctx, x, feet + 1, z) >= 8, f"shuttlebay dark head at {(x, feet + 1, z)}"


def test_aft_branch_corridor_and_connection(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    f = BRANCH_CORRIDOR_FLOOR
    x0, x1 = BRANCH_CORRIDOR_X
    assert world.get_block(-37, f, 2) == STOP_MARKER
    for x in (x0, -20, 0, 18, x1):
        for z in BRANCH_CORRIDOR_Z:
            assert world.get_block(x, f, z) in {CORRIDOR_FLOOR, STOP_MARKER}
            for y in (f + 1, f + 2):
                assert world.get_block(x, y, z) == AIR
    for x, z in BRANCH_CORRIDOR_CONNECTOR:
        assert world.get_block(x, f, z) == CORRIDOR_FLOOR
        for y in (f + 1, f + 2):
            assert world.get_block(x, y, z) == AIR
    # Both side walls are built (z = 4 and z = 1 except the connector).
    footprints = ctx["footprints"]
    for x in range(x0 + 1, x1 + 1):
        if (x, 4) in footprints[f]:
            for dy in (1, 2, 3):
                assert world.get_block(x, f + dy, 4) != AIR
        if (x, 1) in footprints[f] and x not in (19, 20):
            key = (x, f + 1, 1)
            if key not in protected:
                assert world.get_block(*(x, f + 1, 1)) != AIR
    # Ceiling lights in the deck-18 slab; x range stops before engineering.
    assert world.get_block(-35, 18, 2) == LIT
    assert world.get_block(-31, 18, 3) == LIT
    assert world.get_block(17, 18, 3) == LIT
    for x in (18, 19, 20):
        for z in (1, 2, 3):
            assert world.get_block(x, 18, z) != SEA
    # Walk from the M3 trunk corridor through the connector and branch to the bay.
    allowed = (
        {(x, z) for x in range(x0, x1 + 1) for z in BRANCH_CORRIDOR_Z}
        | set(BRANCH_CORRIDOR_CONNECTOR)
        | {(20, 0), (20, -1)}
        | {(-38, 2), (-38, 3)}
    )
    reached = _bfs(world, f, (20, 0), allowed)
    for target in ((-37, 2), (-37, 3), (-38, 2), (-38, 3)):
        assert target in reached
    for x in range(x0, x1 + 1):
        for z in BRANCH_CORRIDOR_Z:
            assert _light(ctx, x, f + 1, z) >= 8
            assert _light(ctx, x, f + 2, z) >= 8


# ---------------------------------------------------------------------------
# Temporary stairs, floor numbers, nacelle interiors and interior lighting
# ---------------------------------------------------------------------------
def test_stairs_across_all_fifteen_deck_transitions(ctx):
    world = ctx["world"]
    flights = [(2, 14, 2)]
    flights += [(f, 20, -3) for f in range(6, 50, 4)]
    flights += [(f, 75, -3) for f in (50, 54, 58)]
    assert len(flights) == 15
    expected_state = (
        "minecraft:quartz_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]"
    )
    stair_cells = set()
    for f_low, x0, z in flights:
        f_high = f_low + 4
        for k in range(4):
            key = (x0 + k, f_low + 1 + k, z)
            assert world.get_block(*key) == expected_state, f"missing stair at {key}"
            stair_cells.add(key)
        for x in (x0 + 1, x0 + 2):
            assert world.get_block(x, f_high, z) == AIR, f"upper slab hole missing at {(x, f_high, z)}"
        assert world.get_block(x0, f_low, z) != AIR
    all_stairs = {
        k for k, s in world.blocks.items() if "stairs[facing=east,half=bottom" in s
    }
    assert stair_cells <= all_stairs
    assert len(stair_cells) == 60
    for key in stair_cells:
        assert _light(ctx, *key) >= 8, f"stair dark at {key}"


def test_floor_numbers_at_all_nineteen_stops(ctx):
    world = ctx["world"]
    found = 0
    for shaft in SHAFTS:
        for f in shaft.stops:
            text = deck_short_label(f)
            offsets = _glyph_offsets(text)
            width = floor_number_width(text)
            if f == 62:
                cells = [(75 + col, f, 4 - row) for col, row in offsets]
                assert all(world.get_block(*c) == BLACK for c in cells)
                found += 1
                continue
            floor_cells, _ = ctx["corridors"][f]
            xs = [x for x, _z in floor_cells]
            lo, hi = min(xs), max(xs)
            matches = []
            for z in (1, -2):
                for start in range(lo, hi - width + 2):
                    if abs(start + width // 2 - shaft.threshold_x) > 12:
                        continue
                    cells = [
                        (
                            start + (width - 1 - col) if z == 1 else start + col,
                            f + 3 - row,
                            z,
                        )
                        for col, row in offsets
                    ]
                    if all(world.get_block(*c) == BLACK for c in cells):
                        matches.append((z, start))
            assert matches, f"floor number {f} missing near {shaft.name} stop"
            found += 1
    assert found == 19


def test_nacelle_interiors_hollow_lit_and_skin_intact(ctx):
    world = ctx["world"]
    m2_blocks = ctx["m2_blocks"]
    protected = ctx["protected"]
    carved = []
    for (x, y, z), state in m2_blocks.items():
        if (
            NACELLE_INTERIOR_X[0] <= x <= NACELLE_INTERIOR_X[1]
            and NACELLE_INTERIOR_Y[0] <= y <= NACELLE_INTERIOR_Y[1]
            and NACELLE_INTERIOR_Z[0] <= abs(z) <= NACELLE_INTERIOR_Z[1]
            and world.get_block(x, y, z) == AIR
        ):
            carved.append((x, y, z))
            assert (x, y, z) not in protected
            assert "glass" not in state and "sea_lantern" not in state
    assert len(carved) > 7_000
    assert any(z > 0 for _, _, z in carved)
    assert any(z < 0 for _, _, z in carved)
    lights = [
        k
        for k, s in world.blocks.items()
        if s == SEA
        and 63 == k[1]
        and NACELLE_INTERIOR_X[0] <= k[0] <= NACELLE_INTERIOR_X[1]
        and abs(k[2]) == 50
    ]
    assert len(lights) >= 30
    changed = [k for k in protected if world.blocks.get(k) != m2_blocks[k]]
    assert not changed


def test_interior_lighting_no_reachable_cell_below_eight(ctx):
    world = ctx["world"]
    # Corridors on every deck.
    for f, (floor_cells, _lights) in ctx["corridors"].items():
        for x, z in floor_cells:
            assert _light(ctx, x, f + 1, z) >= 8, f"dark corridor at {(x, f + 1, z)}"
            assert _light(ctx, x, f + 2, z) >= 8, f"dark corridor at {(x, f + 2, z)}"
    # Single-floor rooms.
    for room in SINGLE_FLOOR_ROOMS:
        f = room.floors[0]
        for x, z in _rect_cells(room.interior):
            if _walk_ok(world, f, x, z):
                assert _light(ctx, x, f + 1, z) >= 8, f"{room.name} dark at {(x, f + 1, z)}"
                assert _light(ctx, x, f + 2, z) >= 8, f"{room.name} dark at {(x, f + 2, z)}"
    # Engineering on both decks.
    _region, interior = engineering_cells(ctx["footprints"])
    for f in (18, 22):
        for x, z in interior:
            if _walk_ok(world, f, x, z):
                assert _light(ctx, x, f + 1, z) >= 8, f"engineering {f} dark at {(x, f + 1, z)}"
                assert _light(ctx, x, f + 2, z) >= 8, f"engineering {f} dark at {(x, f + 2, z)}"
    # Bridge.
    for x, z in ctx["footprints"][62]:
        if _walk_ok(world, 62, x, z):
            assert _light(ctx, x, 63, z) >= 8
            assert _light(ctx, x, 64, z) >= 8
