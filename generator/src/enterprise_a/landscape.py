"""M7 Home Region landscape generator (5,000 x 5,000 around the ship).

The M5 ship world is written first by :mod:`enterprise_a.starblock` (it owns
the protected 704-chunk apron patch).  This module then writes the surrounding
Home Region chunks into the region files, preserving the M5 chunks untouched.

Generation is deterministic and split in two phases:

1. A vectorised numpy pass builds the integer surface height field, carves the
   river/lakes (max 3 blocks deep) and plans tree positions.
2. Region workers build chunks (terrain + trees + settlement overlay + entity
   and block-entity NBT) and merge them with the existing four overlapping M5
   region files.  There are 100 region files (314 x 314 = 98,596 chunks).
"""

from __future__ import annotations

import io
import multiprocessing as mp
import os
import shutil
import time
from collections import Counter
from pathlib import Path

import nbtlib
import numpy as np
from nbtlib import tag as t

from . import settlements
from .anvil import (
    AIR,
    MIN_Y,
    build_chunk_nbt,
    encode_chunk,
    read_region_file,
    write_region_file,
)
from .m7_layout import (
    APRON,
    BASE_Y,
    CHERRY_GROVE_CENTER,
    CHERRY_GROVE_RADII,
    CHUNK_MAX,
    CHUNK_MIN,
    DESIGN_MAX,
    DESIGN_MIN,
    LAKES,
    MAX_WATER_DEPTH,
    PADS,
    RIM,
    RIVER_POINTS,
    SIZE,
    TRAILS,
    in_design,
)

# Block states used by the landscape (all vanilla 26.4.1 states).
GRASS = "minecraft:grass_block[snowy=false]"
DIRT = "minecraft:dirt"
STONE = "minecraft:stone"
SAND = "minecraft:sand"
GRAVEL = "minecraft:gravel"
WATER = "minecraft:water[level=0]"

WOOD_KIND = ("oak", "birch", "spruce", "dark_oak", "cherry")
LOG_STATE = tuple(f"minecraft:{w}_log[axis=y]" for w in WOOD_KIND)
LEAVES_STATE = tuple(
    f"minecraft:{w}_leaves[distance=1,persistent=true,waterlogged=false]"
    for w in WOOD_KIND
)

TREE_OAK, TREE_BIRCH, TREE_SPRUCE, TREE_DARK_OAK, TREE_CHERRY = range(5)

M7_CHUNKS = 314 * 314
M5_CHUNKS = {
    (cx, cz) for cx in range(-16, 16) for cz in range(-11, 11)
}

# Worker globals (initialised once per process).
_TOP = None
_WATER = None
_TREES = None


# ---------------------------------------------------------------------------
# Deterministic value noise (fully vectorised; no SciPy dependency)
# ---------------------------------------------------------------------------
def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _hash_u32(ix, iz, seed: int):
    with np.errstate(over="ignore"):
        ix = np.asarray(ix, dtype=np.uint32)
        iz = np.asarray(iz, dtype=np.uint32)
        n = ix * np.uint32(374761393) + iz * np.uint32(668265263)
        n = n + np.uint32((seed * 362437) & 0xFFFFFFFF)
        n = n ^ (n >> np.uint32(13))
        n = n * np.uint32(1274126177)
        n = n ^ (n >> np.uint32(16))
    return n


def _value_noise(x, z, cell: float, seed: int):
    """Smooth 2D value noise in [-1, 1]; x/z may broadcast to any shape."""
    gx = np.asarray(x, dtype=np.float32) / np.float32(cell)
    gz = np.asarray(z, dtype=np.float32) / np.float32(cell)
    ix = np.floor(gx)
    iz = np.floor(gz)
    fx = gx - ix
    fz = gz - iz
    fx = fx * fx * (3.0 - 2.0 * fx)
    fz = fz * fz * (3.0 - 2.0 * fz)
    ix = ix.astype(np.int64)
    iz = iz.astype(np.int64)
    n00 = _hash_u32(ix, iz, seed).astype(np.float32)
    n10 = _hash_u32(ix + 1, iz, seed).astype(np.float32)
    n01 = _hash_u32(ix, iz + 1, seed).astype(np.float32)
    n11 = _hash_u32(ix + 1, iz + 1, seed).astype(np.float32)
    scale = np.float32(2.0 / 4294967296.0)
    n00 = n00 * scale - 1.0
    n10 = n10 * scale - 1.0
    n01 = n01 * scale - 1.0
    n11 = n11 * scale - 1.0
    top = n00 + (n10 - n00) * fx
    bot = n01 + (n11 - n01) * fx
    return top + (bot - top) * fz


