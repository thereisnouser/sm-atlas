import { buildWorldGraph } from "./save-reader.mjs";
import { preferredUndergroundWorld } from "./tunnel-reader.mjs";
import { createMapViewport } from "./map-viewport.mjs";
import { indexSavedObjects, searchSavedObjects,
  searchSavedObjectsAcrossWorlds } from "./map-search.mjs";
import { createElevationControls } from "./elevation-controls.mjs";
import { createMapSelection } from "./map-selection.mjs";
import { createMapRenderer } from "./map-renderer.mjs";
import { standaloneMapSvg } from "./map-export.mjs";
import { createSaveWorkerClient } from "./save-worker-client.mjs";

const $ = (id) => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
const bucketOrder = ["overworld", "underground", "warehouse", "dungeon", "other"];
let save = null;
let graph = null;
let selected = null;
let busy = false;
let tunnelSelectionEpoch = 0;
let activeGeometry = null;
const mapSelection = createMapSelection();
let coverageEpoch = 0;
let manuallySelectedWorld = false;
let undergroundCoverage = new Map();
let globalSearchIndex = [];
let globalIndexEpoch = 0;
let globalIndexState = "idle";
let pendingSearchTarget = null;
const { disposeWorker, askWorker, inspectLocalSave } = createSaveWorkerClient();
const { applyMapView, resetMapView, focusMap, bind: bindMapViewport } = createMapViewport($);
const { resetElevationControls, configureElevationControls, activeElevationBand,
  revealAllHeights, bind: bindElevationControls } = createElevationControls($, () => {
  if (activeGeometry) drawTunnelMap(activeGeometry);
});
const mapRenderer = createMapRenderer({
  $, svg, element, mapSelection, activeElevationBand, applyMapView,
  getWorldContext: () => ({ save, selected }),
  selectWorld, onContact: inspectContactTarget,
});
const { drawTunnelMap, clearProjection } = mapRenderer;

async function enableOfflineAccess() {
  const status = $("offline-status");
  if (!("serviceWorker" in navigator) || !window.isSecureContext) {
    status.textContent = "Offline use requires HTTPS or localhost";
    status.dataset.state = "unavailable";
    return;
  }
  try {
    await navigator.serviceWorker.register(
      new URL("./service-worker.js", import.meta.url), { scope: "./" });
    await navigator.serviceWorker.ready;
    status.textContent = "App files cached · ready for offline use";
    status.dataset.state = "ready";
  } catch {
    // A failed optional cache must never prevent normal local save reading.
    status.textContent = "Offline cache unavailable · online use still works";
    status.dataset.state = "unavailable";
  }
}
void enableOfflineAccess();

function svg(tag, attributes = {}, content) {
  const element = document.createElementNS(ns, tag);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, String(value));
  }
  if (content !== undefined) element.textContent = String(content);
  return element;
}

function element(tag, className, text) {
  const result = document.createElement(tag);
  if (className) result.className = className;
  if (text !== undefined) result.textContent = String(text);
  return result;
}

function setMessage(text, isError = false) {
  $("message").textContent = text;
  $("message").classList.toggle("error", isError);
}

function formatKind(kind) {
  return kind[0].toUpperCase() + kind.slice(1);
}

function sortedWorlds() {
  return [...save.worlds].sort((a, b) =>
    bucketOrder.indexOf(a.kind) - bucketOrder.indexOf(b.kind)
    || (a.depth ?? 999) - (b.depth ?? 999)
    || a.id - b.id);
}

function displayWorldList() {
  const list = $("world-list");
  list.replaceChildren();
  const kind = $("world-filter").value;
  const shown = sortedWorlds().filter((w) => kind === "all" || w.kind === kind);
  if (!shown.length) {
    list.append(element("div", "empty", "No worlds match this filter."));
  }
  for (const world of shown) {
    const button = element("button", "world-entry");
    button.type = "button";
    button.dataset.worldId = String(world.id);
    button.classList.toggle("active", world.id === selected);
    const title = element("div", "world-entry-title");
    title.append(element("span", "", world.label));
    if (world.depth !== null) title.append(element("span", "depth", "D" + world.depth));
    const subtitle = element("div", "world-entry-sub");
    subtitle.append(element("span", "", "#" + world.id));
    subtitle.append(element("span", "", formatKind(world.kind)));
    if (world.kind === "underground") {
      const info = undergroundCoverage.get(world.id);
      const labels = {
        tunnels: "Saved tunnel map",
        placements: "Saved placements only",
        "no-layout": "No saved layout data",
        unavailable: "Layout data unavailable",
        unsupported: "Layout exceeds limit",
      };
      subtitle.append(element("span", "coverage-label " + (info?.status || "pending"),
        info ? labels[info.status] || "Not mapped" : "Checking layout…"));
    }
    button.append(title, subtitle);
    button.addEventListener("click", () => selectWorld(world.id));
    list.append(button);
  }
}

