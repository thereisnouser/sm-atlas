"""Tile inspection CLI adapters, including experimental voxel diagnostics."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from ..database import InvalidSaveFile, SaveDatabase
from ..tile_file import (
    InvalidTileFile,
    probe_tile,
    probe_tile_chunks,
    probe_tile_nodes,
    probe_tile_voxels,
)
from ..tile_voxel_space import probe_tile_voxel_space
from ..tile_objects import (
    probe_tile_objects,
    placements_near_candidate_route,
)
from ..tile_voxel_walk import probe_tile_voxel_walk
from ..tile_world import probe_tile_world


def register_tile_inspection_commands(subparsers: argparse._SubParsersAction) -> None:
    tile_probe_parser = subparsers.add_parser(
        "tile-probe",
        help="Inspect a Scrap Mechanic .tile header and chunk inventory.",
    )
    tile_probe_parser.add_argument("tile", type=Path)
    tile_probe_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    tile_nodes_parser = subparsers.add_parser(
        "tile-nodes",
        help="Decode TUNNEL node sockets from a Scrap Mechanic .tile file.",
    )
    tile_nodes_parser.add_argument("tile", type=Path)
    tile_nodes_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    tile_voxel_probe_parser = subparsers.add_parser(
        "tile-voxel-probe",
        help="Inspect fixed-size voxel terrain records from a .tile file.",
    )
    tile_voxel_probe_parser.add_argument("tile", type=Path)
    tile_voxel_probe_parser.add_argument(
        "--cell",
        type=int,
        help="Only inspect one tile cell.",
    )
    tile_voxel_probe_parser.add_argument(
        "--examples",
        type=int,
        default=20,
        help="Number of voxel records to print per chunk.",
    )
    tile_voxel_probe_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    tile_world_parser = subparsers.add_parser(
        "tile-world-probe",
        help="Map local .tile sockets into a saved underground world instance.",
    )
    tile_world_parser.add_argument("save", type=Path)
    tile_world_parser.add_argument("tile", type=Path)
    tile_world_parser.add_argument("--world", type=int, required=True)
    tile_world_parser.add_argument(
        "--node", type=int, required=True,
        help="Layout node ID of this exact tile instance, e.g. 322.",
    )
    tile_world_parser.add_argument(
        "--edge", nargs=2, metavar=("FROM_XYZ", "TO_XYZ"),
        help="Optional adjacent local foot voxels (e.g. 4,35,19 3,35,20).",
    )
    tile_world_parser.add_argument(
        "--density-bits", type=int, choices=(4, 5), default=5,
    )
    tile_world_parser.add_argument(
        "--match-tolerance", type=float, default=1.0,
        help="Max residual in metres to match saved tunnels to sockets.",
    )
    tile_world_parser.add_argument("--json", action="store_true")
    tile_world_parser.add_argument(
        "--output", type=Path,
        help="Write JSON plan as UTF-8 instead of shell redirection (requires --json).",
    )


def register_tile_geometry_commands(subparsers: argparse._SubParsersAction) -> None:
    tile_voxel_space_parser = subparsers.add_parser(
        "tile-voxel-space",
        help="Find candidate connected voids and classify tile tunnel sockets.",
    )
    tile_voxel_space_parser.add_argument("tile", type=Path)
    tile_voxel_space_parser.add_argument(
        "--density-bits", type=int, choices=(4, 5), default=4,
        help="Experimental density-bit hypothesis (default=4 legacy).",
    )
    tile_voxel_space_parser.add_argument(
        "--density-threshold", type=int, default=None,
        help="Candidate void cutoff (default=half of selected density range).",
    )
    tile_voxel_space_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    tile_object_parser = subparsers.add_parser(
        "tile-object-probe",
        help="Inspect placement transforms and UUIDs in tile object chunks.",
    )
    tile_object_parser.add_argument("tile", type=Path)
    tile_object_parser.add_argument(
        "--examples", type=int, default=12,
        help="Number of object placements to print.",
    )
    tile_object_parser.add_argument(
        "--json", action="store_true",
        help="Print full placement inventory as JSON.",
    )
    tile_object_parser.add_argument(
        "--from-socket",
        help="Optional socket at start of candidate route.",
    )
    tile_object_parser.add_argument(
        "--to-socket",
        help="Optional socket at end of candidate route.",
    )
    tile_object_parser.add_argument(
        "--radius",
        type=float,
        default=5.0,
        help="Distance from placement origin to candidate footpath (metres).",
    )
    tile_object_parser.add_argument(
        "--density-bits", type=int, choices=(4, 5), default=4,
        help="Candidate density model for route proximity (default=4 legacy).",
    )

    tile_voxel_walk_parser = subparsers.add_parser(
        "tile-voxel-walk",
        help="Experimental floor/headroom candidate routes inside a tile.",
    )
    tile_voxel_walk_parser.add_argument("tile", type=Path)
    tile_voxel_walk_parser.add_argument(
        "--from-socket",
        help="Starting socket identifier, e.g. cell0:node7.",
    )
    tile_voxel_walk_parser.add_argument(
        "--to-socket",
        help="Destination socket identifier, e.g. cell0:node6.",
    )
    tile_voxel_walk_parser.add_argument(
        "--density-bits", type=int, choices=(4, 5), default=4,
        help="Experimental density-bit hypothesis (default=4 legacy).",
    )
    tile_voxel_walk_parser.add_argument(
        "--density-threshold", type=int, default=None,
        help="Candidate void cutoff (default=half of selected density range).",
    )
    tile_voxel_walk_parser.add_argument(
        "--headroom",
        type=int,
        default=2,
        help="Required clear vertical voxel cells above the floor.",
    )
    tile_voxel_walk_parser.add_argument(
        "--socket-radius",
        type=float,
        default=5.0,
        help="Maximum distance from socket to selected major floor (m).",
    )
    tile_voxel_walk_parser.add_argument(
        "--max-surface-gradient",
        type=float,
        default=None,
        help="EXPERIMENTAL: separately check candidate path with a maximum "
             "density-isosurface height change per horizontal metre.",
    )
    tile_voxel_walk_parser.add_argument(
        "--max-step",
        type=int,
        default=1,
        help="Maximum allowed elevation change per horizontal voxel (0..2).",
    )
    tile_voxel_walk_parser.add_argument(
        "--json",
        action="store_true",
        help="Print full route and results as machine-readable JSON.",
    )
    tile_voxel_walk_parser.add_argument(
        "--elevation-details",
        action="store_true",
        help="Show position and support-density data for every rise/drop.",
    )

    tile_chunk_probe_parser = subparsers.add_parser(
        "tile-chunk-probe",
        help="Decompress and inspect selected chunks from a .tile file.",
    )
    tile_chunk_probe_parser.add_argument("tile", type=Path)
    tile_chunk_probe_parser.add_argument(
        "--kind",
        required=True,
        help="Chunk kind to inspect, for example node or voxel_terrain.",
    )
    tile_chunk_probe_parser.add_argument(
        "--cell",
        type=int,
        help="Only inspect chunks belonging to one cell index.",
    )
    tile_chunk_probe_parser.add_argument(
        "--full-hex",
        action="store_true",
        help="Include the full decompressed chunk as hex.",
    )
    tile_chunk_probe_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )


def run_tile_probe(
    tile: Path,
    as_json: bool,
) -> int:
    try:
        result = probe_tile(tile)
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['path']}")
    print(
        f"Header: version={result['version']} "
        f"uuid={result['uuid_hex']} "
        f"size={result['width']}x{result['height']} cells "
        f"file={result['file_size']} bytes"
    )
    print(
        f"Cell headers: offset={result['cell_header_offset']} "
        f"size={result['cell_header_size']} "
        f"cells={result['cells']}"
    )
    print(f"Content: {result['content']}")

    if result["invalid_chunk_ranges"]:
        print(
            "WARNING: invalid chunk ranges: "
            f"{len(result['invalid_chunk_ranges'])}"
        )

    print("Chunks:")
    for chunk in result["chunks"]:
        level = (
            ""
            if chunk["level"] is None
            else f"[{chunk['level']}]"
        )
        print(
            f"  cell={chunk['cell']} "
            f"{chunk['kind']}{level} "
            f"count={chunk['count']} "
            f"index={chunk['index']} "
            f"compressed={chunk['compressed_size']} "
            f"size={chunk['uncompressed_size']}"
        )

    return 0


def run_tile_nodes(
    tile: Path,
    as_json: bool,
) -> int:
    try:
        result = probe_tile_nodes(tile)
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['path']}")
    print(
        f"Tile cells: {result['width']}x{result['height']} "
        f"decoded_nodes={result['nodes']}"
    )
    for chunk in result["node_chunks"]:
        print(
            f"cell={chunk['cell']} "
            f"offset=({chunk['cell_x']}, {chunk['cell_y']}) "
            f"nodes={len(chunk['nodes'])}"
        )
        for node in chunk["nodes"]:
            params = node["params"]
            tunnel_type = (
                params.get("tunnel", {}).get("type")
                if isinstance(params, dict)
                else None
            )
            print(
                f"  node={node['index']} "
                f"pos={tuple(round(v, 6) for v in node['position'])} "
                f"tile_pos={tuple(round(v, 6) for v in node['tile_position'])} "
                f"rot={tuple(round(v, 6) for v in node['rotation'])} "
                f"scale={tuple(round(v, 6) for v in node['scale'])} "
                f"tags={node['tags']} "
                f"tunnel_type={tunnel_type} "
                f"record_size={node['record_size']}"
            )

    return 0


def run_tile_voxel_probe(
    tile: Path,
    cell: int | None,
    examples: int,
    as_json: bool,
) -> int:
    try:
        result = probe_tile_voxels(
            tile,
            cell=cell,
            examples=examples,
        )
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['path']}")
    print(
        f"Voxel records: {result['records']} "
        f"record_size={result['record_size']} "
        f"payload={result['payload_size']} "
        f"unique_headers={result['unique_headers']}"
    )
    print(f"Header bounds: {result['header_bounds']}")
    print(
        "Legacy, UNVERIFIED 4-bit packing shown below: "
        "material=value>>4, density=value&0x0F; "
        "also consider 5-bit density=value&0x1F."
    )
    print(f"Global top values: {result['global_top_values']}")
    for chunk in result["chunks"]:
        print(
            f"cell={chunk['cell']} records={chunk['records']} "
            f"decoded={chunk['decoded_size']} "
            f"header_min={chunk['headers_min']} "
            f"header_max={chunk['headers_max']}"
        )
        for item in chunk["examples"]:
            print(
                f"  record={item['index']} "
                f"header_i32={item['header_i32']} "
                f"header_hex={item['header_hex']} "
                f"min={item['payload_min']} "
                f"max={item['payload_max']} "
                f"unique={item['unique_values']} "
                f"zero={item['zero_count']} "
                f"ff={item['ff_count']} "
                f"top={item['top_values']} "
                f"materials={item['material_histogram']} "
                f"densities={item['density_histogram']}"
            )

    return 0


def run_tile_voxel_space(
    tile: Path,
    density_threshold: int | None,
    as_json: bool,
    density_bits: int = 4,
) -> int:
    try:
        result = probe_tile_voxel_space(
            tile,
            density_threshold=density_threshold,
            density_bits=density_bits,
        )
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['tile']}")
    print(
        f"Candidate voxel space: dims={result['dimensions_m']} "
        f"density_bits={result['density_bits']} "
        f"density_threshold={result['density_threshold']} "
        f"components={result['component_count']} "
        f"unknown={result['unknown_voxels']}"
    )
    for component in result["major_components"][:20]:
        print(
            f"  component={component['id']} "
            f"voxels={component['voxels']} "
            f"bounds={component['min']}..{component['max']}"
        )
    print("Tunnel socket -> candidate void component:")
    for socket in result["sockets"]:
        near = socket["nearest"]
        detail = (
            "unmatched"
            if near is None
            else (
                f"component={near['component']} "
                f"dist={near['distance_m']}m"
            )
        )
        print(
            f"  {socket['socket']} type={socket['type']} "
            f"pos={socket['tile_position']} -> {detail}"
        )
    print("WARNING: voxel candidate connectivity is not a walkable-path test.")
    return 0


def run_tile_object_probe(
    tile: Path,
    examples: int,
    as_json: bool,
    from_socket: str | None = None,
    to_socket: str | None = None,
    radius: float = 5.0,
    density_bits: int = 4,
) -> int:
    try:
        if (from_socket is None) != (to_socket is None):
            raise ValueError("both from_socket and to_socket are required")
        if radius <= 0:
            raise ValueError("radius must be positive")
        result = probe_tile_objects(tile, examples=examples)
        if from_socket is not None:
            route = probe_tile_voxel_walk(
                tile, from_socket=from_socket, to_socket=to_socket,
                density_bits=density_bits,
            )["route"]
            result["selected_route"] = {
                "from_socket": from_socket,
                "to_socket": to_socket,
                "status": route["status"],
                "radius_m": radius,
                "density_bits": density_bits,
            }
            candidate_path = (
                route["path"]["foot_voxels"]
                if route["path"] is not None
                else []
            )
            result["near_route"] = placements_near_candidate_route(
                result["placements"], candidate_path, radius_m=radius,
            )
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['path']}")
    print(
        f"Placement inventory: total={result['total_placements']} "
        f"by_kind={result['by_kind']}"
    )
    print("Object UUID groups (identity only, no collision model):")
    for group in result["groups"]:
        print(
            f"  kind={group['kind']} "
            f"uuid={group['uuid_hex']} count={group['count']}"
        )
    for item in result["examples"]:
        print(
            f"  {item['kind']} cell={item['cell']} "
            f"index={item['index']} "
            f"pos={item['tile_position']} "
            f"scale={item['scale']} "
            f"uuid={item['uuid_hex']}"
        )
    if "selected_route" in result:
        route = result["selected_route"]
        print(
            f"Candidate route: {route['from_socket']} -> "
            f"{route['to_socket']} status={route['status']} "
            f"radius={route['radius_m']}m "
            f"density_bits={route['density_bits']}"
        )
        for item in result["near_route"]:
            print(
                f"  nearby {item['kind']} index={item['index']} "
                f"uuid={item['uuid_hex']} "
                f"pos={item['tile_position']} "
                f"origin_distance={item['distance_to_footpath_m']}m"
            )
    print(
        "WARNING: record transforms/UUIDs do not identify mesh, "
        "solid collision or ramps."
    )
    return 0


def run_tile_world_probe(
    save: Path,
    tile: Path,
    world_id: int,
    node_id: int,
    edge: list[str] | None,
    density_bits: int,
    match_tolerance: float,
    as_json: bool,
    output: Path | None = None,
) -> int:
    try:
        if output is not None and not as_json:
            raise ValueError("--output requires --json")
        result = probe_tile_world(
            SaveDatabase(save), tile,
            world_id=world_id, node_id=node_id,
            edge=tuple(edge) if edge is not None else None,
            density_bits=density_bits, tolerance_m=match_tolerance,
        )
    except (
        FileNotFoundError, InvalidSaveFile, InvalidTileFile,
        sqlite3.DatabaseError, OSError, ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        rendered = json.dumps(result, indent=2, ensure_ascii=False)
        if output is not None:
            try:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(rendered + "\n", encoding="utf-8")
            except OSError as exc:
                print(f"error: {exc}")
                return 1
            print(f"Wrote UTF-8 tile ground plan: {output}")
        else:
            print(rendered)
        return 0

    print(f"World: {result['world_id']} layout node: {result['node_id']}")
    print(
        f"Tile: {result['tile_name']} uuid={result['tile_uuid']} "
        f"kind={result['layout_kind']}"
    )
    print(
        f"Placement: rotation={result['layout_rotation_quarter_turns']}*90deg "
        f"world_min={result['world_bounds']['min']} "
        f"world_max={result['world_bounds']['max']}"
    )
    print("Saved .tile sockets -> world coordinates:")
    for socket in result["sockets"]:
        print(
            f"  {socket['socket']} "
            f"local={socket['tile_position']} "
            f"world={socket['world_position']}"
        )
    alignment = result["alignment"]
    print(
        f"Tunnel anchor alignment: {alignment['status']} "
        f"sockets={alignment['distinct_sockets']} "
        f"tunnels={alignment['distinct_tunnels']} "
        f"max_residual={alignment['max_match_residual_m']}m"
    )
    for match in result["saved_tunnel_matches"]:
        print(
            f"  #{match['tunnel_id']} {match['end']} -> "
            f"{match['socket']} residual={match['residual_m']}m "
            f"saved={match['saved_world_position']}"
        )

    critical = result.get("critical_edge")
    if critical is not None:
        print(
            f"Candidate edge gradient={critical['estimated_absolute_gradient']} "
            f"(unverified voxel iso-surface)"
        )
        for endpoint in critical["endpoints"]:
            print(
                f"  foot {endpoint['tile_foot_voxel']} "
                f"-> world reference={endpoint['world_foot_voxel_reference']}"
            )
        print(
            "In-game terrain raycast candidates "
            "(XY exact under saved placement; Z is unverified estimate):"
        )
        for sample in critical["world_samples"]:
            print(
                f"  offset={sample['lateral_offset_m']} "
                f"t={sample['fraction']} "
                f"world_xy={sample['world_xy']} "
                f"surface_z_guess={sample['estimated_surface_world_z']}"
            )
    print(
        "WARNING: matching saved tunnel endpoints does not prove "
        "actual game physics/collision; tile-local voxel sample origin "
        "and cave raycast frame still need in-game verification."
    )
    return 0


def run_tile_voxel_walk(
    tile: Path,
    from_socket: str | None,
    to_socket: str | None,
    density_threshold: int | None,
    headroom: int,
    max_step: int,
    as_json: bool,
    elevation_details: bool = False,
    density_bits: int = 4,
    socket_radius: float = 5.0,
    max_surface_gradient: float | None = None,
) -> int:
    try:
        result = probe_tile_voxel_walk(
            tile,
            from_socket=from_socket,
            to_socket=to_socket,
            density_threshold=density_threshold,
            density_bits=density_bits,
            headroom=headroom,
            max_step=max_step,
            socket_radius=socket_radius,
            max_surface_gradient=max_surface_gradient,
        )
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['tile']}")
    print(
        f"Experimental candidate floor graph: "
        f"points={result['candidate_foot_positions']} "
        f"components={result['components']} "
        f"unknown={result['unknown_voxels']}"
    )
    print(
        f"Settings: density_bits={result['density_bits']} "
        f"density<{result['density_threshold']} "
        f"headroom={result['headroom_m']}m "
        f"max_step={result['max_step_m']}m "
        f"socket_radius={result['socket_radius_m']}m"
    )
    for component in result["major_components"][:10]:
        print(
            f"  component={component['id']} "
            f"candidate_foot_positions={component['voxels']}"
        )
    for socket in result["sockets"]:
        near = socket["nearest_foot"]
        detail = (
            "no major floor within radius"
            if near is None
            else (
                f"component={near['component']} "
                f"foot={near['foot_voxel']} "
                f"offset={near['distance_m']}m"
            )
        )
        print(f"  {socket['socket']} -> {detail}")
        air = socket["nearest_candidate_air"]
        if air is not None:
            print(
                f"    nearest candidate-free voxel={air['voxel']} "
                f"offset={air['offset_m']}m raw={air['raw']} "
                f"(not validated as walkable)"
            )
        extended = socket["nearest_major_floor_beyond_radius"]
        if extended is not None:
            print(
                f"    CAUTION: major floor just outside {result['socket_radius_m']}m "
                f"socket radius: {extended['foot_voxel']} "
                f"component={extended['component']} "
                f"offset={extended['distance_m']}m "
                f"(searched within {socket['extended_search_radius_m']}m; "
                f"not an attached entrance)"
            )
        entry = socket["inward_terrain_probe"]
        straight = entry["straight_to_major_floor"]
        ray_status = (
            "unavailable" if straight is None else straight["status"]
        )
        sample_values = [
            sample["raw"] for sample in entry["samples"]
        ]
        print(
            f"    inward terrain: face={entry['face']} "
            f"first_candidate_open={entry['first_open_voxel']} "
            f"offset_cells={entry['first_open_offset_cells']} "
            f"reblocked={entry['reblocked_after_first_open']} "
            f"raw={sample_values}"
        )
        if straight is not None:
            print(
                f"    candidate centreline to selected floor: "
                f"{ray_status}"
                + (
                    f" blocker={straight['first_blocker']}"
                    if straight["first_blocker"] is not None
                    else ""
                )
            )
        closest = socket["nearest_any_foot"]
        if closest is not None and (
            near is None
            or closest["component"] != near["component"]
        ):
            print(
                f"    CAUTION: closer isolated floor at "
                f"{closest['foot_voxel']} "
                f"component={closest['component']} "
                f"offset={closest['distance_m']}m; "
                f"socket attachment is unverified"
            )

    route = result.get("route")
    if route is not None:
        print(
            f"Candidate route {route['from_socket']} -> "
            f"{route['to_socket']}: {route['status']}"
        )
        for role, bridge in route.get(
            "candidate_air_attachments", {}
        ).items():
            print(
                f"  {role} socket-to-floor candidate air bridge: "
                f"{bridge['status']}"
            )
            if bridge["status"] == "candidate_air_path_found":
                print(
                    f"    air_steps={bridge['steps']} "
                    f"standing_candidates={bridge['positions_with_candidate_foot']} "
                    f"unsupported_positions={bridge['positions_without_candidate_foot']} "
                    f"rises={bridge['rises']} drops={bridge['drops']} "
                    f"z_range={bridge['min_z']}..{bridge['max_z']} "
                    f"(AIR ONLY; NOT A WALKABLE CONNECTION)"
                )
        grade_probe = route.get("surface_gradient_probe")
        if grade_probe is not None:
            print(
                f"  experimental surface gradient probe: "
                f"limit={grade_probe['limit']} "
                f"status={grade_probe['status']}"
            )
            bottleneck = grade_probe.get("minimum_bottleneck")
            if bottleneck is not None:
                print(
                    f"    minimum bottleneck: status={bottleneck['status']} "
                    f"required_gradient="
                    f"{bottleneck.get('minimum_required_gradient', 'n/a')}"
                )
                for edge in bottleneck.get("critical_edges", [])[:5]:
                    print(
                        f"    critical {edge['from_foot']} -> "
                        f"{edge['to_foot']} "
                        f"gradient={edge['absolute_gradient']}"
                    )
            alternative = grade_probe.get("alternative_path")
            if alternative is not None:
                print(
                    f"    constrained candidate route: "
                    f"grid_length={alternative['length_m']}m "
                    f"grid_steps={alternative['grid_steps']}"
                )
                surface = alternative.get("interpolated_surface")
                if surface is not None and surface.get("estimated_length_m") is not None:
                    print(
                        f"    constrained density-surface length="
                        f"{surface['estimated_length_m']}m"
                    )
            else:
                print(
                    "    No alternative candidate floor route satisfies "
                    "the selected experimental limit."
                )
        gap = route.get("gap_diagnostics")
        if gap is not None:
            print(
                f"  rejected adjacent floor links: "
                f"{gap['reason_counts']}"
            )
            for reason, entries in gap["examples"].items():
                for entry in entries[:2]:
                    print(
                        f"    {reason}: "
                        f"{entry['from_foot']} -> "
                        f"{entry['to_foot']} "
                        f"dz={entry['delta_z_m']}m"
                        + (
                            f" blocker={entry['blocker']}"
                            if "blocker" in entry
                            else ""
                        )
                    )
        if route["path"] is not None:
            item = route["path"]
            print(
                f"  grid_steps={item['grid_steps']} "
                f"length={item['length_m']}m "
                f"climb={item['climb_m']}m "
                f"descent={item['descent_m']}m "
                f"z_range={item['min_z']}..{item['max_z']}"
            )
            print(
                f"  edges: level={item['level_steps']} "
                f"rises={item['rise_steps']} "
                f"drops={item['drop_steps']} "
                f"unverified_elevation={item['unverified_elevation_edges']} "
                f"rise_ceiling_checked={item['rise_clearance_checked']}"
            )
            attachment = route.get("socket_attachment")
            if attachment is not None:
                print(
                    f"  socket-to-floor offsets: "
                    f"start={attachment['source_offset_m']}m "
                    f"end={attachment['target_offset_m']}m "
                    f"connection_validated={attachment['validated_connection']}"
                )
            surface = item.get("interpolated_surface")
            if surface is not None:
                print(
                    f"  experimental density surface: "
                    f"status={surface['status']}"
                )
                if surface["status"] == "experimental_vertical_iso_interpolation":
                    print(
                        f"    estimated_length={surface['estimated_length_m']}m "
                        f"max_gradient={surface['max_absolute_gradient']} "
                        f"mean_gradient={surface['mean_absolute_gradient']} "
                        f"gradient>1={surface['segments_with_gradient_gt_1']} "
                        f"gradient>0.5={surface['segments_with_gradient_gt_0_5']} "
                        f"(not actual game mesh/collision)"
                    )
                    if elevation_details:
                        for segment in surface["segment_samples"]:
                            if (
                                abs(segment["height_change_m"]) > 0.5
                                or segment["absolute_gradient"] > 1
                            ):
                                print(
                                    f"    interpolated step={segment['step_index']} "
                                    f"{segment['from_foot']} -> {segment['to_foot']} "
                                    f"height_delta={segment['height_change_m']}m "
                                    f"gradient={segment['absolute_gradient']}"
                                )
            summary = item.get("elevation_support_summary")
            if summary is not None:
                print(
                    f"  elevation support density: "
                    f"partial={summary['partial_density_edges']} "
                    f"full={summary['both_full_density_edges']} "
                    f"sampled={summary['edges_sampled']}"
                )
            if elevation_details:
                for edge in item.get("elevation_edge_samples", []):
                    print(
                        f"    step={edge['step_index']} "
                        f"{edge['from_foot']} -> {edge['to_foot']} "
                        f"dz={edge['delta_z_m']} "
                        f"support_density="
                        f"{edge['from_support_density']}/"
                        f"{edge['to_support_density']} "
                        f"partial={edge['has_partial_support_density']}"
                    )
            print(
                "  Full foot-voxel path: use --json "
                "to retrieve every waypoint."
            )
    print(
        "WARNING: entrance centreline is not player clearance or "
        "proof of socket-to-floor attachment. A 1m rise is not "
        "evidence of a traversable ramp/stair; assets and physics "
        "are not modelled."
    )
    return 0


def run_tile_chunk_probe(
    tile: Path,
    kind: str,
    cell: int | None,
    full_hex: bool,
    as_json: bool,
) -> int:
    try:
        result = probe_tile_chunks(
            tile,
            kind=kind,
            cell=cell,
            full_hex=full_hex,
        )
    except (
        FileNotFoundError,
        InvalidTileFile,
        OSError,
        ValueError,
    ) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"Tile: {result['path']}")
    print(f"Chunk kind: {result['kind']}")
    for chunk in result["chunks"]:
        level = (
            ""
            if chunk["level"] is None
            else f"[{chunk['level']}]"
        )
        print(
            f"cell={chunk['cell']} "
            f"{chunk['kind']}{level} "
            f"count={chunk['count']} "
            f"compressed={chunk['compressed_size']} "
            f"decoded={chunk['decoded_size']} "
            f"sha256={chunk['sha256']}"
        )
        print(f"  hex_prefix={chunk['hex_prefix']}")
        print(f"  hex_suffix={chunk['hex_suffix']}")
        print(f"  ascii_strings={chunk['ascii_strings']}")
        print(
            "  float32_le_candidates="
            f"{chunk['float32_le_candidates']}"
        )
        if full_hex:
            print(f"  hex={chunk['hex']}")

    return 0
