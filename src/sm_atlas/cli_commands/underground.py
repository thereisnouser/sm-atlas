"""Saved underground structure, map and candidate-route CLI adapters."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from ..database import InvalidSaveFile, SaveDatabase
from ..underground_graph import build_underground_graph
from ..underground_layout import summarize_underground_layout
from ..underground_map import (
    write_underground_map,
    write_underground_route_map,
)
from ..underground_navigation import build_navigation_candidate_graph
from ..underground_portals import (
    summarize_saved_tunnel_portals,
    summarize_underground_node,
)
from ..underground_routes import find_transit_route
from ..underground_tile_catalog import summarize_underground_tiles
from ..underground_topology import build_layout_topology
from ..underground_tunnels import summarize_underground_tunnels


def register_underground_commands(subparsers: argparse._SubParsersAction) -> None:
    underground_parser = subparsers.add_parser(
        "underground-tunnels",
        help="Summarize saved underground tunnel polylines.",
    )
    underground_parser.add_argument("save", type=Path)
    underground_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_map_parser = subparsers.add_parser(
        "underground-map",
        help="Render saved underground tunnel polylines as SVG.",
    )
    underground_map_parser.add_argument("save", type=Path)
    underground_map_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to render.",
    )
    underground_map_parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="SVG output path.",
    )
    underground_map_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )

    underground_graph_parser = subparsers.add_parser(
        "underground-graph",
        help="Build a conservative 3D connectivity graph for an underground world.",
    )
    underground_graph_parser.add_argument("save", type=Path)
    underground_graph_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_graph_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_graph_parser.add_argument(
        "--region-tolerance",
        type=float,
        default=4.0,
        help="Maximum 3D endpoint/spawner distance to a region in meters.",
    )
    underground_graph_parser.add_argument(
        "--endpoint-tolerance",
        type=float,
        default=6.0,
        help="Maximum 3D distance for clustering free tunnel endpoints.",
    )
    underground_graph_parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of highest-degree graph nodes to show.",
    )
    underground_graph_parser.add_argument(
        "--json",
        action="store_true",
        help="Print full machine-readable graph JSON.",
    )

    underground_tiles_parser = subparsers.add_parser(
        "underground-tiles",
        help="Resolve underground tile UUIDs to semantic tile names.",
    )
    underground_tiles_parser.add_argument("save", type=Path)
    underground_tiles_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_tiles_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_tiles_parser.add_argument(
        "--top",
        type=int,
        default=30,
        help="Number of most-used tile placements to show (1-200).",
    )
    underground_tiles_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_layout_parser = subparsers.add_parser(
        "underground-layout",
        help="Reconstruct logical underground structures and validate tile dimensions.",
    )
    underground_layout_parser.add_argument("save", type=Path)
    underground_layout_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_layout_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_layout_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_topology_parser = subparsers.add_parser(
        "underground-topology",
        help="Build a 3D face-contact graph of reconstructed underground tiles.",
    )
    underground_topology_parser.add_argument("save", type=Path)
    underground_topology_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_topology_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_topology_parser.add_argument(
        "--top",
        type=int,
        default=15,
        help="Number of highest-degree layout nodes to show.",
    )
    underground_topology_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_portals_parser = subparsers.add_parser(
        "underground-portals",
        help="Infer observed tile portals from saved tunnel endpoints.",
    )
    underground_portals_parser.add_argument("save", type=Path)
    underground_portals_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_portals_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_portals_parser.add_argument(
        "--attach-tolerance",
        type=float,
        default=4.0,
        help="Maximum endpoint-to-tile distance in meters.",
    )
    underground_portals_parser.add_argument(
        "--top",
        type=int,
        default=30,
        help="Number of tile/rotation portal profiles to show.",
    )
    underground_portals_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_node_parser = subparsers.add_parser(
        "underground-node",
        help="Inspect one reconstructed underground node and its portal endpoints.",
    )
    underground_node_parser.add_argument("save", type=Path)
    underground_node_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID containing the node.",
    )
    underground_node_parser.add_argument(
        "--node",
        type=int,
        required=True,
        help="Reconstructed underground node ID.",
    )
    underground_node_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_node_parser.add_argument(
        "--attach-tolerance",
        type=float,
        default=4.0,
        help="Maximum tunnel endpoint-to-tile distance in meters.",
    )
    underground_node_parser.add_argument(
        "--tile",
        type=Path,
        help="Original .tile file used by this node; enables exact socket matching.",
    )
    underground_node_parser.add_argument(
        "--socket-match-tolerance",
        type=float,
        default=2.0,
        help="Maximum socket-to-saved-endpoint distance in meters.",
    )
    underground_node_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_navigation_parser = subparsers.add_parser(
        "underground-navigation",
        help="Build a conservative portal-matched navigation candidate graph.",
    )
    underground_navigation_parser.add_argument("save", type=Path)
    underground_navigation_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    underground_navigation_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    underground_navigation_parser.add_argument(
        "--attach-tolerance",
        type=float,
        default=4.0,
        help="Maximum tunnel endpoint-to-tile distance in meters.",
    )
    underground_navigation_parser.add_argument(
        "--min-template-placements",
        type=int,
        default=2,
        help="Independent placements required to learn a portal template.",
    )
    underground_navigation_parser.add_argument(
        "--cluster-step",
        type=float,
        default=4.0,
        help="Canonical portal clustering grid in meters.",
    )
    underground_navigation_parser.add_argument(
        "--match-tolerance",
        type=float,
        default=4.1,
        help="Maximum distance between opposing learned portals.",
    )
    underground_navigation_parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of highest-degree navigation nodes to show.",
    )
    underground_navigation_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_route_parser = subparsers.add_parser(
        "underground-route",
        help="Find a shortest candidate route through the underground transit graph.",
    )
    underground_route_parser.add_argument("save", type=Path)
    underground_route_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to route through.",
    )
    underground_route_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    route_target = underground_route_parser.add_mutually_exclusive_group(
        required=True,
    )
    route_target.add_argument(
        "--node",
        type=int,
        help="Route to a specific transit node ID.",
    )
    route_target.add_argument(
        "--tag",
        help="Route to the nearest transit tile matching a semantic tag/name.",
    )
    route_target.add_argument(
        "--tunnel",
        help="Route to the nearest saved tunnel of this type.",
    )
    underground_route_parser.add_argument(
        "--include-vertical-contacts",
        action="store_true",
        help="Allow direct Z face contacts in addition to X/Y contacts and tunnels.",
    )
    underground_route_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    underground_route_map_parser = subparsers.add_parser(
        "underground-route-map",
        help="Render an underground map with a highlighted candidate route.",
    )
    underground_route_map_parser.add_argument("save", type=Path)
    underground_route_map_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to route through.",
    )
    underground_route_map_parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="SVG output path.",
    )
    underground_route_map_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    route_map_target = (
        underground_route_map_parser.add_mutually_exclusive_group(
            required=True,
        )
    )
    route_map_target.add_argument(
        "--node",
        type=int,
        help="Route to a specific transit node ID.",
    )
    route_map_target.add_argument(
        "--tag",
        help="Route to the nearest transit tile matching a semantic tag/name.",
    )
    route_map_target.add_argument(
        "--tunnel",
        help="Route to the nearest saved tunnel of this type.",
    )
    underground_route_map_parser.add_argument(
        "--include-vertical-contacts",
        action="store_true",
        help="Allow direct Z face contacts in addition to X/Y contacts and tunnels.",
    )


def run_underground_tunnels(
    save: Path,
    world_id: int,
    limit: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_underground_tunnels(
            database,
            world_id=world_id,
            limit=limit,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Terrain row: {result['row_id']}")
    print(f"Depth: {result['depth']}")
    print(f"World path: {result['world_path']}")
    print(f"Seed: {result['seed']}")
    print(f"Tunnels: {result['tunnels']}")
    print(f"Points: {result['points']}")
    print(f"Total 3D length: {result['total_length']:.1f} m")
    print(f"Tunnel types: {result['tunnel_types']}")
    print(f"Geometry bounds: {result.get('geometry_bounds')}")

    return 0


def run_underground_map(
    save: Path,
    world_id: int,
    output: Path,
    limit: int,
) -> int:
    database = SaveDatabase(save)

    try:
        result = write_underground_map(
            database,
            world_id=world_id,
            output=output,
            limit=limit,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    print(f"World: {result['world_id']}")
    print(f"Tunnels: {result['tunnels']}")
    print(f"Points: {result['points']}")
    print(f"Total 3D length: {result['total_length']:.1f} m")
    print(f"Tunnel types: {result['tunnel_types']}")
    print(f"Caves: {result['caves']['count']}")
    print(f"Pockets: {result['pockets']['count']}")
    print(f"Spawners: {result['spawners']['count']}")
    print(f"Spawner tags: {result['spawners']['tags']}")
    print(f"Tunnel bounds: {result.get('geometry_bounds')}")
    print(
        "Combined bounds: "
        f"{result.get('combined_geometry_bounds')}"
    )
    print(f"SVG: {result['output']}")

    return 0


def run_underground_graph(
    save: Path,
    world_id: int,
    limit: int,
    region_tolerance: float,
    endpoint_tolerance: float,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        graph = build_underground_graph(
            database,
            world_id=world_id,
            limit=limit,
            region_tolerance=region_tolerance,
            endpoint_tolerance=endpoint_tolerance,
        )
        result = (
            graph.to_dict()
            if as_json
            else graph.summary(top_hubs=top)
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Regions: {result['regions']}")
    print(f"Nodes: {result['nodes']}")
    print(f"Edges: {result['edges']}")
    print(f"Node kinds: {result['node_kinds']}")
    print(f"Tunnel types: {result['tunnel_types']}")
    print(f"Edge roles: {result['edge_roles']}")
    print(
        "Graph semantics: "
        f"corridors={result['corridor_edges']}, "
        f"veins={result['vein_edges']}, "
        f"unknown={result['unknown_edges']}"
    )
    print(
        "Navigation graph ready: "
        f"{result['navigation_graph_ready']}"
    )
    print(
        "Endpoint attachment: "
        f"regions={result['region_endpoints']}, "
        f"free={result['free_endpoints']}"
    )
    print(
        "Spawners: "
        f"attached={result['attached_spawners']}, "
        f"unattached={result['unattached_spawners']}"
    )
    print(
        "Connectivity: "
        f"all_components={result['connected_components']}, "
        f"active_components={result['active_components']}, "
        f"active_nodes={result['active_nodes']}, "
        f"largest_active={result['largest_active_component_nodes']} nodes, "
        f"isolated={result['isolated_nodes']}, "
        f"dead_ends={result['dead_ends']}, "
        f"self_loops={result['self_loops']}"
    )
    print(
        "Active component sizes: "
        f"{result['active_component_size_histogram']}"
    )
    print(f"Degree histogram: {result['degree_histogram']}")

    if result["top_hubs"]:
        print("Top graph hubs:")
        for node in result["top_hubs"]:
            print(
                f"  node={node['id']} "
                f"kind={node['kind']} "
                f"degree={node['degree']} "
                f"xyz=({node['x']}, {node['y']}, {node['z']}) "
                f"caves={node['caves']} "
                f"pockets={node['pockets']} "
                f"spawners={node['spawners']}"
            )

    return 0


def run_underground_tiles(
    save: Path,
    world_id: int,
    limit: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_underground_tiles(
            database,
            world_id=world_id,
            limit=limit,
            top=top,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Terrain row: {result['row_id']}")
    print(f"Catalog entries: {result['catalog_entries']}")
    print(
        "Tile list coverage: "
        f"{result['known_tile_list_entries']}/"
        f"{result['tile_list_entries']} known "
        f"({result['unknown_tile_list_entries']} unknown)"
    )
    print(
        "Placement coverage: "
        f"{result['known_placements']}/"
        f"{result['placements']} known "
        f"({result['unknown_placements']} unknown)"
    )
    print(f"Families: {result['family_counts']}")
    print(f"Name tags: {result['name_tag_counts']}")

    if result["notable_tiles"]:
        print()
        print("Notable tiles:")
        for tile in result["notable_tiles"]:
            tags = ",".join(tile["name_tags"]) or "-"
            print(
                f"  index={tile['tile_index']} "
                f"family={tile['family']} "
                f"tags={tags} "
                f"name={tile['name']} "
                f"uuid={tile['uuid']}"
            )

    if result["top_tiles"]:
        print()
        print("Most-used placements:")
        for tile in result["top_tiles"]:
            tags = ",".join(tile["name_tags"]) or "-"
            name = tile["name"] or "<unknown>"
            print(
                f"  count={tile['placements']} "
                f"index={tile['tile_index']} "
                f"kind={tile['piece_kind']} "
                f"family={tile['family'] or '-'} "
                f"tags={tags} "
                f"name={name}"
            )

    if result["unknown_tile_list"]:
        print()
        print("Unknown tile-list entries:")
        for tile in result["unknown_tile_list"]:
            print(
                f"  index={tile['tile_index']} "
                f"uuid={tile['uuid']}"
            )

    return 0


def run_underground_layout(
    save: Path,
    world_id: int,
    limit: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_underground_layout(
            database,
            world_id=world_id,
            limit=limit,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Terrain row: {result['row_id']}")
    print(f"Cave fragments: {result['cave_fragments']}")
    print(f"Logical structures: {result['logical_structures']}")
    print(f"Structure families: {result['structure_families']}")
    print(
        "Complete structures: "
        f"{result['complete_structures']}/"
        f"{result['logical_structures']}"
    )
    print(
        "Dimension-matched structures: "
        f"{result['dimension_matched_structures']}/"
        f"{result['logical_structures']}"
    )

    pocket_reconstruction = result["pocket_reconstruction"]
    print(f"Pocket fragments: {pocket_reconstruction['fragments']}")
    print(
        "Logical pocket placements: "
        f"{pocket_reconstruction['logical_placements']}"
    )
    print(
        "Split pocket placements: "
        f"{pocket_reconstruction['split_placements']}"
    )
    print(
        "Complete pocket placements: "
        f"{pocket_reconstruction['complete']}/"
        f"{pocket_reconstruction['logical_placements']}"
    )
    print(
        "Pocket source coverage: "
        f"{pocket_reconstruction['source_complete']}/"
        f"{pocket_reconstruction['logical_placements']}"
    )
    print(
        "Pocket dimension matches: "
        f"{pocket_reconstruction['dimensions_match']}/"
        f"{pocket_reconstruction['logical_placements']}"
    )
    print(
        "Pocket fragment histogram: "
        f"{pocket_reconstruction['fragment_count_histogram']}"
    )
    print(
        "Explicit passage placements: "
        f"{pocket_reconstruction['explicit_passage_placements']}"
    )
    print(
        "Pocket semantic counts: "
        f"{pocket_reconstruction['semantic_counts']}"
    )

    if result["structures"]:
        print()
        print("Logical cave/elevator structures:")
        for structure in result["structures"]:
            print(
                f"  id={structure['id']} "
                f"family={structure['family']} "
                f"name={structure['name']} "
                f"fragments={structure['fragments']}/"
                f"{structure['expected_fragments']} "
                f"rotation={structure['rotation']} "
                f"complete={structure['complete']} "
                f"dimensions_match={structure['dimensions_match']} "
                f"size={structure['size']} "
                f"bounds={structure['bounds']}"
            )

    if pocket_reconstruction["failure_examples"]:
        print()
        print("Pocket reconstruction failures:")
        for failure in pocket_reconstruction["failure_examples"]:
            print(
                f"  id={failure['id']} "
                f"name={failure['name']} "
                f"rotation={failure['rotation']} "
                f"fragments={failure['fragments']} "
                f"source_complete={failure['source_complete']} "
                f"source_overlap_chunks={failure['source_overlap_chunks']} "
                f"dimensions_match={failure['dimensions_match']} "
                f"origin_chunks={failure['origin_chunks']}"
            )

    return 0


def run_underground_topology(
    save: Path,
    world_id: int,
    limit: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        topology = build_layout_topology(
            database,
            world_id=world_id,
            limit=limit,
        )
        result = topology.summary(top=top)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Logical nodes: {result['nodes']}")
    print(f"Face contacts: {result['contacts']}")
    print(f"Families: {result['families']}")
    print(f"Semantic roles: {result['roles']}")
    print(f"Contact axes: {result['contact_axes']}")
    print(f"Contact pairs: {result['contact_pairs']}")
    print(
        "Face-contact connectivity: "
        f"components={result['components']}, "
        f"largest={result['largest_component']} nodes, "
        f"isolated={result['isolated_nodes']}"
    )
    print(f"Face-contact degree histogram: {result['degree_histogram']}")
    print(
        "Saved tunnel links: "
        f"{result['tunnel_links']} "
        f"types={result['tunnel_types']}"
    )
    print(f"Tunnel endpoint roles: {result['tunnel_pairs']}")
    print(
        "Tunnel endpoint attachment: "
        f"attached={result['attached_tunnel_endpoints']}, "
        f"unattached={result['unattached_tunnel_endpoints']}"
    )
    print(
        "Combined candidate connectivity: "
        f"components={result['combined_components']}, "
        f"largest={result['combined_largest_component']} nodes, "
        f"isolated={result['combined_isolated_nodes']}"
    )
    print(
        "Combined degree histogram: "
        f"{result['combined_degree_histogram']}"
    )
    print(
        "Horizontal-only face connectivity: "
        f"components={result['horizontal_components']}, "
        f"largest={result['horizontal_largest_component']} nodes, "
        f"isolated={result['horizontal_isolated_nodes']}"
    )
    print(
        "Horizontal + tunnels connectivity: "
        f"components={result['horizontal_combined_components']}, "
        f"largest={result['horizontal_combined_largest_component']} nodes, "
        f"isolated={result['horizontal_combined_isolated_nodes']}"
    )
    print(f"Elevator nodes: {result['elevator_nodes']}")
    print(
        "Elevator face-contact components: "
        f"{result['elevator_components']}"
    )
    print(
        "Elevator combined components: "
        f"{result['combined_elevator_components']}"
    )
    print(
        "Elevator reachable: "
        f"{result['elevator_reachable_nodes']} nodes "
        f"roles={result['elevator_reachable_roles']}"
    )

    if result["combined_isolated"]:
        print("Combined isolated nodes:")
        for node in result["combined_isolated"]:
            tags = ",".join(node["tags"]) or "-"
            print(
                f"  node={node['id']} "
                f"role={node['role']} "
                f"family={node['family']} "
                f"tags={tags} "
                f"center={node['center']} "
                f"name={node['name']}"
            )

    if result["top_hubs"]:
        print("Top layout hubs:")
        for node in result["top_hubs"]:
            print(
                f"  node={node['id']} "
                f"role={node['role']} "
                f"degree={node['degree']} "
                f"component={node['component']} "
                f"center={node['center']} "
                f"name={node['name']}"
            )

    return 0


def run_underground_portals(
    save: Path,
    world_id: int,
    limit: int,
    attach_tolerance: float,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_saved_tunnel_portals(
            database,
            world_id=world_id,
            limit=limit,
            attach_tolerance=attach_tolerance,
            top=top,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Logical nodes: {result['logical_nodes']}")
    print(f"Observed tunnel endpoints: {result['observed_endpoints']}")
    print(f"Nodes with endpoints: {result['nodes_with_endpoints']}")
    print(f"Inference methods: {result['methods']}")
    print(f"World exit faces: {result['world_faces']}")
    print(f"Canonical faces: {result['canonical_faces']}")
    print(f"Ray-distance buckets: {result['ray_distance_buckets']}")
    print(
        "Old nearest-face buckets: "
        f"{result['nearest_distance_buckets']}"
    )
    print(f"Endpoint roles: {result['endpoint_roles']}")

    if result["profiles"]:
        print()
        print("Canonical portal profiles:")
        for profile in result["profiles"]:
            tags = ",".join(profile["tags"]) or "-"
            print(
                f"  endpoints={profile['endpoints']} "
                f"placements={profile['placements_with_endpoints']} "
                f"rotations={profile['rotations']} "
                f"family={profile['family']} "
                f"tags={tags} "
                f"faces={profile['canonical_faces']} "
                f"name={profile['tile_name']}"
            )
            print(
                "    clusters4m: "
                f"{profile['portal_clusters_4m']}"
            )
            if profile["repeated_clusters_4m"]:
                print(
                    "    repeated4m: "
                    f"{profile['repeated_clusters_4m']}"
                )

    if result["furthest_ray_examples"]:
        print()
        print("Furthest endpoint-to-exit examples:")
        for endpoint in result["furthest_ray_examples"]:
            print(
                f"  tunnel={endpoint['tunnel_id']}:{endpoint['side']} "
                f"node={endpoint['node_id']} "
                f"method={endpoint['method']} "
                f"world_face={endpoint['world_face']} "
                f"canonical_face={endpoint['canonical_face']} "
                f"ray_distance={endpoint['ray_distance']} "
                f"canonical_uv=("
                f"{endpoint['canonical_u']}, "
                f"{endpoint['canonical_v']}) "
                f"rotation={endpoint['rotation']} "
                f"name={endpoint['tile_name']}"
            )

    return 0


def run_underground_node(
    save: Path,
    world_id: int,
    node_id: int,
    limit: int,
    attach_tolerance: float,
    tile: Path | None,
    socket_match_tolerance: float,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_underground_node(
            database,
            world_id=world_id,
            node_id=node_id,
            limit=limit,
            attach_tolerance=attach_tolerance,
            tile_path=tile,
            socket_match_tolerance=socket_match_tolerance,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    node = result["node"]
    print(
        f"World {result['world_id']} node {node['id']}: "
        f"role={node['role']} family={node['family']} "
        f"rotation={node['rotation']}"
    )
    print(f"  name={node['name']}")
    print(f"  uuid={node['tile_uuid']}")
    print(f"  tags={node['tags']}")
    print(f"  bounds={node['bounds']}")
    print(f"  center={node['center']}")

    print("  saved world portals:")
    if not result["saved_world_portals"]:
        print("    none")
    for portal in result["saved_world_portals"]:
        print(
            f"    portal={portal['portal_id']}:{portal['side']} "
            f"position={portal['position']} "
            f"rotation={portal['rotation']} "
            f"dimensions={portal['dimensions']}"
        )

    print("  observed tunnel endpoints:")
    if not result["observed_tunnel_endpoints"]:
        print("    none")
    for endpoint in result["observed_tunnel_endpoints"]:
        print(
            f"    tunnel={endpoint['tunnel_id']}:{endpoint['side']} "
            f"method={endpoint['method']} "
            f"endpoint={endpoint['endpoint']} "
            f"portal={endpoint['portal']} "
            f"world_face={endpoint['world_face']} "
            f"canonical={endpoint['canonical_face']} "
            f"uv=({endpoint['canonical_u']}, "
            f"{endpoint['canonical_v']}) "
            f"ray_distance={endpoint['ray_distance']}"
        )

    socket_matches = result["tile_socket_matches"]
    if socket_matches is not None:
        print("  tile socket matching:")
        print(
            f"    sockets={socket_matches['sockets']} "
            f"saved_endpoints={socket_matches['saved_endpoints']} "
            f"matched={socket_matches['matched']} "
            f"exact={socket_matches['exact_matches']} "
            f"near={socket_matches['near_matches']} "
            f"tolerance={socket_matches['socket_match_tolerance']}m"
        )
        for match in socket_matches["matches"]:
            print(
                f"    tunnel={match['tunnel_id']}:{match['tunnel_side']} "
                f"<-> cell={match['cell']} node={match['node']} "
                f"type={match['socket_type']} "
                f"tile_pos={match['tile_position']} "
                f"world_pos={match['world_position']} "
                f"error={match['distance']}m "
                f"quality={match['quality']}"
            )
        if socket_matches["unmatched_sockets"]:
            print(
                "    unmatched tile sockets="
                f"{len(socket_matches['unmatched_sockets'])}"
            )
        if socket_matches["unmatched_saved_endpoints"]:
            print(
                "    unmatched saved endpoints="
                f"{len(socket_matches['unmatched_saved_endpoints'])}"
            )

    return 0


def run_underground_navigation(
    save: Path,
    world_id: int,
    limit: int,
    attach_tolerance: float,
    min_template_placements: int,
    cluster_step: float,
    match_tolerance: float,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        graph = build_navigation_candidate_graph(
            database,
            world_id=world_id,
            limit=limit,
            attach_tolerance=attach_tolerance,
            min_template_placements=min_template_placements,
            cluster_step=cluster_step,
            match_tolerance=match_tolerance,
        )
        result = graph.summary(top=top)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"World: {result['world_id']}")
    print(f"Logical nodes: {result['nodes']}")
    print(f"Raw face contacts: {result['face_contacts']}")
    print(
        "Learned portal templates: "
        f"{result['learned_templates']} "
        f"across {result['learned_tile_types']} tile types"
    )
    print(
        "Portal-matched contacts: "
        f"{result['portal_matched_contacts']} "
        f"({result['portal_matches']} portal matches)"
    )
    print(f"Portal pair roles: {result['portal_pair_roles']}")
    print(
        "Edge evidence: "
        f"saved_tunnel_pairs={result['saved_tunnel_pairs']}, "
        f"portal_only={result['portal_only_pairs']}, "
        f"tunnel_only={result['tunnel_only_pairs']}, "
        f"both={result['both_pair_types']}, "
        f"navigation_pairs={result['navigation_pairs']}"
    )
    diagnostics = result["contact_diagnostics"]
    print(
        "Template coverage on face contacts: "
        f"both_tiles={diagnostics['both_tile_templates']}, "
        f"one_tile={diagnostics['one_tile_template']}, "
        f"none={diagnostics['no_tile_templates']}"
    )
    print(
        "Contact-face template coverage: "
        f"left={diagnostics['left_face_templates']}, "
        f"right={diagnostics['right_face_templates']}, "
        f"both={diagnostics['both_face_templates']}"
    )
    print(
        "Opposing portal min-distance buckets: "
        f"{diagnostics['min_distance_buckets']}"
    )
    print(
        "Both-face role pairs: "
        f"{diagnostics['both_face_roles']}"
    )

    transit_horizontal = result["transit_horizontal"]
    print(
        "Transit candidate (X/Y contacts + tunnels): "
        f"nodes={transit_horizontal['nodes']}, "
        f"contacts={transit_horizontal['contact_pairs']}, "
        f"tunnels={transit_horizontal['saved_tunnel_pairs']}, "
        f"pairs={transit_horizontal['candidate_pairs']}, "
        f"components={transit_horizontal['components']}, "
        f"largest={transit_horizontal['largest_component']}, "
        f"isolated={transit_horizontal['isolated_nodes']}"
    )
    print(
        "Transit elevator reach (X/Y): "
        f"{transit_horizontal['elevator_reachable_nodes']}/"
        f"{transit_horizontal['nodes']} "
        f"roles={transit_horizontal['elevator_reachable_roles']} "
        f"unreachable={transit_horizontal['elevator_unreachable_roles']}"
    )

    transit_all = result["transit_all_faces"]
    print(
        "Transit candidate (all face contacts + tunnels): "
        f"nodes={transit_all['nodes']}, "
        f"contacts={transit_all['contact_pairs']}, "
        f"tunnels={transit_all['saved_tunnel_pairs']}, "
        f"pairs={transit_all['candidate_pairs']}, "
        f"components={transit_all['components']}, "
        f"largest={transit_all['largest_component']}, "
        f"isolated={transit_all['isolated_nodes']}"
    )
    print(
        "Transit elevator reach (all faces): "
        f"{transit_all['elevator_reachable_nodes']}/"
        f"{transit_all['nodes']} "
        f"roles={transit_all['elevator_reachable_roles']} "
        f"unreachable={transit_all['elevator_unreachable_roles']}"
    )

    if diagnostics["closest_unmatched"]:
        print("Closest unmatched face contacts:")
        for contact in diagnostics["closest_unmatched"]:
            print(
                f"  nodes={contact['left']}<->{contact['right']} "
                f"axis={contact['axis']} "
                f"roles={contact['roles']} "
                f"faces={contact['left_face']}<->{contact['right_face']} "
                f"distance={contact['distance']} "
                f"left={contact['left_name']} "
                f"right={contact['right_name']}"
            )

    print(
        "Navigation candidate connectivity: "
        f"components={result['components']}, "
        f"largest={result['largest_component']} nodes, "
        f"isolated={result['isolated_nodes']}"
    )
    print(f"Elevator nodes: {result['elevator_nodes']}")
    print(
        "Elevator reachable: "
        f"{result['elevator_reachable_nodes']} nodes "
        f"roles={result['elevator_reachable_roles']}"
    )

    if result["isolated"]:
        print("Navigation-isolated nodes:")
        for node in result["isolated"]:
            tags = ",".join(node["tags"]) or "-"
            print(
                f"  node={node['id']} "
                f"role={node['role']} "
                f"family={node['family']} "
                f"tags={tags} "
                f"center={node['center']} "
                f"name={node['name']}"
            )

    if result["top_hubs"]:
        print("Top navigation hubs:")
        for node in result["top_hubs"]:
            print(
                f"  node={node['id']} "
                f"degree={node['degree']} "
                f"role={node['role']} "
                f"center={node['center']} "
                f"name={node['name']}"
            )

    return 0


def run_underground_route(
    save: Path,
    world_id: int,
    limit: int,
    target_node: int | None,
    target_tag: str | None,
    target_tunnel: str | None,
    include_vertical_contacts: bool,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        route, lookup = find_transit_route(
            database,
            world_id=world_id,
            limit=limit,
            include_vertical_contacts=include_vertical_contacts,
            target_node=target_node,
            target_tag=target_tag,
            target_tunnel_type=target_tunnel,
        )
        result = route.to_dict(lookup)
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    mode = (
        "X/Y/Z contacts + saved tunnels"
        if include_vertical_contacts
        else "X/Y contacts + saved tunnels"
    )
    print(f"World: {result['world_id']}")
    print(f"Route model: {mode}")
    print(f"Start elevator node: {result['start_node']}")
    print(
        f"Start source: {result['start_source']} "
        f"point={result['start_point']} "
        f"portal={result['start_portal']}"
    )
    print(
        "Target: "
        f"{result['target_kind']}={result['target_value']} "
        f"node={result['target_node']}"
    )
    if result["target_tunnel"] is not None:
        tunnel = result["target_tunnel"]
        print(
            "Target tunnel: "
            f"id={tunnel['id']} "
            f"type={tunnel['type']} "
            f"length={tunnel['length']}m "
            f"entry_node={tunnel['entry_node']} "
            f"other_node={tunnel['other_node']}"
        )
    print(
        "Route evidence: "
        f"{result['route_evidence']} "
        f"(candidate_contacts={result['candidate_contacts']})"
    )
    print(
        "Candidate route cost to target entrance: "
        f"{result['total_cost']}m "
        f"segments={len(result['segments'])} "
        f"kinds={result['edge_kinds']} "
        f"breakdown={result['cost_breakdown']}"
    )

    print("Route segments:")
    for index, segment in enumerate(
        result["segments"],
        start=1,
    ):
        if segment["kind"] == "tunnel":
            detail = (
                f"tunnel id={segment['tunnel_id']} "
                f"type={segment['tunnel_type']}"
            )
        elif segment["kind"] == "intra_tile":
            detail = (
                f"inside tile node="
                f"{segment['layout_node_id']} (proxy)"
            )
        else:
            detail = (
                f"direct contact axis={segment['axis']}"
            )

        print(
            f"  [{index}] {detail} "
            f"cost={segment['weight']}m "
            f"from={segment['from_point']} "
            f"to={segment['to_point']}"
        )

    if result["target_tunnel"] is not None:
        tunnel = result["target_tunnel"]
        print(
            "Target entrance reached: "
            f"node={tunnel['entry_node']}. "
            f"Enter tunnel id={tunnel['id']} "
            f"type={tunnel['type']} "
            f"toward node={tunnel['other_node']}."
        )
        print(
            "If traversed end-to-end: "
            f"candidate cost={tunnel['full_traverse_cost']}m"
        )

    return 0


def run_underground_route_map(
    save: Path,
    world_id: int,
    output: Path,
    limit: int,
    target_node: int | None,
    target_tag: str | None,
    target_tunnel: str | None,
    include_vertical_contacts: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = write_underground_route_map(
            database,
            world_id=world_id,
            output=output,
            limit=limit,
            include_vertical_contacts=include_vertical_contacts,
            target_node=target_node,
            target_tag=target_tag,
            target_tunnel_type=target_tunnel,
        )
    except (
        FileNotFoundError,
        InvalidSaveFile,
        sqlite3.DatabaseError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    print(f"World: {result['world_id']}")
    print(f"Route map: {result['output']}")
    print(
        "Target: "
        f"{result['target_kind']}={result['target_value']} "
        f"node={result['target_node']}"
    )
    if result["target_tunnel"] is not None:
        tunnel = result["target_tunnel"]
        print(
            "Target tunnel: "
            f"id={tunnel['id']} "
            f"type={tunnel['type']} "
            f"entry_node={tunnel['entry_node']} "
            f"other_node={tunnel['other_node']}"
        )
    print(
        "Route evidence: "
        f"{result['route_evidence']} "
        f"(candidate_contacts={result['candidate_contacts']})"
    )
    print(
        "Candidate route cost to target entrance: "
        f"{result['total_cost']}m "
        f"segments={len(result['segments'])} "
        f"kinds={result['edge_kinds']} "
        f"breakdown={result['cost_breakdown']}"
    )
    return 0
