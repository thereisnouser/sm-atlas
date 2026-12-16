import test from "node:test";
import assert from "node:assert/strict";
import { createSearchController } from "../search-controller.mjs";
import { indexSavedObjects } from "../map-search.mjs";

class FakeElement {
  constructor(tag = "div", cls = "", text = "") {
    this.tag = tag;
    this.className = cls;
    this.textContent = text;
    this.children = [];
    this.handlers = {};
    this.value = "";
    this.checked = false;
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(type, handler) { this.handlers[type] = handler; }
}

const geometry = {
  status: "available",
  caveGroups: [{ id: 1, x: 0, y: 0, width: 16, depth: 16, fragmentCount: 1 }],
  tunnels: [{ id: 2, type: "passage", points: [[0, 0, 0], [16, 0, 0]], length: 16 }],
};
const indexed = indexSavedObjects(geometry);

function setup(worlds = [{ id: 7, kind: "underground", label: "D1" },
  { id: 8, kind: "underground", label: "D2" }]) {
  const ids = ["map-search-results", "map-search-input", "map-search-category",
    "map-search-status", "map-search-scope", "show-caves", "show-pockets"];
  const dom = new Map(ids.map(id => [id, new FakeElement()]));
  const $ = id => dom.get(id);
  const context = { save: { worlds }, selected: 7 };
  let active = geometry;
  const calls = [], requests = [];
  const renderer = { projection: (x, y) => ({ x: x + 10, y: y + 20 }) };
  const controller = createSearchController({
    $, element: (tag, cls, text) => new FakeElement(tag, cls, text),
    getWorldContext: () => context, getActiveGeometry: () => active,
    askWorker: request => new Promise((resolve, reject) => requests.push({ request, resolve, reject })),
    selectWorld: id => { calls.push(["world", id]); context.selected = id;
      controller.onWorldSelected(id); active = null; },
    mapRenderer: renderer,
    mapSelection: { selectSearchResult: item => calls.push(["select", item.kind, item.id]) },
    revealAllHeights: () => calls.push(["reveal"]),
    drawTunnelMap: result => calls.push(["draw", result]),
    focusMap: (x, y, zoom) => calls.push(["focus", x, y, zoom]),
  });
  controller.bind();
  controller.resetFilters();
  return { $, context, controller, calls, requests, renderer,
    setActive: value => { active = value; },
    search(query, scope = "current", category = "all") {
      $("map-search-input").value = query;
      $("map-search-scope").value = scope;
      $("map-search-category").value = category;
      $("map-search-input").handlers.input();
    },
    results: () => $("map-search-results").children,
    status: () => $("map-search-status").textContent,
  };
}

test("current-world results preserve selection, reveal and projected focus order", () => {
  const s = setup();
  s.search("tunnel");
  assert.equal(s.results().length, 1);
  assert.match(s.status(), /1 matching saved object$/);
  s.results()[0].handlers.click();
  assert.deepEqual(s.calls, [["reveal"], ["select", "tunnel", 2],
    ["draw", geometry], ["focus", 18, 20, 4]]);
});

test("global index requests at most 32 underground worlds per batch", async () => {
  const s = setup([...Array.from({ length: 65 }, (_, i) =>
    ({ id: i + 1, kind: "underground", label: "D" + i })),
    { id: 100, kind: "overworld", label: "Surface" }]);
  s.search("tunnel", "all");
  const indexing = s.controller.indexAllUndergroundWorlds();
  assert.match(s.status(), /Indexing saved structures/);
  for (const [i, count] of [[0, 32], [1, 32], [2, 1]]) {
    assert.equal(s.requests[i].request.type, "search-index");
    assert.equal(s.requests[i].request.worldIds.length, count);
    assert.equal(s.requests[i].request.worldIds[0], i * 32 + 1);
    s.requests[i].resolve([]);
    await Promise.resolve();
  }
  await indexing;
  assert.match(s.status(), /0 matching saved objects/);
});

test("cross-world selection waits for geometry and is consumed once", async () => {
  const s = setup();
  s.search("tunnel", "all");
  const task = s.controller.indexAllUndergroundWorlds();
  s.requests[0].resolve([{ ...indexed.find(x => x.kind === "tunnel"), worldId: 8 }]);
  await task;
  assert.match(s.results()[0].children[1].textContent, /^D2/);
  s.results()[0].handlers.click();
  assert.deepEqual(s.calls, [["world", 8]]);
  s.setActive(geometry);
  s.controller.onWorldLoaded(8);
  assert.deepEqual(s.calls.slice(1), [["reveal"], ["select", "tunnel", 2],
    ["draw", geometry], ["focus", 18, 20, 4]]);
  s.controller.onWorldLoaded(8);
  assert.equal(s.calls.length, 5);
});

test("manual world change discards pending cross-world focus", async () => {
  const s = setup();
  s.search("tunnel", "all");
  const task = s.controller.indexAllUndergroundWorlds();
  s.requests[0].resolve([{ ...indexed.find(x => x.kind === "tunnel"), worldId: 8 }]);
  await task;
  s.results()[0].handlers.click();
  s.controller.onWorldSelected(7);
  s.setActive(geometry);
  s.controller.onWorldLoaded(8);
  assert.deepEqual(s.calls, [["world", 8]]);
});

test("reset invalidates old index responses without replacing new results", async () => {
  const s = setup();
  s.search("tunnel", "all");
  const old = s.controller.indexAllUndergroundWorlds();
  s.controller.reset();
  const current = s.controller.indexAllUndergroundWorlds();
  s.requests[1].resolve([{ ...indexed.find(x => x.kind === "tunnel"), worldId: 7 }]);
  await current;
  s.requests[0].resolve([]);
  await old;
  assert.equal(s.results().length, 1);
});

test("global index failure preserves current-world search", async () => {
  const s = setup();
  s.search("tunnel", "all");
  const task = s.controller.indexAllUndergroundWorlds();
  s.requests[0].reject(new Error("read failed"));
  await task;
  assert.match(s.status(), /Current-world search remains available/);
  s.search("tunnel");
  assert.equal(s.results().length, 1);
});

test("contact navigation reveals the layer; stale geometry is not selected", () => {
  const s = setup();
  s.controller.inspectContactTarget({ kind: "group", id: 1, index: null });
  assert.equal(s.$("show-caves").checked, true);
  assert.deepEqual(s.calls.slice(0, 2), [["reveal"], ["select", "group", 1]]);
  s.search("tunnel");
  const previous = s.results()[0];
  s.setActive({ status: "available", tunnels: [] });
  previous.handlers.click();
  assert.equal(s.calls.length, 4);
});