function displayGraph() {
  const root = $("world-graph");
  root.replaceChildren();
  const worlds = sortedWorlds();
  if (!worlds.length) {
    root.setAttribute("viewBox", "0 0 1080 440");
    root.append(svg("text", { x: 540, y: 200, fill: "#8a9ca9", "text-anchor": "middle" },
      "No world records found in this save"));
    return;
  }

  const cols = 4, xDistance = 263, yDistance = 132;
  const height = Math.max(420, Math.ceil(worlds.length / cols) * yDistance + 70);
  root.setAttribute("viewBox", "0 0 1080 " + height);
  const coordinates = new Map();
  worlds.forEach((world, index) => {
    coordinates.set(world.id, {
      x: 135 + (index % cols) * xDistance,
      y: 92 + Math.floor(index / cols) * yDistance,
    });
  });

  const lines = svg("g", { "aria-hidden": "true" });
  for (const portal of graph.edges) {
    const a = coordinates.get(portal.worldA), b = coordinates.get(portal.worldB);
    if (!a || !b) continue;
    const active = selected === portal.worldA || selected === portal.worldB;
    const path = portal.worldA === portal.worldB
      ? "M " + (a.x + 86) + " " + a.y + " C " + (a.x + 115) + " "
        + (a.y - 65) + " " + (a.x - 115) + " " + (a.y - 65)
        + " " + (a.x - 86) + " " + a.y
      : "M " + a.x + " " + a.y + " L " + b.x + " " + b.y;
    const line = svg("path", {
      d: path, class: "graph-link" + (active ? " active" : ""),
    });
    line.append(svg("title", {}, "Saved Portal #" + portal.id + ": world "
      + portal.worldA + " to world " + portal.worldB));
    lines.append(line);
  }
  root.append(lines);

  for (const world of worlds) {
    const { x, y } = coordinates.get(world.id);
    const group = svg("g", {
      class: "graph-node " + world.kind + (selected === world.id ? " active" : ""),
      role: "button", tabindex: "0", "aria-label": "Select " + world.label,
    });
    group.append(svg("rect", { x: x - 95, y: y - 30, width: 190, height: 64 }));
    const truncatedLabel = world.label.length > 23
      ? world.label.slice(0, 21) + "…" : world.label;
    group.append(svg("text", { x, y: y - 4, "text-anchor": "middle",
      "font-weight": "700" }, truncatedLabel));
    group.append(svg("text", { x, y: y + 17, class: "graph-id",
      "text-anchor": "middle" }, "#" + world.id + "  ·  " + formatKind(world.kind)));
    group.append(svg("title", {}, world.label + " — world " + world.id));
    group.addEventListener("click", () => selectWorld(world.id));
    group.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectWorld(world.id);
      }
    });
    root.append(group);
  }
}

function displayDetails() {
  const container = $("world-details");
  container.replaceChildren();
  const world = save.worlds.find((w) => w.id === selected);
  if (!world) {
    container.append(element("div", "empty", "Choose a world."));
    return;
  }
  container.append(element("div", "detail-title", world.label));
  const tags = element("div", "detail-tags");
  const values = [
    "WORLD ID " + world.id,
    formatKind(world.kind).toUpperCase(),
    world.depth === null ? null : "DEPTH " + world.depth,
    "SEED " + world.seed,
  ].filter(Boolean);
  for (const value of values) tags.append(element("span", "detail-tag", value));
  container.append(tags);

  const connections = save.portals.filter(
    (p) => p.worldA === world.id || p.worldB === world.id,
  );
  const section = element("div", "portal-list");
  section.append(element("div", "eyebrow", connections.length
    + " SAVED PORTAL RECORD" + (connections.length === 1 ? "" : "S")));
  if (!connections.length) {
    section.append(element("div", "empty", "No portal record is connected to this world. This does not prove it is unreachable."));
  }
  for (const p of connections) {
    const other = p.worldA === world.id ? p.worldB : p.worldA;
    const thisCell = p.worldA === world.id
      ? [p.xA, p.yA] : [p.xB, p.yB];
    const otherCell = p.worldA === world.id
      ? [p.xB, p.yB] : [p.xA, p.yA];
    const target = save.worlds.find((w) => w.id === other);
    const item = element("div", "portal-item");
    item.append(element("span", "", "Portal #" + p.id + " → "
      + (target ? target.label + " (#" + other + ")" : "World #" + other)));
    item.append(element("small", "",
      "Cells (" + thisCell.join(", ") + ") → (" + otherCell.join(", ") + ")"
      + (p.resolved ? "" : " · unresolved")));
    section.append(item);
  }
  container.append(section);
}

