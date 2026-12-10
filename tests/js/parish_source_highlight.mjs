import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const file = (name) => fs.readFileSync(new URL("../../docs/assets/" + name, import.meta.url), "utf8");
const script = file("parish-source-highlight.js");
const css = file("parish-source-highlight.css");

function visit(type) {
  const listeners = new Map();
  const classes = new Set();
  const first = {
    id: "pp-source-1",
    classList: { add: (k) => classes.add(k), remove: (k) => classes.delete(k) },
    scrollIntoView() {},
  };
  const location = { hash: "#pp-source-1", search: "" };
  vm.runInNewContext(script, {
    URLSearchParams,
    location,
    performance: { getEntriesByType: () => [{ type }] },
    window: { addEventListener: (e, cb) => listeners.set(e, cb) },
    document: { getElementById: (id) => id === first.id ? first : null },
  });
  return { classes, location, listeners };
}
const opened = visit("navigate");
assert(opened.classes.has("pp-source-active"));
opened.location.hash = "#panel-pdf";
opened.listeners.get("hashchange")();
assert(opened.classes.has("pp-source-active"), "in-page navigation keeps the cue");
opened.listeners.get("pagehide")();
assert(!opened.classes.has("pp-source-active"), "leaving the page clears the cue");
assert(!visit("reload").classes.has("pp-source-active"), "refresh does not reapply the cue");
assert(!css.includes("animation:"), "there is no timed CSS fade");
assert(!file("parish-pdf-source.js").includes("setTimeout(clearCue"), "the PDF cue does not expire on a timer");
