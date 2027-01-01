from __future__ import annotations

import io

import nbtlib
import numpy as np
import pytest

from enterprise_a import landscape, m7_layout as L, settlements
from enterprise_a.anvil import (
    MIN_Y,
    build_chunk_nbt,
    encode_chunk,
    read_region_file,
    write_region_file,
)

HAZARD_SUBSTRINGS = (
    "lava",
    "fire",
    "magma",
    "cactus",
    "sweet_berry",
    "powder_snow",
    "campfire",
    "tnt",
    "berry_bush",
)


@pytest.fixture(scope="module")
def m7():
    top_y, water_depth = landscape.generate_fields()
    trees = landscape.plan_trees(top_y, water_depth)
    overlay = settlements.build_overlay()
    return {
        "top_y": top_y,
        "water_depth": water_depth,
        "trees": trees,
        "overlay": overlay,
    }


def test_layout_bounds_anchors_and_chunk_coverage():
    assert L.DESIGN_MIN == -2500 and L.DESIGN_MAX == 2499
    assert L.SIZE == 5000
    assert L.RIM == 12
    assert L.BASE_Y == -20 and L.WALK_Y == -19
    assert L.CHUNK_MIN == -157 and L.CHUNK_MAX == 156
    assert L.APRON == (-256, 255, -176, 175)
    # Chunk coverage fully contains the design area and leaves the rim inside.
    assert L.CHUNK_MIN * 16 <= L.DESIGN_MIN - L.RIM
    assert (L.CHUNK_MAX + 1) * 16 - 1 >= L.DESIGN_MAX + L.RIM
    assert L.MAX_WATER_DEPTH == 3
    assert len(L.PADS) == 3
    for pad in L.PADS:
        x0, x1, z0, z1 = pad
        assert L.DESIGN_MIN < x0 < x1 < L.DESIGN_MAX
        assert L.DESIGN_MIN < z0 < z1 < L.DESIGN_MAX
        # Settlement pads must not overlap the protected M5 apron.
        assert x1 < L.APRON[0] or x0 > L.APRON[1] or z1 < L.APRON[2] or z0 > L.APRON[3]
    # Westmere and Eastfold are mirror/shift twins with identical pad sizes.
    wx0, wx1, wz0, wz1 = L.WESTMERE_PAD
    ex0, ex1, ez0, ez1 = L.EASTFOLD_PAD
    assert (wx1 - wx0, wz1 - wz0) == (ex1 - ex0, ez1 - ez0)
    assert (wx0, wx1) == (-ex1, -ex0)
    assert L.in_apron(-256, -176) and L.in_apron(255, 175)
    assert not L.in_apron(-257, 0) and not L.in_apron(256, 0)
    assert not L.in_apron(0, 176) and not L.in_apron(0, -177)
    # Bridge spans the river inside the design area.
    assert L.BRIDGE_NORTH_Z < L.BRIDGE_SOUTH_Z
    assert L.in_design(L.BRIDGE_X, L.BRIDGE_NORTH_Z)
    assert L.in_design(L.BRIDGE_X, L.BRIDGE_SOUTH_Z)


def test_heightfield_shape_rim_and_pad_flattening(m7):
    top_y = m7["top_y"]
    water = m7["water_depth"]
    assert top_y.shape == (L.SIZE, L.SIZE)
    assert water.shape == (L.SIZE, L.SIZE)

    # Outer rim is exact base grass with no water.
    assert np.all(top_y[: L.RIM, :] == L.BASE_Y)
    assert np.all(top_y[-L.RIM :, :] == L.BASE_Y)
    assert np.all(top_y[:, : L.RIM] == L.BASE_Y)
    assert np.all(top_y[:, -L.RIM :] == L.BASE_Y)
    assert np.all(water[0, :] == 0) and np.all(water[-1, :] == 0)
    assert np.all(water[:, 0] == 0) and np.all(water[:, -1] == 0)

    # Seam columns next to the M5 apron stay at the base flat terrain.
    for x, z in ((256, 0), (-257, 0), (0, 176), (0, -177)):
        assert int(top_y[z - L.DESIGN_MIN, x - L.DESIGN_MIN]) == L.BASE_Y
        assert int(water[z - L.DESIGN_MIN, x - L.DESIGN_MIN]) == 0

    # Settlement pads are completely flat base terrain without water.
    for pad in L.PADS:
        x0, x1, z0, z1 = pad
        sy = slice(z0 - L.DESIGN_MIN, z1 - L.DESIGN_MIN + 1)
        sx = slice(x0 - L.DESIGN_MIN, x1 - L.DESIGN_MIN + 1)
        assert np.all(top_y[sy, sx] == L.BASE_Y)
        assert np.all(water[sy, sx] == 0)

    # Rolling hills exist inside the region but stay capped.
    assert top_y.min() >= L.BASE_Y - L.MAX_WATER_DEPTH
    assert top_y.max() <= L.BASE_Y + 9
    assert int((top_y > L.BASE_Y + 2).sum()) > 10000


