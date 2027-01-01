from __future__ import annotations

import io
import json
from pathlib import Path

import nbtlib
import pytest
from nbtlib import tag as t

from enterprise_a import m7_layout as L, rooms, visitor_center as VC, visitor_datapack as VD
from enterprise_a.anvil import (
    AIR,
    build_chunk_nbt,
    compute_heightmaps,
    decode_chunk_blocks,
    encode_chunk,
    read_region_file,
    update_chunk_blocks,
    write_region_file,
)


@pytest.fixture(scope="module")
def overlay():
    return VC.build_overlay()


@pytest.fixture(scope="module")
def datapack():
    return VD.generate_visitor_datapack()


def test_overlay_bounds_determinism_and_apron_probes(overlay):
    assert len(overlay.blocks) > 8000
    ys = [y for _x, y, _z in overlay.blocks]
    assert min(ys) == VC.FLOOR_Y == -20
    assert max(ys) < 0
    for (x, y, z), state in overlay.blocks.items():
        assert L.in_apron(x, z), (x, y, z)
        assert y < 0, (x, y, z)
        name = state.split("[", 1)[0]
        assert name.startswith("minecraft:")
        for hazard in ("lava", "fire", "magma", "tnt", "cactus", "powder_snow"):
            assert hazard not in name, state
    # Historical M4 terrain fabric probes must keep grass top / air above.
    for x, z in ((0, 0), (255, 175), (-256, -176), (255, -176), (-256, 175)):
        assert (x, VC.FLOOR_Y, z) not in overlay.blocks
        assert (x, VC.WALK_Y, z) not in overlay.blocks
    # Deterministic regeneration.
    again = VC.build_overlay()
    assert again.blocks == overlay.blocks
    assert len(again.bes_flat) == len(overlay.bes_flat)


def test_paths_connect_all_three_settlements_to_plaza(overlay):
    # Our apron paths meet the existing M7 trails exactly across the boundary.
    assert VC.WESTMERE_PATH[0] == (L.WEST_TRAIL[0][0] + 1, L.WEST_TRAIL[0][1])
    assert VC.EASTFOLD_PATH[0] == (L.EAST_TRAIL[0][0] - 1, L.EAST_TRAIL[0][1])
    assert VC.VILLAGE_PATH[0] == (
        L.VILLAGE_TRAIL_NORTH[0][0],
        L.VILLAGE_TRAIL_NORTH[0][1] - 1,
    )
    for label, path in (
        ("westmere", VC.WESTMERE_PATH),
        ("eastfold", VC.EASTFOLD_PATH),
        ("village", VC.VILLAGE_PATH),
    ):
        x, z = path[0]
        assert L.in_apron(x, z)
        assert overlay.get(x, VC.FLOOR_Y, z) == VC.PATH, label
        ex, ez = path[-1]
        px0, px1, pz0, pz1 = VC.PLAZA
        # The final point touches the plaza (within the path half-width).
        dx = max(px0 - ex, 0, ex - px1)
        dz = max(pz0 - ez, 0, ez - pz1)
        assert (dx * dx + dz * dz) ** 0.5 <= VC.PATH_WIDTH, label
    # Interior samples of every path segment that are not inside the paved plaza
    # or building remain dirt_path.
    exempt = (VC.BUILDING, VC.PLAZA, VC.TERRACE)
    checked = 0
    for path in VC.PATHS:
        for (x0, z0), (x1, z1) in zip(path[:-1], path[1:]):
            for frac in (0.1, 0.3, 0.5, 0.7, 0.9):
                x = round(x0 + (x1 - x0) * frac)
                z = round(z0 + (z1 - z0) * frac)
                if not L.in_apron(x, z):
                    continue
                if any(
                    rx0 <= x <= rx1 and rz0 <= z <= rz1
                    for rx0, rx1, rz0, rz1 in exempt
                ):
                    continue
                assert overlay.get(x, VC.FLOOR_Y, z) == VC.PATH, (x, z)
                checked += 1
    assert checked > 20
    # Lit bollard lamps beside the paths.
    lamps = [
        (x, z)
        for (x, y, z), state in overlay.blocks.items()
        if y == VC.WALK_Y + 1
        and state == VC.GLOW
        and overlay.get(x, VC.WALK_Y, z) == VC.LOG
        and not VC._in_rect(x, z, VC.BUILDING)
        and not VC._in_rect(x, z, VC.PLAZA)
        and not VC._in_rect(x, z, VC.TERRACE)
    ]
    assert len(lamps) >= 20
    # Welcome plaza and its emblem exist and are bounded.
    assert overlay.get(VC.PLAZA_CENTER[0], VC.FLOOR_Y, VC.PLAZA_CENTER[1]) == VC.GOLD
    assert overlay.get(VC.PLAZA[0], VC.FLOOR_Y, VC.PLAZA[2]) == VC.LIGHT_GRAY
    assert overlay.get(VC.PLAZA[1], VC.FLOOR_Y, VC.PLAZA[3]) == VC.LIGHT_GRAY


