"""Generate the M5 vanilla ``turbolift`` datapack from the shared stop table.

All shaft/stop coordinates, doors, buttons, indicators, teleport targets and
menu destination ids come from :data:`enterprise_a.turbolift.STOPS` (itself
derived from :data:`enterprise_a.interior.SHAFTS`) and the resolved
:class:`enterprise_a.turbolift.TurboliftLayout`.  No stop coordinate is
hand-written in an ``.mcfunction`` file; running this module (or generating
the default world) rebuilds the complete datapack from the table.

Run directly to refresh the checked-in canonical source::

    python -m enterprise_a.datapack --out datapacks/turbolift
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from .interior import SHAFTS
from .rooms import build_rooms_context
from .turbolift import (
    BUTTON_QUERY_OFF,
    BUTTON_QUERY_ON,
    DOOR_STATES,
    STOPS,
    STOPS_BY_ID,
    STOPS_BY_SHAFT,
    Stop,
    TurboliftLayout,
    resolve_layout,
)

PACK_NS = "turbolift"
PACK_DESCRIPTION = "Blockterprise M5 turbolift datapack (Option A)"
PACK_FORMAT = 129
COOLDOWN_TICKS = 20
DOOR_TIMER_TICKS = 80
BOOT_DELAY_TICKS = 5
CAR_OCCUPANCY_RADIUS = 2.3
SELECTOR_RADIUS = 2.0
CALL_MESSAGE_RADIUS = 2.5

_SHARED_FLOORS = set.intersection(*(set(shaft.stops) for shaft in SHAFTS))
# The highest floor served by every shaft is the through-corridor transfer deck
# (deck 50 joins the trunk and saucer shafts in the current geometry).
TRANSFER_DECK = max(_SHARED_FLOORS) if _SHARED_FLOORS else None


def _num(value: float) -> str:
    if float(value).is_integer():
        return f"{int(value)}.0"
    return str(value)


def _func(*lines: str) -> str:
    return "\n".join(lines) + "\n"


def _json(data: object) -> str:
    return json.dumps(data, indent=2) + "\n"


def _esc(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _snbt_text(
    text: str,
    *,
    color: str = "aqua",
    bold: bool = False,
    underlined: bool = False,
    click_command: str | None = None,
) -> str:
    fields = [f'text:"{_esc(text)}"', f'color:"{_esc(color)}"']
    if bold:
        fields.append("bold:true")
    if underlined:
        fields.append("underlined:true")
    if click_command is not None:
        fields.append(
            'click_event:{action:"run_command",command:"'
            + _esc(click_command)
            + '"}'
        )
    return "{" + ",".join(fields) + "}"


def _actionbar(text: str, color: str = "aqua") -> str:
    return _snbt_text(text, color=color)


def _shaft_title(shaft_name: str) -> str:
    return shaft_name.capitalize()


def _runtime_cells(stop: Stop, layout: TurboliftLayout) -> tuple[tuple[int, int, int], ...]:
    ix, iy, iz = stop.indicator_pos
    return (
        *stop.floor_cells(),
        *stop.door_cells,
        stop.light_cell,
        layout.call[stop.id].cell,
        layout.selector[stop.id].cell,
        (int(ix), int(iy), int(iz)),
    )


def _forceload_bounds(
    layout: TurboliftLayout,
) -> list[tuple[int, int, int, int]]:
    bounds: list[tuple[int, int, int, int]] = []
    for shaft in SHAFTS:
        cells = [
            cell
            for stop in STOPS
            if stop.shaft_name == shaft.name
            for cell in _runtime_cells(stop, layout)
        ]
        if not cells:
            continue
        bounds.append(
            (
                min(x for x, _y, _z in cells),
                min(z for _x, _y, z in cells),
                max(x for x, _y, _z in cells),
                max(z for _x, _y, z in cells),
            )
        )
    return bounds


def default_layout() -> TurboliftLayout:
    world, protected, _footprints, _corridors = build_rooms_context()
    return resolve_layout(world, protected)


def generate_turbolift_datapack(
    layout: TurboliftLayout | None = None,
) -> dict[str, str]:
    """Return ``{relative_path: text}`` for the complete datapack."""
    if layout is None:
        layout = default_layout()
    files: dict[str, str] = {}
    files["pack.mcmeta"] = _json(
        {
            "pack": {
                "description": PACK_DESCRIPTION,
                "min_format": PACK_FORMAT,
                "max_format": PACK_FORMAT,
            }
        }
    )
    files["data/minecraft/tags/function/load.json"] = _json(
        {"values": [f"{PACK_NS}:load"]}
    )
    files["data/minecraft/tags/function/tick.json"] = _json(
        {"values": [f"{PACK_NS}:tick"]}
    )

    def put(name: str, text: str) -> None:
        files[f"data/{PACK_NS}/function/{name}"] = text

    # --- load: objectives, transient reset, latches, forceload ---------------
    load_lines = [
        "scoreboard objectives add tl_select trigger",
        "scoreboard objectives add tl_cd dummy",
        "scoreboard objectives add tl_stop dummy",
        "scoreboard objectives add tl_latch dummy",
        "scoreboard objectives add tl_timer dummy",
        "scoreboard objectives add tl_boot dummy",
        "scoreboard objectives add tl_leave minecraft.custom:minecraft.leave_game",
        "scoreboard objectives add tl_seen dummy",
        "scoreboard players reset * tl_cd",
        "scoreboard players reset * tl_select",
        "scoreboard players reset * tl_stop",
        f"scoreboard players set $boot tl_boot {BOOT_DELAY_TICKS}",
    ]
    for stop in STOPS:
        load_lines.extend(
            [
                f"scoreboard players set $call_{stop.id} tl_latch 0",
                f"scoreboard players set $sel_{stop.id} tl_latch 0",
                f"scoreboard players set $door_{stop.id} tl_timer 0",
            ]
        )
    for x0, z0, x1, z1 in _forceload_bounds(layout):
        load_lines.append(f"forceload add {x0} {z0} {x1} {z1}")
    put("load.mcfunction", _func(*load_lines))

    # --- boot / join / relog / reset -----------------------------------------
    put(
        "boot.mcfunction",
        _func(
            "scoreboard players set $boot tl_boot -1",
            "kill @e[type=minecraft:text_display,tag=tl_indicator]",
            f"function {PACK_NS}:spawn_indicators",
        ),
    )
    put(
        "join.mcfunction",
        _func(
            "scoreboard players add @s tl_leave 0",
            "scoreboard players add @s tl_seen 0",
            "scoreboard players operation @s tl_seen = @s tl_leave",
            "tag @s add tl_ready",
            f"function {PACK_NS}:reset_player",
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Turbolift online - press a call button"),
        ),
    )
    put(
        "relog.mcfunction",
        _func(
            "scoreboard players add @s tl_leave 0",
            "scoreboard players add @s tl_seen 0",
            "scoreboard players operation @s tl_seen = @s tl_leave",
            f"function {PACK_NS}:reset_player",
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Turbolift reset"),
        ),
    )
    put(
        "reset_player.mcfunction",
        _func(
            "scoreboard players set @s tl_cd 0",
            "scoreboard players set @s tl_select 0",
            "scoreboard players set @s tl_stop 0",
        ),
    )
    put(
        "deny_cooldown.mcfunction",
        _func(
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Turbolift busy - wait a moment", "red")
        ),
    )

    # --- trigger dispatch / travel -------------------------------------------
    select_lines = [
        f"execute if score @s tl_select matches {stop.id} run function "
        f"{PACK_NS}:travel/{stop.id}"
        for stop in STOPS
    ]
    select_lines.append("scoreboard players set @s tl_select 0")
    put("select.mcfunction", _func(*select_lines))

    for stop in STOPS:
        spawn_x, spawn_y, spawn_z = stop.car_spawn
        put(
            f"travel/{stop.id}.mcfunction",
            _func(
                "scoreboard players add @s tl_cd 0",
                "execute if score @s tl_cd matches 1.. run function "
                f"{PACK_NS}:deny_cooldown",
                "execute if score @s tl_cd matches 0 run function "
                f"{PACK_NS}:go/{stop.id}",
            ),
        )
        put(
            f"go/{stop.id}.mcfunction",
            _func(
                f"function {PACK_NS}:open/{stop.id}",
                f"execute at @s run tp @s {_num(spawn_x)} {_num(spawn_y)} "
                f"{_num(spawn_z)} ~ ~",
                f"scoreboard players set @s tl_cd {COOLDOWN_TICKS}",
                f"scoreboard players set @s tl_stop {stop.id}",
                "execute if entity @s[type=minecraft:player] run title @s actionbar "
                + _actionbar(
                    f"Deck {stop.floor} - {_shaft_title(stop.shaft_name)}"
                ),
            ),
        )

    # --- doors / buttons / calls / selector menus ----------------------------
    for stop in STOPS:
        open_lines: list[str] = []
        for z in (stop.shaft.z0, stop.shaft.z0 + 1):
            lower_y = stop.floor + 1
            upper_y = stop.floor + 2
            open_lines.extend(
                [
                    f"setblock {stop.shaft.door_wall_x} {lower_y} {z} minecraft:air",
                    f"setblock {stop.shaft.door_wall_x} {upper_y} {z} minecraft:air",
                    f"execute positioned {_num(stop.shaft.door_wall_x + 0.5)} "
                    f"{_num(lower_y + 0.5)} {_num(z + 0.5)} "
                    "run kill @e[type=minecraft:item,distance=..1.2]",
                ]
            )
        open_lines.extend(
            [
                f"scoreboard players set $door_{stop.id} tl_timer {DOOR_TIMER_TICKS}",
                "execute unless entity "
                "@e[type=minecraft:text_display,tag=tl_stop_"
                f"{stop.id}] run function {PACK_NS}:indicator/{stop.id}",
            ]
        )
        put(f"open/{stop.id}.mcfunction", _func(*open_lines))

        close_lines = [
            f"setblock {x} {y} {z} {state}"
            for (x, y, z), state in stop.door_states()
        ]
        close_lines.append(f"scoreboard players set $door_{stop.id} tl_timer 0")
        put(f"close/{stop.id}.mcfunction", _func(*close_lines))

        call_spec = layout.call[stop.id]
        bx, by, bz = call_spec.cell
        put(
            f"call/{stop.id}.mcfunction",
            _func(
                f"function {PACK_NS}:open/{stop.id}",
                "execute as @a["
                f"x={_num(bx + 0.5)},y={_num(by + 0.5)},z={_num(bz + 0.5)},"
                f"distance=..{_num(CALL_MESSAGE_RADIUS)}] run title @s actionbar "
                + _actionbar(f"Turbolift doors open - Deck {stop.floor}"),
            ),
        )
        put(
            f"call_button/{stop.id}.mcfunction",
            _func(
                f"scoreboard players set $call_{stop.id} tl_latch 1",
                f"function {PACK_NS}:call/{stop.id}",
            ),
        )

        sel_spec = layout.selector[stop.id]
        cx, cy, cz = stop.car_center
        put(
            f"selector/{stop.id}.mcfunction",
            _func(
                f"function {PACK_NS}:open/{stop.id}",
                "execute as @a["
                f"x={_num(cx)},y={_num(cy)},z={_num(cz)},"
                f"distance=..{_num(SELECTOR_RADIUS)}] "
                f"run function {PACK_NS}:menu/{stop.id}",
            ),
        )
        put(
            f"selector_button/{stop.id}.mcfunction",
            _func(
                f"scoreboard players set $sel_{stop.id} tl_latch 1",
                f"function {PACK_NS}:selector/{stop.id}",
            ),
        )

        menu_lines: list[str] = [
            "execute if entity @s[type=minecraft:player] run tellraw @s "
            + _snbt_text(
                f"Turbolift - {_shaft_title(stop.shaft_name)} shaft "
                f"(Deck {stop.floor})",
                color="gold",
                bold=True,
            ),
            "execute if entity @s[type=minecraft:player] run tellraw @s "
            + _snbt_text("Select a destination:", color="gray"),
        ]
        for dest in STOPS_BY_SHAFT[stop.shaft_name]:
            if dest.id == stop.id:
                continue
            menu_lines.append(
                "execute if entity @s[type=minecraft:player] run tellraw @s "
                + _snbt_text(
                    f"[ Deck {dest.floor} ]",
                    color="aqua",
                    underlined=True,
                    click_command=f"/trigger tl_select set {dest.id}",
                )
            )
        if TRANSFER_DECK is not None and stop.floor == TRANSFER_DECK:
            menu_lines.append(
                "execute if entity @s[type=minecraft:player] run tellraw @s "
                + _snbt_text(
                    "Transfer: exit here and cross the "
                    f"deck {TRANSFER_DECK} corridor to the other shaft.",
                    color="yellow",
                )
            )
        put(f"menu/{stop.id}.mcfunction", _func(*menu_lines))

        ix, iy, iz = stop.indicator_pos
        put(
            f"indicator/{stop.id}.mcfunction",
            _func(
                f"summon minecraft:text_display {_num(ix)} {_num(iy)} {_num(iz)} "
                "{"
                f'Tags:["tl_indicator","tl_stop_{stop.id}"],'
                f'text:{{text:"DECK {stop.floor}",color:"aqua"}},'
                'billboard:"center"'
                "}"
            ),
        )

    put(
        "spawn_indicators.mcfunction",
        _func(
            *[f"function {PACK_NS}:indicator/{stop.id}" for stop in STOPS]
        ),
    )

    # --- tick / buttons / doors ----------------------------------------------
    put(
        "tick.mcfunction",
        _func(
            "execute if score $boot tl_boot matches 1.. run scoreboard players remove $boot tl_boot 1",
            "execute if score $boot tl_boot matches 0 run function "
            f"{PACK_NS}:boot",
            "scoreboard players add @a tl_cd 0",
            "scoreboard players add @a tl_select 0",
            "scoreboard players add @a tl_stop 0",
            "scoreboard players add @a tl_leave 0",
            "scoreboard players add @a tl_seen 0",
            "execute as @a[tag=!tl_ready] run function " f"{PACK_NS}:join",
            "execute as @a[tag=tl_ready] unless score @s tl_leave = @s tl_seen "
            f"run function {PACK_NS}:relog",
            "execute as @a[scores={tl_cd=1..}] run scoreboard players remove @s tl_cd 1",
            "execute as @a[scores={tl_select=1..}] run function "
            f"{PACK_NS}:select",
            "execute as @a run scoreboard players enable @s tl_select",
            f"function {PACK_NS}:tick_buttons",
            f"function {PACK_NS}:tick_doors",
        ),
    )

    button_lines: list[str] = []
    for stop in STOPS:
        call_cell = layout.call[stop.id].cell
        sel_cell = layout.selector[stop.id].cell
        for kind, coords, fn in (
            ("call", call_cell, "call_button"),
            ("sel", sel_cell, "selector_button"),
        ):
            x, y, z = coords
            score = f"${kind}_{stop.id}"
            button_lines.extend(
                [
                    f"execute unless score {score} tl_latch matches 1 "
                    f"if block {x} {y} {z} {BUTTON_QUERY_ON} "
                    f"run function {PACK_NS}:{fn}/{stop.id}",
                    f"execute if block {x} {y} {z} {BUTTON_QUERY_ON} "
                    f"run scoreboard players set {score} tl_latch 1",
                    f"execute if block {x} {y} {z} {BUTTON_QUERY_OFF} "
                    f"run scoreboard players set {score} tl_latch 0",
                ]
            )
    put("tick_buttons.mcfunction", _func(*button_lines))

    door_lines: list[str] = []
    for stop in STOPS:
        dx, dy, dz = stop.door_check_cell
        cx, cy, cz = stop.car_center
        door_lines.extend(
            [
                f"execute if score $door_{stop.id} tl_timer matches 1.. "
                f"run scoreboard players remove $door_{stop.id} tl_timer 1",
                f"execute if score $door_{stop.id} tl_timer matches 0 "
                f"if block {dx} {dy} {dz} minecraft:air "
                "unless entity @a["
                f"x={_num(cx)},y={_num(cy)},z={_num(cz)},"
                f"distance=..{_num(CAR_OCCUPANCY_RADIUS)}] "
                f"run function {PACK_NS}:close/{stop.id}",
            ]
        )
    put("tick_doors.mcfunction", _func(*door_lines))

    assert DOOR_STATES <= {
        state for stop in STOPS for _cell, state in stop.door_states()
    }
    assert STOPS_BY_ID == {stop.id: stop for stop in STOPS}
    return dict(sorted(files.items()))


def write_turbolift_datapack(
    target_dir: str | Path,
    *,
    layout: TurboliftLayout | None = None,
    clean: bool = True,
) -> int:
    """Write the generated datapack into ``target_dir``; return file count."""
    target = Path(target_dir)
    if target.exists() and clean:
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    files = generate_turbolift_datapack(layout)
    for rel, text in files.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return len(files)


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=str(repo_root / "datapacks" / "turbolift"),
        help="datapack output folder",
    )
    args = parser.parse_args(argv)
    count = write_turbolift_datapack(args.out)
    print(f"wrote {count} datapack files to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