def test_water_depth_capped_and_bridge_crossing(m7):
    top_y = m7["top_y"]
    water = m7["water_depth"]
    assert int(water.max()) == L.MAX_WATER_DEPTH
    assert int(water[water > 0].min()) >= 1
    assert int((water > 0).sum()) > 100000
    # For water columns the surface is the base level block and the bed matches.
    rows = water > 0
    assert np.all(
        top_y[rows].astype(np.int16)
        == (L.BASE_Y - water[rows].astype(np.int16))
    )
    # Both lakes and the river are represented.
    for cx, cz, _rx, _rz in L.LAKES:
        assert int(water[cz - L.DESIGN_MIN, cx - L.DESIGN_MIN]) > 0
    zmid = (L.BRIDGE_NORTH_Z + L.BRIDGE_SOUTH_Z) // 2
    # The river crosses the middle of the bridge; the deck spans banks too.
    for z in range(zmid - 5, zmid + 6):
        x0, x1, zz = L.BRIDGE_DECK_X[0], L.BRIDGE_DECK_X[1], z
        depths = water[
            zz - L.DESIGN_MIN,
            x0 - L.DESIGN_MIN : x1 - L.DESIGN_MIN + 1,
        ]
        assert int(depths.max()) >= 1
    assert int(water[zmid - L.DESIGN_MIN, L.BRIDGE_X - L.DESIGN_MIN]) >= 1


def test_trails_are_flattened_to_base(m7):
    top_y = m7["top_y"]
    water = m7["water_depth"]
    for trail in L.TRAILS:
        for (x0, z0), (x1, z1) in zip(trail[:-1], trail[1:]):
            for t in (0.25, 0.5, 0.75):
                x = int(round(x0 + (x1 - x0) * t))
                z = int(round(z0 + (z1 - z0) * t))
                if L.in_apron(x, z):
                    continue
                # Trails stop at the bridge deck; those cells have water below
                # and the plank deck overrides the terrain at Y=-20.
                near_bridge = (
                    L.BRIDGE_DECK_X[0] <= x <= L.BRIDGE_DECK_X[1]
                    and L.BRIDGE_NORTH_Z <= z <= L.BRIDGE_SOUTH_Z
                )
                if not near_bridge:
                    assert int(top_y[z - L.DESIGN_MIN, x - L.DESIGN_MIN]) == L.BASE_Y
                    assert int(water[z - L.DESIGN_MIN, x - L.DESIGN_MIN]) == 0


