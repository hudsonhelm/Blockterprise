from __future__ import annotations

import io

import nbtlib
import pytest

from enterprise_a.anvil import (
    AIR,
    DATA_VERSION,
    MIN_Y,
    _encode_heightmap,
    build_chunk_nbt,
    encode_chunk,
    pack_bits,
    split_state,
    unpack_bits,
)
from enterprise_a.world import (
    World,
    build_level_dat,
    build_world_border,
    build_world_gen_settings,
)


@pytest.mark.parametrize("bits", [1, 2, 4, 5, 9, 12])
def test_pack_unpack_roundtrip(bits: int):
    values = [(i * 37 + 11) & ((1 << bits) - 1) for i in range(4096)]
    packed = pack_bits(values, bits)
    per_long = 64 // bits
    assert len(packed) == (4096 + per_long - 1) // per_long
    assert unpack_bits(packed, bits, 4096) == values


def test_five_bit_storage_matches_vanilla_long_count():
    # Vanilla SimpleBitStorage: 12 five-bit values per long -> 342 longs for
    # 4096 block states (the server rejects 320 as an invalid storage length).
    f = build_chunk_nbt(
        0,
        0,
        {(i % 16, 64 + i // 16, 0): f"minecraft:test_{i}" for i in range(20)},
    )
    sec = [s for s in f["sections"] if int(s["Y"]) == 4][0]
    assert len(sec["block_states"]["palette"]) == 21  # air + 20 states
    assert len(sec["block_states"]["data"]) == 342


def test_heightmap_layout():
    # 7 entries per long, 9 bits each, low-first in each long.
    values = [i + 1 for i in range(256)]
    hm = _encode_heightmap(values)
    assert len(hm) == 37
    for i in range(256):
        word = int(hm[i // 7]) & 0xFFFFFFFFFFFFFFFF
        assert (word >> ((i % 7) * 9)) & 0x1FF == values[i]


def test_chunk_uses_minimum_4_bits():
    # Palette of 3 entries (air + 2 blocks) must still use 4 bits: 256 longs.
    f = build_chunk_nbt(0, 0, {(0, 64, 0): "minecraft:white_concrete", (1, 64, 0): "minecraft:stone"})
    sec = [s for s in f["sections"] if int(s["Y"]) == 4][0]
    assert len(sec["block_states"]["data"]) == 256


def test_split_state():
    assert split_state("minecraft:stone") == ("minecraft:stone", {})
    assert split_state("minecraft:oak_stairs[facing=east,half=bottom]") == (
        "minecraft:oak_stairs",
        {"facing": "east", "half": "bottom"},
    )


def test_chunk_roundtrip_plain_and_props():
    blocks = {(0, 64, 0): "minecraft:white_concrete", (15, 319, 15): "minecraft:sea_lantern"}
    f = build_chunk_nbt(0, 0, blocks)
    raw = encode_chunk(f)
    parsed = nbtlib.File.parse(io.BytesIO(raw))
    assert int(parsed["DataVersion"]) == DATA_VERSION
    assert int(parsed["xPos"]) == 0 and int(parsed["zPos"]) == 0
    assert len(parsed["sections"]) == 24
    assert str(parsed["status"]) == "minecraft:full"

    # y=64 lives in section Y=4 (sections start at Y=-4, 16 blocks each).
    sec = [s for s in parsed["sections"] if int(s["Y"]) == 4][0]
    palette = [str(x) for x in sec["block_states"]["palette"]]
    assert palette == [AIR, "minecraft:white_concrete"]
    assert "data" in sec["block_states"]
    sec_top = [s for s in parsed["sections"] if int(s["Y"]) == 19][0]
    assert [str(x) for x in sec_top["block_states"]["palette"]] == [AIR, "minecraft:sea_lantern"]

    # Property-bearing palette must use compounds.
    prop_blocks = {(1, 65, 1): "minecraft:oak_stairs[facing=east,half=bottom]"}
    f2 = build_chunk_nbt(0, 0, prop_blocks)
    parsed2 = nbtlib.File.parse(io.BytesIO(encode_chunk(f2)))
    sec2 = [s for s in parsed2["sections"] if int(s["Y"]) == 4][0]
    pal2 = sec2["block_states"]["palette"]
    assert pal2[0] == nbtlib.Compound({"": nbtlib.String(AIR)})
    stairs = [e for e in pal2 if "id" in e][0]
    assert str(stairs["id"]) == "minecraft:oak_stairs"
    assert str(stairs["properties"]["facing"]) == "east"


def test_world_write(tmp_path):
    w = World("unit", spawn=(0, MIN_Y + 2, 0))
    w.set_block(-1, 64, -1, "minecraft:stone")
    w.set_block(0, 64, 0, "minecraft:stone")
    summary = w.write(str(tmp_path / "unit"), overwrite=True)
    assert summary["blocks"] == 2 and summary["chunks"] == 2 and summary["regions"] == 2
    assert (tmp_path / "unit" / "level.dat").exists()
    assert (tmp_path / "unit" / "data" / "minecraft" / "world_gen_settings.dat").exists()
    assert (
        tmp_path / "unit" / "dimensions" / "minecraft" / "overworld" / "region" / "r.-1.-1.mca"
    ).exists()
    level = nbtlib.load(str(tmp_path / "unit" / "level.dat"))
    assert str(level["Data"]["LevelName"]) == "unit"
    assert int(level["Data"]["DataVersion"]) == DATA_VERSION


def test_level_and_gen_roundtrip():
    level = build_level_dat("x", (1, 2, 3))
    assert int(level["Data"]["Version"]["Id"]) == DATA_VERSION
    gen = build_world_gen_settings(123)
    ow = gen["data"]["dimensions"]["minecraft:overworld"]["generator"]
    assert str(ow["type"]) == "minecraft:flat"
    assert len(ow["settings"]["layers"]) == 0


def test_flat_generator_layers_and_world_border_roundtrip(tmp_path):
    layers = [
        ("minecraft:air", 40),
        ("minecraft:stone", 1),
        ("minecraft:dirt", 3),
        ("minecraft:grass_block", 1),
    ]
    gen = build_world_gen_settings(123, layers)
    ow = gen["data"]["dimensions"]["minecraft:overworld"]["generator"]
    encoded = [
        (str(entry["block"]), int(entry["height"]))
        for entry in ow["settings"]["layers"]
    ]
    assert encoded == layers

    border = build_world_border(0.0, 0.0, 20_000.0)
    assert int(border["DataVersion"]) == DATA_VERSION
    assert float(border["data"]["center_x"]) == 0.0
    assert float(border["data"]["center_z"]) == 0.0
    assert float(border["data"]["size"]) == 20_000.0
    assert float(border["data"]["lerp_target"]) == 20_000.0

    w = World("terrain-unit", spawn=(0, MIN_Y + 2, 0))
    w.world_gen_layers = layers
    w.world_border = (0.0, 0.0, 20_000.0)
    w.set_block(0, 64, 0, "minecraft:stone")
    w.write(str(tmp_path / "terrain-unit"), overwrite=True)
    saved_border = tmp_path / "terrain-unit" / "dimensions" / "minecraft" / "overworld" / "data" / "minecraft" / "world_border.dat"
    assert saved_border.is_file()
    parsed = nbtlib.load(str(saved_border))
    assert float(parsed["data"]["size"]) == 20_000.0
