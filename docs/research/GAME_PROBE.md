# Safe game-physics measurement protocol

This is an optional developer experiment, not a requirement for Atlas users.
It modifies an installed game script only with explicit `--install`.
Use a disposable Survival save copy; close the game before installation or
removal, retain backups and do not use multiplayer or an irreplaceable save.

## Prepare the wider measurement

Use the original matching `ground_plan.json`, `atlas_ground_hits.log`
and raw `.tile`. Work in a private directory outside Git. Set
`$tile`, `$gameScript` and `$logsDir` to the actual local paths.

```powershell
sm-atlas tile-ground-grid-plan .\ground_plan.json .\atlas_ground_hits.log $tile --output .\ground_grid_plan.json
sm-atlas tile-ground-lua .\ground_grid_plan.json --output .\atlas_ground_grid.lua
```

The plan uses 25 distinct off-grid XY columns. Nearest old measured Z
only positions the short downward ray; a miss is not empty terrain.
The CLI refuses to overwrite an existing plan. Preserve the exact
original plan/Lua pairs for rollback.

## Capture and restore

If an earlier hook is installed, remove it with the exact old plan/Lua
pair before installing the new hook. Back up the game script and the
test save. Verify the preview and inspect the actual game path.

```powershell
sm-atlas tile-ground-survival .\ground_grid_plan.json $gameScript --lua .\atlas_ground_grid.lua
# Only after closing the game, backing up the test save and removing the old hook:
sm-atlas tile-ground-survival .\ground_grid_plan.json $gameScript --lua .\atlas_ground_grid.lua --install
```

Enter the correct saved world and approach the loaded target area through
normal gameplay. Check the probe HUD and log markers. After capture,
close the game and remove the exact new hook:

```powershell
sm-atlas tile-ground-survival .\ground_grid_plan.json $gameScript --lua .\atlas_ground_grid.lua --remove
sm-atlas tile-ground-extract .\ground_grid_plan.json --logs-dir $logsDir --output .\atlas_ground_grid_hits.log
sm-atlas tile-ground-compare .\ground_grid_plan.json .\atlas_ground_grid_hits.log
```

Compare the restored script with its known clean backup. Do not merge
records from separate runs. Missing observations must remain unknown.
If removal fails, stop and diagnose rather than overwriting unrelated
changes. Do not enable developer launch options on an original save.

## Detailed reference

The [original measurement and rollback notebook](https://github.com/thereisnouser/sm-atlas/blob/a9806b2fc6bd9f8770fc7bf7431e930eac3c6179/docs/VOXEL_GROUND_TRUTH.md)
preserves API references, coordinate anchoring, original experiment details,
HUD troubleshooting, the optional portal approach guide and the full
reversible hook procedure. Use its safety precautions. Saved world IDs and
coordinates in the historical example are specific to that test save,
not universal game locations.
