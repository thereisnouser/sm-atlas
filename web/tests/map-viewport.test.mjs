import test from "node:test";
import assert from "node:assert/strict";
import { createMapViewport } from "../map-viewport.mjs";

class FakeElement {
  handlers = new Map();
  attributes = new Map();
  classes = new Set();
  captures = new Set();
  disabled = false;
  textContent = "";
  classList = {
    add: (name) => this.classes.add(name),
    remove: (name) => this.classes.delete(name),
    contains: (name) => this.classes.has(name),
  };
  rect = { left: 0, top: 0, width: 1000, height: 620 };
  addEventListener(type, fn) { this.handlers.set(type, fn); }
  setAttribute(key, value) { this.attributes.set(key, value); }
  getBoundingClientRect() { return this.rect; }
  setPointerCapture(id) { this.captures.add(id); }
  hasPointerCapture(id) { return this.captures.has(id); }
  releasePointerCapture(id) { this.captures.delete(id); }
  fire(type, details = {}) {
    const event = { target: this, button: 0, pointerId: 1,
      clientX: 0, clientY: 0, prevented: false,
      preventDefault() { this.prevented = true; }, ...details };
    this.handlers.get(type)(event);
    return event;
  }
}

function setup() {
  const ids = ["tunnel-map", "map-zoom-level", "map-zoom-in",
    "map-zoom-out", "map-zoom-reset"];
  const elements = new Map(ids.map(id => [id, new FakeElement()]));
  const $ = id => elements.get(id);
  const controller = createMapViewport($);
  controller.bind();
  controller.resetMapView();
  const map = $("tunnel-map");
  return { $, controller, map, view: () =>
    map.attributes.get("viewBox").split(" ").map(Number) };
}

test("reset and focus update the SVG viewport and zoom controls", () => {
  const { $, controller, view } = setup();
  assert.deepEqual(view(), [0, 0, 1000, 620]);
  assert.equal($("map-zoom-out").disabled, true);
  controller.focusMap(500, 310);
  assert.deepEqual(view(), [375, 232.5, 250, 155]);
  assert.equal($("map-zoom-level").textContent, "400%");
  assert.equal($("map-zoom-out").disabled, false);
  controller.applyMapView();
  assert.deepEqual(view(), [375, 232.5, 250, 155]);
  $("map-zoom-reset").fire("click");
  assert.deepEqual(view(), [0, 0, 1000, 620]);
});

test("zoom buttons obey bounds and wheel zoom keeps the cursor anchor", () => {
  const { $, map, view } = setup();
  map.rect = { left: 100, top: 20, width: 1000, height: 620 };
  const event = map.fire("wheel", { deltaY: -1, clientX: 350, clientY: 485 });
  assert.equal(event.prevented, true);
  assert.deepEqual(view(), [50, 93, 800, 496]);
  for (let i = 0; i < 20; i++) $("map-zoom-in").fire("click");
  assert.equal($("map-zoom-level").textContent, "1600%");
  assert.equal($("map-zoom-in").disabled, true);
  for (let i = 0; i < 20; i++) $("map-zoom-out").fire("click");
  assert.deepEqual(view(), [0, 0, 1000, 620]);
});

test("pointer drag uses the captured starting view and matching pointer only", () => {
  const { controller, map, view } = setup();
  controller.focusMap(500, 310);
  map.fire("pointerdown", { clientX: 400, clientY: 300 });
  assert.equal(map.hasPointerCapture(1), true);
  assert.equal(map.classList.contains("is-dragging"), true);
  map.fire("pointermove", { pointerId: 9, clientX: 500, clientY: 400 });
  assert.deepEqual(view(), [375, 232.5, 250, 155]);
  map.fire("pointermove", { clientX: 500, clientY: 400 });
  assert.deepEqual(view(), [350, 207.5, 250, 155]);
  map.fire("pointercancel");
  assert.equal(map.hasPointerCapture(1), false);
  assert.equal(map.classList.contains("is-dragging"), false);
  map.fire("pointermove", { clientX: 600, clientY: 500 });
  assert.deepEqual(view(), [350, 207.5, 250, 155]);
});

test("object selection targets and non-primary buttons do not start panning", () => {
  const { map } = setup();
  const object = new FakeElement();
  map.fire("pointerdown", { target: object });
  map.fire("pointerdown", { button: 2 });
  assert.equal(map.hasPointerCapture(1), false);
  object.classList.add("map-pan-surface");
  map.fire("pointerdown", { target: object });
  assert.equal(map.hasPointerCapture(1), true);
  map.fire("pointerup");
  assert.equal(map.hasPointerCapture(1), false);
});

test("reset discards the drag state when a new world or save is selected", () => {
  const { controller, map, view } = setup();
  controller.focusMap(500, 310);
  map.fire("pointerdown");
  controller.resetMapView();
  map.fire("pointermove", { clientX: 500, clientY: 300 });
  assert.deepEqual(view(), [0, 0, 1000, 620]);
  assert.equal(map.classList.contains("is-dragging"), false);
});
