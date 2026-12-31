"""Parametric voxel model of USS Enterprise NCC-1701-A (Constitution refit).

M1 deliverable: primitive silhouette at 1 block = 1 metre.  The model consists
of the primary hull (saucer), bridge and lower sensor domes, the swept dorsal
neck, the secondary (engineering) hull with its forward deflector face, the two
swept-back pylons and the two warp nacelles.

Coordinate convention (confirmed with the user 2026-12-30, recorded in
``docs/coordinates.md``):

* +X is forward / bow; -X is aft / stern.  Overall X extent is -152..+152
  (305 blocks).
* Y is up; keel / lowest block is Y = 0 and the top of the bridge dome is
  Y = 70 (top face at Y = 71, so total height is 71 blocks).
* Z is the port/starboard axis, mirrored around Z = 0.  Overall Z extent is
  -70..+70 (141 blocks = the saucer diameter / beam).

The dimensional profiles were originally scaled to the 305 x 71 x 141 envelope
from public fan orthographic drawings (the exact M1 sheets were not recorded in
the repository; see ``docs/m1-silhouette.md`` for the citation record).  Refit
details are checked against the FSD Enterprise refit reference
(http://fsd.trekships.org/enterprise/1701-refit.html) and the Roddenberry
Archive 2271 refit page
(https://roddenberry.x.io/2271-uss-enterprise-ncc-1701-major-refit/).  The
shape is solid for M1; hollowing decks and interiors happens in M3.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .world import World

# ---------------------------------------------------------------------------
# Global envelope (confirmed convention)
# ---------------------------------------------------------------------------
X_MIN, X_MAX = -152, 152  # 305 blocks inclusive
Y_MIN, Y_MAX = 0, 70  # 71 blocks inclusive; top face at Y = 71
Z_MIN, Z_MAX = -70, 70  # 141 blocks inclusive
LENGTH = X_MAX - X_MIN + 1
BEAM = Z_MAX - Z_MIN + 1
HEIGHT = Y_MAX - Y_MIN + 1

# M1 palette: tonal separation only, no hull details yet (M2 adds detailing).
HULL_SAUCER = "minecraft:white_concrete"
HULL_SECONDARY = "minecraft:light_gray_concrete"
HULL_PYLON = "minecraft:gray_concrete"

# ---------------------------------------------------------------------------
# Measured silhouette profiles (blocks == metres)
# ---------------------------------------------------------------------------

# Primary hull: (radius fraction q, height).  The refit saucer is lenticular:
# a thin rim (Y ~50..56 at radius 70.5), a top that domes up to Y ~65 at the
# centre and an underside that drops to Y ~41 at the central hub.
SAUCER_TOP_PROFILE = (
    (0.00, 65.0),
    (0.17, 64.0),
    (0.33, 62.0),
    (0.42, 60.0),
    (0.57, 58.0),
    (0.75, 57.2),
    (0.90, 56.8),
    (1.00, 56.5),
)
SAUCER_BOTTOM_PROFILE = (
    (0.00, 41.0),
    (0.12, 41.2),
    (0.17, 42.0),
    (0.25, 45.0),
    (0.41, 48.0),
    (0.60, 49.2),
    (0.85, 49.7),
    (1.00, 50.0),
)

# Secondary hull along X.  The upper half and the planform follow the measured
# half-width ``HULL_RZ``; the lower half follows ``HULL_BOTTOM`` (the belly
# sweeps up sharply toward the aft shuttlebay tip).
HULL_X_MIN, HULL_X_MAX = -74, 37
HULL_AXIS_Y = 16.8
HULL_RZ_PROFILE = (
    (-74, 0.5),
    (-73, 3.4),
    (-72, 6.7),
    (-68, 9.7),
    (-64, 10.3),
    (-56, 10.5),
    (-48, 11.7),
    (-40, 12.8),
    (-32, 13.5),
    (-24, 14.6),
    (-16, 15.6),
    (-8, 16.5),
    (-2, 16.8),
    (12, 16.8),
    (16, 16.7),
    (22, 16.2),
    (26, 15.0),
    (30, 13.5),
    (34, 11.6),
    (37, 10.0),
)
HULL_BOTTOM_PROFILE = (
    (-74, 17.2),
    (-73, 16.0),
    (-72, 15.0),
    (-68, 14.2),
    (-64, 13.8),
    (-56, 13.3),
    (-48, 11.6),
    (-40, 8.5),
    (-32, 4.2),
    (-24, 3.1),
    (-16, 1.9),
    (-8, 1.0),
    (-4, 0.2),
    (-1, -0.8),
    (6, -0.8),
    (8, 0.4),
    (12, 1.0),
    (16, 1.3),
    (22, 2.0),
    (26, 2.5),
    (30, 3.4),
    (33, 5.8),
    (35, 7.5),
    (37, 9.0),
)

# Dorsal neck / swept fairing between hull top and saucer underside:
#   centre X, half-chord in X, half-width in Z, all as functions of Y.
NECK_Y_MIN, NECK_Y_MAX = 31, 53
NECK_XC_PROFILE = (
    (31, 6.5),
    (33, 9.0),
    (36, 13.5),
    (46, 27.0),
    (52, 36.0),
    (53, 37.0),
)
NECK_HC_PROFILE = (
    (31, 20.5),
    (33, 21.0),
    (36, 20.0),
    (46, 23.0),
    (52, 24.5),
    (53, 25.0),
)
NECK_HZ_PROFILE = (
    (31, 12.5),
    (38, 11.0),
    (44, 9.0),
    (50, 8.0),
    (53, 7.5),
)

# Swept pylons (starboard; mirrored to port about Z = 0).  Planform edges as
# functions of Z: leading edge (forward) and trailing edge (aft).
PYLON_LEAD_X0, PYLON_LEAD_Z0, PYLON_LEAD_SLOPE = -37.0, 16.0, 1.55
PYLON_TRAIL_X0, PYLON_TRAIL_Z0, PYLON_TRAIL_SLOPE = -22.0, 16.4, 1.02

# Warp nacelles: long pen-nib pods inboard of the saucer rim and level with the
# saucer's upper half.
NACELLE_FRONT_X = -1
NACELLE_BACK_X = -152
NACELLE_Y = 61.5
NACELLE_Z = 49.7
NACELLE_HALF_HEIGHT = 7.7
NACELLE_HALF_WIDTH = 6.4
NACELLE_AFT_TAPER_LEN = 10
NACELLE_AFT_TAPER = 0.72
NACELLE_FRONT_TAPER_LEN = 7
NACELLE_FRONT_RISE = 10.2  # bottom rises toward the bow cap
NACELLE_FRONT_TOP_DROP = 1.0
NACELLE_SUPERELLIPSE = 2.4


@dataclass(frozen=True)
class SilhouetteParams:
    """Scalar dimensions of the M1 primitives (blocks == metres)."""

    # Primary hull / saucer.
    saucer_cx: float = 82.0
    saucer_radius: float = 70.5
    saucer_rim_bevel: float = 0.8
    saucer_rim_bevel_start: float = 0.955

    # Bridge dome (on top) and lower sensor dome (under the hub).
    bridge_base_y: float = 63.2
    bridge_top_y: float = 70.4
    bridge_base_r: float = 12.0
    bridge_exponent: float = 0.64
    lower_dome_base_y: float = 41.5
    lower_dome_tip_y: float = 38.5
    lower_dome_base_r: float = 6.5

    # Dorsal neck.
    neck_y0: int = NECK_Y_MIN
    neck_y1: int = NECK_Y_MAX
    neck_power: float = 2.5

    # Secondary hull.
    hull_axis_y: float = HULL_AXIS_Y
    hull_x_min: int = HULL_X_MIN
    hull_x_max: int = HULL_X_MAX

    # Pylons.
    pylon_z_out_y0: float = 30.0
    pylon_z_out_base: float = 15.0
    pylon_z_out_slope: float = 1.55
    pylon_z_out_max: float = 44.0
    pylon_band_thickness_z: float = 5.5
    pylon_y_min: int = 26
    pylon_y_max: int = 57

    # Warp nacelles.
    nacelle_front_x: int = NACELLE_FRONT_X
    nacelle_back_x: int = NACELLE_BACK_X
    nacelle_y: float = NACELLE_Y
    nacelle_z: float = NACELLE_Z
    nacelle_half_height: float = NACELLE_HALF_HEIGHT
    nacelle_half_width: float = NACELLE_HALF_WIDTH
    nacelle_aft_taper_len: int = NACELLE_AFT_TAPER_LEN
    nacelle_aft_taper: float = NACELLE_AFT_TAPER
    nacelle_front_taper_len: int = NACELLE_FRONT_TAPER_LEN
    nacelle_front_rise: float = NACELLE_FRONT_RISE
    nacelle_front_top_drop: float = NACELLE_FRONT_TOP_DROP
    nacelle_superellipse: float = NACELLE_SUPERELLIPSE


DEFAULT = SilhouetteParams()


def _interp(profile: tuple[tuple[float, float], ...], x: float) -> float:
    """Piecewise-linear interpolation over a sorted (x, y) profile."""
    if x <= profile[0][0]:
        return profile[0][1]
    if x >= profile[-1][0]:
        return profile[-1][1]
    for (x0, y0), (x1, y1) in zip(profile, profile[1:]):
        if x0 <= x <= x1:
            if x1 == x0:
                return y1
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * t
    return profile[-1][1]  # pragma: no cover


def _superellipse2(dx: float, dz: float, rx: float, rz: float, power: float) -> bool:
    if rx <= 0 or rz <= 0:
        return False
    return (abs(dx) / rx) ** power + (abs(dz) / rz) ** power <= 1.0


def _add_neck(w: World, p: SilhouetteParams) -> None:
    """Swept dorsal neck connecting the secondary hull to the saucer."""
    for y in range(p.neck_y0, p.neck_y1 + 1):
        xc = _interp(NECK_XC_PROFILE, y)
        hc = _interp(NECK_HC_PROFILE, y)
        hz = _interp(NECK_HZ_PROFILE, y)
        for x in range(int(math.floor(xc - hc)), int(math.ceil(xc + hc)) + 1):
            for z in range(-int(math.ceil(hz)), int(math.ceil(hz)) + 1):
                if _superellipse2(x - xc, z, hc, hz, p.neck_power):
                    w.set_block(x, y, z, HULL_SECONDARY)


TORPEDO_X_MIN, TORPEDO_X_MAX = 29, 35
TORPEDO_Z_HALF = 4
# Flat-roofed housing profile rising toward the neck; a solid lintel at
# y=30 frames the two 2x2 forward tube mouths in the x=35 face.
TORPEDO_TOP_Y = {29: 32, 30: 32, 31: 31, 32: 31, 33: 30, 34: 30, 35: 30}
TORPEDO_MOUTH_Z = frozenset({-3, -2, 2, 3})


def _hull_top_y(x: int, z: int) -> int | None:
    """Topmost secondary-hull block y at (x, z), or None outside the hull."""
    rz = _interp(HULL_RZ_PROFILE, x)
    if rz <= 0.0 or abs(z) >= rz:
        return None
    top = HULL_AXIS_Y + rz * math.sqrt(max(0.0, 1.0 - (z / rz) ** 2))
    return int(math.floor(top))


def _add_torpedo(w: World, p: SilhouetteParams) -> None:
    """Raised photon-torpedo bay at the forward base of the dorsal neck.

    The refit launcher sits on the forward secondary-hull top just ahead of
    the neck leading edge and fires forward (+X) through two recessed tubes.
    """
    for x in range(TORPEDO_X_MIN, TORPEDO_X_MAX + 1):
        top = TORPEDO_TOP_Y[x]
        for z in range(-TORPEDO_Z_HALF, TORPEDO_Z_HALF + 1):
            base = _hull_top_y(x, z)
            if base is None:
                continue
            for y in range(base + 1, top + 1):
                # Leave two framed 2x2 tube mouths open in the forward face.
                if x == TORPEDO_X_MAX and y in (28, 29) and z in TORPEDO_MOUTH_Z:
                    continue
                if w.get_block(x, y, z) == "minecraft:air":
                    w.set_block(x, y, z, HULL_SECONDARY)


def _add_pylons(w: World, p: SilhouetteParams) -> None:
    """Two swept-back, outward-rising pylon blades (mirrored about Z = 0)."""
    x_lo = int(math.floor(-100.0))
    x_hi = int(math.ceil(-10.0))
    for y in range(p.pylon_y_min, p.pylon_y_max + 1):
        z_out = min(
            p.pylon_z_out_max,
            p.pylon_z_out_base + p.pylon_z_out_slope * (y - p.pylon_z_out_y0),
        )
        z_in = z_out - p.pylon_band_thickness_z
        for z in range(int(math.floor(z_in)), int(math.ceil(z_out)) + 1):
            if not (z_in - 1e-9 <= z <= z_out + 1e-9):
                continue
            lead = PYLON_LEAD_X0 - PYLON_LEAD_SLOPE * (z - PYLON_LEAD_Z0)
            trail = PYLON_TRAIL_X0 - PYLON_TRAIL_SLOPE * (z - PYLON_TRAIL_Z0)
            if trail < lead:
                continue
            for x in range(max(x_lo, int(math.ceil(lead))), min(x_hi, int(math.floor(trail))) + 1):
                w.set_block(x, y, z, HULL_PYLON)
                w.set_block(x, y, -z, HULL_PYLON)


def _add_secondary_hull(w: World, p: SilhouetteParams) -> None:
    """Engineering hull: teardrop pod with forward deflector face."""
    for x in range(p.hull_x_min, p.hull_x_max + 1):
        rz = _interp(HULL_RZ_PROFILE, x)
        if rz <= 0.0:
            continue
        top = p.hull_axis_y + rz
        bottom = _interp(HULL_BOTTOM_PROFILE, x)
        rz_i = int(math.ceil(rz))
        y_lo = max(Y_MIN, int(math.floor(bottom)))
        y_hi = min(Y_MAX, int(math.floor(top)))
        for y in range(y_lo, y_hi + 1):
            if y >= p.hull_axis_y:
                ry = rz
                dy = (y - p.hull_axis_y) / ry
            else:
                ry = max(p.hull_axis_y - bottom, 1e-6)
                dy = (p.hull_axis_y - y) / ry
            for z in range(-rz_i, rz_i + 1):
                dz = z / rz
                if dy * dy + dz * dz <= 1.0:
                    w.set_block(x, y, z, HULL_SECONDARY)


def _nacelle_section(p: SilhouetteParams, x: int) -> tuple[float, float, float, float]:
    """Return (centre_y, centre_z, half_height, half_width) at X."""
    cy, cz = p.nacelle_y, p.nacelle_z
    hh, hw = p.nacelle_half_height, p.nacelle_half_width

    aft_start = p.nacelle_back_x + p.nacelle_aft_taper_len
    if x < aft_start:
        t = min(1.0, (aft_start - x) / p.nacelle_aft_taper_len)
        scale = 1.0 - p.nacelle_aft_taper * (t**1.3)
        hh *= scale
        hw *= scale
        return cy, cz, hh, hw

    front_start = p.nacelle_front_x - p.nacelle_front_taper_len
    if x > front_start:
        t = min(1.0, (x - front_start) / p.nacelle_front_taper_len)
        # The bow cap is cut from below: the bottom rises, the top stays high
        # and only drops slightly; the planform stays full width until the
        # final rounding.
        bottom = cy - hh + p.nacelle_front_rise * (t**1.8)
        top = cy + hh - p.nacelle_front_top_drop * (t**3)
        cy = 0.5 * (bottom + top)
        hh = 0.5 * (top - bottom)
        if t > 0.65:
            u = (t - 0.65) / 0.35
            hw *= 1.0 - 0.36 * (u**1.3)
    return cy, cz, hh, hw


def _add_nacelles(w: World, p: SilhouetteParams) -> None:
    """Two long warp nacelles with pen-nib aft caps and cut-up bow caps."""
    power = p.nacelle_superellipse
    for x in range(p.nacelle_back_x, p.nacelle_front_x + 1):
        cy, cz, hh, hw = _nacelle_section(p, x)
        if hh <= 0.0 or hw <= 0.0:
            continue
        for y in range(int(math.floor(cy - hh)), int(math.ceil(cy + hh)) + 1):
            dy = abs((y - cy) / hh) ** power
            if dy > 1.0:
                continue
            for zp in range(int(math.ceil(cz - hw)), int(math.ceil(cz + hw)) + 1):
                if dy + abs((zp - cz) / hw) ** power <= 1.0:
                    w.set_block(x, y, zp, HULL_SAUCER)
                    w.set_block(x, y, -zp, HULL_SAUCER)


def _add_saucer(w: World, p: SilhouetteParams) -> None:
    """Primary hull: lenticular disc with domed top, thin rim and sloped hub."""
    cx = p.saucer_cx
    radius = p.saucer_radius
    for x in range(int(math.floor(cx - radius)), int(math.ceil(cx + radius)) + 1):
        for z in range(-int(math.ceil(radius)), int(math.ceil(radius)) + 1):
            r = math.hypot(x - cx, z)
            if r > radius:
                continue
            q = r / radius
            top = _interp(SAUCER_TOP_PROFILE, q)
            bottom = _interp(SAUCER_BOTTOM_PROFILE, q)
            if q > p.saucer_rim_bevel_start:
                b = (q - p.saucer_rim_bevel_start) / (1.0 - p.saucer_rim_bevel_start)
                top -= p.saucer_rim_bevel * b * b
                bottom += p.saucer_rim_bevel * b * b
            for y in range(int(math.ceil(bottom)), int(math.floor(top)) + 1):
                w.set_block(x, y, z, HULL_SAUCER)


def _add_domes(w: World, p: SilhouetteParams) -> None:
    """Bridge dome on top and lower sensor dome under the saucer hub."""
    cx = p.saucer_cx
    # Bridge dome: paraboloid-style cap, base sits in the saucer top.
    span = p.bridge_top_y - p.bridge_base_y
    for y in range(int(math.floor(p.bridge_base_y)), int(math.floor(p.bridge_top_y)) + 1):
        t = max(0.0, min(1.0, (y - p.bridge_base_y) / span))
        r = p.bridge_base_r * ((1.0 - t) ** p.bridge_exponent)
        if r <= 0.0:
            continue
        ri = int(math.ceil(r))
        for x in range(int(cx) - ri, int(cx) + ri + 1):
            for z in range(-ri, ri + 1):
                if (x - cx) ** 2 + z * z <= r * r:
                    w.set_block(x, y, z, HULL_SECONDARY)
    # Lower sensor dome: rounded boss hanging from the saucer hub.
    span = p.lower_dome_base_y - p.lower_dome_tip_y
    for y in range(int(math.floor(p.lower_dome_tip_y)), int(math.floor(p.lower_dome_base_y)) + 1):
        t = max(0.0, (y - p.lower_dome_tip_y) / span)
        r = p.lower_dome_base_r * math.sqrt(min(1.0, t))
        if r <= 0.0:
            continue
        ri = int(math.ceil(r))
        for x in range(int(cx) - ri, int(cx) + ri + 1):
            for z in range(-ri, ri + 1):
                if (x - cx) ** 2 + z * z <= r * r:
                    w.set_block(x, y, z, HULL_SECONDARY)


def build_silhouette_parts(
    params: SilhouetteParams | None = None, *, name: str = "Starblock"
) -> tuple[World, dict[tuple[int, int, int], str]]:
    """Build the M1 silhouette and return it with a per-block part label map.

    Labels match the build order in :func:`build_silhouette` (connectors first,
    outer hulls overwrite), so each solid block is attributed to the part whose
    write is visible.  M2 uses this to detail the right surfaces without
    duplicating M1 geometry.  The returned world is identical to
    :func:`build_silhouette`.
    """
    p = params or DEFAULT
    w = World(name, spawn=(int(p.saucer_cx), 72, 0))
    parts: dict[tuple[int, int, int], str] = {}
    current = ["init"]
    original_set = w.set_block

    def tracked_set(x: int, y: int, z: int, state: str) -> None:
        original_set(x, y, z, state)
        if state == "minecraft:air":
            parts.pop((x, y, z), None)
        else:
            parts[(x, y, z)] = current[0]

    # Override the bound method for the duration of the build only.
    w.set_block = tracked_set  # type: ignore[method-assign]

    # Build connector pieces first, then outer hulls overwrite overlaps so
    # visible surfaces always belong to the intended part.
    for label, builder in (
        ("neck", _add_neck),
        ("pylon", _add_pylons),
        ("hull", _add_secondary_hull),
        ("torpedo", _add_torpedo),
        ("nacelle", _add_nacelles),
        ("saucer", _add_saucer),
        ("domes", _add_domes),
    ):
        current[0] = label
        builder(w, p)

    w.__dict__.pop("set_block", None)
    # Split the two domes into separate labels (bridge sits on the saucer top,
    # lower sensor dome hangs under the hub).
    for key, label in list(parts.items()):
        if label == "domes":
            parts[key] = "bridge" if key[1] >= 60 else "lower_dome"
    return w, parts


def build_silhouette(params: SilhouetteParams | None = None, *, name: str = "Starblock") -> World:
    """Build the M1 primitive-silhouette world and return it."""
    world, _ = build_silhouette_parts(params, name=name)
    return world


def block_stats(world: World) -> dict:
    """Bounding box, block count and per-material breakdown."""
    blocks = world.blocks
    if not blocks:
        return {"blocks": 0, "bbox": None, "by_state": {}}
    xs = [k[0] for k in blocks]
    ys = [k[1] for k in blocks]
    zs = [k[2] for k in blocks]
    by_state: dict[str, int] = {}
    for state in blocks.values():
        by_state[state] = by_state.get(state, 0) + 1
    return {
        "blocks": len(blocks),
        "bbox": {
            "x": [min(xs), max(xs)],
            "y": [min(ys), max(ys)],
            "z": [min(zs), max(zs)],
        },
        "size": {
            "x": max(xs) - min(xs) + 1,
            "y": max(ys) - min(ys) + 1,
            "z": max(zs) - min(zs) + 1,
        },
        "by_state": dict(sorted(by_state.items())),
    }
