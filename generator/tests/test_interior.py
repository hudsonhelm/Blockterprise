from __future__ import annotations

import pytest

from enterprise_a.exterior import build_exterior
from enterprise_a.interior import (
    AIR,
    CORRIDOR_FLOOR,
    CORRIDOR_Z,
    DECK_FLOOR,
    DECK_LEVELS,
    DECK_SPACING,
    INTERIOR_PALETTE,
    SHAFT_CAP,
    SHAFTS,
    SHAFT_SAUCER,
    SHAFT_TRUNK,
    SHAFT_WALL,
    STOP_LIGHT,
    CORRIDOR_LIGHT,
    STOP_MARKER,
    build_interior,
    compute_corridors,
    compute_deck_footprints,
    compute_protected,
    corridor_wall_cells,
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
    build_silhouette_parts,
)

SLAB_STATES = {
    DECK_FLOOR,
    CORRIDOR_FLOOR,
    STOP_MARKER,
    STOP_LIGHT,
    CORRIDOR_LIGHT,
    SHAFT_WALL,
    SHAFT_CAP,
}


@pytest.fixture(scope="module")
def ctx():
    m2 = build_exterior()
    m2_blocks = dict(m2.blocks)
    world = build_interior()
    protected = compute_protected(m2_blocks)
    _m1, parts = build_silhouette_parts()
    footprints = compute_deck_footprints(m2_blocks, parts, protected)
    corridors = compute_corridors(footprints)
    walls = corridor_wall_cells(footprints, corridors)
    return {
        "m2_blocks": m2_blocks,
        "m2": m2,
        "world": world,
        "protected": protected,
        "parts": parts,
        "footprints": footprints,
        "corridors": corridors,
        "walls": walls,
    }


def _shaft_inner_at(x: int, y: int, z: int) -> bool:
    for shaft in SHAFTS:
        if (x, z) in shaft.interior_cells() and shaft.first_air_y <= y <= shaft.last_air_y:
            return True
    return False


def test_envelope_and_size_unchanged(ctx):
    stats = block_stats(ctx["world"])
    assert stats["bbox"] == {
        "x": [X_MIN, X_MAX],
        "y": [Y_MIN, Y_MAX],
        "z": [Z_MIN, Z_MAX],
    }
    assert stats["size"] == {"x": LENGTH, "y": HEIGHT, "z": BEAM}
    assert (LENGTH, HEIGHT, BEAM) == (305, 71, 141)
    assert 160_000 < stats["blocks"] < 185_000
    for (x, y, z) in ctx["world"].blocks:
        assert X_MIN <= x <= X_MAX
        assert Y_MIN <= y <= Y_MAX
        assert Z_MIN <= z <= Z_MAX


def test_m2_exterior_surface_and_glow_blocks_unchanged(ctx):
    m2_blocks = ctx["m2_blocks"]
    protected = ctx["protected"]
    blocks = ctx["world"].blocks
    # Only interior M2 blocks were removed; nothing was placed into M2 air,
    # so the deflector bowl and all exterior air boundaries stay intact.
    assert set(blocks) <= set(m2_blocks)
    removed = set(m2_blocks) - set(blocks)
    assert len(removed) > 100_000
    changed = [k for k in protected if blocks.get(k) != m2_blocks[k]]
    assert not changed, f"{len(changed)} protected exterior blocks changed, e.g. {changed[:5]}"
    assert len(protected) > 59_000
    assert not (removed & protected)


def test_air_boundaries_preserved(ctx):
    world = ctx["world"]
    assert world.get_block(153, 53, 0) == AIR
    assert world.get_block(-153, 61, 49) == AIR
    assert world.get_block(82, 53, 71) == AIR
    assert world.get_block(82, 71, 0) == AIR
    assert world.get_block(0, -1, 0) == AIR
    assert world.get_block(-80, 62, 43) == AIR
    assert world.get_block(0, 16, 17) == AIR
    # Carved deflector bowl stays open air with its glow still behind glass.
    assert world.get_block(37, 18, 0) == AIR
    assert world.get_block(33, 18, 0) == "minecraft:sea_lantern"


def test_m3_palette_adds_only_yellow_concrete(ctx):
    m2_states = set(ctx["m2_blocks"].values())
    m3_states = set(ctx["world"].blocks.values())
    assert m3_states == m2_states | {STOP_MARKER}
    assert INTERIOR_PALETTE <= m3_states
    assert m3_states <= m2_states | INTERIOR_PALETTE
    counts = block_stats(ctx["world"])["by_state"]
    assert counts[STOP_MARKER] == 116
    assert counts[STOP_LIGHT] > 400
    assert counts[CORRIDOR_LIGHT] > 250
    assert counts[DECK_FLOOR] > 50_000
    assert counts[CORRIDOR_FLOOR] > 3_000
    assert counts[SHAFT_WALL] > 10_000


