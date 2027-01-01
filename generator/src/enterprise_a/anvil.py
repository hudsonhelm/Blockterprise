"""Anvil region/chunk serialisation for Minecraft Java 26.4.1 (DataVersion 5141).

Only the pieces needed to write a custom world directly are implemented:
sections with paletted block states (string or compound palette entries, compact
bit-packed data), empty block entities/ticks, computed heightmaps, and .mca
region files.  Look at real server-generated worlds for reference; see
docs/version-notes.md.
"""

from __future__ import annotations

import io
import math
import os
import struct
import time
import zlib
from typing import Iterable, Mapping

import nbtlib
from nbtlib import tag as t

DATA_VERSION = 5141
MIN_Y = -64
MAX_Y = 319
SECTION_COUNT = 24  # sections Y=-4..19 cover MIN_Y..MAX_Y inclusive
AIR = "minecraft:air"
BIOME = "minecraft:plains"

# Heightmap packing: 256 entries x 9 bits, 7 entries per long, 37 longs.
# (Values sit low-first in each long; the top bit of each long is unused.)
_HEIGHTMAP_BITS = 9
_HEIGHTMAP_PER_LONG = 7
_HEIGHTMAP_LONGS = 37


def split_state(state: str) -> tuple[str, dict[str, str]]:
    """Split ``minecraft:oak_stairs[facing=east]`` into name and properties."""
    if "[" not in state:
        return state.strip(), {}
    name, rest = state.split("[", 1)
    if not rest.endswith("]"):
        raise ValueError(f"Malformed block state: {state!r}")
    props: dict[str, str] = {}
    for part in rest[:-1].split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"Malformed block state property in: {state!r}")
        key, value = part.split("=", 1)
        props[key.strip()] = value.strip()
    return name.strip(), props


def _signed64(value: int) -> int:
    value &= 0xFFFFFFFFFFFFFFFF
    return value - (1 << 64) if value >= (1 << 63) else value


def pack_bits(values: Iterable[int], bits: int) -> list[int]:
    """Pack integer values into fixed-width slots inside 64-bit longs.

    Vanilla's ``SimpleBitStorage`` divides 64 by ``bits`` and stores that many
    values per long, low-first; values do **not** straddle long boundaries and
    the unused high bits of each long stay zero.  For 5-bit block states this
    means 12 values per long and 342 longs for 4096 entries (not 320).  Bits
    that divide 64 (4, 8, 16) happen to look like a continuous stream.
    """
    if not 1 <= bits <= 64:
        raise ValueError(f"bits must be 1..64, got {bits}")
    values = list(values)
    per_long = 64 // bits
    mask = (1 << bits) - 1
    out: list[int] = []
    for start in range(0, len(values), per_long):
        packed = 0
        for slot, value in enumerate(values[start : start + per_long]):
            packed |= (int(value) & mask) << (slot * bits)
        out.append(_signed64(packed))
    return out


def unpack_bits(longs: Iterable[int], bits: int, count: int) -> list[int]:
    """Inverse of :func:`pack_bits` (used by tests and validation tools)."""
    per_long = 64 // bits
    mask = (1 << bits) - 1
    out: list[int] = []
    for raw in longs:
        word = int(raw) & 0xFFFFFFFFFFFFFFFF
        for slot in range(per_long):
            if len(out) >= count:
                break
            out.append((word >> (slot * bits)) & mask)
        if len(out) >= count:
            break
    if len(out) != count:
        raise ValueError(f"expected {count} values, decoded {len(out)}")
    return out


def palette_entry(state: str, use_compounds: bool) -> t.Base:
    """Encode one palette entry in the 26.4.1 format.

    Vanilla writes plain states as bare strings when every entry in the palette
    is property-free.  If any entry carries properties the palette becomes a
    list of compounds: simple states are encoded as ``{"": "<name>"}`` and
    property-bearing states as ``{id: "<name>", properties: {...}}``.
    """
    name, props = split_state(state)
    if not use_compounds:
        if props:
            raise ValueError("props present but use_compounds=False")
        return t.String(name)
    if not props:
        return t.Compound({"": t.String(name)})
    return t.Compound(
        {
            "id": t.String(name),
            "properties": t.Compound({k: t.String(v) for k, v in sorted(props.items())}),
        }
    )


