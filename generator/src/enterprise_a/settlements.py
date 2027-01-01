"""M7 settlements: riverside village, outlying farmsteads, trails and bridge.

All structures are produced parametrically from the layout tables in
:mod:`enterprise_a.m7_layout` and the anchors in this module.  The overlay is
merged into the landscape chunks by :mod:`enterprise_a.landscape`; nothing here
touches the protected M5 apron (``in_apron`` coordinates are skipped).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from nbtlib import tag as t

from .anvil import AIR
from . import m7_layout as L

WALK_Y = L.WALK_Y  # -19 (entities stand here on base terrain)
FLOOR_Y = L.BASE_Y  # -20 (top terrain block / building ground floor)
GROUND_TOP_Y = L.BASE_Y

# --- Block states ----------------------------------------------------------
PATH = "minecraft:dirt_path"
GLASS = "minecraft:glass"
GLOW = "minecraft:pearlescent_froglight"
COBBLE = "minecraft:cobblestone"
STONE_BRICKS = "minecraft:stone_bricks"
MOSSY = "minecraft:mossy_cobblestone"
BOOKSHELF = "minecraft:bookshelf"
CRAFTING_TABLE = "minecraft:crafting_table"
HAY = "minecraft:hay_block[axis=y]"
FARMLAND = "minecraft:farmland[moisture=7]"
WHEAT = "minecraft:wheat[age=7]"
WATER = "minecraft:water[level=0]"

PLANKS = {
    "oak": "minecraft:oak_planks",
    "spruce": "minecraft:spruce_planks",
    "birch": "minecraft:birch_planks",
    "dark_oak": "minecraft:dark_oak_planks",
}
LOGS = {
    "oak": "minecraft:oak_log[axis=y]",
    "spruce": "minecraft:spruce_log[axis=y]",
    "birch": "minecraft:birch_log[axis=y]",
    "dark_oak": "minecraft:dark_oak_log[axis=y]",
}
SLABS = {
    "oak": "minecraft:oak_slab[type=bottom]",
    "spruce": "minecraft:spruce_slab[type=bottom]",
    "birch": "minecraft:birch_slab[type=bottom]",
    "dark_oak": "minecraft:dark_oak_slab[type=bottom]",
}

BED_COLORS = ("white", "red", "blue", "light_blue", "brown", "gray", "cyan")


def bed_state(color: str, part: str, facing: str) -> str:
    return (
        f"minecraft:{color}_bed[part={part},facing={facing},occupied=false]"
    )


def door_state(wood: str, facing: str, half: str) -> str:
    return (
        f"minecraft:{wood}_door[facing={facing},half={half},"
        "hinge=left,open=false,powered=false]"
    )


def fence_state(wood: str, n: bool, s: bool, e: bool, w: bool) -> str:
    return (
        f"minecraft:{wood}_fence[east={'true' if e else 'false'},"
        f"north={'true' if n else 'false'},"
        f"south={'true' if s else 'false'},"
        "waterlogged=false,"
        f"west={'true' if w else 'false'}]"
    )


CHEST_STATE = "minecraft:chest[facing=north,type=single,waterlogged=false]"
BARREL_STATE = "minecraft:barrel[facing=up,open=false]"
FURNACE_STATE = "minecraft:furnace[facing=north,lit=false]"
SMOKER_STATE = "minecraft:smoker[facing=north,lit=false]"
BLAST_FURNACE_STATE = "minecraft:blast_furnace[facing=north,lit=false]"
LECTERN_STATE = "minecraft:lectern[facing=north,has_book=false,powered=false]"
BELL_STATE = "minecraft:bell[attachment=floor,facing=north,powered=false]"
COMPOSTER_STATE = "minecraft:composter[level=0]"

# Workstation block -> BE id (None = no block entity).
WORKSTATIONS = {
    "composter": (COMPOSTER_STATE, None),
    "barrel": (BARREL_STATE, "minecraft:barrel"),
    "smoker": (SMOKER_STATE, "minecraft:smoker"),
    "blast_furnace": (BLAST_FURNACE_STATE, "minecraft:blast_furnace"),
    "lectern": (LECTERN_STATE, "minecraft:lectern"),
    "furnace": (FURNACE_STATE, "minecraft:furnace"),
    "crafting_table": (CRAFTING_TABLE, None),
    "bookshelf": (BOOKSHELF, None),
}


@dataclass
class Overlay:
    blocks: dict[tuple[int, int, int], str] = field(default_factory=dict)
    ents: dict[tuple[int, int], list] = field(default_factory=dict)
    bes: dict[tuple[int, int], list] = field(default_factory=dict)
    entity_counts: dict[str, int] = field(default_factory=dict)
    building_rects: list[tuple[int, int, int, int]] = field(default_factory=list)
    pen_rects: list[tuple[int, int, int, int]] = field(default_factory=list)

    def __post_init__(self):
        self._seq = 0
        self._entity_positions: list[tuple[float, float]] = []
        self.bes_flat: list = []

    # -- geometry -----------------------------------------------------------
    def set(self, x: int, y: int, z: int, state: str) -> None:
        if not L.in_design(x, z):
            return
        if L.in_apron(x, z):
            return
        if state == AIR:
            self.blocks.pop((x, y, z), None)
        else:
            self.blocks[(x, y, z)] = state

    def get(self, x: int, y: int, z: int) -> str | None:
        return self.blocks.get((x, y, z))

    def fill(
        self,
        x0: int,
        y0: int,
        z0: int,
        x1: int,
        y1: int,
        z1: int,
        state: str,
    ) -> None:
        xs, xe = sorted((x0, x1))
        ys, ye = sorted((y0, y1))
        zs, ze = sorted((z0, z1))
        for x in range(xs, xe + 1):
            for y in range(ys, ye + 1):
                for z in range(zs, ze + 1):
                    self.set(x, y, z, state)

    def fill_rect(self, x0, z0, x1, z1, y, state) -> None:
        self.fill(x0, y, z0, x1, y, z1, state)

    def total_entity_count(self) -> int:
        return sum(self.entity_counts.values())

    # -- block entities -----------------------------------------------------
    def add_be(self, kind: str, x: int, y: int, z: int, extra=None) -> None:
        comp = {
            "id": t.String(kind),
            "x": t.Int(x),
            "y": t.Int(y),
            "z": t.Int(z),
            "keepPacked": t.Byte(0),
        }
        if extra:
            comp.update(extra)
        tag = t.Compound(comp)
        cx, cz = x >> 4, z >> 4
        self.bes.setdefault((cx, cz), []).append(tag)
        self.bes_flat.append(tag)

    def put_chest(self, x, y, z) -> None:
        self.set(x, y, z, CHEST_STATE)
        self.add_be("minecraft:chest", x, y, z)

    def put_workstation(self, name: str, x, y, z) -> None:
        state, be_id = WORKSTATIONS[name]
        self.set(x, y, z, state)
        if be_id:
            self.add_be(be_id, x, y, z)

    def put_bed(self, foot_x, foot_z, facing: str, color: str, y=FLOOR_Y) -> None:
        dx = {"north": 0, "south": 0, "east": 1, "west": -1}[facing]
        dz = {"north": -1, "south": 1, "east": 0, "west": 0}[facing]
        head_x = foot_x + dx
        head_z = foot_z + dz
        self.set(foot_x, y, foot_z, bed_state(color, "foot", facing))
        self.set(head_x, y, head_z, bed_state(color, "head", facing))
        # 26.4.1 stores bed colour in the block state; there is no ``bed``
        # block-entity type in the registry, so beds need no block entity.

    # -- entities -----------------------------------------------------------
    def _next_uuid(self):
        self._seq += 1
        base = 200000000 + self._seq * 4
        return t.IntArray([base, base + 1, base + 2, base + 3])

    def add_entity(
        self,
        kind: str,
        x: float,
        y: float,
        z: float,
        *,
        no_ai: bool = False,
        villager_profession: str | None = None,
        extra: dict | None = None,
    ) -> None:
        eid = f"minecraft:{kind}"
        tags = [t.String("m7_living")]
        if no_ai:
            tags.append(t.String("m7_perch"))
        comp = {
            "id": t.String(eid),
            "Pos": t.List[t.Double]([t.Double(x), t.Double(y), t.Double(z)]),
            "Motion": t.List[t.Double]([t.Double(0.0), t.Double(0.0), t.Double(0.0)]),
            "Rotation": t.List[t.Float]([t.Float(0.0), t.Float(0.0)]),
            "FallDistance": t.Float(0.0),
            "Fire": t.Short(-1),
            "Air": t.Short(300),
            "OnGround": t.Byte(1),
            "Invulnerable": t.Byte(0),
            "PortalCooldown": t.Int(0),
            "UUID": self._next_uuid(),
            "PersistenceRequired": t.Byte(1),
            "Tags": t.List[t.String](tags),
        }
        if no_ai:
            comp["NoAI"] = t.Byte(1)
        if kind == "villager":
            profession = villager_profession or "minecraft:nitwit"
            comp.update(
                {
                    "VillagerData": t.Compound(
                        {
                            "type": t.String("minecraft:plains"),
                            "profession": t.String(profession),
                            "level": t.Int(2),
                        }
                    ),
                    "Xp": t.Int(0),
                    "Health": t.Float(20.0),
                    "Age": t.Int(0),
                    "Inventory": t.List[t.Compound]([]),
                }
            )
        elif kind == "chicken":
            comp.update({"Health": t.Float(4.0), "Age": t.Int(0)})
        elif kind == "cow":
            comp.update({"Health": t.Float(10.0), "Age": t.Int(0)})
        elif kind == "sheep":
            comp.update({"Health": t.Float(8.0), "Age": t.Int(0)})
        elif kind == "pig":
            comp.update({"Health": t.Float(10.0), "Age": t.Int(0)})
        elif kind == "cat":
            pass
        if extra:
            comp.update(extra)
        cx = int(math.floor(x)) >> 4
        cz = int(math.floor(z)) >> 4
        self.ents.setdefault((cx, cz), []).append(t.Compound(comp))
        self.entity_counts[kind] = self.entity_counts.get(kind, 0) + 1
        self._entity_positions.append((x, z))

    def is_free_ground(self, x: int, z: int) -> bool:
        return (
            self.get(x, WALK_Y, z) is None
            and self.get(x, WALK_Y + 1, z) is None
        )

    def scatter_entity(
        self,
        kind: str,
        count: int,
        rects: list[tuple[int, int, int, int]],
        *,
        min_dist: float = 2.2,
        y: float = float(WALK_Y),
        no_ai: bool = False,
        villager_profession: str | None = None,
        avoid_buildings: bool = False,
        avoid_rects: list[tuple[int, int, int, int]] | None = None,
        extra: dict | None = None,
    ) -> int:
        """Place ``count`` entities on free ground inside rectangles."""
        placed = 0
        for rect in rects:
            x0, x1, z0, z1 = rect
            # Deterministic spiral-ish scan from the rectangle centre.
            cx = (x0 + x1) // 2
            cz = (z0 + z1) // 2
            candidates = []
            for dx in range(0, max(x1 - cx, cx - x0) + 1):
                for dz in range(0, max(z1 - cz, cz - z0) + 1):
                    for sx in ({-1, 1} if dx else {1}):
                        for sz in ({-1, 1} if dz else {1}):
                            x = cx + sx * dx
                            z = cz + sz * dz
                            if x0 <= x <= x1 and z0 <= z <= z1:
                                candidates.append((x, z))
            for x, z in candidates:
                if placed >= count:
                    return placed
                if not self.is_free_ground(x, z):
                    continue
                if avoid_buildings and any(
                    bx0 <= x <= bx1 and bz0 <= z <= bz1
                    for bx0, bx1, bz0, bz1 in self.building_rects
                ):
                    continue
                if avoid_rects and any(
                    ax0 <= x <= ax1 and az0 <= z <= az1
                    for ax0, ax1, az0, az1 in avoid_rects
                ):
                    continue
                px, pz = x + 0.5, z + 0.5
                if any(
                    (px - ex) ** 2 + (pz - ez) ** 2 < min_dist * min_dist
                    for ex, ez in self._entity_positions
                ):
                    continue
                self.add_entity(
                    kind,
                    px,
                    y,
                    pz,
                    no_ai=no_ai,
                    villager_profession=villager_profession,
                    extra=extra,
                )
                placed += 1
        return placed

    def scatter_in_pen(
        self,
        kind: str,
        count: int,
        rect: tuple[int, int, int, int],
        *,
        min_dist: float = 1.8,
        avoid_buildings: bool = False,
    ) -> int:
        x0, x1, z0, z1 = rect
        # Keep one block clear from the fence perimeter.
        inner = (x0 + 1, x1 - 1, z0 + 1, z1 - 1)
        return self.scatter_entity(
            kind,
            count,
            [inner],
            min_dist=min_dist,
            avoid_buildings=avoid_buildings,
        )


# ---------------------------------------------------------------------------
# Structure helpers
# ---------------------------------------------------------------------------
def _dist_to_segment_pt(px, pz, x0, z0, x1, z1):
    dx = x1 - x0
    dz = z1 - z0
    l2 = dx * dx + dz * dz
    if l2 == 0:
        return math.hypot(px - x0, pz - z0)
    u = ((px - x0) * dx + (pz - z0) * dz) / l2
    u = max(0.0, min(1.0, u))
    return math.hypot(px - (x0 + u * dx), pz - (z0 + u * dz))


def lamp_post(b: Overlay, x: int, z: int) -> None:
    if L.in_apron(x, z):
        return
    if not b.is_free_ground(x, z):
        return
    b.set(x, WALK_Y, z, LOGS["spruce"])
    b.set(x, WALK_Y + 1, z, GLOW)


def fence_rect(
    b: Overlay,
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    wood: str = "oak",
    y: int = WALK_Y,
) -> None:
    xs = (x0, x1)
    zs = (z0, z1)
    xa, xb = sorted(xs)
    za, zb = sorted(zs)
    coords = set()
    for x in range(xa, xb + 1):
        coords.add((x, za))
        coords.add((x, zb))
    for z in range(za, zb + 1):
        coords.add((xa, z))
        coords.add((xb, z))
    for x, z in sorted(coords):
        n = (x, z - 1) in coords
        s = (x, z + 1) in coords
        e = (x + 1, z) in coords
        w = (x - 1, z) in coords
        b.set(x, y, z, fence_state(wood, n, s, e, w))
    b.pen_rects.append((xa, xb, za, zb))


def path_polyline(b: Overlay, points, width: float = 1.6) -> None:
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        xa = int(math.floor(min(x0, x1) - width - 1))
        xb = int(math.ceil(max(x0, x1) + width + 1))
        za = int(math.floor(min(z0, z1) - width - 1))
        zb = int(math.ceil(max(z0, z1) + width + 1))
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if _dist_to_segment_pt(x, z, x0, z0, x1, z1) <= width:
                    if not L.in_apron(x, z):
                        b.set(x, FLOOR_Y, z, PATH)


def trail_with_lamps_fixed(b: Overlay, points) -> None:
    path_polyline(b, points, width=1.55)
    spacing = 28.0
    next_lamp = 14.0
    accum = 0.0
    for (x0, z0), (x1, z1) in zip(points[:-1], points[1:]):
        seg_len = math.hypot(x1 - x0, z1 - z0)
        if seg_len == 0:
            continue
        ux = (x1 - x0) / seg_len
        uz = (z1 - z0) / seg_len
        while next_lamp <= accum + seg_len:
            s = next_lamp - accum
            px = x0 + ux * s
            pz = z0 + uz * s
            for side in (1.0, -1.0):
                lx = int(round(px + (-uz) * 2.6 * side))
                lz = int(round(pz + ux * 2.6 * side))
                if L.in_apron(lx, lz):
                    continue
                if any(L.in_pad(lx, lz, pad) for pad in L.PADS):
                    continue
                if (
                    abs(lx - L.BRIDGE_X) <= 16
                    and L.BRIDGE_NORTH_Z - 6 <= lz <= L.BRIDGE_SOUTH_Z + 6
                ):
                    continue
                if b.is_free_ground(lx, lz):
                    lamp_post(b, lx, lz)
                    break
            next_lamp += spacing
        accum += seg_len


def build_bridge(b: Overlay) -> None:
    x0, x1 = L.BRIDGE_DECK_X
    z0, z1 = L.BRIDGE_NORTH_Z, L.BRIDGE_SOUTH_Z
    b.fill_rect(x0, z0, x1, z1, FLOOR_Y, PLANKS["oak"])
    # Railings down both sides (connected north-south fence line).
    for rx in L.BRIDGE_RAIL_X:
        for z in range(z0, z1 + 1):
            n = z > z0
            s = z < z1
            b.set(rx, WALK_Y, z, fence_state("oak", n, s, False, False))
    # End posts make the railings read clearly from a distance.
    for rx in L.BRIDGE_RAIL_X:
        for z in (z0, z1):
            b.set(rx, WALK_Y + 1, z, LOGS["oak"])


def cat_tree(b: Overlay, x: int, z: int, wood: str = "oak") -> tuple[int, int] | None:
    """Build a 1-post cat perch; returns the top-centre block for a NoAI cat."""
    if not L.in_apron(x, z) and b.is_free_ground(x, z):
        b.set(x, WALK_Y, z, LOGS[wood])
        b.set(x, WALK_Y + 1, z, LOGS[wood])
        b.set(x, WALK_Y + 2, z, PLANKS[wood])
        return (x, z)
    return None


def crop_field(b: Overlay, x0: int, z0: int, x1: int, z1: int) -> None:
    """Small irrigated wheat field (farmland at -20, crops at -19)."""
    xa, xb = sorted((x0, x1))
    za, zb = sorted((z0, z1))
    mid_x = (xa + xb) // 2
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            if x == mid_x:
                b.set(x, FLOOR_Y, z, WATER)
            else:
                b.set(x, FLOOR_Y, z, FARMLAND)
                b.set(x, WALK_Y, z, WHEAT)
    # Hay bales at a corner as a farmstead detail.
    b.set(xb, WALK_Y, zb, HAY)


def coop_shelter(b: Overlay, x0: int, z0: int, w: int, d: int, wood: str = "spruce") -> None:
    x1 = x0 + w - 1
    z1 = z0 + d - 1
    b.fill_rect(x0, z0, x1, z1, FLOOR_Y, PLANKS["oak"])
    # Corner posts and back wall, open toward +Z (south).
    for x in (x0, x1):
        for z in (z0, z1):
            b.set(x, WALK_Y, z, LOGS[wood])
            b.set(x, WALK_Y + 1, z, LOGS[wood])
    for x in range(x0 + 1, x1):
        b.set(x, WALK_Y, z0, PLANKS[wood])
        b.set(x, WALK_Y + 1, z0, PLANKS[wood])
    # Roof (2-block overhang) at y=-17.
    b.fill(x0 - 1, WALK_Y + 2, z0 - 1, x1 + 1, WALK_Y + 2, z1 + 1, PLANKS[wood])


def build_house(
    b: Overlay,
    x0: int,
    z0: int,
    w: int,
    d: int,
    door_side: str,
    *,
    wall_wood: str = "oak",
    roof_wood: str = "spruce",
    floor_wood: str = "oak",
    trim_wood: str | None = None,
    door_wood: str = "oak",
    workstation: str | None = None,
    bed_color: str = "white",
    beds: int = 1,
    extra_chest: bool = False,
) -> tuple[int, int, int, int]:
    x1 = x0 + w - 1
    z1 = z0 + d - 1
    trim = trim_wood or wall_wood
    wall = PLANKS[wall_wood]
    roof = PLANKS[roof_wood]
    floor = PLANKS[floor_wood]
    # Ground floor: cobble rim, wooden interior.
    b.fill_rect(x0, z0, x1, z1, FLOOR_Y, floor)
    for x in range(x0, x1 + 1):
        b.set(x, FLOOR_Y, z0, COBBLE)
        b.set(x, FLOOR_Y, z1, COBBLE)
    for z in range(z0, z1 + 1):
        b.set(x0, FLOOR_Y, z, COBBLE)
        b.set(x1, FLOOR_Y, z, COBBLE)

    if door_side == "north":
        door_x, door_z = (x0 + x1) // 2, z0
    elif door_side == "south":
        door_x, door_z = (x0 + x1) // 2, z1
    elif door_side == "west":
        door_x, door_z = x0, (z0 + z1) // 2
    else:
        door_x, door_z = x1, (z0 + z1) // 2

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            on_perim = x in (x0, x1) or z in (z0, z1)
            if not on_perim:
                continue
            if (x in (x0, x1)) and (z in (z0, z1)):
                b.fill(x, WALK_Y, z, x, WALK_Y + 2, z, LOGS[trim])
                continue
            if (x, z) == (door_x, door_z):
                b.set(x, WALK_Y, z, door_state(door_wood, door_side, "lower"))
                b.set(x, WALK_Y + 1, z, door_state(door_wood, door_side, "upper"))
                b.set(x, WALK_Y + 2, z, wall)
                continue
            # Wall segments with a sparse window band at middle height.
            if (x * 3 + z * 5) % 6 == 0:
                b.set(x, WALK_Y, z, wall)
                b.set(x, WALK_Y + 1, z, GLASS)
                b.set(x, WALK_Y + 2, z, wall)
            else:
                b.fill(x, WALK_Y, z, x, WALK_Y + 2, z, wall)

    # Stepped hip roof: 2-block inset per layer, overhanging one block.
    k = 0
    while True:
        rx0 = x0 - 1 + 2 * k
        rx1 = x1 + 1 - 2 * k
        rz0 = z0 - 1 + 2 * k
        rz1 = z1 + 1 - 2 * k
        if rx0 > rx1 or rz0 > rz1:
            break
        ry = WALK_Y + 3 + k  # -16 + k
        b.fill(rx0, ry, rz0, rx1, ry, rz1, roof)
        k += 1
        if k > 12:
            break
    # Flush ceiling light in the interior (replaces roof base block).
    lx = (x0 + x1) // 2
    lz = (z0 + z1) // 2
    b.set(lx, WALK_Y + 3, lz, GLOW)

    # Interior furniture: bed(s), chest, workstation.
    colors = BED_COLORS
    # Bed along the north-west interior corner.
    fx, fz = x0 + 2, z0 + 2
    b.put_bed(fx, fz, "south", colors[bed_color % len(colors)])
    if beds >= 2 and w >= 13 and d >= 13:
        b.put_bed(x0 + w - 3, z0 + d - 4, "north", colors[(bed_color + 1) % len(colors)])
    chest_x, chest_z = x0 + w - 3, z0 + 2
    b.put_chest(chest_x, WALK_Y, chest_z)
    if extra_chest and w >= 13 and d >= 13:
        b.put_chest(x0 + 2, WALK_Y, z0 + d - 3)
    if workstation:
        wx, wz = x0 + w - 3, z0 + 3
        if (wx, wz) not in ((fx, fz),):
            b.put_workstation(workstation, wx, WALK_Y, wz)
    b.building_rects.append((x0, x1, z0, z1))
    return (x0, x1, z0, z1)


# ---------------------------------------------------------------------------
# Main riverside village
# ---------------------------------------------------------------------------
def _add_perched_cats(b: Overlay, trees: list[tuple[int, int]]) -> int:
    count = 0
    for x, z in trees:
        b.add_entity("cat", x + 0.5, float(WALK_Y + 3), z + 0.5, no_ai=True)
        count += 1
    return count


def build_village(b: Overlay) -> None:
    px0, px1, pz0, pz1 = L.VILLAGE_PAD
    # Main cross paths, lanes, and plaza.
    for x0, x1, z0, z1 in (
        (-301, -299, pz0, pz1),
        (px0, px1, 574, 576),
        (-380, -302, 531, 533),
        (-298, -216, 531, 533),
        (-380, -302, 612, 614),
        (-298, -216, 612, 614),
        (-310, -290, 565, 585),
    ):
        b.fill_rect(x0, z0, x1, z1, FLOOR_Y, PATH)

    # Crop field and fenced chicken yards / shelters.
    crop_rect = (-236, -218, 535, 570)
    crop_field(b, -236, 535, -218, 570)
    pen1 = (-354, -310, 618, 652)
    pen2 = (-256, -218, 618, 652)
    fence_rect(b, pen1[0], pen1[2], pen1[1], pen1[3], wood="oak")
    coop_shelter(b, -352, 620, 9, 9, wood="spruce")
    fence_rect(b, pen2[0], pen2[2], pen2[1], pen2[3], wood="oak")
    coop_shelter(b, -254, 620, 9, 9, wood="birch")
    b.set(pen1[0] + 2, WALK_Y, pen1[3] - 2, HAY)
    b.set(pen2[0] + 2, WALK_Y, pen2[3] - 2, HAY)

    # Houses (all inside village pad, separated by paths/lanes).
    houses = [
        # x0, z0, w, d, door_side, kwargs
        (-372, 512, 13, 13, "south", dict(wall_wood="oak", roof_wood="spruce", workstation="composter", bed_color=0, beds=2)),
        (-342, 512, 13, 13, "south", dict(wall_wood="spruce", roof_wood="dark_oak", workstation="crafting_table", bed_color=1, door_wood="spruce")),
        (-378, 542, 15, 15, "north", dict(wall_wood="spruce", roof_wood="dark_oak", workstation="barrel", bed_color=2, door_wood="spruce", beds=2, extra_chest=True)),
        (-282, 510, 13, 13, "south", dict(wall_wood="birch", roof_wood="spruce", workstation="lectern", bed_color=3, door_wood="oak", beds=2)),
        (-252, 512, 13, 13, "south", dict(wall_wood="oak", roof_wood="dark_oak", workstation="smoker", bed_color=4)),
        (-282, 540, 13, 13, "north", dict(wall_wood="spruce", roof_wood="oak", workstation="crafting_table", bed_color=5, door_wood="spruce")),
        (-378, 590, 13, 13, "south", dict(wall_wood="oak", roof_wood="birch", workstation="composter", bed_color=6)),
        (-342, 592, 13, 13, "south", dict(wall_wood="dark_oak", roof_wood="spruce", workstation="blast_furnace", bed_color=0, door_wood="spruce")),
        (-378, 628, 21, 21, "north", dict(wall_wood="oak", roof_wood="dark_oak", trim_wood="dark_oak", workstation="lectern", bed_color=1, beds=2, extra_chest=True)),
        (-282, 590, 13, 13, "south", dict(wall_wood="birch", roof_wood="dark_oak", workstation="barrel", bed_color=2, door_wood="oak", beds=2)),
        (-252, 592, 13, 13, "south", dict(wall_wood="oak", roof_wood="spruce", workstation="smoker", bed_color=3)),
        (-278, 628, 21, 21, "north", dict(wall_wood="spruce", roof_wood="dark_oak", trim_wood="dark_oak", workstation="lectern", bed_color=4, beds=2, extra_chest=True, door_wood="spruce")),
    ]
    for x0, z0, w, d, side, kw in houses:
        build_house(b, x0, z0, w, d, side, **kw)

    # Bell on the plaza.
    b.set(-306, WALK_Y, 569, BELL_STATE)
    b.add_be("minecraft:bell", -306, WALK_Y, 569)

    # Cat perches around plaza and edges of the village.
    perch_spots = [
        (-312, 563),
        (-288, 563),
        (-312, 587),
        (-288, 587),
        (-383, 515),
        (-383, 590),
    ]
    perches = [p for p in (cat_tree(b, x, z, "oak") for x, z in perch_spots) if p is not None]

    # Lit paths (lamps along the main path and east-west spine).
    for x, z in (
        (-297, 510), (-303, 524), (-297, 538), (-303, 556),
        (-297, 590), (-303, 604), (-297, 620), (-303, 636),
        (-370, 579), (-338, 571), (-262, 579), (-230, 571),
    ):
        lamp_post(b, x, z)

    # Entities -----------------------------------------------------------
    avoid = [crop_rect, pen1, pen2]
    _add_perched_cats(b, perches)
    cat_ai = max(0, 26 - len(perches))
    placed = b.scatter_entity(
        "cat", cat_ai, [L.VILLAGE_PAD], min_dist=2.0,
        avoid_buildings=True, avoid_rects=avoid,
    )
    if placed < cat_ai:
        b.scatter_entity(
            "cat", cat_ai - placed, [L.VILLAGE_PAD], min_dist=1.4,
            avoid_buildings=True, avoid_rects=avoid,
        )

    professions = [
        "minecraft:farmer", "minecraft:librarian", "minecraft:butcher",
        "minecraft:armorer", "minecraft:fisherman", "minecraft:toolsmith",
        "minecraft:farmer", "minecraft:librarian", "minecraft:farmer",
        "minecraft:butcher", "minecraft:armorer", "minecraft:fisherman",
        "minecraft:toolsmith", "minecraft:nitwit", "minecraft:farmer",
        "minecraft:fisherman", "minecraft:nitwit", "minecraft:toolsmith",
    ]
    for prof in professions:
        before = b.entity_counts.get("villager", 0)
        b.scatter_entity(
            "villager", 1, [L.VILLAGE_PAD], min_dist=2.2,
            villager_profession=prof, avoid_buildings=True,
            avoid_rects=avoid,
        )
        if b.entity_counts.get("villager", 0) == before:
            b.scatter_entity(
                "villager", 1, [(px0 + 2, px1 - 2, pz0 + 2, pz1 - 2)],
                min_dist=1.4, villager_profession=prof,
                avoid_buildings=True, avoid_rects=avoid,
            )

    b.scatter_in_pen("chicken", 30, pen1, min_dist=1.5)
    b.scatter_in_pen("chicken", 28, pen2, min_dist=1.5)


# ---------------------------------------------------------------------------
# Outlying farmsteads (Westmere canonical geometry, mirrored for Eastfold)
# ---------------------------------------------------------------------------
PROFESSIONS_OUTPOST = [
    "minecraft:farmer",
    "minecraft:librarian",
    "minecraft:armorer",
    "minecraft:fisherman",
    "minecraft:butcher",
]


def build_outpost(b: Overlay, *, mirror: bool, z_shift: int) -> None:
    def tx(x):
        return -x if mirror else x

    def tz(z):
        return z + z_shift

    def swap_side(side):
        if not mirror:
            return side
        return {"east": "west", "west": "east", "north": "north", "south": "south"}[side]

    def rect(x0, x1, z0, z1):
        xa, xb = tx(x0), tx(x1)
        za, zb = tz(z0), tz(z1)
        return (min(xa, xb), max(xa, xb), min(za, zb), max(za, zb))

    def path_rect(x0, x1, z0, z1):
        wx0, wx1, wz0, wz1 = rect(x0, x1, z0, z1)
        b.fill_rect(wx0, wz0, wx1, wz1, FLOOR_Y, PATH)

    def out_house(x0, z0, w, d, door_side, **kw):
        if mirror:
            wx0 = -(x0 + w - 1)
        else:
            wx0 = x0
        wz0 = z0 + z_shift
        build_house(b, wx0, wz0, w, d, swap_side(door_side), **kw)

    def out_crop(x0, z0, x1, z1):
        wx0, wx1, wz0, wz1 = rect(x0, x1, z0, z1)
        crop_field(b, wx0, wz0, wx1, wz1)

    def out_fence(x0, z0, x1, z1, wood):
        wx0, wx1, wz0, wz1 = rect(x0, x1, z0, z1)
        fence_rect(b, wx0, wz0, wx1, wz1, wood=wood)

    def out_coop(x0, z0, w, d, wood):
        wx0 = -(x0 + w - 1) if mirror else x0
        wz0 = z0 + z_shift
        coop_shelter(b, wx0, wz0, w, d, wood)

    def out_lamp(x, z):
        lamp_post(b, tx(x), tz(z))

    def out_cat_tree(x, z, wood):
        p = cat_tree(b, tx(x), tz(z), wood)
        return p

    # Paths first (houses/crops override where their pads touch).
    path_rect(-500, -452, -61, -59)   # entrance from apron-side trail
    path_rect(-501, -499, -90, -30)   # central spine
    path_rect(-532, -499, -46, -44)   # to W2 door
    path_rect(-518, -499, -65, -63)   # to W4 door
    path_rect(-512, -499, -82, -80)   # to W3 barn door

    # Houses/barn.
    out_house(-546, -94, 15, 15, "east",
              wall_wood="oak", roof_wood="spruce", workstation="composter",
              bed_color=0)
    out_house(-546, -52, 15, 15, "east",
              wall_wood="birch", roof_wood="dark_oak", workstation="lectern",
              bed_color=1, door_wood="oak")
    out_house(-522, -96, 21, 17, "south",
              wall_wood="spruce", roof_wood="dark_oak", trim_wood="dark_oak",
              workstation="barrel", bed_color=2, beds=2, extra_chest=True,
              door_wood="spruce")
    out_house(-530, -70, 13, 13, "east",
              wall_wood="dark_oak", roof_wood="spruce", workstation="smoker",
              bed_color=3, door_wood="spruce")

    # Crop field, fenced pens and coop.
    out_crop(-546, -74, -534, -58)
    sheep_pen = (-494, -462, -94, -74)
    cow_pen = (-494, -462, -68, -48)
    pig_pen = (-494, -462, -42, -22)
    chicken_yard = (-526, -502, -54, -24)
    out_fence(sheep_pen[0], sheep_pen[2], sheep_pen[1], sheep_pen[3], "oak")
    out_fence(cow_pen[0], cow_pen[2], cow_pen[1], cow_pen[3], "oak")
    out_fence(pig_pen[0], pig_pen[2], pig_pen[1], pig_pen[3], "oak")
    out_fence(chicken_yard[0], chicken_yard[2], chicken_yard[1], chicken_yard[3], "spruce")
    out_coop(-524, -52, 9, 9, "spruce")
    # Hay bales in livestock pens.
    for pen in (sheep_pen, cow_pen, pig_pen):
        wx, wz = tx(pen[0] + 2), tz(pen[2] + 2)
        b.set(wx, WALK_Y, wz, HAY)

    # Cat perches.
    perch_canon = [(-458, -98), (-458, -44), (-495, -72), (-456, -30)]
    perches = []
    for i, (x, z) in enumerate(perch_canon):
        p = out_cat_tree(x, z, "oak" if i % 2 == 0 else "spruce")
        if p is not None:
            perches.append(p)

    # Lamps around the outpost paths.
    for x, z in ((-502, -74), (-502, -38), (-478, -57), (-458, -63), (-524, -44), (-504, -28)):
        out_lamp(x, z)

    # Entities.
    pad = rect(L.WESTMERE_PAD[0], L.WESTMERE_PAD[1], L.WESTMERE_PAD[2], L.WESTMERE_PAD[3])
    avoid = [rect(-546, -534, -74, -58)]
    for pen in (sheep_pen, cow_pen, pig_pen, chicken_yard):
        avoid.append(rect(pen[0], pen[1], pen[2], pen[3]))

    _add_perched_cats(b, perches)
    cat_ai = max(0, 14 - len(perches))
    placed = b.scatter_entity(
        "cat", cat_ai, [pad], min_dist=2.0, avoid_buildings=True, avoid_rects=avoid
    )
    if placed < cat_ai:
        b.scatter_entity(
            "cat", cat_ai - placed, [pad], min_dist=1.4,
            avoid_buildings=True, avoid_rects=avoid,
        )
    for prof in PROFESSIONS_OUTPOST:
        before = b.entity_counts.get("villager", 0)
        b.scatter_entity(
            "villager", 1, [pad], min_dist=2.2, villager_profession=prof,
            avoid_buildings=True, avoid_rects=avoid,
        )
        if b.entity_counts.get("villager", 0) == before:
            b.scatter_entity(
                "villager", 1, [pad], min_dist=1.4, villager_profession=prof,
                avoid_buildings=True, avoid_rects=avoid,
            )
    chicken_w = rect(chicken_yard[0], chicken_yard[1], chicken_yard[2], chicken_yard[3])
    b.scatter_in_pen("chicken", 34, chicken_w, min_dist=1.5)
    for kind, count, pen in (
        ("sheep", 6, sheep_pen),
        ("cow", 5, cow_pen),
        ("pig", 4, pig_pen),
    ):
        wpen = rect(pen[0], pen[1], pen[2], pen[3])
        b.scatter_in_pen(kind, count, wpen, min_dist=2.0)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def build_overlay() -> Overlay:
    b = Overlay()
    for trail in L.TRAILS:
        trail_with_lamps_fixed(b, trail)
    build_bridge(b)
    build_village(b)
    build_outpost(b, mirror=False, z_shift=0)
    build_outpost(b, mirror=True, z_shift=100)
    return b