def _fbm(x, z, octaves, seed: int):
    total = 0.0
    norm = 0.0
    for i, (cell, weight) in enumerate(octaves):
        total = total + weight * _value_noise(x, z, cell, seed + i * 101)
        norm += weight
    return total / norm


def _distance_to_segments(x, z, points):
    """Minimum Euclidean distance from arrays x/z to a polyline."""
    best = None
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        dx = x1 - x0
        dz = z1 - z0
        length_sq = dx * dx + dz * dz
        if length_sq == 0:
            d2 = (x - x0) ** 2 + (z - z0) ** 2
        else:
            u = ((x - x0) * dx + (z - z0) * dz) / float(length_sq)
            u = np.clip(u, 0.0, 1.0)
            px = x0 + u * dx
            pz = z0 + u * dz
            d2 = (x - px) ** 2 + (z - pz) ** 2
        best = d2 if best is None else np.minimum(best, d2)
    return np.sqrt(best)


# ---------------------------------------------------------------------------
# Terrain fields
# ---------------------------------------------------------------------------
def _slice_bounds(x0, x1, z0, z1, margin=0):
    x0 = max(DESIGN_MIN, int(np.floor(x0 - margin)))
    x1 = min(DESIGN_MAX, int(np.ceil(x1 + margin)))
    z0 = max(DESIGN_MIN, int(np.floor(z0 - margin)))
    z1 = min(DESIGN_MAX, int(np.ceil(z1 + margin)))
    return x0, x1, z0, z1


def _apply_flatten_rect(scale, rect, blend):
    x0, x1, z0, z1 = rect
    sx0, sx1, sz0, sz1 = _slice_bounds(x0, x1, z0, z1, blend + 1)
    xs = np.arange(sx0, sx1 + 1, dtype=np.float32)[None, :]
    zs = np.arange(sz0, sz1 + 1, dtype=np.float32)[:, None]
    dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0.0)
    dz = np.maximum(np.maximum(z0 - zs, zs - z1), 0.0)
    dist = np.sqrt(dx * dx + dz * dz)
    factor = _smoothstep(dist / float(blend))
    sl = scale[sz0 - DESIGN_MIN : sz1 - DESIGN_MIN + 1, sx0 - DESIGN_MIN : sx1 - DESIGN_MIN + 1]
    sl *= factor


def _apply_flatten_polyline(scale, points, half_width, blend):
    xs_all = [p[0] for p in points]
    zs_all = [p[1] for p in points]
    margin = blend + half_width + 2
    x0, x1, z0, z1 = _slice_bounds(min(xs_all), max(xs_all), min(zs_all), max(zs_all), margin)
    xs = np.arange(x0, x1 + 1, dtype=np.float32)[None, :]
    zs = np.arange(z0, z1 + 1, dtype=np.float32)[:, None]
    dist = _distance_to_segments(xs, zs, points)
    factor = _smoothstep((dist - half_width) / float(blend))
    sl = scale[z0 - DESIGN_MIN : z1 - DESIGN_MIN + 1, x0 - DESIGN_MIN : x1 - DESIGN_MIN + 1]
    sl *= factor


def _river_halfwidth(x):
    return (
        12.5
        + 1.8 * np.sin(x / 170.0 + 0.4)
        + 1.2 * np.sin(x / 67.0 + 1.7)
    )


def _apply_river(height, water_depth, xs, zs):
    z_min = min(p[1] for p in RIVER_POINTS) - 80
    z_max = max(p[1] for p in RIVER_POINTS) + 80
    z0 = max(DESIGN_MIN, z_min)
    z1 = min(DESIGN_MAX, z_max)
    xs_grid = xs[None, :]
    zs_grid = np.arange(z0, z1 + 1, dtype=np.float32)[:, None]
    dist = _distance_to_segments(xs_grid, zs_grid, RIVER_POINTS)
    hw = _river_halfwidth(xs_grid)
    hw = np.broadcast_to(hw, dist.shape)
    sl = slice(z0 - DESIGN_MIN, z1 - DESIGN_MIN + 1)
    # Valley: raise land gently away from the water to the base level.
    factor = _smoothstep((dist - hw * 0.85) / 48.0)
    height[sl, :] *= factor
    inside = dist < hw
    if np.any(inside):
        u = dist / np.maximum(hw, 0.001)
        depth = np.clip(np.ceil((1.0 - u) * MAX_WATER_DEPTH), 1, MAX_WATER_DEPTH)
        depth = depth.astype(np.uint8)
        wd = water_depth[sl, :]
        wd[inside] = np.maximum(wd[inside], depth[inside])


