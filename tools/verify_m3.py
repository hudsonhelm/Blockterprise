#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and assert M3 state.

Starts the vanilla 26.4.1 server against ``build/starblock`` (universe
``build/``), waits for RCON on 127.0.0.1, checks:

* the M2 exterior shell is still intact (skin, windows, deflector, grilles,
  bussards, impulse vents, former livery areas blended as plating, nav lights,
  domes, shuttlebay, envelope);
* all 16 four-block deck levels have a quartz floor slab, three clear air
  blocks and a solid ceiling;
* every corridor segment has solid floor, 2-block walking headroom (and a
  third clear block) on both centre rows, and ceiling lights on every deck;
* both turbolift shafts have a continuous 2x2 air column through every slab,
  sealed walls, a top cap, and at every stop a 2x2 doorway, lit lintel,
  yellow jamb frame and yellow threshold marker (except the floor-2 trunk
  threshold, which is protected exterior keel skin and stays white concrete).

Then stops the server cleanly and scans the server log for block/palette
parse errors.  The RCON password is read from the git-ignored
``tools/server/server.properties`` and never printed.

Run with the project venv:
    python tools/verify_m3.py
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from mcrcon import MCRcon

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = REPO_ROOT / "tools" / "server"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / "java.exe"
WORLD_ROOT = REPO_ROOT / "build"
WORLD_NAME = "starblock"
LOG_PATH = WORLD_ROOT / "_verify_m3_server.log"

W = "minecraft:white_concrete"
Q = "minecraft:smooth_quartz"
G = "minecraft:light_gray_concrete"
P = "minecraft:gray_concrete"
K = "minecraft:black_concrete"
S = "minecraft:sea_lantern"
L = "minecraft:pearlescent_froglight"
B = "minecraft:blue_stained_glass"
LB = "minecraft:light_blue_stained_glass"
R = "minecraft:red_stained_glass"
O = "minecraft:orange_stained_glass"
GR = "minecraft:lime_stained_glass"
Y = "minecraft:yellow_concrete"
AIR = "minecraft:air"

# (label, x, y, z, block, negate) -- negate=True means ``execute unless block``
Check = tuple[str, int, int, int, str, bool]