def test_building_rooms_and_lighting(overlay):
    x0, x1, z0, z1 = VC.BUILDING
    # Floor, roof and parapet shell.
    assert overlay.get(x0, VC.FLOOR_Y, z0) == VC.LIGHT_GRAY
    assert overlay.get(x0, -14, z0) == VC.CYAN
    assert overlay.get(x0, -13, z0) == VC.WHITE
    assert overlay.get(70, -14, -20) == VC.GRAY
    # Entrance is a clear 3-block-high doorway with a cyan/white lintel.
    for x in range(80, 85):
        for y in (-19, -18, -17):
            assert (x, y, 24) not in overlay.blocks, (x, y, 24)
        assert overlay.get(x, -16, 24) == VC.CYAN
        assert overlay.get(x, -15, 24) == VC.WHITE
    # North observation-terrace doorway is open under a lit lintel.
    for x in range(81, 84):
        assert (x, -19, z0) not in overlay.blocks
        assert (x, -18, z0) not in overlay.blocks
        assert overlay.get(x, -17, z0) == VC.SEA
    # Interior partition doorways are 2 high clear openings.
    for dx0, dz0, dx1, dz1 in VC.DOORWAYS:
        for x in range(dx0, dx1 + 1):
            for z in range(dz0, dz1 + 1):
                assert (x, VC.WALK_Y, z) not in overlay.blocks, (x, z)
                assert (x, VC.WALK_Y + 1, z) not in overlay.blocks, (x, z)
    # Every room has its own finished floor.
    assert overlay.get(70, VC.FLOOR_Y, 20) == VC.LIGHT_GRAY          # lobby
    assert overlay.get(70, VC.FLOOR_Y, -5) == VC.GRAY                # exhibit
    assert overlay.get(65, VC.FLOOR_Y, 0) == VC.GRAY                 # theater
    assert overlay.get(88, VC.FLOOR_Y, 0) == VC.PLANKS["oak"]        # cafe
    assert overlay.get(88, VC.FLOOR_Y, 12) == VC.PLANKS["oak"]       # gift shop
    # Ceiling lights are flush froglights in the roof layer and plentiful.
    lights = [
        (x, z)
        for (x, y, z), state in overlay.blocks.items()
        if y == -14 and state == VC.GLOW
    ]
    assert len(lights) >= 60
    for x, z in lights:
        assert overlay.get(x, -13, z) in (None, VC.WHITE)
    # Mid-height wall sconces, lit doorway lintels and flush floor lights
    # brighten the tall (5-clear-block) rooms.
    sconces = [
        (x, y, z)
        for (x, y, z), state in overlay.blocks.items()
        if state == VC.SEA and y == -17
    ]
    assert len(sconces) >= 80
    floor_lights = [
        (x, z)
        for (x, y, z), state in overlay.blocks.items()
        if state == VC.SEA and y == VC.FLOOR_Y and VC._in_rect(x, z, VC.BUILDING)
    ]
    assert len(floor_lights) >= 70
    for x, z in floor_lights:
        # Floor inlays are flush walkable cells, never under furniture.
        for y in (VC.WALK_Y, VC.WALK_Y + 1, VC.WALK_Y + 2):
            assert (x, y, z) not in overlay.blocks
    for x0d, z0d, x1d, z1d in VC.DOORWAYS:
        for x in range(x0d, x1d + 1):
            for z in range(z0d, z1d + 1):
                assert overlay.get(x, VC.WALK_Y + 2, z) == VC.SEA


