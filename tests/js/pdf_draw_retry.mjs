// Runs the page-drawing helpers in docs/assets/pdf-inpage-viewer.js against a tiny DOM shim.
// A page that fails to draw (Kerry on Android, 14/12/2026) must be retried once at a lower
// resolution with the failed canvas released first, then fall back to a "Tap to open this
// page" link. Readers must never see "Could not draw page N.".
import fs from "fs";
import path from "path";
import vm from "vm";
import assert from "assert";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const code = fs.readFileSync(path.join(ROOT, "docs/assets/pdf-inpage-viewer.js"), "utf8");

assert(!/Could not draw page/.test(code), "viewer must not show 'Could not draw page N.'");

function makeEnv({ failContext = () => false, failRender = () => false } = {}) {
  const canvases = [];
  const mkEl = (tag) => {
    const el = {
      tag, style: {}, attrs: {}, children: [], parentNode: null, className: "",
      _w: 0, _h: 0, textContent: "",
      setAttribute(k, v) { this.attrs[k] = v; },
      getAttribute(k) { return this.attrs[k] ?? null; },
      removeChild(c) { this.children = this.children.filter((x) => x !== c); c.parentNode = null; },
      appendChild(c) { c.parentNode = this; this.children.push(c); },
      querySelectorAll(sel) { return this.children.filter((c) => c.tag === sel || "." + c.className === sel); },
      querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
    };
    Object.defineProperty(el, "href", { get() { return this.attrs.href; }, set(v) { this.attrs.href = v; } });
    Object.defineProperty(el, "target", { get() { return this.attrs.target; }, set(v) { this.attrs.target = v; } });
    Object.defineProperty(el, "rel", { get() { return this.attrs.rel; }, set(v) { this.attrs.rel = v; } });
    if (tag === "canvas") {
      el.getContext = function () { return failContext(this) ? null : { fake: true }; };
      canvases.push(el);
    }
    return el;
  };
  // slot.textContent = "" clears children, like the DOM does.
  const slot = mkEl("div");
  let text = "";
  Object.defineProperty(slot, "textContent", {
    get() { return text; },
    set(v) { text = v; slot.children.forEach((c) => (c.parentNode = null)); slot.children = []; },
  });
  const document = { readyState: "loading", addEventListener() {}, createElement: mkEl };
  const window = {
    devicePixelRatio: 2.625, setTimeout, clearTimeout, addEventListener() {},
    matchMedia: () => ({ matches: true }),
  };
  const sandbox = {
    window, document, console: { warn() {}, log() {} }, setTimeout, clearTimeout,
    navigator: { userAgent: "Mozilla/5.0 (Linux; Android 14; Pixel 7)", platform: "Linux armv8l", maxTouchPoints: 5 },
    location: { pathname: "/dioceses/kerry/" },
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  const draw = window.__parishPressPdfDraw;
  assert(draw && draw.drawPageWithRetry, "viewer must expose drawPageWithRetry");
  const renders = [];
  const page = {
    getViewport: ({ scale }) => ({ width: 595 * scale, height: 842 * scale }),
    getAnnotations: async () => [],
    render: ({ canvasContext, viewport }) => {
      renders.push({ width: Math.floor(viewport.width), height: Math.floor(viewport.height) });
      return { promise: failRender(renders.length) ? Promise.reject(new Error("out of memory")) : Promise.resolve() };
    },
  };
  return { draw, slot, page, canvases, renders };
}

const URL_ = "/mega_pdf/kerry_mega_bulletin.pdf?d=2026-12-13&h=20261214T2037";

// 1) Normal draw: one canvas, sharp (at least 2x the 350px box).
{
  const { draw, slot, page, renders } = makeEnv();
  assert.strictEqual(await draw.drawPageWithRetry(page, slot, 350, URL_, 2), true);
  assert.strictEqual(renders.length, 1);
  assert(renders[0].width >= 700, "first attempt must stay at 2x or better, got " + renders[0].width);
  assert.strictEqual(slot.querySelectorAll("canvas").length, 1);
  assert.strictEqual(slot.querySelector(".pdf-tap-open"), null);
}

// 2) First render rejects: failed canvas freed (0x0), retry at about 1x draws the page.
{
  const { draw, slot, page, canvases, renders } = makeEnv({ failRender: (n) => n === 1 });
  assert.strictEqual(await draw.drawPageWithRetry(page, slot, 350, URL_, 2), true);
  assert.strictEqual(renders.length, 2);
  assert(renders[1].width <= 360 && renders[1].width >= 340, "retry draws at ~1x, got " + renders[1].width);
  assert(renders[1].width * renders[1].height <= 1500000, "retry stays under its pixel cap");
  assert.strictEqual(canvases[0].width, 0, "failed canvas released to 0x0");
  assert.strictEqual(canvases[0].parentNode, null, "failed canvas removed from the page");
  assert.strictEqual(slot.querySelectorAll("canvas").length, 1);
  assert.strictEqual(slot.textContent, "");
}

// 3) getContext returns null on a big canvas (memory pressure): retry works on the small one.
{
  const { draw, slot, page } = makeEnv({ failContext: (c) => c.width * c.height > 300000 });
  assert.strictEqual(await draw.drawPageWithRetry(page, slot, 350, URL_, 2), true);
  assert.strictEqual(slot.querySelectorAll("canvas").length, 1);
  assert.strictEqual(slot.querySelector(".pdf-tap-open"), null);
}

// 4) Retry fails too: a tidy "Tap to open this page" link to #page=N, no error text.
{
  const { draw, slot, page, canvases } = makeEnv({ failRender: () => true });
  assert.strictEqual(await draw.drawPageWithRetry(page, slot, 350, URL_, 7), false);
  const a = slot.querySelector(".pdf-tap-open");
  assert(a, "tap-to-open link shown");
  assert.strictEqual(a.textContent, "Tap to open this page");
  assert(a.href.endsWith("#page=7"), a.href);
  assert(a.href.startsWith("/mega_pdf/kerry_mega_bulletin.pdf?d=2026-12-13"));
  assert.strictEqual(a.target, "_blank");
  assert.strictEqual(a.rel, "noopener");
  assert(parseInt(/min-height:(\d+)px/.exec(a.style.cssText)[1], 10) >= 44, "tap target at least 44px tall");
  assert.strictEqual(slot.querySelectorAll("canvas").length, 0);
  assert(!/Could not draw/.test(slot.textContent));
  assert(canvases.every((c) => c.width === 0 && c.height === 0), "every failed canvas freed");
}

// 5) A URL that already has a #fragment still gets exactly one #page=N.
{
  const { draw, slot } = makeEnv();
  const a = draw.showTapToOpen(slot, "/x.pdf#old", 3);
  assert.strictEqual(a.href, "/x.pdf#page=3");
}

console.log("pdf_draw_retry tests passed");
