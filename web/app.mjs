import { buildWorldGraph } from "./save-reader.mjs";
import { preferredUndergroundWorld } from "./tunnel-reader.mjs";
import { createMapViewport } from "./map-viewport.mjs";
import { createSearchController } from "./search-controller.mjs";
import { createWorldNavigation } from "./world-navigation.mjs";
import { createElevationControls } from "./elevation-controls.mjs";
import { createMapSelection } from "./map-selection.mjs";
import { createMapRenderer } from "./map-renderer.mjs";
import { standaloneMapSvg } from "./map-export.mjs";
import { createSaveWorkerClient } from "./save-worker-client.mjs";

const $ = (id) => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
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
const { disposeWorker, askWorker, inspectLocalSave } = createSaveWorkerClient();
const { applyMapView, resetMapView, focusMap, bind: bindMapViewport } = createMapViewport($);
const { resetElevationControls, configureElevationControls, activeElevationBand,
  revealAllHeights, bind: bindElevationControls } = createElevationControls($, () => {
  if (activeGeometry) drawTunnelMap(activeGeometry);
});
const mapRenderer = createMapRenderer({
  $, svg, element, mapSelection, activeElevationBand, applyMapView,
  getWorldContext: () => ({ save, selected }),
  selectWorld, onContact: target => searchController.inspectContactTarget(target),
});
const { drawTunnelMap, clearProjection } = mapRenderer;
const searchController = createSearchController({
  $, element, getWorldContext: () => ({ save, selected }),
  getActiveGeometry: () => activeGeometry, askWorker, selectWorld,
  mapRenderer, mapSelection, revealAllHeights, drawTunnelMap, focusMap,
});
const { updateObjectSearch, indexAllUndergroundWorlds } = searchController;
const { sortedWorlds, displayWorldList, displayGraph, displayDetails } = createWorldNavigation({
  $, svg, element, getWorldContext: () => ({ save, graph, selected, undergroundCoverage }),
  selectWorld,
});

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
    searchController.onWorldLoaded(world.id);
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
  searchController.onWorldSelected(id);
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
  searchController.reset();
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
  searchController.resetFilters();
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
  const input = $("save-input");
  input.disabled = true;
  $("drop-zone").setAttribute("aria-busy", "true");
  // Close old saved data when the user selects another save.
  resetMapView();
  ++coverageEpoch;
  searchController.reset();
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
    input.value = "";
    input.disabled = false;
    $("drop-zone").removeAttribute("aria-busy");
  }
}

searchController.bind();
bindElevationControls();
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