def _encode_heightmap(values: list[int]) -> t.LongArray:
    if len(values) != 256:
        raise ValueError("heightmap needs 256 values")
    mask = (1 << _HEIGHTMAP_BITS) - 1
    longs: list[int] = []
    for start in range(0, 256, _HEIGHTMAP_PER_LONG):
        packed = 0
        for slot, value in enumerate(values[start : start + _HEIGHTMAP_PER_LONG]):
            packed |= (int(value) & mask) << (slot * _HEIGHTMAP_BITS)
        longs.append(_signed64(packed))
    assert len(longs) == _HEIGHTMAP_LONGS
    return t.LongArray(longs)


def compute_heightmaps(blocks: Mapping[tuple[int, int, int], str]) -> t.Compound:
    """Compute the four vanilla heightmaps for one chunk from its blocks.

    Values are ``highest_y + 1 - MIN_Y`` (0 = empty column), indexed z*16 + x.
    All four maps are filled with the highest non-air block for now; the ship
    generator can refine the solid/fluid classification later.
    """
    cols = [0] * 256
    for (lx, y, lz), state in blocks.items():
        if state in (AIR, "minecraft:cave_air", "minecraft:void_air"):
            continue
        value = y - MIN_Y + 1
        if value > cols[lz * 16 + lx]:
            cols[lz * 16 + lx] = value
    return t.Compound(
        {
            "WORLD_SURFACE": _encode_heightmap(cols),
            "MOTION_BLOCKING": _encode_heightmap(cols),
            "MOTION_BLOCKING_NO_LEAVES": _encode_heightmap(cols),
            "OCEAN_FLOOR": _encode_heightmap(cols),
        }
    )


def make_block_states(entries: Mapping[tuple[int, int, int], str]) -> t.Compound:
    """Encode section-local (x, y, z) -> state entries as ``block_states``."""
    entries = {key: state for key, state in entries.items() if state != AIR}
    if not entries:
        return t.Compound({"palette": t.List[t.String]([t.String(AIR)])})
    states = sorted(set(entries.values()) | {AIR})
    # Keep air as index 0, sort the rest for deterministic output.
    palette_states = [AIR] + [s for s in states if s != AIR]
    index_of = {s: i for i, s in enumerate(palette_states)}
    parsed = [split_state(s) for s in palette_states]
    use_compounds = any(props for _, props in parsed)
    if use_compounds:
        palette_tag: t.List = t.List[t.Compound](
            [palette_entry(s, True) for s in palette_states]
        )
    else:
        palette_tag = t.List[t.String]([t.String(s) for s in palette_states])
    block_states = t.Compound({"palette": palette_tag})
    if len(palette_states) > 1:
        # Block-state palettes use at least 4 bits per entry in Anvil.
        bits = max(4, (len(palette_states) - 1).bit_length())
        indexed = [0] * 4096
        for (lx, ly, lz), state in entries.items():
            idx = index_of[state]
            if idx:
                indexed[(ly << 8) | (lz << 4) | lx] = idx
        block_states["data"] = t.LongArray(pack_bits(indexed, bits))
    return block_states


def build_section(section_y: int, entries: Mapping[tuple[int, int, int], str]) -> t.Compound:
    """Build one section compound.

    ``entries`` maps local (x, z, y-within-section) or rather (x, y, z) with
    section-local coordinates 0..15 onto block state strings.  Missing entries
    are air.
    """
    return t.Compound(
        {
            "Y": t.Byte(section_y),
            "block_states": make_block_states(entries),
            "biomes": t.Compound({"palette": t.List[t.String]([t.String(BIOME)])}),
        }
    )


def _non_air_state(state: str) -> bool:
    return state not in (AIR, "minecraft:cave_air", "minecraft:void_air")


def _decode_palette_entry(entry) -> str:
    if isinstance(entry, t.String):
        return str(entry)
    if isinstance(entry, str):
        return entry
    # 26.4.1 compound palettes use {"": name} for simple states and
    # {"id": name, "properties": {...}} for states with properties.
    if "" in entry:
        return str(entry[""])
    name = str(entry["id"])
    if "properties" not in entry:
        return name
    props = entry["properties"]
    if not props:
        return name
    body = ",".join(f"{key}={props[key]}" for key in sorted(props.keys()))
    return f"{name}[{body}]"


