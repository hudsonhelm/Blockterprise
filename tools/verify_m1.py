#!/usr/bin/env python3
"""Load ``build/starblock`` in the local headless server and assert M1 blocks.

Starts the vanilla 26.4.1 server against ``build/starblock`` (universe
``build/``), waits for RCON on 127.0.0.1, checks key silhouette blocks and
envelope boundaries with read-only ``execute if block`` commands, then stops
the server cleanly.  The RCON password is read from the git-ignored
``tools/server/server.properties`` and never printed.

Run with the project venv:
    python tools/verify_m1.py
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
LOG_PATH = WORLD_ROOT / "_verify_m1_server.log"

W = "minecraft:white_concrete"
G = "minecraft:light_gray_concrete"
P = "minecraft:gray_concrete"
AIR = "minecraft:air"

# (label, x, y, z, block)
CHECKS: list[tuple[str, int, int, int, str]] = [
    ("saucer rim port", 82, 53, 70, W),
    ("saucer rim starboard", 82, 53, -70, W),
    ("saucer centre", 82, 54, 0, W),
    ("saucer bow edge", 152, 53, 0, W),
    ("bridge dome top", 82, 70, 0, G),
    ("lower sensor dome", 82, 39, 0, G),
    ("hull keel", 0, 0, 0, G),
    ("hull aft tip", -74, 17, 0, G),
    ("deflector face", 37, 18, 0, G),
    ("dorsal neck", 25, 45, 0, G),
    ("pylon port", -45, 42, 30, P),
    ("pylon starboard", -45, 42, -30, P),
    ("nacelle port", -80, 62, 50, W),
    ("nacelle starboard", -80, 62, -50, W),
    ("nacelle stern tip", -152, 61, 49, W),
    ("nacelle bow cap", -1, 65, 49, W),
    ("outside bow", 153, 53, 0, AIR),
    ("outside stern", -153, 61, 49, AIR),
    ("outside beam", 82, 53, 71, AIR),
    ("outside top", 82, 71, 0, AIR),
    ("below keel", 0, -1, 0, AIR),
    ("saucer rim bevel", 82, 57, 70, AIR),
    ("nacelle inboard gap", -80, 62, 43, AIR),
    ("hull flank gap", 0, 16, 17, AIR),
    ("saucer rim underside", 82, 50, 70, AIR),
]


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
                probe = conn.command("execute if block 82 53 70 minecraft:white_concrete")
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

    print(f"RCON block assertions: {passed}/{len(CHECKS)} passed")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"server log tail ({LOG_PATH}):")
        tail = LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        print("\n".join(tail))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
