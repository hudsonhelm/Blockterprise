"""Generate the Starblock world (M5 Enterprise-A + M7 Home Region + visitor center).

Run:  python -m enterprise_a.starblock [--out PATH] [--no-m7] [--m4] [--m3] [--m2] [--m1]

Writes the default M7 world into ``build/starblock``: the M5 ship world (M4.1
rooms + static turbolift cars + packaged ``turbolift`` datapack) surrounded by
the M7 Home Region - a 5,000 x 5,000 landscape of forests, a river/lakes, the
riverside village, two outlying farmsteads, trails and a bridge, fenced pens
and persistent passive entities (cats, chickens, villagers, livestock) - plus
the visitor center complex under the saucer (informational rooms, paths from
all three settlements and a button-driven transporter room) and its
``visitor_center`` datapack.

Pass ``--no-m7`` to write the M5 world only (no landscape overlay, visitor
center or visitor datapack), ``--m4`` for the M4.1 world without M5
cars/datapack, ``--m3`` for the M3 interior world, ``--m2`` for the M2
exterior-only world, or ``--m1`` for the plain M1 silhouette.  Shaft/stop
geometry lives in :mod:`enterprise_a.interior`; M5 additions live in
:mod:`enterprise_a.turbolift` and :mod:`enterprise_a.datapack`; M7 lives in
:mod:`enterprise_a.landscape`, :mod:`enterprise_a.settlements` and
:mod:`enterprise_a.m7_layout`; the visitor center lives in
:mod:`enterprise_a.visitor_center` and :mod:`enterprise_a.visitor_datapack`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .datapack import write_turbolift_datapack
from .exterior import build_exterior
from .interior import build_interior
from .landscape import apply_landscape
from .rooms import build_rooms
from .ship import block_stats, build_silhouette
from .turbolift import build_m5_context
from .visitor_center import apply_visitor_center
from .visitor_datapack import write_visitor_datapack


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
    parser.add_argument(
        "--no-m7",
        action="store_true",
        help="write the M5 default world without the M7 Home Region overlay",
    )
    args = parser.parse_args(argv)

    selected = [flag for flag in (args.m1, args.m2, args.m3, args.m4) if flag]
    if len(selected) > 1:
        parser.error("--m1, --m2, --m3 and --m4 are mutually exclusive")
    if selected and args.no_m7:
        parser.error("--no-m7 applies only to the default M5/M7 build")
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
    if layout is not None and not args.no_m7:
        m7_summary = apply_landscape(args.out)
        summary.update(m7_summary)
        visitor_summary = apply_visitor_center(args.out)
        summary.update(visitor_summary)
        visitor_pack_dir = Path(args.out) / "datapacks" / "visitor_center"
        summary["visitor_datapack_files"] = write_visitor_datapack(visitor_pack_dir)
    print(f"wrote {args.out}: {summary}")
    print("stats:", json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
