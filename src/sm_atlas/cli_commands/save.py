"""Read-only save discovery, world, portal and table inspection CLI adapters."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from ..database import InvalidSaveFile, SaveDatabase
from ..portals import (
    compare_portal_payloads,
    probe_portals,
    summarize_portal_probe,
)
from ..discovery import find_survival_saves
from ..world_graph import build_world_graph
from ..worlds import WorldDataError, discover_worlds


def register_save_commands(subparsers: argparse._SubParsersAction) -> None:
    saves_parser = subparsers.add_parser(
        "saves",
        help="Find local Survival saves.",
    )
    saves_parser.add_argument(
        "--root",
        type=Path,
        help="Override the Scrap Mechanic User directory.",
    )
    saves_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="Inspect a save database.",
    )
    inspect_parser.add_argument("save", type=Path)
    inspect_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    worlds_parser = subparsers.add_parser(
        "worlds",
        help="Discover worlds stored in GenericData.",
    )
    worlds_parser.add_argument("save", type=Path)
    worlds_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    graph_parser = subparsers.add_parser(
        "graph",
        help="Show portal connections between worlds.",
    )
    graph_parser.add_argument("save", type=Path)
    graph_parser.add_argument(
        "--underground",
        action="store_true",
        help="Only show connections touching an Underground world.",
    )
    graph_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )


def register_portal_commands(subparsers: argparse._SubParsersAction) -> None:
    portal_probe_parser = subparsers.add_parser(
        "portal-probe",
        help="Inspect raw Portal rows and probe the serialized portal blob.",
    )
    portal_probe_parser.add_argument("save", type=Path)
    portal_probe_parser.add_argument(
        "--world",
        type=int,
        help="Only portals touching this world ID.",
    )
    portal_probe_parser.add_argument(
        "--id",
        type=int,
        dest="portal_id",
        help="Only inspect a specific portal ID.",
    )
    portal_probe_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    portal_compare_parser = subparsers.add_parser(
        "portal-compare",
        help="Compare serialized portal payloads sharing the same world/cell side.",
    )
    portal_compare_parser.add_argument("save", type=Path)
    portal_compare_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID used for grouping.",
    )
    portal_compare_parser.add_argument(
        "--side",
        choices=("a", "b"),
        default="a",
        help="Portal side to group by (default: a).",
    )
    portal_compare_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )


def register_table_commands(subparsers: argparse._SubParsersAction) -> None:
    schema_parser = subparsers.add_parser(
        "schema",
        help="Show columns for a save table.",
    )
    schema_parser.add_argument("save", type=Path)
    schema_parser.add_argument("table")

    sample_parser = subparsers.add_parser(
        "sample",
        help="Show safe sample rows from a save table.",
    )
    sample_parser.add_argument("save", type=Path)
    sample_parser.add_argument("table")
    sample_parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Number of rows to show (1-100).",
    )


def run_portal_probe(
    save: Path,
    world_id: int | None,
    portal_id: int | None,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_portal_probe(
            probe_portals(
                database,
                world_id=world_id,
                portal_id=portal_id,
            )
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        KeyError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if not result:
        print("No matching portals.")
        return 0

    for portal in result:
        world_a = portal["world_a"]
        world_b = portal["world_b"]
        print(
            f"Portal {portal['id']}: "
            f"world {world_a['id']} cell={tuple(world_a['cell'])} "
            f"<-> world {world_b['id']} cell={tuple(world_b['cell'])}"
        )
        print(
            f"  blob_size={portal['blob_size']} "
            f"header_matches_columns={portal['header_matches_columns']}"
        )
        print(f"  header={portal['header']}")
        decoded = portal["decoded"]
        print(
            "  decoded_matches_columns="
            f"{portal['decoded_matches_columns']}"
        )
        if decoded is not None:
            print(
                f"  complete={decoded['complete']} "
                f"dimensions={tuple(decoded['dimensions'])}"
            )
            for side_name in ("side_a", "side_b"):
                side = decoded[side_name]
                if side is None:
                    print(f"  {side_name}: unresolved")
                    continue
                print(
                    f"  {side_name}: "
                    f"prefix={side['prefix']} "
                    f"world={side['world_id']} "
                    f"cell={tuple(side['cell'])} "
                    f"position={tuple(side['position'])} "
                    f"rotation={tuple(side['rotation'])}"
                )
            print(
                f"  tail_bit_offset={decoded['tail_bit_offset']} "
                f"tail_bits={decoded['tail_bits']}"
            )
        print(f"  blob_hex={portal['blob_hex']}")

    return 0


def run_portal_compare(
    save: Path,
    world_id: int,
    side: str,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = compare_portal_payloads(
            database,
            world_id=world_id,
            side=side,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        KeyError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if not result:
        print("No matching portal groups.")
        return 0

    for group in result:
        print(
            f"Side {group['side'].upper()} world={group['world_id']} "
            f"cell={tuple(group['cell'])} "
            f"portals={group['count']}"
        )
        if group["opening_a_position_candidate"] is not None:
            print(
                "  opening_a_position_candidate="
                f"{tuple(group['opening_a_position_candidate'])}"
            )
        print(
            "  payload common prefix: "
            f"{group['payload_common_prefix_bytes']} bytes"
        )
        print(
            "  payload common suffix: "
            f"{group['payload_common_suffix_bytes']} bytes"
        )
        print(
            "  prefix_hex="
            f"{group['payload_common_prefix_hex']}"
        )
        print(
            "  suffix_hex="
            f"{group['payload_common_suffix_hex']}"
        )
        print("  members:")
        for member in group["portals"]:
            print(
                f"    id={member['id']} "
                f"other_world={member['other_world']} "
                f"other_cell={tuple(member['other_cell'])} "
                f"blob_size={member['blob_size']}"
            )

    return 0


def run_saves(root: Path | None, as_json: bool) -> int:
    saves = find_survival_saves(root)

    if as_json:
        print(
            json.dumps(
                [save.to_dict() for save in saves],
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if not saves:
        print("No Scrap Mechanic Survival saves found.")
        return 0

    for index, save in enumerate(saves, start=1):
        size_mb = save.size_bytes / (1024 * 1024)
        print(
            f"[{index}] {save.path.stem} "
            f"({size_mb:.1f} MB)\n    {save.path}"
        )

    return 0


def run_inspect(save: Path, as_json: bool) -> int:
    database = SaveDatabase(save)

    try:
        result = database.inspect()
    except (FileNotFoundError, InvalidSaveFile, sqlite3.DatabaseError) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Save: {result['path']}")
    print(f"Size: {result['size_bytes']} bytes")
    print(f"SQLite user_version: {result['user_version']}")
    print(f"Scrap Mechanic signal: {result['sm_signal']}")
    print()

    for table, count in result["tables"].items():
        marker = "*" if table in result["known_tables"] else " "
        print(f"{marker} {table}: {count}")

    return 0


def run_worlds(save: Path, as_json: bool) -> int:
    database = SaveDatabase(save)

    try:
        worlds = discover_worlds(database)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        WorldDataError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(
            json.dumps(
                [world.to_dict() for world in worlds],
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if not worlds:
        print("No world definitions found.")
        return 0

    for world in worlds:
        extra = f" depth={world.depth}" if world.depth is not None else ""
        print(
            f"[{world.world_id}] {world.label} "
            f"({world.kind}{extra})\n"
            f"    class: {world.classname}\n"
            f"    seed: {world.seed}\n"
            f"    file: {world.filename}"
        )

    return 0


def run_graph(
    save: Path,
    underground_only: bool,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        graph = build_world_graph(
            database,
            underground_only=underground_only,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        WorldDataError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(graph.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if not graph.connections:
        print("No matching portal connections found.")
        return 0

    for connection in graph.connections:
        a_position = (
            ""
            if connection.a.position is None
            else f" pos={tuple(round(value, 3) for value in connection.a.position)}"
        )
        b_position = (
            ""
            if connection.b.position is None
            else f" pos={tuple(round(value, 3) for value in connection.b.position)}"
        )
        print(
            f"[portal {connection.portal_id}] "
            f"{connection.a.label} #{connection.a.world_id} "
            f"({connection.a.x}, {connection.a.y}){a_position} "
            f"-> "
            f"{connection.b.label} #{connection.b.world_id} "
            f"({connection.b.x}, {connection.b.y}){b_position}"
        )

    return 0


def run_schema(save: Path, table: str) -> int:
    database = SaveDatabase(save)

    try:
        result = database.schema(table)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        KeyError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def run_sample(save: Path, table: str, limit: int) -> int:
    database = SaveDatabase(save)

    try:
        result = database.sample(table, limit)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        KeyError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0