def decode_section_blocks(section) -> dict[tuple[int, int, int], str]:
    """Decode one section's non-air blocks into local (x, y, z) entries."""
    block_states = section["block_states"]
    palette = [_decode_palette_entry(entry) for entry in block_states["palette"]]
    if len(palette) == 1:
        state = palette[0]
        if not _non_air_state(state):
            return {}
        return {
            (lx, ly, lz): state
            for lx in range(16)
            for ly in range(16)
            for lz in range(16)
        }
    bits = max(4, (len(palette) - 1).bit_length())
    if "data" not in block_states:
        raise ValueError("multi-entry block palette without packed data")
    indices = unpack_bits(block_states["data"], bits, 4096)
    out: dict[tuple[int, int, int], str] = {}
    for idx, value in enumerate(indices):
        state = palette[int(value)]
        if not _non_air_state(state):
            continue
        lx = idx & 15
        lz = (idx >> 4) & 15
        ly = (idx >> 8) & 15
        out[(lx, ly, lz)] = state
    return out


def decode_chunk_blocks(nbt_file: nbtlib.File) -> dict[tuple[int, int, int], str]:
    """Decode all non-air blocks of a chunk into chunk-local (x, y, z)."""
    out: dict[tuple[int, int, int], str] = {}
    for section in nbt_file["sections"]:
        section_y = int(section["Y"])
        base_y = section_y * 16
        for (lx, ly, lz), state in decode_section_blocks(section).items():
            out[(lx, base_y + ly, lz)] = state
    return out


def update_chunk_blocks(
    raw: bytes,
    updates: Mapping[tuple[int, int, int], str],
    *,
    block_entities: Iterable[t.Compound] | None = None,
    entities: Iterable[t.Compound] | None = None,
) -> bytes:
    """Apply chunk-local block updates to an existing uncompressed chunk.

    Only sections touched by ``updates`` are re-encoded.  Heightmaps are
    recomputed from the complete resulting chunk.  Existing entities and block
    entities are kept; optional new tags are appended.
    """
    file = nbtlib.File.parse(io.BytesIO(raw), byteorder="big")
    by_section: dict[int, dict[tuple[int, int, int], str]] = {}
    for (lx, y, lz), state in updates.items():
        section_y = y >> 4
        local_y = y & 15
        by_section.setdefault(section_y, {})[(lx, local_y, lz)] = state

    sections_by_y = {int(section["Y"]): section for section in file["sections"]}
    for section_y, section_updates in by_section.items():
        if section_y not in sections_by_y:
            raise ValueError(f"chunk has no section Y={section_y}")
        section = sections_by_y[section_y]
        blocks = decode_section_blocks(section)
        for key, state in section_updates.items():
            if state in (AIR, "minecraft:cave_air", "minecraft:void_air"):
                blocks.pop(key, None)
            else:
                blocks[key] = state
        section["block_states"] = make_block_states(blocks)

    if block_entities:
        existing = list(file["block_entities"]) if "block_entities" in file else []
        existing.extend(block_entities)
        file["block_entities"] = t.List[t.Compound](existing)
    if entities:
        existing_ents = list(file["entities"]) if "entities" in file else []
        existing_ents.extend(entities)
        file["entities"] = t.List[t.Compound](existing_ents)

    decoded = decode_chunk_blocks(file)
    file["Heightmaps"] = compute_heightmaps(decoded)
    return encode_chunk(file)


