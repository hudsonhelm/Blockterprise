#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and verify M5.

The default world now includes the generated ``turbolift`` datapack.  This
gate checks, through RCON on the local vanilla 26.4.1 server:

* the packaged datapack is present in the world and loaded by the server;
* every stop has a solid static car floor, closed full-state iron doors, a
  flush wall light, an exterior call button, an in-car selector button and
  exactly one deck indicator text_display;
* selecting any of the 19 stops teleports an occupant (armor stand) to the
  exact car spawn, preserving rotation, setting cooldown/stop scores and
  opening all four door cells; closing restores the exact door states;
* every ordered same-shaft stop pair works;
* every cross-shaft pair transfers via deck 50: travel to the deck-50 car,
  open the other shaft's call-button door, cross the cleared deck-50 corridor
  row and travel to the destination;
* cooldown gating, join/relog reset functions and physical wall-button
  rising-edge latches work; auto-close restores closed doors without item
  drops;
* the server log has no block/palette, datapack/function or command errors.

There is no Node/mineflayer client available in this workspace, so the tests
drive the generated functions with a tagged armor stand.  The physical button
tests update the real button block states so the datapack's own tick handlers
detect powered=true/false exactly as they do for a client click.

Run with the project venv:
    python tools/verify_m5.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from mcrcon import MCRcon

