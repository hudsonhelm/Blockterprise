"""Load ``build/starblock`` and verify the M7 Home Region.

Starts the local vanilla 26.4.1 server against ``build/starblock``, loads the
three settlement areas plus targeted river/lake/hill/forest/rim chunks, and
checks:

* generated terrain, river/lake water (max 3 blocks deep), bridge deck and
  railings, trails, hills, rim flatness and tree types;
* village, Westmere and Eastfold structures (sampled from the deterministic
  generator overlay), block entities (beds, chests, bells, workstations);
* living entity totals and per-settlement counts, persistent/perched cats and
  no hostile mobs in the loaded M7 areas;
* the server log contains no block/palette/command errors.

Run with the project venv from the repository root:
    python tools/verify_m7.py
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

from enterprise_a import landscape, m7_layout as L, settlements  # noqa: E402
from verify_m3 import AIR, bad_log_lines, read_properties, wait_for_rcon  # noqa: E402

SERVER_DIR = REPO_ROOT / "tools" / "server"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / "java.exe"
WORLD_ROOT = REPO_ROOT / "build"
WORLD_NAME = "starblock"
LOG_PATH = WORLD_ROOT / "_verify_m7_server.log"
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

    def block(self, label, x, y, z, state, negate=False):
        verb = "unless" if negate else "if"
        response = self.cmd(f"execute {verb} block {x} {y} {z} {state}")
        ok = "test passed" in response.strip().lower()
        return self.check(
            label,
            ok,
            f"({x},{y},{z}) expected {'not ' if negate else ''}{state}: {response!r}",
        )

    def entity_count(self, selector: str) -> int:
        response = self.cmd(f"execute if entity {selector}")
        if "test failed" in response.lower():
            return 0
        match = COUNT_RE.search(response)
        return int(match.group(1)) if match else 1

    def data_has(self, label: str, command: str, needles: list[str]) -> bool:
        response = self.cmd(command)
        low = response.lower()
        ok = all(n.lower() in low for n in needles)
        return self.check(label, ok, f"{command!r} -> {response!r}")


def _forceload_add(conn: MCRcon, x0: int, z0: int, x1: int, z1: int) -> None:
    conn.command(f"forceload add {x0} {z0} {x1} {z1}")


def _forceload_remove(conn: MCRcon, x0: int, z0: int, x1: int, z1: int) -> None:
    conn.command(f"forceload remove {x0} {z0} {x1} {z1}")


def _wait_loaded(conn: MCRcon, probes: list[tuple[int, int, int, str]], timeout=40.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        ready = True
        for x, y, z, state in probes:
            response = conn.command(f"execute if block {x} {y} {z} {state}")
            if "not loaded" in response.lower():
                ready = False
                break
        if ready:
            return True
        time.sleep(0.5)
    return False


def _select_checks_from_overlay(overlay: settlements.Overlay, rect):
    x0, x1, z0, z1 = rect
    by_state: dict[str, tuple[int, int, int]] = {}
    for (wx, wy, wz), state in overlay.blocks.items():
        if not (x0 <= wx <= x1 and z0 <= wz <= z1):
            continue
        if state not in by_state:
            by_state[state] = (wx, wy, wz)
    return sorted((state, *coord) for state, coord in by_state.items())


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

    # Precompute generator expectations (deterministic) before starting server.
    overlay = settlements.build_overlay()
    top_y, water_depth = landscape.generate_fields()
    trees = landscape.plan_trees(top_y, water_depth)

    pre_failures: list[str] = []
    # --- generator-level safety checks --------------------------------------
    if any(L.in_apron(x, z) for (x, _y, z) in overlay.blocks):
        pre_failures.append("overlay contains blocks inside the protected M5 apron")
    counts = overlay.entity_counts
    if not (50 <= counts.get("cat", 0) <= 70):
        pre_failures.append(f"cat count {counts.get('cat', 0)} outside target 50-70")
    if not (100 <= counts.get("chicken", 0) <= 140):
        pre_failures.append(f"chicken count {counts.get('chicken', 0)} outside target 100-140")
    if int(water_depth.max()) > L.MAX_WATER_DEPTH:
        pre_failures.append(f"water depth {int(water_depth.max())} exceeds 3")
    if int(water_depth[water_depth > 0].min()) < 1:
        pre_failures.append("non-positive water depth")
    hazard_ids = (
        "lava", "fire", "magma", "cactus", "sweet_berry", "powder_snow",
        "campfire", "soul_campfire", "tnt",
    )
    for state in overlay.blocks.values():
        name = state.split("[", 1)[0]
        if any(h in name for h in hazard_ids):
            pre_failures.append(f"hazard block in overlay: {state}")
            break
    if any(L.in_apron(x, z) for x, z in zip(trees["x"], trees["z"])):
        pre_failures.append("tree position inside apron")
    # No trees on settlement pads or water.
    import numpy as np
    tx = trees["x"].astype(np.int64)
    tz = trees["z"].astype(np.int64)
    for pad in L.PADS:
        x0, x1, z0, z1 = pad
        if np.any((tx >= x0) & (tx <= x1) & (tz >= z0) & (tz <= z1)):
            pre_failures.append(f"tree inside pad {pad}")
    if np.any(water_depth[tz - L.DESIGN_MIN, tx - L.DESIGN_MIN] > 0):
        pre_failures.append("tree on water column")
    if int(len(trees["x"])) < 50000:
        pre_failures.append(f"too few trees: {len(trees['x'])}")
    tree_type_counts = np.bincount(trees["type"], minlength=5)
    for idx, name in enumerate(landscape.WOOD_KIND):
        if tree_type_counts[idx] < 200:
            pre_failures.append(f"too few {name} trees: {tree_type_counts[idx]}")

    # Pick terrain/tree/river probe coordinates.
    hills_flat = top_y.ravel()
    hill_idx = int(np.argmax(hills_flat))
    hill_z = L.DESIGN_MIN + hill_idx // L.SIZE
    hill_x = L.DESIGN_MIN + hill_idx % L.SIZE
    hill_top = int(hills_flat[hill_idx])
    # Find a deep lake column inside the western lake.
    lake_cx, lake_cz, lake_rx, lake_rz = L.LAKES[0]
    lake_pts = np.argwhere(water_depth == 3)
    lake_probe = None
    for iz, ix in lake_pts:
        wx = ix + L.DESIGN_MIN
        wz = iz + L.DESIGN_MIN
        if (wx - lake_cx) ** 2 / (lake_rx ** 2) + (wz - lake_cz) ** 2 / (lake_rz ** 2) < 0.6:
            lake_probe = (wx, wz)
            break
    if lake_probe is None:
        pre_failures.append("no deep lake probe found")
        lake_probe = (lake_cx, lake_cz)
    bridge_x = L.BRIDGE_X
    bridge_z = (L.BRIDGE_NORTH_Z + L.BRIDGE_SOUTH_Z) // 2

    # One tree probe per type (log and one leaf block).
    tree_probes = []
    for tidx, name in enumerate(landscape.WOOD_KIND):
        idxs = np.nonzero(trees["type"] == tidx)[0]
        if len(idxs) == 0:
            continue
        i = int(idxs[0])
        rec = (
            int(trees["x"][i]), int(trees["z"][i]), int(trees["type"][i]),
            int(trees["height"][i]), int(trees["seed"][i]), int(trees["base_y"][i]),
        )
        blocks = list(landscape._tree_blocks(rec))
        log_blocks = [(pos, st) for pos, st in blocks if "log" in st]
        leaf_blocks = [(pos, st) for pos, st in blocks if "leaves" in st]
        if log_blocks and leaf_blocks:
            tree_probes.append((name, log_blocks[0], leaf_blocks[0]))

    # Tree probe chunks and terrain probe chunks.
    terrain_forceloads = [
        (bridge_x - 20, bridge_z - 35, bridge_x + 20, bridge_z + 35),
        (lake_probe[0] - 4, lake_probe[1] - 4, lake_probe[0] + 4, lake_probe[1] + 4),
        (hill_x - 4, hill_z - 4, hill_x + 4, hill_z + 4),
        (L.DESIGN_MIN, 0, L.DESIGN_MIN, 0),  # rim chunk at x=-2500
        (-2498, 0, -2470, 8),
        (-430, -70, -410, -50),  # west trail sample
        (415, 32, 435, 52),      # east trail sample
        (-268, 230, -248, 250),  # village north trail
        (-305, 470, -295, 490),  # village south trail
        (256, 0, 256, 0),        # seam probes at the M5 apron edge
        (-257, 0, -257, 0),
        (0, 176, 0, 176),
        (0, -177, 0, -177),
    ]
    for _name, (log_pos, _ls), (leaf_pos, _lfs) in tree_probes:
        lx, _ly, lz = log_pos
        terrain_forceloads.append((lx - 2, lz - 2, lx + 2, lz + 2))
    # Cap/load terrain chunks individually by block coordinates.

    command = [
        str(JAVA_EXE), "-Xmx4G", "-jar", "server.jar",
        "--universe", str(WORLD_ROOT), "--world", WORLD_NAME, "nogui",
    ]
    log_file = LOG_PATH.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        command, cwd=str(SERVER_DIR), stdin=subprocess.DEVNULL,
        stdout=log_file, stderr=subprocess.STDOUT,
    )
    failures: list[str] = list(pre_failures)
    passed = 0
    conn = None
    loaded_ranges: list[tuple[int, int, int, int]] = []
    try:
        conn = wait_for_rcon(proc, port, password)
        runner = Runner(conn)
        runner.check(
            "world border 20000",
            "20000" in conn.command("worldborder get").replace(",", ""),
        )

        # --- Load all three settlement pads together (204 chunks) -----------
        pad_ranges = [
            (L.VILLAGE_PAD[0], L.VILLAGE_PAD[2], L.VILLAGE_PAD[1], L.VILLAGE_PAD[3]),
            (L.WESTMERE_PAD[0], L.WESTMERE_PAD[2], L.WESTMERE_PAD[1], L.WESTMERE_PAD[3]),
            (L.EASTFOLD_PAD[0], L.EASTFOLD_PAD[2], L.EASTFOLD_PAD[1], L.EASTFOLD_PAD[3]),
        ]
        for x0, z0, x1, z1 in pad_ranges:
            _forceload_add(conn, x0, z0, x1, z1)
            loaded_ranges.append((x0, z0, x1, z1))
        settled = _wait_loaded(
            conn,
            [
                (-300, L.BASE_Y, 575, settlements.PATH),
                (-500, L.BASE_Y, -60, settlements.PATH),
                (500, L.BASE_Y, 40, settlements.PATH),
            ],
        )
        runner.check("settlement chunks loaded", settled)
        time.sleep(1.0)

        # Sampled block checks per settlement, derived from the overlay.
        for label, pad in (
            ("village", L.VILLAGE_PAD),
            ("westmere", L.WESTMERE_PAD),
            ("eastfold", L.EASTFOLD_PAD),
        ):
            checks = _select_checks_from_overlay(overlay, pad)
            for state, x, y, z in checks:
                runner.block(f"{label} overlay {state}", x, y, z, state)

        # Key explicit anchors.
        runner.block("village central path", -300, L.BASE_Y, 575, settlements.PATH)
        runner.block("village bell", -306, L.WALK_Y, 569, settlements.BELL_STATE)
        runner.block("village cat perch", -312, L.WALK_Y + 2, 563, settlements.PLANKS["oak"])
        runner.block("village coop roof", -352, L.WALK_Y + 2, 620, settlements.PLANKS["spruce"])
        runner.block("village crop water", -227, L.BASE_Y, 550, settlements.WATER)
        runner.block("village crop wheat", -226, L.WALK_Y, 550, settlements.WHEAT)
        runner.block("village pen fence", -354, L.WALK_Y, 618,
                     settlements.fence_state("oak", False, True, True, False))
        runner.block("westmere path", -500, L.BASE_Y, -60, settlements.PATH)
        runner.block("westmere sheep pen fence", -494, L.WALK_Y, -94,
                     settlements.fence_state("oak", False, True, True, False))
        runner.block("eastfold path", 500, L.BASE_Y, 40, settlements.PATH)
        runner.block("eastfold mirrored crop water", 540, L.BASE_Y, 34, settlements.WATER)

        # All block entities from the overlay must load with the right id.
        be_seen = set()
        for tag in overlay.bes_flat:
            kind = str(tag["id"])
            x, y, z = int(tag["x"]), int(tag["y"]), int(tag["z"])
            key = (kind, x, y, z)
            if key in be_seen:
                continue
            be_seen.add(key)
            runner.data_has(
                f"block entity {kind} at ({x},{y},{z})",
                f"data get block {x} {y} {z}",
                [f'id: "{kind}"'],
            )

        # Entity totals and per-pad counts.
        expected_counts = {
            "cat": 54, "chicken": 126, "villager": 28,
            "sheep": 12, "cow": 10, "pig": 8,
        }
        for kind, expected in expected_counts.items():
            actual = runner.entity_count(f"@e[type=minecraft:{kind},tag=m7_living]")
            runner.check(f"total {kind} count", actual == expected, f"got {actual}, expected {expected}")
        for label, pad, exp in (
            ("village", L.VILLAGE_PAD, {"cat": 26, "chicken": 58, "villager": 18}),
            ("westmere", L.WESTMERE_PAD, {"cat": 14, "chicken": 34, "villager": 5, "sheep": 6, "cow": 5, "pig": 4}),
            ("eastfold", L.EASTFOLD_PAD, {"cat": 14, "chicken": 34, "villager": 5, "sheep": 6, "cow": 5, "pig": 4}),
        ):
            x0, x1, z0, z1 = pad
            dx = x1 - x0 + 1
            dz = z1 - z0 + 1
            for kind, expected in exp.items():
                selector = (
                    f"@e[type=minecraft:{kind},tag=m7_living,"
                    f"x={x0},y=-30,z={z0},dx={dx},dy=30,dz={dz}]"
                )
                actual = runner.entity_count(selector)
                runner.check(
                    f"{label} {kind} count", actual == expected,
                    f"got {actual}, expected {expected}",
                )
        perch_count = runner.entity_count("@e[type=minecraft:cat,tag=m7_perch]")
        runner.check("perched NoAI cats", perch_count == 14, f"got {perch_count}")
        runner.data_has(
            "cat persistence NBT",
            "data get entity @e[type=minecraft:cat,tag=m7_living,limit=1] PersistenceRequired",
            ["1b"],
        )
        runner.data_has(
            "perch cat NoAI NBT",
            "data get entity @e[type=minecraft:cat,tag=m7_perch,limit=1] NoAI",
            ["1b"],
        )
        runner.data_has(
            "villager data NBT",
            "data get entity @e[type=minecraft:villager,tag=m7_living,limit=1] VillagerData",
            ["profession", "type"],
        )
        for hostile in (
            "zombie", "skeleton", "creeper", "spider", "drowned", "witch",
            "slime", "phantom", "husk", "stray",
        ):
            n = runner.entity_count(f"@e[type=minecraft:{hostile}]")
            runner.check(f"no hostile {hostile}", n == 0, f"got {n}")

        # Unload settlement pads before loading terrain probes.
        for x0, z0, x1, z1 in pad_ranges:
            _forceload_remove(conn, x0, z0, x1, z1)
            loaded_ranges.remove((x0, z0, x1, z1))
        time.sleep(0.5)

        # --- Terrain / river / lake / hill / tree / rim / bridge / trails ----
        for r in terrain_forceloads:
            _forceload_add(conn, *r)
            loaded_ranges.append(r)
        loaded_terrain = _wait_loaded(
            conn,
            [(bridge_x, L.BASE_Y, bridge_z, settlements.PLANKS["oak"])],
        )
        runner.check("terrain probe chunks loaded", loaded_terrain)
        time.sleep(0.5)

        runner.block("bridge deck planks", bridge_x, L.BASE_Y, bridge_z, settlements.PLANKS["oak"])
        railing_state = settlements.fence_state("oak", True, True, False, False)
        runner.block("bridge west railing", L.BRIDGE_RAIL_X[0], L.WALK_Y, bridge_z, railing_state)
        runner.block("bridge east railing", L.BRIDGE_RAIL_X[1], L.WALK_Y, bridge_z, railing_state)
        runner.block("water below bridge", bridge_x, L.BASE_Y - 1, bridge_z, landscape.WATER)
        runner.block("river/lake water surface", lake_probe[0], L.BASE_Y, lake_probe[1], landscape.WATER)
        runner.block("lake water -21", lake_probe[0], L.BASE_Y - 1, lake_probe[1], landscape.WATER)
        runner.block("lake water -22", lake_probe[0], L.BASE_Y - 2, lake_probe[1], landscape.WATER)
        runner.block("lake bed sand -23", lake_probe[0], L.BASE_Y - 3, lake_probe[1], landscape.SAND)
        runner.block("hill grass top", hill_x, hill_top, hill_z, landscape.GRASS)
        runner.block("hill air above", hill_x, hill_top + 1, hill_z, AIR)
        runner.block("hill dirt below", hill_x, hill_top - 1, hill_z, landscape.DIRT)
        runner.check("hill elevation raised", hill_top > L.BASE_Y + 2, f"top={hill_top}")
        runner.block("west trail path", -425, L.BASE_Y, -62, settlements.PATH)
        runner.block("east trail path", 425, L.BASE_Y, 42, settlements.PATH)
        runner.block("village north trail path", -258, L.BASE_Y, 240, settlements.PATH)
        runner.block("village south trail path", -300, L.BASE_Y, 480, settlements.PATH)
        runner.block("rim flat grass", L.DESIGN_MIN - L.RIM, L.BASE_Y, 0, landscape.GRASS)
        runner.block("rim flat air above", L.DESIGN_MIN - L.RIM, L.WALK_Y, 0, AIR)
        for sx, sz in ((256, 0), (-257, 0), (0, 176), (0, -177)):
            runner.block(f"seam grass near apron ({sx},{sz})", sx, L.BASE_Y, sz, landscape.GRASS)
            runner.block(f"seam air near apron ({sx},{sz})", sx, L.WALK_Y, sz, AIR)
        for name, (log_pos, log_state), (leaf_pos, leaf_state) in tree_probes:
            lx, ly, lz = log_pos
            fx, fy, fz = leaf_pos
            runner.block(f"{name} tree log", lx, ly, lz, log_state)
            runner.block(f"{name} tree leaves", fx, fy, fz, leaf_state)

        passed = runner.passed
        failures.extend(runner.failures)
        for r in terrain_forceloads:
            if r in loaded_ranges:
                _forceload_remove(conn, *r)
                loaded_ranges.remove(r)
        conn.command("stop")
    except Exception as exc:
        failures.append(f"verification error: {exc}")
        if conn is not None:
            for r in list(loaded_ranges):
                try:
                    _forceload_remove(conn, *r)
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
    bad_lines = bad_log_lines(log_text)
    if bad_lines:
        failures.append(
            "server log reported block/palette/command problems: "
            + " | ".join(bad_lines[:5])
        )
    if pre_failures:
        failures.extend(pre_failures)

    print(f"RCON checks: {passed} passed, {len(failures)} failure(s)")
    if failures:
        for failure in failures[:60]:
            print(f"FAIL: {failure}")
        if len(failures) > 60:
            print(f"... and {len(failures) - 60} more failures")
        print(f"server log tail ({LOG_PATH}):")
        print("\n".join(log_text.splitlines()[-25:]))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
