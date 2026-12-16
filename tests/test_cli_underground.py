"""Preserve underground CLI dispatch and conservative route flags."""
from pathlib import Path
import sys

import pytest

from sm_atlas import cli
from sm_atlas.cli_commands import underground


SAVE = Path("missing.db")
OUT = Path("map.svg")
BASE = ["missing.db", "--world", "7"]
CASES = [
    ("underground-tunnels", [], (SAVE, 7, 5000, False)),
    ("underground-map", ["--output", "map.svg"], (SAVE, 7, OUT, 5000)),
    ("underground-graph", [], (SAVE, 7, 5000, 4.0, 6.0, 10, False)),
    ("underground-tiles", [], (SAVE, 7, 5000, 30, False)),
    ("underground-layout", [], (SAVE, 7, 5000, False)),
    ("underground-topology", [], (SAVE, 7, 5000, 15, False)),
    ("underground-portals", [], (SAVE, 7, 5000, 4.0, 30, False)),
    ("underground-node", ["--node", "9"], (SAVE, 7, 9, 5000, 4.0, None, 2.0, False)),
    ("underground-navigation", [], (SAVE, 7, 5000, 4.0, 2, 4.0, 4.1, 20, False)),
    ("underground-route", ["--node", "9"], (SAVE, 7, 5000, 9, None, None, False, False)),
    ("underground-route-map", ["--output", "map.svg", "--node", "9"],
     (SAVE, 7, OUT, 5000, 9, None, None, False)),
]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_underground_dispatch(monkeypatch, command, flags, expected):
    handler = "run_" + command.replace("-", "_")
    assert getattr(cli, handler) is getattr(underground, handler)
    calls = []

    def fake(*args):
        calls.append(args)
        return 17

    monkeypatch.setattr(cli, handler, fake)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, *BASE, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 17
    assert calls == [expected]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_underground_missing_save(tmp_path, capsys, monkeypatch, command, flags, expected):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, *BASE, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert "error:" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("command,extra", [
    ("underground-route", []),
    ("underground-route-map", ["--output", "map.svg"]),
])
def test_underground_route_requires_exactly_one_target(command, extra):
    parser = cli.build_parser()
    base = [command, *BASE, *extra]
    for invalid in ([], ["--node", "9", "--tag", "cave"]):
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(base + invalid)
        assert exc.value.code == 2
    args = parser.parse_args(base + ["--tag", "cave"])
    assert args.tag == "cave"
    assert not args.include_vertical_contacts
    args = parser.parse_args(base + ["--tunnel", "passage", "--include-vertical-contacts"])
    assert args.tunnel == "passage"
    assert args.include_vertical_contacts
