import test from "node:test";
import assert from "node:assert/strict";
import { createWorldNavigation } from "../world-navigation.mjs";

class FakeNode {
  constructor(tag, attrs = {}, text = "") {
    this.tag = tag;
    this.attrs = Object.fromEntries(Object.entries(attrs).map(([k, v]) => [k, String(v)]));
    this.textContent = String(text);
    this.children = [];
    this.dataset = {};
    this.handlers = {};
    this.value = "";
    this.classList = { toggle: (name, enabled) => {
      const classes = new Set((this.attrs.class || "").split(" ").filter(Boolean));
      if (enabled) classes.add(name); else classes.delete(name);
      this.attrs.class = [...classes].join(" ");
    } };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  addEventListener(type, handler) { this.handlers[type] = handler; }
}

const hasClass = (node, name) => (node.attrs.class || "").split(" ").includes(name);
const flatten = node => [node, ...node.children.flatMap(flatten)];
const text = node => flatten(node).map(n => n.textContent).join(" ");
const worlds = [
  { id: 9, kind: "underground", depth: 2, label: "D2", seed: 9 },
  { id: 2, kind: "warehouse", depth: null, label: "Warehouse", seed: 2 },
  { id: 7, kind: "underground", depth: 1, label: "D1", seed: 7 },
  { id: 1, kind: "overworld", depth: null, label: "Surface", seed: 1 },
  { id: 8, kind: "underground", depth: 1, label: "D1 alternate", seed: 8 },
];
const portals = [
  { id: 11, worldA: 7, worldB: 1, xA: 3, yA: 4, xB: -2, yB: 2, resolved: true },
  { id: 12, worldA: 7, worldB: 7, xA: 0, yA: 1, xB: 0, yB: 2, resolved: true },
  { id: 13, worldA: 9, worldB: 65535, xA: 1, yA: 2, xB: 0, yB: 0, resolved: false },
];

function setup() {
  const dom = new Map(["world-list", "world-filter", "world-graph", "world-details"]
    .map(id => [id, new FakeNode("div")]));
  const $ = id => dom.get(id);
  $("world-filter").value = "all";
  const context = { save: { worlds, portals }, selected: 7, graph: { edges: portals },
    undergroundCoverage: new Map([[7, { status: "tunnels" }], [9, { status: "no-layout" }]]) };
  const selected = [];
  const ui = createWorldNavigation({
    $, svg: (tag, attrs, content) => new FakeNode(tag, attrs, content),
    element: (tag, cls, content) => new FakeNode(tag, { class: cls || "" }, content),
    getWorldContext: () => context, selectWorld: id => selected.push(id),
  });
  return { $, context, ui, selected };
}

test("world ordering preserves kind, depth and ID without mutating saved records", () => {
  const s = setup();
  assert.deepEqual(s.ui.sortedWorlds().map(w => w.id), [1, 7, 8, 9, 2]);
  assert.deepEqual(s.context.save.worlds.map(w => w.id), [9, 2, 7, 1, 8]);
});

test("world list retains filter, coverage labels, selection and callbacks", () => {
  const s = setup();
  s.$("world-filter").value = "underground";
  s.ui.displayWorldList();
  const entries = s.$("world-list").children;
  assert.deepEqual(entries.map(n => n.dataset.worldId), ["7", "8", "9"]);
  assert.equal(hasClass(entries[0], "active"), true);
  assert.match(text(entries[0]), /Saved tunnel map/);
  assert.match(text(entries[1]), /Checking layout/);
  assert.match(text(entries[2]), /No saved layout data/);
  entries[2].handlers.click();
  assert.deepEqual(s.selected, [9]);
  s.context.selected = 9;
  s.ui.displayWorldList();
  assert.equal(hasClass(s.$("world-list").children[2], "active"), true);
  s.$("world-filter").value = "dungeon";
  s.ui.displayWorldList();
  assert.match(text(s.$("world-list")), /No worlds match this filter/);
});

test("world graph preserves self-links, active edges and keyboard navigation", () => {
  const s = setup();
  s.ui.displayGraph();
  const nodes = flatten(s.$("world-graph"));
  const links = nodes.filter(n => hasClass(n, "graph-link"));
  assert.equal(links.length, 2);
  assert.ok(links.every(n => hasClass(n, "active")));
  assert.match(links[0].attrs.d, / L /);
  assert.match(links[1].attrs.d, / C /);
  const d1 = nodes.find(n => n.attrs["aria-label"] === "Select D1");
  assert.equal(hasClass(d1, "active"), true);
  let prevented = false;
  d1.handlers.keydown({ key: "Enter", preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  d1.handlers.keydown({ key: "Escape", preventDefault() { throw Error("unexpected"); } });
  d1.handlers.click();
  assert.deepEqual(s.selected, [7, 7]);
});

test("world details preserve recorded portal cells and unresolved destinations", () => {
  const s = setup();
  s.ui.displayDetails();
  let content = text(s.$("world-details"));
  assert.match(content, /WORLD ID 7/);
  assert.match(content, /2 SAVED PORTAL RECORDS/);
  assert.match(content, /Cells \(3, 4\) → \(-2, 2\)/);
  s.context.selected = 9;
  s.ui.displayDetails();
  content = text(s.$("world-details"));
  assert.match(content, /World #65535/);
  assert.match(content, /unresolved/);
  s.context.selected = 2;
  s.ui.displayDetails();
  assert.match(text(s.$("world-details")), /does not prove it is unreachable/);
});

test("empty save and absent selection use explicit empty-state messages", () => {
  const s = setup();
  s.context.save = { worlds: [], portals: [] };
  s.context.graph = { edges: [] };
  s.context.selected = null;
  s.ui.displayWorldList();
  s.ui.displayGraph();
  s.ui.displayDetails();
  assert.match(text(s.$("world-list")), /No worlds match this filter/);
  assert.match(text(s.$("world-graph")), /No world records found/);
  assert.equal(s.$("world-graph").attrs.viewBox, "0 0 1080 440");
  assert.match(text(s.$("world-details")), /Choose a world/);
});
