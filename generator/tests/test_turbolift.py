from __future__ import annotations

import re
from pathlib import Path

import pytest

from enterprise_a.datapack import (
    BOOT_DELAY_TICKS,
    COOLDOWN_TICKS,
    DOOR_TIMER_TICKS,
    PACK_FORMAT,
    TRANSFER_DECK,
    generate_turbolift_datapack,
    write_turbolift_datapack,
)
from enterprise_a.exterior import AIR
from enterprise_a.interior import (
    BRIDGE_FLOOR,
    DECK_LEVELS,
    SHAFTS,
    deck_label,
    deck_number,
    deck_short_label,
)
from enterprise_a.rooms import build_rooms_context
from enterprise_a.turbolift import (
    BUTTON_NORTH_OFF,
    BUTTON_QUERY_OFF,
    BUTTON_QUERY_ON,
    CAR_FLOOR,
    CAR_LIGHT,
    DOOR_OPEN_QUERY,
    DOOR_STATES,
    M5_STATES,
    STOPS,
    STOPS_BY_ID,
    STOPS_BY_KEY,
    STOPS_BY_SHAFT,
    build_m5_context,
)
from enterprise_a.ship import block_stats


@pytest.fixture(scope="module")
def ctx():
    m4_world, m4_protected, _fp4, _cor4 = build_rooms_context()
    world, protected, footprints, corridors, layout = build_m5_context()
    files = generate_turbolift_datapack(layout)
    return {
        "m4_world": m4_world,
        "m4_protected": m4_protected,
        "world": world,
        "protected": protected,
        "footprints": footprints,
        "corridors": corridors,
        "layout": layout,
        "files": files,
    }


def test_stop_table_is_shared_and_contiguous():
    assert len(STOPS) == sum(len(shaft.stops) for shaft in SHAFTS) == 19
    assert [stop.id for stop in STOPS] == list(range(1, len(STOPS) + 1))
    assert STOPS_BY_ID == {stop.id: stop for stop in STOPS}
    assert STOPS_BY_KEY == {
        (stop.shaft_name, stop.floor): stop for stop in STOPS
    }
    assert list(STOPS_BY_SHAFT) == [shaft.name for shaft in SHAFTS]
    assert [stop.floor for stop in STOPS_BY_SHAFT["trunk"]] == list(
        range(2, 51, 4)
    )
    assert [stop.floor for stop in STOPS_BY_SHAFT["saucer"]] == list(
        range(42, 63, 4)
    )
    for stop in STOPS:
        assert stop.shaft in SHAFTS
        assert stop.floor in stop.shaft.stops


def test_deck_labels_are_sequential_from_bottom_and_bridge_is_named():
    assert len(DECK_LEVELS) == 16
    assert [deck_number(f) for f in DECK_LEVELS] == list(range(1, 17))
    assert [deck_label(f) for f in DECK_LEVELS] == [
        *(f"Deck {n}" for n in range(1, 16)),
        "Bridge",
    ]
    assert [deck_short_label(f) for f in DECK_LEVELS] == [
        *(str(n) for n in range(1, 16)),
        "BR",
    ]
    assert DECK_LEVELS[0] == 2 and DECK_LEVELS[-1] == BRIDGE_FLOOR == 62
    assert deck_label(2) == "Deck 1"
    assert deck_label(58) == "Deck 15"
    assert deck_label(62) == "Bridge"
    for stop in STOPS:
        assert stop.label == f"{stop.shaft_name} {deck_label(stop.floor)}"
    with pytest.raises(ValueError):
        deck_label(3)


def test_layout_buttons_are_valid_supported_and_expected(ctx):
    world = ctx["m4_world"]
    protected = ctx["protected"]
    layout = ctx["layout"]
    assert set(layout.call) == set(layout.selector) == set(STOPS_BY_ID)
    taken: set[tuple[int, int, int]] = set()
    for stop in STOPS:
        for spec in (layout.call[stop.id], layout.selector[stop.id]):
            assert spec.cell not in protected
            assert world.get_block(*spec.cell) == AIR
            assert spec.cell not in taken
            taken.add(spec.cell)
            support = world.get_block(*spec.support_cell)
            assert support != AIR, (stop.label, spec, "unsupported")
        call = layout.call[stop.id]
        selector = layout.selector[stop.id]
        assert call.facing == "south"
        assert selector.facing == "north"
        assert selector.cell == (stop.shaft.x0, stop.floor + 2, stop.shaft.z0 + 1)
        if stop.shaft_name == "trunk":
            assert call.cell == (
                stop.shaft.threshold_x + 1,
                stop.floor + 2,
                stop.shaft.z0,
            )
        elif stop.floor == 62:
            # Bridge alcove uses the threshold cell because the side cell
            # has no supporting wall block.
            assert call.cell == (stop.shaft.threshold_x, stop.floor + 2, stop.shaft.z0)
        else:
            assert call.cell == (
                stop.shaft.threshold_x - 1,
                stop.floor + 2,
                stop.shaft.z0,
            )
    assert len(taken) == 2 * len(STOPS)


