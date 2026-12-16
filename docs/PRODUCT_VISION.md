# Product vision

SM Atlas makes an opaque Scrap Mechanic Survival save understandable through
one interactive, searchable browser explorer.

## Product principles

- Read-only: never modify the original save.
- Local-first: the selected save stays on the player's device by default.
- Useful before pretty; truthful before speculative.
- No unnecessary backend, installation or multiple utilities.
- Mines are the first differentiator, not the entire product.

## Target capabilities

| Area | Long-term goal |
| --- | --- |
| Surface map | Terrain cells, known POIs, roads/biomes where supported, filters and inspection |
| Underground | Levels, saved structures, portals, tunnel geometry, reliable physical interiors and entrances where validated |
| Other instances | Warehouses, dungeons, other identifiable worlds and links |
| Creations and vehicles | Positions, metadata, naming and filters |
| Search and layers | Saved structures, entities, resources, known landmarks and personal markers |
| Personal markers | Local notes/bookmarks, import/export |
| Statistics | Exploration, biome/POI/entity counts and diagnostics |
| Navigation | Distances and bearings; real routes only with sufficient evidence |
| Save explorer | Advanced inspection of supported database tables and binary records |

## Boundaries

The core product is not a save editor, cheat menu or game mod.
Unverified geometry, unknown locations and unsupported records must be
clearly identified. Experimental game hooks are developer diagnostics, not
a requirement for ordinary players. No ML is required unless labelled
evidence and independent evaluation justify it.

## Delivery direction

The next product objective is a useful public alpha based on saved evidence,
followed by a broader world explorer and stable v1.0. Accurate collision
mapping is a parallel research track; it does not block release of honest
structural maps. See the [roadmap](ROADMAP.md) for active milestones and the
[status](STATUS.md) for facts, not estimates.

Optional longer-term ideas: save history/comparison, advanced analytics,
community-maintained catalog, localization, optional synchronization and
supporter funding. Keep essential mapping accessible. Monetization, licensing
and hosting commitments remain decisions to be made, not implemented features.

The [original product proposal](https://github.com/thereisnouser/sm-atlas/blob/a9806b2fc6bd9f8770fc7bf7431e930eac3c6179/docs/PRODUCT_VISION.md) is preserved
in Git history for reference; its version sequence is not a release history.
