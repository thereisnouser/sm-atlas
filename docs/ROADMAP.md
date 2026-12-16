# Delivery roadmap

_Last reviewed: 2026-12-16._

This is the public delivery sequence, not a log of completed experiments.
[Status](STATUS.md) owns current evidence; [vision](PRODUCT_VISION.md) owns
long-term scope; [research](VOXEL_GROUND_TRUTH.md) owns scientific findings.

## M1 — Public alpha (active product milestone)

A player can open a hosted static site, choose a local save, inspect saved
underground structures and understand what the map does and does not show.

- [ ] A01 — Complete authentic-save Chromium acceptance and local-only
  Python/browser parity using the checked-in tools.
- [ ] A02 — Audit loading/error states, unsupported and sparse worlds,
  accessibility and large-save performance; fix release-blocking issues.
- [ ] A03 — Prepare reproducible static hosting (Cloudflare Pages preferred),
  test cache upgrades and document privacy.
- [ ] A04 — Resolve first-release license and distribution requirements;
  publish a clearly labelled alpha with known limitations and quick start.

**Exit gate:** authentic browser acceptance and privacy checks pass,
hosted build is verified, release blockers are resolved, and there are no
unsubstantiated physical geometry or routing claims.

## R1 — Cave collision research (parallel; blocked on new evidence)

- [ ] R01 — Capture the prepared 25 new off-grid targets in a disposable
  game save, retaining misses and non-floor observations.
- [ ] R02 — Compare fixed candidates against that wider evidence, with
  coverage, shape/normal metrics and simple baselines; predeclare any new
  candidate model and separate fitting from validation.
- [ ] R03 — Validate collision geometry and actual character clearance
  before exposing physical entrances or walkable routes.

**Exit gate:** independent game observations support the physical model;
unknown terrain remains unknown. Do not use further fitting to the same
15 old points as a substitute for new evidence. R1 does **not** block M1.

## M2 — Surface and general world exploration (next product milestone)

- [ ] S01 — Establish a verified saved surface-cell representation and
  render an interactive browser map with cell inspection.
- [ ] S02 — Add supported surface POI labels, layers and search.
- [ ] S03 — Extend supported map views to other saved world/instance types.

**Exit gate:** useful surface and instance views, source-backed metadata,
unknown records visibly distinguished and real-save checks.

## M3 — Broader save explorer

- [ ] E01 — Creations, vehicles and other reliably decoded entities.
- [ ] E02 — Global cross-world search, personal markers/notes, local
  import/export, distance and bearing helpers.
- [ ] E03 — Statistics and advanced save inspection.

## M4 — Stable v1.0

Production UX, compatibility, privacy, documentation, performance and
reliable release process for the whole supported explorer. Routes remain
conditional on R1. Exact version names and dates are not promises.

## Working rules

One product task at a time; research work must have a falsifiable question
and a stated next evidence requirement. Do not let blocked research halt
independent product progress. Each change has acceptance criteria, tests
and a concise status update. See [development guide](DEVELOPMENT.md).