# --- M2 exterior shell regression checks (skin / glow blocks unchanged) -----
# The only M2 verifier probes that changed are three formerly-hidden interior
# probes (82,54,0), (82,56,40) and (36,17,8); they were never exposed skin.
M2_CHECKS: list[tuple[str, int, int, int, str]] = [
    ("outside bow", 153, 53, 0, AIR),
    ("outside stern", -153, 61, 49, AIR),
    ("outside beam", 82, 53, 71, AIR),
    ("outside top", 82, 71, 0, AIR),
    ("below keel", 0, -1, 0, AIR),
    ("nacelle inboard gap", -80, 62, 43, AIR),
    ("hull flank gap", 0, 16, 17, AIR),
    ("hull keel strip", 0, 0, 0, P),
    ("hull flank plating", 0, 16, 16, Q),
    ("pylon plating", -45, 42, 30, P),
    ("nacelle flank plating", -80, 62, 56, Q),
    ("deflector bowl carved", 37, 18, 0, AIR),
    ("deflector bowl centre glow", 33, 18, 0, S),
    ("deflector bowl bottom", 32, 18, 0, G),
    ("deflector blue glass", 34, 18, 5, B),
    ("deflector housing ring", 37, 17, 8, P),
    ("grille starboard blue", -135, 60, 44, B),
    ("grille starboard light blue", -135, 61, 44, LB),
    ("grille starboard glow", -135, 60, 45, S),
    ("grille starboard frame rib", -136, 60, 44, P),
    ("grille starboard frame top", -135, 59, 44, G),
    ("grille port blue", -135, 60, -44, B),
    ("grille port light blue", -135, 61, -44, LB),
    ("grille port glow", -135, 60, -45, S),
    ("bussard starboard frame", -1, 65, 52, G),
    ("bussard starboard blue", -1, 66, 47, B),
    ("bussard starboard light blue", -1, 66, 48, LB),
    ("bussard starboard glow", -2, 66, 47, S),
    ("bussard port frame", -1, 65, -52, G),
    ("bussard port blue", -1, 66, -47, B),
    ("bussard port light blue", -1, 66, -48, LB),
    ("bussard port glow", -2, 66, -47, S),
    ("impulse starboard orange", 13, 53, 14, O),
    ("impulse starboard red", 13, 53, 13, R),
    ("impulse starboard glow", 14, 53, 13, S),
    ("impulse starboard upper", 13, 54, 14, O),
    ("impulse port orange", 13, 53, -14, O),
    ("impulse port glow", 14, 53, -14, S),
    ("hull window lit", -50, 22, -10, L),
    ("hull window dark", -60, 18, -10, K),
    ("saucer rim window lit", 94, 53, -69, L),
    ("saucer rim window dark", 64, 53, 68, K),
    ("saucer ring window lit", 28, 56, -26, L),
    ("bridge band dark", 73, 65, -4, K),
    ("bridge band lit bow", 91, 65, 0, L),
    ("bridge band lit side", 85, 65, -9, L),
    ("former livery saucer N top-left", 90, 42, 3, W),
    ("former livery saucer N bottom-left", 90, 42, -3, W),
    ("former livery saucer A crossbar", 148, 50, 0, G),
    ("former livery nacelle N starboard top", -110, 63, 56, W),
    ("former livery nacelle N starboard bottom", -110, 58, 55, W),
    ("former livery nacelle N port top", -52, 63, -56, Q),
    ("former livery nacelle N port bottom", -52, 58, -55, Q),
    ("nav port red", 82, 54, -70, R),
    ("nav port red glow", 82, 54, -69, S),
    ("nav starboard green", 82, 54, 70, GR),
    ("nav starboard green glow", 82, 54, 69, S),
    ("nav bow white", 152, 54, 0, S),
    ("nav tail starboard", -152, 61, 49, S),
    ("nav tail port", -152, 61, -49, S),
    ("bridge dome top", 82, 70, 0, G),
    ("bridge dome ring", 82, 69, 0, G),
    ("lower dome housing", 82, 41, 0, G),
    ("lower dome ring", 82, 40, 0, P),
    ("lower dome eye glow", 82, 39, 0, S),
    ("lower dome blue glass", 83, 39, 0, LB),
    ("lower dome backing glow", 82, 40, 1, S),
    ("shuttlebay hatch", -74, 17, 0, K),
    ("shuttlebay inner panel", -73, 17, 2, K),
]

# --- M3 deck samples: (floor_y, x, z) away from corridor/shaft walls --------
DECK_SAMPLES: list[tuple[int, int, int]] = [
    (2, -8, 0),
    (6, -33, -2),
    (10, -41, -2),
    (14, -54, -2),
    (18, -71, -5),
    (22, -68, -3),
    (26, -35, 0),
    (30, -10, -2),
    (34, -4, -3),
    (38, 0, -2),
    (42, 4, 0),
    (46, 9, 0),
    (50, 13, -4),
    (54, 42, -3),
    (58, 59, -3),
    (62, 74, -3),
]

# --- Corridor X segments (z = -1, 0, 2 wide) per deck level ----------------
CORRIDOR_SEGMENTS: dict[int, list[tuple[int, int]]] = {
    2: [(19, 21)],
    6: [(19, 33)],
    10: [(19, 32)],
    14: [(19, 31)],
    18: [(19, 31)],
    22: [(19, 33)],
    26: [(19, 30)],
    30: [(19, 27)],
    34: [(19, 31)],
    38: [(19, 36)],
    42: [(19, 43), (71, 79)],
    46: [(19, 49), (61, 79)],
    50: [(19, 79)],
    54: [(42, 79)],
    58: [(59, 79)],
    62: [(74, 79)],
}

# Known gray_concrete corridor floor tiles (deck 2 floor is protected skin).
CORRIDOR_FLOOR_SAMPLES: list[tuple[int, int, int]] = [
    (6, 20, -1),
    (10, 20, -1),
    (14, 20, -1),
    (18, 20, -1),
    (22, 20, -1),
    (26, 20, -1),
    (30, 20, -1),
    (34, 20, -1),
    (38, 20, -1),
    (42, 20, -1),
    (46, 20, -1),
    (50, 20, -1),
    (54, 42, -1),
    (58, 59, -1),
    (62, 74, -1),
]

