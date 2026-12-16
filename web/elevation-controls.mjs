/** DOM-facing saved-Z slice controls; the geometry is independent. */
import { availableElevationBands, elevationBand } from "./elevation-slice.mjs";

export function createElevationControls($, onChange) {
  let elevationBounds = null;

  function resetElevationControls() {
    elevationBounds = null;
    $("height-mode").value = "all";
    $("height-mode").disabled = true;
    $("height-band").min = "0";
    $("height-band").max = "0";
    $("height-band").value = "0";
    $("height-band").disabled = true;
    $("height-band-label").textContent = "All saved heights";
  }

  function configureElevationControls(result) {
    elevationBounds = availableElevationBands(result.tunnels || [], result.footprints || []);
    $("height-mode").value = "all";
    $("height-mode").disabled = !elevationBounds;
    if (elevationBounds) {
      $("height-band").min = String(elevationBounds.min);
      $("height-band").max = String(elevationBounds.max);
      $("height-band").value = String(elevationBounds.min);
    }
    updateElevationControls();
  }

  function updateElevationControls() {
    const active = $("height-mode").value === "band" && Boolean(elevationBounds);
    $("height-band").disabled = !active;
    const band = active ? elevationBand(Number($("height-band").value)) : null;
    $("height-band-label").textContent = band
      ? "Saved Z " + band.low + " to " + band.high + " (16-unit slice)"
      : "All saved heights";
    onChange();
  }

  function activeElevationBand() {
    return $("height-mode").value === "band" && elevationBounds
      ? elevationBand(Number($("height-band").value)) : null;
  }

  function revealAllHeights() {
    if (activeElevationBand()) {
      $("height-mode").value = "all";
      updateElevationControls();
    }
  }

  function bind() {
    $("height-mode").addEventListener("change", updateElevationControls);
    $("height-band").addEventListener("input", updateElevationControls);
  }

  return { resetElevationControls, configureElevationControls,
    activeElevationBand, revealAllHeights, bind };
}