def _apply_lakes(height, water_depth, xs, zs):
    for cx, cz, rx, rz in LAKES:
        x0, x1, z0, z1 = _slice_bounds(cx - rx, cx + rx, cz - rz, cz + rz, 90)
        xs_grid = np.arange(x0, x1 + 1, dtype=np.float32)[None, :]
        zs_grid = np.arange(z0, z1 + 1, dtype=np.float32)[:, None]
        dx = (xs_grid - cx) / float(rx)
        dz = (zs_grid - cz) / float(rz)
        r = np.sqrt(dx * dx + dz * dz)
        # Irregular shoreline from low-frequency noise.
        wobble = _value_noise(xs_grid, zs_grid, 57.0, 811 + int(cx))
        r_eff = r / (1.0 + 0.11 * wobble)
        # Distance outside the shore in approximate blocks.
        shore_dist = (r_eff - 1.0) * float(min(rx, rz))
        factor = _smoothstep(shore_dist / 55.0)
        sl = slice(z0 - DESIGN_MIN, z1 - DESIGN_MIN + 1)
        sx = slice(x0 - DESIGN_MIN, x1 - DESIGN_MIN + 1)
        height[sl, sx] *= factor
        inside = r_eff < 1.0
        if np.any(inside):
            depth = np.clip(
                np.ceil((1.0 - r_eff) * (MAX_WATER_DEPTH + 0.4)),
                1,
                MAX_WATER_DEPTH,
            ).astype(np.uint8)
            wd = water_depth[sl, sx]
            wd[inside] = np.maximum(wd[inside], depth[inside])


def generate_fields():
    """Build the deterministic M7 height/water arrays (design-area indexed)."""
    xs = np.arange(DESIGN_MIN, DESIGN_MAX + 1, dtype=np.float32)
    zs = np.arange(DESIGN_MIN, DESIGN_MAX + 1, dtype=np.float32)
    xg = xs[None, :]
    zg = zs[:, None]

    broad = _fbm(xg, zg, ((768.0, 1.0), (384.0, 0.6), (192.0, 0.4)), 101)
    hills = _fbm(
        xg,
        zg,
        ((256.0, 1.0), (128.0, 0.6), (64.0, 0.35), (32.0, 0.15)),
        202,
    )
    elev = np.maximum(0.0, hills * 1.25 + broad * 0.40) * 5.6
    elev += (broad * 0.5 + 0.5) * 1.35
    elev = np.clip(elev, 0.0, 8.5).astype(np.float32)

    # Taper at the 5,000-boundary and open meadow around the ship apron.
    edge_dist = np.minimum(
        np.minimum(xg - DESIGN_MIN, DESIGN_MAX - xg),
        np.minimum(zg - DESIGN_MIN, DESIGN_MAX - zg),
    )
    edge_fade = _smoothstep((edge_dist - 16.0) / 430.0)
    apron_x0, apron_x1, apron_z0, apron_z1 = APRON
    adx = np.maximum(np.maximum(apron_x0 - xg, xg - apron_x1), 0.0)
    adz = np.maximum(np.maximum(apron_z0 - zg, zg - apron_z1), 0.0)
    apron_dist = np.sqrt(adx * adx + adz * adz)
    apron_fade = _smoothstep((apron_dist - 8.0) / 96.0)
    elev *= edge_fade * apron_fade
    elev[:RIM, :] = 0.0
    elev[-RIM:, :] = 0.0
    elev[:, :RIM] = 0.0
    elev[:, -RIM:] = 0.0

    # Flatten settlement pads and trails to the base surface.
    scale = np.ones((SIZE, SIZE), dtype=np.float32)
    for pad in PADS:
        _apply_flatten_rect(scale, pad, 24.0)
    for trail in TRAILS:
        _apply_flatten_polyline(scale, trail, 1.8, 12.0)
    # Apply the flattened pads and trails to the elevation everywhere (the
    # river/lake passes below only reshape their own valley slices).
    elev *= scale

    water_depth = np.zeros((SIZE, SIZE), dtype=np.uint8)
    _apply_river(elev, water_depth, xs, zs)
    _apply_lakes(elev, water_depth, xs, zs)

    # Keep water away from the settlement pads (which are deliberately far
    # from the river/lakes and bridge crossing).
    for pad in PADS:
        x0, x1, z0, z1 = pad
        water_depth[
            z0 - DESIGN_MIN : z1 - DESIGN_MIN + 1,
            x0 - DESIGN_MIN : x1 - DESIGN_MIN + 1,
        ] = 0
        elev[
            z0 - DESIGN_MIN : z1 - DESIGN_MIN + 1,
            x0 - DESIGN_MIN : x1 - DESIGN_MIN + 1,
        ] = 0.0

    land_top = BASE_Y + np.rint(elev).astype(np.int8)
    top_y = land_top.copy()
    water_rows = water_depth > 0
    top_y[water_rows] = (BASE_Y - water_depth.astype(np.int16))[water_rows].astype(np.int8)
    # Rim stays exact base terrain.
    top_y[:RIM, :] = BASE_Y
    top_y[-RIM:, :] = BASE_Y
    top_y[:, :RIM] = BASE_Y
    top_y[:, -RIM:] = BASE_Y
    water_depth[:RIM, :] = 0
    water_depth[-RIM:, :] = 0
    water_depth[:, :RIM] = 0
    water_depth[:, -RIM:] = 0
    return top_y, water_depth


