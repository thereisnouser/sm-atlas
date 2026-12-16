"""Shared density primitives retain legacy imports and byte semantics."""
from pathlib import Path

import pytest

from sm_atlas import tile_density, tile_voxel_space, tile_voxel_walk
from sm_atlas import ground_density, tile_world


def test_legacy_and_research_bindings_reference_shared_primitives():
    for module in (tile_voxel_space, tile_voxel_walk, ground_density, tile_world):
        assert module._dimensions is tile_density._dimensions
        assert module._load_density_bytes is tile_density._load_density_bytes
    for module in (tile_voxel_walk, ground_density, tile_world):
        assert module._surface_sample_height is tile_density._surface_sample_height


def test_tile_dimensions_contract():
    assert tile_density._dimensions(Path("example_2x3x2.tile")) == (32, 48, 32)
    with pytest.raises(ValueError, match="tile filename"):
        tile_density._dimensions(Path("example.tile"))


@pytest.mark.parametrize("volume,written,expected", [
    ([15, 0], None, 7 / 15),
    ([255, 0], None, None),
    ([255, 0], [1, 1], 7 / 15),
    ([15, 0], [1, 0], None),
    ([0, 15], [1, 1], None),
])
def test_surface_sample_retains_legacy_and_occupancy_contract(volume, written, expected):
    result = tile_density._surface_sample_height(
        (0, 0, 1), bytearray(volume), (1, 1, 2),
        density_threshold=8, density_bits=4,
        written=None if written is None else bytearray(written),
    )
    assert result == expected


def test_surface_sample_rejects_out_of_bounds():
    assert tile_density._surface_sample_height(
        (0, 0, 0), bytearray([15, 0]), (1, 1, 2),
        density_threshold=8, density_bits=4,
    ) is None
