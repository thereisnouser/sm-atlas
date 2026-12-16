/**
 * Build a self-contained static browser distribution without a backend.
 * The exact sql.js version is pinned; no third-party runtime requests remain.
 */
import { copyFile, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(fileURLToPath(import.meta.url));
const dist = join(root, "dist");
const vendor = join(root, "node_modules", "sql.js");
const browserFiles = ["index.html", "styles.css", "app.mjs",
  "save-reader.mjs", "tunnel-reader.mjs", "portal-cells.mjs", "map-camera.mjs", "map-viewport.mjs", "map-search.mjs", "search-controller.mjs", "world-navigation.mjs", "tunnel-contacts.mjs", "map-export.mjs", "elevation-slice.mjs", "elevation-controls.mjs", "map-selection.mjs", "map-renderer.mjs", "pocket-groups.mjs", "tile-catalog.mjs", "save-worker-client.mjs", "save-worker.js"];
const vendorFiles = ["sql-wasm.js", "sql-wasm.wasm"];

const pkg = JSON.parse(await readFile(join(vendor, "package.json"), "utf8"));
const declared = JSON.parse(await readFile(join(root, "package.json"), "utf8"));
if (pkg.version !== declared.dependencies["sql.js"]) {
  throw new Error("The installed SQLite runtime does not match the pinned version");
}
for (const filename of vendorFiles) {
  const file = join(vendor, "dist", filename);
  const stats = await stat(file);
  if (!stats.isFile() || stats.size < 1024) {
    throw new Error("SQLite WASM build asset is missing or invalid: " + filename);
  }
}
await rm(dist, { recursive: true, force: true });
await mkdir(join(dist, "vendor"), { recursive: true });
for (const filename of browserFiles) {
  await copyFile(join(root, filename), join(dist, filename));
}
for (const filename of vendorFiles) {
  await copyFile(join(vendor, "dist", filename), join(dist, "vendor", filename));
}
await copyFile(join(root, "..", "THIRD_PARTY_NOTICES.md"),
  join(dist, "THIRD_PARTY_NOTICES.md"));

// A new asset version creates a new, self-contained offline cache. No backend,
// CDN, user-save data or manual cache-version edits are needed.
const precache = [
  "./", "./index.html", ...browserFiles.map((file) => "./" + file),
  ...vendorFiles.map((file) => "./vendor/" + file),
];
const digest = createHash("sha256");
for (const filename of [...browserFiles, ...vendorFiles.map((name) => "vendor/" + name)]) {
  digest.update(filename + "\0");
  digest.update(await readFile(join(dist, filename)));
}
const cacheName = "sm-atlas-shell-" + digest.digest("hex").slice(0, 20);
const serviceWorkerTemplate = await readFile(join(root, "service-worker.js"), "utf8");
await writeFile(join(dist, "service-worker.js"), serviceWorkerTemplate
  .replace("__ATLAS_CACHE_NAME__", JSON.stringify(cacheName))
  .replace("__ATLAS_ASSETS__", JSON.stringify([...new Set(precache)])));

for (const name of ["LICENSE", "LICENSE.md", "LICENSE.txt"]) {
  try {
    await copyFile(join(vendor, name), join(dist, "vendor", "LICENSE.sql.js.txt"));
    break;
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
}
console.log("Built self-hosted SM Atlas browser preview in web/dist/");
