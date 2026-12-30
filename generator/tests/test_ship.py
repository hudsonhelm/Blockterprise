from __future__ import annotations

import pytest

from enterprise_a.ship import (
    BEAM,
    HEIGHT,
    HULL_PYLON,
    HULL_SAUCER,
    HULL_SECONDARY,
    LENGTH,
    X_MAX,
    X_MIN,
    Y_MAX,
    Y_MIN,
    Z_MAX,
    Z_MIN,
    block_stats,
    build_silhouette,
)


@pytest.fixture(scope="module")
def world():
    return build_silhouette()


def test_envelope_and_size(world):
    stats = block_stats(world)
    assert stats["bbox"] == {
        "x": [X_MIN, X_MAX],
        "y": [Y_MIN, Y_MAX],
        "z": [Z_MIN, Z_MAX],
    }
    assert stats["size"] == {"x": LENGTH, "y": HEIGHT, "z": BEAM}
    assert (LENGTH, HEIGHT, BEAM) == (305, 71, 141)
    assert stats["blocks"] == len(world.blocks) > 250_000


def test_only_m1_palette_materials(world):
    stats = block_stats(world)
    assert set(stats["by_state"]) == {HULL_SAUCER, HULL_SECONDARY, HULL_PYLON}
    assert all(count > 0 for count in stats["by_state"].values())


def test_symmetric_about_centreline(world):
    blocks = world.blocks
    for (x, y, z), state in blocks.items():
        assert blocks.get((x, y, -z)) == state, f"asymmetric at {(x, y, z)}"


def test_keel_and_top_envelope(world):
    assert world.get_block(0, 0, 0) == HULL_SECONDARY
    assert not any(y < Y_MIN for (_, y, _) in world.blocks)
    assert not any(y > Y_MAX for (_, y, _) in world.blocks)
    assert world.get_block(82, 70, 0) == HULL_SECONDARY
    assert world.get_block(82, 71, 0) == "minecraft:air"


def test_saucer_disc_and_rim(world):
    # Circular primary hull: radius 70.5 around X=82, Z=0.
    assert world.get_block(152, 53, 0) == HULL_SAUCER
    assert world.get_block(153, 53, 0) == "minecraft:air"
    assert world.get_block(82, 53, 70) == HULL_SAUCER
    assert world.get_block(82, 53, 71) == "minecraft:air"
    assert world.get_block(82, 54, 0) == HULL_SAUCER
    # Thin rim and domed top: centre top is white hull below the bridge dome,
    # and the saucer top drops toward the rim.
    assert world.get_block(82, 60, 0) == HULL_SAUCER
    assert world.get_block(82, 51, 70) == HULL_SAUCER
    assert world.get_block(82, 55, 70) == HULL_SAUCER
    assert world.get_block(82, 50, 70) == "minecraft:air"
    assert world.get_block(82, 57, 70) == "minecraft:air"
    assert world.get_block(82, 39, 0) == HULL_SECONDARY  # lower sensor dome


def test_secondary_hull_and_deflector_face(world):
    # Engineering hull keel, aft tip, width and forward deflector face.
    assert world.get_block(0, 0, 0) == HULL_SECONDARY
    assert world.get_block(-74, 17, 0) == HULL_SECONDARY
    assert world.get_block(-75, 17, 0) == "minecraft:air"
    assert world.get_block(0, 16, 16) == HULL_SECONDARY
    assert world.get_block(0, 16, 17) == "minecraft:air"
    assert world.get_block(37, 18, 0) == HULL_SECONDARY
    assert world.get_block(37, 10, 0) == HULL_SECONDARY
    assert world.get_block(38, 18, 0) == "minecraft:air"


def test_dorsal_neck_between_hull_and_saucer(world):
    assert world.get_block(25, 45, 0) == HULL_SECONDARY
    assert world.get_block(25, 45, 8) == HULL_SECONDARY
    assert world.get_block(25, 45, 10) == "minecraft:air"


def test_swept_pylons(world):
    # Blade midway between hull and nacelle on both sides.
    assert world.get_block(-45, 42, 30) == HULL_PYLON
    assert world.get_block(-45, 42, -30) == HULL_PYLON
    # Gap between the blade and the hull axis at the same height.
    assert world.get_block(-20, 45, 30) == "minecraft:air"


def test_warp_nacelles(world):
    # Full section 13 wide x 16 tall, level with the saucer rim, inboard.
    assert world.get_block(-80, 62, 50) == HULL_SAUCER
    assert world.get_block(-80, 62, -50) == HULL_SAUCER
    assert world.get_block(-80, 62, 44) == HULL_SAUCER
    assert world.get_block(-80, 62, 56) == HULL_SAUCER
    assert world.get_block(-80, 62, 43) == "minecraft:air"
    assert world.get_block(-80, 62, 57) == "minecraft:air"
    assert world.get_block(-80, 53, 50) == "minecraft:air"
    assert world.get_block(-80, 70, 50) == "minecraft:air"
    # Aft tip at X=-152, bow cap at X=-1 with the bottom cut upward.
    assert world.get_block(-152, 61, 49) == HULL_SAUCER
    assert world.get_block(-153, 61, 49) == "minecraft:air"
    assert world.get_block(-1, 65, 49) == HULL_SAUCER
    assert world.get_block(-1, 64, 49) == "minecraft:air"
    assert world.get_block(0, 62, 50) == "minecraft:air"
