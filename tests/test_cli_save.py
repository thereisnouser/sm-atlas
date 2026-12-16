"""Compatibility checks for save, world, portal and table CLI adapters."""
from pathlib import Path
import sys

import pytest

from sm_atlas import cli
from sm_atlas.cli_commands import save


MISSING = Path("missing.db")
CASES = [
    ("saves", [], (None, False)),
    ("inspect", ["missing.db"], (MISSING, False)),
    ("worlds", ["missing.db"], (MISSING, False)),
    ("graph", ["missing.db"], (MISSING, False, False)),
    ("portal-probe", ["missing.db"], (MISSING, None, None, False)),
    ("portal-compare", ["missing.db", "--world", "7"], (MISSING, 7, "a", False)),
    ("schema", ["missing.db", "GenericData"], (MISSING, "GenericData")),
    ("sample", ["missing.db", "GenericData"], (MISSING, "GenericData", 5)),
]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_save_dispatch(monkeypatch, command, flags, expected):
    handler = "run_" + command.replace("-", "_")
    assert getattr(cli, handler) is getattr(save, handler)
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


@pytest.mark.parametrize("command,flags,expected", CASES[1:])
def test_missing_save_does_not_create_database(
    tmp_path, capsys, monkeypatch, command, flags, expected
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", command, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert "error:" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_save_portal_table_registration_order():
    help_text = cli.build_parser().format_help()
    commands = [
        "saves", "inspect", "worlds", "graph", "tile-probe", "portal-probe",
        "portal-compare", "terrain", "underground-tunnels", "schema", "sample",
    ]
    positions = [help_text.index(command) for command in commands]
    assert positions == sorted(positions)


def test_explicit_portal_and_discovery_options():
    parser = cli.build_parser()
    args = parser.parse_args(
        ["portal-probe", "missing.db", "--world", "7", "--id", "9", "--json"]
    )
    assert (args.world, args.portal_id, args.json) == (7, 9, True)
    args = parser.parse_args(["saves", "--root", "local", "--json"])
    assert args.root == Path("local") and args.json
    args = parser.parse_args(
        ["portal-compare", "missing.db", "--world", "7", "--side", "b", "--json"]
    )
    assert args.side == "b" and args.json