def test_transporter_room_mirrors_ship_room_and_button_support(overlay):
    cx, cz = VC.TRANSPORTER_CENTER
    assert VC.SHIP_TRANSPORTER_CENTER == rooms.TRANSPORTER_CENTER
    assert VC.SHIP_TRANSPORTER_DEST == (
        rooms.TRANSPORTER_CENTER[0] + 0.5,
        51.0,
        rooms.TRANSPORTER_CENTER[1] + 0.5,
    )
    # Visitor pads/emitters reuse the exact ship offsets.
    def offsets(points, centre):
        return sorted((x - centre[0], z - centre[1]) for x, z in points)

    assert offsets(VC.TRANSPORTER_PADS, VC.TRANSPORTER_CENTER) == offsets(
        rooms.TRANSPORTER_PADS, rooms.TRANSPORTER_CENTER
    )
    assert offsets(VC.TRANSPORTER_EMITTERS, VC.TRANSPORTER_CENTER) == offsets(
        rooms.TRANSPORTER_EMITTERS, rooms.TRANSPORTER_CENTER
    )
    # Circular platform: glowing centre, yellow outer ring, cyan inner deck.
    assert overlay.get(cx, VC.FLOOR_Y, cz) == VC.SEA
    assert overlay.get(cx + 6, VC.FLOOR_Y, cz) == VC.YELLOW
    assert overlay.get(cx, VC.FLOOR_Y, cz + 6) == VC.YELLOW
    assert overlay.get(cx + 7, VC.FLOOR_Y, cz) == VC.GRAY
    for px, pz in VC.TRANSPORTER_PADS:
        assert overlay.get(px, VC.FLOOR_Y, pz) == VC.SEA
    for ex, ez in VC.TRANSPORTER_EMITTERS:
        assert overlay.get(ex, VC.WALK_Y, ez) == VC.GRAY
        assert overlay.get(ex, VC.WALK_Y + 1, ez) == VC.SEA
    # Physical wall button on the partition z=-5 with operator console below.
    bx, by, bz = VC.TRANSPORTER_BUTTON
    assert (bx, by, bz) == (94, -18, -6)
    assert overlay.get(bx, by, bz) == VC.BUTTON_NORTH_OFF
    assert overlay.get(bx, by, bz + 1) not in (None, AIR)  # supporting wall
    assert overlay.get(bx, VC.WALK_Y, bz) == VC.GRAY       # console body
    # Block entities: lectern, two chests, two barrels, each on its real block.
    be_ids = [str(be["id"]) for be in overlay.bes_flat]
    assert sorted(be_ids) == sorted(
        [
            "minecraft:lectern",
            "minecraft:chest",
            "minecraft:chest",
            "minecraft:barrel",
            "minecraft:barrel",
        ]
    )
    be_points = {(int(be["x"]), int(be["y"]), int(be["z"])) for be in overlay.bes_flat}
    assert len(be_points) == 5
    for x, y, z in be_points:
        assert (x, y, z) in overlay.blocks
    assert (73, -18, 18) in be_points
    assert (88, VC.WALK_Y, 23) in be_points
    assert (103, VC.WALK_Y, -2) in be_points
    # Labels cover the centre and key rooms.
    texts = [label[3] for label in VC.LABELS]
    assert any("VISITOR CENTER" in text for text in texts)
    assert any("TRANSPORTER" in text for text in texts)
    assert len(VC.LABELS) >= 10
    for x, y, z, _text, _color in VC.LABELS:
        assert L.in_apron(int(x), int(z))
        assert y < 0


def test_anvil_update_chunk_blocks_roundtrip():
    grass = "minecraft:grass_block[snowy=false]"
    ship = "minecraft:white_concrete"
    stairs = (
        "minecraft:oak_stairs[facing=east,half=bottom,shape=straight,"
        "waterlogged=false]"
    )
    existing_be = t.Compound(
        {
            "id": t.String("minecraft:chest"),
            "x": t.Int(1),
            "y": t.Int(5),
            "z": t.Int(1),
            "keepPacked": t.Byte(0),
        }
    )
    raw = encode_chunk(
        build_chunk_nbt(
            0,
            0,
            {(0, -20, 0): grass, (1, 5, 1): ship, (2, 6, 2): stairs},
            block_entities=[existing_be],
        )
    )
    new_be = t.Compound(
        {
            "id": t.String("minecraft:barrel"),
            "x": t.Int(3),
            "y": t.Int(-19),
            "z": t.Int(4),
            "keepPacked": t.Byte(0),
        }
    )
    updates = {
        (0, -20, 0): VC.PATH,
        (3, -19, 4): VC.BUTTON_NORTH_OFF,
        (4, 7, 4): "minecraft:sea_lantern",
    }
    patched = update_chunk_blocks(raw, updates, block_entities=[new_be])
    parsed = nbtlib.File.parse(io.BytesIO(patched), byteorder="big")
    decoded = decode_chunk_blocks(parsed)
    assert decoded[(0, -20, 0)] == VC.PATH
    assert decoded[(3, -19, 4)] == VC.BUTTON_NORTH_OFF
    assert decoded[(4, 7, 4)] == "minecraft:sea_lantern"
    # Untouched blocks, including property-bearing stairs and the ship block.
    assert decoded[(1, 5, 1)] == ship
    assert decoded[(2, 6, 2)] == stairs
    # Existing and new block entities both survive.
    ids = [(str(be["id"]), int(be["x"]), int(be["y"]), int(be["z"])) for be in parsed["block_entities"]]
    assert ids == [
        ("minecraft:chest", 1, 5, 1),
        ("minecraft:barrel", 3, -19, 4),
    ]
    expected_hm = compute_heightmaps(decoded)
    for key in ("WORLD_SURFACE", "MOTION_BLOCKING", "MOTION_BLOCKING_NO_LEAVES", "OCEAN_FLOOR"):
        assert list(parsed["Heightmaps"][key]) == list(expected_hm[key])


