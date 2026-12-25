// Runs docs/assets/reader-feedback.js against a tiny DOM shim (no browser needed).
// Fails if the honeypot input is visible to readers or crypto.randomUUID is unguarded.
import fs from "fs";
import path from "path";
import vm from "vm";
import assert from "assert";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const code = fs.readFileSync(path.join(ROOT, "docs/assets/reader-feedback.js"), "utf8");

function run({ uuid }) {
  const controls = [];
  const el = (tag = "div") => ({
    tag, style: {}, attrs: {}, children: [], value: "", dataset: {}, offscreen: false,
    append(c) { this.children.push(c); controls.push(c); },
    after() {}, add() {}, reset() {}, close() {}, showModal() {}, scrollTop: 0,
    getBoundingClientRect: () => ({ top: 0, bottom: 0 }), clientHeight: 0,
  });
  const form = el("form");
  form.elements = new Proxy({}, { get: (t, n) => (n in t ? t[n] : (t[n] = el("field"))) });
  const parsed = [];
  const dialog = el("dialog");
  Object.defineProperty(dialog, "innerHTML", { set(html) {
    const wrappers = [...html.matchAll(/<div([^>]*)>\s*(<input[^>]*>)/g)];
    for (const m of html.matchAll(/<(input|select|textarea|button)\b([^>]*)>/g)) {
      const c = el(m[1]); c.html = m[2];
      c.attrs = Object.fromEntries([...m[2].matchAll(/([\w-]+)(?:="([^"]*)")?/g)].map(a => [a[1], a[2] ?? ""]));
      const wrap = wrappers.find(w => w[2].includes(m[0]));
      c.offscreen = !!wrap && /left:\s*-\d{3,}px/.test(wrap[1]);
      c.wrapAriaHidden = !!wrap && /aria-hidden="true"/.test(wrap[1]);
      parsed.push(c);
    }
  } });
  form.querySelector = sel => (sel === "fieldset" ? el("fieldset") : el("button"));
  form.querySelectorAll = sel => {
    const excluded = /:not\(\[name=website\]\)/.test(sel);
    return parsed.filter(c => sel.split(",").some(part => part.trim().startsWith(c.tag)) &&
      !(excluded && c.attrs.name === "website" && c.tag === "input"));
  };
  dialog.querySelector = () => form;
  const body = el("body");
  const doc = {
    createElement: t => (t === "dialog" ? dialog : el(t)),
    getElementById: (id) => id !== "pp-feedback" ? null : ({ dataset: { context: JSON.stringify({ names: { a: "A" }, endpoint: "https://x/exec", ranges: {} }) } }),
    querySelector: () => null, body,
  };
  const sandbox = {
    document: doc, Option: class {}, sessionStorage: { getItem() { return null; }, setItem() {} },
    crypto: { randomUUID() { if (uuid) return uuid; throw new TypeError("no randomUUID"); } },
    JSON, Object, Math, Array, Number, Error,
  };
  body.append = c => controls.push(c);
  vm.runInNewContext(code, sandbox);
  const honeypot = parsed.find(c => c.attrs.name === "website");
  return { honeypot, styled: form.querySelectorAll("select, input:not([name=website]), textarea, button") };
}

// 1. The honeypot is hidden robustly and never given display:block.
{
  const { honeypot } = run({ uuid: "11111111-1111-4111-8111-111111111111" });
  assert.ok(honeypot, "honeypot input exists");
  assert.ok(honeypot.offscreen, "honeypot is moved off-screen");
  assert.ok("tabindex" in honeypot.attrs && honeypot.attrs.tabindex === "-1");
  assert.equal(honeypot.attrs["aria-hidden"], "true");
  assert.equal(honeypot.attrs.autocomplete, "off");
  assert.ok(honeypot.wrapAriaHidden || honeypot.attrs["aria-hidden"] === "true");
}
// 2. The visible-control styling loop must not touch the honeypot.
{
  const { styled } = run({ uuid: "11111111-1111-4111-8111-111111111111" });
  assert.ok(!styled.some(c => c.attrs.name === "website"), "styling loop skips the honeypot");
  assert.ok(styled.length > 3, "other controls are still styled");
}
// 3. Old browsers without randomUUID still get a token.
{
  const r = run({ uuid: null });
  assert.ok(r.honeypot);
}

// 4. Wording, dialog title and trigger placement (parish pages get a second button above the PDF box).
function placement({ spots = {}, mega = false, missing = false, withWrap = true }) {
  const events = [];
  const mk = (id, cls) => ({
    id, style: {}, dataset: {}, children: [], classList: cls,
    after(n) { events.push(["after", id, n.textContent, !!n.dataset.ppFeedbackTop]); },
    before(n) { events.push(["before", id, n.textContent, !!n.dataset.ppFeedbackTop]); },
    querySelector(sel) { return sel === ".pdf-frame-wrap" && withWrap ? wrap : null; },
  });
  const wrap = mk("wrap");
  const panel = mk("panel-pdf");
  let titleNode = null;
  const dialogEl = {
    style: {}, append() {}, close() {}, showModal() {}, scrollTop: 0,
    querySelector(sel) {
      if (sel === "[data-title]") return (titleNode = { textContent: "" });
      return { elements: new Proxy({}, { get: (t, n) => (t[n] ??= { add() {}, style: {} }) }),
        querySelector: () => ({ style: {} }), querySelectorAll: () => [], append() {}, reset() {} };
    },
  };
  const ctxData = { names: { a: "A" }, endpoint: "https://x/exec", ranges: {}, mega, missing };
  const sb = {
    document: {
      createElement: t => (t === "dialog" ? dialogEl : { style: {}, dataset: {}, tag: t }),
      getElementById: (id) => id === "pp-feedback" ? { dataset: { context: JSON.stringify(ctxData) } } : (spots[id] || null),
      querySelector: sel => (/panel-pdf/.test(sel) ? panel : null), body: { append() {}, style: {} },
    },
    Option: class {}, sessionStorage: { getItem() { return null; }, setItem() {} },
    crypto: { randomUUID: () => "11111111-1111-4111-8111-111111111111" },
    JSON, Object, Math, Array, Number, Error,
  };
  vm.runInNewContext(code, sb);
  return { events, title: titleNode && titleNode.textContent };
}
{
  const r = placement({});
  assert.equal(r.title, "Report a problem with this newsletter");
  assert.deepEqual(r.events, [["after", "panel-pdf", "Report a problem", false],
                              ["before", "wrap", "Report a problem", true]]);
  const noWrap = placement({ withWrap: false });
  assert.deepEqual(noWrap.events[1], ["before", "panel-pdf", "Report a problem", true]);
  const diocese = placement({ mega: true });
  assert.deepEqual(diocese.events, [["after", "panel-pdf", "Report a problem", false]]);
  const missing = placement({ missing: true });
  assert.equal(missing.title, "Help us find this newsletter");
  assert.ok(missing.events.every(e => e[2] === "Help us find this newsletter"));
}
{
  // The page of a parish whose newsletter we never had has a place of its own for the button, in the middle of its words.
  const said = [];
  const spot = {
    after(el) { this.nextElementSibling = el; said.push("after"); },
    remove() { said.push("gone"); },
  };
  const r = placement({ missing: true, spots: { "pp-tell-us": spot } });
  assert.deepEqual(r.events, []);
  assert.deepEqual(said, ["after", "gone"]);
  assert.equal(spot.nextElementSibling.textContent, "Tell us where it is");
  assert.equal(typeof spot.nextElementSibling.onclick, "function");
}
console.log("reader feedback honeypot tests passed");
