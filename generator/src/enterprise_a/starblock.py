"""Generate the Starblock world (M3 interior decks & shafts over M2 exterior).

Run:  python -m enterprise_a.starblock [--out PATH] [--m2] [--m1]

Writes the 305 x 141 x 71 block Enterprise-A world into ``build/starblock``
by default: the M1 silhouette dimensional basis, the M2 exterior shell and the
M3 interior pass (16-level 4-block deck grid, corridors, placeholder deck
shells and two turbolift shafts with marked stops).  Pass ``--m2`` to write the
M2 exterior-only world, or ``--m1`` for the plain M1 silhouette.

See ``docs/coordinates.md`` for the confirmed coordinate convention,
``docs/m1-silhouette.md`` for the dimensional basis,
``docs/m2-exterior.md`` for the exterior shell design and
``docs/m3-interior.md`` for the deck grid, corridors and turbolift shafts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .exterior import build_exterior
from .interior import build_interior
from .ship import block_stats, build_silhouette


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(repo_root / "build" / "starblock"))
    parser.add_argument(
        "--m2", action="store_true", help="write the M2 exterior shell only (no interior)"
    )
    parser.add_argument(
        "--m1", action="store_true", help="write the plain M1 silhouette (no exterior shell)"
    )
    args = parser.parse_args(argv)

    if args.m1 and args.m2:
        parser.error("--m1 and --m2 are mutually exclusive")
    if args.m1:
        world = build_silhouette()
    elif args.m2:
        world = build_exterior()
    else:
        world = build_interior()
    stats = block_stats(world)
    summary = world.write(args.out, overwrite=True)
    print(f"wrote {args.out}: {summary}")
    print("stats:", json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
