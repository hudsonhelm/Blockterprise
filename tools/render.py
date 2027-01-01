#!/usr/bin/env python3
"""Render a generated world to PNG with headless Chunky.

The helper builds a complete Chunky scene description, discovers the world's
populated chunks from its region file headers, runs the bundled Chunky CLI and
copies the finished snapshot to the requested output path.  It refuses to report
success for an essentially blank image.

Camera can be given explicitly (``--pos`` + ``--target``) or derived from a
bounding box (``--view top|bottom|side|port|bow|front|iso|iso-aft|iso-bow``
+ ``--bbox``), optionally with ``--roll`` (degrees).

Examples
--------
    python tools/render.py build/spike renders/spike.png \\
        --pos 36 96 46 --target 6 65 6 --spp 16

    python tools/render.py build/starblock renders/m1-side.png \\
        --view side --bbox -152,0,-70,152,71,70

Chunky camera convention used here (verified against a control render):
    yaw   = atan2(dz, -dx)
    pitch = -acos(-dy / dist)
where (dx, dy, dz) = target - position.  Pitch 0 looks straight down,
-pi/2 looks horizontally forward and -pi looks straight up.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CHUNKY_DIR = REPO_ROOT / "tools" / "chunky"
JAVA_EXE = REPO_ROOT / "tools" / "java" / "bin" / ("java.exe" if os.name == "nt" else "java")
CHUNKY_JAR = CHUNKY_DIR / "ChunkyLauncher.jar"

# Scene settings taken from a working 2.5.0-snapshot scene.  World, camera and
# chunk list are filled in per render.  yClipMin/yClipMax *must* cover the
# world; Chunky silently produces an empty octree if they are left at 0.
BASE_SCENE: dict = {
    "sdfVersion": 10,
    "exposure": 1.0,
    "postprocess": "GAMMA",
    "outputMode": "PNG",
    "branchCount": 1,
    "rayDepth": 4,
    "pathTrace": True,
    "dumpFrequency": 500,
    "saveSnapshots": True,
    "emittersEnabled": True,
    "emitterIntensity": 1.0,
    "fancierTranslucency": False,
    "transmissivityCap": 1.0,
    "sunSamplingStrategy": "FAST",
    "waterShadingStrategy": "SIMPLEX",
    "waterOpacity": 0.42,
    "waterVisibility": 2.0,
    "useCustomWaterColor": False,
    "simplexWaterShader": {
        "iterations": 4,
        "frequency": 0.4,
        "amplitude": 0.025,
        "animationSpeed": 1.0,
    },
    "fog": {
        "mode": "UNIFORM",
        "uniformDensity": 0.0,
        "skyFogDensity": 1.0,
        "layers": [],
        "color": {"red": 0.0, "green": 0.0, "blue": 0.0},
        "fastFog": True,
    },
    "biomeColorsEnabled": True,
    "biomeBlendingRadius": 3,
    "transparentSky": False,
    "waterWorldEnabled": False,
    "waterWorldHeight": 0.0,
    "waterWorldHeightOffsetEnabled": False,
    "waterWorldClipEnabled": False,
    "hideUnknownBlocks": False,
    "sun": {
        "altitude": 1.0471975511965976,
        "azimuth": 1.2566370614359172,
        "intensity": 1.25,
        "luminosity": 100.0,
        "apparentBrightness": 1.25,
        "radius": 0.03,
        "modifySunTexture": False,
        "color": {"red": 1.0, "green": 1.0, "blue": 1.0},
        "apparentColor": {"red": 1.0, "green": 1.0, "blue": 1.0},
        "importanceSampling": {"chance": 0.1, "radius": 1.2},
        "drawTexture": True,
    },
    "sky": {
        "skyYaw": 0.0,
        "skyPitch": 0.0,
        "skyRoll": 0.0,
        "skyMirrored": True,
        "skyExposure": 1.0,
        "skyLight": 1.0,
        "apparentSkyLight": 1.0,
        "mode": "SIMULATED",
        "horizonOffset": 0.0,
        "cloudsEnabled": False,
        "cloudSize": 12.0,
        "cloudOffset": {"x": 0.0, "y": 128.0, "z": 0.0},
        "gradient": [
            {
                "color": {
                    "red": 0.043137254901960784,
                    "green": 0.6705882352941176,
                    "blue": 0.7803921568627451,
                },
                "pos": 0.0,
            },
            {
                "color": {
                    "red": 0.4588235294117647,
                    "green": 0.6666666666666666,
                    "blue": 1.0,
                },
                "pos": 1.0,
            },
        ],
        "color": {"red": 0.0, "green": 0.0, "blue": 0.0},
        "simulatedSky": "Preetham",
        "skyCacheResolution": 128,
    },
    "cameraPresets": {},
    "materials": {},
    "octreeImplementation": "NODE",
    "emitterSamplingStrategy": "NONE",
    "preventNormalEmitterWithSampling": True,
    "animationTime": 0.0,
    "renderer": "PATH_TRACER",
    "previewRenderer": "PREVIEW_RENDERER",
    "renderActors": False,
    "entityLoadingPreferences": {
        "se.llbit.chunky.entity.SquidEntity": True,
        "se.llbit.chunky.entity.PlayerEntity": True,
        "se.llbit.chunky.entity.BeaconBeam": True,
        "se.llbit.chunky.entity.PaintingEntity": True,
        "se.llbit.chunky.entity.PigEntity": True,
        "se.llbit.chunky.entity.Book": True,
        "se.llbit.chunky.entity.MooshroomEntity": True,
        "se.llbit.chunky.entity.SheepEntity": True,
        "se.llbit.chunky.entity.CowEntity": True,
        "se.llbit.chunky.entity.ArmorStand": True,
        "se.llbit.chunky.entity.ChickenEntity": True,
        "other": True,
    },
    "bvhImplementation": "SAH_MA",
    "additionalData": {},
}


def discover_chunks(
    world_dir: Path,
    chunk_area: tuple[int, int, int, int] | None = None,
) -> list[list[int]]:
    """Return occupied [chunk_x, chunk_z] pairs from overworld region headers.

    ``chunk_area`` (block coordinates ``x0, z0, x1, z1``) limits the list to
    chunks intersecting that rectangle, which keeps renders of large worlds
    (such as the M7 Home Region) from loading every chunk into memory.
    """
    region_dir = world_dir / "dimensions" / "minecraft" / "overworld" / "region"
    if not region_dir.is_dir():
        raise FileNotFoundError(f"no overworld region folder: {region_dir}")

    chunks: list[list[int]] = []
    if chunk_area is not None:
        ax0, az0, ax1, az1 = chunk_area
        cmin_x, cmax_x = ax0 >> 4, ax1 >> 4
        cmin_z, cmax_z = az0 >> 4, az1 >> 4
    for region_path in sorted(region_dir.glob("r.*.*.mca")):
        match = re.fullmatch(r"r\.(-?\d+)\.(-?\d+)\.mca", region_path.name)
        if not match:
            continue
        rx, rz = int(match.group(1)), int(match.group(2))
        with region_path.open("rb") as fh:
            header = fh.read(4096)
        if len(header) < 4096:
            continue
        for index in range(1024):
            location = struct.unpack_from(">I", header, index * 4)[0]
            if location == 0:
                continue
            local_x, local_z = index % 32, index // 32
            cx, cz = rx * 32 + local_x, rz * 32 + local_z
            if chunk_area is not None and not (
                cmin_x <= cx <= cmax_x and cmin_z <= cz <= cmax_z
            ):
                continue
            chunks.append([cx, cz])
    return sorted(chunks, key=lambda c: (c[1], c[0]))


def chunky_classpath() -> str:
    """Build the runtime classpath used by the bundled Chunky launcher."""
    lib_dir = CHUNKY_DIR / "lib"
    cores = sorted(lib_dir.glob("chunky-core-*.jar"))
    if not cores:
        raise FileNotFoundError(f"chunky-core jar not found in {lib_dir}")
    # Pick the newest core (e.g. 2.5.0 snapshot over 2.4.6), plus its libraries.
    core = cores[-1]
    jars = [core] + [
        jar for jar in sorted(lib_dir.glob("*.jar"))
        if jar != core and not jar.name.startswith("chunky-core-")
    ]
    return os.pathsep.join(str(jar) for jar in jars)


def look_at(pos: tuple[float, float, float], target: tuple[float, float, float]) -> tuple[float, float]:
    """Return Chunky (yaw, pitch) for a camera at pos looking at target."""
    dx, dy, dz = (target[i] - pos[i] for i in range(3))
    distance = math.sqrt(dx * dx + dy * dy + dz * dz)
    if distance == 0:
        raise ValueError("camera position and target must differ")
    pitch = -math.acos(max(-1.0, min(1.0, -dy / distance)))
    yaw = math.atan2(dz, -dx)
    return yaw, pitch


def parse_bbox(text: str) -> tuple[float, float, float, float, float, float]:
    parts = [float(p) for p in text.replace(" ", ",").split(",") if p]
    if len(parts) != 6:
        raise argparse.ArgumentTypeError("bbox must be x0,y0,z0,x1,y1,z1")
    x0, x1 = sorted((parts[0], parts[3]))
    y0, y1 = sorted((parts[1], parts[4]))
    z0, z1 = sorted((parts[2], parts[5]))
    return x0, y0, z0, x1, y1, z1


def camera_for_view(
    view: str,
    bbox: tuple[float, float, float, float, float, float],
    fov: float,
    width: int,
    height: int,
    roll: float = 0.0,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Compute camera position and look-at target for a standard view."""
    x0, y0, z0, x1, y1, z1 = bbox
    center = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
    size_x, size_y, size_z = x1 - x0, y1 - y0, z1 - z0

    vfov = math.radians(fov)
    hfov = 2.0 * math.atan(math.tan(vfov / 2.0) * width / height)
    margin = 1.12

    def fit(horizontal_extent: float, vertical_extent: float, depth_radius: float) -> float:
        # Distance is measured from the bbox centre.  The near plane is
        # ``distance - depth_radius`` from the camera, so add the depth radius
        # after fitting the screen-plane extents; otherwise perspective clips
        # the parts of the ship nearest the camera (e.g. nacelles in side view).
        frame = margin * max(
            (horizontal_extent / 2.0) / max(math.tan(hfov / 2.0), 1e-6),
            (vertical_extent / 2.0) / max(math.tan(vfov / 2.0), 1e-6),
        )
        return depth_radius + frame

    if view == "top":  # from +Y, screen horizontal = Z, screen vertical = X
        if abs(math.sin(roll)) > 0.5:  # rolled 90 deg: X horizontal, Z vertical
            distance = fit(size_x, size_z, size_y / 2.0)
        else:
            distance = fit(size_z, size_x, size_y / 2.0)
        direction = (0.0, 1.0, 0.0)
    elif view == "bottom":  # from -Y, looking up at the keel/underside
        if abs(math.sin(roll)) > 0.5:  # rolled 90 deg: X horizontal, Z vertical
            distance = fit(size_x, size_z, size_y / 2.0)
        else:
            distance = fit(size_z, size_x, size_y / 2.0)
        direction = (0.0, -1.0, 0.0)
    elif view == "side":  # from +Z (starboard), screen horizontal = X, vertical = Y
        distance = fit(size_x, size_y, size_z / 2.0)
        direction = (0.0, 0.0, 1.0)
    elif view == "port":  # from -Z (port), screen horizontal = X, vertical = Y
        distance = fit(size_x, size_y, size_z / 2.0)
        direction = (0.0, 0.0, -1.0)
    elif view == "bow":  # from +X (bow), looking aft; screen horizontal = -Z, vertical = Y
        distance = fit(size_z, size_y, size_x / 2.0)
        direction = (1.0, 0.0, 0.0)
    elif view == "front":  # from -X (stern/aft), screen horizontal = Z, vertical = Y
        distance = fit(size_z, size_y, size_x / 2.0)
        direction = (-1.0, 0.0, 0.0)
    elif view in ("iso", "iso-aft", "iso-bow"):
        # Quarter views: fit the projected bounding-box corners exactly so the
        # ship fills the frame instead of using the conservative bounding sphere.
        sign_x = 1.0 if view == "iso-bow" else -1.0
        raw = (sign_x, 0.45, 1.0)
        length = math.sqrt(sum(c * c for c in raw))
        direction = tuple(c / length for c in raw)
        # Camera basis (signs only affect which corner is which, not extents).
        up_w = (0.0, 1.0, 0.0)
        right = (
            up_w[1] * direction[2] - up_w[2] * direction[1],
            up_w[2] * direction[0] - up_w[0] * direction[2],
            up_w[0] * direction[1] - up_w[1] * direction[0],
        )
        rlen = math.sqrt(sum(c * c for c in right)) or 1.0
        right = tuple(c / rlen for c in right)
        up_cam = (
            direction[1] * right[2] - direction[2] * right[1],
            direction[2] * right[0] - direction[0] * right[2],
            direction[0] * right[1] - direction[1] * right[0],
        )
        half_x, half_y, half_z = size_x / 2.0, size_y / 2.0, size_z / 2.0
        tan_h = max(math.tan(hfov / 2.0), 1e-6)
        tan_v = max(math.tan(vfov / 2.0), 1e-6)
        # Exact perspective fit: for each bbox corner, distance >= depth toward
        # camera + margin * max(horizontal/tan_h, vertical/tan_v).
        distance = 0.0
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    corner = (sx * half_x, sy * half_y, sz * half_z)
                    depth = sum(corner[i] * direction[i] for i in range(3))
                    h = abs(sum(corner[i] * right[i] for i in range(3)))
                    v = abs(sum(corner[i] * up_cam[i] for i in range(3)))
                    req = depth + margin * max(h / tan_h, v / tan_v)
                    if req > distance:
                        distance = req
    else:  # pragma: no cover - argparse restricts choices
        raise ValueError(f"unknown view: {view}")

    pos = tuple(center[i] + direction[i] * distance for i in range(3))
    return pos, center  # type: ignore[return-value]


