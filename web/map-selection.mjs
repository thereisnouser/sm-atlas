/** Selected saved objects only; no geometry, DOM or navigation assumptions. */
export function createMapSelection() {
  let current = Object.freeze({
    selectedCaveGroupId: null,
    selectedPocketIndex: null,
    selectedPocketGroupId: null,
    selectedPortalKey: null,
    selectedTunnelId: null,
  });

  return {
    get current() { return current; },
    selectSearchResult(item) {
      current = Object.freeze({
        selectedTunnelId: item.kind === "tunnel" ? item.id : null,
        selectedCaveGroupId: item.kind === "group" ? item.id : null,
        selectedPocketIndex: item.kind === "pocket" ? item.index
          : item.kind === "pocket-group" ? item.index : null,
        selectedPocketGroupId: item.kind === "pocket-group" ? item.id : null,
        selectedPortalKey: null,
      });
    },
    selectPortal(key) {
      current = Object.freeze({
        selectedPortalKey: key,
        selectedCaveGroupId: null,
        selectedPocketIndex: null,
        selectedPocketGroupId: null,
        selectedTunnelId: null,
      });
    },
    selectPlacement(item, index, group, pocketGroup) {
      current = Object.freeze({
        selectedCaveGroupId: group?.id || null,
        selectedPocketIndex: item.kind === "pocket" ? index : null,
        selectedPocketGroupId: item.kind === "pocket" ? (pocketGroup?.id ?? null) : null,
        selectedPortalKey: null,
        selectedTunnelId: null,
      });
    },
    selectCaveGroup(group) {
      current = Object.freeze({
        selectedCaveGroupId: group.id,
        selectedPocketIndex: null,
        selectedPocketGroupId: null,
        selectedPortalKey: null,
        selectedTunnelId: null,
      });
    },
    selectPocketGroup(group) {
      current = Object.freeze({
        selectedCaveGroupId: null,
        selectedPocketIndex: group.fragments[0],
        selectedPocketGroupId: group.id,
        selectedPortalKey: null,
        selectedTunnelId: null,
      });
    },
    selectTunnel(tunnel) {
      current = Object.freeze({
        selectedTunnelId: tunnel.id,
        selectedCaveGroupId: null,
        selectedPocketIndex: null,
        selectedPocketGroupId: null,
        selectedPortalKey: null,
      });
    },
    clear() {
      current = Object.freeze({
        selectedCaveGroupId: null,
        selectedPocketIndex: null,
        selectedPocketGroupId: null,
        selectedPortalKey: null,
        selectedTunnelId: null,
      });
    },
  };
}