# ---------------------------------------------------------------------------
# Tree planning
# ---------------------------------------------------------------------------
def plan_trees(top_y, water_depth):
    """Return deterministic tree records (x, z, type, height, seed, y0)."""
    spacing = 4
    i_min = DESIGN_MIN // spacing
    i_max = DESIGN_MAX // spacing
    ii = np.arange(i_min, i_max + 1, dtype=np.int64)
    jj = np.arange(i_min, i_max + 1, dtype=np.int64)
    I = ii[None, :]
    J = jj[:, None]
    shape = (len(jj), len(ii))

    def hash_cells(seed):
        h = _hash_u32(I + spacing * 4096, J + spacing * 8192, seed)
        return np.broadcast_to(h, shape)

    def rand01(seed):
        return hash_cells(seed).astype(np.float32) * np.float32(1.0 / 4294967296.0)

    x0 = (I * spacing).astype(np.float32)
    z0 = (J * spacing).astype(np.float32)
    jx = (hash_cells(901) % np.uint32(4)).astype(np.float32)
    jz = (hash_cells(902) % np.uint32(4)).astype(np.float32)
    x = x0 + jx
    z = z0 + jz
    x = np.broadcast_to(x, shape)
    z = np.broadcast_to(z, shape)
    # Keep exact integer positions.
    xi = x.astype(np.int32)
    zi = z.astype(np.int32)

    forest_n = _fbm(
        xi.astype(np.float32),
        zi.astype(np.float32),
        ((300.0, 1.0), (150.0, 0.55), (75.0, 0.3)),
        303,
    )
    forest = _smoothstep((forest_n - 0.01) / 0.24)
    prob = 0.032 + 0.168 * forest

    # Open meadow around the apron.
    adx = np.maximum(np.maximum(APRON[0] - xi, xi - APRON[1]), 0.0)
    adz = np.maximum(np.maximum(APRON[2] - zi, zi - APRON[3]), 0.0)
    apron_dist = np.sqrt(adx * adx + adz * adz)
    open_factor = _smoothstep((apron_dist - 24.0) / 230.0)
    prob *= open_factor

    # Fade trees out toward the outer plains band.
    edge_dist = np.minimum(
        np.minimum(xi - DESIGN_MIN, DESIGN_MAX - xi),
        np.minimum(zi - DESIGN_MIN, DESIGN_MAX - zi),
    ).astype(np.float32)
    edge_factor = _smoothstep((edge_dist - 18.0) / 430.0)
    prob *= edge_factor

    # Cherry grove accent.
    ccx, ccz = CHERRY_GROVE_CENTER
    crx, crz = CHERRY_GROVE_RADII
    cherry_r = np.sqrt(((xi - ccx) / float(crx)) ** 2 + ((zi - ccz) / float(crz)) ** 2)
    cherry_mask = cherry_r < 1.0
    prob = np.where(cherry_mask, np.maximum(prob, 0.24), prob)

    present = rand01(903) < prob.astype(np.float32)

    # Exclusion zones: pads, trails, apron neighbourhood and water.
    in_region = (xi >= DESIGN_MIN + RIM) & (xi <= DESIGN_MAX - RIM)
    in_region &= (zi >= DESIGN_MIN + RIM) & (zi <= DESIGN_MAX - RIM)
    present &= in_region
    for pad in PADS:
        x0p, x1p, z0p, z1p = pad
        present &= ~(
            (xi >= x0p - 5)
            & (xi <= x1p + 5)
            & (zi >= z0p - 5)
            & (zi <= z1p + 5)
        )
    trail_d = np.full(shape, 9999.0, dtype=np.float32)
    for trail in TRAILS:
        d = _distance_to_segments(xi.astype(np.float32), zi.astype(np.float32), trail)
        trail_d = np.minimum(trail_d, d)
    present &= trail_d > 4.5
    # Apron and a small safety ring.
    present &= ~(
        (xi >= APRON[0] - 16)
        & (xi <= APRON[1] + 16)
        & (zi >= APRON[2] - 16)
        & (zi <= APRON[3] + 16)
    )
    present &= apron_dist >= 20.0

    # Height/water lookup.
    present &= water_depth[zi - DESIGN_MIN, xi - DESIGN_MIN] == 0

    # Re-select coordinate arrays after water filter.
    sx = xi[present]
    sz = zi[present]
    idx_x = sx - DESIGN_MIN
    idx_z = sz - DESIGN_MIN
    ground = top_y[idx_z, idx_x].astype(np.int16)

    # Tree type: broad noise bands plus scattered birch, overridden by cherry.
    type_noise = _value_noise(sx.astype(np.float32), sz.astype(np.float32), 360.0, 505)
    ttype = np.zeros(sx.shape, dtype=np.uint8)
    ttype[(type_noise > 0.04) & (type_noise <= 0.26)] = TREE_BIRCH
    ttype[type_noise > 0.26] = TREE_SPRUCE
    ttype[type_noise < -0.20] = TREE_DARK_OAK
    # Scatter a few birch among oak to keep the mixed forest varied.
    scatter = rand01(904)[present]
    ttype[(ttype == TREE_OAK) & (scatter < 0.18)] = TREE_BIRCH
    ttype[(ttype == TREE_SPRUCE) & (scatter > 0.82)] = TREE_BIRCH
    in_cherry = cherry_mask[present]
    ttype[in_cherry] = TREE_CHERRY

    r_h = rand01(905)[present]
    r_s = rand01(906)[present]
    heights = np.empty(sx.shape, dtype=np.uint8)
    base_h = np.where(ttype == TREE_BIRCH, 6, 5)
    heights[:] = base_h.astype(np.uint8) + (r_h * 3.0).astype(np.uint8)
    spruce = ttype == TREE_SPRUCE
    heights[spruce] = (8 + (r_h[spruce] * 4.0).astype(np.uint8)).astype(np.uint8)
    cherry = ttype == TREE_CHERRY
    heights[cherry] = (5 + (r_h[cherry] * 3.0).astype(np.uint8)).astype(np.uint8)

    seeds = (r_s * 256.0).astype(np.uint8)
    return {
        "x": sx.astype(np.int16),
        "z": sz.astype(np.int16),
        "type": ttype.astype(np.uint8),
        "height": heights.astype(np.uint8),
        "seed": seeds,
        "base_y": ground.astype(np.int8),
    }


