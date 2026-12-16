"""Terrain inspection command registration and CLI presentation.

The terrain modules own decoding; this module adapts those results to
the existing command-line contract. No game or save mutation.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from ..database import InvalidSaveFile, SaveDatabase
from ..worlds import WorldDataError
from ..terrain import summarize_voxel_terrain
from ..terrain_chunks import summarize_voxel_chunks
from ..terrain_codec_probe import probe_voxel_codecs
from ..terrain_decode import probe_decompressed_voxel_terrain
from ..terrain_data import decode_terrain_data_candidates
from ..terrain_data_probe import probe_terrain_script_data
from ..terrain_data_structure import probe_terrain_data_structure
from ..terrain_density_probe import probe_density_streams
from ..terrain_layout import scan_voxel_terrain_layout
from ..terrain_map import write_voxel_chunk_map
from ..terrain_mask_probe import probe_voxel_masks
from ..terrain_payload import probe_voxel_payloads
from ..terrain_probe import probe_voxel_terrain
from ..terrain_structure import probe_voxel_terrain_structure
from ..terrain_tree_probe import probe_voxel_tree_encoding


def register_terrain_commands(subparsers: argparse._SubParsersAction) -> None:
    terrain_parser = subparsers.add_parser(
        "terrain",
        help="Summarize saved voxel terrain by world.",
    )
    terrain_parser.add_argument("save", type=Path)
    terrain_parser.add_argument(
        "--underground",
        action="store_true",
        help="Only show Underground worlds.",
    )
    terrain_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    probe_parser = subparsers.add_parser(
        "terrain-probe",
        help="Probe VoxelTerrain blobs for embedded LZ4 voxel chunks.",
    )
    probe_parser.add_argument("save", type=Path)
    probe_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    probe_parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Maximum records to scan (1-5000).",
    )
    probe_parser.add_argument(
        "--max-offset",
        type=int,
        default=96,
        help="Maximum blob offset to test for an LZ4 block.",
    )
    probe_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    structure_parser = subparsers.add_parser(
        "terrain-structure",
        help="Probe VoxelTerrain record structure and candidate chunk coordinates.",
    )
    structure_parser.add_argument("save", type=Path)
    structure_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    structure_parser.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Maximum records to scan (1-5000).",
    )
    structure_parser.add_argument(
        "--examples",
        type=int,
        default=30,
        help="Maximum example records to include (0-200).",
    )
    structure_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    layout_parser = subparsers.add_parser(
        "terrain-layout",
        help="Scan VoxelTerrain blobs for coordinate layout candidates.",
    )
    layout_parser.add_argument("save", type=Path)
    layout_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    layout_parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Maximum records to scan (1-5000).",
    )
    layout_parser.add_argument(
        "--min-offset",
        type=int,
        default=8,
        help="Minimum offset relative to the embedded record ID.",
    )
    layout_parser.add_argument(
        "--max-offset",
        type=int,
        default=64,
        help="Maximum offset relative to the embedded record ID.",
    )
    layout_parser.add_argument(
        "--top",
        type=int,
        default=25,
        help="Number of highest-scoring layouts to show.",
    )
    layout_parser.add_argument(
        "--z-limit",
        type=int,
        default=128,
        help="Absolute Z value considered plausible.",
    )
    layout_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    chunks_parser = subparsers.add_parser(
        "terrain-chunks",
        help="Decode confident voxel chunk coordinates from save records.",
    )
    chunks_parser.add_argument("save", type=Path)
    chunks_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    chunks_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    chunks_parser.add_argument(
        "--examples",
        type=int,
        default=25,
        help="Maximum decoded records to include (0-200).",
    )
    chunks_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    map_parser = subparsers.add_parser(
        "terrain-map",
        help="Render decoded voxel chunk occupancy as SVG slices.",
    )
    map_parser.add_argument("save", type=Path)
    map_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to render.",
    )
    map_parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="SVG output path.",
    )
    map_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )

    decode_parser = subparsers.add_parser(
        "terrain-decode",
        help="Decompress VoxelTerrain records and validate voxel chunk layout.",
    )
    decode_parser.add_argument("save", type=Path)
    decode_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    decode_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    decode_parser.add_argument(
        "--examples",
        type=int,
        default=10,
        help="Maximum decoded records to include (0-100).",
    )
    decode_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    payload_parser = subparsers.add_parser(
        "terrain-payload",
        help="Inspect the variable payload inside decompressed voxel records.",
    )
    payload_parser.add_argument("save", type=Path)
    payload_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    payload_parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Maximum records to scan (1-5000).",
    )
    payload_parser.add_argument(
        "--max-offset",
        type=int,
        default=16,
        help="Maximum payload offset to test for an inner LZ4 block.",
    )
    payload_parser.add_argument(
        "--examples",
        type=int,
        default=20,
        help="Maximum example payloads to include (0-100).",
    )
    payload_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    tree_parser = subparsers.add_parser(
        "terrain-tree-probe",
        help="Test recursive 8-way mask-tree hypotheses for voxel payload bodies.",
    )
    tree_parser.add_argument("save", type=Path)
    tree_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    tree_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    tree_parser.add_argument(
        "--max-depth",
        type=int,
        default=6,
        help="Maximum recursive depth to test (1-8).",
    )
    tree_parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of best-scoring models to print.",
    )
    tree_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    codec_parser = subparsers.add_parser(
        "terrain-codec-probe",
        help="Test common RLE and PackBits hypotheses for voxel bodies.",
    )
    codec_parser.add_argument("save", type=Path)
    codec_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    codec_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    codec_parser.add_argument(
        "--max-body-offset",
        type=int,
        default=4,
        help="Maximum body prefix length to skip while testing codecs.",
    )
    codec_parser.add_argument(
        "--top",
        type=int,
        default=25,
        help="Number of best-scoring codec models to print.",
    )
    codec_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    mask_parser = subparsers.add_parser(
        "terrain-mask-probe",
        help="Test sparse bitmask and packed-value hypotheses for voxel bodies.",
    )
    mask_parser.add_argument("save", type=Path)
    mask_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    mask_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    mask_parser.add_argument(
        "--max-offset",
        type=int,
        default=8,
        help="Maximum body prefix length to skip before a 4913-bit mask.",
    )
    mask_parser.add_argument(
        "--top",
        type=int,
        default=25,
        help="Number of best-scoring mask models to print.",
    )
    mask_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    density_parser = subparsers.add_parser(
        "terrain-density-probe",
        help="Test packed 6-bit density streams using shared chunk faces.",
    )
    density_parser.add_argument("save", type=Path)
    density_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    density_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum records to scan (1-5000).",
    )
    density_parser.add_argument(
        "--max-byte-offset",
        type=int,
        default=4,
        help="Maximum body byte prefix to skip before density bits.",
    )
    density_parser.add_argument(
        "--max-pairs",
        type=int,
        default=600,
        help="Maximum neighboring chunk-face pairs to compare per mode.",
    )
    density_parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of best-scoring density models to print.",
    )
    density_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    data_parser = subparsers.add_parser(
        "terrain-data-probe",
        help="Find LZ4-wrapped LUA terrain data in ScriptData.",
    )
    data_parser.add_argument("save", type=Path)
    data_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    data_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    data_parser.add_argument(
        "--examples",
        type=int,
        default=20,
        help="Maximum decoded rows to print (0-100).",
    )
    data_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    terrain_data_parser = subparsers.add_parser(
        "terrain-data",
        help="Decode saved LUA terrain tables from ScriptData.",
    )
    terrain_data_parser.add_argument("save", type=Path)
    terrain_data_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    terrain_data_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    terrain_data_parser.add_argument(
        "--examples",
        type=int,
        default=10,
        help="Maximum terrain candidates to print (0-100).",
    )
    terrain_data_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )

    terrain_structure_parser = subparsers.add_parser(
        "terrain-data-structure",
        help="Inspect nested shapes inside the saved terrain LUA table.",
    )
    terrain_structure_parser.add_argument("save", type=Path)
    terrain_structure_parser.add_argument(
        "--world",
        type=int,
        required=True,
        help="World ID to inspect.",
    )
    terrain_structure_parser.add_argument(
        "--limit",
        type=int,
        default=5000,
        help="Maximum ScriptData rows to scan (1-5000).",
    )
    terrain_structure_parser.add_argument(
        "--examples",
        type=int,
        default=3,
        help="Examples to show per terrain field (0-20).",
    )
    terrain_structure_parser.add_argument(
        "--depth",
        type=int,
        default=4,
        help="Maximum nested preview depth (1-8).",
    )
    terrain_structure_parser.add_argument(
        "--max-items",
        type=int,
        default=8,
        help="Maximum items per previewed table (1-50).",
    )
    terrain_structure_parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON.",
    )


def run_terrain(
    save: Path,
    underground_only: bool,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        summaries = summarize_voxel_terrain(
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
        print(
            json.dumps(
                [summary.to_dict() for summary in summaries],
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if not summaries:
        print("No matching voxel terrain records found.")
        return 0

    for summary in summaries:
        print(
            f"[{summary.world_id}] {summary.label} "
            f"({summary.kind})\n"
            f"    records: {summary.records}\n"
            f"    unique coordinates: {summary.unique_coordinates}\n"
            f"    bounds: x={summary.min_x}..{summary.max_x}, "
            f"y={summary.min_y}..{summary.max_y}\n"
            f"    blob bytes: {summary.total_blob_bytes}"
        )

    return 0


def run_terrain_probe(
    save: Path,
    world_id: int,
    limit: int,
    max_offset: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_terrain(
            database,
            world_id=world_id,
            limit=limit,
            max_offset=max_offset,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"LZ4 matches: {result['matched_records']}")
    print(f"Offset histogram: {result['offset_histogram']}")

    for record in result["records"]:
        if not record["lz4_candidates"]:
            continue

        print(
            f"[{record['id']}] ({record['x']}, {record['y']}) "
            f"{record['blob_size']} bytes -> "
            f"{record['lz4_candidates']}"
        )

    return 0


def run_terrain_structure(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_terrain_structure(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Marker matches: {result['marker_matches']}")
    print(f"ID matches: {result['id_matches']}")
    print(f"Sentinel matches: {result['sentinel_matches']}")
    print(
        "Direct coordinate candidates: "
        f"{result['direct_coordinate_candidates']}"
    )
    print(f"Exact cell matches: {result['exact_cell_matches']}")
    print(f"Boundary cell matches: {result['boundary_cell_matches']}")
    print(f"Marker offsets: {result['marker_offsets']}")
    print(f"ID offsets: {result['id_offsets']}")
    print(f"Prefix signatures: {result['prefix_signatures']}")
    print(f"Candidate Z range: {result['candidate_z_range']}")

    return 0


def run_terrain_layout(
    save: Path,
    world_id: int,
    limit: int,
    min_offset: int,
    max_offset: int,
    top: int,
    z_limit: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = scan_voxel_terrain_layout(
            database,
            world_id=world_id,
            limit=limit,
            min_relative_offset=min_offset,
            max_relative_offset=max_offset,
            top=top,
            z_limit=z_limit,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Records with embedded ID: {result['records_with_id']}")
    print(f"Marker offsets: {result['marker_offsets']}")
    print()
    print("Top layouts:")

    for score in result["top_layouts"]:
        print(
            f"  {score['endian']:>6} "
            f"{score['axis_order']:>3} "
            f"factor={score['factor']} "
            f"offset=+{score['relative_offset']}: "
            f"xy={score['exact_xy_matches']} "
            f"z={score['plausible_z_matches']} "
            f"m1={score['marker_1_matches']} "
            f"m2={score['marker_2_matches']} "
            f"zrange={score['z_range']}"
        )

    print()
    print("Big-endian/ZYX/factor=4 offset peaks:")

    for score in result["big_zyx_factor4_offsets"]:
        print(
            f"  offset=+{score['relative_offset']}: "
            f"xy={score['exact_xy_matches']} "
            f"z={score['plausible_z_matches']} "
            f"m1={score['marker_1_matches']} "
            f"m2={score['marker_2_matches']} "
            f"zrange={score['z_range']}"
        )

    return 0


def run_terrain_chunks(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = summarize_voxel_chunks(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Unresolved records: {result['unresolved_records']}")
    print(f"Decode ratio: {result['decode_ratio']:.1%}")
    print(
        "Unique chunk coordinates: "
        f"{result['unique_chunk_coordinates']}"
    )
    print(
        "Duplicate coordinate records: "
        f"{result['duplicate_coordinate_records']}"
    )
    print(
        "Coordinates with duplicates: "
        f"{result['duplicate_coordinates']}"
    )
    print(f"Failures: {result['failures']}")
    print(f"Chunk bounds: {result['chunk_bounds']}")
    print(f"Z histogram: {result['z_histogram']}")
    print(f"Payload sizes: {result['payload_size_histogram']}")
    print(f"Payload prefixes: {result['payload_prefixes']}")

    return 0


def run_terrain_map(
    save: Path,
    world_id: int,
    output: Path,
    limit: int,
) -> int:
    database = SaveDatabase(save)

    try:
        result = write_voxel_chunk_map(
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
    print(f"Decoded chunks: {result['decoded_chunks']}")
    print(f"Bounds: {result['bounds']}")
    print(f"Levels: {result['levels']}")
    print(f"SVG: {result['output']}")

    return 0


def run_terrain_decode(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_decompressed_voxel_terrain(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Decode ratio: {result['decode_ratio']:.1%}")
    print(f"Failures: {result['failures']}")
    print(
        "Decompressed sizes: "
        f"{result['decompressed_size_histogram']}"
    )
    print(
        "Payload sizes: "
        f"{result['payload_size_histogram']}"
    )
    print(
        "Exact 17^3 voxel payloads: "
        f"{result['exact_voxel_payload_records']}"
    )
    print(
        "Unique chunk coordinates: "
        f"{result['unique_chunk_coordinates']}"
    )
    print(
        "Duplicate coordinate records: "
        f"{result['duplicate_coordinate_records']}"
    )
    print(f"Chunk bounds: {result['chunk_bounds']}")

    return 0


def run_terrain_payload(
    save: Path,
    world_id: int,
    limit: int,
    max_offset: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_payloads(
            database,
            world_id=world_id,
            limit=limit,
            max_offset=max_offset,
            examples=examples,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Decode failures: {result['decode_failures']}")
    print(f"Payload size range: {result['payload_size_range']}")
    print(f"Four-byte records: {result['four_byte_records']}")
    print(f"Four-byte values: {result['four_byte_values']}")
    print(f"First byte histogram: {result['first_byte_histogram']}")
    print(f"First u16 BE histogram: {result['first_u16_be_histogram']}")
    print(f"Frame: {result['frame']}")
    print(f"Format groups: {result['format_groups']}")
    print(f"Payload prefixes: {result['payload_prefixes']}")
    print(f"Inner LZ4 matches: {result['inner_lz4_matches']}")
    print(
        "Inner LZ4 offsets: "
        f"{result['inner_lz4_offset_histogram']}"
    )
    print(
        "Exact inner LZ4 records: "
        f"{result['exact_inner_lz4_records']}"
    )

    if result["examples"]:
        print()
        print("Payload examples:")

        for example in result["examples"]:
            chunk = example["chunk"]
            print(
                f"  id={example['id']} "
                f"chunk=({chunk['x']},{chunk['y']},{chunk['z']}) "
                f"size={example['payload_size']} "
                f"prefix={example['payload_prefix_hex']}"
            )

    return 0


def run_terrain_tree_probe(
    save: Path,
    world_id: int,
    limit: int,
    max_depth: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_tree_encoding(
            database,
            world_id=world_id,
            limit=limit,
            max_depth=max_depth,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Decode failures: {result['decode_failures']}")
    print("Top tree hypotheses:")

    for model in result["models"][:top]:
        direction = (
            "1=child"
            if model["one_means_child"]
            else "0=child"
        )
        print(
            f"  mode={model['mode']} "
            f"depth={model['depth']} "
            f"{direction}: "
            f"exact={model['exact_records']}/{model['records']} "
            f"({model['exact_ratio']:.1%}), "
            f"nontrivial="
            f"{model['exact_nontrivial_records']}/"
            f"{model['nontrivial_records']} "
            f"({model['exact_nontrivial_ratio']:.1%})"
        )

    return 0


def run_terrain_codec_probe(
    save: Path,
    world_id: int,
    limit: int,
    max_body_offset: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_codecs(
            database,
            world_id=world_id,
            limit=limit,
            max_body_offset=max_body_offset,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Framed records: {result['framed_records']}")
    print(f"Decode failures: {result['decode_failures']}")
    print(f"Target voxel bytes: {result['target_voxel_bytes']}")
    print(f"Body byte histograms: {result['body_byte_histograms']}")
    print("Top codec hypotheses:")

    for model in result["models"][:top]:
        print(
            f"  mode={model['mode']} "
            f"{model['name']}: "
            f"exact={model['exact_records']}/{model['records']} "
            f"({model['exact_ratio']:.1%}), "
            f"nontrivial="
            f"{model['exact_nontrivial_records']}/"
            f"{model['nontrivial_records']} "
            f"({model['exact_nontrivial_ratio']:.1%})"
        )

    return 0


def run_terrain_mask_probe(
    save: Path,
    world_id: int,
    limit: int,
    max_offset: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_voxel_masks(
            database,
            world_id=world_id,
            limit=limit,
            max_offset=max_offset,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Framed records: {result['framed_records']}")
    print(f"Decode failures: {result['decode_failures']}")
    print(f"Voxel count: {result['voxel_count']}")
    print(f"Mask bytes: {result['mask_bytes']}")
    print(f"Packed width sizes: {result['packed_width_sizes']}")
    print(f"Direct width matches: {result['direct_width_matches']}")
    print(f"Plane buckets: {result['plane_buckets']}")
    print("Top mask hypotheses:")

    for model in result["models"][:top]:
        print(
            f"  mode={model['mode']} "
            f"offset=+{model['offset']} "
            f"{model['selected_bits']} "
            f"value_bits={model['value_bits']}: "
            f"exact={model['exact_records']}/"
            f"{model['candidates']} "
            f"({model['exact_ratio']:.1%})"
        )

    return 0


def run_terrain_density_probe(
    save: Path,
    world_id: int,
    limit: int,
    max_byte_offset: int,
    max_pairs: int,
    top: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_density_streams(
            database,
            world_id=world_id,
            limit=limit,
            max_byte_offset=max_byte_offset,
            max_pairs=max_pairs,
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
    print(f"Scanned records: {result['scanned_records']}")
    print(f"Decoded records: {result['decoded_records']}")
    print(f"Decode failures: {result['decode_failures']}")
    print(f"Density bits: {result['density_bits']}")
    print(f"Voxel order: {result['voxel_order']}")
    print(f"Face sample axis: {result['face_sample_axis']}")
    print(f"Neighbor pairs: {result['neighbor_pairs']}")
    print("Top density hypotheses:")

    for model in result["models"][:top]:
        print(
            f"  mode={model['mode']} "
            f"byte=+{model['byte_offset']} "
            f"bit=+{model['bit_offset']} "
            f"order={model['bit_order']} "
            f"fill={model['fill']}: "
            f"observed-active="
            f"{model['observed_active_exact_samples']}/"
            f"{model['observed_active_samples']} "
            f"({model['observed_active_exact_ratio']:.1%}), "
            f"observed="
            f"{model['observed_exact_samples']}/"
            f"{model['observed_samples']} "
            f"({model['observed_exact_ratio']:.1%}), "
            f"coverage={model['observed_coverage']:.1%}, "
            f"active="
            f"{model['active_exact_samples']}/"
            f"{model['active_samples']} "
            f"({model['active_exact_ratio']:.1%}), "
            f"all={model['exact_ratio']:.1%}"
        )

    return 0


def run_terrain_data_probe(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_terrain_script_data(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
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
    print(f"Scanned ScriptData rows: {result['scanned_records']}")
    print(f"Decoded envelopes: {result['decoded_envelopes']}")
    print(f"Decode failures: {result['decode_failures']}")
    print(f"Raw prefixes: {result['raw_prefixes']}")
    print(f"LUA records: {result['lua_records']}")

    if result["largest_lua_records"]:
        print()
        print("Largest LUA records:")
        for item in result["largest_lua_records"]:
            print(
                f"  rowid={item['row_id']} "
                f"raw={item['raw_size']} "
                f"compressed={item['compressed_size']} "
                f"flags={item['envelope_flags']} "
                f"key={item['envelope_key_hex']} "
                f"prefix={item['raw_prefix_hex']}"
            )

    return 0


def run_terrain_data(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = decode_terrain_data_candidates(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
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
    print(f"Scanned ScriptData rows: {result['scanned_records']}")
    print(f"Decoded LUA tables: {result['decoded_tables']}")
    print(f"Envelope failures: {result['envelope_failures']}")
    print(f"LUA failures: {result['lua_failures']}")
    print(f"Terrain candidates: {result['terrain_candidates']}")

    if result["candidates"]:
        print()
        print("Terrain candidates:")
        for candidate in result["candidates"]:
            print(
                f"  rowid={candidate['row_id']} "
                f"raw={candidate['raw_size']} "
                f"key={candidate['sql_key_hex']}"
            )
            print(
                "    signals: "
                + ", ".join(candidate["signal_keys"])
            )
            print(
                "    keys: "
                + ", ".join(candidate["keys"])
            )
            for key, field in candidate["fields"].items():
                print(f"    {key}: {field}")

    return 0


def run_terrain_data_structure(
    save: Path,
    world_id: int,
    limit: int,
    examples: int,
    depth: int,
    max_items: int,
    as_json: bool,
) -> int:
    database = SaveDatabase(save)

    try:
        result = probe_terrain_data_structure(
            database,
            world_id=world_id,
            limit=limit,
            examples=examples,
            depth=depth,
            max_items=max_items,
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
    print(f"Scanned ScriptData rows: {result['scanned_records']}")
    print(f"Failures: {result['failures']}")

    candidate = result["candidate"]
    if candidate is None:
        print("Terrain candidate: none")
        return 0

    print(
        "Terrain candidate: "
        f"rowid={candidate['row_id']} "
        f"raw={candidate['raw_size']} "
        f"key={candidate['sql_key_hex']}"
    )
    print(f"Root keys: {candidate['root_keys']}")
    print(f"Scalar root: {candidate['scalar_root']}")

    for name, profile in candidate["fields"].items():
        print()
        print(f"[{name}]")
        print(f"  type: {profile['type']}")

        if profile["type"] != "table":
            print(f"  value: {profile.get('value')}")
            continue

        print(f"  items: {profile['items']}")
        print(f"  key types: {profile['key_types']}")
        print(f"  value types: {profile['value_types']}")
        print(
            "  nested signatures: "
            f"{profile['nested_signatures']}"
        )

        for example in profile["examples"]:
            print(
                f"  example key={example['key']} "
                f"type={example['value_type']}: "
                f"{example['value']}"
            )

    return 0
