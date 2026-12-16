"""Ground command dispatch and mutation opt-in compatibility."""
from pathlib import Path
import sys

import pytest

from sm_atlas import cli
from sm_atlas.cli_commands import ground


PLAN = Path("plan.json")
LOG = Path("hits.log")
TILE = Path("cave.tile")
OUT = Path("out.json")
LUA = Path("probe.lua")
SCRIPT = Path("SurvivalGame.lua")
CASES = [
    ("grid-plan", ["plan.json", "hits.log", "cave.tile", "--output", "out.json"],
     (PLAN, LOG, TILE, OUT, 5)),
    ("lua", ["plan.json", "--output", "probe.lua"], (PLAN, LUA)),
    ("survival", ["plan.json", "SurvivalGame.lua", "--lua", "probe.lua"],
     (PLAN, LUA, SCRIPT, False, False, None, None)),
    ("extract", ["plan.json", "hits.log", "--output", "out.json"],
     (PLAN, LOG, OUT, None)),
    ("compare", ["plan.json", "hits.log"], (PLAN, LOG, False)),
    ("profile", ["plan.json", "hits.log", "cave.tile"], (PLAN, LOG, TILE, 3, False)),
    ("hypotheses", ["plan.json", "hits.log", "cave.tile"],
     (PLAN, LOG, TILE, False, False, False)),
    ("byte-audit", ["plan.json", "hits.log", "cave.tile"], (PLAN, LOG, TILE, 1, False)),
    ("isovalue-audit", ["plan.json", "hits.log", "cave.tile"], (PLAN, LOG, TILE, False, False)),
    ("normal-audit", ["plan.json", "hits.log", "cave.tile"], (PLAN, LOG, TILE, False, False)),
    ("slope-audit", ["plan.json", "hits.log", "cave.tile"], (PLAN, LOG, TILE, False, False)),
]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_ground_command_dispatch(monkeypatch, command, flags, expected):
    handler = "run_tile_ground_" + command.replace("-", "_")
    assert getattr(cli, handler) is getattr(ground, handler)
    calls = []

    def fake(*args):
        calls.append(args)
        return 17

    monkeypatch.setattr(cli, handler, fake)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", "tile-ground-" + command, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 17
    assert calls == [expected]


@pytest.mark.parametrize("command,flags,expected", CASES)
def test_ground_missing_plan_does_not_create_output(
    tmp_path, capsys, monkeypatch, command, flags, expected
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["sm-atlas", "tile-ground-" + command, *flags])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert "error:" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == []


def test_ground_hook_mutation_remains_explicit_and_exclusive():
    parser = cli.build_parser()
    base = ["tile-ground-survival", "plan.json", "SurvivalGame.lua", "--lua", "probe.lua"]
    preview = parser.parse_args(base)
    assert not preview.install and not preview.remove
    assert parser.parse_args(base + ["--install"]).install
    assert parser.parse_args(base + ["--remove"]).remove
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(base + ["--install", "--remove"])
    assert exc.value.code == 2


def test_ground_hypotheses_alternatives_remain_opt_in():
    args = cli.build_parser().parse_args(
        ["tile-ground-hypotheses", "plan.json", "hits.log", "cave.tile",
         "--json", "--include-6-bit", "--tetrahedral"]
    )
    assert args.json and args.include_6_bit and args.tetrahedral