def test_tree_planning_exclusions_types_and_determinism(m7):
    trees = m7["trees"]
    top_y = m7["top_y"]
    water = m7["water_depth"]
    tx = trees["x"].astype(np.int64)
    tz = trees["z"].astype(np.int64)
    assert len(tx) > 50000
    assert len(set(zip(tx.tolist(), tz.tolist()))) == len(tx)
    assert np.all((tx >= L.DESIGN_MIN + L.RIM) & (tx <= L.DESIGN_MAX - L.RIM))
    assert np.all((tz >= L.DESIGN_MIN + L.RIM) & (tz <= L.DESIGN_MAX - L.RIM))
    assert np.all(water[tz - L.DESIGN_MIN, tx - L.DESIGN_MIN] == 0)
    assert not np.any(
        (tx >= L.APRON[0]) & (tx <= L.APRON[1])
        & (tz >= L.APRON[2]) & (tz <= L.APRON[3])
    )
    for pad in L.PADS:
        x0, x1, z0, z1 = pad
        inside = (tx >= x0 - 4) & (tx <= x1 + 4) & (tz >= z0 - 4) & (tz <= z1 + 4)
        assert not np.any(inside)
    # All five tree types appear with meaningful forest coverage.
    counts = np.bincount(trees["type"], minlength=5)
    assert int(counts.sum()) == len(tx)
    for i, name in enumerate(landscape.WOOD_KIND):
        assert counts[i] > 200, name
    assert counts[landscape.TREE_CHERRY] < counts[landscape.TREE_OAK]
    # Cherry grove core is cherry-only.
    ccx, ccz = L.CHERRY_GROVE_CENTER
    crx, crz = L.CHERRY_GROVE_RADII
    r = np.sqrt(((tx - ccx) / crx) ** 2 + ((tz - ccz) / crz) ** 2)
    core = r < 0.55
    assert np.any(core)
    assert np.all(trees["type"][core] == landscape.TREE_CHERRY)
    # Heights follow type ranges and base_y matches the height field.
    assert np.all(trees["height"] >= 5)
    assert np.all(trees["height"] <= 11)
    assert np.all(
        trees["base_y"].astype(np.int16)
        == top_y[tz - L.DESIGN_MIN, tx - L.DESIGN_MIN].astype(np.int16)
    )
    # Deterministic regeneration produces identical records.
    again = landscape.plan_trees(top_y, water)
    for key in ("x", "z", "type", "height", "seed", "base_y"):
        assert np.array_equal(trees[key], again[key])


def test_overlay_structures_anchors_and_no_apron(m7):
    ov = m7["overlay"]
    assert len(ov.blocks) > 20000
    assert len(ov.building_rects) == 20
    assert len(ov.pen_rects) == 10
    for (x, y, z), state in ov.blocks.items():
        assert L.in_design(x, z)
        assert not L.in_apron(x, z), (x, y, z)
        assert state != "minecraft:air"
    # Every overlay key stays within the landscape block-height band.
    ys = [y for _x, y, _z in ov.blocks]
    assert min(ys) == L.BASE_Y
    assert max(ys) <= L.BASE_Y + 9  # tallest stepped roof apex (21x21 house)

    # Village anchors.
    assert ov.get(-300, L.BASE_Y, 575) == settlements.PATH
    assert ov.get(-306, L.WALK_Y, 569) == settlements.BELL_STATE
    assert ov.get(-312, L.WALK_Y + 2, 563) == settlements.PLANKS["oak"]
    assert ov.get(-352, L.WALK_Y + 2, 620) == settlements.PLANKS["spruce"]
    assert ov.get(-227, L.BASE_Y, 550) == settlements.WATER
    assert ov.get(-226, L.WALK_Y, 550) == settlements.WHEAT
    assert ov.get(-236, L.BASE_Y, 535) == settlements.FARMLAND
    # Bridge deck and railings from end to end.
    for z in range(L.BRIDGE_NORTH_Z, L.BRIDGE_SOUTH_Z + 1):
        for x in range(L.BRIDGE_DECK_X[0], L.BRIDGE_DECK_X[1] + 1):
            assert ov.get(x, L.BASE_Y, z) == settlements.PLANKS["oak"]
    for z in range(L.BRIDGE_NORTH_Z, L.BRIDGE_SOUTH_Z + 1):
        for rx in L.BRIDGE_RAIL_X:
            assert "fence" in ov.get(rx, L.WALK_Y, z)
    # Outposts exist at Westmere and mirrored Eastfold.
    assert ov.get(-500, L.BASE_Y, -60) == settlements.PATH
    assert ov.get(500, L.BASE_Y, 40) == settlements.PATH
    assert ov.get(540, L.BASE_Y, 34) == settlements.WATER
    # Houses have doors and beds; no bed block entities (none in registry).
    door_blocks = [s for s in ov.blocks.values() if "_door[" in s]
    assert len(door_blocks) >= 40  # lower+upper for at least 20 doorways
    bed_blocks = [s for s in ov.blocks.values() if "_bed[" in s]
    assert len(bed_blocks) == 2 * (18 + 5 + 5)
    assert not any(str(be["id"]) == "minecraft:bed" for be in ov.bes_flat)
    # Block entities only for actual block-entity blocks.
    be_ids = {str(be["id"]) for be in ov.bes_flat}
    assert be_ids <= {
        "minecraft:chest",
        "minecraft:barrel",
        "minecraft:smoker",
        "minecraft:blast_furnace",
        "minecraft:lectern",
        "minecraft:furnace",
        "minecraft:bell",
    }
    assert "minecraft:bell" in be_ids and "minecraft:chest" in be_ids
    assert len(ov.bes_flat) == 40


