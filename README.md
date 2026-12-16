# SM Atlas

**A browser-first, local-first world explorer for Scrap Mechanic Survival.**

Open a local `save.db` to discover saved worlds, portal relationships and
underground structures without uploading the save. The long-term goal is
one explorer for the entire Survival world, not only mines.

**Status: development preview; no public release or hosted production site.**

## What works

- Local SQLite/WASM save loading in a Web Worker.
- World discovery, saved portal links and underground world selection.
- Saved tunnel centerlines and cave/pocket placement bounds, with catalog
  labels where known.
- Pan/zoom, height filtering, object and tunnel search, contact inspection
  and standalone SVG export.
- Offline reopening after a successful first visit on HTTPS/localhost.

The map shows saved structural evidence, **not verified cave interiors,
physical entrances or traversable routes**. Independent Python/JavaScript
checks on one authentic save agree on 25 worlds, 69 portals, eight underground
worlds and 6,702 tunnel points. Synthetic Chromium checks pass; authentic-save
browser acceptance and hosted deployment are still pending.

## Run the browser preview locally

Requires Node.js 22+ and Python 3.12+ for the local static server.

```bash
cd web
npm ci
npm run build
python -m http.server 8000 --directory dist
```

Open http://localhost:8000 and choose a local save. The browser build contains
its SQLite runtime; no save-upload service or runtime CDN is required.
Python is not required by players once the static site is hosted.

## Documentation

- [Development guide](docs/DEVELOPMENT.md) — setup, architecture and tests.
- [Roadmap](docs/ROADMAP.md) — public delivery goals.
- [Research](docs/RESEARCH.md) — evidence, experimental methods and limitations.

SM Atlas is an unofficial community project and is not affiliated with
Axolot Games. See [third-party notices](THIRD_PARTY_NOTICES.md).