# One verified pearlescent_froglight corridor ceiling light per deck.
CORRIDOR_LIGHT_SAMPLES: list[tuple[int, int, int, int]] = [
    (2, 21, 6, -1),
    (6, 21, 10, -1),
    (10, 21, 14, -1),
    (14, 21, 18, -1),
    (18, 21, 22, -1),
    (22, 21, 26, -1),
    (26, 21, 30, -1),
    (30, 21, 34, -1),
    (34, 21, 38, -1),
    (38, 21, 42, -1),
    (42, 21, 46, -1),
    (46, 21, 50, -1),
    (50, 21, 54, -1),
    (54, 48, 58, 0),
    (58, 65, 62, 0),
    (62, 76, 66, -1),
]

# --- Turbolift shaft geometry (2x2 interior, 1-block sealed wall ring) ------
# name, x0, z0, door_wall_x, threshold_x, first_floor, last_floor
SHAFTS_SPEC: list[tuple[str, int, int, int, int, int, int]] = [
    ("trunk", 16, -1, 18, 19, 2, 50),
    ("saucer", 81, -1, 80, 79, 42, 62),
]

# Log patterns that would indicate a block-state / palette problem.
BAD_LOG_PATTERNS = (
    "unknown block",
    "failed to parse",
    "could not parse",
    "invalid block",
    "missing palette",
    "error loading",
    "exception",
)

# OSHI's Windows hardware probe can log this benign exception during startup.
# It is unrelated to block states, so ignore only a line carrying both markers;
# any other exception (or a block/palette error) still fails the scan.
IGNORED_LOG_EXCEPTION_MARKERS = (
    "oshi.ffm.platform.windows.win32exception",
    "0x00000057 (87)",
)


def is_bad_log_line(line: str) -> bool:
    low = line.lower()
    if not any(pattern in low for pattern in BAD_LOG_PATTERNS):
        return False
    if all(marker in low for marker in IGNORED_LOG_EXCEPTION_MARKERS):
        return False
    return True


def bad_log_lines(log_text: str) -> list[str]:
    return [line for line in log_text.splitlines() if is_bad_log_line(line)]