# ---------------------------------------------------------------------------
# Tree emission
# ---------------------------------------------------------------------------
def _tree_blocks(record):
    """Yield ((x, y, z), state) blocks for one tree."""
    wx, wz, ttype, height, seed, base_y = record
    y0 = int(base_y) + 1
    h = int(height)
    log = LOG_STATE[int(ttype)]
    leaf = LEAVES_STATE[int(ttype)]
    rng = int(seed)

    # Trunk.
    for y in range(y0, y0 + h):
        yield (int(wx), y, int(wz)), log

    top = y0 + h - 1
    if ttype == TREE_OAK:
        for y, r in ((top - 1, 2), (top, 2), (top + 1, 1), (top + 2, 0)):
            rr = r * r + (1 if r >= 2 else 0)
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= rr and not (dx == 0 and dz == 0 and y <= top):
                        yield (int(wx) + dx, y, int(wz) + dz), leaf
    elif ttype == TREE_BIRCH:
        for y, r in ((top - 2, 1), (top - 1, 2), (top, 1), (top + 1, 0)):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if abs(dx) + abs(dz) <= r + (1 if r == 2 and (rng & 1) else 0):
                        if not (dx == 0 and dz == 0 and y <= top):
                            yield (int(wx) + dx, y, int(wz) + dz), leaf
    elif ttype == TREE_SPRUCE:
        for y in range(y0 + 2, top + 3):
            d = top + 1 - y
            if d <= 0:
                r = 0
            elif d <= 2:
                r = 1
            else:
                r = 2
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= r * r + 1:
                        if not (dx == 0 and dz == 0 and y <= top):
                            yield (int(wx) + dx, y, int(wz) + dz), leaf
    elif ttype == TREE_DARK_OAK:
        for y, r in ((top - 1, 3), (top, 3), (top + 1, 2)):
            limit = r * r + (2 if r >= 3 else 1)
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= limit:
                        if not (dx == 0 and dz == 0 and y <= top):
                            yield (int(wx) + dx, y, int(wz) + dz), leaf
    elif ttype == TREE_CHERRY:
        for y, r in ((top - 1, 3), (top, 3), (top + 1, 2), (top + 2, 1)):
            limit = r * r + (2 if r >= 3 else 1)
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= limit:
                        if not (dx == 0 and dz == 0 and y <= top):
                            yield (int(wx) + dx, y, int(wz) + dz), leaf