def test_deck_grid_has_sixteen_four_block_levels(ctx):
    assert DECK_LEVELS == tuple(range(2, 63, 4))
    assert len(DECK_LEVELS) == 16
    assert DECK_SPACING == 4
    assert set(ctx["footprints"]) == set(DECK_LEVELS)
    for f in DECK_LEVELS:
        assert len(ctx["footprints"][f]) >= 200, f"deck {f} footprint too small"


def test_deck_shells_carve_three_clear_blocks_and_slabs(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    footprints = ctx["footprints"]
    walls = ctx["walls"]
    wall_states = {"minecraft:gray_concrete", "minecraft:white_concrete", "minecraft:light_gray_concrete"}
    for f in DECK_LEVELS:
        wall_cells = walls[f]
        for x, z in footprints[f]:
            for y in (f + 1, f + 2, f + 3):
                state = world.get_block(x, y, z)
                allowed = {AIR, SHAFT_WALL, STOP_MARKER, STOP_LIGHT}
                if (x, z) in wall_cells:
                    allowed |= wall_states
                assert state in allowed, (
                    f"unexpected clear-layer block at {(x, y, z)}: {state}"
                )
            for slab_y in (f, f + DECK_SPACING):
                state = world.get_block(x, slab_y, z)
                if _shaft_inner_at(x, slab_y, z):
                    assert state == AIR, f"shaft column blocked at {(x, slab_y, z)}"
                else:
                    assert state != AIR, f"missing slab at {(x, slab_y, z)}"
                    if (x, slab_y, z) not in protected:
                        assert state in SLAB_STATES, (
                            f"leftover hull state inside deck slab at {(x, slab_y, z)}: {state}"
                        )


def test_deck_anchor_samples(ctx):
    world = ctx["world"]
    # Open placeholder shell on deck 50 away from the corridor/shaft.
    assert world.get_block(50, 50, -10) == DECK_FLOOR
    assert world.get_block(50, 51, -10) == AIR
    assert world.get_block(50, 53, -10) == AIR
    assert world.get_block(50, 54, -10) == DECK_FLOOR
    # Top bridge deck shell (floor 62) inside the bridge dome.
    assert world.get_block(85, 62, 0) == DECK_FLOOR
    assert world.get_block(85, 63, 0) == AIR
    assert world.get_block(85, 64, 0) == AIR
    assert world.get_block(85, 65, 0) == AIR
    assert world.get_block(85, 66, 0) == DECK_FLOOR
    # Deck 2 hull shell.
    assert world.get_block(-8, 2, 0) == DECK_FLOOR
    assert world.get_block(-8, 3, 0) == AIR
    assert world.get_block(-8, 4, 0) == AIR
    assert world.get_block(-8, 5, 0) == AIR


def test_corridors_are_walkable_with_three_block_headroom(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    corridors = ctx["corridors"]
    assert set(corridors) == set(DECK_LEVELS)
    for f in DECK_LEVELS:
        floor_cells, light_cells = corridors[f]
        assert floor_cells, f"deck {f} has no corridor"
        for x, z in floor_cells:
            assert world.get_block(x, f, z) != AIR, f"corridor floor missing at {(x, f, z)}"
            for y in (f + 1, f + 2, f + 3):
                assert world.get_block(x, y, z) == AIR, (
                    f"corridor blocked at {(x, y, z)}: {world.get_block(x, y, z)}"
                )
            if (x, f, z) not in protected:
                # CORRIDOR_LIGHT tiles are ceiling lights of the deck below (the
                # same block is this deck's floor); STOP_MARKER is a threshold.
                assert world.get_block(x, f, z) in {CORRIDOR_FLOOR, STOP_MARKER, CORRIDOR_LIGHT}
        applied_lights = 0
        for x, y, z in light_cells:
            if (x, y, z) in protected:
                continue
            state = world.get_block(x, y, z)
            # A stop threshold slab of the deck above may override a light.
            assert state in {CORRIDOR_LIGHT, STOP_MARKER}, f"corridor light missing at {(x, y, z)}"
            if state == CORRIDOR_LIGHT:
                applied_lights += 1
        assert applied_lights >= 1, f"deck {f} has no corridor ceiling light"


def test_deck_50_corridor_connects_both_shafts(ctx):
    floor_cells, _lights = ctx["corridors"][50]
    rows = {z for _x, z in floor_cells}
    assert rows == set(CORRIDOR_Z)
    xs = sorted(x for x, z in floor_cells if z == 0)
    assert xs == list(range(19, 80))  # trunk threshold x=19 to saucer threshold x=79
    for x in range(20, 79):
        assert ctx["world"].get_block(x, 50, -1) in {
            CORRIDOR_FLOOR,
            STOP_LIGHT,
    CORRIDOR_LIGHT,
        }
        assert ctx["world"].get_block(x, 51, -1) == AIR
        assert ctx["world"].get_block(x, 52, -1) == AIR
        assert ctx["world"].get_block(x, 53, -1) == AIR


def test_shafts_cover_every_deck(ctx):
    assert SHAFTS == (SHAFT_TRUNK, SHAFT_SAUCER)
    assert SHAFT_TRUNK.stops == tuple(range(2, 51, 4))
    assert SHAFT_SAUCER.stops == tuple(range(42, 63, 4))
    assert set(SHAFT_TRUNK.stops) | set(SHAFT_SAUCER.stops) == set(DECK_LEVELS)
    assert len(SHAFT_TRUNK.stops) == 13
    assert len(SHAFT_SAUCER.stops) == 6


def test_shaft_columns_clear_and_sealed(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    for shaft in SHAFTS:
        inner = shaft.interior_cells()
        walls = shaft.wall_cells()
        # Continuous 2x2 open column from the first stop to the top stop.
        for y in range(shaft.first_air_y, shaft.last_air_y + 1):
            for x, z in inner:
                assert world.get_block(x, y, z) == AIR, (
                    f"{shaft.name} shaft blocked at {(x, y, z)}"
                )
        # Bottom closure and top cap.
        for x, z in inner:
            assert world.get_block(x, shaft.first_floor, z) != AIR
            assert world.get_block(x, shaft.cap_y, z) != AIR
        # Wall ring is solid except for the 2x2 doorways at stops.
        for y in range(shaft.first_floor, shaft.last_air_y + 1):
            for x, z in walls:
                state = world.get_block(x, y, z)
                if state == AIR:
                    is_door = any(
                        (x, y, z) in shaft.door_cells(f) for f in shaft.stops
                    )
                    assert is_door, f"{shaft.name} shaft wall leak at {(x, y, z)}"
                elif (x, y, z) not in protected:
                    assert state in {SHAFT_WALL, STOP_MARKER, STOP_LIGHT}


def test_shaft_stop_markers_on_every_stop(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    stops_total = 0
    for shaft in SHAFTS:
        # First stop bottom closure / cap sanity (already checked above).
        for f in shaft.stops:
            stops_total += 1
            for x, y, z in shaft.door_cells(f):
                assert world.get_block(x, y, z) == AIR, (
                    f"{shaft.name} stop {f} door blocked at {(x, y, z)}"
                )
            for x, y, z in shaft.lintel_cells(f):
                if (x, y, z) not in protected:
                    assert world.get_block(x, y, z) == STOP_LIGHT, (
                        f"{shaft.name} stop {f} lintel missing at {(x, y, z)}"
                    )
            for x, y, z in shaft.jamb_cells(f):
                if (x, y, z) not in protected:
                    assert world.get_block(x, y, z) == STOP_MARKER, (
                        f"{shaft.name} stop {f} jamb marker missing at {(x, y, z)}"
                    )
            for x, z in shaft.threshold_cells():
                state = world.get_block(x, f, z)
                if (x, f, z) in protected:  # trunk shaft floor-2 keel skin
                    assert state != AIR
                else:
                    assert state == STOP_MARKER, (
                        f"{shaft.name} stop {f} threshold marker missing at {(x, f, z)}"
                    )
    assert stops_total == 19


def test_interior_does_not_change_nacelles_or_pylons(ctx):
    world = ctx["world"]
    m2_blocks = ctx["m2_blocks"]
    protected = ctx["protected"]
    changed_non_protected = [
        k
        for k in set(world.blocks) | set(m2_blocks)
        if world.blocks.get(k) != m2_blocks.get(k) and k not in protected
    ]
    # Every changed block must be inside the carvable parts.
    for x, y, z in changed_non_protected:
        label = ctx["parts"].get((x, y, z))
        assert label in {"saucer", "hull", "neck", "bridge"}, (
            f"changed block outside carvable parts at {(x, y, z)}: {label}"
        )
