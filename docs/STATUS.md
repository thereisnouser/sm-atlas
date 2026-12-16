# Current product status

_Last reviewed: 2026-12-16. Baseline: PR [#45](https://github.com/thereisnouser/sm-atlas/pull/45), commit `a9806b2`._

**Development preview.** No public hosted release is confirmed. The next
delivery target is a public alpha of the save-backed explorer. Exact
collision geometry is a separate, blocked research track.

## Capability inventory

| Capability | State | Evidence / boundary |
| --- | --- | --- |
| Local read-only save loading | Implemented | SQLite/WASM Worker; Python opens SQLite read-only |
| World discovery and portal graph | Implemented, real-save decoder checked | 25 worlds, 69 portals, 8 underground worlds in one private save |
| Underground saved centerlines | Implemented, real-save decoder checked | 6,702 points; exact independent Python/JS coordinate parity |
| Cave/pocket placements and catalog tags | Implemented, real-save decoder checked | Source-aware known placements; unknown identities/adjacency marked uncertain |
| Underground structural search | Implemented, synthetic UI tested | Current/all underground worlds, categories, IDs, names and map focus |
| Map interaction | Implemented, synthetic UI tested | Pan/zoom, saved-Z slicing, portal-cell grouping, contact browsing and SVG export |
| Offline app shell | Implemented, synthetic UI tested | Chromium offline reload and local save parsing; no saves cached; deployed upgrades unverified |
| Authentic-save visual acceptance | Pending | Real JS module parity is not real-save Chromium UI acceptance |
| Surface explorer | Partial research only | Python terrain inspection/probes exist; product-ready browser surface map pending |
| Other instance maps, creations/vehicles, general world search, markers, advanced explorer | Planned | World discovery alone is not a complete viewer for these areas |
| Physical cave surfaces, entrances, walkability and routing | Unverified | Candidate density/interpolation models fail to reproduce measured terrain |
| Public hosting, production release and final license decision | Pending | Static build exists; no confirmed deployment or project-level LICENSE in baseline tree |

## Research boundary

Fifteen original upward Drill2 game raycasts are verified. Trilinear and
fixed tetrahedral candidate surfaces underperform a training-only flat
baseline on every held-out lane. Game-normal tangent predictions are much
closer locally but use live physics evidence, not a saved-tile decoder.
No physical cave route is validated. A wider 25-target experiment is
prepared but not measured. See [research index](VOXEL_GROUND_TRUTH.md).

## Validation evidence

- Private authentic save (71,270,400 bytes): independent Python and bundled
  JavaScript agree on selected terrain records, ordered coordinate and
  placement digests across eight underground worlds. No private digests or
  save bytes are committed.
- D4: 295 lines, 3,378 points, 26 cave cells, 666 pocket fragments, 549 known
  logical pocket placements (83 multi-fragment).
- D6: 286 lines, 3,324 points, 26 cave cells, 687 pocket fragments, 545 known
  logical pocket placements (102 multi-fragment).
- All known logical pocket placements have full source coverage; no
  overlapping source chunks or catalog extent mismatches in this test save.
- CI: [baseline main run](https://github.com/thereisnouser/sm-atlas/actions/runs/49778691602)
  passed Python, browser-reader and synthetic Chromium checks. This does
  not prove authentic visual acceptance or deployed cache behavior.

## Active constraints

Do not claim release readiness, exact cave entrances, reliable collision
meshes or traversable paths until their explicit gates pass. Update this
inventory after a relevant change, not after every individual research
experiment. Detailed historical checks and decision history are preserved
in the [pre-reorganization roadmap](https://github.com/thereisnouser/sm-atlas/blob/a9806b2fc6bd9f8770fc7bf7431e930eac3c6179/docs/ROADMAP.md).