# ---------------------------------------------------------------------------
# Chunk construction and region workers
# ---------------------------------------------------------------------------
def _worker_init(top_path, water_path, trees_path):
    global _TOP, _WATER, _TREES
    _TOP = np.load(top_path, mmap_mode="r")
    _WATER = np.load(water_path, mmap_mode="r")
    _TREES = np.load(trees_path)


def _bucket_trees(trees, x0, x1, z0, z1):
    """Group trees intersecting the expanded region bbox by chunk."""
    tx = trees["x"]
    tz = trees["z"]
    mask = (tx >= x0 - 5) & (tx <= x1 + 5) & (tz >= z0 - 5) & (tz <= z1 + 5)
    idx = np.nonzero(mask)[0]
    by_chunk = {}
    for i in idx:
        wx = int(tx[i])
        wz = int(tz[i])
        rec = (
            wx,
            wz,
            int(trees["type"][i]),
            int(trees["height"][i]),
            int(trees["seed"][i]),
            int(trees["base_y"][i]),
        )
        cx0 = (wx - 4) >> 4
        cx1 = (wx + 4) >> 4
        cz0 = (wz - 4) >> 4
        cz1 = (wz + 4) >> 4
        for ccx in range(cx0, cx1 + 1):
            for ccz in range(cz0, cz1 + 1):
                by_chunk.setdefault((ccx, ccz), []).append(rec)
    return by_chunk


