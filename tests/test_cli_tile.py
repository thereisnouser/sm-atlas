"""Regression coverage for tile CLI registration and dispatch."""
from pathlib import Path
import sys

import pytest

from sm_atlas import cli
from sm_atlas.cli_commands import tile


TILE = Path("missing.tile")
SAVE = Path("missing.db")
CASES = [
    ("tile-probe", ["missing.tile"], (TILE, False)),
    ("tile-nodes", ["missing.tile"], (TILE, False)),
    ("tile-voxel-probe", ["missing.tile"], (TILE, None, 20, False)),
    ("tile-world-probe", ["missing.db", "missing.tile", "--world", "7", "--node", "9"],
     (SAVE, TILE, 7, 9, None, 5, 1.0, False, None)),
    ("tile-voxel-space", ["missing.tile"], (TILE, None, False, 4)),
    ("tile-object-probe", ["missing.tile"], (TILE, 12, False, None, None, 5.0, 4)),
    ("tile-voxel-walk", ["missing.tile"],
     (TILE, None, None, None, 2, 1, False, False, 4, 5.0, None)),
    ("tile-chunk-probe", ["missing.tile", "--kind", "node"],
     (TILE, "node", None, False, False)),
]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_tile_dispatch(monkeypatch, command, flags, expected):
    handler = "run_" + command.replace("-", "_")
    assert getattr(cli, handler) is getattr(tile, handler)
    calls = []

    def fake(*args):
        calls.append(args)
        return 17

    monkeypatch.setattr(cli, handler, fake)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 17
    assert calls == [expected]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_tile_missing_inputs(tmp_path, capsys, monkeypatch, command, flags, expected):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert "error:" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_tile_ground_registration_order():
    help_text = cli.build_parser().format_help()
    # The first occurrence comes from the ordered subcommand choices.
    commands = [
        "tile-probe", "tile-nodes", "tile-voxel-probe", "tile-world-probe",
        "tile-ground-grid-plan", "tile-ground-lua", "tile-ground-survival",
        "tile-ground-extract", "tile-ground-compare", "tile-ground-profile",
        "tile-ground-hypotheses", "tile-ground-byte-audit",
        "tile-ground-isovalue-audit", "tile-ground-normal-audit",
        "tile-ground-slope-audit", "tile-voxel-space", "tile-object-probe",
        "tile-voxel-walk", "tile-chunk-probe", "portal-probe",
    ]
    positions = [help_text.index(command) for command in commands]
    assert positions == sorted(positions)


def test_tile_world_output_still_requires_json(tmp_path, capsys):
    output = tmp_path / "plan.json"
    assert cli.run_tile_world_probe(SAVE, TILE, 7, 9, None, 5, 1.0, False, output) == 1
    assert "--output requires --json" in capsys.readouterr().out
    assert not output.exists()
