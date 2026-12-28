import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const code = name => readFileSync(new URL("../../docs/assets/" + name + ".js", import.meta.url), "utf8");
function setup({dnt = false, mobile = false, cancel = false, referrer = ""} = {}) {
  const events = [], timers = [], captures = [], actions = {};
  const button = {addEventListener(_, fn) { actions.button = fn; }, setAttribute() {}};
  const box = {contains() { return false; }, classList: {remove() {}},querySelector() { return button; }, addEventListener(_, fn) { actions.menu = fn; }};
  const document = {
    title: "Test", referrer, getElementById() { return null; },
    createElement(tag) { return tag === "div" ? box : {}; },
    head: {appendChild() {}}, body: {appendChild() {}},
    addEventListener(kind, fn) { if (kind === "click") captures.push(fn); },
  };
  const navigator = {doNotTrack: dnt ? "1" : "0", userAgent: mobile ? "Mobile" : "Desktop",
    share(args) {
      assert.equal(args.url, "https://example.test/parish/");
      return cancel ? Promise.reject(new Error("cancel")) : Promise.resolve();
    }};
  const location = new URL("https://example.test/parish/?test=1#heading");
  const window = {addEventListener() {}};
  const ctx = vm.createContext({document, navigator, location, window, URL,
    setInterval(fn, ms) { if (ms === 500) timers.push(fn); return 1; }, clearInterval() {}});
  vm.runInContext(code("site-stats"), ctx);
  vm.runInContext(code("share"), ctx);
  const connect = () => { window.goatcounter = {count(e) { events.push(e.path); }}; timers.forEach(fn => fn()); };
  function click(how, inWidget = true) {
    const href = how === "whatsapp" ? "https://wa.me/?text=test" : "mailto:?subject=Test";
    const attrs = {"data-how": how, href};
    const link = {href, textContent: how, getAttribute(name) { return attrs[name]; },
      hasAttribute() { return false; }, lastChild: {},
      closest(selector) { return selector === "#pp-share" ? inWidget : this; }};
    const ev = {target: link};
    captures.forEach(fn => fn(ev));
    if (inWidget) actions.menu(ev);
  }
  return {events, connect, click, openPhone: () => actions.button()};
}
const delayed = setup();
delayed.click("whatsapp");
delayed.click("copy");
assert.deepEqual(delayed.events, []);
delayed.connect();
assert.deepEqual(delayed.events.filter(p => p.startsWith("share/")), ["share/whatsapp", "share/copy-link"]);
delayed.click("whatsapp", false);
assert.equal(delayed.events.at(-2), "share/whatsapp");

for (const options of [{mobile:true}, {mobile:true,cancel:true}, {mobile:true,dnt:true}]) {
  const env = setup(options);
  env.connect();
  env.openPhone();
  await Promise.resolve();
  assert.deepEqual(env.events.filter(p => p.startsWith("share/")), options.cancel || options.dnt ? [] : ["share/phone"]);
}
const privateDesktop = setup({dnt:true});
privateDesktop.connect();
privateDesktop.click("whatsapp");
assert.deepEqual(privateDesktop.events, []);
// "visitor": once, on the first page of a visit only, also when the counter loads late, never with Do Not Track.
for (const [options, sent] of [[{}, 1], [{referrer: "https://www.google.com/"}, 1], [{referrer: "not a url"}, 1],
  [{referrer: "https://example.test/dioceses/raphoe/"}, 0], [{dnt: true}, 0]]) {
  const env = setup(options);
  env.connect();
  env.click("whatsapp");
  assert.equal(env.events.filter(p => p === "visitor").length, sent, JSON.stringify(options));
}
console.log("Share analytics: isolated checks passed");