def _build_landscape_chunk(cx, cz, tree_list, overlay_blocks, overlay_bes, overlay_ents):
    blocks = {}
    base_x = cx * 16
    base_z = cz * 16
    for lx in range(16):
        wx = base_x + lx
        for lz in range(16):
            wz = base_z + lz
            if not in_design(wx, wz):
                # Flat rim matching the vanilla flat generator exactly.
                blocks[(lx, -24, lz)] = STONE
                blocks[(lx, -23, lz)] = DIRT
                blocks[(lx, -22, lz)] = DIRT
                blocks[(lx, -21, lz)] = DIRT
                blocks[(lx, -20, lz)] = GRASS
                continue
            iz = wz - DESIGN_MIN
            ix = wx - DESIGN_MIN
            depth = int(_WATER[iz, ix])
            if depth:
                bed = BASE_Y - depth
                for y in range(-24, bed):
                    blocks[(lx, y, lz)] = STONE
                blocks[(lx, bed, lz)] = SAND
                for y in range(bed + 1, BASE_Y + 1):
                    blocks[(lx, y, lz)] = WATER
            else:
                top = int(_TOP[iz, ix])
                blocks[(lx, top, lz)] = GRASS
                blocks[(lx, top - 1, lz)] = DIRT
                blocks[(lx, top - 2, lz)] = DIRT
                blocks[(lx, top - 3, lz)] = DIRT
                for y in range(-24, top - 3):
                    blocks[(lx, y, lz)] = STONE

    for rec in tree_list:
        wx, wz, *_ = rec
        for (bx, by, bz), state in _tree_blocks(rec):
            if (bx >> 4) == cx and (bz >> 4) == cz:
                lx = bx & 15
                lz = bz & 15
                cur = blocks.get((lx, by, lz))
                # Never let leaves overwrite an existing log from a nearby tree
                # or an earlier overlay block (overlay is applied afterwards).
                if cur is not None and "log" in cur and "leaves" in state:
                    continue
                blocks[(lx, by, lz)] = state

    for (lx, by, lz), state in overlay_blocks.items():
        if state == AIR:
            blocks.pop((lx, by, lz), None)
        else:
            blocks[(lx, by, lz)] = state

    nbt = build_chunk_nbt(
        cx,
        cz,
        blocks,
        block_entities=overlay_bes if overlay_bes else None,
        entities=overlay_ents if overlay_ents else None,
    )
    return encode_chunk(nbt)


def _pack_tag_list(items) -> bytes:
    if not items:
        return b""
    buf = io.BytesIO()
    nbtlib.File(t.Compound({"v": t.List[t.Compound](list(items))})).write(buf)
    return buf.getvalue()


def _unpack_tag_list(data: bytes):
    if not data:
        return []
    parsed = nbtlib.File.parse(io.BytesIO(data), byteorder="big")
    return list(parsed["v"])


def _write_region_task(task):
    rx, rz, top_path, water_path, trees_path, out_path, existing_path, overlay_payload, m5_set = task
    global _TOP, _WATER, _TREES
    if _TOP is None:
        _worker_init(top_path, water_path, trees_path)
    trees = _TREES
    x0 = rx * 32 * 16
    z0 = rz * 32 * 16
    x1 = x0 + 32 * 16 - 1
    z1 = z0 + 32 * 16 - 1
    by_chunk = _bucket_trees(trees, x0, x1, z0, z1)

    chunks = {}
    if existing_path and os.path.exists(existing_path):
        chunks.update(read_region_file(existing_path))

    overlay_blocks_by_chunk = overlay_payload.get("blocks", {})
    overlay_bes_by_chunk = overlay_payload.get("bes", {})
    overlay_ents_by_chunk = overlay_payload.get("ents", {})

    written = 0
    for lx in range(32):
        # Global chunk cx for region coordinate lx.
        gx = rx * 32 + lx
        if gx < CHUNK_MIN or gx > CHUNK_MAX:
            continue
        for lz in range(32):
            gz = rz * 32 + lz
            if gz < CHUNK_MIN or gz > CHUNK_MAX:
                continue
            if (gx, gz) in m5_set:
                continue
            key = (gx, gz)
            raw = _build_landscape_chunk(
                gx,
                gz,
                by_chunk.get(key, ()),
                overlay_blocks_by_chunk.get(key, {}),
                _unpack_tag_list(overlay_bes_by_chunk.get(key, b"")),
                _unpack_tag_list(overlay_ents_by_chunk.get(key, b"")),
            )
            chunks[(lx, lz)] = raw
            written += 1
    write_region_file(out_path, chunks)
    return rx, rz, written


def _overlay_to_local(overlay):
    """Convert world-coordinate chunk overlay into per-chunk local coords."""
    blocks_by_chunk = {}
    for (wx, y, wz), state in overlay.blocks.items():
        cx, cz = wx >> 4, wz >> 4
        blocks_by_chunk.setdefault((cx, cz), {})[(wx & 15, y, wz & 15)] = state
    bes_by_chunk = {key: _pack_tag_list(vals) for key, vals in overlay.bes.items()}
    ents_by_chunk = {key: _pack_tag_list(vals) for key, vals in overlay.ents.items()}
    return {"blocks": blocks_by_chunk, "bes": bes_by_chunk, "ents": ents_by_chunk}