from verify_m3 import (
    BAD_LOG_PATTERNS,
    IGNORED_LOG_EXCEPTION_MARKERS,
    bad_log_lines,
    read_properties,
    wait_for_rcon,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = REPO_ROOT / "tools" / "server"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / "java.exe"
WORLD_ROOT = REPO_ROOT / "build"
WORLD_NAME = "starblock"
LOG_PATH = WORLD_ROOT / "_verify_m5_server.log"

AIR = "minecraft:air"
IRON = "minecraft:iron_block"
WHITE = "minecraft:white_concrete"
YELLOW = "minecraft:yellow_concrete"
SEA = "minecraft:sea_lantern"
CAR_LIGHT = "minecraft:pearlescent_froglight"
BUTTON_NORTH_OFF = "minecraft:oak_button[face=wall,facing=north,powered=false]"
BUTTON_NORTH_ON = "minecraft:oak_button[face=wall,facing=north,powered=true]"
BUTTON_SOUTH_OFF = "minecraft:oak_button[face=wall,facing=south,powered=false]"
BUTTON_SOUTH_ON = "minecraft:oak_button[face=wall,facing=south,powered=true]"

# shared interior.SHAFTS geometry, current M5 stop layout
SHAFTS_SPEC: list[tuple[str, int, int, int, int, int, int]] = [
    ("trunk", 16, -1, 18, 19, 2, 50),
    ("saucer", 81, -1, 80, 79, 42, 62),
]

M5_LOG_PATTERNS = (
    "failed to load function",
    "failed to load data pack",
    "error loading data pack",
    "error while executing function",
    "unknown or incomplete command",
    "invalid chat component",
    "couldn't parse",
    "unknown function",
    "unknown scoreboard objective",
    "invalid command",
    "failed to execute function",
)


def diag_log(line: str) -> bool:
    return any(pattern in line.lower() for pattern in M5_LOG_PATTERNS)


def bad_m5_log_lines(log_text: str) -> list[str]:
    bad: list[str] = []
    for line in log_text.splitlines():
        low = line.lower()
        if any(pattern in low for pattern in BAD_LOG_PATTERNS):
            if all(marker in low for marker in IGNORED_LOG_EXCEPTION_MARKERS):
                continue
            bad.append(line)
        elif diag_log(line):
            bad.append(line)
    return bad


DECK_LEVELS = tuple(range(2, 63, 4))
BRIDGE_FLOOR = DECK_LEVELS[-1]


def deck_label(floor: int) -> str:
    return "Bridge" if floor == BRIDGE_FLOOR else f"Deck {DECK_LEVELS.index(floor) + 1}"


def door_state(half: str, hinge: str, *, open: bool = False) -> str:
    return (
        "minecraft:iron_door[facing=east,"
        f"half={half},hinge={hinge},open={'true' if open else 'false'},powered=false]"
    )


@dataclass(frozen=True)
class Stop:
    id: int
    shaft: str
    floor: int
    x0: int
    z0: int
    door_x: int
    threshold_x: int
    door_side: int
    call: tuple[int, int, int]
    selector: tuple[int, int, int]
    floor_state: str
    light: tuple[int, int, int]

    @property
    def spawn(self) -> tuple[float, float, float]:
        return (self.x0 + 0.5, float(self.floor + 1), self.z0 + 0.5)

    @property
    def center(self) -> tuple[float, float, float]:
        return (float(self.x0 + 1), float(self.floor + 1), float(self.z0 + 1))

    @property
    def indicator(self) -> tuple[float, float, float]:
        return (float(self.x0 + 1), self.floor + 2.55, float(self.z0 + 1))

    def floor_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(
            (x, self.floor, z)
            for x in (self.x0, self.x0 + 1)
            for z in (self.z0, self.z0 + 1)
        )

    def door_states(
        self, *, open: bool = False
    ) -> tuple[tuple[tuple[int, int, int], str], ...]:
        result: list[tuple[tuple[int, int, int], str]] = []
        for z in (self.z0, self.z0 + 1):
            hinge = "left" if z == self.z0 else "right"
            result.append(
                ((self.door_x, self.floor + 1, z), door_state("lower", hinge, open=open))
            )
            result.append(
                ((self.door_x, self.floor + 2, z), door_state("upper", hinge, open=open))
            )
        return tuple(result)

    @property
    def door_cells(self) -> tuple[tuple[int, int, int], ...]:
        return tuple(cell for cell, _state in self.door_states())

    @property
    def door_check_cell(self) -> tuple[int, int, int]:
        return (self.door_x, self.floor + 1, self.z0)


def build_stops() -> list[Stop]:
    stops: list[Stop] = []
    sid = 1
    for name, x0, z0, door_x, thr_x, first, last in SHAFTS_SPEC:
        side = 1 if door_x > x0 else -1
        for floor in range(first, last + 1, 4):
            if name == "trunk":
                call = (thr_x + side, floor + 2, z0)
            elif floor == last:
                call = (thr_x, floor + 2, z0)
            else:
                call = (thr_x + side, floor + 2, z0)
            selector = (x0, floor + 2, z0 + 1)
            floor_state = WHITE if name == "trunk" and floor == 2 else IRON
            light_x = x0 - 1 if side > 0 else x0 + 2
            stops.append(
                Stop(
                    id=sid,
                    shaft=name,
                    floor=floor,
                    x0=x0,
                    z0=z0,
                    door_x=door_x,
                    threshold_x=thr_x,
                    door_side=side,
                    call=call,
                    selector=selector,
                    floor_state=floor_state,
                    light=(light_x, floor + 2, z0),
                )
            )
            sid += 1
    return stops


STOPS = build_stops()
STOPS_BY_ID = {stop.id: stop for stop in STOPS}
STOPS_BY_SHAFT: dict[str, list[Stop]] = {}
for _stop in STOPS:
    STOPS_BY_SHAFT.setdefault(_stop.shaft, []).append(_stop)
TRUNK_STOPS = STOPS_BY_SHAFT["trunk"]
SAUCER_STOPS = STOPS_BY_SHAFT["saucer"]
TRANSFER_DECK = 50
TRUNK_TRANSFER = next(
    stop for stop in TRUNK_STOPS if stop.floor == TRANSFER_DECK
)
SAUCER_TRANSFER = next(
    stop for stop in SAUCER_STOPS if stop.floor == TRANSFER_DECK
)
PROBE = "@e[type=minecraft:armor_stand,tag=tl_probe,limit=1]"
PROBE_ALL = "@e[type=minecraft:armor_stand,tag=tl_probe]"

POS_RE = re.compile(
    r"entity data: \[(-?[0-9.]+)d, (-?[0-9.]+)d, (-?[0-9.]+)d\]"
)
ROT_RE = re.compile(
    r"entity data: \[(-?[0-9.]+)f, (-?[0-9.]+)f\]"
)
SCORE_RE = re.compile(r"has (-?[0-9]+) \[")
COUNT_RE = re.compile(r"Count: ([0-9]+)")


class Runner:
    def __init__(self, conn: MCRcon):
        self.conn = conn
        self.passed = 0
        self.failures: list[str] = []

    def cmd(self, command: str) -> str:
        return self.conn.command(command)

    def check(self, label: str, ok: bool, detail: str = "") -> bool:
        if ok:
            self.passed += 1
        else:
            self.failures.append(f"{label}: {detail}" if detail else label)
        return ok

    def block_is(self, x: int, y: int, z: int, state: str) -> bool:
        response = self.cmd(f"execute if block {x} {y} {z} {state}")
        return "test passed" in response.strip().lower()

    def block(
        self,
        label: str,
        x: int,
        y: int,
        z: int,
        state: str,
        *,
        negate: bool = False,
    ) -> bool:
        verb = "unless" if negate else "if"
        response = self.cmd(f"execute {verb} block {x} {y} {z} {state}")
        ok = "test passed" in response.strip().lower()
        return self.check(
            label,
            ok,
            f"({x},{y},{z}) expected {'not ' if negate else ''}{state}: {response!r}",
        )

    def air(self, label: str, x: int, y: int, z: int) -> bool:
        return self.block(label, x, y, z, AIR)

    def non_air(self, label: str, x: int, y: int, z: int) -> bool:
        return self.block(label, x, y, z, AIR, negate=True)

    def entity_count(self, selector: str) -> int:
        response = self.cmd(f"execute if entity {selector}")
        if "test failed" in response.lower():
            return 0
        match = COUNT_RE.search(response)
        return int(match.group(1)) if match else 1

    def get_score(self, target: str, objective: str) -> int | None:
        response = self.cmd(f"scoreboard players get {target} {objective}")
        match = SCORE_RE.search(response)
        return int(match.group(1)) if match else None

    def score(self, label: str, target: str, objective: str, expected: int) -> bool:
        actual = self.get_score(target, objective)
        return self.check(
            label,
            actual == expected,
            f"{target} {objective} expected {expected}, got {actual}",
        )

    def score_at_least(self, label: str, target: str, objective: str, minimum: int) -> bool:
        actual = self.get_score(target, objective)
        return self.check(
            label,
            actual is not None and actual >= minimum,
            f"{target} {objective} expected >= {minimum}, got {actual}",
        )

    def probe_pos(self) -> tuple[float, float, float] | None:
        response = self.cmd(f"data get entity {PROBE} Pos")
        match = POS_RE.search(response)
        if not match:
            return None
        return tuple(float(value) for value in match.groups())

    def probe_rot(self) -> tuple[float, float] | None:
        response = self.cmd(f"data get entity {PROBE} Rotation")
        match = ROT_RE.search(response)
        if not match:
            return None
        return tuple(float(value) for value in match.groups())

    def expect_probe_at(
        self,
        label: str,
        stop: Stop,
        rotation: tuple[float, float] | None = None,
    ) -> None:
        pos = self.probe_pos()
        expected = stop.spawn
        ok = (
            pos is not None
            and all(abs(a - b) < 1e-4 for a, b in zip(pos, expected))
        )
        self.check(
            f"{label} position",
            ok,
            f"expected {expected}, got {pos}",
        )
        if rotation is not None:
            rot = self.probe_rot()
            ok = (
                rot is not None
                and all(abs(a - b) < 1e-4 for a, b in zip(rot, rotation))
            )
            self.check(
                f"{label} facing preserved",
                ok,
                f"expected {rotation}, got {rot}",
            )
        self.score(f"{label} tl_stop", PROBE, "tl_stop", stop.id)

    def assert_doors_open(self, stop: Stop) -> None:
        for (x, y, z), state in stop.door_states(open=True):
            self.block(f"stop {stop.id} door open ({x},{y},{z})", x, y, z, state)

    def assert_doors_closed(self, stop: Stop) -> None:
        for (x, y, z), state in stop.door_states():
            self.block(f"stop {stop.id} door closed ({x},{y},{z})", x, y, z, state)

    def set_probe(
        self,
        x: float,
        y: float,
        z: float,
        yaw: float,
        pitch: float,
        *,
        reset_cd: bool = True,
    ) -> None:
        self.cmd(f"tp {PROBE} {x} {y} {z} {yaw} {pitch}")
        if reset_cd:
            self.cmd(f"scoreboard players set {PROBE} tl_cd 0")
        self.cmd(f"scoreboard players set {PROBE} tl_select 0")

    def travel(self, stop_id: int) -> None:
        self.cmd(f"execute as {PROBE} run function turbolift:travel/{stop_id}")

    def close_stop(self, stop_id: int) -> None:
        self.cmd(f"function turbolift:close/{stop_id}")


def wait_until(predicate, timeout: float, interval: float = 0.2) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def main() -> int:
    props_path = SERVER_DIR / "server.properties"
    if not props_path.is_file():
        print(f"missing {props_path}", file=sys.stderr)
        return 2
    props = read_properties(props_path)
    if props.get("enable-rcon", "").lower() != "true":
        print("RCON is not enabled in tools/server/server.properties", file=sys.stderr)
        return 2
    host = props.get("server-ip", "127.0.0.1") or "127.0.0.1"
    if host not in {"127.0.0.1", "localhost"}:
        print(f"refusing to start: server-ip={host} is not loopback", file=sys.stderr)
        return 2
    port = int(props.get("rcon.port", "25575"))
    password = props["rcon.password"]
    world_dir = WORLD_ROOT / WORLD_NAME
    if not (world_dir / "level.dat").is_file():
        print(
            f"missing world {world_dir} (run python -m enterprise_a.starblock)",
            file=sys.stderr,
        )
        return 2
    if not JAVA_EXE.is_file() or not (SERVER_DIR / "server.jar").is_file():
        print("missing tools/java/bin/java.exe or tools/server/server.jar", file=sys.stderr)
        return 2

    pack_dir = world_dir / "datapacks" / "turbolift"
    pack_files = sorted(
        path.relative_to(pack_dir).as_posix()
        for path in pack_dir.rglob("*")
        if path.is_file()
    ) if pack_dir.is_dir() else []
    expected_pack_files = 3 + 11 + len(STOPS) * 10
    pre_failures: list[str] = []
    if "pack.mcmeta" not in pack_files:
        pre_failures.append(f"missing packaged datapack {pack_dir / 'pack.mcmeta'}")
    if len(pack_files) != expected_pack_files:
        pre_failures.append(
            f"packaged datapack has {len(pack_files)} files, expected {expected_pack_files}"
        )
    for required_rel in (
        "data/minecraft/tags/function/load.json",
        "data/minecraft/tags/function/tick.json",
        "data/turbolift/function/load.mcfunction",
        "data/turbolift/function/tick.mcfunction",
    ):
        if required_rel not in pack_files:
            pre_failures.append(f"packaged datapack missing {required_rel}")

    command = [
        str(JAVA_EXE),
        "-Xmx4G",
        "-jar",
        "server.jar",
        "--universe",
        str(WORLD_ROOT),
        "--world",
        WORLD_NAME,
        "nogui",
    ]
    log_file = LOG_PATH.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        command,
        cwd=str(SERVER_DIR),
        stdin=subprocess.DEVNULL,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    failures: list[str] = list(pre_failures)
    passed = 0
    conn = None
    try:
        conn = wait_for_rcon(proc, port, password)
        runner = Runner(conn)
        try:
            # Give the load/tick functions time to boot and spawn indicators.
            booted = wait_until(
                lambda: runner.entity_count(
                    "@e[type=minecraft:text_display,tag=tl_indicator]"
                )
                == len(STOPS),
                timeout=30.0,
                interval=0.25,
            )
            runner.check(
                "datapack boot spawned 19 indicators",
                booted,
                f"count={runner.entity_count('@e[type=minecraft:text_display,tag=tl_indicator]')}",
            )
            if not booted:
                raise RuntimeError("datapack did not boot within 30 s")

            enabled_packs = conn.command("datapack list enabled")
            runner.check(
                "turbolift datapack is enabled",
                "file/turbolift" in enabled_packs,
                enabled_packs[:300],
            )

            objectives = conn.command("scoreboard objectives list")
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
                runner.check(
                    f"objective {objective} exists",
                    f"[{objective}]" in objectives,
                    objectives,
                )

            # Force-load the ship window for block checks/tests (fits under
            # vanilla's 256-chunk force-load cap: 21x11 = 231 chunks).
            conn.command("forceload add -160 -80 160 80")
            waited = 0.0
            while waited < 60.0:
                probe = conn.command(
                    "execute if block 0 0 0 minecraft:gray_concrete"
                )
                if "not loaded" not in probe:
                    break
                time.sleep(1.0)
                waited += 1.0

            # ---------------------------------------------------------------
            # 1. Static car/button/light/indicator geometry
            # ---------------------------------------------------------------
            for stop in STOPS:
                for cell in stop.floor_cells():
                    runner.block(
                        f"stop {stop.id} car floor {cell}",
                        *cell,
                        stop.floor_state,
                    )
                runner.block(
                    f"stop {stop.id} car light",
                    *stop.light,
                    CAR_LIGHT,
                )
                for (x, y, z), state in stop.door_states():
                    runner.block(
                        f"stop {stop.id} closed door ({x},{y},{z})",
                        x,
                        y,
                        z,
                        state,
                    )
                runner.block(
                    f"stop {stop.id} call button",
                    *stop.call,
                    BUTTON_SOUTH_OFF,
                )
                runner.block(
                    f"stop {stop.id} selector button",
                    *stop.selector,
                    BUTTON_NORTH_OFF,
                )
                cx, cy, cz = stop.call
                runner.non_air(
                    f"stop {stop.id} call button support",
                    cx,
                    cy,
                    cz - 1,
                )
                sx, sy, sz = stop.selector
                runner.non_air(
                    f"stop {stop.id} selector button support",
                    sx,
                    sy,
                    sz + 1,
                )
                for x in (stop.x0, stop.x0 + 1):
                    for z in (stop.z0, stop.z0 + 1):
                        for dy in (1, 2, 3):
                            cell = (x, stop.floor + dy, z)
                            if cell == stop.selector:
                                continue
                            runner.air(
                                f"stop {stop.id} car headroom {cell}",
                                *cell,
                            )
                # Doorway thresholds and lintels remain intact for exit.
                for z in (stop.z0, stop.z0 + 1):
                    threshold_state = (
                        WHITE
                        if stop.shaft == "trunk" and stop.floor == 2
                        else YELLOW
                    )
                    runner.block(
                        f"stop {stop.id} threshold ({stop.threshold_x},{z})",
                        stop.threshold_x,
                        stop.floor,
                        z,
                        threshold_state,
                    )
                    runner.block(
                        f"stop {stop.id} lintel ({stop.door_x},{z})",
                        stop.door_x,
                        stop.floor + 3,
                        z,
                        SEA,
                    )

                indicator_selector = (
                    "@e[type=minecraft:text_display,"
                    f"tag=tl_stop_{stop.id},limit=1]"
                )
                runner.check(
                    f"indicator stop {stop.id} unique",
                    runner.entity_count(
                        f"@e[type=minecraft:text_display,tag=tl_stop_{stop.id}]"
                    )
                    == 1,
                )
                indicator_data = conn.command(
                    f"data get entity {indicator_selector}"
                )
                runner.check(
                    f"indicator stop {stop.id} deck text",
                    f'"{deck_label(stop.floor).upper()}"' in indicator_data
                    and 'color: "aqua"' in indicator_data,
                    indicator_data[:300],
                )
                pos_data = conn.command(
                    f"data get entity {indicator_selector} Pos"
                )
                match = POS_RE.search(pos_data)
                expected_indicator = stop.indicator
                runner.check(
                    f"indicator stop {stop.id} position",
                    match is not None
                    and all(
                        abs(float(a) - b) < 0.02
                        for a, b in zip(match.groups(), expected_indicator)
                    ),
                    f"expected {expected_indicator}, got {pos_data!r}",
                )

            # ---------------------------------------------------------------
            # 2. Spawn one armor-stand probe
            # ---------------------------------------------------------------
            conn.command(f"kill {PROBE_ALL}")
            conn.command(
                f"summon minecraft:armor_stand 0.5 -18.0 0.5 "
                '{Tags:["tl_probe"],NoGravity:1b}'
            )
            runner.check(
                "probe armor stand spawned",
                runner.entity_count(PROBE_ALL) == 1,
            )

            # ---------------------------------------------------------------
            # 3. Every destination arrival: exact spawn, facing, doors open,
            #    cooldown set, then exact close.
            # ---------------------------------------------------------------
            for stop in STOPS:
                yaw = float(((stop.id * 47) % 300) - 150)
                pitch = float(((stop.id * 13) % 70) - 35)
                rotation = (yaw, pitch)
                runner.set_probe(0.5, -18.0, 0.5, yaw, pitch)
                runner.travel(stop.id)
                runner.expect_probe_at(
                    f"arrival stop {stop.id} ({stop.shaft} {stop.floor})",
                    stop,
                    rotation,
                )
                runner.score(
                    f"arrival stop {stop.id} cooldown",
                    PROBE,
                    "tl_cd",
                    20,
                )
                runner.assert_doors_open(stop)
                runner.close_stop(stop.id)
                runner.assert_doors_closed(stop)

            # ---------------------------------------------------------------
            # 4. Cooldown gating and join/relog reset functions
            # ---------------------------------------------------------------
            stop1, stop2, stop3 = STOPS_BY_ID[1], STOPS_BY_ID[2], STOPS_BY_ID[3]
            runner.set_probe(*stop1.spawn, 25.0, 10.0)
            runner.travel(stop2.id)
            runner.expect_probe_at("cooldown first travel", stop2, (25.0, 10.0))
            runner.score("cooldown score set", PROBE, "tl_cd", 20)
            runner.travel(stop3.id)
            runner.expect_probe_at("cooldown blocks second travel", stop2)
            runner.score(
                "cooldown still active", PROBE, "tl_cd", 20
            )
            conn.command(f"scoreboard players set {PROBE} tl_cd 0")
            runner.travel(stop3.id)
            runner.expect_probe_at(
                "cooldown cleared travel", stop3, (25.0, 10.0)
            )
            runner.close_stop(stop2.id)
            runner.close_stop(stop3.id)

            conn.command(f"tag {PROBE} remove tl_ready")
            conn.command(f"scoreboard players set {PROBE} tl_cd 17")
            conn.command(f"scoreboard players set {PROBE} tl_select 7")
            conn.command(f"scoreboard players set {PROBE} tl_stop 9")
            conn.command(f"execute as {PROBE} run function turbolift:join")
            runner.score("join resets cooldown", PROBE, "tl_cd", 0)
            runner.score("join resets trigger", PROBE, "tl_select", 0)
            runner.score("join resets stop", PROBE, "tl_stop", 0)
            runner.check(
                "join tags player ready",
                runner.entity_count(f"@e[tag=tl_ready,tag=tl_probe]") == 1,
            )
            conn.command(f"scoreboard players set {PROBE} tl_cd 17")
            conn.command(f"scoreboard players set {PROBE} tl_select 7")
            conn.command(f"scoreboard players set {PROBE} tl_stop 9")
            conn.command(f"execute as {PROBE} run function turbolift:relog")
            runner.score("relog resets cooldown", PROBE, "tl_cd", 0)
            runner.score("relog resets trigger", PROBE, "tl_select", 0)
            runner.score("relog resets stop", PROBE, "tl_stop", 0)

            # ---------------------------------------------------------------
            # 5. All ordered same-shaft stop pairs
            # ---------------------------------------------------------------
            for shaft_name in ("trunk", "saucer"):
                shaft_stops = STOPS_BY_SHAFT[shaft_name]
                for origin in shaft_stops:
                    for dest in shaft_stops:
                        if origin.id == dest.id:
                            continue
                        yaw = float(((dest.id * 23 + origin.id * 17) % 359) - 179)
                        pitch = float(((dest.id * 7 + origin.id * 3) % 61) - 30)
                        runner.set_probe(*origin.spawn, yaw, pitch)
                        runner.travel(dest.id)
                        runner.expect_probe_at(
                            f"same-shaft {origin.id}->{dest.id}",
                            dest,
                            (yaw, pitch),
                        )

            # ---------------------------------------------------------------
            # 6. Deck-50 cross-shaft corridor route geometry
            # ---------------------------------------------------------------
            conn.command(f"function turbolift:open/{TRUNK_TRANSFER.id}")
            conn.command(f"function turbolift:open/{SAUCER_TRANSFER.id}")
            runner.assert_doors_open(TRUNK_TRANSFER)
            runner.assert_doors_open(SAUCER_TRANSFER)
            for x in range(19, 80):
                runner.non_air(
                    f"deck50 transfer corridor floor ({x},0)",
                    x,
                    50,
                    0,
                )
                for y in (51, 52, 53):
                    runner.air(
                        f"deck50 transfer corridor clear ({x},{y},0)",
                        x,
                        y,
                        0,
                    )
            runner.close_stop(TRUNK_TRANSFER.id)
            runner.close_stop(SAUCER_TRANSFER.id)

            # ---------------------------------------------------------------
            # 7. All cross-shaft stop pairs via deck 50, both directions
            # ---------------------------------------------------------------
            for origin in TRUNK_STOPS:
                for dest in SAUCER_STOPS:
                    yaw = float(((origin.id * 31 + dest.id * 19) % 357) - 178)
                    pitch = float(((origin.id * 5 + dest.id * 11) % 55) - 27)
                    rotation = (yaw, pitch)
                    runner.set_probe(*origin.spawn, yaw, pitch)
                    runner.travel(TRUNK_TRANSFER.id)
                    runner.expect_probe_at(
                        f"cross trunk {origin.id}->saucer {dest.id} to deck50",
                        TRUNK_TRANSFER,
                    )
                    conn.command(
                        f"function turbolift:call_button/{SAUCER_TRANSFER.id}"
                    )
                    dx, dy, dz = SAUCER_TRANSFER.door_check_cell
                    runner.block(
                        f"cross trunk {origin.id}->saucer {dest.id} saucer call door",
                        dx,
                        dy,
                        dz,
                        dict(SAUCER_TRANSFER.door_states(open=True))[(dx, dy, dz)],
                    )
                    # Walk through the cleared corridor and enter the car
                    # without changing facing; then cooldown has elapsed.
                    conn.command(
                        f"tp {PROBE} {SAUCER_TRANSFER.spawn[0]} "
                        f"{SAUCER_TRANSFER.spawn[1]} {SAUCER_TRANSFER.spawn[2]}"
                    )
                    conn.command(f"scoreboard players set {PROBE} tl_cd 0")
                    runner.travel(dest.id)
                    runner.expect_probe_at(
                        f"cross trunk {origin.id}->saucer {dest.id} arrival",
                        dest,
                        rotation,
                    )

            for origin in SAUCER_STOPS:
                for dest in TRUNK_STOPS:
                    yaw = float(((origin.id * 29 + dest.id * 37) % 353) - 176)
                    pitch = float(((origin.id * 13 + dest.id * 17) % 51) - 25)
                    rotation = (yaw, pitch)
                    runner.set_probe(*origin.spawn, yaw, pitch)
                    runner.travel(SAUCER_TRANSFER.id)
                    runner.expect_probe_at(
                        f"cross saucer {origin.id}->trunk {dest.id} to deck50",
                        SAUCER_TRANSFER,
                    )
                    conn.command(
                        f"function turbolift:call_button/{TRUNK_TRANSFER.id}"
                    )
                    dx, dy, dz = TRUNK_TRANSFER.door_check_cell
                    runner.block(
                        f"cross saucer {origin.id}->trunk {dest.id} trunk call door",
                        dx,
                        dy,
                        dz,
                        dict(TRUNK_TRANSFER.door_states(open=True))[(dx, dy, dz)],
                    )
                    conn.command(
                        f"tp {PROBE} {TRUNK_TRANSFER.spawn[0]} "
                        f"{TRUNK_TRANSFER.spawn[1]} {TRUNK_TRANSFER.spawn[2]}"
                    )
                    conn.command(f"scoreboard players set {PROBE} tl_cd 0")
                    runner.travel(dest.id)
                    runner.expect_probe_at(
                        f"cross saucer {origin.id}->trunk {dest.id} arrival",
                        dest,
                        rotation,
                    )

            # ---------------------------------------------------------------
            # 8. Physical call/selector button rising edge, latch, auto-close
            # ---------------------------------------------------------------
            call_stop = stop2
            runner.close_stop(call_stop.id)
            cx, cy, cz = call_stop.call
            conn.command(f"setblock {cx} {cy} {cz} {BUTTON_SOUTH_ON}")
            runner.check(
                "physical call button opens door",
                wait_until(
                    lambda: runner.block_is(
                        call_stop.door_x,
                        call_stop.floor + 1,
                        call_stop.z0,
                        dict(call_stop.door_states(open=True))[
                            (
                                call_stop.door_x,
                                call_stop.floor + 1,
                                call_stop.z0,
                            )
                        ],
                    ),
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.score(
                f"call latch stops at {call_stop.id}",
                f"$call_{call_stop.id}",
                "tl_latch",
                1,
            )
            runner.score_at_least(
                f"call door timer active stops at {call_stop.id}",
                f"$door_{call_stop.id}",
                "tl_timer",
                1,
            )
            conn.command(f"setblock {cx} {cy} {cz} {BUTTON_SOUTH_OFF}")
            runner.check(
                "call button releases latch",
                wait_until(
                    lambda: runner.get_score(
                        f"$call_{call_stop.id}", "tl_latch"
                    )
                    == 0,
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.check(
                "physical call door auto-closes",
                wait_until(
                    lambda: all(
                        runner.block_is(x, y, z, state)
                        for (x, y, z), state in call_stop.door_states()
                    ),
                    timeout=8.0,
                    interval=0.25,
                ),
            )
            runner.assert_doors_closed(call_stop)

            sel_stop = stop1
            runner.close_stop(sel_stop.id)
            sx, sy, sz = sel_stop.selector
            conn.command(f"setblock {sx} {sy} {sz} {BUTTON_NORTH_ON}")
            runner.check(
                "physical selector button opens door",
                wait_until(
                    lambda: runner.block_is(
                        sel_stop.door_x,
                        sel_stop.floor + 1,
                        sel_stop.z0,
                        dict(sel_stop.door_states(open=True))[
                            (
                                sel_stop.door_x,
                                sel_stop.floor + 1,
                                sel_stop.z0,
                            )
                        ],
                    ),
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.score(
                f"selector latch stops at {sel_stop.id}",
                f"$sel_{sel_stop.id}",
                "tl_latch",
                1,
            )
            conn.command(f"setblock {sx} {sy} {sz} {BUTTON_NORTH_OFF}")
            runner.check(
                "selector button releases latch",
                wait_until(
                    lambda: runner.get_score(
                        f"$sel_{sel_stop.id}", "tl_latch"
                    )
                    == 0,
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.close_stop(sel_stop.id)
            runner.assert_doors_closed(sel_stop)

            bridge_stop = STOPS_BY_ID[19]
            runner.close_stop(bridge_stop.id)
            bx, by, bz = bridge_stop.call
            conn.command(f"setblock {bx} {by} {bz} {BUTTON_SOUTH_ON}")
            runner.check(
                "bridge fallback call button opens door",
                wait_until(
                    lambda: runner.block_is(
                        bridge_stop.door_x,
                        bridge_stop.floor + 1,
                        bridge_stop.z0,
                        dict(bridge_stop.door_states(open=True))[
                            (
                                bridge_stop.door_x,
                                bridge_stop.floor + 1,
                                bridge_stop.z0,
                            )
                        ],
                    ),
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.score(
                f"bridge fallback latch stops at {bridge_stop.id}",
                f"$call_{bridge_stop.id}",
                "tl_latch",
                1,
            )
            conn.command(f"setblock {bx} {by} {bz} {BUTTON_SOUTH_OFF}")
            runner.check(
                "bridge fallback call releases latch",
                wait_until(
                    lambda: runner.get_score(
                        f"$call_{bridge_stop.id}", "tl_latch"
                    )
                    == 0,
                    timeout=2.0,
                    interval=0.1,
                ),
            )
            runner.close_stop(bridge_stop.id)
            runner.assert_doors_closed(bridge_stop)

            # ---------------------------------------------------------------
            # 9. Cleanup: doors closed, buttons off, no probe/item, indicators
            # ---------------------------------------------------------------
            for stop in STOPS:
                runner.close_stop(stop.id)
                runner.block(
                    f"cleanup stop {stop.id} call button off",
                    *stop.call,
                    BUTTON_SOUTH_OFF,
                )
                runner.block(
                    f"cleanup stop {stop.id} selector button off",
                    *stop.selector,
                    BUTTON_NORTH_OFF,
                )
            runner.assert_doors_closed(TRUNK_TRANSFER)
            conn.command(f"kill {PROBE_ALL}")
            runner.check(
                "probe removed",
                runner.entity_count(PROBE_ALL) == 0,
            )
            runner.check(
                "no dropped door items",
                runner.entity_count("@e[type=minecraft:item]") == 0,
            )
            runner.check(
                "all 19 indicators intact after tests",
                runner.entity_count(
                    "@e[type=minecraft:text_display,tag=tl_indicator]"
                )
                == len(STOPS),
            )

            passed = runner.passed
            failures.extend(runner.failures)

            conn.command("forceload remove -160 -80 160 80")
            conn.command("stop")
        finally:
            conn.disconnect()
        deadline = time.time() + 60.0
        while proc.poll() is None and time.time() < deadline:
            time.sleep(0.5)
        if proc.poll() is None:
            proc.terminate()
            failures.append("server did not stop within 60 s")
    except Exception as exc:
        failures.append(f"verification error: {exc}")
        if proc.poll() is None:
            proc.terminate()
    finally:
        try:
            proc.wait(timeout=30.0)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()

    log_text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
    bad_lines = bad_m5_log_lines(log_text)
    if bad_lines:
        failures.append(
            "server log reported block/datapack/command problems: "
            + " | ".join(bad_lines[:5])
        )

    print(f"RCON checks: {passed} passed, {len(failures)} failure(s)")
    if failures:
        for failure in failures[:60]:
            print(f"FAIL: {failure}")
        if len(failures) > 60:
            print(f"... and {len(failures) - 60} more failures")
        print(f"server log tail ({LOG_PATH}):")
        tail = log_text.splitlines()[-25:]
        print("\n".join(tail))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
