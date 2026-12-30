"""Generate the Starblock world (M2 exterior shell).

Run:  python -m enterprise_a.starblock [--out PATH] [--m1]

Writes the 305 x 141 x 71 block Enterprise-A world into ``build/starblock``
by default: the M1 silhouette dimensional basis plus the M2 exterior shell
(aztec plating, windows, NCC-1701-A registry, deflector dish, nacelle grilles,
bussard caps, impulse engines, lights).  Pass ``--m1`` to write the plain M1
silhouette instead.

See ``docs/coordinates.md`` for the confirmed coordinate convention,
``docs/m1-silhouette.md`` for the dimensional basis and
``docs/m2-exterior.md`` for the exterior shell design.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .exterior import build_exterior
from .ship import block_stats, build_silhouette


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(repo_root / "build" / "starblock"))
    parser.add_argument("--m1", action="store_true", help="write the plain M1 silhouette (no exterior shell)")
    args = parser.parse_args(argv)

    world = build_silhouette() if args.m1 else build_exterior()
    stats = block_stats(world)
    summary = world.write(args.out, overwrite=True)
    print(f"wrote {args.out}: {summary}")
    print("stats:", json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
