"""Experimental fixed tetrahedral interpolation of recorded voxel bytes.

Split every unit cube along its (0,0,0) to (1,1,1) body diagonal.
This is one explicit alternative to trilinear interpolation, NOT the game's
mesher. The scalar values and thresholds remain unverified hypotheses.
"""
from __future__ import annotations

from math import ceil, floor, isfinite


def tetrahedral_floor_crossings(
    volume: bytearray, dims: tuple[int, int, int], *,
    local_x: float, local_y: float, z_min: float, z_max: float,
    bits: int, sample_shift_x: float, sample_shift_y: float,
    sample_shift_z: float, written: bytearray | None = None,
) -> list[float]:
    """Find all falling crossings along a vertical ray, without height fitting."""
    if bits not in (4, 5, 6):
        raise ValueError("density bits must be 4, 5 or 6")
    if not (isfinite(z_min) and isfinite(z_max) and z_min < z_max):
        raise ValueError("invalid z-ray interval")
    x, y = local_x - sample_shift_x, local_y - sample_shift_y
    sx, sy, sz = dims
    if not (0 <= x <= sx - 1 and 0 <= y <= sy - 1):
        return []
    x0, y0 = floor(x), floor(y)
    fx, fy = x - x0, y - y0
    mask, threshold = (1 << bits) - 1, 1 << (bits - 1)

    def density(z: int, fz: float) -> float | None:
        fractions = (fx, fy, fz)
        order = sorted(range(3), key=lambda axis: -fractions[axis])
        a, b, c = (fractions[axis] for axis in order)
        pos = [x0, y0, z]
        total = 0.0
        for step, weight in enumerate((1 - a, a - b, b - c, c)):
            if step:
                pos[order[step - 1]] += 1
            if weight <= 1e-12:
                continue
            xx, yy, zz = pos
            if not (0 <= xx < sx and 0 <= yy < sy and 0 <= zz < sz):
                return None
            index = (xx * sy + yy) * sz + zz
            if (written is not None and not written[index]) or (
                written is None and volume[index] == 255
            ):
                return None
            total += (volume[index] & mask) * weight
        return total

    hits = []
    # Within a voxel cube the vertical ray changes tetrahedron precisely
    # at fz=fx or fz=fy. Between those knots the scalar field is affine.
    for z in range(
        max(0, floor(z_min - sample_shift_z) - 1),
        min(sz - 2, ceil(z_max - sample_shift_z)) + 1,
    ):
        knots = sorted({0.0, fx, fy, 1.0})
        values = [density(z, knot) for knot in knots]
        for a, b, low, high in zip(knots, knots[1:], values, values[1:]):
            if low is None or high is None or not low >= threshold > high:
                continue
            root = z + sample_shift_z + a + (b - a) * (low - threshold) / (low - high)
            if z_min - 1e-6 <= root <= z_max + 1e-6:
                hits.append(round(root, 6))
    return sorted(set(hits), reverse=True)
