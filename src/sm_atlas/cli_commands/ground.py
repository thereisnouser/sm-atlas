"""Ground-physics research CLI adapters.

Preserve explicit opt-in game-hook operations and existing output contracts.
The decoding and research implementations remain independent.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..tile_file import InvalidTileFile
from ..ground_truth import render_ground_probe_lua, compare_ground_observations
from ..ground_log_extract import (
    extract_ground_probe_run,
    extract_latest_ground_probe_from_directory,
)
from ..ground_hook import survival_hook_operation, load_portal_entrance
from ..ground_density import inspect_ground_density
from ..ground_hypotheses import compare_trilinear_hypotheses
from ..ground_slope_audit import audit_ground_slopes
from ..ground_byte_audit import audit_ground_voxel_bytes
from ..ground_isovalue_audit import audit_observed_isovalues
from ..ground_normal_field_audit import audit_ground_field_normals
from ..ground_expanded_grid import prepare_expanded_ground_plan


def register_ground_commands(subparsers: argparse._SubParsersAction) -> None:
    grid_parser = subparsers.add_parser(
        "tile-ground-grid-plan",
        help="Prepare NEW off-grid raycast positions using verified prior game hits.",
    )
    grid_parser.add_argument("plan", type=Path)
    grid_parser.add_argument("log", type=Path)
    grid_parser.add_argument("tile", type=Path)
    grid_parser.add_argument("--output", type=Path, required=True)
    grid_parser.add_argument(
        "--size", type=int, choices=(3, 5, 7), default=5,
        help="Number of points per axis, 1m apart (default 5).",
    )

    ground_lua_parser = subparsers.add_parser(
        "tile-ground-lua",
        help="Generate non-installed Lua raycast fragment from tile-world-probe JSON.",
    )
    ground_lua_parser.add_argument("plan", type=Path)
    ground_lua_parser.add_argument("--output", type=Path, required=True)

    ground_hook_parser = subparsers.add_parser(
        "tile-ground-survival",
        help="Preview or explicitly install/remove one-shot Survival Lua hook.",
    )
    ground_hook_parser.add_argument("plan", type=Path)
    ground_hook_parser.add_argument("game_script", type=Path)
    ground_hook_parser.add_argument(
        "--lua", type=Path, required=True,
        help="Exact atlas_ground_probe.lua generated from this plan.",
    )
    ground_hook_parser.add_argument(
        "--navigation-save", type=Path,
        help="Read-only save to resolve a verified portal approach position.",
    )
    ground_hook_parser.add_argument(
        "--portal-id", type=int,
        help="Saved portal ID to navigate to before entering the target world.",
    )
    ground_action = ground_hook_parser.add_mutually_exclusive_group()
    ground_action.add_argument(
        "--install", action="store_true",
        help="Back up and patch the local SurvivalGame.lua (close game first).",
    )
    ground_action.add_argument(
        "--remove", action="store_true",
        help="Back up and remove only the marked SM Atlas block.",
    )

    ground_extract_parser = subparsers.add_parser(
        "tile-ground-extract",
        help="Extract the newest complete plan-matching probe from a game log.",
    )
    ground_extract_parser.add_argument("plan", type=Path)
    ground_extract_parser.add_argument("game_log", type=Path, nargs="?")
    ground_extract_parser.add_argument(
        "--logs-dir", type=Path,
        help="Search game*.log files newest-first in this directory.",
    )
    ground_extract_parser.add_argument("--output", type=Path, required=True)

    ground_compare_parser = subparsers.add_parser(
        "tile-ground-compare",
        help="Compare logged in-game terrain raycasts to the saved-world plan.",
    )
    ground_compare_parser.add_argument("plan", type=Path)
    ground_compare_parser.add_argument("log", type=Path)
    ground_compare_parser.add_argument("--json", action="store_true")

    ground_profile_parser = subparsers.add_parser(
        "tile-ground-profile",
        help="Read-only raw tile voxel columns beside logged game ground hits.",
    )
    ground_profile_parser.add_argument("plan", type=Path)
    ground_profile_parser.add_argument("log", type=Path)
    ground_profile_parser.add_argument("tile", type=Path)
    ground_profile_parser.add_argument("--z-margin", type=int, default=3)
    ground_profile_parser.add_argument("--json", action="store_true")

    ground_hypotheses_parser = subparsers.add_parser(
        "tile-ground-hypotheses",
        help="Read-only comparison of fixed 4/5-bit surface hypotheses.",
    )
    ground_hypotheses_parser.add_argument("plan", type=Path)
    ground_hypotheses_parser.add_argument("log", type=Path)
    ground_hypotheses_parser.add_argument("tile", type=Path)
    ground_hypotheses_parser.add_argument("--json", action="store_true")
    ground_hypotheses_parser.add_argument(
        "--include-6-bit", action="store_true",
        help="Opt in to a separate unverified 6-bit voxel-byte hypothesis.",
    )

    ground_hypotheses_parser.add_argument(
        "--tetrahedral", action="store_true",
        help="Use a fixed six-tetrahedra interpolation instead of trilinear.",
    )

    byte_audit_parser = subparsers.add_parser(
        "tile-ground-byte-audit",
        help="Inspect raw voxel bytes next to verified in-game ground heights.",
    )
    byte_audit_parser.add_argument("plan", type=Path)
    byte_audit_parser.add_argument("log", type=Path)
    byte_audit_parser.add_argument("tile", type=Path)
    byte_audit_parser.add_argument(
        "--radius", type=int, default=1,
        help="Extra nearby voxel columns in XY (0..3, default=1).",
    )
    byte_audit_parser.add_argument("--json", action="store_true")

    isovalue_parser = subparsers.add_parser(
        "tile-ground-isovalue-audit",
        help="Check interpolated byte densities at real game-hit positions.",
    )
    isovalue_parser.add_argument("plan", type=Path)
    isovalue_parser.add_argument("log", type=Path)
    isovalue_parser.add_argument("tile", type=Path)
    isovalue_parser.add_argument("--include-6-bit", action="store_true")
    isovalue_parser.add_argument("--json", action="store_true")

    normals_parser = subparsers.add_parser(
        "tile-ground-normal-audit",
        help="Compare modeled raw-density gradients against in-game surface normals.",
    )
    normals_parser.add_argument("plan", type=Path)
    normals_parser.add_argument("log", type=Path)
    normals_parser.add_argument("tile", type=Path)
    normals_parser.add_argument("--include-6-bit", action="store_true")
    normals_parser.add_argument("--json", action="store_true")

    slope_audit_parser = subparsers.add_parser(
        "tile-ground-slope-audit",
        help="Corroborate raycast slopes with normals and rank modelled rises.",
    )
    slope_audit_parser.add_argument("plan", type=Path)
    slope_audit_parser.add_argument("log", type=Path)
    slope_audit_parser.add_argument("tile", type=Path)
    slope_audit_parser.add_argument("--json", action="store_true")
    slope_audit_parser.add_argument(
        "--include-6-bit", action="store_true",
        help="Also compare 8 unverified 6-bit density hypotheses (24 total).",
    )


def run_tile_ground_survival(
    plan: Path,
    lua_file: Path,
    game_script: Path,
    install: bool,
    remove: bool,
    navigation_save: Path | None = None,
    portal_id: int | None = None,
) -> int:
    try:
        if (navigation_save is None) != (portal_id is None):
            raise ValueError(
                "--navigation-save and --portal-id must be provided together"
            )
        plan_data = json.loads(plan.read_text(encoding="utf-8-sig"))
        entrance = None
        if navigation_save is not None and not remove:
            entrance = load_portal_entrance(
                navigation_save,
                destination_world_id=plan_data["world_id"],
                portal_id=portal_id,
            )
        result = survival_hook_operation(
            game_script,
            plan_data,
            lua_text=lua_file.read_text(encoding="utf-8-sig"),
            action="install" if install else ("remove" if remove else "preview"),
            entrance=entrance,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 1
    print(
        f"Survival Lua hook: action={result['action']} "
        f"installed={result['already_installed']} "
        f"changed={result['will_modify']}"
    )
    print(f"Target: {result['target']}")
    if result.get("backup"):
        print(f"Backup: {result['backup']}")
    print(result["note"])
    if result["action"] == "preview":
        print(
            "No file changed. Completely exit Scrap Mechanic first, "
            "then run again with --install if you want this diagnostic."
        )
    else:
        print(
            "Restart Scrap Mechanic. Enter world 23 and approach within "
            "40m of the target voxel area; the hook will probe once. "
            "After capturing logs, run again with --remove."
        )
    return 0


def run_tile_ground_grid_plan(
    plan: Path, log: Path, tile: Path, output: Path, size: int,
) -> int:
    try:
        original = json.loads(plan.read_text(encoding="utf-8-sig"))
        expanded, summary = prepare_expanded_ground_plan(
            original, log.read_text(encoding="utf-8-sig"), tile,
            grid_size=size,
        )
        if output.resolve() in (plan.resolve(), log.resolve(), tile.resolve()):
            raise ValueError("refusing to overwrite input files")
        output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation: an existing research plan is NEVER replaced.
        with output.open("x", encoding="utf-8") as stream:
            json.dump(expanded, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError,
            InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    print(f"New ground raycast plan: {output}")
    print(
        f"  planned_new_rays={summary['new_planned_rays']} "
        f"new_integer_xy_columns={summary['distinct_integer_xy_columns']} "
        f"new_half_shift_xy_columns={summary['distinct_half_shift_xy_columns']} "
        f"maximum_reference_distance_m="
        f"{summary['largest_distance_from_old_verified_hit_m']}"
    )
    print(
        "These are NEW raycast targets, NOT verified ground measurements. "
        "Generate matching Lua with tile-ground-lua and capture a NEW log. "
        "Do not combine old and new ATLAS_GROUND records."
    )
    return 0


def run_tile_ground_lua(plan: Path, output: Path) -> int:
    try:
        plan_data = json.loads(plan.read_text(encoding="utf-8-sig"))
        generated = render_ground_probe_lua(plan_data)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(generated, encoding="utf-8")
    except (
        OSError, ValueError, json.JSONDecodeError,
    ) as exc:
        print(f"error: {exc}")
        return 1
    print(f"Generated Lua probe: {output}")
    print(
        "This is a callable Lua fragment, NOT an installed mod. "
        "Run smAtlasGroundProbe(actualWorldUserdata) from a permitted "
        "game script in the correct loaded underground world."
    )
    print(
        "Collect ATLAS_GROUND log lines and compare with "
        "'sm-atlas tile-ground-compare'."
    )
    return 0


def run_tile_ground_profile(
    plan: Path, log: Path, tile: Path, z_margin: int, as_json: bool,
) -> int:
    try:
        result = inspect_ground_density(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"), tile,
            z_margin=z_margin,
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Ground voxel profile world={result['world_id']} "
        f"hits={result['hits']}/{result['planned_points']} "
        f"columns={len(result['columns'])} "
        f"local_Z={result['observed_local_z_range']} "
        f"column_window={result['column_z_window']}"
    )
    for column in result["columns"]:
        print(
            f"  XY local={tuple(column['local_xy'])} "
            f"sample_indexes={column['sample_indexes']} "
            f"candidate_z_4bit={column['candidate_vertical_crossings_world_z']['4']} "
            f"candidate_z_5bit={column['candidate_vertical_crossings_world_z']['5']}"
        )
        for item in column["raw_vertical_bytes"]:
            print(
                f"    z={item['z']:>2} raw=0x{item['raw_hex']} "
                f"low4={item['low4']} low5={item['low5']}"
            )
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_hypotheses(
    plan: Path, log: Path, tile: Path, as_json: bool,
    include_six_bit: bool = False, tetrahedral: bool = False,
) -> int:
    try:
        result = compare_trilinear_hypotheses(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"), tile,
            include_six_bit=include_six_bit,
            **({"interpolation": "tetrahedral"} if tetrahedral else {}),
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Ground hypotheses world={result['world_id']} "
        f"measured_hits={result['hits_from_game']} "
        f"fixed_models={result['models_evaluated']} "
        f"interpolation={result.get('interpolation', 'trilinear')}"
    )
    print(
        f"  recorded_FF_voxels={result['written_ff_voxels_in_tile']} "
        f"missing_voxels={result['unknown_voxels_in_tile']}"
    )
    for model in result["models"]:
        print(
            f"  bits={model['bits']} origin={model['lattice_origin_shift_xyz']} "
            f"FF_sensitive={model['ff_sensitive_samples']} "
            f"single={model['single_candidates']} "
            f"missing={model['no_candidates']} "
            f"ambiguous={model['ambiguous_samples']} "
            f"rmse={model['rmse_m']}m "
            f"rmse_after_bias={model['rmse_after_median_offset_m']}m"
        )
    holdout = result["cross_track_holdout"]
    print("  cross_track_holdout=" + holdout["status"])
    for fold in holdout["folds"]:
        if "chosen_bits" not in fold:
            print(
                f"    held_out_lane={fold['held_out_lateral_offset_m']} "
                f"status={fold['status']}"
            )
            continue
        print(
            f"    held_out_lane={fold['held_out_lateral_offset_m']} "
            f"chosen_bits={fold['chosen_bits']} "
            f"origin={fold['chosen_lattice_origin_shift_xyz']} "
            f"training_single={fold['training_unambiguous']}/{fold['training_samples']} "
            f"held_out_single={fold['held_out_unambiguous']}/{fold['held_out_game_hits']} "
            f"missing_game_hits={fold['held_out_missing_game_observations']} "
            f"missing_model_roots={fold['held_out_missing_or_ambiguous']} "
            f"held_out_rmse={fold['held_out_rmse_m']}m "
            f"held_out_rmse_after_training_bias="
            f"{fold['held_out_rmse_after_training_bias_m']}m "
            f"flat_baseline_rmse="
            f"{fold['held_out_flat_baseline_rmse_on_scored_m']}m "
            f"gain_vs_flat={fold['held_out_rmse_gain_over_flat_baseline_m']}m"
        )
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_byte_audit(
    plan: Path, log: Path, tile: Path, radius: int, as_json: bool,
) -> int:
    try:
        result = audit_ground_voxel_bytes(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"),
            tile,
            radius_voxels=radius,
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Voxel byte forensic audit world={result['world_id']} "
        f"game_hits={result['game_ray_hits']} "
        f"unique_columns={result['unique_voxel_columns']} "
        f"radius={result['radius_voxels']} "
        f"missing_voxels={result['absent_voxels_in_tile']} "
        f"recorded_FF={result['written_ff_voxels_in_tile']}"
    )
    for shift in result["shifts"]:
        print(
            f"  sample_z_shift={shift['sample_origin_shift_z']} "
            f"recorded_pairs={shift['recorded_pairs']}/"
            f"{shift['candidate_columns']}"
        )
        for mask in shift["masked_midpoint_checks"]:
            print(
                f"    bits={mask['bits']} "
                f"solid_below_air_above={mask['solid_below_air_above']} "
                f"air_below_solid_above={mask['air_below_solid_above']} "
                f"both_high={mask['both_above_threshold']} "
                f"both_low={mask['both_below_threshold']}"
            )
        print("    bit transitions, low to high Z (bit: 1->0 / 0->1):")
        print("      " + " ".join(
            f"{bit['bit']}:{bit['set_to_clear']}/{bit['clear_to_set']}"
            for bit in shift["bit_transitions"]
        ))
        print("    Most common raw byte pairs (below->above): " + (
            ", ".join(
                f"{p['below_hex']}->{p['above_hex']} x{p['count']}"
                for p in shift["common_raw_pairs"][:8]
            ) or "none"
        ))
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_isovalue_audit(
    plan: Path, log: Path, tile: Path, as_json: bool,
    include_six_bit: bool = False,
) -> int:
    try:
        result = audit_observed_isovalues(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"), tile,
            include_six_bit=include_six_bit,
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Measured-ground isovalue audit world={result['world_id']} "
        f"game_hits={result['game_ray_hits']} "
        f"models={result['models_evaluated']}"
    )
    for model in result["models"]:
        print(
            f"  bits={model['bits']} "
            f"origin={model['lattice_origin_shift_xyz']} "
            f"sampled={model['samples_scored']}/{model['samples_expected']} "
            f"falling={model['falling_density_samples']} "
            f"rising={model['rising_density_samples']} "
            f"flat={model['flat_density_samples']} "
            f"midpoint={model['fixed_midpoint_normalized']} "
            f"observed_median={model['median_observed_normalized_density']} "
            f"fixed_error={model['mean_abs_distance_from_fixed_midpoint']} "
            f"fitted_spread={model['mean_abs_spread_around_sample_median']}"
        )
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_normal_audit(
    plan: Path, log: Path, tile: Path, as_json: bool,
    include_six_bit: bool = False,
) -> int:
    try:
        result = audit_ground_field_normals(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"), tile,
            include_six_bit=include_six_bit,
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Ground normal audit world={result['world_id']} "
        f"game_hits={result['measured_hits']} "
        f"models={result['models_evaluated']}"
    )
    for model in result["models_ranked_by_normal_angle"]:
        print(
            f"  bits={model['bits']} "
            f"origin={model['lattice_origin_shift_xyz']} "
            f"normal_samples={model['samples_scored']}/{model['samples_expected']} "
            f"at_grid_plane={model['grid_plane_samples_scored']} "
            f"non_falling={model['density_not_falling_upward']} "
            f"unavailable={model['flat_or_unavailable_samples']} "
            f"mean_angle_error_deg={model['mean_normal_angle_error_degrees']} "
            f"max_angle_error_deg={model['max_normal_angle_error_degrees']} "
            f"off_grid={model['off_grid_samples_scored']}/{model['samples_expected']} "
            f"off_grid_mean_deg={model['mean_off_grid_normal_angle_error_degrees']} "
            f"cells={model['scored_candidate_xy_cells']} "
            f"off_grid_cells={model['off_grid_candidate_xy_cells']} "
            f"cell_balanced_deg={model['mean_cell_balanced_angle_error_degrees']} "
            f"off_grid_cell_deg="
            f"{model['mean_off_grid_cell_balanced_angle_error_degrees']}"
        )
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_slope_audit(
    plan: Path, log: Path, tile: Path, as_json: bool,
    include_six_bit: bool = False,
) -> int:
    try:
        result = audit_ground_slopes(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"),
            tile, include_six_bit=include_six_bit,
        )
    except (OSError, KeyError, ValueError, json.JSONDecodeError, InvalidTileFile) as exc:
        print(f"error: {exc}")
        return 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(
        f"Ground slope audit world={result['world_id']} "
        f"measured_hits={result['measured_hits']} "
        f"models={result['models_evaluated']}"
    )
    print(f"  recorded_FF_voxels={result['written_ff_voxels_in_tile']}")
    collision_planes = result["measured_collision_plane_evidence"]
    print(
        f"  measured_collision_planes="
        f"{collision_planes['xy_spanning_consistent_groups']} "
        f"matching_pairs={collision_planes['normal_matched_neighbour_pairs']} "
        f"groups={collision_planes['multi_hit_groups']} "
        f"hits_in_spanning_groups="
        f"{collision_planes['hits_in_xy_spanning_consistent_groups']}"
    )
    normal_holdout = result["normal_tangent_lateral_holdout"]
    print(f"  normal_tangent_holdout={normal_holdout['status']}")
    for fold in normal_holdout["folds"]:
        print(
            f"    withheld_lane={fold['held_out_lateral_offset_m']}m "
            f"scored={fold['held_out_scored']}/{fold['planned_targets']} "
            f"game_hits={fold['held_out_game_hits']} "
            f"missing_hits={fold['missing_held_out_game_hits']} "
            f"no_anchor={fold['no_eligible_anchor']} "
            f"normal_tangent_rmse={fold['normal_tangent_rmse_m']}m "
            f"nearest_height_rmse={fold['nearest_anchor_height_rmse_m']}m "
            f"flat_rmse={fold['training_median_flat_rmse_m']}m"
        )
    for lane in result["lanes"]:
        print(
            f"  lane={lane['lateral_offset_m']}m "
            f"rise={lane['observed_end_to_end_rise_m']}m "
            f"normal_checks={len(lane['adjacent_normal_checks'])} "
            f"normal_grade_disagreement="
            f"{lane['mean_normal_grade_disagreement']}"
        )
    print(
        "  2D patch-grade models (coverage first; directional grades are m/m):"
    )
    for model in result["models_ranked_by_patch_grade_error"]:
        print(
            f"  bits={model['bits']} "
            f"origin={model['lattice_origin_shift_xyz']} "
            f"FF_sensitive={model['ff_sensitive_samples']} "
            f"patch={model['patch_segments_scored']}/"
            f"{model['measured_patch_segments']} "
            f"patch_mae={model['mean_absolute_patch_grade_error']} "
            f"along_mae={model['mean_absolute_local_grade_error']} "
            f"cross_mae={model['mean_absolute_cross_track_grade_error']} "
            f"normal_mae={model['mean_absolute_patch_normal_grade_error']} "
            f"rise_mae={model['mean_absolute_rise_error_m']}m "
            f"height_rmse={model['rmse_height_m']}m"
        )
    # This is NOT a correction of the candidate surface: a constant
    # tilt is fitted to the same game observations merely to identify
    # systematic versus irregular mismatch.
    top_model = result["models_ranked_by_patch_grade_error"][0]
    print("  Leading model: signed tilt error vs local irregularity (m/m):")
    for direction, key in (
        ("along", "along_direction_bias"),
        ("cross", "cross_direction_bias"),
    ):
        diagnostic = top_model[key]
        print(
            f"    {direction} "
            f"game_mean={diagnostic['observed_mean_grade']} "
            f"model_mean={diagnostic['model_mean_grade']} "
            f"mean_error={diagnostic['mean_signed_grade_error']} "
            f"error_after_tilt_diagnostic="
            f"{diagnostic['mae_after_constant_tilt_diagnostic']}"
        )
    print("WARNING: " + result["warning"])
    return 0


def run_tile_ground_extract(
    plan: Path, game_log: Path | None, output: Path,
    logs_dir: Path | None = None,
) -> int:
    try:
        if (game_log is None) == (logs_dir is None):
            raise ValueError(
                "provide either game_log or --logs-dir, but not both"
            )
        if output.resolve() == plan.resolve():
            raise ValueError("refusing to overwrite the ground plan")
        plan_data = json.loads(plan.read_text(encoding="utf-8-sig"))
        if logs_dir is None:
            assert game_log is not None
            source = game_log
            extracted, summary = extract_ground_probe_run(
                plan_data,
                game_log.read_text(encoding="utf-8-sig", errors="replace"),
            )
        else:
            extracted, summary, source = (
                extract_latest_ground_probe_from_directory(
                    plan_data, logs_dir,
                )
            )
        if output.resolve() == source.resolve():
            raise ValueError("refusing to overwrite the source game log")
        output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation keeps an earlier trusted extraction intact.
        with output.open("x", encoding="utf-8") as stream:
            stream.write(extracted)
    except (OSError, KeyError, TypeError, ValueError,
            json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 1
    print(
        f"Validated game probe: world={summary['world_id']} "
        f"records={summary['extracted_records']}/"
        f"{summary['expected_points']} "
        f"upward_ground={summary['game_ground_hits']} "
        f"other_or_miss={summary['other_hits_or_misses']}"
    )
    print(f"  source_game_log={source}")
    print(
        f"  selected_run={summary['selected_marker_number']}/"
        f"{summary['total_probe_markers_found']} "
        f"marker_line={summary['selected_marker_line']} "
        f"matching_runs={summary['matching_runs_found']}"
    )
    print(f"Saved verified observation records: {output}")
    print("WARNING: " + summary["warning"])
    return 0


def run_tile_ground_compare(plan: Path, log: Path, as_json: bool) -> int:
    try:
        result = compare_ground_observations(
            json.loads(plan.read_text(encoding="utf-8-sig")),
            log.read_text(encoding="utf-8-sig"),
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 1

    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(
        f"Ground comparison world={result['world_id']} "
        f"logged={result['logged_points']}/{result['planned_points']} "
        f"terrain_surface={result['terrain_surface_hits']} "
        f"non_upward={result['non_upward_terrain_surface_hits']} "
        f"other_or_miss={result['other_hits_or_misses']} "
        f"not_sampled={result['not_sampled']}"
    )
    errors = result["measured_minus_predicted"]
    print(
        f"  Height difference: median_bias={errors['median_offset_m']}m "
        f"mean_error={errors['mean_error_m']}m "
        f"rmse={errors['rmse_m']}m "
        f"max_error={errors['max_absolute_error_m']}m "
        f"max_after_bias={errors['max_residual_after_median_offset_m']}m"
    )
    for track in result["track_summaries"]:
        print(
            f"  track lateral={track['lateral_offset_m']}m "
            f"terrain_hits={track['terrain_surface_hits']} "
            f"adjacent_segments={track['adjacent_measured_segments']} "
            f"max_observed_gradient={track['max_observed_absolute_gradient']}"
        )
    if result["terrain_surface_hits"] < result["planned_points"]:
        print(
            "WARNING: incomplete ground hits. Cave ceiling, unloaded cell, "
            "asset intercept or wrong cast interval may be responsible. "
            "Do not infer walkability."
        )
    print(
        "WARNING: physics raycast hits are observations, not proof "
        "of character movement or capsule clearance."
    )
    return 0
