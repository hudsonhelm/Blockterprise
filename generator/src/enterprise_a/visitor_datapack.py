"""Generate the visitor-center ``visitor_center`` datapack.

The visitor center's transporter-room button at ``TRANSPORTER_BUTTON`` is a real
oak wall button.  This datapack watches its powered state with a rising-edge
latch, finds players inside the circular transporter room and teleports them to
the ship's central transporter pad on Deck 13 (floor Y=50), preserving facing.
All positions come from :mod:`enterprise_a.visitor_center`; no coordinate is
hand-written in a function file.

Run directly to refresh the checked-in canonical source::

    python -m enterprise_a.visitor_datapack --out datapacks/visitor_center
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from .visitor_center import (
    LABELS,
    SHIP_TRANSPORTER_DEST,
    TRANSPORTER_BUTTON,
)

PACK_NS = "visitor_center"
PACK_DESCRIPTION = "Blockterprise visitor center transporter datapack"
PACK_FORMAT = 129
COOLDOWN_TICKS = 40
BOOT_DELAY_TICKS = 5
BUTTON_QUERY_ON = "minecraft:oak_button[powered=true]"
BUTTON_QUERY_OFF = "minecraft:oak_button[powered=false]"

# The visitor-center transporter room interior: x 86..103, y -19..-14, z -23..-6.
ROOM_BOX = (86, -19, -23, 17, 5, 17)

# Keep the visitor center (labels + button) and the ship pad chunk loaded.
FORCELOAD = (48, -32, 111, 47)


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


def _snbt_text(text: str, *, color: str = "aqua") -> str:
    return f'{{text:"{_esc(text)}",color:"{_esc(color)}"}}'


def _actionbar(text: str, color: str = "aqua") -> str:
    return _snbt_text(text, color=color)


def _room_selector() -> str:
    x, y, z, dx, dy, dz = ROOM_BOX
    return f"x={x},y={y},z={z},dx={dx},dy={dy},dz={dz}"


def generate_visitor_datapack() -> dict[str, str]:
    """Return ``{relative_path: text}`` for the visitor-center datapack."""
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

    put(
        "load.mcfunction",
        _func(
            "scoreboard objectives add vc_cd dummy",
            "scoreboard objectives add vc_latch dummy",
            "scoreboard objectives add vc_boot dummy",
            "scoreboard objectives add vc_leave minecraft.custom:minecraft.leave_game",
            "scoreboard objectives add vc_seen dummy",
            "scoreboard players reset * vc_cd",
            "scoreboard players set $boot vc_boot " + str(BOOT_DELAY_TICKS),
            "scoreboard players set $beam vc_latch 0",
            f"forceload add {FORCELOAD[0]} {FORCELOAD[1]} {FORCELOAD[2]} {FORCELOAD[3]}",
        ),
    )
    put(
        "boot.mcfunction",
        _func(
            "scoreboard players set $boot vc_boot -1",
            "kill @e[type=minecraft:text_display,tag=vc_label]",
            f"function {PACK_NS}:spawn_labels",
        ),
    )
    put(
        "join.mcfunction",
        _func(
            "scoreboard players add @s vc_leave 0",
            "scoreboard players add @s vc_seen 0",
            "scoreboard players operation @s vc_seen = @s vc_leave",
            "tag @s add vc_ready",
            f"function {PACK_NS}:reset_player",
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Visitor center transporter online - press the wall button"),
        ),
    )
    put(
        "relog.mcfunction",
        _func(
            "scoreboard players add @s vc_leave 0",
            "scoreboard players add @s vc_seen 0",
            "scoreboard players operation @s vc_seen = @s vc_leave",
            f"function {PACK_NS}:reset_player",
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Visitor center transporter reset"),
        ),
    )
    put(
        "reset_player.mcfunction",
        _func("scoreboard players set @s vc_cd 0"),
    )
    put(
        "deny_cooldown.mcfunction",
        _func(
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Transporter recharging - wait a moment", "red")
        ),
    )

    bx, by, bz = TRANSPORTER_BUTTON
    selector = _room_selector()
    put(
        "tick_button.mcfunction",
        _func(
            "execute unless score $beam vc_latch matches 1 "
            f"if block {bx} {by} {bz} {BUTTON_QUERY_ON} "
            f"run function {PACK_NS}:beam",
            f"execute if block {bx} {by} {bz} {BUTTON_QUERY_ON} "
            "run scoreboard players set $beam vc_latch 1",
            f"execute if block {bx} {by} {bz} {BUTTON_QUERY_OFF} "
            "run scoreboard players set $beam vc_latch 0",
        ),
    )

    tx, ty, tz = SHIP_TRANSPORTER_DEST
    put(
        "beam.mcfunction",
        _func(
            f"execute as @a[{selector}] run function {PACK_NS}:travel",
            "execute as @e[type=minecraft:armor_stand,tag=vc_probe,"
            f"{selector}] run function {PACK_NS}:travel",
        ),
    )
    put(
        "travel.mcfunction",
        _func(
            "scoreboard players add @s vc_cd 0",
            "execute if score @s vc_cd matches 1.. run function "
            f"{PACK_NS}:deny_cooldown",
            "execute if score @s vc_cd matches 0 run function "
            f"{PACK_NS}:teleport",
        ),
    )
    put(
        "teleport.mcfunction",
        _func(
            f"execute at @s run tp @s {_num(tx)} {_num(ty)} {_num(tz)} ~ ~",
            f"scoreboard players set @s vc_cd {COOLDOWN_TICKS}",
            "execute if entity @s[type=minecraft:player] run title @s actionbar "
            + _actionbar("Transporting to USS Enterprise - Deck 13"),
            "execute if entity @s[type=minecraft:player] run playsound "
            "minecraft:entity.enderman.teleport player @s ~ ~ ~ 1 1",
        ),
    )

    label_lines: list[str] = []
    for x, y, z, text, color in LABELS:
        label_lines.append(
            f"summon minecraft:text_display {_num(x)} {_num(y)} {_num(z)} "
            "{"
            'Tags:["vc_label"],'
            f'text:{{text:"{_esc(text)}",color:"{_esc(color)}"}},'
            'billboard:"center"'
            "}"
        )
    put("spawn_labels.mcfunction", _func(*label_lines))

    put(
        "tick.mcfunction",
        _func(
            "execute if score $boot vc_boot matches 1.. "
            "run scoreboard players remove $boot vc_boot 1",
            "execute if score $boot vc_boot matches 0 run function "
            f"{PACK_NS}:boot",
            "scoreboard players add @a vc_cd 0",
            "scoreboard players add @a vc_leave 0",
            "scoreboard players add @a vc_seen 0",
            "execute as @a[tag=!vc_ready] run function " f"{PACK_NS}:join",
            "execute as @a[tag=vc_ready] unless score @s vc_leave = @s vc_seen "
            f"run function {PACK_NS}:relog",
            "execute as @a[scores={vc_cd=1..}] run scoreboard players remove @s vc_cd 1",
            f"function {PACK_NS}:tick_button",
        ),
    )

    return dict(sorted(files.items()))


def write_visitor_datapack(
    target_dir: str | Path,
    *,
    clean: bool = True,
) -> int:
    """Write the generated datapack into ``target_dir``; return file count."""
    target = Path(target_dir)
    if target.exists() and clean:
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    files = generate_visitor_datapack()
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
        default=str(repo_root / "datapacks" / "visitor_center"),
        help="datapack output folder",
    )
    args = parser.parse_args(argv)
    count = write_visitor_datapack(args.out)
    print(f"wrote {count} datapack files to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
