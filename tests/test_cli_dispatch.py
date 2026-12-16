"""Check that central dispatch covers every registered CLI command."""
import argparse

from sm_atlas import cli


def test_dispatch_registry_matches_parser_and_handler_exports():
    parser = cli.build_parser()
    subparsers = next(
        action for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    )
    registry = cli._command_handlers()
    assert len(registry) == 53
    assert registry.keys() == subparsers.choices.keys()
    for name, (handler, destinations) in registry.items():
        assert handler is getattr(cli, "run_" + name.replace("-", "_"))
        available = {action.dest for action in subparsers.choices[name]._actions}
        assert len(destinations) == len(set(destinations))
        assert set(destinations) == available - {"help"}


def test_registry_uses_current_handler_binding(monkeypatch):
    original = cli._command_handlers()["saves"][0]

    def fake(*args):
        return 17

    monkeypatch.setattr(cli, "run_saves", fake)
    handler, destinations = cli._command_handlers()["saves"]
    assert handler is fake and handler is not original
    assert destinations == ("root", "json")
