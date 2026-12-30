"""Generate the Starblock world (M1 primitive silhouette).

Run:  python -m enterprise_a.starblock [--out PATH]

Writes the 305 x 141 x 71 block Enterprise-A primitive silhouette into
``build/starblock`` by default.  See ``docs/coordinates.md`` for the confirmed
coordinate convention and ``docs/m1-silhouette.md`` for the part dimensions.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .ship import build_silhouette, block_stats


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(repo_root / "build" / "starblock"))
    args = parser.parse_args(argv)

    world = build_silhouette()
    stats = block_stats(world)
    summary = world.write(args.out, overwrite=True)
    print(f"wrote {args.out}: {summary}")
    print("stats:", json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
