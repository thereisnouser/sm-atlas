/** DOM-facing viewport controller; camera math remains in map-camera.mjs. */
import { FULL_MAP_VIEW, MAX_MAP_ZOOM, zoomMapView,
  panMapView, mapZoomPercent, focusMapView } from "./map-camera.mjs";

export function createMapViewport($) {
  let mapView = { ...FULL_MAP_VIEW };
  let mapDrag = null;

  function applyMapView() {
    $("tunnel-map").setAttribute("viewBox",
      [mapView.x, mapView.y, mapView.width, mapView.height].join(" "));
    $("map-zoom-level").textContent = mapZoomPercent(mapView) + "%";
    $("map-zoom-in").disabled = mapZoomPercent(mapView) >= MAX_MAP_ZOOM * 100;
    $("map-zoom-out").disabled = mapZoomPercent(mapView) <= 100;
  }

  function resetMapView() {
    mapView = { ...FULL_MAP_VIEW };
    mapDrag = null;
    $("tunnel-map").classList.remove("is-dragging");
    applyMapView();
  }

  function zoomMap(factor, clientX = null, clientY = null) {
    const rect = $("tunnel-map").getBoundingClientRect();
    const ax = clientX === null || !rect.width ? 0.5
      : (clientX - rect.left) / rect.width;
    const ay = clientY === null || !rect.height ? 0.5
      : (clientY - rect.top) / rect.height;
    mapView = zoomMapView(mapView, factor, ax, ay);
    applyMapView();
  }

  function focusMap(x, y, zoom = 4) {
    mapView = focusMapView(x, y, zoom);
    applyMapView();
  }

  function bind() {
    $("map-zoom-in").addEventListener("click", () => zoomMap(1.5));
    $("map-zoom-out").addEventListener("click", () => zoomMap(1 / 1.5));
    $("map-zoom-reset").addEventListener("click", resetMapView);
    const mapSvg = $("tunnel-map");
    mapSvg.addEventListener("wheel", (event) => {
      // Prevent page scrolling only while the pointer is over the map itself.
      event.preventDefault();
      zoomMap(event.deltaY < 0 ? 1.25 : 1 / 1.25, event.clientX, event.clientY);
    }, { passive: false });

    mapSvg.addEventListener("pointerdown", (event) => {
      // Do not intercept clicks on portal/cave/pocket selection targets.
      if (event.button !== 0 || (event.target !== mapSvg
        && !event.target.classList?.contains("map-pan-surface"))) return;
      const rect = mapSvg.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      mapDrag = {
        pointerId: event.pointerId,
        originX: event.clientX, originY: event.clientY,
        originView: { ...mapView }, width: rect.width, height: rect.height,
      };
      mapSvg.setPointerCapture(event.pointerId);
      mapSvg.classList.add("is-dragging");
    });
    mapSvg.addEventListener("pointermove", (event) => {
      if (!mapDrag || event.pointerId !== mapDrag.pointerId) return;
      const dx = -(event.clientX - mapDrag.originX)
        * mapDrag.originView.width / mapDrag.width;
      const dy = -(event.clientY - mapDrag.originY)
        * mapDrag.originView.height / mapDrag.height;
      mapView = panMapView(mapDrag.originView, dx, dy);
      applyMapView();
    });
    function finishMapDrag(event) {
      if (!mapDrag || event.pointerId !== mapDrag.pointerId) return;
      mapDrag = null;
      mapSvg.classList.remove("is-dragging");
      if (mapSvg.hasPointerCapture(event.pointerId)) {
        mapSvg.releasePointerCapture(event.pointerId);
      }
    }
    mapSvg.addEventListener("pointerup", finishMapDrag);
    mapSvg.addEventListener("pointercancel", finishMapDrag);
  }

  return { applyMapView, resetMapView, focusMap, bind };
}
