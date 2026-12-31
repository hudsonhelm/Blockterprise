from __future__ import annotations

import pytest

from enterprise_a.exterior import (
    BLACK,
    BLUE,
    EXTERIOR_PALETTE,
    GRAY,
    LIGHT_BLUE,
    LIGHT_GRAY,
    LIME,
    ORANGE,
    QUARTZ,
    RED,
    REGISTRY_TEXT,
    REGISTRY_UNDERSIDE_X0,
    REGISTRY_UNDERSIDE_X1,
    REGISTRY_UNDERSIDE_Z0,
    REGISTRY_UNDERSIDE_Z1,
    SEA,
    WHITE,
    build_exterior,
    text_pixels,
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
    build_silhouette,
    build_silhouette_parts,
)

LIT = "minecraft:pearlescent_froglight"
AIR = "minecraft:air"


@pytest.fixture(scope="module")
def world():
    return build_exterior()


def test_build_silhouette_parts_matches_m1():
    # The M2 helper must not alter the M1 world in any way.
    plain = build_silhouette()
    world, parts = build_silhouette_parts()
    assert world.blocks == plain.blocks
    assert len(parts) == len(world.blocks)
    assert set(parts) == set(world.blocks)


def test_envelope_and_size_unchanged(world):
    stats = block_stats(world)
    assert stats["bbox"] == {
        "x": [X_MIN, X_MAX],
        "y": [Y_MIN, Y_MAX],
        "z": [Z_MIN, Z_MAX],
    }
    assert stats["size"] == {"x": LENGTH, "y": HEIGHT, "z": BEAM}
    assert (LENGTH, HEIGHT, BEAM) == (305, 71, 141)
    assert 280_000 < stats["blocks"] <= 290_000
    for (x, y, z) in world.blocks:
        assert X_MIN <= x <= X_MAX
        assert Y_MIN <= y <= Y_MAX
        assert Z_MIN <= z <= Z_MAX


def test_only_exterior_palette_materials(world):
    stats = block_stats(world)
    assert set(stats["by_state"]) == EXTERIOR_PALETTE
    assert all(count > 0 for count in stats["by_state"].values())
    # Bulk of the hull is the white/quartz/light-gray plating.
    assert stats["by_state"][WHITE] > 150_000
    assert stats["by_state"][QUARTZ] > 10_000
    assert stats["by_state"][LIGHT_GRAY] > 50_000
    assert stats["by_state"][GRAY] > 1_000


def test_air_boundaries_preserved(world):
    assert world.get_block(153, 53, 0) == AIR
    assert world.get_block(-153, 61, 49) == AIR
    assert world.get_block(82, 53, 71) == AIR
    assert world.get_block(82, 71, 0) == AIR
    assert world.get_block(0, -1, 0) == AIR
    assert world.get_block(-80, 62, 43) == AIR
    assert world.get_block(0, 16, 17) == AIR


def test_torpedo_bay_two_forward_tubes(world):
    from enterprise_a.ship import TORPEDO_MOUTH_Z, TORPEDO_X_MAX

    # Raised launcher housing on the forward hull top, with a solid roof and
    # a framed forward plate at x = TORPEDO_X_MAX (35).
    assert world.get_block(33, 30, 0) != AIR
    assert world.get_block(35, 30, 0) == GRAY
    for z in range(-4, 5):
        assert world.get_block(35, 30, z) != AIR, f"missing torpedo lintel at z={z}"
    for z in (-4, -1, 0, 1, 4):
        assert world.get_block(35, 28, z) == LIGHT_GRAY
        assert world.get_block(35, 29, z) == LIGHT_GRAY

    # Two separate framed 2x2 dark tube recesses, one on each side.
    for z in TORPEDO_MOUTH_Z:
        for y in (28, 29):
            assert world.get_block(TORPEDO_X_MAX, y, z) == AIR, (
                f"torpedo mouth blocked at z={z} y={y}"
            )
            assert world.get_block(TORPEDO_X_MAX - 1, y, z) in {BLACK, SEA}
    for z in (-3, -2, 2, 3):
        assert world.get_block(TORPEDO_X_MAX - 1, 28, z) == BLACK
        expected = SEA if z in (-2, 2) else BLACK
        assert world.get_block(TORPEDO_X_MAX - 1, 29, z) == expected
    for sign in (1, -1):
        assert world.get_block(TORPEDO_X_MAX, 28, 2 * sign) == AIR
        assert world.get_block(TORPEDO_X_MAX, 29, 3 * sign) == AIR
        assert world.get_block(TORPEDO_X_MAX + 1, 29, 2 * sign) == AIR


