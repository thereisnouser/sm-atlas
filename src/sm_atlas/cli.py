from __future__ import annotations

import argparse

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
from .cli_commands.save import (
    register_save_commands,
    register_portal_commands,
    register_table_commands,
    run_portal_probe,
    run_portal_compare,
    run_saves,
    run_inspect,
    run_worlds,
    run_graph,
    run_schema,
    run_sample,
)



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sm-atlas",
        description="Inspect Scrap Mechanic save files.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    register_save_commands(subparsers)

    register_tile_inspection_commands(subparsers)

    register_ground_commands(subparsers)

    register_tile_geometry_commands(subparsers)

    register_portal_commands(subparsers)

    register_terrain_commands(subparsers)

    register_underground_commands(subparsers)

    register_table_commands(subparsers)

    return parser


def _command_handlers():
    """Bind current handlers to explicit positional argparse destinations.

    Resolve handlers at invocation time to retain the existing import and
    monkeypatch contract. Parser registration remains the source of help.
    """
    return {
        "saves": (run_saves, ("root", "json")),
        "inspect": (run_inspect, ("save", "json")),
        "tile-probe": (run_tile_probe, ("tile", "json")),
        "tile-nodes": (run_tile_nodes, ("tile", "json")),
        "tile-voxel-probe": (run_tile_voxel_probe, ("tile", "cell", "examples", "json")),
        "tile-ground-survival": (
            run_tile_ground_survival,
            ("plan", "lua", "game_script", "install", "remove", "navigation_save", "portal_id"),
        ),
        "tile-ground-grid-plan": (
            run_tile_ground_grid_plan,
            ("plan", "log", "tile", "output", "size"),
        ),
        "tile-ground-lua": (run_tile_ground_lua, ("plan", "output")),
        "tile-ground-extract": (
            run_tile_ground_extract,
            ("plan", "game_log", "output", "logs_dir"),
        ),
        "tile-ground-compare": (run_tile_ground_compare, ("plan", "log", "json")),
        "tile-ground-profile": (
            run_tile_ground_profile,
            ("plan", "log", "tile", "z_margin", "json"),
        ),
        "tile-ground-hypotheses": (
            run_tile_ground_hypotheses,
            ("plan", "log", "tile", "json", "include_6_bit", "tetrahedral"),
        ),
        "tile-ground-byte-audit": (
            run_tile_ground_byte_audit,
            ("plan", "log", "tile", "radius", "json"),
        ),
        "tile-ground-isovalue-audit": (
            run_tile_ground_isovalue_audit,
            ("plan", "log", "tile", "json", "include_6_bit"),
        ),
        "tile-ground-normal-audit": (
            run_tile_ground_normal_audit,
            ("plan", "log", "tile", "json", "include_6_bit"),
        ),
        "tile-ground-slope-audit": (
            run_tile_ground_slope_audit,
            ("plan", "log", "tile", "json", "include_6_bit"),
        ),
        "tile-world-probe": (
            run_tile_world_probe,
            ("save", "tile", "world", "node", "edge", "density_bits", "match_tolerance", "json", "output"),
        ),
        "tile-voxel-space": (
            run_tile_voxel_space,
            ("tile", "density_threshold", "json", "density_bits"),
        ),
        "tile-object-probe": (
            run_tile_object_probe,
            ("tile", "examples", "json", "from_socket", "to_socket", "radius", "density_bits"),
        ),
        "tile-voxel-walk": (
            run_tile_voxel_walk,
            ("tile", "from_socket", "to_socket", "density_threshold", "headroom", "max_step", "json", "elevation_details", "density_bits", "socket_radius", "max_surface_gradient"),
        ),
        "tile-chunk-probe": (run_tile_chunk_probe, ("tile", "kind", "cell", "full_hex", "json")),
        "portal-probe": (run_portal_probe, ("save", "world", "portal_id", "json")),
        "portal-compare": (run_portal_compare, ("save", "world", "side", "json")),
        "worlds": (run_worlds, ("save", "json")),
        "graph": (run_graph, ("save", "underground", "json")),
        "terrain": (run_terrain, ("save", "underground", "json")),
        "terrain-probe": (run_terrain_probe, ("save", "world", "limit", "max_offset", "json")),
        "terrain-structure": (
            run_terrain_structure,
            ("save", "world", "limit", "examples", "json"),
        ),
        "terrain-layout": (
            run_terrain_layout,
            ("save", "world", "limit", "min_offset", "max_offset", "top", "z_limit", "json"),
        ),
        "terrain-chunks": (run_terrain_chunks, ("save", "world", "limit", "examples", "json")),
        "terrain-map": (run_terrain_map, ("save", "world", "output", "limit")),
        "terrain-decode": (run_terrain_decode, ("save", "world", "limit", "examples", "json")),
        "terrain-payload": (
            run_terrain_payload,
            ("save", "world", "limit", "max_offset", "examples", "json"),
        ),
        "terrain-tree-probe": (
            run_terrain_tree_probe,
            ("save", "world", "limit", "max_depth", "top", "json"),
        ),
        "terrain-codec-probe": (
            run_terrain_codec_probe,
            ("save", "world", "limit", "max_body_offset", "top", "json"),
        ),
        "terrain-mask-probe": (
            run_terrain_mask_probe,
            ("save", "world", "limit", "max_offset", "top", "json"),
        ),
        "terrain-density-probe": (
            run_terrain_density_probe,
            ("save", "world", "limit", "max_byte_offset", "max_pairs", "top", "json"),
        ),
        "terrain-data-probe": (
            run_terrain_data_probe,
            ("save", "world", "limit", "examples", "json"),
        ),
        "terrain-data": (run_terrain_data, ("save", "world", "limit", "examples", "json")),
        "terrain-data-structure": (
            run_terrain_data_structure,
            ("save", "world", "limit", "examples", "depth", "max_items", "json"),
        ),
        "underground-tunnels": (run_underground_tunnels, ("save", "world", "limit", "json")),
        "underground-map": (run_underground_map, ("save", "world", "output", "limit")),
        "underground-graph": (
            run_underground_graph,
            ("save", "world", "limit", "region_tolerance", "endpoint_tolerance", "top", "json"),
        ),
        "underground-tiles": (run_underground_tiles, ("save", "world", "limit", "top", "json")),
        "underground-layout": (run_underground_layout, ("save", "world", "limit", "json")),
        "underground-topology": (
            run_underground_topology,
            ("save", "world", "limit", "top", "json"),
        ),
        "underground-portals": (
            run_underground_portals,
            ("save", "world", "limit", "attach_tolerance", "top", "json"),
        ),
        "underground-node": (
            run_underground_node,
            ("save", "world", "node", "limit", "attach_tolerance", "tile", "socket_match_tolerance", "json"),
        ),
        "underground-navigation": (
            run_underground_navigation,
            ("save", "world", "limit", "attach_tolerance", "min_template_placements", "cluster_step", "match_tolerance", "top", "json"),
        ),
        "underground-route": (
            run_underground_route,
            ("save", "world", "limit", "node", "tag", "tunnel", "include_vertical_contacts", "json"),
        ),
        "underground-route-map": (
            run_underground_route_map,
            ("save", "world", "output", "limit", "node", "tag", "tunnel", "include_vertical_contacts"),
        ),
        "schema": (run_schema, ("save", "table")),
        "sample": (run_sample, ("save", "table", "limit")),
    }


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    handler, destinations = _command_handlers()[args.command]
    raise SystemExit(handler(*(getattr(args, name) for name in destinations)))

if __name__ == "__main__":
    main()