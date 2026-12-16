from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from .database import InvalidSaveFile, SaveDatabase
from .portals import (
    compare_portal_payloads,
    probe_portals,
    summarize_portal_probe,
)
from .discovery import find_survival_saves
# Keep existing handler imports available from sm_atlas.cli.
from .cli_commands.terrain import (
    register_terrain_commands,
    run_terrain,
    run_terrain_probe,
    run_terrain_structure,
    run_terrain_layout,
    run_terrain_chunks,
    run_terrain_map,
    run_terrain_decode,
    run_terrain_payload,
    run_terrain_tree_probe,
    run_terrain_codec_probe,
    run_terrain_mask_probe,
    run_terrain_density_probe,
    run_terrain_data_probe,
    run_terrain_data,
    run_terrain_data_structure,
)
from .cli_commands.tile import (
    register_tile_inspection_commands,
    register_tile_geometry_commands,
    run_tile_probe,
    run_tile_nodes,
    run_tile_voxel_probe,
    run_tile_voxel_space,
    run_tile_object_probe,
    run_tile_world_probe,
    run_tile_voxel_walk,
    run_tile_chunk_probe,
)
from .cli_commands.ground import (
    register_ground_commands,
    run_tile_ground_survival,
    run_tile_ground_grid_plan,
    run_tile_ground_lua,
    run_tile_ground_profile,
    run_tile_ground_hypotheses,
    run_tile_ground_byte_audit,
    run_tile_ground_isovalue_audit,
    run_tile_ground_normal_audit,
    run_tile_ground_slope_audit,
    run_tile_ground_extract,
    run_tile_ground_compare,
)
from .cli_commands.underground import (
    register_underground_commands,
    run_underground_tunnels,
    run_underground_map,
    run_underground_graph,
    run_underground_tiles,
    run_underground_layout,
    run_underground_topology,
    run_underground_portals,
    run_underground_node,
    run_underground_navigation,
    run_underground_route,
    run_underground_route_map,
)
from .world_graph import build_world_graph
from .worlds import WorldDataError, discover_worlds


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sm-atlas",
        description="Inspect Scrap Mechanic save files.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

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

    register_tile_inspection_commands(subparsers)

    register_ground_commands(subparsers)

    register_tile_geometry_commands(subparsers)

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

    register_terrain_commands(subparsers)

    register_underground_commands(subparsers)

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

    return parser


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


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "saves":
        raise SystemExit(run_saves(args.root, args.json))

    if args.command == "inspect":
        raise SystemExit(run_inspect(args.save, args.json))

    if args.command == "tile-probe":
        raise SystemExit(
            run_tile_probe(
                args.tile,
                args.json,
            )
        )

    if args.command == "tile-nodes":
        raise SystemExit(
            run_tile_nodes(
                args.tile,
                args.json,
            )
        )

    if args.command == "tile-voxel-probe":
        raise SystemExit(
            run_tile_voxel_probe(
                args.tile,
                args.cell,
                args.examples,
                args.json,
            )
        )

    if args.command == "tile-ground-survival":
        raise SystemExit(
            run_tile_ground_survival(
                args.plan, args.lua, args.game_script,
                args.install, args.remove, args.navigation_save, args.portal_id,
            )
        )

    if args.command == "tile-ground-grid-plan":
        raise SystemExit(
            run_tile_ground_grid_plan(
                args.plan, args.log, args.tile, args.output, args.size,
            )
        )

    if args.command == "tile-ground-lua":
        raise SystemExit(
            run_tile_ground_lua(args.plan, args.output)
        )

    if args.command == "tile-ground-extract":
        raise SystemExit(
            run_tile_ground_extract(
                args.plan, args.game_log, args.output,
                args.logs_dir,
            )
        )

    if args.command == "tile-ground-compare":
        raise SystemExit(
            run_tile_ground_compare(args.plan, args.log, args.json)
        )

    if args.command == "tile-ground-profile":
        raise SystemExit(
            run_tile_ground_profile(
                args.plan, args.log, args.tile, args.z_margin, args.json,
            )
        )

    if args.command == "tile-ground-hypotheses":
        raise SystemExit(
            run_tile_ground_hypotheses(
                args.plan, args.log, args.tile, args.json,
                args.include_6_bit, args.tetrahedral,
            )
        )

    if args.command == "tile-ground-byte-audit":
        raise SystemExit(
            run_tile_ground_byte_audit(
                args.plan, args.log, args.tile, args.radius, args.json,
            )
        )

    if args.command == "tile-ground-isovalue-audit":
        raise SystemExit(
            run_tile_ground_isovalue_audit(
                args.plan, args.log, args.tile,
                args.json, args.include_6_bit,
            )
        )

    if args.command == "tile-ground-normal-audit":
        raise SystemExit(
            run_tile_ground_normal_audit(
                args.plan, args.log, args.tile, args.json,
                args.include_6_bit,
            )
        )

    if args.command == "tile-ground-slope-audit":
        raise SystemExit(
            run_tile_ground_slope_audit(
                args.plan, args.log, args.tile, args.json,
                args.include_6_bit,
            )
        )

    if args.command == "tile-world-probe":
        raise SystemExit(
            run_tile_world_probe(
                args.save, args.tile, args.world, args.node,
                args.edge, args.density_bits, args.match_tolerance,
                args.json, args.output,
            )
        )

    if args.command == "tile-voxel-space":
        raise SystemExit(
            run_tile_voxel_space(
                args.tile,
                args.density_threshold,
                args.json,
                args.density_bits,
            )
        )

    if args.command == "tile-object-probe":
        raise SystemExit(
            run_tile_object_probe(
                args.tile,
                args.examples,
                args.json,
                args.from_socket,
                args.to_socket,
                args.radius,
                args.density_bits,
            )
        )

    if args.command == "tile-voxel-walk":
        raise SystemExit(
            run_tile_voxel_walk(
                args.tile,
                args.from_socket,
                args.to_socket,
                args.density_threshold,
                args.headroom,
                args.max_step,
                args.json,
                args.elevation_details,
                args.density_bits,
                args.socket_radius,
                args.max_surface_gradient,
            )
        )

    if args.command == "tile-chunk-probe":
        raise SystemExit(
            run_tile_chunk_probe(
                args.tile,
                args.kind,
                args.cell,
                args.full_hex,
                args.json,
            )
        )

    if args.command == "portal-probe":
        raise SystemExit(
            run_portal_probe(
                args.save,
                args.world,
                args.portal_id,
                args.json,
            )
        )

    if args.command == "portal-compare":
        raise SystemExit(
            run_portal_compare(
                args.save,
                args.world,
                args.side,
                args.json,
            )
        )

    if args.command == "worlds":
        raise SystemExit(run_worlds(args.save, args.json))

    if args.command == "graph":
        raise SystemExit(
            run_graph(
                args.save,
                args.underground,
                args.json,
            )
        )

    if args.command == "terrain":
        raise SystemExit(
            run_terrain(
                args.save,
                args.underground,
                args.json,
            )
        )

    if args.command == "terrain-probe":
        raise SystemExit(
            run_terrain_probe(
                args.save,
                args.world,
                args.limit,
                args.max_offset,
                args.json,
            )
        )

    if args.command == "terrain-structure":
        raise SystemExit(
            run_terrain_structure(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-layout":
        raise SystemExit(
            run_terrain_layout(
                args.save,
                args.world,
                args.limit,
                args.min_offset,
                args.max_offset,
                args.top,
                args.z_limit,
                args.json,
            )
        )

    if args.command == "terrain-chunks":
        raise SystemExit(
            run_terrain_chunks(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-map":
        raise SystemExit(
            run_terrain_map(
                args.save,
                args.world,
                args.output,
                args.limit,
            )
        )

    if args.command == "terrain-decode":
        raise SystemExit(
            run_terrain_decode(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-payload":
        raise SystemExit(
            run_terrain_payload(
                args.save,
                args.world,
                args.limit,
                args.max_offset,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-tree-probe":
        raise SystemExit(
            run_terrain_tree_probe(
                args.save,
                args.world,
                args.limit,
                args.max_depth,
                args.top,
                args.json,
            )
        )

    if args.command == "terrain-codec-probe":
        raise SystemExit(
            run_terrain_codec_probe(
                args.save,
                args.world,
                args.limit,
                args.max_body_offset,
                args.top,
                args.json,
            )
        )

    if args.command == "terrain-mask-probe":
        raise SystemExit(
            run_terrain_mask_probe(
                args.save,
                args.world,
                args.limit,
                args.max_offset,
                args.top,
                args.json,
            )
        )

    if args.command == "terrain-density-probe":
        raise SystemExit(
            run_terrain_density_probe(
                args.save,
                args.world,
                args.limit,
                args.max_byte_offset,
                args.max_pairs,
                args.top,
                args.json,
            )
        )

    if args.command == "terrain-data-probe":
        raise SystemExit(
            run_terrain_data_probe(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-data":
        raise SystemExit(
            run_terrain_data(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.json,
            )
        )

    if args.command == "terrain-data-structure":
        raise SystemExit(
            run_terrain_data_structure(
                args.save,
                args.world,
                args.limit,
                args.examples,
                args.depth,
                args.max_items,
                args.json,
            )
        )

    if args.command == "underground-tunnels":
        raise SystemExit(
            run_underground_tunnels(
                args.save,
                args.world,
                args.limit,
                args.json,
            )
        )

    if args.command == "underground-map":
        raise SystemExit(
            run_underground_map(
                args.save,
                args.world,
                args.output,
                args.limit,
            )
        )

    if args.command == "underground-graph":
        raise SystemExit(
            run_underground_graph(
                args.save,
                args.world,
                args.limit,
                args.region_tolerance,
                args.endpoint_tolerance,
                args.top,
                args.json,
            )
        )

    if args.command == "underground-tiles":
        raise SystemExit(
            run_underground_tiles(
                args.save,
                args.world,
                args.limit,
                args.top,
                args.json,
            )
        )

    if args.command == "underground-layout":
        raise SystemExit(
            run_underground_layout(
                args.save,
                args.world,
                args.limit,
                args.json,
            )
        )

    if args.command == "underground-topology":
        raise SystemExit(
            run_underground_topology(
                args.save,
                args.world,
                args.limit,
                args.top,
                args.json,
            )
        )

    if args.command == "underground-portals":
        raise SystemExit(
            run_underground_portals(
                args.save,
                args.world,
                args.limit,
                args.attach_tolerance,
                args.top,
                args.json,
            )
        )

    if args.command == "underground-node":
        raise SystemExit(
            run_underground_node(
                args.save,
                args.world,
                args.node,
                args.limit,
                args.attach_tolerance,
                args.tile,
                args.socket_match_tolerance,
                args.json,
            )
        )

    if args.command == "underground-navigation":
        raise SystemExit(
            run_underground_navigation(
                args.save,
                args.world,
                args.limit,
                args.attach_tolerance,
                args.min_template_placements,
                args.cluster_step,
                args.match_tolerance,
                args.top,
                args.json,
            )
        )

    if args.command == "underground-route":
        raise SystemExit(
            run_underground_route(
                args.save,
                args.world,
                args.limit,
                args.node,
                args.tag,
                args.tunnel,
                args.include_vertical_contacts,
                args.json,
            )
        )

    if args.command == "underground-route-map":
        raise SystemExit(
            run_underground_route_map(
                args.save,
                args.world,
                args.output,
                args.limit,
                args.node,
                args.tag,
                args.tunnel,
                args.include_vertical_contacts,
            )
        )

    if args.command == "schema":
        raise SystemExit(run_schema(args.save, args.table))

    if args.command == "sample":
        raise SystemExit(run_sample(args.save, args.table, args.limit))


if __name__ == "__main__":
    main()