def test_world_m5_geometry_buttons_doors_floors_lights(ctx):
    world = ctx["world"]
    protected = ctx["protected"]
    layout = ctx["layout"]

    for stop in STOPS:
        # Solid car floor in the 2x2 shaft; trunk floor 2 is protected M2 skin.
        for cell in stop.floor_cells():
            expected = "minecraft:white_concrete" if (
                stop.shaft_name == "trunk" and stop.floor == 2
            ) else CAR_FLOOR
            assert world.get_block(*cell) == expected
            if stop.shaft_name == "trunk" and stop.floor == 2:
                assert cell in protected
            else:
                assert cell not in protected

        # Flush car light on the wall opposite the doorway.
        lx, ly, lz = stop.light_cell
        assert world.get_block(lx, ly, lz) == CAR_LIGHT
        assert stop.light_cell not in protected

        # Closed 2x2 iron doors across the doorway, with full valid states.
        door_states = dict(stop.door_states())
        assert len(door_states) == 4
        for cell, state in door_states.items():
            assert state.startswith("minecraft:iron_door[")
            assert "powered=false" in state
            assert "open=false" in state
            assert world.get_block(*cell) == state
            assert cell not in protected
        assert set(door_states.values()) == DOOR_STATES
        open_door_states = dict(stop.door_states(open=True))
        assert set(open_door_states) == set(door_states)
        assert all("open=true" in state for state in open_door_states.values())
        assert stop.door_check_cell in open_door_states
        assert stop.open_door_check_state == open_door_states[stop.door_check_cell]
        assert DOOR_OPEN_QUERY == "minecraft:iron_door[open=true]"

        # Wall buttons: exterior call button and in-car selector button.
        call = layout.call[stop.id]
        selector = layout.selector[stop.id]
        assert world.get_block(*call.cell) == call.state
        assert world.get_block(*selector.cell) == selector.state
        assert world.get_block(*selector.cell) == (
            "minecraft:oak_button[face=wall,facing=north,powered=false]"
        )
        assert world.get_block(*call.cell) == (
            "minecraft:oak_button[face=wall,facing=south,powered=false]"
        )

        # Sealed, suffocation-free car interior: 3 clear blocks except the
        # selector button mounted in one head-height wall cell.
        for x, z in stop.shaft.interior_cells():
            for dy in (1, 2, 3):
                cell = (x, stop.floor + dy, z)
                if cell == selector.cell:
                    assert world.get_block(*cell) == selector.state
                else:
                    assert world.get_block(*cell) == AIR
        # Body of an occupant at the spawn point is clear and supported.
        sx, sy, sz = stop.car_spawn
        expected_floor = (
            "minecraft:white_concrete"
            if stop.shaft_name == "trunk" and stop.floor == 2
            else CAR_FLOOR
        )
        assert world.get_block(int(sx // 1), int(sy), int(sz // 1)) == AIR
        assert world.get_block(int(sx // 1), int(sy) + 1, int(sz // 1)) == AIR
        assert world.get_block(int(sx // 1), int(sy) - 1, int(sz // 1)) == expected_floor


def test_palette_protected_and_changed_cells(ctx):
    world = ctx["world"]
    m4_world = ctx["m4_world"]
    protected = ctx["protected"]
    assert protected == ctx["m4_protected"]
    assert len(protected) == 59_249
    changed_protected = [
        cell for cell in protected if world.get_block(*cell) != m4_world.get_block(*cell)
    ]
    assert not changed_protected, changed_protected[:5]

    changed = [
        cell
        for cell in set(world.blocks) | set(m4_world.blocks)
        if world.get_block(*cell) != m4_world.get_block(*cell)
    ]
    assert len(changed) == 205
    assert not (set(changed) & protected)
    allowed = M5_STATES | {BUTTON_NORTH_OFF, CAR_FLOOR, CAR_LIGHT}
    assert {
        world.get_block(*cell) for cell in changed
    } <= allowed

    stats = block_stats(world)
    assert stats["blocks"] == 1_068_075
    assert len(stats["by_state"]) == 46
    assert set(M5_STATES) <= set(stats["by_state"])
    for state in M5_STATES:
        assert stats["by_state"][state] == 19
    assert stats["by_state"]["minecraft:oak_button[face=wall,facing=north,powered=false]"] == 20  # 19 selector + M4 console key
    assert stats["by_state"]["minecraft:oak_button[face=wall,facing=south,powered=false]"] == 19
    assert stats["by_state"][CAR_LIGHT] == 550


def test_datapack_structure_and_tags(ctx):
    files = ctx["files"]
    expected_top = {
        "load",
        "boot",
        "join",
        "relog",
        "reset_player",
        "deny_cooldown",
        "select",
        "spawn_indicators",
        "tick",
        "tick_buttons",
        "tick_doors",
    }
    expected_dirs = {
        "call",
        "call_button",
        "close",
        "go",
        "indicator",
        "menu",
        "open",
        "selector",
        "selector_button",
        "travel",
    }
    assert files["pack.mcmeta"] == (
        "{\n"
        '  "pack": {\n'
        '    "description": "Blockterprise M5 turbolift datapack (Option A)",\n'
        f'    "min_format": {PACK_FORMAT},\n'
        f'    "max_format": {PACK_FORMAT}\n'
        "  }\n"
        "}\n"
    )
    assert '"turbolift:load"' in files[
        "data/minecraft/tags/function/load.json"
    ]
    assert '"turbolift:tick"' in files[
        "data/minecraft/tags/function/tick.json"
    ]
    for name in expected_top:
        assert f"data/turbolift/function/{name}.mcfunction" in files
    for stop in STOPS:
        for directory in expected_dirs:
            assert (
                f"data/turbolift/function/{directory}/{stop.id}.mcfunction" in files
            )
    expected_count = 3 + len(expected_top) + len(STOPS) * len(expected_dirs)
    assert len(files) == expected_count == 204
    assert all("\\" not in rel for rel in files)


def test_datapack_derived_from_stop_table(ctx):
    files = ctx["files"]
    layout = ctx["layout"]
    ns = "data/turbolift/function/"

    load = files[ns + "load.mcfunction"]
    for objective in (
        "tl_select",
        "tl_cd",
        "tl_stop",
        "tl_latch",
        "tl_timer",
        "tl_boot",
        "tl_leave",
        "tl_seen",
    ):
        assert f"scoreboard objectives add {objective} " in load
    assert "scoreboard objectives add tl_select trigger" in load
    assert "scoreboard objectives add tl_leave minecraft.custom:minecraft.leave_game" in load
    for stop in STOPS:
        assert f"$call_{stop.id} tl_latch 0" in load
        assert f"$sel_{stop.id} tl_latch 0" in load
        assert f"$door_{stop.id} tl_timer 0" in load

    assert f"scoreboard players set $boot tl_boot {BOOT_DELAY_TICKS}" in load
    assert BOOT_DELAY_TICKS >= 1
    tick = files[ns + "tick.mcfunction"]
    for expected in (
        "execute if score $boot tl_boot matches 1.. run scoreboard players remove $boot tl_boot 1",
        "execute if score $boot tl_boot matches 0 run function turbolift:boot",
        "scoreboard players add @a tl_cd 0",
        "scoreboard players add @a tl_select 0",
        "scoreboard players add @a tl_stop 0",
        "scoreboard players add @a tl_leave 0",
        "scoreboard players add @a tl_seen 0",
        "execute as @a[tag=!tl_ready] run function turbolift:join",
        "execute as @a[tag=tl_ready] unless score @s tl_leave = @s tl_seen run function turbolift:relog",
        "execute as @a[scores={tl_cd=1..}] run scoreboard players remove @s tl_cd 1",
        "execute as @a[scores={tl_select=1..}] run function turbolift:select",
        "execute as @a run scoreboard players enable @s tl_select",
        "function turbolift:tick_buttons",
        "function turbolift:tick_doors",
    ):
        assert expected in tick

    for stop in STOPS:
        sid = stop.id
        spawn_x, spawn_y, spawn_z = stop.car_spawn
        sx = f"{spawn_x:.1f}"
        sy = f"{spawn_y:.1f}"
        sz = f"{spawn_z:.1f}"
        go = files[f"{ns}go/{sid}.mcfunction"]
        assert f"function turbolift:open/{sid}" in go
        assert f"execute at @s run tp @s {sx} {sy} {sz} ~ ~" in go
        assert f"scoreboard players set @s tl_cd {COOLDOWN_TICKS}" in go
        assert f"scoreboard players set @s tl_stop {sid}" in go
        assert f"{deck_label(stop.floor)} - {stop.shaft_name.capitalize()}" in go

        travel = files[f"{ns}travel/{sid}.mcfunction"]
        assert "tl_cd matches 1.. run function turbolift:deny_cooldown" in travel
        assert f"tl_cd matches 0 run function turbolift:go/{sid}" in travel

        close = files[f"{ns}close/{sid}.mcfunction"]
        for (x, y, z), state in stop.door_states(open=False):
            assert f"setblock {x} {y} {z} {state}" in close
        assert f"scoreboard players set $door_{sid} tl_timer 0" in close

        open_fn = files[f"{ns}open/{sid}.mcfunction"]
        for (x, y, z), state in stop.door_states(open=True):
            assert f"setblock {x} {y} {z} {state}" in open_fn
        assert "minecraft:air" not in open_fn
        assert "kill @e[type=minecraft:item" not in open_fn
        assert f"scoreboard players set $door_{sid} tl_timer {DOOR_TIMER_TICKS}" in open_fn
        assert f"tag=tl_stop_{sid}" in open_fn
        assert f"run function turbolift:indicator/{sid}" in open_fn

        indicator = files[f"{ns}indicator/{sid}.mcfunction"]
        assert "summon minecraft:text_display" in indicator
        assert f'Tags:["tl_indicator","tl_stop_{sid}"]' in indicator
        expected_indicator = deck_label(stop.floor).upper()
        assert f'text:{{text:"{expected_indicator}",color:"aqua"}}' in indicator

        call_button = files[f"{ns}call_button/{sid}.mcfunction"]
        assert f"scoreboard players set $call_{sid} tl_latch 1" in call_button
        assert f"function turbolift:call/{sid}" in call_button

        selector_button = files[f"{ns}selector_button/{sid}.mcfunction"]
        assert f"scoreboard players set $sel_{sid} tl_latch 1" in selector_button
        assert f"function turbolift:selector/{sid}" in selector_button

        call = layout.call[sid]
        bx, by, bz = call.cell
        call_fn = files[f"{ns}call/{sid}.mcfunction"]
        assert f"function turbolift:open/{sid}" in call_fn
        assert f"x={bx + 0.5:.1f},y={by + 0.5:.1f},z={bz + 0.5:.1f}" in call_fn
        assert deck_label(stop.floor) in call_fn

        selector = layout.selector[sid]
        cx, cy, cz = stop.car_center
        selector_fn = files[f"{ns}selector/{sid}.mcfunction"]
        assert f"function turbolift:open/{sid}" in selector_fn
        assert f"x={cx:.1f},y={cy:.1f},z={cz:.1f}" in selector_fn
        assert f"run function turbolift:menu/{sid}" in selector_fn

        menu = files[f"{ns}menu/{sid}.mcfunction"]
        assert f"Turbolift - {stop.shaft_name.capitalize()} shaft ({deck_label(stop.floor)})" in menu
        for dest in STOPS_BY_SHAFT[stop.shaft_name]:
            if dest.id == stop.id:
                continue
            assert f"click_event:{{action:\"run_command\",command:\"/trigger tl_select set {dest.id}\"}}" in menu
            assert f"[ {deck_label(dest.floor)} ]" in menu
        other = [
            other_stop
            for other_stop in STOPS
            if other_stop.shaft_name != stop.shaft_name
        ]
        for other_stop in other:
            assert f"/trigger tl_select set {other_stop.id}\"" not in menu
        if stop.floor == TRANSFER_DECK:
            assert "Transfer: exit here and cross the" in menu
            assert f"{deck_label(TRANSFER_DECK)} corridor" in menu
            assert deck_label(TRANSFER_DECK) == "Deck 13"
        else:
            assert "Transfer: exit here" not in menu

    # tick_buttons watches every resolved call/selector cell with a rising edge
    tick_buttons = files[ns + "tick_buttons.mcfunction"]
    for stop in STOPS:
        for kind, cell in (
            ("call", layout.call[stop.id].cell),
            ("sel", layout.selector[stop.id].cell),
        ):
            x, y, z = cell
            assert f"$ {kind}_{stop.id}" not in tick_buttons
            assert f"${kind}_{stop.id} tl_latch matches 1" in tick_buttons
            assert f"if block {x} {y} {z} {BUTTON_QUERY_ON}" in tick_buttons
            assert f"if block {x} {y} {z} {BUTTON_QUERY_OFF}" in tick_buttons
    assert BUTTON_QUERY_ON == "minecraft:oak_button[powered=true]"
    assert BUTTON_QUERY_OFF == "minecraft:oak_button[powered=false]"

    tick_doors = files[ns + "tick_doors.mcfunction"]
    for stop in STOPS:
        dx, dy, dz = stop.door_check_cell
        cx, cy, cz = stop.car_center
        assert f"execute if score $door_{stop.id} tl_timer matches 1.." in tick_doors
        assert f"execute if score $door_{stop.id} tl_timer matches 0 if block {dx} {dy} {dz} {DOOR_OPEN_QUERY}" in tick_doors
        assert f"x={cx:.1f},y={cy:.1f},z={cz:.1f}" in tick_doors
        assert f"run function turbolift:close/{stop.id}" in tick_doors


def test_forceload_covers_all_runtime_chunks(ctx):
    files = ctx["files"]
    layout = ctx["layout"]
    load = files["data/turbolift/function/load.mcfunction"]
    forced: set[tuple[int, int]] = set()
    for line in load.splitlines():
        match = re.fullmatch(r"forceload add (-?\d+) (-?\d+) (-?\d+) (-?\d+)", line)
        if not match:
            continue
        x0, z0, x1, z1 = map(int, match.groups())
        for cx in range(min(x0, x1) >> 4, (max(x0, x1) >> 4) + 1):
            for cz in range(min(z0, z1) >> 4, (max(z0, z1) >> 4) + 1):
                forced.add((cx, cz))
    required: set[tuple[int, int]] = set()
    for stop in STOPS:
        ix, iy, iz = stop.indicator_pos
        cells = (
            *stop.floor_cells(),
            *stop.door_cells,
            stop.light_cell,
            layout.call[stop.id].cell,
            layout.selector[stop.id].cell,
            (int(ix), int(iy), int(iz)),
        )
        required |= {(x >> 4, z >> 4) for x, _y, z in cells}
    assert required <= forced
    # Current geometry spans trunk chunks x=0..1 and saucer chunks x=4..5;
    # the old saucer bound stopped at x=81 while call/threshold cells are in
    # chunk x=4.  Ensure both saucer chunks are actually force-loaded.
    assert {(4, -1), (4, 0), (5, -1), (5, 0)} <= forced


def test_join_relog_reset_and_boot_indicator_files(ctx):
    files = ctx["files"]
    ns = "data/turbolift/function/"
    join = files[ns + "join.mcfunction"]
    assert "scoreboard players add @s tl_leave 0" in join
    assert "scoreboard players add @s tl_seen 0" in join
    assert "scoreboard players operation @s tl_seen = @s tl_leave" in join
    assert "tag @s add tl_ready" in join
    assert "function turbolift:reset_player" in join
    relog = files[ns + "relog.mcfunction"]
    assert "function turbolift:reset_player" in relog
    assert "tag @s add tl_ready" not in relog
    reset = files[ns + "reset_player.mcfunction"]
    for objective in ("tl_cd", "tl_select", "tl_stop"):
        assert f"scoreboard players set @s {objective} 0" in reset
    boot = files[ns + "boot.mcfunction"]
    assert "scoreboard players set $boot tl_boot -1" in boot
    assert "kill @e[type=minecraft:text_display,tag=tl_indicator]" in boot
    assert "function turbolift:spawn_indicators" in boot
    spawn = files[ns + "spawn_indicators.mcfunction"]
    for stop in STOPS:
        assert f"function turbolift:indicator/{stop.id}" in spawn


def test_write_datapack_roundtrip_cleans_stale_files(ctx, tmp_path):
    target = tmp_path / "turbolift"
    target.mkdir()
    (target / "stale.txt").write_text("old", encoding="utf-8")
    count = write_turbolift_datapack(target, layout=ctx["layout"])
    assert count == len(ctx["files"]) == 204
    assert not (target / "stale.txt").exists()
    for rel, text in ctx["files"].items():
        assert (target / rel).read_text(encoding="utf-8") == text


def test_checked_in_datapack_matches_generator(ctx):
    canonical = Path(__file__).resolve().parents[2] / "datapacks" / "turbolift"
    actual = sorted(
        path.relative_to(canonical).as_posix()
        for path in canonical.rglob("*")
        if path.is_file()
    )
    assert actual == sorted(ctx["files"])
    for rel, text in ctx["files"].items():
        assert (canonical / rel).read_text(encoding="utf-8") == text
