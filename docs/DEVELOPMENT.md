# Development guide

## Repository map

```text
sm-atlas/
  web/                  browser product and static build
    app.mjs             UI orchestration, SVG map, search and state
    save-worker.js      local SQLite lifetime, request dispatch, layout cache
    save-worker-client.mjs
                        Worker lifecycle, request correlation and transfer lists
    save-reader.mjs     binary save and world/portal decoding
    tunnel-reader.mjs   saved underground record decoding
    *.mjs               map geometry, groups, layers, search, export
    tests/              Node regression tests
  src/sm_atlas/         independent Python inspection and research CLI
    formats/            generic binary codecs
    database.py         read-only SQLite access
    worlds.py, portals.py, world_graph.py
                        saved world/portal model
    underground_*.py    saved underground structure and candidate graphs
    terrain_*.py        surface/voxel inspection and experimental probes
    tile_*.py           tile file decoding, transforms and candidate geometry
    ground_*.py         game-physics evidence and experimental hypotheses
    cli.py              command parsing and orchestration
    cli_commands/       extracted command-family registration and handlers
  tests/                Python regression tests
  scripts/              catalog generation, parity and browser acceptance
  docs/                 public product, status, roadmap and research index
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
coordinates. See [status](STATUS.md) for which checks actually ran.

## Engineering rules

- Use the actual code and binary contracts before changing a decoder.
- Prefer minimal, independently tested changes; keep Python/JS parity for
  shared facts. Experimental fields must not leak into trusted product data.
- Keep feature/research branches short-lived; review the exact diff,
  run all checks, then squash merge. Do not force-push main.
- Repository code, docs, commits and PRs use English. Keep README concise;
  update status on evidence changes and roadmap on priority changes.
- Use synthetic fixtures in CI. Game assets, private evidence and generated
  probe outputs stay local. Game hooks require explicit opt-in, test-save
  copies, backups and verified rollback.

## Technical debt and refactoring order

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

1. Separate Python command families (world/save, underground, tile/terrain,
   ground physics) behind existing CLI entry points.
2. Extract browser UI state, map rendering and search orchestration into
   focused modules; keep the Worker message contract stable.
3. Group research modules by domain when dependency boundaries are clear;
   preserve compatibility where required.

Do not do a mass move just for cosmetic directory names. The CLI and browser
boundary refactors are implemented; further domain organization should be
justified by dependency boundaries and compatibility, not line counts.