def build_scene(
    *,
    name: str,
    world_dir: Path,
    chunks: list[list[int]],
    pos: tuple[float, float, float],
    target: tuple[float, float, float],
    fov: float,
    width: int,
    height: int,
    spp: int,
    y_min: int,
    y_max: int,
    roll: float = 0.0,
) -> dict:
    yaw, pitch = look_at(pos, target)
    scene = json.loads(json.dumps(BASE_SCENE))
    scene.update(
        {
            "name": name,
            "width": width,
            "height": height,
            "fullWidth": width,
            "fullHeight": height,
            "cropX": 0,
            "cropY": 0,
            "spp": 0,
            "sppTarget": spp,
            "renderTime": 0,
            "yClipMin": y_min,
            "yClipMax": y_max,
            "yMin": y_min,
            "yMax": y_max,
            "world": {
                "path": str(world_dir.resolve()),
                "dimension": "minecraft:overworld",
            },
            "camera": {
                "name": name,
                "lockCamera": False,
                "position": {"x": pos[0], "y": pos[1], "z": pos[2]},
                "orientation": {"roll": roll, "pitch": pitch, "yaw": yaw},
                "projectionMode": "PINHOLE",
                "fov": fov,
                "dof": "Infinity",
                "focalOffset": 10.0,
                "shift": {"x": 0.0, "y": 0.0},
                "apertureShape": "CIRCLE",
            },
            "chunkList": chunks,
        }
    )
    return scene