function downloadCurrentMap() {
  const world = save?.worlds.find((item) => item.id === selected);
  if (!world || world.kind !== "underground" || !activeGeometry
    || $("map-export-svg").disabled) return;
  try {
    const xml = standaloneMapSvg($("tunnel-map"), {
      worldLabel:world.label, heightLabel:$("height-band-label").textContent,
    });
    const href = URL.createObjectURL(new Blob([xml], {type:"image/svg+xml;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = href;
    link.download = "sm-atlas-underground-" + world.id + "-view.svg";
    link.click();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
  } catch {
    setMessage("Map export is unavailable for this view.", true);
  }
}

function focusSavedSearchResult(item) {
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
      if (all && match.worldId !== selected) {
        pendingSearchTarget = match;
        selectWorld(match.worldId);
      } else if (activeGeometry) {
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


async function loadSelectedTunnels() {
  const epoch = ++tunnelSelectionEpoch;
  $("map-export-svg").disabled = true;
  resetMapView();
  activeGeometry = null;
  clearProjection();
  resetElevationControls();
  updateObjectSearch();
  mapSelection.clear();
  $("cave-group-info").textContent = "Select a saved placement, portal or tunnel to inspect it.";
  const world = save?.worlds.find((item) => item.id === selected);
  const root = $("tunnel-map");
  root.replaceChildren();
  $("tunnel-status").classList.remove("warning");
  if (!world || world.kind !== "underground") {
    $("tunnel-status").textContent = "Select an underground world to inspect its saved tunnel lines.";
    return;
  }
  $("tunnel-status").textContent = "Reading saved underground tunnel coordinates for " + world.label + "…";
  try {
    const result = await askWorker({ type: "tunnels", worldId: world.id });
    if (epoch !== tunnelSelectionEpoch || selected !== world.id) return;
    activeGeometry = result;
    configureElevationControls(result);
    if (pendingSearchTarget?.worldId === world.id) {
      const requested = pendingSearchTarget;
      pendingSearchTarget = null;
      focusSavedSearchResult(requested);
    }
    updateObjectSearch();
  } catch (error) {
    if (epoch !== tunnelSelectionEpoch) return;
    $("tunnel-status").classList.add("warning");
    updateObjectSearch();
    $("tunnel-status").textContent = "Cannot inspect this world: "
      + (error instanceof Error ? error.message : String(error));
  }
}

function selectWorld(id, automatic = false) {
  if (pendingSearchTarget && pendingSearchTarget.worldId !== id) {
    pendingSearchTarget = null;
  }
  if (!automatic) manuallySelectedWorld = true;
  if (selected === id && activeGeometry) return;
  selected = id;
  displayWorldList();
  displayGraph();
  displayDetails();
  void loadSelectedTunnels();
}

async function inspectUndergroundCoverage() {
  const epoch = ++coverageEpoch;
  const underground = sortedWorlds().filter((w) => w.kind === "underground");
  const sampled = underground.slice(0, 32);
  const summary = $("world-coverage-summary");
  if (!underground.length) {
    summary.textContent = "No underground world definitions found in this save.";
    return;
  }
  summary.textContent = "Checking saved underground layout data…";
  try {
    const scanned = await askWorker({
      type: "coverage", worldIds: sampled.map((w) => w.id),
    });
    if (epoch !== coverageEpoch) return;
    undergroundCoverage = new Map(scanned.map((c) => [c.worldId, c]));
    const mapped = scanned.filter((c) =>
      c.status === "tunnels" || c.status === "placements").length;
    const withTunnels = scanned.filter((c) => c.status === "tunnels").length;
    summary.textContent = mapped + " of " + sampled.length
      + " checked underground worlds have saved layout data"
      + " (" + withTunnels + " with tunnel lines)"
      + (underground.length > sampled.length ? "; remaining worlds not scanned" : "")
      + ". Unmapped does not mean the cave is physically empty.";
    displayWorldList();
    if (!manuallySelectedWorld) {
      const preferred = preferredUndergroundWorld(save.worlds, scanned);
      if (preferred !== null && selected !== preferred) selectWorld(preferred, true);
    }
  } catch (error) {
    if (epoch !== coverageEpoch) return;
    summary.textContent = "Could not inspect underground layout coverage: "
      + (error instanceof Error ? error.message : String(error));
  }
}

function showSave(data, fileName) {
  ++globalIndexEpoch;
  globalSearchIndex = [];
  globalIndexState = "idle";
  pendingSearchTarget = null;
  manuallySelectedWorld = false;
  undergroundCoverage = new Map();
  save = data;
  graph = buildWorldGraph(data.worlds, data.portals);
  selected = preferredUndergroundWorld(data.worlds, []);
  $("save-name").textContent = fileName;
  $("stat-worlds").textContent = data.worlds.length;
  $("stat-underground").textContent =
    data.worlds.filter((w) => w.kind === "underground").length;
  $("stat-portals").textContent = data.portals.length;
  $("stat-links").textContent = graph.edges.length;
  $("world-filter").value = "all";
  $("map-search-input").value = "";
  $("map-search-scope").value = "current";
  $("map-search-category").value = "all";
  $("explorer").classList.remove("is-hidden");
  displayWorldList();
  displayGraph();
  displayDetails();
  void loadSelectedTunnels();
  void inspectUndergroundCoverage();
  void indexAllUndergroundWorlds();
  const warnings = [...data.warnings];
  if (graph.missingWorldReferences) {
    warnings.push(graph.missingWorldReferences
      + " portal links refer to unavailable world definitions.");
  }
  $("warnings").textContent = warnings.join(" · ");
}

async function loadSave(file) {
  if (!file || busy) return;
  busy = true;
  // Close old saved data when the user selects another save.
  resetMapView();
  ++coverageEpoch;
  ++globalIndexEpoch;
  globalSearchIndex = [];
  globalIndexState = "idle";
  pendingSearchTarget = null;
  $("map-export-svg").disabled = true;
  resetElevationControls();
  disposeWorker();
  ++tunnelSelectionEpoch;
  save = null;
  graph = null;
  selected = null;
  $("explorer").classList.add("is-hidden");
  setMessage("Reading " + file.name + " privately in a background worker…");
  try {
    const data = await inspectLocalSave(await file.arrayBuffer());
    showSave(data, file.name);
    setMessage("Loaded " + file.name + " · " + data.worlds.length
      + " world definitions · file processed locally, not uploaded.");
  } catch (error) {
    disposeWorker("Failed save was discarded");
    setMessage(error instanceof Error ? error.message : String(error), true);
  } finally {
    busy = false;
    $("save-input").value = "";
  }
}

$("map-search-input").addEventListener("input", updateObjectSearch);
$("map-search-scope").addEventListener("change", updateObjectSearch);
bindElevationControls();
$("map-search-category").addEventListener("change", updateObjectSearch);
$("map-export-svg").addEventListener("click", downloadCurrentMap);

bindMapViewport();
resetMapView();
resetElevationControls();

$("save-input").addEventListener("change", (event) =>
  loadSave(event.target.files?.[0]));
$("world-filter").addEventListener("change", displayWorldList);
for (const checkboxId of ["show-caves", "show-pockets", "show-tunnels", "show-groups", "show-portals"]) {
  $(checkboxId).addEventListener("change", () => {
    if (activeGeometry) drawTunnelMap(activeGeometry);
  });
}
const dropZone = $("drop-zone");
for (const type of ["dragenter", "dragover"]) {
  dropZone.addEventListener(type, (event) => {
    event.preventDefault();
    dropZone.classList.add("is-over");
  });
}
for (const type of ["dragleave", "drop"]) {
  dropZone.addEventListener(type, (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-over");
  });
}
dropZone.addEventListener("drop", (event) => {
  const file = event.dataTransfer?.files?.[0];
  if (file) void loadSave(file);
});
