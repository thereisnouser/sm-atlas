/** SVG rendering and inspection panels for saved underground evidence. */
import { portalCellsForWorld, groupPortalCells, portalCellOverlapsPlacement } from "./portal-cells.mjs";
import { FULL_MAP_VIEW } from "./map-camera.mjs";
import { placementOverlapsBand, visibleTunnelPaths } from "./elevation-slice.mjs";
import { analyzeTunnelPlacementContacts } from "./tunnel-contacts.mjs";

export function createMapRenderer({
  $, svg, element, mapSelection, activeElevationBand, applyMapView,
  getWorldContext, selectWorld, onContact,
}) {
  let mapProjection = null;

  /** Interactive map navigation among saved allocation bounds, never entrances. */
  function renderTunnelContactList(container, contacts) {
    const explorer = element("div", "tunnel-contact-explorer");
    explorer.append(element("div", "tunnel-contact-note",
      "Recorded tile-allocation bounds only. Selecting a contact inspects its "
      + "saved placement; no doorway or walkable route is established."));

    for (const [category, heading, targets] of [
      ["xyz", "XYZ bounding-box contacts", contacts.xyzTargets],
      ["xy-only", "XY-only overlaps at different heights", contacts.xyOnlyTargets],
    ]) {
      const section = element("details", "tunnel-contact-section");
      section.dataset.contactCategory = category;
      section.open = targets.length > 0 && targets.length <= 8;
      const summary = element("summary", "",
        heading + " (" + targets.length + ")");
      section.append(summary);
      const list = element("div", "tunnel-contact-items");
      if (!targets.length) list.append(element("div", "tunnel-contact-empty",
        "No recorded placement bounds in this category."));
      for (const target of targets) {
        if (!target.kind) {
          list.append(element("div", "tunnel-contact-unresolved",
            target.label + " · original placement not independently identified"));
          continue;
        }
        const button = element("button", "tunnel-contact-target", target.label);
        button.type = "button";
        button.dataset.contactKind = category;
        button.setAttribute("aria-label",
          "Inspect " + target.label + " from " + heading);
        button.addEventListener("click", () => {
          onContact(target);
        });
        list.append(button);
      }
      section.append(list);
      explorer.append(section);
    }
    container.append(explorer);
  }

  function portalKey(cell) {
    return cell.cellX + ":" + cell.cellY;
  }

  function renderPortalGroupInfo(info, group, footprints) {
    info.replaceChildren();
    const n = group.endpoints.length;
    info.append(element("div", "portal-detail-heading",
      n + " saved portal endpoint" + (n === 1 ? "" : "s") +
      " in grid cell (" + group.cellX + ", " + group.cellY + ")" +
      (portalCellOverlapsPlacement(group, footprints)
        ? " · saved tile placement overlaps this cell"
        : " · no recorded tile placement at this cell")));
    info.append(element("div", "portal-detail-note",
      "The cell is a 64 × 64 region; exact doorway positions, heights and walkability remain unknown."));
    const entries = element("div", "portal-destinations");
    for (const endpoint of group.endpoints) {
      const row = element("div", "portal-destination-row");
      row.append(element("span", "portal-record-id",
        "Portal #" + endpoint.portalId + " · side " + endpoint.sides +
        (endpoint.linked ? "" : " · unresolved")));
      const destination = getWorldContext().save.worlds.find((w) => w.id === endpoint.otherWorldId);
      if (destination) {
        const button = element("button", "portal-go", "Open " + destination.label);
        button.type = "button";
        button.addEventListener("click", () => selectWorld(destination.id));
        row.append(button);
      } else {
        row.append(element("span", "portal-unresolved",
          endpoint.otherWorldId === null
            ? "Destination not recorded" : "World #" + endpoint.otherWorldId + " not in save"));
      }
      entries.append(row);
    }
    info.append(entries);
  }

  function drawPortalCellLayer(root, result, groups, footprints, px, py, scale) {
    if (!$("show-portals").checked) return;
    for (const group of groups) {
      const count = group.endpoints.length;
      const selectedCell = mapSelection.current.selectedPortalKey === portalKey(group);
      const box = svg("rect", {
        x: px(group.x).toFixed(2), y: py(group.y + group.depth).toFixed(2),
        width: Math.max(0.5, group.width * scale).toFixed(2),
        height: Math.max(0.5, group.depth * scale).toFixed(2),
        class: "portal-cell" + (selectedCell ? " active" : ""),
        role: "button", tabindex: "0",
        "data-cell-x": group.cellX, "data-cell-y": group.cellY,
        "aria-label": "Inspect " + count + " saved portal endpoint"
          + (count === 1 ? "" : "s") + " in grid cell "
          + group.cellX + ", " + group.cellY,
      });
      box.append(svg("title", {},
        count + " saved portal endpoint" + (count === 1 ? "" : "s")
        + " · grid cell (" + group.cellX + ", " + group.cellY + ")"
        + " · records " + group.endpoints.map((p) => "#" + p.portalId).join(", ")
        + " · door positions in this cell are UNKNOWN"));
      const select = () => {
        mapSelection.selectPortal(portalKey(group));
        drawTunnelMap(result);
      };
      box.addEventListener("click", select);
      box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          select();
        }
      });
      root.append(box);
      root.append(svg("text", {
        x: (px(group.x) + 4).toFixed(2),
        y: (py(group.y + group.depth) - 7).toFixed(2),
        class: "portal-cell-label",
      }, count > 1 ? "P×" + count : "P" + group.endpoints[0].portalId));
    }
  }

  function drawTunnelMap(result) {
    mapProjection = null;
    const root = $("tunnel-map");
    root.replaceChildren();
    applyMapView();
    root.append(svg("rect", {
      x: 0, y: 0, width: FULL_MAP_VIEW.width, height: FULL_MAP_VIEW.height,
      class: "map-pan-surface",
    }));
    const status = $("tunnel-status");
    const { save, selected } = getWorldContext();
    const portalCells = portalCellsForWorld(save?.portals || [], selected);
    const portalGroups = groupPortalCells(portalCells);
    const layoutUnavailable = result.status !== "available";
    status.classList.toggle("warning", layoutUnavailable);
    const explanations = {
      "no-script-data": "This save has no ScriptData table; underground placements are unavailable.",
      "unavailable": "No compatible terrain record could be decoded for this world.",
      "no-tunnels": "The decoded record has no tunnel lines or cave placements.",
      "too-large": "Saved underground geometry exceeds the current display limit.",
    };
    if (layoutUnavailable && !portalCells.length) {
      $("map-export-svg").disabled = true;
      $("cave-group-info").textContent = "No logical cave placements or portal cells available.";
      status.textContent = explanations[result.status] || "Saved underground geometry is unavailable.";
      return;
    }

    $("map-export-svg").disabled = false;
    const tunnels = layoutUnavailable ? [] : (result.tunnels || []);
    const band = activeElevationBand();
    const footprints = layoutUnavailable ? [] : (result.footprints || []);
    const groups = result.caveGroups || [];
    const pocketGroups = result.pocketGroups || [];
    const visibleFootprint = (piece) => placementOverlapsBand(piece, band);
    const visibleLines = [];
    if ($("show-tunnels").checked) {
      for (const tunnel of tunnels) {
        for (const points of visibleTunnelPaths(tunnel.points, band)) {
          visibleLines.push({tunnel,points});
        }
      }
    }
    const pocketFragmentToGroup = new Map();
    for (const group of pocketGroups) {
      for (const index of group.fragments) pocketFragmentToGroup.set(index, group);
    }
    const groupInfo = $("cave-group-info");
    const selectedGroup = groups.find((g) => g.id === mapSelection.current.selectedCaveGroupId);
    const selectedPocket = footprints[mapSelection.current.selectedPocketIndex];
    const selectedPocketGroup = pocketGroups.find((g) => g.id === mapSelection.current.selectedPocketGroupId);
    const selectedPortalGroup = portalGroups.find((group) =>
      portalKey(group) === mapSelection.current.selectedPortalKey);
    const selectedTunnel = tunnels.find((t) => t.id === mapSelection.current.selectedTunnelId);
    const contacts = selectedTunnel
      ? analyzeTunnelPlacementContacts(selectedTunnel, footprints, groups, pocketGroups)
      : null;
    const touchingXYZ = new Set(contacts?.xyzIndices || []);
    const projectedOnly = new Set(contacts?.xyOnlyIndices || []);
    const groupAsset = selectedGroup?.asset;
    if (selectedPortalGroup) {
      renderPortalGroupInfo(groupInfo, selectedPortalGroup, footprints);
    } else if (selectedTunnel) {
      const zs = selectedTunnel.points.map((p) => p[2]);
      groupInfo.textContent = "Saved tunnel #" + selectedTunnel.id
        + " · recorded type " + selectedTunnel.type
        + " · " + selectedTunnel.points.length + " saved centerline points"
        + " · line length " + selectedTunnel.length.toFixed(1)
        + " saved-coordinate units"
        + " · recorded Z " + Math.min(...zs).toFixed(1)
        + " to " + Math.max(...zs).toFixed(1)
        + ". This saved centerline is NOT a verified open or walkable route."
        + " Saved placement bounding boxes touched in XYZ: "
        + contacts.xyzPlacements.length
        + (contacts.xyzPlacements.length
          ? " (" + contacts.xyzPlacements.slice(0,4).join(", ")
            + (contacts.xyzPlacements.length > 4 ? ", …" : "") + ")" : "")
        + " · XY projection only at a different height: "
        + contacts.xyOnlyPlacements.length
        + (contacts.xyOnlyPlacements.length
          ? " (" + contacts.xyOnlyPlacements.slice(0,4).join(", ")
            + (contacts.xyOnlyPlacements.length > 4 ? ", …" : "") + ")" : "")
        + ". Bounding-box contact does NOT verify an entrance, physical opening or clearance.";
      renderTunnelContactList(groupInfo, contacts);
    } else if (selectedGroup) {
      groupInfo.textContent = "Placement group #" + selectedGroup.id
        + " · " + (groupAsset
          ? groupAsset.name + " [catalog asset: " + groupAsset.family + "]"
          : "Unknown game tile (not in catalog)")
        + " · " + selectedGroup.fragmentCount + " saved cave cells"
        + (selectedGroup.sourceAware
          ? " · source-aware placement · source coverage "
            + (selectedGroup.sourceComplete ? "complete" : "INCOMPLETE")
            + " · overlapping source cells " + selectedGroup.sourceOverlapCells
          : " · adjacency-only candidate; exact identity unverified")
        + " · tile index " + selectedGroup.tileIndex
        + " · bounds " + selectedGroup.width + " × " + selectedGroup.depth
        + " × " + selectedGroup.height + " saved units"
        + " · rotation " + selectedGroup.rotation
        + (selectedGroup.expectedFragments !== null
          ? " · expected " + selectedGroup.expectedFragments + " fragments"
            + " · fragment count " + (selectedGroup.countMatches ? "matches" : "DIFFERS")
            + " · catalog size " + (selectedGroup.sizeMatches ? "matches" : "DIFFERS")
          : " · no known catalog dimensions")
        + ". Catalog names describe saved assets; room interior and walkability are unknown.";
    } else if (selectedPocketGroup) {
      groupInfo.textContent = "Logical pocket placement #" + selectedPocketGroup.id
        + " · " + selectedPocketGroup.asset.name
        + " [catalog asset: " + selectedPocketGroup.asset.family + "]"
        + " · " + selectedPocketGroup.fragmentCount + " saved fragments"
        + " · source coverage " + (selectedPocketGroup.sourceComplete ? "complete" : "INCOMPLETE")
        + " · catalog dimensions " + (selectedPocketGroup.sizeMatches ? "match" : "DIFFER")
        + " · overlapping source chunks " + selectedPocketGroup.sourceOverlapChunks
        + " · bounds " + selectedPocketGroup.width + " × "
        + selectedPocketGroup.depth + " × " + selectedPocketGroup.height
        + " saved units · rotation " + selectedPocketGroup.rotation
        + ". Source placement identity is supported by packed offsets, "
        + "but walkability and interior geometry are unverified.";
    } else if (selectedPocket?.kind === "pocket") {
      const asset = selectedPocket.asset;
      groupInfo.textContent = "Pocket placement · "
        + (asset ? asset.name + " [catalog asset: " + asset.family + "]"
          : "Unknown game tile (not in catalog)")
        + " · tile index " + selectedPocket.tileIndex
        + " · XY " + selectedPocket.x + ", " + selectedPocket.y
        + " · size " + selectedPocket.width + " × " + selectedPocket.depth
        + " × " + selectedPocket.height
        + (asset?.tags.length ? " · filename hints: " + asset.tags.join(", ") : "")
        + ". Asset naming does not prove entrances or accessible routes.";
    } else {
      const named = groups.filter((g) => g.asset).length;
      const namedPockets = footprints.filter((p) => p.kind === "pocket" && p.asset).length;
      groupInfo.textContent = named + "/" + groups.length
        + " named cave groups · " + pocketGroups.length + " reconstructed pocket placements"
        + " from " + namedPockets + " recognized fragments"
        + " · " + portalCells.length + " portal endpoints across "
        + portalGroups.length + " grid cells"
        + " · " + tunnels.length + " saved tunnel lines"
        + " · Select a placement, portal cell or tunnel line to inspect saved facts."
        + " No actual door positions or walkable passages are inferred.";
    }
    const fragmentToGroup = new Map();
    for (const g of groups) {
      for (const index of g.fragments) fragmentToGroup.set(index, g);
    }
    // Extents include both recorded tunnel points and placement boundaries,
    // even if their display layer is switched off, to preserve the map scale.
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    let minZ = Infinity, maxZ = -Infinity, pathPoints = 0;
    for (const tunnel of tunnels) {
      for (const [x, y, z] of tunnel.points) {
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
        minZ = Math.min(minZ, z); maxZ = Math.max(maxZ, z);
        pathPoints++;
      }
    }
    for (const item of footprints) {
      minX = Math.min(minX, item.x); maxX = Math.max(maxX, item.x + item.width);
      minY = Math.min(minY, item.y); maxY = Math.max(maxY, item.y + item.depth);
      minZ = Math.min(minZ, item.z); maxZ = Math.max(maxZ, item.z + item.height);
    }
    // Keep cell regions inside the viewport even when a world has no terrain record.
    for (const cell of portalCells) {
      minX = Math.min(minX, cell.x); maxX = Math.max(maxX, cell.x + cell.width);
      minY = Math.min(minY, cell.y); maxY = Math.max(maxY, cell.y + cell.depth);
    }
    if (![minX, maxX, minY, maxY].every(Number.isFinite)) {
      status.textContent = "No valid saved coordinates were found.";
      return;
    }

    const width = 880, height = 490, padX = 60, padY = 57;
    const scale = Math.min(width / Math.max(1, maxX - minX),
      height / Math.max(1, maxY - minY));
    const dx = (width - (maxX - minX) * scale) / 2;
    const dy = (height - (maxY - minY) * scale) / 2;
    const px = (x) => padX + dx + (x - minX) * scale;
    const py = (y) => padY + dy + (maxY - y) * scale;
    mapProjection = (x,y) => ({x:px(x),y:py(y)});
    const caves = footprints.filter((item) => item.kind === "cave");
    const pockets = footprints.filter((item) => item.kind === "pocket");
    status.textContent = layoutUnavailable
      ? (explanations[result.status] || "Terrain record unavailable.")
        + " " + portalCells.length + " saved portal endpoints across "
        + portalGroups.length + " grid cells can still be plotted."
      : tunnels.length + " tunnel lines · " + caves.length
        + " cave cells in " + groups.length + " placement groups ("
        + groups.filter((g) => g.sourceAware).length + " source-aware) · "
        + pockets.length + " pocket placements · "
        + portalCells.length + " portal endpoints in " + portalGroups.length + " cells · "
        + pathPoints + " tunnel points · Z " + minZ.toFixed(1)
        + " to " + maxZ.toFixed(1)
        + " · source record #" + result.rowId
        + (result.failed ? " · " + result.failed + " unsupported records skipped" : "")
        + (band ? " · Z " + band.low + " to " + band.high
          + ": " + caves.filter(visibleFootprint).length + " cave cells, "
          + pockets.filter(visibleFootprint).length + " pocket fragments, "
          + visibleLines.length + " visible tunnel line sections"
          + " · portal heights unknown (always shown)" : "");

    root.append(svg("text", { x: 45, y: 27, class: "tunnel-extents" },
      "SAVED PLAN VIEW · +X RIGHT / +Y UP"));
    root.append(svg("text", { x: 45, y: 603, class: "tunnel-extents" },
      "X " + minX.toFixed(1) + "… " + maxX.toFixed(1)
      + "  ·  Y " + minY.toFixed(1) + "… " + maxY.toFixed(1)));

    for (const [index, item] of footprints.entries()) {
      const group = fragmentToGroup.get(index);
      const pocketGroup = pocketFragmentToGroup.get(index);
      const enabled = $(item.kind === "cave" ? "show-caves" : "show-pockets").checked;
      if (!enabled || !visibleFootprint(item)) continue;
      const box = svg("rect", {
        x: px(item.x).toFixed(2),
        y: py(item.y + item.depth).toFixed(2),
        width: Math.max(0.5, item.width * scale).toFixed(2),
        height: Math.max(0.5, item.depth * scale).toFixed(2),
        class: "saved-footprint " + item.kind
          + (touchingXYZ.has(index) ? " line-contact-xyz"
            : projectedOnly.has(index) ? " line-projection-only" : "")
          + (group && group.id === mapSelection.current.selectedCaveGroupId ? " group-selected" : "")
          + (item.kind === "pocket" && (mapSelection.current.selectedPocketIndex === index
            || (pocketGroup && pocketGroup.id === mapSelection.current.selectedPocketGroupId))
            ? " placement-selected" : ""),
        tabindex: "0", role: "button",
        "aria-label": item.kind === "pocket"
          ? "Inspect pocket asset " + (item.asset?.name || "unknown")
          : "Inspect cave placement group " + (group?.id || "unknown"),
      });
      box.append(svg("title", {},
        (item.kind === "cave" ? "Cave cell" : "Pocket placement")
        + " · tile index " + item.tileIndex
        + " · XY " + item.x + ", " + item.y
        + " · " + item.width + " × " + item.depth
        + " · Z " + item.z + "… " + (item.z + item.height)
        + " · rotation " + item.rotation
        + (item.asset ? " · asset " + item.asset.name
          + " · catalog tags " + (item.asset.tags.join(", ") || "none")
          : " · catalog asset unknown")
        + (group ? " · logical group #" + group.id : "")
        + (pocketGroup ? " · logical pocket #" + pocketGroup.id : "")));
      const choose = () => {
        mapSelection.selectPlacement(item, index, group, pocketGroup);
        drawTunnelMap(result);
      };
      box.addEventListener("click", choose);
      box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          choose();
        }
      });
      root.append(box);
    }

    // Dashed outlines are group bounding boxes, not claimed room walls.
    if ($("show-groups").checked) {
      for (const group of groups) {
        if (group.fragmentCount < 2
          || !group.fragments.some((i) => visibleFootprint(footprints[i]))) continue;
        const outline = svg("rect", {
          x: px(group.x).toFixed(2),
          y: py(group.y + group.depth).toFixed(2),
          width: Math.max(0.5, group.width * scale).toFixed(2),
          height: Math.max(0.5, group.depth * scale).toFixed(2),
          class: "cave-group" + (group.id === mapSelection.current.selectedCaveGroupId ? " active" : ""),
          role: "button", tabindex: "0",
          "aria-label": "Inspect logical placement group " + group.id,
        });
        outline.append(svg("title", {},
          "Logical placement group #" + group.id + " · "
          + (group.asset ? "catalog asset " + group.asset.name : "unknown game tile")
          + " · " + group.fragmentCount + " adjacent cells, tile index "
          + group.tileIndex + " · rectangular extents only; room interior unverified"));
        const choose = () => {
          mapSelection.selectCaveGroup(group);
          drawTunnelMap(result);
        };
        outline.addEventListener("click", choose);
        outline.addEventListener("keydown", (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            choose();
          }
        });
        root.append(outline);
        root.append(svg("text", {
          x: (px(group.x) + 4).toFixed(1),
          y: (py(group.y + group.depth) - 7).toFixed(1),
          class: "cave-group-label",
        }, group.asset?.family === "elevator" ? "ELEVATOR · G" + group.id
          : "G" + group.id));
      }
    }

    if ($("show-groups").checked && $("show-pockets").checked) {
      for (const group of pocketGroups) {
        if (group.fragmentCount < 2
          || !group.fragments.some((i) => visibleFootprint(footprints[i]))) continue;
        const outline = svg("rect", {
          x: px(group.x).toFixed(2),
          y: py(group.y + group.depth).toFixed(2),
          width: Math.max(0.5, group.width * scale).toFixed(2),
          height: Math.max(0.5, group.depth * scale).toFixed(2),
          class: "pocket-group" + (group.id === mapSelection.current.selectedPocketGroupId ? " active" : ""),
          role: "button", tabindex: "0",
          "aria-label": "Inspect logical pocket placement " + group.id,
        });
        outline.append(svg("title", {}, "Logical pocket placement #" + group.id
          + " · " + group.asset.name + " · " + group.fragmentCount
          + " fragments · stored rectangular extent only"));
        const choose = () => {
          mapSelection.selectPocketGroup(group);
          drawTunnelMap(result);
        };
        outline.addEventListener("click", choose);
        outline.addEventListener("keydown", (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            choose();
          }
        });
        root.append(outline);
        root.append(svg("text", {
          x: (px(group.x) + 4).toFixed(1),
          y: (py(group.y + group.depth) - 7).toFixed(1),
          class: "pocket-group-label",
        }, "PG" + group.id));
      }
    }

    for (const {tunnel, points} of visibleLines) {
      const coordinates = points.map(([x, y]) => px(x).toFixed(1)
        + "," + py(y).toFixed(1)).join(" ");
      const path = svg("polyline", {
        points: coordinates, class: "tunnel-line"
          + (mapSelection.current.selectedTunnelId === tunnel.id ? " active" : ""),
        "data-tunnel-id": tunnel.id, role: "button", tabindex: "0",
        "aria-label": "Inspect saved tunnel " + tunnel.id + ", " + tunnel.type,
      });
      path.append(svg("title", {},
        "Tunnel #" + tunnel.id + " · " + tunnel.type
        + (band ? " · section intersecting saved Z " + band.low + " to " + band.high
          : " · " + tunnel.length.toFixed(1) + " saved-coordinate units")
        + " · centerline only, not verified walkability"));
      const choose = () => {
        mapSelection.selectTunnel(tunnel);
        drawTunnelMap(result);
      };
      path.addEventListener("click", choose);
      path.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          choose();
        }
      });
      root.append(path);
    }
    drawPortalCellLayer(root, result, portalGroups, footprints, px, py, scale);
  }

  return {
    drawTunnelMap,
    clearProjection() { mapProjection = null; },
    get projection() { return mapProjection; },
  };
}
