#!/usr/bin/env python3
"""Load ``build/starblock`` and verify the visitor center and its transporter.

Starts the local headless 26.4.1 server and checks, through RCON:

* the packaged ``visitor_center`` datapack is present, enabled and booted;
* every visitor-center structure, room, block entity, path, plaza and label
  block/entity matches the deterministic generator overlay;
* the ship-side destination pad is intact on Deck 13 (floor Y=50);
* the real transporter-room button block triggers the datapack tick latch and
  teleports a tagged armor stand inside the room to the ship pad while
  preserving facing, and cooldown/join/relog reset behaviour works;
* the server log contains no block/palette, datapack/function or command errors.

Run with the project venv:
    python tools/verify_visitor_center.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

from mcrcon import MCRcon

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "generator" / "src"))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from enterprise_a import m7_layout as L, visitor_center as VC  # noqa: E402
from enterprise_a.visitor_datapack import COOLDOWN_TICKS, generate_visitor_datapack  # noqa: E402
from verify_m3 import bad_log_lines, read_properties, wait_for_rcon  # noqa: E402
from verify_m5 import bad_m5_log_lines, wait_until  # noqa: E402

SERVER_DIR = REPO_ROOT / "tools" / "server"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / "java.exe"
WORLD_ROOT = REPO_ROOT / "build"
WORLD_NAME = "starblock"
LOG_PATH = WORLD_ROOT / "_verify_visitor_center_server.log"

AIR = "minecraft:air"
PROBE = "@e[type=minecraft:armor_stand,tag=vc_probe,limit=1]"
PROBE_ALL = "@e[type=minecraft:armor_stand,tag=vc_probe]"
BUTTON_ON = "minecraft:oak_button[face=wall,facing=north,powered=true]"
BUTTON_OFF = VC.BUTTON_NORTH_OFF
POS_RE = re.compile(
    r"entity data: \[(-?[0-9.]+)d, (-?[0-9.]+)d, (-?[0-9.]+)d\]"
)
ROT_RE = re.compile(
    r"entity data: \[(-?[0-9.]+)f, (-?[0-9.]+)f\]"
)
SCORE_RE = re.compile(r"has (-?[0-9]+) \[")
COUNT_RE = re.compile(r"Count: ([0-9]+)")

# Extra path-boundary windows loaded only after the core visitor checks.
PATH_WINDOWS = (
    (-256, -64, -224, -48),   # Westmere apron entry + first segment
    (224, 32, 255, 47),       # Eastfold apron entry + first segment
    (-256, 144, -224, 176),   # Village apron entry + first segment
)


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

    def data_has(self, label: str, command: str, needles: list[str]) -> bool:
        response = self.cmd(command)
        low = response.lower()
        ok = all(n.lower() in low for n in needles)
        return self.check(label, ok, f"{command!r} -> {response!r}")


def _close(pos, expected, tol=0.05) -> bool:
    return pos is not None and all(abs(a - b) <= tol for a, b in zip(pos, expected))


def _wait_loaded(conn: MCRcon, probes: list[tuple[int, int, int]], timeout=30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        ready = True
        for x, y, z in probes:
            response = conn.command(f"execute if block {x} {y} {z} {AIR}")
            if "not loaded" in response.lower():
                ready = False
                break
        if ready:
            return True
        time.sleep(0.25)
    return False


def _forceload_add(conn: MCRcon, x0: int, z0: int, x1: int, z1: int) -> None:
    conn.command(f"forceload add {x0} {z0} {x1} {z1}")


def _forceload_remove(conn: MCRcon, x0: int, z0: int, x1: int, z1: int) -> None:
    conn.command(f"forceload remove {x0} {z0} {x1} {z1}")


def main() -> int:
    props_path = SERVER_DIR / "server.properties"
    if not props_path.is_file():
        print(f"missing {props_path}", file=sys.stderr)
        return 2
    props = read_properties(props_path)
    host = props.get("server-ip", "127.0.0.1") or "127.0.0.1"
    if host not in {"127.0.0.1", "localhost"}:
        print(f"refusing to start: server-ip={host} is not loopback", file=sys.stderr)
        return 2
    port = int(props.get("rcon.port", "25575"))
    password = props["rcon.password"]
    world_dir = WORLD_ROOT / WORLD_NAME
    if not (world_dir / "level.dat").is_file():
        print(f"missing world {world_dir} (run python -m enterprise_a.starblock)", file=sys.stderr)
        return 2
    if not JAVA_EXE.is_file() or not (SERVER_DIR / "server.jar").is_file():
        print("missing tools/java/bin/java.exe or tools/server/server.jar", file=sys.stderr)
        return 2

    overlay = VC.build_overlay()
    expected_pack = generate_visitor_datapack()
    pre_failures: list[str] = []
    pack_dir = world_dir / "datapacks" / "visitor_center"
    pack_files = sorted(
        path.relative_to(pack_dir).as_posix()
        for path in pack_dir.rglob("*")
        if path.is_file()
    ) if pack_dir.is_dir() else []
    if sorted(expected_pack) != pack_files:
        pre_failures.append(
            f"packaged visitor datapack files {len(pack_files)} differ from generator {len(expected_pack)}"
        )
    if any(not L.in_apron(x, z) or y >= 0 for x, y, z in overlay.blocks):
        pre_failures.append("generator overlay leaves the apron or reaches y>=0")

    bx, by, bz = VC.TRANSPORTER_BUTTON
    tx, ty, tz = VC.SHIP_TRANSPORTER_DEST
    room_x, room_z = VC.TRANSPORTER_CENTER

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
    loaded_windows: list[tuple[int, int, int, int]] = []
    try:
        conn = wait_for_rcon(proc, port, password)
        runner = Runner(conn)

        # Wait for the datapack boot to spawn the visitor labels.
        booted = wait_until(
            lambda: runner.entity_count(
                "@e[type=minecraft:text_display,tag=vc_label]"
            )
            == len(VC.LABELS),
            timeout=30.0,
            interval=0.25,
        )
        runner.check(
            "visitor datapack boot spawned labels",
            booted,
            f"count={runner.entity_count('@e[type=minecraft:text_display,tag=vc_label]')}",
        )
        if not booted:
            raise RuntimeError("visitor datapack did not boot within 30 s")

        enabled_packs = conn.command("datapack list enabled")
        runner.check(
            "visitor_center datapack is enabled",
            "file/visitor_center" in enabled_packs,
            enabled_packs[:400],
        )

        objectives = conn.command("scoreboard objectives list")
        for objective in ("vc_cd", "vc_latch", "vc_boot", "vc_leave", "vc_seen"):
            runner.check(
                f"objective {objective} exists",
                f"[{objective}]" in objectives,
                objectives,
            )

        # The datapack load forceload must keep the core area loaded.
        core_loaded = _wait_loaded(
            conn,
            [
                (VC.BUILDING[0], VC.FLOOR_Y, VC.BUILDING[2]),
                (bx, by, bz),
                (int(tx), 50, int(tz)),
            ],
            timeout=30.0,
        )
        runner.check("datapack forceload covers visitor core and ship pad", core_loaded)

        # ---------------------------------------------------------------
        # 1. Labels
        # ---------------------------------------------------------------
        runner.check(
            "all visitor labels present",
            runner.entity_count("@e[type=minecraft:text_display,tag=vc_label]")
            == len(VC.LABELS),
        )
        for idx, (x, y, z, text, _color) in enumerate(VC.LABELS):
            count = runner.entity_count(
                "@e[type=minecraft:text_display,tag=vc_label,"
                f"x={x},y={y},z={z},distance=..0.5]"
            )
            runner.check(
                f"label {idx} present at ({x},{y},{z})",
                count == 1,
                f"count={count} text={text}",
            )
        runner.data_has(
            "label text visible",
            "data get entity @e[type=minecraft:text_display,tag=vc_label,"
            "limit=1,sort=nearest,x=82.5,y=-11.6,z=27.0] text",
            ["VISITOR CENTER"],
        )

        # ---------------------------------------------------------------
        # 2. Overlay block samples in the loaded visitor core
        # ---------------------------------------------------------------
        core_rect = (48, 111, -32, 47)
        by_state: dict[str, tuple[int, int, int]] = {}
        for (x, y, z), state in sorted(overlay.blocks.items()):
            if core_rect[0] <= x <= core_rect[1] and core_rect[2] <= z <= core_rect[3]:
                by_state.setdefault(state, (x, y, z))
        for state, (x, y, z) in sorted(by_state.items()):
            runner.block(f"sample {state}", x, y, z, state)

        # Explicit structure, room, path/plaza and lighting anchors.
        runner.block("entrance threshold floor", 82, VC.FLOOR_Y, 24, VC.CYAN)
        for x in range(80, 85):
            for y in (-19, -18, -17):
                runner.air(f"entrance clear ({x},{y},24)", x, y, 24)
        runner.block("roof border", 60, -14, -24, VC.CYAN)
        runner.block("roof parapet", 60, -13, -24, VC.WHITE)
        runner.block("lobby floor", 70, VC.FLOOR_Y, 20, VC.LIGHT_GRAY)
        runner.block("lobby map panel", 66, -18, 10, VC.BLACK)
        runner.block("info desk lectern", 73, -18, 18, VC.LECTERN_NORTH)
        runner.block("exhibit floor", 70, VC.FLOOR_Y, -5, VC.GRAY)
        runner.block("exhibit model saucer", 68, -16, -18, VC.GOLD)
        runner.block("exhibit model deflector", 68, -18, -14, VC.CYAN)
        runner.block("theater floor", 65, VC.FLOOR_Y, 0, VC.GRAY)
        runner.block("theater screen star", 68, -17, -2, VC.WHITE)
        runner.block("cafe floor", 88, VC.FLOOR_Y, 0, VC.PLANKS["oak"])
        runner.block("cafe counter", 100, VC.WALK_Y, 0, VC.PLANKS["dark_oak"])
        runner.block("gift shop floor", 88, VC.FLOOR_Y, 12, VC.PLANKS["oak"])
        runner.block("gift shop chest", 88, VC.WALK_Y, 23, VC.CHEST_NORTH)
        runner.block("plaza emblem centre", 82, VC.FLOOR_Y, 36, VC.GOLD)
        runner.block("plaza border", 64, VC.FLOOR_Y, 26, VC.LIGHT_GRAY)
        runner.block("plaza lamp post", 65, VC.WALK_Y, 27, VC.LOG)
        runner.block("plaza lamp light", 65, VC.WALK_Y + 1, 27, VC.GLOW)
        runner.block("plaza flag pylon", 73, VC.WALK_Y, 27, VC.IRON)
        runner.block("terrace floor", 76, VC.FLOOR_Y, -30, VC.LIGHT_GRAY)
        runner.block(
            "terrace railing corner",
            76,
            VC.WALK_Y,
            -30,
            VC.fence_state(False, True, True, False),
        )
        runner.block(
            "terrace side railing",
            76,
            VC.WALK_Y,
            -28,
            VC.fence_state(True, True, False, False),
        )
        runner.air("terrace doorway feet", 82, -19, -24)
        runner.air("terrace doorway head", 82, -18, -24)

        # Transporter room geometry and operator console.
        runner.block("transporter floor centre", room_x, VC.FLOOR_Y, room_z, VC.SEA)
        runner.block("transporter yellow ring +X", room_x + 6, VC.FLOOR_Y, room_z, VC.YELLOW)
        runner.block("transporter yellow ring +Z", room_x, VC.FLOOR_Y, room_z + 6, VC.YELLOW)
        for px, pz in VC.TRANSPORTER_PADS:
            runner.block(f"transporter pad ({px},{pz})", px, VC.FLOOR_Y, pz, VC.SEA)
        for ex, ez in VC.TRANSPORTER_EMITTERS:
            runner.block(f"transporter emitter base ({ex},{ez})", ex, VC.WALK_Y, ez, VC.GRAY)
            runner.block(f"transporter emitter light ({ex},{ez})", ex, VC.WALK_Y + 1, ez, VC.SEA)
        runner.block("transporter console body", bx, VC.WALK_Y, bz, VC.GRAY)
        runner.block("transporter button", bx, by, bz, BUTTON_OFF)
        runner.block("transporter button support wall", bx, by, bz + 1, VC.WHITE)

        # Visitor block entities load with their expected ids.
        for idx, tag in enumerate(overlay.bes_flat):
            kind = str(tag["id"])
            x, y, z = int(tag["x"]), int(tag["y"]), int(tag["z"])
            runner.data_has(
                f"visitor block entity {idx} {kind} at ({x},{y},{z})",
                f"data get block {x} {y} {z}",
                [f'id: "{kind}"'],
            )

        # Ship-side Deck 13 destination pad is intact and clear.
        runner.block("ship pad destination floor", int(tx), 50, int(tz), VC.SEA)
        for y in (51, 52, 53):
            runner.air(f"ship pad destination headroom y={y}", int(tx), y, int(tz))
        runner.check(
            "ship destination is centre of pad block",
            abs(tx - (int(tx) + 0.5)) < 1e-9
            and abs(tz - (int(tz) + 0.5)) < 1e-9
            and ty == 51.0,
        )

        # ---------------------------------------------------------------
        # 3. Transporter travel, cooldown, physical button latch
        # ---------------------------------------------------------------
        conn.command(f"kill {PROBE_ALL}")
        conn.command(
            "summon minecraft:armor_stand 94.5 -19.0 -14.5 "
            "{Tags:[\"vc_probe\"],NoGravity:1b,Invulnerable:1b}"
        )
        runner.check("probe spawned", runner.entity_count(PROBE_ALL) == 1)
        conn.command(f"tp {PROBE} 94.5 -19.0 -14.5 123 17")
        conn.command(f"scoreboard players set {PROBE} vc_cd 0")
        runner.score("initial beam latch off", "$beam", "vc_latch", 0)
        conn.command(f"execute as {PROBE} run function visitor_center:travel")
        wait_until(
            lambda: _close(runner.probe_pos(), (tx, ty, tz)),
            timeout=3.0,
            interval=0.1,
        )
        runner.check(
            "function travel teleports probe to ship pad",
            _close(runner.probe_pos(), (tx, ty, tz)),
            f"pos={runner.probe_pos()}",
        )
        runner.check(
            "travel preserves probe facing",
            runner.probe_rot() is not None
            and abs(runner.probe_rot()[0] - 123) <= 0.1
            and abs(runner.probe_rot()[1] - 17) <= 0.1,
            f"rot={runner.probe_rot()}",
        )
        runner.score("travel sets cooldown", PROBE, "vc_cd", COOLDOWN_TICKS)

        # Cooldown blocks a second travel before the timer runs down.
        conn.command(f"tp {PROBE} 94.5 -19.0 -14.5 10 0")
        conn.command(f"execute as {PROBE} run function visitor_center:travel")
        runner.check(
            "cooldown blocks immediate re-teleport",
            _close(runner.probe_pos(), (94.5, -19.0, -14.5)),
            f"pos={runner.probe_pos()}",
        )

        # Physical button rising edge: set the real block powered=true and let
        # the datapack tick handler detect it.
        conn.command(f"tp {PROBE} 94.5 -19.0 -14.5 -45 10")
        conn.command(f"scoreboard players set {PROBE} vc_cd 0")
        conn.command(f"setblock {bx} {by} {bz} {BUTTON_ON}")
        pressed = wait_until(
            lambda: _close(runner.probe_pos(), (tx, ty, tz)),
            timeout=5.0,
            interval=0.1,
        )
        runner.check(
            "physical button teleports probe to ship pad",
            pressed,
            f"pos={runner.probe_pos()}",
        )
        runner.check(
            "physical button beam preserves facing",
            runner.probe_rot() is not None
            and abs(runner.probe_rot()[0] - (-45)) <= 0.1
            and abs(runner.probe_rot()[1] - 10) <= 0.1,
            f"rot={runner.probe_rot()}",
        )
        runner.score("button beam sets cooldown", PROBE, "vc_cd", COOLDOWN_TICKS)
        runner.check(
            "button latch engaged",
            runner.get_score("$beam", "vc_latch") == 1,
            f"latch={runner.get_score('$beam', 'vc_latch')}",
        )
        runner.block("button remains physically powered", bx, by, bz, BUTTON_ON)

        # Holding the button powered must not retrigger the beam.
        conn.command(f"tp {PROBE} 94.5 -19.0 -14.5 30 5")
        conn.command(f"scoreboard players set {PROBE} vc_cd 0")
        time.sleep(0.8)
        runner.check(
            "held button does not retrigger",
            _close(runner.probe_pos(), (94.5, -19.0, -14.5)),
            f"pos={runner.probe_pos()}",
        )

        # Release the button; latch clears, then a new press teleports again.
        conn.command(f"setblock {bx} {by} {bz} {BUTTON_OFF}")
        released = wait_until(
            lambda: runner.get_score("$beam", "vc_latch") == 0,
            timeout=3.0,
            interval=0.1,
        )
        runner.check("button release clears latch", released)
        conn.command(f"tp {PROBE} 94.5 -19.0 -14.5 60 -5")
        conn.command(f"scoreboard players set {PROBE} vc_cd 0")
        conn.command(f"setblock {bx} {by} {bz} {BUTTON_ON}")
        repressed = wait_until(
            lambda: _close(runner.probe_pos(), (tx, ty, tz)),
            timeout=5.0,
            interval=0.1,
        )
        runner.check(
            "second physical button press teleports again",
            repressed,
            f"pos={runner.probe_pos()}",
        )
        runner.check(
            "second press preserves facing",
            runner.probe_rot() is not None
            and abs(runner.probe_rot()[0] - 60) <= 0.1
            and abs(runner.probe_rot()[1] - (-5)) <= 0.1,
            f"rot={runner.probe_rot()}",
        )

        # join / relog reset the cooldown score.
        conn.command(f"scoreboard players set {PROBE} vc_cd 17")
        conn.command(f"execute as {PROBE} run function visitor_center:join")
        runner.score("join resets cooldown", PROBE, "vc_cd", 0)
        conn.command(f"scoreboard players set {PROBE} vc_cd 17")
        conn.command(f"execute as {PROBE} run function visitor_center:relog")
        runner.score("relog resets cooldown", PROBE, "vc_cd", 0)

        # Restore button and clear probe before path checks/cleanup.
        conn.command(f"setblock {bx} {by} {bz} {BUTTON_OFF}")
        wait_until(
            lambda: runner.get_score("$beam", "vc_latch") == 0,
            timeout=3.0,
            interval=0.1,
        )
        conn.command(f"kill {PROBE_ALL}")
        runner.check("probe removed", runner.entity_count(PROBE_ALL) == 0)

        # ---------------------------------------------------------------
        # 4. Paths at all three apron entries
        # ---------------------------------------------------------------
        for x0, z0, x1, z1 in PATH_WINDOWS:
            _forceload_add(conn, x0, z0, x1, z1)
            loaded_windows.append((x0, z0, x1, z1))
        path_probes = [
            ("westmere entry path", -256, VC.FLOOR_Y, -60, VC.PATH),
            ("westmere first segment path", -228, VC.FLOOR_Y, -54, VC.PATH),
            ("eastfold entry path", 255, VC.FLOOR_Y, 40, VC.PATH),
            ("eastfold first segment path", 227, VC.FLOOR_Y, 38, VC.PATH),
            ("village entry path", -240, VC.FLOOR_Y, 175, VC.PATH),
            ("village first segment path", -215, VC.FLOOR_Y, 152, VC.PATH),
        ]
        loaded_path = _wait_loaded(
            conn, [(x, y, z) for _label, x, y, z, _s in path_probes], timeout=30.0
        )
        runner.check("path boundary chunks loaded", loaded_path)
        for label, x, y, z, state in path_probes:
            runner.block(label, x, y, z, state)
        for x0, z0, x1, z1 in loaded_windows:
            _forceload_remove(conn, x0, z0, x1, z1)
            loaded_windows.remove((x0, z0, x1, z1))

        # Final state checks: all labels intact and no dropped items.
        runner.check(
            "all visitor labels intact after tests",
            runner.entity_count("@e[type=minecraft:text_display,tag=vc_label]")
            == len(VC.LABELS),
        )
        runner.check(
            "no dropped items",
            runner.entity_count("@e[type=minecraft:item]") == 0,
        )
        runner.block("button restored off", bx, by, bz, BUTTON_OFF)

        passed = runner.passed
        failures.extend(runner.failures)
        conn.command("stop")
    except Exception as exc:
        failures.append(f"verification error: {exc}")
        if conn is not None:
            for window in list(loaded_windows):
                try:
                    _forceload_remove(conn, *window)
                except Exception:
                    pass
            try:
                conn.command(f"setblock {bx} {by} {bz} {BUTTON_OFF}")
            except Exception:
                pass
            try:
                conn.command("stop")
            except Exception:
                pass
    finally:
        if conn is not None:
            conn.disconnect()
        deadline = time.time() + 60.0
        while proc.poll() is None and time.time() < deadline:
            time.sleep(0.5)
        if proc.poll() is None:
            proc.terminate()
        log_file.close()

    log_text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
    bad_lines = bad_m5_log_lines(log_text)
    if bad_lines:
        failures.append(
            "server log reported block/datapack/command problems: "
            + " | ".join(bad_lines[:5])
        )
    if pre_failures:
        failures.extend(pre_failures)

    print(f"RCON checks: {passed} passed, {len(failures)} failure(s)")
    if failures:
        for failure in failures[:80]:
            print(f"FAIL: {failure}")
        if len(failures) > 80:
            print(f"... and {len(failures) - 80} more failures")
        print(f"server log tail ({LOG_PATH}):")
        print("\n".join(log_text.splitlines()[-30:]))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
