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