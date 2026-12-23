// The find box on the Christmas Mass times pages: own parishes first, then the neighbour whose newsletter prints the church,
// and a plain way on when nothing is found or the phone has no signal.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const code = readFileSync(new URL("../../docs/assets/mass-times.js", import.meta.url), "utf8");

function setup({cards, dioceses = false, list = null, hash = "", pathname} = {}) {
  const make = (attrs = {}) => ({
    attrs, children: [], hidden: false, on: {}, own: "",
    getAttribute(n) { return attrs[n] ?? null; },
    appendChild(c) { this.children.push(c); return c; },
    addEventListener(kind, fn) { this.on[kind] = fn; },
    querySelectorAll() { return []; }, querySelector() { return null; },
    set textContent(v) { this.own = v; this.children = []; }, get textContent() { return this.own + this.children.map(c => c.own ?? c.data ?? "").join(""); },
  });
  const box = make(), found = make(), said = make(), rest = make();
  box.value = ""; box.blur = () => {};
  const px = cards.map(c => {
    const el = make({"data-n": c.n, "data-k": c.k, "data-z": c.z});
    el.cloneNode = () => el;
    el.hidden = !!c.over;
    el.querySelectorAll = () => [{getAttribute: () => c.href}];
    return el;
  });
  rest.querySelectorAll = () => px;
  rest.querySelector = sel => dioceses && sel === ".dios" ? {} : null;
  const part = {tagName: "DETAILS", open: false, scrollIntoView() { this.seen = true; }};
  const document = {
    getElementById: id => ({"px-find": box, "px-found": found, "px-said": said, "px-rest": rest, raphoe: part}[id] || null),
    createElement: () => make(), createTextNode: data => ({data}),
  };
  const jobs = [];
  const fetch = () => list ? Promise.resolve({json: () => Promise.resolve(list)}) : Promise.reject(new Error("no signal"));
  const location = {hash, pathname}, window = {addEventListener() {}};
  vm.runInContext(code, vm.createContext({document, window, location, fetch, setTimeout: fn => jobs.push(fn), clearTimeout() {}, Object, String}));
  async function type(text) { box.value = text; box.on.input(); jobs.pop()(); await new Promise(r => setImmediate(r)); await new Promise(r => setImmediate(r)); }
  return {type, found, said, rest, part};
}
const cards = [
  {n: "kinsale", k: "kinsale friary church", z: "riverstick ballygarvan", href: "/kinsale"},
  {n: "ballinhassig", k: "ballinhassig ballygarvan", z: undefined, href: "/ballinhassig"},
];
let page = setup({cards});
await page.type("ballyg");                                     // its own card, not the neighbour's
assert.deepEqual(page.found.children.map(c => c.attrs["data-n"]), ["ballinhassig"]);
await page.type("Riverstick");                                 // no card of its own: the neighbour that prints it
assert.deepEqual(page.found.children.map(c => c.attrs["data-n"]), ["kinsale"]);
assert.equal(page.rest.hidden, true);
assert.equal(page.said.textContent, "1 parish");

await page.type("nowhere");                                    // no signal: still told what to do
assert.equal(page.found.hidden, true);
assert.match(page.said.textContent, /^No parish found by that name here\. Try fewer letters, or search all of Ireland$/);
page = setup({cards, dioceses: true, list: [["Rathowen", "", "/parishes/ardagh/rathowen.html", ""]]});
await page.type("nowhere");
assert.match(page.said.textContent, /choose a diocese below/);
await page.type("rathowen");
assert.match(page.said.textContent, /^No Christmas times found yet\. Open the parish page: Rathowen$/);
await page.type("");
assert.equal(page.rest.hidden, false);

page = setup({cards: [{...cards[0], over: true}, cards[1]], list: [["Rathowen", "", "/parishes/ardagh/rathowen.html", ""]], pathname: "/new-year/cork-and-ross/"});
await page.type("rathowen");                                   // the days after Christmas have pages of their own
assert.match(page.said.textContent, /^No New Year times found yet\. Open the parish page: Rathowen$/);
await page.type("nowhere");
assert.equal(page.said.children.at(-1).href, "/new-year/");
await page.type("kinsale");                                    // its last day is over: nothing to show
assert.equal(page.found.children.length, 0);

assert.equal(setup({cards, hash: "#raphoe"}).part.open, true);  // a link to one diocese opens that part
assert.equal(setup({cards, hash: "#%E0"}).part.open, false);    // a broken link does no harm
console.log("Mass times find box: isolated checks passed");