def build_checks() -> list[Check]:
    checks: list[Check] = []

    def add(label: str, x: int, y: int, z: int, block: str, negate: bool = False) -> None:
        checks.append((label, x, y, z, block, negate))

    for label, x, y, z, block in M2_CHECKS:
        add(f"M2 {label}", x, y, z, block)

    # Deck shells: quartz floor, 3 clear blocks, solid ceiling.
    for f, x, z in DECK_SAMPLES:
        add(f"deck {f} floor", x, f, z, Q)
        for dy in (1, 2, 3):
            add(f"deck {f} clear +{dy}", x, f + dy, z, AIR)
        add(f"deck {f} ceiling solid", x, f + 4, z, AIR, negate=True)

    # Corridor walkability / headroom and lights.
    for f, segments in CORRIDOR_SEGMENTS.items():
        for lo, hi in segments:
            xs = sorted({lo, (lo + hi) // 2, hi})
            for x in xs:
                for z in (-1, 0):
                    add(f"deck {f} corridor floor solid ({x},{z})", x, f, z, AIR, negate=True)
                    add(f"deck {f} corridor feet ({x},{z})", x, f + 1, z, AIR)
                    add(f"deck {f} corridor head ({x},{z})", x, f + 2, z, AIR)
                    add(f"deck {f} corridor top ({x},{z})", x, f + 3, z, AIR)
    for f, x, z in CORRIDOR_FLOOR_SAMPLES:
        add(f"deck {f} corridor floor marker", x, f, z, P)
    for f, x, y, z in CORRIDOR_LIGHT_SAMPLES:
        add(f"deck {f} corridor ceiling light", x, y, z, L)

    # Shafts: continuous open 2x2 column, sealed walls, caps, marked stops.
    for name, x0, z0, door_x, thr_x, first, last in SHAFTS_SPEC:
        inner = [(x, z) for x in (x0, x0 + 1) for z in (z0, z0 + 1)]
        stops = list(range(first, last + 1, 4))
        first_air = first + 1
        last_air = last + 3
        cap_y = last + 4
        # Continuous column above the first stop floor.
        for y in range(first_air, last_air + 1):
            for x, z in inner:
                add(f"{name} shaft air at {(x, y, z)}", x, y, z, AIR)
        # Bottom closure and top cap.
        for x, z in inner:
            add(f"{name} shaft bottom solid {(x, {first}, {z})}", x, first, z, AIR, negate=True)
            add(f"{name} shaft cap solid {(x, {cap_y}, {z})}", x, cap_y, z, AIR, negate=True)
        for f in stops:
            # 2x2 doorway through the door wall, 2 blocks high.
            for z in (z0, z0 + 1):
                for dy in (1, 2):
                    add(f"{name} stop {f} door ({door_x},{f + dy},{z})", door_x, f + dy, z, AIR)
                add(f"{name} stop {f} lintel ({door_x},{f + 3},{z})", door_x, f + 3, z, S)
            # Yellow jamb frame columns either side of the doorway.
            for z in (z0 - 1, z0 + 2):
                for dy in (1, 2):
                    add(f"{name} stop {f} jamb ({door_x},{f + dy},{z})", door_x, f + dy, z, Y)
            # Threshold stop marker on the deck floor (trunk floor 2 is
            # protected exterior keel skin and stays white concrete).
            for z in (z0, z0 + 1):
                expected = W if (name == "trunk" and f == 2) else Y
                add(f"{name} stop {f} threshold ({thr_x},{f},{z})", thr_x, f, z, expected)
            # Sealed wall sample opposite the doorway.
            wall_x = x0 - 1 if door_x > x0 else x0 + 2
            for z in (z0, z0 + 1):
                add(f"{name} stop {f} wall sealed ({wall_x},{f + 1},{z})", wall_x, f + 1, z, AIR, negate=True)

    return checks


CHECKS = build_checks()


def read_properties(path: Path) -> dict[str, str]:
    props: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        props[key.strip()] = value.strip()
    return props


def wait_for_rcon(proc: subprocess.Popen, port: int, password: str, timeout: float = 180.0):
    """Return a connected MCRcon once the server's RCON listener is ready."""
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early with code {proc.returncode}")
        conn = MCRcon("127.0.0.1", password, port=port, timeout=10)
        try:
            conn.connect()
            return conn
        except Exception as exc:  # connection refused while starting
            last_error = exc
            conn.disconnect()
            time.sleep(1.0)
    raise TimeoutError(f"RCON did not come up on 127.0.0.1:{port}: {last_error}")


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
    if not (WORLD_ROOT / WORLD_NAME / "level.dat").is_file():
        print(f"missing world {WORLD_ROOT / WORLD_NAME} (run python -m enterprise_a.starblock)", file=sys.stderr)
        return 2
    if not JAVA_EXE.is_file() or not (SERVER_DIR / "server.jar").is_file():
        print("missing tools/java/bin/java.exe or tools/server/server.jar", file=sys.stderr)
        return 2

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
    failures: list[str] = []
    passed = 0
    conn = None
    try:
        conn = wait_for_rcon(proc, port, password)
        try:
            # No players are online, so force-load the ship's chunks for the
            # read-only block checks and release them again afterwards.
            conn.command("forceload add -160 -80 160 80")
            waited = 0.0
            while waited < 60.0:
                probe = conn.command("execute if block 0 0 0 minecraft:gray_concrete")
                if "not loaded" not in probe:
                    break
                time.sleep(1.0)
                waited += 1.0
            for label, x, y, z, block, negate in CHECKS:
                if negate:
                    response = conn.command(f"execute unless block {x} {y} {z} {block}")
                else:
                    response = conn.command(f"execute if block {x} {y} {z} {block}")
                ok = "test passed" in response.strip().lower()
                if ok:
                    passed += 1
                else:
                    failures.append(
                        f"{label} ({x},{y},{z}) expected "
                        f"{'not ' if negate else ''}{block}: {response!r}"
                    )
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
    bad_lines = bad_log_lines(log_text)
    if bad_lines:
        failures.append("server log reported block/palette problems: " + " | ".join(bad_lines[:5]))

    print(f"RCON block assertions: {passed}/{len(CHECKS)} passed")
    if failures:
        for failure in failures[:40]:
            print(f"FAIL: {failure}")
        if len(failures) > 40:
            print(f"... and {len(failures) - 40} more failures")
        print(f"server log tail ({LOG_PATH}):")
        tail = log_text.splitlines()[-15:]
        print("\n".join(tail))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