def test_apply_visitor_center_patches_region_files(overlay, tmp_path):
    world_dir = tmp_path / "world"
    region_dir = world_dir / "dimensions" / "minecraft" / "overworld" / "region"
    changes_by_chunk: dict[tuple[int, int], dict[tuple[int, int, int], str]] = {}
    for (x, y, z), state in overlay.blocks.items():
        changes_by_chunk.setdefault((x >> 4, z >> 4), {})[
            (x & 15, y, z & 15)
        ] = state
    by_region: dict[tuple[int, int], dict[tuple[int, int], bytes]] = {}
    for cx, cz in changes_by_chunk:
        raw = encode_chunk(
            build_chunk_nbt(
                cx,
                cz,
                {
                    (0, -20, 0): VC.GRASS,
                    (0, 5, 0): VC.WHITE,
                },
            )
        )
        by_region.setdefault((cx >> 5, cz >> 5), {})[(cx & 31, cz & 31)] = raw

    # Add an untouched chunk to one region file and remember its exact bytes.
    untouched_region, chunks = sorted(by_region.items())[0]
    untouched_rx, untouched_rz = untouched_region
    untouched_cx, untouched_cz = None, None
    for lx in range(32):
        for lz in range(32):
            cx, cz = untouched_rx * 32 + lx, untouched_rz * 32 + lz
            if (cx, cz) not in changes_by_chunk:
                untouched_cx, untouched_cz = cx, cz
                break
        if untouched_cx is not None:
            break
    untouched_raw = encode_chunk(
        build_chunk_nbt(
            untouched_cx,
            untouched_cz,
            {(0, 5, 0): "minecraft:gold_block"},
        )
    )
    chunks[(untouched_cx & 31, untouched_cz & 31)] = untouched_raw
    for (rx, rz), chunks in by_region.items():
        write_region_file(str(region_dir / f"r.{rx}.{rz}.mca"), chunks)

    summary = VC.apply_visitor_center(str(world_dir))
    assert summary["visitor_center_blocks"] == len(overlay.blocks)
    assert summary["visitor_center_chunks"] == len(changes_by_chunk)
    assert summary["visitor_center_block_entities"] == len(overlay.bes_flat)

    bes_by_chunk: dict[tuple[int, int], list] = {}
    for be in overlay.bes_flat:
        x, z = int(be["x"]), int(be["z"])
        bes_by_chunk.setdefault((x >> 4, z >> 4), []).append(
            (str(be["id"]), int(be["x"]), int(be["y"]), int(be["z"]))
        )
    for (cx, cz), updates in changes_by_chunk.items():
        rx, rz = cx >> 5, cz >> 5
        chunks_now = read_region_file(str(region_dir / f"r.{rx}.{rz}.mca"))
        raw = chunks_now[(cx & 31, cz & 31)]
        parsed = nbtlib.File.parse(io.BytesIO(raw), byteorder="big")
        decoded = decode_chunk_blocks(parsed)
        for key, state in updates.items():
            assert decoded[key] == state, (cx, cz, key)
        # Ship blocks at y>=0 are untouched.
        assert {
            key: state for key, state in decoded.items() if key[1] >= 0
        } == {(0, 5, 0): VC.WHITE}
        # Visitor block entities land in the right chunk.
        got_bes = sorted(
            (str(be["id"]), int(be["x"]), int(be["y"]), int(be["z"]))
            for be in parsed["block_entities"]
        )
        assert got_bes == sorted(bes_by_chunk.get((cx, cz), []))
        expected_hm = compute_heightmaps(decoded)
        for key in ("WORLD_SURFACE", "MOTION_BLOCKING"):
            assert list(parsed["Heightmaps"][key]) == list(expected_hm[key])
    # Untouched chunk in the rewritten region file keeps its exact NBT bytes.
    after = read_region_file(
        str(region_dir / f"r.{untouched_rx}.{untouched_rz}.mca")
    )
    assert after[(untouched_cx & 31, untouched_cz & 31)] == untouched_raw


