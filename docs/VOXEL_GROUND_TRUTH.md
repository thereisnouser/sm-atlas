# Cave collision research

**Research track R1: blocked on new game measurements.** The player-facing
map is based on saved structural evidence. No physical voxel decoder,
collision mesh, entrance position or walkable route is validated.

## Evidence summary

| Experiment | Finding |
| --- | --- |
| Original Drill2 physics | 15 genuine upward terrain hits; matching plan/log/tile and saved socket alignment |
| Fixed 4/5-bit trilinear models | Held-out lane RMSE 0.288–0.349 m after training-only bias correction |
| Flat training-only baseline | Held-out RMSE 0.038–0.120 m; beats every selected saved-byte model |
| Game-normal tangent baseline | Held-out RMSE 0.011–0.021 m; uses nearby live physics observations, not saved bytes |
| Coplanarity | One measured four-point XY-spanning patch with about 0.0000033 m plane residual; not proof of a unique triangle |
| Fixed six-tetrahedra field | Held-out RMSE 0.327–0.355 m; alternative interpolation alone is insufficient |

The real-data metrics above are reported from prior independent local
replays, not a fresh execution of the packaged CLI in this documentation
change. All 15 measurements occupy one small correlated area.
Six-bit packing, lattice offsets, thresholds and meshing remain hypotheses.

## Next decisive experiment

Capture the prepared 5×5 off-grid raycast plan in a disposable test save.
The 25 targets are not yet 25 measured hits. Preserve missing hits and
unexpected collisions, then evaluate the wider evidence without using
it as both a tuning and validation set.

[Game measurement protocol](research/GAME_PROBE.md) contains the safe
preparation, installation, extraction and removal procedures. The original
full research notebook, including all earlier formulas, commands, negative
results and troubleshooting, is preserved at the immutable
[pre-reorganization commit](https://github.com/thereisnouser/sm-atlas/blob/a9806b2fc6bd9f8770fc7bf7431e930eac3c6179/docs/VOXEL_GROUND_TRUTH.md).
It remains a historical record, not a list of current tasks.

## Reproduction tools

`sm-atlas tile-ground-hypotheses` (optional `--tetrahedral` and
`--include-6-bit`), `tile-ground-byte-audit`,
`tile-ground-isovalue-audit`, `tile-ground-normal-audit` and
`tile-ground-slope-audit` are developer-only diagnostics.
Keep the original plan/log/tile inputs outside the repository. Use the
original command help and preserved notebook for parameters. No further
candidate fitting on the old 15 observations should be mistaken for
independent validation.