def apply_landscape(world_dir: str, *, workers: int | None = None, quiet: bool = False) -> dict:
    """Overlay the M7 Home Region onto an already-written M5 world."""
    started = time.perf_counter()
    world_path = Path(world_dir)
    region_dir = world_path / "dimensions" / "minecraft" / "overworld" / "region"
    cache_dir = world_path.parent / "_m7_cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    if not quiet:
        print("M7: generating height/water fields...", flush=True)
    top_y, water_depth = generate_fields()
    if not quiet:
        print("M7: planning trees...", flush=True)
    trees = plan_trees(top_y, water_depth)
    tree_count = int(len(trees["x"]))
    type_counts = Counter(int(v) for v in trees["type"])
    if not quiet:
        print(f"M7: {tree_count} trees planned ({dict(type_counts)})", flush=True)
        print("M7: building settlements...", flush=True)
    overlay = settlements.build_overlay()
    overlay_payload = _overlay_to_local(overlay)

    top_path = str(cache_dir / "top_y.npy")
    water_path = str(cache_dir / "water_depth.npy")
    trees_path = str(cache_dir / "trees.npz")
    np.save(top_path, top_y)
    np.save(water_path, water_depth)
    np.savez(trees_path, **trees)

    tasks = []
    for rx in range(CHUNK_MIN >> 5, (CHUNK_MAX >> 5) + 1):
        for rz in range(CHUNK_MIN >> 5, (CHUNK_MAX >> 5) + 1):
            out_path = str(region_dir / f"r.{rx}.{rz}.mca")
            existing = out_path if os.path.exists(out_path) else None
            task_overlay = {
                "blocks": {
                    k: v
                    for k, v in overlay_payload["blocks"].items()
                    if (k[0] >> 5) == rx and (k[1] >> 5) == rz
                },
                "bes": {
                    k: v
                    for k, v in overlay_payload["bes"].items()
                    if (k[0] >> 5) == rx and (k[1] >> 5) == rz
                },
                "ents": {
                    k: v
                    for k, v in overlay_payload["ents"].items()
                    if (k[0] >> 5) == rx and (k[1] >> 5) == rz
                },
            }
            tasks.append(
                (
                    rx,
                    rz,
                    top_path,
                    water_path,
                    trees_path,
                    out_path,
                    existing,
                    task_overlay,
                    M5_CHUNKS,
                )
            )

    if workers is None:
        workers = min(16, max(1, (os.cpu_count() or 4) - 2))
    elif workers <= 0:
        workers = min(16, max(1, (os.cpu_count() or 4) - 2))

    chunks_written = 0
    if workers == 1:
        _worker_init(top_path, water_path, trees_path)
        for task in tasks:
            _, _, count = _write_region_task(task)
            chunks_written += count
    else:
        ctx = mp.get_context("spawn")
        with ctx.Pool(processes=workers, initializer=_worker_init, initargs=(top_path, water_path, trees_path)) as pool:
            for _, _, count in pool.imap_unordered(_write_region_task, tasks):
                chunks_written += count
    elapsed = time.perf_counter() - started
    summary = {
        "m7_chunks": chunks_written,
        "m7_regions": len(tasks),
        "m7_trees": tree_count,
        "m7_tree_types": {WOOD_KIND[k]: v for k, v in sorted(type_counts.items())},
        "m7_overlay_blocks": len(overlay.blocks),
        "m7_entities": overlay.entity_counts,
        "m7_block_entities": len(overlay.bes_flat),
        "m7_seconds": round(elapsed, 2),
    }
    if not quiet:
        print(f"M7: wrote {chunks_written} chunks in {elapsed:.1f}s", flush=True)
    # Cache arrays are no longer needed; keep build directory tidy.
    shutil.rmtree(cache_dir, ignore_errors=True)
    return summary


def main(argv=None) -> int:
    import argparse
    import json

    default_out = Path(__file__).resolve().parents[3] / "build" / "starblock"
    parser = argparse.ArgumentParser(description="Overlay the M7 Home Region on an M5 world")
    parser.add_argument("--out", default=str(default_out))
    parser.add_argument("--workers", type=int, default=0)
    args = parser.parse_args(argv)
    summary = apply_landscape(args.out, workers=args.workers or None)
    print("M7 summary:", json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
