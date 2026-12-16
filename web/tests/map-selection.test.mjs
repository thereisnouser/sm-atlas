import test from "node:test";
import assert from "node:assert/strict";
import { createMapSelection } from "../map-selection.mjs";

const empty = { selectedCaveGroupId: null, selectedPocketIndex: null,
  selectedPocketGroupId: null, selectedPortalKey: null, selectedTunnelId: null };

test("map selection starts empty and clearing discards selected identities", () => {
  const selection = createMapSelection();
  assert.deepEqual(selection.current, empty);
  selection.selectTunnel({ id: 12 });
  assert.deepEqual(selection.current, { ...empty, selectedTunnelId: 12 });
  selection.clear();
  assert.deepEqual(selection.current, empty);
});

test("click selection replaces all prior identities", () => {
  const selection = createMapSelection();
  selection.selectPortal("4,5");
  assert.deepEqual(selection.current, { ...empty, selectedPortalKey: "4,5" });
  selection.selectCaveGroup({ id: 8 });
  assert.deepEqual(selection.current, { ...empty, selectedCaveGroupId: 8 });
  selection.selectPocketGroup({ id: 9, fragments: [0, 2] });
  assert.deepEqual(selection.current, { ...empty, selectedPocketIndex: 0, selectedPocketGroupId: 9 });
  selection.selectTunnel({ id: 10 });
  assert.deepEqual(selection.current, { ...empty, selectedTunnelId: 10 });
});

test("placement selection preserves orphan and fragment semantics", () => {
  const selection = createMapSelection();
  selection.selectPlacement({ kind: "cave" }, 2, { id: 3 }, null);
  assert.deepEqual(selection.current, { ...empty, selectedCaveGroupId: 3 });
  selection.selectPlacement({ kind: "cave" }, 2, null, null);
  assert.deepEqual(selection.current, empty);
  selection.selectPlacement({ kind: "pocket" }, 0, null, { id: 5 });
  assert.deepEqual(selection.current, { ...empty, selectedPocketIndex: 0, selectedPocketGroupId: 5 });
  selection.selectPlacement({ kind: "pocket" }, 1, null, null);
  assert.deepEqual(selection.current, { ...empty, selectedPocketIndex: 1 });
});

test("search selection retains the same identities as direct object selection", () => {
  const selection = createMapSelection();
  for (const [item, expected] of [
    [{ kind: "tunnel", id: 4 }, { selectedTunnelId: 4 }],
    [{ kind: "group", id: 5 }, { selectedCaveGroupId: 5 }],
    [{ kind: "pocket", index: 0 }, { selectedPocketIndex: 0 }],
    [{ kind: "pocket-group", id: 6, index: 0 }, { selectedPocketIndex: 0, selectedPocketGroupId: 6 }],
  ]) {
    selection.selectPortal("old");
    selection.selectSearchResult(item);
    assert.deepEqual(selection.current, { ...empty, ...expected });
  }
});

test("selection snapshots are immutable and separate controller instances are independent", () => {
  const selection = createMapSelection();
  const before = selection.current;
  selection.selectPortal("a");
  assert.deepEqual(before, empty);
  assert.equal(Object.isFrozen(selection.current), true);
  assert.deepEqual(createMapSelection().current, empty);
});