def test_overlay_block_states_are_vanilla_safe(m7):
    ov = m7["overlay"]
    for state in ov.blocks.values():
        name = state.split("[", 1)[0]
        assert name.startswith("minecraft:")
        for hazard in HAZARD_SUBSTRINGS:
            assert hazard not in name, state
    # No water anywhere except the crop channel (depth is terrain-only).
    water_blocks = [
        (x, y, z) for (x, y, z), s in ov.blocks.items() if s == settlements.WATER
    ]
    assert all(y == L.BASE_Y for _x, y, _z in water_blocks)
    village_water = [
        (x, y, z) for x, y, z in water_blocks if L.in_pad(x, z, L.VILLAGE_PAD)
    ]
    assert len(village_water) == 36  # one 36-long irrigation channel in the village
    # The outpost crop fields each have a 17-block irrigation line.
    assert len(water_blocks) == 36 + 17 + 17
    # No block entity coordinates may be missing their matching block.
    be_points = {(int(be["x"]), int(be["y"]), int(be["z"])) for be in ov.bes_flat}
    for x, y, z in be_points:
        assert (x, y, z) in ov.blocks
    # Every chest/workstation block that requires a block entity has one.
    required = {
        settlements.CHEST_STATE,
        settlements.BARREL_STATE,
        settlements.SMOKER_STATE,
        settlements.BLAST_FURNACE_STATE,
        settlements.LECTERN_STATE,
        settlements.FURNACE_STATE,
        settlements.BELL_STATE,
    }
    for (x, y, z), state in ov.blocks.items():
        if state in required:
            assert (x, y, z) in be_points, (state, x, y, z)


def test_entity_counts_nbt_safety_and_grounding(m7):
    ov = m7["overlay"]
    assert ov.entity_counts == {
        "cat": 54,
        "chicken": 126,
        "villager": 28,
        "sheep": 12,
        "cow": 10,
        "pig": 8,
    }
    allowed = {
        "minecraft:cat",
        "minecraft:chicken",
        "minecraft:villager",
        "minecraft:sheep",
        "minecraft:cow",
        "minecraft:pig",
    }
    uuids = set()
    seen = 0
    perch_count = 0
    for chunk_key, ents in ov.ents.items():
        for ent in ents:
            seen += 1
            eid = str(ent["id"])
            assert eid in allowed
            assert int(ent["PersistenceRequired"]) == 1
            uuid = tuple(int(v) for v in ent["UUID"])
            assert uuid not in uuids
            uuids.add(uuid)
            pos = [float(v) for v in ent["Pos"]]
            x, y, z = pos
            assert L.in_design(int(np.floor(x)), int(np.floor(z)))
            assert not L.in_apron(int(np.floor(x)), int(np.floor(z)))
            assert int(ent["Air"]) >= 0
            tags = [str(tag) for tag in ent["Tags"]]
            assert "m7_living" in tags
            no_ai = int(ent.get("NoAI", 0))
            if no_ai:
                assert eid == "minecraft:cat"
                assert "m7_perch" in tags
                perch_count += 1
                assert y == pytest.approx(L.WALK_Y + 3)
                # The perch plank is directly below the seated cat.
                top_state = ov.get(int(np.floor(x)), L.WALK_Y + 2, int(np.floor(z)))
                assert top_state in set(settlements.PLANKS.values())
            else:
                assert "m7_perch" not in tags
                assert y == pytest.approx(float(L.WALK_Y))
                gx, gz = int(np.floor(x)), int(np.floor(z))
                # Ground entities are not placed inside walls/fences/lamps.
                assert ov.get(gx, L.WALK_Y, gz) is None
                assert ov.get(gx, L.WALK_Y + 1, gz) is None
            if eid == "minecraft:villager":
                data = ent["VillagerData"]
                assert str(data["type"]) == "minecraft:plains"
                assert str(data["profession"]).startswith("minecraft:")
                assert 1 <= int(data["level"]) <= 5
            # Entity chunk key matches its position.
            assert chunk_key == (int(np.floor(x)) >> 4, int(np.floor(z)) >> 4)
    assert seen == sum(ov.entity_counts.values())
    assert perch_count == 14
    # Every entity is inside one of the settlement pads.
    for ents in ov.ents.values():
        for ent in ents:
            x, _y, z = (float(v) for v in ent["Pos"])
            assert any(L.in_pad(int(np.floor(x)), int(np.floor(z)), p) for p in L.PADS)


