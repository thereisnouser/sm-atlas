"""Shared tile-density byte access and candidate iso-crossing primitives.

Recorded voxel bytes and occupancy are distinct from physical collision.
The surface estimate is experimental, not a validated game mesh.
"""
from __future__ import annotations

from pathlib import Path
import re
import struct

from .tile_file import (
    InvalidTileFile,
    VOXEL_RECORD_SIZE,
    decompress_lz4_block,
    probe_tile,
)


def _dimensions(path: Path) -> tuple[int, int, int]:
    match = re.search(r"_(\d+)x(\d+)x(\d+)\.tile$", path.name, flags=re.I)
    if match is None:
        raise ValueError("tile filename must end with _WxDxH.tile")
    return tuple(16 * int(value) for value in match.groups())


def _load_density_bytes(
    path: Path,
    dims: tuple[int, int, int],
    *,
    return_written: bool = False,
) -> tuple[bytearray, int] | tuple[bytearray, int, bytearray]:
    """Read byte volume, optionally returning *record occupancy* per voxel.

    A literal 0xFF in a written record is different from an absent record.
    Keep the two-result legacy contract for existing candidate navigation;
    research callers can request the actual occupancy mask.
    """
    sx, sy, sz = dims
    data = path.read_bytes()
    meta = probe_tile(path)
    volume = bytearray(b"\xff") * (sx * sy * sz)
    written = bytearray(sx * sy * sz)
    width_cells = int(meta["width"])

    for chunk in meta["chunks"]:
        if chunk["kind"] != "voxel_terrain":
            continue
        compressed = data[
            chunk["index"]:chunk["index"] + chunk["compressed_size"]
        ]
        decoded = decompress_lz4_block(
            compressed,
            expected_size=chunk["uncompressed_size"],
        )
        if len(decoded) % VOXEL_RECORD_SIZE:
            raise InvalidTileFile("unaligned voxel terrain records")
        if (
            chunk["count"] is not None
            and len(decoded) // VOXEL_RECORD_SIZE != chunk["count"]
        ):
            raise InvalidTileFile("voxel terrain record count mismatch")

        cell_x = int(chunk["cell"]) % width_cells
        cell_y = int(chunk["cell"]) // width_cells

        for off in range(0, len(decoded), VOXEL_RECORD_SIZE):
            bx, by, bz = struct.unpack_from("<3i", decoded, off)
            payload = decoded[off + 12:off + VOXEL_RECORD_SIZE]
            gx0 = cell_x * 64 + bx * 16
            gy0 = cell_y * 64 + by * 16
            gz0 = bz * 16
            zlo = max(0, -gz0)
            zhi = min(16, sz - gz0)
            if zhi <= zlo:
                continue

            # Local byte order established by block-boundary continuity:
            # Z changes fastest, then Y, then X.
            for x in range(16):
                gx = gx0 + x
                if not 0 <= gx < sx:
                    continue
                for y in range(16):
                    gy = gy0 + y
                    if not 0 <= gy < sy:
                        continue
                    start = (gx * sy + gy) * sz + gz0 + zlo
                    source = (x * 16 + y) * 16 + zlo
                    end = start + (zhi - zlo)
                    if any(written[start:end]):
                        raise InvalidTileFile("overlapping voxel terrain records")
                    volume[start:end] = payload[source:source + zhi - zlo]
                    written[start:end] = b"\x01" * (zhi - zlo)

    missing_count = written.count(0)
    if return_written:
        return volume, missing_count, written
    return volume, missing_count


def _surface_sample_height(
    point: tuple[int, int, int],
    volume: bytearray,
    dims: tuple[int, int, int],
    *,
    density_threshold: int,
    density_bits: int,
    written: bytearray | None = None,
) -> float | None:
    """Estimate a vertical density isocrossing, not game collision.

    Optional record occupancy is used by byte-forensic research only.
    Legacy voxel routing deliberately keeps its existing FF behaviour.
    """
    x, y, z = point
    sx, sy, sz = dims
    if not (0 <= x < sx and 0 <= y < sy and 1 <= z < sz):
        return None
    offset = (x * sy + y) * sz
    lower = int(volume[offset + z - 1])
    upper = int(volume[offset + z])
    mask = (1 << density_bits) - 1
    d0, d1 = lower & mask, upper & mask
    missing = (
        (lower == 255 or upper == 255) if written is None
        else not (written[offset + z - 1] and written[offset + z])
    )
    if (
        missing
        or d0 < density_threshold or d1 >= density_threshold
        or d0 <= d1
    ):
        return None
    return (z - 1) + (d0 - density_threshold) / (d0 - d1)
