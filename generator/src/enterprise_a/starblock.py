"""Generate the Starblock world (Enterprise-A: M5 turbolift cars + datapack).

Run:  python -m enterprise_a.starblock [--out PATH] [--m4] [--m3] [--m2] [--m1]

Writes the M5 world into ``build/starblock`` by default: the M4.1 world plus
static turbolift car floors, closed iron doors, wall lights, exterior call
buttons and in-car selector buttons at all 19 stops, and packages the generated
vanilla ``turbolift`` datapack into ``datapacks/turbolift``.

Pass ``--m4`` for the M4.1 world without M5 cars/datapack, ``--m3`` for the M3
interior world, ``--m2`` for the M2 exterior-only world, or ``--m1`` for the
plain M1 silhouette.  Shaft/stop geometry lives in
:mod:`enterprise_a.interior`; M5 additions live in
:mod:`enterprise_a.turbolift` and :mod:`enterprise_a.datapack`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .datapack import write_turbolift_datapack
from .exterior import build_exterior
from .interior import build_interior
from .rooms import build_rooms
from .ship import block_stats, build_silhouette
from .turbolift import build_m5_context


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(repo_root / "build" / "starblock"))
    parser.add_argument(
        "--m4", action="store_true", help="write the M4.1 world without the datapack"
    )
    parser.add_argument(
        "--m3", action="store_true", help="write the M3 interior world (no rooms)"
    )
    parser.add_argument(
        "--m2",
        action="store_true",
        help="write the M2 exterior shell only (no interior)",
    )
    parser.add_argument(
        "--m1",
        action="store_true",
        help="write the plain M1 silhouette (no exterior shell)",
    )
    args = parser.parse_args(argv)

    selected = [flag for flag in (args.m1, args.m2, args.m3, args.m4) if flag]
    if len(selected) > 1:
        parser.error("--m1, --m2, --m3 and --m4 are mutually exclusive")
    layout = None
    if args.m1:
        world = build_silhouette()
    elif args.m2:
        world = build_exterior()
    elif args.m3:
        world = build_interior()
    elif args.m4:
        world = build_rooms()
    else:
        world, _protected, _footprints, _corridors, layout = build_m5_context()
    stats = block_stats(world)
    summary = world.write(args.out, overwrite=True)
    if layout is not None:
        datapack_dir = Path(args.out) / "datapacks" / "turbolift"
        count = write_turbolift_datapack(datapack_dir, layout=layout)
        summary["datapack_files"] = count
    print(f"wrote {args.out}: {summary}")
    print("stats:", json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
