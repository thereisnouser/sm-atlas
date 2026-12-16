import test from "node:test";
import assert from "node:assert/strict";
import { createMapRenderer } from "../map-renderer.mjs";
import { createMapSelection } from "../map-selection.mjs";

class FakeNode {
  constructor(tag, attrs = {}, text = "") {
    this.tag = tag;
    this.attrs = Object.fromEntries(Object.entries(attrs).map(([k, v]) => [k, String(v)]));
    this.children = [];
    this.handlers = {};
    this.dataset = {};
    this.classes = new Set();
    this.checked = true;
    this.disabled = false;
    this.textContent = String(text);
    this.classList = {
      toggle: (key, state) => state ? this.classes.add(key) : this.classes.delete(key),
    };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; this.textContent = ""; }
  setAttribute(key, value) { this.attrs[key] = String(value); }
  addEventListener(type, callback) { this.handlers[type] = callback; }
}

function find(node, predicate) {
  return [node, ...node.children.flatMap(child => find(child, predicate))].filter(predicate);
}
const hasClass = (node, name) => (node.attrs.class || "").split(" ").includes(name);

function setup() {
  const ids = ["tunnel-map", "tunnel-status", "map-export-svg", "cave-group-info",
    "show-caves", "show-pockets", "show-tunnels", "show-groups", "show-portals"];
  const dom = new Map(ids.map(id => [id, new FakeNode("div")]));
  const $ = id => dom.get(id);
  const mapSelection = createMapSelection();
  const context = { save: { worlds: [{ id: 8, label: "Surface" }], portals: [
    { id: 21, worldA: 7, xA: 0, yA: 0, worldB: 8, xB: 1, yB: 0, resolved: true },
  ] }, selected: 7 };
  let band = null, applied = 0;
  const navigation = [], contacts = [];
  const renderer = createMapRenderer({
    $, svg: (tag, attrs, text) => new FakeNode(tag, attrs, text),
    element: (tag, cls, text) => new FakeNode(tag, { class: cls || "" }, text),
    mapSelection, activeElevationBand: () => band, applyMapView: () => applied++,
    getWorldContext: () => context, selectWorld: id => navigation.push(id),
    onContact: target => contacts.push(target),
  });
  return { $, renderer, mapSelection, context, navigation, contacts,
    setBand: value => { band = value; }, applied: () => applied,
    layer: name => find($("tunnel-map"), node => hasClass(node, name)) };
}

const layout = {
  status: "available", rowId: 3,
  tunnels: [{ id: 2, type: "passage", points: [[-8, 8, 8], [32, 8, 8]], length: 40 }],
  footprints: [{ kind: "cave", x: 0, y: 0, z: 0, width: 16, depth: 16,
    height: 16, tileIndex: 1, rotation: 0, cellX: 0, cellY: 0 }],
  caveGroups: [{ id: 1, fragments: [0], fragmentCount: 1, tileIndex: 1,
    width: 16, depth: 16, height: 16, rotation: 0, expectedFragments: null }],
  pocketGroups: [],
};

test("renderer preserves saved layers, stable projection and viewport callback", () => {
  const s = setup();
  s.renderer.drawTunnelMap(layout);
  assert.equal(s.layer("tunnel-line").length, 1);
  assert.equal(s.layer("saved-footprint").length, 1);
  assert.equal(s.layer("portal-cell").length, 1);
  assert.equal(s.$("map-export-svg").disabled, false);
  const projection = s.renderer.projection(0, 0);
  assert.ok(Number.isFinite(projection.x) && Number.isFinite(projection.y));
  s.$("show-caves").checked = false;
  s.setBand({ low: 48, high: 64 });
  s.renderer.drawTunnelMap(layout);
  assert.equal(s.layer("tunnel-line").length, 0);
  assert.equal(s.layer("saved-footprint").length, 0);
  assert.equal(s.layer("portal-cell").length, 1);
  assert.deepEqual(s.renderer.projection(0, 0), projection);
  assert.equal(s.applied(), 2);
});

test("portal-only worlds retain navigation and unknown-doorway warnings", () => {
  const s = setup();
  s.renderer.drawTunnelMap({ status: "no-script-data" });
  assert.equal(s.layer("portal-cell").length, 1);
  assert.equal(s.$("map-export-svg").disabled, false);
  const cell = s.layer("portal-cell")[0];
  let prevented = false;
  cell.handlers.keydown({ key: "Enter", preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  assert.equal(s.mapSelection.current.selectedPortalKey, "0:0");
  const info = s.$("cave-group-info");
  assert.ok(find(info, n => n.textContent.includes("walkability remain unknown")).length);
  const [button] = find(info, n => hasClass(n, "portal-go"));
  button.handlers.click();
  assert.deepEqual(s.navigation, [8]);
});

test("selecting a tunnel exposes contacts without claiming traversability", () => {
  const s = setup();
  s.renderer.drawTunnelMap(layout);
  s.layer("tunnel-line")[0].handlers.click();
  assert.equal(s.mapSelection.current.selectedTunnelId, 2);
  assert.match(s.$("cave-group-info").textContent, /NOT a verified open or walkable route/);
  assert.equal(s.layer("line-contact-xyz").length, 1);
  const [button] = find(s.$("cave-group-info"), n => hasClass(n, "tunnel-contact-target"));
  button.handlers.click();
  assert.deepEqual(s.contacts, [{ kind: "group", id: 1, index: null, label: "Cave group G1" }]);
});

test("unavailable world clears stale projection and disables export", () => {
  const s = setup();
  s.renderer.drawTunnelMap(layout);
  assert.equal(typeof s.renderer.projection, "function");
  s.renderer.clearProjection();
  assert.equal(s.renderer.projection, null);
  s.context.selected = 999;
  s.renderer.drawTunnelMap({ status: "no-script-data" });
  assert.equal(s.renderer.projection, null);
  assert.equal(s.$("map-export-svg").disabled, true);
  assert.equal(s.layer("tunnel-line").length, 0);
  assert.equal(s.layer("portal-cell").length, 0);
  assert.match(s.$("tunnel-status").textContent, /no ScriptData table/);
});
