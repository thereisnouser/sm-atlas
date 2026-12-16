# Development guide

## Repository map

```text
sm-atlas/
  web/                  browser product and static build
    app.mjs             application lifecycle and module coordination
    save-worker.js      local SQLite lifetime, request dispatch, layout cache
    save-worker-client.mjs
                        Worker lifecycle, request correlation and transfer lists
    save-reader.mjs     binary save and world/portal decoding
    tunnel-reader.mjs   saved underground record decoding
    map-renderer.mjs    saved SVG map and inspection panels
    world-navigation.mjs
                        world list, graph and details
    search-controller.mjs
                        search UI and index lifetime
    *.mjs               geometry, camera, selection, layers, search, export
    tests/              Node regression tests
  src/sm_atlas/         independent Python inspection and research CLI
    formats/            generic binary codecs
    database.py         read-only SQLite access
    worlds.py, portals.py, world_graph.py
                        saved world/portal model
    underground_*.py    saved underground structure and candidate graphs
    terrain_*.py        surface/voxel inspection and experimental probes
    tile_density.py     shared density byte access and experimental sample primitive
    tile_*.py           tile file decoding, transforms and candidate geometry
    ground_*.py         game-physics evidence and experimental hypotheses
    cli.py              command parsing and orchestration
    cli_commands/       extracted command-family registration and handlers
  tests/                Python regression tests
  scripts/              catalog generation, parity and browser acceptance
  docs/                 public roadmap, developer guide and research
  .github/workflows/    CI
```

The browser is the player-facing product; Python is an independent
verification and research tool, not a runtime dependency of the website.
A save goes from File API to the Worker and local SQLite/WASM, then
decoded data flows to the UI. Static assets are built to `web/dist/`.
The Service Worker caches only the allowlisted app shell, never the save.

## Setup and checks

Python 3.12+, Node.js 22+:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
npm --prefix web ci
npm --prefix web run check
npm --prefix web test
python scripts/export_web_tile_catalog.py --check
npm --prefix web run build
python -m pip install playwright==1.56.0
python -m playwright install chromium
python scripts/browser_smoke.py
python scripts/browser_acceptance.py --synthetic --timeout 90
```

CI runs Python tests, browser-reader/build and Chromium smoke/acceptance.
The browser smoke runner is pinned to Ubuntu 24.04 for compatibility
with Playwright 1.56.0.

### Authentic-save verification (local only)

```bash
python scripts/verify_browser_parity.py "/private/path/to/save.db"
python scripts/browser_acceptance.py --save "/private/path/to/save.db"
```

The former compares independent decoders; the latter loads the original
file through the real Chromium picker and checks rendered counts while
blocking non-local requests. Never commit authentic saves, logs or private
coordinates. See [research](RESEARCH.md) for verified evidence.

## Engineering rules

- Use the actual code and binary contracts before changing a decoder.
- Prefer minimal, independently tested changes; keep Python/JS parity for
  shared facts. Experimental fields must not leak into trusted product data.
- Keep feature/research branches short-lived; review the exact diff,
  run all checks, then squash merge. Do not force-push main.
- Repository code, docs, commits and PRs use English. Keep README concise;
  update public evidence and roadmap only when relevant facts or delivery goals change.
- Use synthetic fixtures in CI. Game assets, private evidence and generated
  probe outputs stay local. Game hooks require explicit opt-in, test-save
  copies, backups and verified rollback.

## Module boundaries and maintenance

The Python CLI has a compact central dispatch module; terrain command registration
and handlers now live in `cli_commands/terrain.py`; the ground-physics
commands live in `cli_commands/ground.py`; tile inspection and geometry
commands live in `cli_commands/tile.py`; underground commands live in
`cli_commands/underground.py`; save, world, portal and table commands
live in `cli_commands/save.py`. All handlers and registration are now
separated from the central CLI, which uses an explicit command-to-handler
and positional-argument registry. The browser UI
coordinates application state in `app.mjs`; Worker lifecycle
and request correlation live in `save-worker-client.mjs`. Viewport state,
zoom, pointer drag and focus live in `map-viewport.mjs`; saved-Z controls
and selected-object state live in `elevation-controls.mjs` and
`map-selection.mjs`. SVG geometry rendering and saved-object inspection
panels live in `map-renderer.mjs` with explicit application callbacks.
Search indexing, results and cross-world focus live in `search-controller.mjs`;
`map-search.mjs` remains the shared pure indexing and matching module.
World list, graph and details rendering live in `world-navigation.mjs`.
`app.mjs` retains save loading, selection and asynchronous orchestration
as a cohesive composition root. These are working modules, not disposable experiments. Refactor in isolated, tested
PRs without changing command names, public import paths, save decoding
contracts or static build behavior.

Python domain boundaries follow actual dependencies:

- `formats/`, `database.py` and `tile_file.py` provide binary/read-only foundations.
- `worlds.py`, `portals.py` and `world_graph.py` model saved world records.
- `terrain_*.py` decodes and inspects terrain records; underground decoding
  also uses the ScriptData envelope and Lua value format from this area.
- `underground_*.py` models saved structures, groups, maps and explicitly
  experimental topology/routes. Tile-world transforms depend on its layout.
- `tile_density.py` owns shared byte loading, occupancy, filename dimensions
  and experimental vertical iso-crossing sampling. Voxel connectivity,
  candidate routing and ground evidence use these primitives directly.
- `ground_*.py` compares measured observations and candidate models;
  `ground_hook.py` and `ground_log_extract.py` are explicit experiment adapters.

Existing private helper import names in `tile_voxel_space.py` and
`tile_voxel_walk.py` are retained for compatibility. Cross-domain imports
are real dependencies, not a reason to duplicate decoders or mass-move
files behind cosmetic aliases. Keep stable module paths until a specific
boundary warrants extraction. CLI and browser decomposition are implemented.