def test_datapack_structure_and_teleport_commands(datapack):
    assert len(datapack) == 15
    meta = json.loads(datapack["pack.mcmeta"])
    assert meta["pack"]["min_format"] == meta["pack"]["max_format"] == 129
    assert meta["pack"]["description"] == VD.PACK_DESCRIPTION
    assert json.loads(datapack["data/minecraft/tags/function/load.json"]) == {
        "values": ["visitor_center:load"]
    }
    assert json.loads(datapack["data/minecraft/tags/function/tick.json"]) == {
        "values": ["visitor_center:tick"]
    }
    for name in (
        "load",
        "tick",
        "boot",
        "join",
        "relog",
        "reset_player",
        "deny_cooldown",
        "tick_button",
        "beam",
        "travel",
        "teleport",
        "spawn_labels",
    ):
        assert f"data/visitor_center/function/{name}.mcfunction" in datapack
    for text in datapack.values():
        assert text.endswith("\n")

    load = datapack["data/visitor_center/function/load.mcfunction"]
    for objective in ("vc_cd", "vc_latch", "vc_boot", "vc_leave", "vc_seen"):
        assert f"scoreboard objectives add {objective}" in load
    assert (
        f"forceload add {VD.FORCELOAD[0]} {VD.FORCELOAD[1]} "
        f"{VD.FORCELOAD[2]} {VD.FORCELOAD[3]}"
    ) in load
    # Forceload covers the button, every label and the ship destination chunk.
    fx0, fz0, fx1, fz1 = VD.FORCELOAD
    c_min_x, c_max_x = fx0 >> 4, fx1 >> 4
    c_min_z, c_max_z = fz0 >> 4, fz1 >> 4
    bx, by, bz = VC.TRANSPORTER_BUTTON
    for x, z in (
        (bx, bz),
        (VC.SHIP_TRANSPORTER_DEST[0], VC.SHIP_TRANSPORTER_DEST[2]),
        *((lx, lz) for lx, _ly, lz, _t, _c in VC.LABELS),
    ):
        cx, cz = int(x) >> 4, int(z) >> 4
        assert c_min_x <= cx <= c_max_x and c_min_z <= cz <= c_max_z

    tick = datapack["data/visitor_center/function/tick.mcfunction"]
    assert "function visitor_center:boot" in tick
    assert "execute as @a[tag=!vc_ready] run function visitor_center:join" in tick
    assert "run function visitor_center:relog" in tick
    assert "function visitor_center:tick_button" in tick

    button = datapack["data/visitor_center/function/tick_button.mcfunction"]
    assert (
        f"if block {bx} {by} {bz} minecraft:oak_button[powered=true] "
        "run function visitor_center:beam"
    ) in button
    assert "$beam vc_latch matches 1" in button
    assert f"if block {bx} {by} {bz} minecraft:oak_button[powered=true]" in button
    assert f"if block {bx} {by} {bz} minecraft:oak_button[powered=false]" in button

    beam = datapack["data/visitor_center/function/beam.mcfunction"]
    assert "execute as @a[" in beam and "function visitor_center:travel" in beam
    assert "type=minecraft:armor_stand,tag=vc_probe" in beam

    tp = datapack["data/visitor_center/function/teleport.mcfunction"]
    assert "execute at @s run tp @s 50.5 51.0 7.5 ~ ~" in tp
    assert f"scoreboard players set @s vc_cd {VD.COOLDOWN_TICKS}" in tp
    assert "title @s actionbar" in tp
    assert "playsound" in tp

    labels = datapack["data/visitor_center/function/spawn_labels.mcfunction"]
    assert labels.count("summon minecraft:text_display") == len(VC.LABELS)
    assert labels.count('Tags:["vc_label"]') == len(VC.LABELS)
    for _x, _y, _z, text, _color in VC.LABELS:
        assert f'text:"{text}"' in labels


def test_write_visitor_datapack_roundtrip_and_checked_in(datapack, tmp_path):
    target = tmp_path / "visitor_center"
    (target / "data" / "stale").mkdir(parents=True)
    (target / "data" / "stale" / "old.txt").write_text("stale", encoding="utf-8")
    count = VD.write_visitor_datapack(target)
    assert count == len(datapack) == 15
    assert not (target / "data" / "stale").exists()
    for rel, text in datapack.items():
        assert (target / rel).read_text(encoding="utf-8") == text
    canonical = Path(__file__).resolve().parents[2] / "datapacks" / "visitor_center"
    assert canonical.is_dir()
    for rel, text in datapack.items():
        assert (canonical / rel).read_text(encoding="utf-8") == text