def test_chunk_builder_embeds_entities_and_block_entities(m7):
    ov = m7["overlay"]
    trees = m7["trees"]
    top_y = m7["top_y"]
    water = m7["water_depth"]
    landscape._TOP = top_y
    landscape._WATER = water
    landscape._TREES = trees
    try:
        # Pick a village chunk containing both entities and a block entity.
        ent_key = next(
            key for key, ents in ov.ents.items()
            if ents and key in ov.bes
        )
        cx, cz = ent_key
        local_blocks = {
            (wx & 15, y, wz & 15): state
            for (wx, y, wz), state in ov.blocks.items()
            if (wx >> 4, wz >> 4) == (cx, cz)
        }
        raw = landscape._build_landscape_chunk(
            cx,
            cz,
            (),
            local_blocks,
            list(ov.bes[ent_key]),
            list(ov.ents[ent_key]),
        )
        parsed = nbtlib.File.parse(io.BytesIO(raw))
        assert int(parsed["xPos"]) == cx and int(parsed["zPos"]) == cz
        assert len(parsed["entities"]) == len(ov.ents[ent_key])
        assert len(parsed["block_entities"]) == len(ov.bes[ent_key])
        assert {str(e["id"]) for e in parsed["entities"]} <= {
            "minecraft:cat", "minecraft:chicken", "minecraft:villager",
            "minecraft:sheep", "minecraft:cow", "minecraft:pig",
        }

        # Deep water chunk: water surface at -20, bed sand per depth.
        lake_cx, lake_cz, _rx, _rz = L.LAKES[0]
        raw2 = landscape._build_landscape_chunk(
            lake_cx >> 4, lake_cz >> 4, (), {}, [], []
        )
        parsed2 = nbtlib.File.parse(io.BytesIO(raw2))
        sections = {int(s["Y"]): s for s in parsed2["sections"]}
        # Blocks Y=-24..-17 live in section Y=-2 (MIN_Y=-64, 16 blocks each).
        pal = sections[MIN_Y // 16 + 2]["block_states"]["palette"]
        pal_text = " ".join(str(entry) for entry in pal)
        assert "minecraft:water" in pal_text and "minecraft:sand" in pal_text

        # Rim chunk outside the design bounds is flat base layers only.
        raw3 = landscape._build_landscape_chunk(
            L.CHUNK_MIN, 0, (), {}, [], []
        )
        parsed3 = nbtlib.File.parse(io.BytesIO(raw3))
        assert len(parsed3["entities"]) == 0
        assert len(parsed3["block_entities"]) == 0
    finally:
        landscape._TOP = None
        landscape._WATER = None
        landscape._TREES = None


def test_region_merge_primitive_roundtrip(tmp_path):
    path = tmp_path / "r.0.0.mca"
    nbt_a = build_chunk_nbt(0, 0, {(0, 64, 0): "minecraft:stone"})
    nbt_b = build_chunk_nbt(1, 0, {(1, 64, 1): "minecraft:dirt"})
    raw_a = encode_chunk(nbt_a)
    raw_b = encode_chunk(nbt_b)
    write_region_file(str(path), {(0, 0): raw_a})
    # Merge: read existing chunks and add another without changing the first.
    existing = read_region_file(str(path))
    assert set(existing) == {(0, 0)}
    assert existing[(0, 0)] == raw_a
    existing[(1, 0)] = raw_b
    write_region_file(str(path), existing)
    again = read_region_file(str(path))
    assert again[(0, 0)] == raw_a
    assert again[(1, 0)] == raw_b
    # Missing file reads as empty.
    assert read_region_file(str(tmp_path / "missing.mca")) == {}
