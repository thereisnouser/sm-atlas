import test from "node:test";
import assert from "node:assert/strict";
import { createElevationControls } from "../elevation-controls.mjs";

function setup() {
  const elements = new Map(["height-mode", "height-band", "height-band-label"]
    .map(id => [id, { value: "", disabled: false, handlers: {},
      addEventListener(type, handler) { this.handlers[type] = handler; } }]));
  const $ = id => elements.get(id);
  let changes = 0;
  const controls = createElevationControls($, () => changes++);
  controls.bind();
  controls.resetElevationControls();
  return { $, controls, changes: () => changes };
}

test("reset disables controls without redrawing", () => {
  const { $, controls, changes } = setup();
  assert.equal($("height-mode").value, "all");
  assert.equal($("height-mode").disabled, true);
  assert.equal($("height-band").disabled, true);
  assert.equal($("height-band").value, "0");
  assert.equal($("height-band-label").textContent, "All saved heights");
  assert.equal(controls.activeElevationBand(), null);
  assert.equal(changes(), 0);
});

test("configure uses saved Z bounds and redraws once", () => {
  const { $, controls, changes } = setup();
  controls.configureElevationControls({ tunnels: [{ points: [[0, 0, -17], [0, 0, 32]] }],
    footprints: [{ z: 48, height: 16 }] });
  assert.equal($("height-mode").disabled, false);
  assert.equal($("height-band").min, "-2");
  assert.equal($("height-band").max, "3");
  assert.equal($("height-band").value, "-2");
  assert.equal($("height-band").disabled, true);
  assert.equal(changes(), 1);
});

test("height mode and slider redraw; search reveal restores all heights", () => {
  const { $, controls, changes } = setup();
  controls.configureElevationControls({ footprints: [{ z: 0, height: 64 }] });
  $("height-mode").value = "band";
  $("height-mode").handlers.change();
  assert.deepEqual(controls.activeElevationBand(), { low: 0, high: 16 });
  assert.equal($("height-band").disabled, false);
  $("height-band").value = "2";
  $("height-band").handlers.input();
  assert.deepEqual(controls.activeElevationBand(), { low: 32, high: 48 });
  assert.equal($("height-band-label").textContent, "Saved Z 32 to 48 (16-unit slice)");
  controls.revealAllHeights();
  assert.equal(controls.activeElevationBand(), null);
  assert.equal($("height-band").disabled, true);
  assert.equal(changes(), 4);
  controls.revealAllHeights();
  assert.equal(changes(), 4);
});

test("empty layout disables slicing and world reset clears previous bounds", () => {
  const { $, controls } = setup();
  controls.configureElevationControls({ footprints: [{ z: 16, height: 32 }] });
  $("height-mode").value = "band";
  controls.resetElevationControls();
  controls.configureElevationControls({});
  assert.equal($("height-mode").disabled, true);
  assert.equal($("height-band").disabled, true);
  assert.equal(controls.activeElevationBand(), null);
});