def check_png(path: Path) -> tuple[str, bool]:
    """Return (summary, looks_blank)."""
    import numpy as np
    from PIL import Image

    image = Image.open(path).convert("RGB")
    array = np.asarray(image)
    flat = array.reshape(-1, 3)
    std = flat.std(axis=0)
    unique = len(np.unique(flat, axis=0))
    summary = (
        f"{image.width}x{image.height}, colors={unique}, "
        f"std=({std[0]:.1f},{std[1]:.1f},{std[2]:.1f})"
    )
    looks_blank = unique < 32 or float(std.max()) < 4.0
    return summary, looks_blank


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a world to PNG with headless Chunky.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("world", type=Path, help="world folder, e.g. build/spike or build/starblock")
    parser.add_argument("out", type=Path, help="output PNG path, e.g. renders/spike.png")
    parser.add_argument("--pos", nargs=3, type=float, metavar=("X", "Y", "Z"), help="camera position")
    parser.add_argument("--target", nargs=3, type=float, metavar=("X", "Y", "Z"), help="look-at point")
    parser.add_argument(
        "--view",
        choices=["top", "bottom", "side", "port", "bow", "front", "iso", "iso-aft", "iso-bow"],
        help="standard view (needs --bbox)",
    )
    parser.add_argument("--bbox", type=parse_bbox, help="x0,y0,z0,x1,y1,z1 for --view")
    parser.add_argument("--fov", type=float, default=70.0, help="vertical field of view in degrees (default: 70)")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--spp", type=int, default=16, help="samples per pixel (default: 16)")
    parser.add_argument("--roll", type=float, default=0.0, help="camera roll in degrees (default: 0)")
    parser.add_argument("--name", help="scene name (default: output file stem)")
    parser.add_argument("--threads", type=int, default=min(os.cpu_count() or 4, 12))
    parser.add_argument("--memory", default="4G", help="JVM max heap (default: 4G)")
    parser.add_argument(
        "--chunk-area",
        nargs=4,
        type=int,
        metavar=("X0", "Z0", "X1", "Z1"),
        help="only load chunks intersecting this block-coordinate rectangle",
    )
    parser.add_argument("--y-min", type=int, default=-64, help="vertical clip minimum (default: -64)")
    parser.add_argument("--y-max", type=int, default=320, help="vertical clip maximum (default: 320)")
    parser.add_argument("--allow-blank", action="store_true", help="treat a uniform image as success")
    parser.add_argument("--verbose", action="store_true", help="print Chunky log path and captured log")
    args = parser.parse_args(argv)

    world_dir: Path = args.world
    if not (world_dir / "level.dat").is_file():
        parser.error(f"not a world folder (missing level.dat): {world_dir}")
    if not CHUNKY_JAR.is_file():
        parser.error(f"Chunky launcher not found: {CHUNKY_JAR}")
    if not JAVA_EXE.is_file():
        java = shutil.which("java")
        if java is None:
            parser.error(f"Java not found at {JAVA_EXE} and not on PATH")
        java_exe = Path(java)
    else:
        java_exe = JAVA_EXE

    if args.view:
        if not args.bbox:
            parser.error("--view requires --bbox x0,y0,z0,x1,y1,z1")
        pos, target = camera_for_view(
            args.view, args.bbox, args.fov, args.width, args.height, roll=math.radians(args.roll)
        )
    else:
        if not args.pos or not args.target:
            parser.error("give either --pos and --target, or --view and --bbox")
        pos = tuple(args.pos)
        target = tuple(args.target)

    if args.width <= 0 or args.height <= 0 or args.spp <= 0:
        parser.error("--width, --height and --spp must be positive")

    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", args.name or args.out.stem)
    scratch = REPO_ROOT / "renders" / "_tmp" / name
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)

    chunk_area = None
    if args.chunk_area:
        x0, z0, x1, z1 = args.chunk_area
        chunk_area = (min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
    chunks = discover_chunks(world_dir, chunk_area)
    if not chunks:
        parser.error(f"no populated chunks found in {world_dir}")

    scene = build_scene(
        name=name,
        world_dir=world_dir,
        chunks=chunks,
        pos=pos,
        target=target,
        fov=args.fov,
        width=args.width,
        height=args.height,
        spp=args.spp,
        y_min=args.y_min,
        y_max=args.y_max,
        roll=math.radians(args.roll),
    )
    scene_path = scratch / f"{name}-scene.json"
    scene_path.write_text(json.dumps(scene, indent=2), encoding="utf-8")

    log_path = scratch / "render.log"
    # Invoke the renderer main class directly so --memory actually controls
    # the render JVM (the launcher otherwise forces its own saved 1G default).
    command = [
        str(java_exe),
        f"-Xmx{args.memory}",
        f"-Dchunky.home={CHUNKY_DIR}",
        "-Dprism.order=sw",
        "-classpath",
        chunky_classpath(),
        "se.llbit.chunky.main.Chunky",
        "-render",
        str(scene_path),
        "-target",
        str(args.spp),
        "-threads",
        str(args.threads),
        "-f",
    ]
    with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
        completed = subprocess.run(
            command,
            cwd=str(CHUNKY_DIR),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if completed.returncode != 0:
        print(f"Chunky failed with exit code {completed.returncode}; log: {log_path}", file=sys.stderr)
        print("\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]), file=sys.stderr)
        return completed.returncode

    snapshot = scratch / "snapshots" / f"{name}-{args.spp}.png"
    if not snapshot.is_file():
        print(f"snapshot not produced: {snapshot}; log: {log_path}", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(snapshot, args.out)

    summary, blank = check_png(args.out)
    yaw, pitch = look_at(pos, target)
    print(
        f"rendered {args.out} ({summary}) "
        f"chunks={len(chunks)} pos=(%.2f, %.2f, %.2f) yaw=%.3f pitch=%.3f"
        % (pos[0], pos[1], pos[2], yaw, pitch)
    )
    if args.verbose:
        print(f"scene: {scene_path}\nlog:   {log_path}")
        print(log_path.read_text(encoding="utf-8", errors="replace"))
    if blank and not args.allow_blank:
        print(
            f"warning: image looks blank ({summary}); scene/log in {scratch}",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