def build_chunk_nbt(
    cx: int,
    cz: int,
    blocks: Mapping[tuple[int, int, int], str],
    *,
    is_light_on: bool = False,
    block_entities: Iterable[t.Compound] | None = None,
    entities: Iterable[t.Compound] | None = None,
) -> nbtlib.File:
    """Build one full chunk from world-relative-to-chunk block coordinates.

    ``blocks`` maps chunk-local ``(x, y, z)`` with x,z in 0..15 and y in
    MIN_Y..MAX_Y to block state strings.  Optional ``block_entities`` and
    ``entities`` are already-built NBT compounds stored in this chunk.
    """
    by_section: dict[int, dict[tuple[int, int, int], str]] = {}
    for (x, y, z), state in blocks.items():
        if state == AIR:
            continue
        if not (0 <= x < 16 and 0 <= z < 16 and MIN_Y <= y <= MAX_Y):
            raise ValueError(f"block out of chunk range: {(x, y, z)}")
        sy = (y - MIN_Y) >> 4
        local_y = y - (MIN_Y + (sy << 4))
        by_section.setdefault(sy, {})[(x, local_y, z)] = state

    sections = []
    for sy in range(SECTION_COUNT):
        sections.append(build_section(MIN_Y // 16 + sy, by_section.get(sy, {})))

    post_processing = t.List[t.List[t.Int]](
        [t.List[t.Int]([]) for _ in range(SECTION_COUNT)]
    )

    root = t.Compound(
        {
            "DataVersion": t.Int(DATA_VERSION),
            "xPos": t.Int(cx),
            "yPos": t.Int(MIN_Y // 16),
            "zPos": t.Int(cz),
            "status": t.String("minecraft:full"),
            "LastUpdate": t.Long(0),
            "InhabitedTime": t.Long(0),
            "isLightOn": t.Byte(1 if is_light_on else 0),
            "sections": t.List[t.Compound](sections),
            "block_entities": t.List[t.Compound](
                list(block_entities) if block_entities is not None else []
            ),
            "block_ticks": t.List[t.Compound]([]),
            "fluid_ticks": t.List[t.Compound]([]),
            "entities": t.List[t.Compound](
                list(entities) if entities is not None else []
            ),
            "structures": t.Compound(
                {"References": t.Compound({}), "starts": t.Compound({})}
            ),
            "PostProcessing": post_processing,
            "Heightmaps": compute_heightmaps(blocks),
        }
    )
    return nbtlib.File(root)


def encode_chunk(nbt_file: nbtlib.File) -> bytes:
    """Serialise a chunk NBT file to uncompressed big-endian bytes."""
    import io

    buf = io.BytesIO()
    nbt_file.write(buf)
    return buf.getvalue()


def read_region_file(path: str) -> dict[tuple[int, int], bytes]:
    """Read an existing ``.mca`` file into raw uncompressed chunk bytes.

    ``path`` is returned empty when missing/truncated.  Coordinates are
    region-local ``(lx, lz)`` in 0..31.  Used to merge M7 chunks with the
    existing M5 region files without re-generating or altering M5 chunks.
    """
    import gzip

    if not os.path.exists(path):
        return {}
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 8192:
        return {}
    header = data[:4096]
    out: dict[tuple[int, int], bytes] = {}
    for idx in range(1024):
        entry = struct.unpack_from(">I", header, idx * 4)[0]
        if entry == 0:
            continue
        offset = entry >> 8
        sectors = entry & 0xFF
        if offset == 0 or sectors == 0:
            continue
        start = offset * 4096
        if start + 5 > len(data):
            continue
        length = struct.unpack_from(">I", data, start)[0]
        if length < 1:
            continue
        comp = data[start + 4]
        payload = data[start + 5 : start + 4 + length]
        if comp == 2:
            raw = zlib.decompress(payload)
        elif comp == 1:
            raw = gzip.decompress(payload)
        elif comp == 3:
            raw = payload
        else:
            continue
        out[(idx & 31, idx >> 5)] = raw
    return out


def write_region_file(path: str, chunks: Mapping[tuple[int, int], bytes]) -> None:
    """Write one .mca region file.

    ``chunks`` maps chunk-local region coordinates (0..31, 0..31) to raw
    uncompressed chunk NBT bytes.  Chunk payloads are zlib-compressed and
    aligned to 4 KiB sectors per the Anvil format.
    """
    header = bytearray(8192)
    body = bytearray()
    sector_offset = 2  # 8 KiB header occupies sectors 0 and 1
    stamp = int(time.time())
    for (lx, lz), raw in sorted(chunks.items()):
        if not (0 <= lx < 32 and 0 <= lz < 32):
            raise ValueError(f"chunk coords out of region: {(lx, lz)}")
        payload = zlib.compress(raw, 6)
        # length field covers compression-type byte + compressed payload
        entry = struct.pack(">I", len(payload) + 1) + b"\x02" + payload
        sectors = math.ceil(len(entry) / 4096)
        if sectors > 255:
            raise ValueError(f"chunk payload too large: {len(entry)} bytes")
        entry += b"\x00" * (sectors * 4096 - len(entry))
        idx = (lx & 31) + (lz & 31) * 32
        struct.pack_into(">I", header, idx * 4, (sector_offset << 8) | sectors)
        struct.pack_into(">I", header, 4096 + idx * 4, stamp)
        body += entry
        sector_offset += sectors
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(body)
