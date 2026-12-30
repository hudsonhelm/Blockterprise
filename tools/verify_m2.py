#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and assert M2 blocks.

Starts the vanilla 26.4.1 server against ``build/starblock`` (universe
``build/``), waits for RCON on 127.0.0.1, checks the M2 exterior-shell features
(deflector dish, warp grilles, bussard caps, impulse vents, windows, registry,
navigation lights, domes, shuttlebay, plating) and the unchanged 305x71x141
envelope boundaries with read-only ``execute if block`` commands, then stops
the server cleanly.  Also scans the server log for block/palette parse errors.

The RCON password is read from the git-ignored ``tools/server/server.properties``
and never printed.

Run with the project venv:
    python tools/verify_m2.py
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
LOG_PATH = WORLD_ROOT / "_verify_m2_server.log"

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
AIR = "minecraft:air"

# (label, x, y, z, block)
CHECKS: list[tuple[str, int, int, int, str]] = [
    # --- Envelope / air boundaries unchanged from M1 ---
    ("outside bow", 153, 53, 0, AIR),
    ("outside stern", -153, 61, 49, AIR),
    ("outside beam", 82, 53, 71, AIR),
    ("outside top", 82, 71, 0, AIR),
    ("below keel", 0, -1, 0, AIR),
    ("nacelle inboard gap", -80, 62, 43, AIR),
    ("hull flank gap", 0, 16, 17, AIR),
    # --- Plating palette ---
    ("saucer centre plating", 82, 54, 0, W),
    ("saucer top plating", 82, 56, 40, W),
    ("hull keel strip", 0, 0, 0, P),
    ("hull flank plating", 0, 16, 16, Q),
    ("pylon plating", -45, 42, 30, P),
    ("nacelle flank plating", -80, 62, 56, Q),
    # --- Deflector dish (carved bowl + glowing bowl + housing ring) ---
    ("deflector bowl carved", 37, 18, 0, AIR),
    ("deflector bowl centre glow", 33, 18, 0, S),
    ("deflector bowl bottom", 32, 18, 0, G),
    ("deflector blue glass", 34, 18, 5, B),
    ("deflector housing ring", 37, 17, 8, P),
    ("deflector housing inner", 36, 17, 8, G),
    # --- Nacelle warp grilles (inboard glass over hidden sea lanterns) ---
    ("grille starboard blue", -135, 60, 44, B),
    ("grille starboard light blue", -135, 61, 44, LB),
    ("grille starboard glow", -135, 60, 45, S),
    ("grille starboard frame rib", -136, 60, 44, P),
    ("grille starboard frame top", -135, 59, 44, G),
    ("grille port blue", -135, 60, -44, B),
    ("grille port light blue", -135, 61, -44, LB),
    ("grille port glow", -135, 60, -45, S),
    # --- Bussard collector caps ---
    ("bussard starboard core", -1, 66, 49, O),
    ("bussard starboard glow", -2, 66, 49, S),
    ("bussard starboard rim", -1, 65, 52, R),
    ("bussard starboard rim glow", -2, 65, 52, S),
    ("bussard port core", -1, 66, -49, O),
    ("bussard port glow", -2, 66, -49, S),
    # --- Impulse engine vents ---
    ("impulse starboard orange", 13, 53, 14, O),
    ("impulse starboard red", 13, 53, 13, R),
    ("impulse starboard glow", 14, 53, 13, S),
    ("impulse starboard upper", 13, 54, 14, O),
    ("impulse port orange", 13, 53, -14, O),
    ("impulse port glow", 14, 53, -14, S),
    # --- Windows / bridge viewport band ---
    ("hull window lit", -50, 22, -10, L),
    ("hull window dark", -60, 18, -10, K),
    ("saucer rim window lit", 94, 53, -69, L),
    ("saucer rim window dark", 64, 53, 68, K),
    ("saucer ring window lit", 28, 56, -26, L),
    ("bridge band dark", 73, 65, -4, K),
    ("bridge band lit bow", 91, 65, 0, L),
    ("bridge band lit side", 85, 65, -9, L),
    # --- NCC-1701-A registry ---
    ("registry saucer N top-left", 90, 42, 3, K),
    ("registry saucer N bottom-left", 90, 42, -3, K),
    ("registry saucer A crossbar", 148, 50, 0, K),
    ("registry nacelle N starboard top", -110, 64, 56, K),
    ("registry nacelle N starboard bottom", -110, 58, 56, K),
    ("registry nacelle N port top", -52, 64, -56, K),
    ("registry nacelle N port bottom", -52, 58, -56, K),
    # --- Navigation / running lights ---
    ("nav port red", 82, 54, -70, R),
    ("nav port red glow", 82, 54, -69, S),
    ("nav starboard green", 82, 54, 70, GR),
    ("nav starboard green glow", 82, 54, 69, S),
    ("nav bow white", 152, 54, 0, S),
    ("nav tail starboard", -152, 61, 49, S),
    ("nav tail port", -152, 61, -49, S),
    # --- Domes ---
    ("bridge dome top", 82, 70, 0, G),
    ("bridge dome ring", 82, 69, 0, G),
    ("lower dome housing", 82, 41, 0, G),
    ("lower dome ring", 82, 40, 0, P),
    ("lower dome eye glow", 82, 39, 0, S),
    ("lower dome blue glass", 83, 39, 0, LB),
    ("lower dome backing glow", 82, 40, 1, S),
    # --- Shuttlebay hatch ---
    ("shuttlebay hatch", -74, 17, 0, K),
    ("shuttlebay inner panel", -73, 17, 2, K),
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
                probe = conn.command("execute if block 82 54 0 minecraft:white_concrete")
                if "not loaded" not in probe:
                    break
                time.sleep(1.0)
                waited += 1.0
            for label, x, y, z, block in CHECKS:
                response = conn.command(f"execute if block {x} {y} {z} {block}")
                ok = "test passed" in response.strip().lower()
                if ok:
                    passed += 1
                else:
                    failures.append(f"{label} ({x},{y},{z}) expected {block}: {response!r}")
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
    bad_lines = [
        line
        for line in log_text.splitlines()
        if any(pattern in line.lower() for pattern in BAD_LOG_PATTERNS)
    ]
    if bad_lines:
        failures.append("server log reported block/palette problems: " + " | ".join(bad_lines[:5]))

    print(f"RCON block assertions: {passed}/{len(CHECKS)} passed")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"server log tail ({LOG_PATH}):")
        tail = log_text.splitlines()[-15:]
        print("\n".join(tail))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