def test_deflector_dish(world):
    # Concave glow bowl carved into the forward secondary-hull face (X=37).
    assert world.get_block(37, 18, 0) == AIR
    assert world.get_block(34, 18, 0) == AIR
    assert world.get_block(33, 18, 0) == SEA
    assert world.get_block(34, 18, 5) == BLUE
    assert world.get_block(32, 18, 0) != AIR  # bowl bottom is only 4 deep
    # Structural housing ring stays on the X=37 face around the bowl.
    assert world.get_block(37, 17, 8) == GRAY
    assert world.get_block(36, 17, 8) == LIGHT_GRAY


def test_warp_grilles_both_nacelles(world):
    for sign in (1, -1):
        assert world.get_block(-135, 60, 44 * sign) == BLUE
        assert world.get_block(-135, 61, 44 * sign) == LIGHT_BLUE
        assert world.get_block(-135, 60, 45 * sign) == SEA
        assert world.get_block(-136, 60, 44 * sign) == GRAY
        assert world.get_block(-135, 59, 44 * sign) == LIGHT_GRAY
    # Warp grille glow must not leak into the gap between nacelle and hull.
    assert world.get_block(-135, 60, 43) == AIR


def test_bussard_collector_caps(world):
    # Refit-era blue radiator-grille caps with a light-gray frame.
    for sign in (1, -1):
        z0 = 46 * sign
        z7 = 53 * sign
        assert world.get_block(-1, 65, z0) == LIGHT_GRAY
        assert world.get_block(-1, 65, z7) == LIGHT_GRAY
        assert world.get_block(-1, 67, z0) == LIGHT_GRAY
        assert world.get_block(-1, 67, z7) == LIGHT_GRAY
        assert world.get_block(-1, 66, 47 * sign) == BLUE
        assert world.get_block(-1, 66, 48 * sign) == LIGHT_BLUE
        assert world.get_block(-2, 66, 49 * sign) == SEA
        assert world.get_block(-2, 66, 52 * sign) == SEA
    assert world.get_block(0, 66, 49) == AIR


def test_impulse_engine_vents(world):
    assert world.get_block(13, 53, 14) == ORANGE
    assert world.get_block(13, 53, 13) == RED
    assert world.get_block(13, 53, -14) == ORANGE
    assert world.get_block(13, 54, 14) == ORANGE
    assert world.get_block(14, 53, 13) == SEA  # glow behind the glass
    vents = [
        (x, y, z)
        for (x, y, z), state in world.blocks.items()
        if state in (ORANGE, RED) and 10 <= x <= 30 and 52 <= y <= 55
    ]
    assert len(vents) == 52
    # Side symmetry of the impulse vent panels.
    assert all((x, y, -z) in set(vents) for x, y, z in vents)


def test_windows(world):
    # Hull flank pair (lit rows and dark panes) on both sides.
    assert world.get_block(-50, 22, -10) == LIT
    assert world.get_block(-50, 22, 10) == LIT
    assert world.get_block(-60, 18, -10) == BLACK
    assert world.get_block(-60, 18, 10) == BLACK
    # Rim band and saucer accent ring.
    assert world.get_block(94, 53, -69) == LIT
    assert world.get_block(94, 53, 69) == LIT
    assert world.get_block(64, 53, 68) == BLACK
    assert world.get_block(28, 56, -26) == LIT
    assert world.get_block(28, 56, 26) == LIT
    # Bridge viewport band at the exposed ring (Y=65).
    assert world.get_block(73, 65, -4) == BLACK
    assert world.get_block(91, 65, 0) == LIT
    assert world.get_block(85, 65, -9) == LIT
    lit = sum(1 for state in world.blocks.values() if state == LIT)
    assert lit > 100


def _registry_targets():
    """Return (underside_targets, flank_targets) derived from the hull."""
    pixels, width = text_pixels(REGISTRY_TEXT)
    world, parts = build_silhouette_parts()
    silhouette = world.blocks
    underside = []
    flanks = []
    for col, row in pixels:
        x = 90 + col
        z = 3 - row
        ys = [y for y in range(Y_MIN, 58) if (x, y, z) in silhouette]
        assert ys, f"no hull column at col={col} row={row}"
        underside.append((x, min(ys), z))
    for side in (1, -1):
        for col, row in pixels:
            x = -110 + (col if side > 0 else width - 1 - col)
            y = 64 - row
            if side > 0:
                zs = [z for z in range(60, 42, -1) if parts.get((x, y, z)) == "nacelle"]
                z = zs[0]
            else:
                zs = [z for z in range(-60, -42) if parts.get((x, y, z)) == "nacelle"]
                z = zs[0]
            flanks.append((side, x, y, z))
    return underside, flanks


