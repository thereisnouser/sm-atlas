"""Contract tests for the extracted terrain command family."""
from pathlib import Path
import sys

import pytest

from sm_atlas import cli
from sm_atlas.cli_commands import terrain


# Explicit original default arguments, in the existing dispatch order.
CASES = [
    ("terrain", [], (False, False)),
    ("terrain-probe", ["--world", "7"], (7, 100, 96, False)),
    ("terrain-structure", ["--world", "7"], (7, 500, 30, False)),
    ("terrain-layout", ["--world", "7"], (7, 1000, 8, 64, 25, 128, False)),
    ("terrain-chunks", ["--world", "7"], (7, 5000, 25, False)),
    ("terrain-map", ["--world", "7", "--output", "map.svg"], (7, Path("map.svg"), 5000)),
    ("terrain-decode", ["--world", "7"], (7, 5000, 10, False)),
    ("terrain-payload", ["--world", "7"], (7, 1000, 16, 20, False)),
    ("terrain-tree-probe", ["--world", "7"], (7, 5000, 6, 20, False)),
    ("terrain-codec-probe", ["--world", "7"], (7, 5000, 4, 25, False)),
    ("terrain-mask-probe", ["--world", "7"], (7, 5000, 8, 25, False)),
    ("terrain-density-probe", ["--world", "7"], (7, 5000, 4, 600, 20, False)),
    ("terrain-data-probe", ["--world", "7"], (7, 5000, 20, False)),
    ("terrain-data", ["--world", "7"], (7, 5000, 10, False)),
    ("terrain-data-structure", ["--world", "7"], (7, 5000, 3, 4, 8, False)),
]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_terrain_command_defaults_and_dispatch(monkeypatch, command, flags, expected):
    handler = "run_" + command.replace("-", "_")
    assert getattr(cli, handler) is getattr(terrain, handler)
    calls = []

    def fake(*args):
        calls.append(args)
        return 17

    monkeypatch.setattr(cli, handler, fake)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, "world.db", *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 17
    assert calls == [(Path("world.db"), *expected)]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_terrain_command_missing_save(tmp_path, capsys, monkeypatch, command, flags, expected):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, "missing.db", *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert "error:" in capsys.readouterr().out
    assert not (tmp_path / "map.svg").exists()


def test_terrain_explicit_options():
    args = cli.build_parser().parse_args(
        ["terrain-layout", "world.db", "--world", "7", "--limit", "11",
         "--min-offset", "3", "--max-offset", "19", "--top", "4",
         "--z-limit", "22", "--json"]
    )
    assert (args.world, args.limit, args.min_offset, args.max_offset,
            args.top, args.z_limit, args.json) == (7, 11, 3, 19, 4, 22, True)
