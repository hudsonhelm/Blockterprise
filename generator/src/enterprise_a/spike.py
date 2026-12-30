"""M0 spike world: a tiny hand-built structure to prove the whole pipeline.

Run:  python -m enterprise_a.spike [--out PATH]
Builds a 48x48 test platform spanning 3x3 chunks in a void world, then writes
it to ``build/spike`` for the headless server and renderer to validate.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .world import World


def build_spike() -> World:
    w = World("spike", spawn=(0, 65, 0))

    # 48x48 platform spanning chunks -1..1 in X and Z at y=64.
    w.fill(-16, 64, -16, 31, 64, 31, "minecraft:light_gray_concrete")
    # white border
    w.fill(-16, 64, -16, 31, 64, -15, "minecraft:white_concrete")
    w.fill(-16, 64, 30, 31, 64, 31, "minecraft:white_concrete")
    w.fill(-16, 64, -16, -15, 64, 31, "minecraft:white_concrete")
    w.fill(30, 64, -16, 31, 64, 31, "minecraft:white_concrete")
    # centre marker under spawn
    w.fill(0, 64, 0, 0, 64, 0, "minecraft:sea_lantern")

    # 7x7x7 hollow white cube with blue glass window band.
    for x in range(8, 15):
        for z in range(8, 15):
            for y in range(65, 72):
                wall = x in (8, 14) or z in (8, 14)
                if not wall or y == 71:
                    w.set_block(x, y, z, "minecraft:white_concrete" if y == 71 else "minecraft:air")
                    continue
                if y == 68 and (x + z) % 2 == 0:
                    w.set_block(x, y, z, "minecraft:blue_stained_glass")
                else:
                    w.set_block(x, y, z, "minecraft:white_concrete")
    w.set_block(11, 65, 11, "minecraft:sea_lantern")

    # Corner columns with sea-lantern caps (test multiple region/chunk edges).
    for (cx, cz) in [(-12, -12), (-12, 26), (26, -12), (26, 26)]:
        w.fill(cx, 65, cz, cx, 71, cz, "minecraft:light_gray_concrete")
        w.set_block(cx, 72, cz, "minecraft:sea_lantern")

    # Property-bearing blocks to verify compound palette encoding.
    w.set_block(-4, 65, 10, "minecraft:oak_stairs[facing=east,half=bottom]")
    w.set_block(-6, 65, 10, "minecraft:oak_slab[type=bottom,waterlogged=false]")

    return w


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(repo_root / "build" / "spike"))
    args = parser.parse_args(argv)

    world = build_spike()
    summary = world.write(args.out, overwrite=True)
    print(f"wrote {args.out}: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
