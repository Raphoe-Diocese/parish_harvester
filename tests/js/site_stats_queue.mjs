// docs/assets/site-stats.js and share.js against a tiny DOM shim (no browser):
// the queue waits for GoatCounter and never drops events; clicks are keyed on stable selectors.
// A real-browser check (Playwright) is described in the PR; this one runs in CI.
import fs from "fs";
import path from "path";
import vm from "vm";
import assert from "assert";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const statsCode = fs.readFileSync(path.join(ROOT, "docs/assets/site-stats.js"), "utf8");
const shareCode = fs.readFileSync(path.join(ROOT, "docs/assets/share.js"), "utf8");

function boot({ dnt = false } = {}) {
  const listeners = { document: {}, window: {} };
  const timers = [];
  const calls = [];
  const win = {
    location: { pathname: "/parishes/raphoe/ardara.html", search: "", host: "www.parishpress.ie", href: "https://www.parishpress.ie/parishes/raphoe/ardara.html" },
    addEventListener: (t, f) => { (listeners.window[t] ||= []).push(f); },
    removeEventListener() {},
    innerHeight: 800, pageYOffset: 0,
    fetch: () => Promise.resolve({ clone: () => ({ json: () => Promise.resolve({ status: "success", result: "new" }) }) }),
  };
  win.window = win;
  const doc = {
    addEventListener: (t, f) => { (listeners.document[t] ||= []).push(f); },
    querySelector: () => null,
    documentElement: { scrollHeight: 800 }, body: { scrollHeight: 800 },
    visibilityState: "visible", referrer: "",
  };
  const sandbox = {
    window: win, document: doc, location: win.location,
    navigator: { doNotTrack: dnt ? "1" : "0", userAgent: "x" },
    URL, console, Date, Math, Image: function () {},
    encodeURIComponent, setTimeout,
    setInterval: (f, ms) => { timers.push({ f, ms }); return timers.length; },
    clearInterval: (id) => { if (timers[id - 1]) timers[id - 1].dead = true; },
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(statsCode, sandbox);
  const tick = () => timers.filter((t) => !t.dead && t.ms === 250).forEach((t) => t.f());
  const goatcounter = () => { win.goatcounter = { count: (o) => calls.push(o.path) }; };
  const fire = (type, ev) => (listeners.document[type] || []).forEach((f) => f(ev));
  return { win, calls, tick, goatcounter, fire, sandbox };
}

const anchor = (href, cls = [], attrs = {}, inShare = false) => {
  const a = {
    getAttribute: (n) => (n === "href" ? href : attrs[n] ?? null),
    hasAttribute: (n) => n in attrs, className: cls.join(" "), textContent: "",
    classList: { contains: (c) => cls.includes(c) },
    closest(sel) { return sel === "a[href]" ? a : sel === "#pp-share" && inShare ? a : null; },
  };
  return a;
};
const click = (a) => ({ target: a });

// 1) GoatCounter loads late: nothing is lost, order is kept, more than the old cap of 20.
{
  const t = boot();
  for (let i = 0; i < 30; i++) t.win.ppCount("share/whatsapp", "x");
  t.win.ppCount("share/phone", "x");
  assert.strictEqual(t.calls.length, 0);
  t.tick(); assert.strictEqual(t.calls.length, 0, "still loading");
  t.goatcounter(); t.tick();
  assert.strictEqual(t.calls.length, 31);
  assert.strictEqual(t.calls[30], "share/phone");
  t.win.ppCount("share/email", "x");                 // ready now: sent at once
  assert.strictEqual(t.calls[31], "share/email");
}

// 2) Do Not Track: ppCount exists (so share.js can call it) and does nothing.
{
  const t = boot({ dnt: true });
  t.win.ppCount("share/whatsapp", "x"); t.goatcounter(); t.tick();
  assert.deepStrictEqual(t.calls, []);
}

// 3) Delegated clicks on stable selectors; names follow one scheme.
{
  const t = boot(); t.goatcounter();
  t.fire("click", click(anchor("/parishes/raphoe/x.pdf", ["pdf-open-newtab"])));
  t.fire("click", click(anchor("/parishes/raphoe/x.pdf", ["pdf-force-download"], { download: "x.pdf" })));
  t.fire("click", click(anchor("https://wa.me/?text=hi")));                       // a share link outside share.js
  t.fire("click", click(anchor("https://wa.me/?text=hi", [], {}, true)));         // inside #pp-share: share.js counts it
  assert.deepStrictEqual(t.calls, ["pdf/open", "pdf/download", "share/whatsapp"]);
}

// 4) Reader report on the runtime-made dialog form, by report type; honeypot ignored.
{
  const t = boot(); t.goatcounter();
  const form = (kind, website = "") => ({ target: { elements: { kind: { value: kind }, parish: { value: "p" }, website: { value: website } } } });
  t.fire("submit", form("week"));
  t.fire("submit", form("pages"));
  t.fire("submit", form("parish", "http://spam"));
  t.fire("submit", { target: { elements: { email: {} } } });   // some other form
  assert.deepStrictEqual(t.calls, ["report/week", "report/pages"]);
}

// 5) Sign-up counts on server success only, not on "already signed up" or an error.
{
  const t = boot(); t.goatcounter();
  // site-stats wrapped the original fetch at load; re-wrap by loading again with this fetch.
  const run = async (res) => {
    const u = boot(); u.goatcounter();
    u.win.fetch = () => Promise.resolve({ clone: () => ({ json: () => Promise.resolve(res) }) });
    vm.runInContext(statsCode, u.sandbox);
    await u.sandbox.window.fetch("https://x/exec", { method: "POST", body: JSON.stringify({ action: "signup" }) });
    await new Promise((r) => setTimeout(r, 5));
    await u.sandbox.window.fetch("https://x/other", { method: "POST", body: "{}" });
    return u.calls;
  };
  assert.deepStrictEqual(await run({ status: "success", result: "new" }), ["signup/website"]);
  assert.deepStrictEqual(await run({ status: "success", result: "pending" }), ["signup/website"]);
  assert.deepStrictEqual(await run({ status: "success", result: "already" }), []);
  assert.deepStrictEqual(await run({ status: "error" }), []);
}

// 6) Source checks: share.js uses the queue and the one naming scheme; no dropped-event path.
assert.ok(/window\.ppCount\("share\/" \+ how/.test(shareCode), "share.js must use window.ppCount");
assert.ok(shareCode.includes('count(how === "copy" ? "copy-link" : how)'), "copy is share/copy-link");
assert.ok(!/queue = \[\]; \}/.test(statsCode), "site-stats must not clear the queue when GoatCounter is slow");
for (const name of ["signup/website", "report/", "pdf/open", "pdf/download", "share/phone"]) {
  assert.ok(statsCode.includes(name), name + " missing from site-stats.js");
}
console.log("site-stats queue / delegation tests passed");
