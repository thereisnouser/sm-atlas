/** Saved-object search UI, index lifetime and cross-world focus orchestration. */
import { indexSavedObjects, searchSavedObjects,
  searchSavedObjectsAcrossWorlds } from "./map-search.mjs";

export function createSearchController({
  $, element, getWorldContext, getActiveGeometry, askWorker, selectWorld,
  mapRenderer, mapSelection, revealAllHeights, drawTunnelMap, focusMap,
}) {
  let globalSearchIndex = [];
  let globalIndexEpoch = 0;
  let globalIndexState = "idle";
  let pendingSearchTarget = null;

  function focusSavedSearchResult(item) {
    const activeGeometry = getActiveGeometry();
    if (!activeGeometry || !mapRenderer.projection) return false;
    // Validate against the active world, not stale results from a prior save.
    const present = indexSavedObjects(activeGeometry).some((candidate) =>
      candidate.kind === item.kind && candidate.id === item.id
      && candidate.index === item.index && candidate.x === item.x
      && candidate.y === item.y);
    if (!present) return false;
    // A result may be hidden by an unrelated height slice. Always reveal it.
    revealAllHeights();
    mapSelection.selectSearchResult(item);
    drawTunnelMap(activeGeometry);
    if (mapRenderer.projection) {
      const point = mapRenderer.projection(item.x, item.y);
      focusMap(point.x, point.y, 4);
    }
    return true;
  }

  function inspectContactTarget(target) {
    const activeGeometry = getActiveGeometry();
    if (!activeGeometry) return;
    const item = indexSavedObjects(activeGeometry).find((candidate) =>
      candidate.kind === target.kind
      && candidate.id === target.id && candidate.index === target.index);
    if (!item) return;
    // Make the target visible even if its optional layer was hidden.
    if (item.kind === "group") $("show-caves").checked = true;
    else $("show-pockets").checked = true;
    focusSavedSearchResult(item);
  }

  function updateObjectSearch() {
    const { save } = getWorldContext();
    const activeGeometry = getActiveGeometry();
    const list = $("map-search-results");
    list.replaceChildren();
    const query = $("map-search-input").value.trim();
    const category = $("map-search-category").value;
    const status = $("map-search-status");
    const all = $("map-search-scope").value === "all";
    let indexed;
    if (all) {
      if (globalIndexState !== "ready") {
        status.textContent = globalIndexState === "error"
          ? "Could not index all underground worlds. Current-world search remains available."
          : "Indexing saved structures across underground worlds locally…";
        return;
      }
      indexed = globalSearchIndex;
    } else {
      if (!activeGeometry) {
        status.textContent = "Select an underground world to search its saved objects.";
        return;
      }
      indexed = indexSavedObjects(activeGeometry);
    }
    if (!query && category === "all") {
      status.textContent = "Search " + indexed.length + " saved placements and tunnel centerlines "
        + (all ? "across all underground worlds." : "in this world.")
        + " Choose a category to browse without typing.";
      return;
    }
    const { matches, total } = all
      ? searchSavedObjectsAcrossWorlds(indexed, query, 30, category)
      : searchSavedObjects(indexed, query, 30, category);
    status.textContent = total + " matching saved object" + (total === 1 ? "" : "s")
      + (total > matches.length ? " · showing first " + matches.length : "");
    for (const match of matches) {
      const button = element("button", "map-search-result");
      button.type = "button";
      const destination = all ? save?.worlds.find((w) => w.id === match.worldId) : null;
      button.append(element("span", "map-search-name", match.label));
      button.append(element("span", "map-search-detail",
        (destination ? destination.label + " · " : "") + match.details));
      button.addEventListener("click", () => {
        if (all && match.worldId !== getWorldContext().selected) {
          pendingSearchTarget = match;
          selectWorld(match.worldId);
        } else if (getActiveGeometry()) {
          focusSavedSearchResult(match);
        } else if (all) {
          pendingSearchTarget = match;
          selectWorld(match.worldId);
        }
      });
      list.append(button);
    }
  }

  async function indexAllUndergroundWorlds() {
    const { save } = getWorldContext();
    const epoch = ++globalIndexEpoch;
    const ids = save?.worlds.filter((w) => w.kind === "underground").map((w) => w.id) || [];
    globalSearchIndex = [];
    globalIndexState = "loading";
    updateObjectSearch();
    try {
      const entries = [];
      // Worker accepts small batches and reuses its existing decoded-world cache.
      for (let offset = 0; offset < ids.length; offset += 32) {
        const batch = await askWorker({
          type: "search-index", worldIds: ids.slice(offset, offset + 32),
        });
        if (epoch !== globalIndexEpoch) return;
        entries.push(...batch);
      }
      if (epoch !== globalIndexEpoch) return;
      globalSearchIndex = entries;
      globalIndexState = "ready";
      updateObjectSearch();
    } catch (error) {
      if (epoch !== globalIndexEpoch) return;
      globalSearchIndex = [];
      globalIndexState = "error";
      updateObjectSearch();
    }
  }

  function reset() {
    ++globalIndexEpoch;
    globalSearchIndex = [];
    globalIndexState = "idle";
    pendingSearchTarget = null;
  }

  function resetFilters() {
    $("map-search-input").value = "";
    $("map-search-scope").value = "current";
    $("map-search-category").value = "all";
  }

  function onWorldSelected(id) {
    if (pendingSearchTarget && pendingSearchTarget.worldId !== id) {
      pendingSearchTarget = null;
    }
  }

  function onWorldLoaded(id) {
    if (pendingSearchTarget?.worldId === id) {
      const requested = pendingSearchTarget;
      pendingSearchTarget = null;
      focusSavedSearchResult(requested);
    }
  }

  function bind() {
    $("map-search-input").addEventListener("input", updateObjectSearch);
    $("map-search-scope").addEventListener("change", updateObjectSearch);
    $("map-search-category").addEventListener("change", updateObjectSearch);
  }

  return { updateObjectSearch, indexAllUndergroundWorlds, inspectContactTarget,
    reset, resetFilters, onWorldSelected, onWorldLoaded, bind };
}