def test_registry_lettering(world):
    pixels, width = text_pixels(REGISTRY_TEXT)
    assert width == 59
    assert len(pixels) == 118
    underside, flanks = _registry_targets()

    # Saucer underside, forward of the lower dome; glyph top row maps to +Z.
    for x, y, z in underside:
        assert world.get_block(x, y, z) == BLACK, (
            f"missing saucer registry pixel at (x={x}, y={y}, z={z})"
        )
    # Both nacelle outer flanks; port is mirrored in X so it also reads left-to-right.
    for side, x, y, z in flanks:
        assert world.get_block(x, y, z) == BLACK, (
            f"missing nacelle registry pixel side={side} at (x={x}, y={y}, z={z})"
        )
    # Outside lettering there is no registry ink on the outer flaps.
    assert world.get_block(-51, 64, 56) != BLACK
    assert world.get_block(-52, 64, 56) != BLACK


def test_registry_underside_box_has_only_plating_and_lettering(world):
    underside, _flanks = _registry_targets()
    expected_black = set(underside)
    plating = {WHITE, QUARTZ, LIGHT_GRAY, GRAY, BLACK}
    surface: dict[tuple[int, int], tuple[int, str]] = {}
    for (x, y, z), state in world.blocks.items():
        if (
            REGISTRY_UNDERSIDE_X0 <= x <= REGISTRY_UNDERSIDE_X1
            and REGISTRY_UNDERSIDE_Z0 <= z <= REGISTRY_UNDERSIDE_Z1
            and y < 58
        ):
            assert state in plating, (
                f"window/detail block inside registry box at {(x, y, z)}: {state}"
            )
            if (x, z) not in surface or y < surface[(x, z)][0]:
                surface[(x, z)] = (y, state)
    assert surface, "registry box has no hull surface blocks"
    black_surface = {
        (x, y, z)
        for (x, z), (y, state) in surface.items()
        if state == BLACK
        for z in (z,)
    }
    assert black_surface == expected_black
    # No glowing window states anywhere inside the box.
    for state in (LIT, SEA, BLUE, LIGHT_BLUE, RED, LIME):
        assert all(
            state != s
            for (x, y, z), s in world.blocks.items()
            if REGISTRY_UNDERSIDE_X0 <= x <= REGISTRY_UNDERSIDE_X1
            and REGISTRY_UNDERSIDE_Z0 <= z <= REGISTRY_UNDERSIDE_Z1
            and y < 58
        )


def test_nav_lights(world):
    # Port red (-Z), starboard green/lime (+Z), bow white, nacelle tail whites.
    assert world.get_block(82, 54, -70) == RED
    assert world.get_block(82, 54, -69) == SEA
    assert world.get_block(82, 54, 70) == LIME
    assert world.get_block(82, 54, 69) == SEA
    assert world.get_block(152, 54, 0) == SEA
    assert world.get_block(-152, 61, 49) == SEA
    assert world.get_block(-152, 61, -49) == SEA


def test_domes_detail(world):
    # Bridge dome pearl cap and dark band with lit bow panes.
    assert world.get_block(82, 70, 0) == LIGHT_GRAY
    assert world.get_block(82, 69, 0) == LIGHT_GRAY
    assert world.get_block(82, 65, 0) == LIGHT_GRAY
    # Lower sensor dome: gray housing, glowing blue-white sensor eye.
    assert world.get_block(82, 41, 0) == LIGHT_GRAY
    assert world.get_block(82, 40, 0) == GRAY
    assert world.get_block(82, 39, 0) == SEA
    assert world.get_block(83, 39, 0) == LIGHT_BLUE
    assert world.get_block(82, 40, 1) == SEA


def test_shuttlebay_hatch(world):
    assert world.get_block(-74, 17, 0) == BLACK
    assert world.get_block(-73, 17, 2) == BLACK
    hatch = [
        (x, y, z)
        for (x, y, z), state in world.blocks.items()
        if state == BLACK and x <= -58 and abs(z) <= 5 and 12 <= y <= 22
    ]
    assert len(hatch) >= 30


def test_overall_z_symmetry_except_lettering_and_nav(world):
    blocks = world.blocks
    underside, flanks = _registry_targets()
    exceptions: set[tuple[int, int, int]] = set()
    # Lettering and nav lights are the only intentional asymmetries.
    for side, x, y, z in flanks:
        exceptions.add((x, y, z))
        exceptions.add((x, y, -z))
    for x, y, z in underside:
        exceptions.add((x, y, z))
        exceptions.add((x, y, -z))
    for z in (70, -70):
        exceptions.add((82, 54, z))
    for (x, y, z), state in blocks.items():
        if (x, y, z) in exceptions:
            continue
        assert blocks.get((x, y, -z)) == state, f"asymmetric at {(x, y, z)}"
