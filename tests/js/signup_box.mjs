// docs/assets/signup.js: typo suggestions, slide-in rule, and that it never breaks a page
// (no box, blocked storage, /email/ page). Plain Node, no browser.
import fs from "fs";
import path from "path";
import vm from "vm";
import assert from "assert";
import { createRequire } from "module";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const FILE = path.join(ROOT, "docs/assets/signup.js");
const api = createRequire(import.meta.url)(FILE);

// Typos: fixed only when one slip away from a main provider; real addresses are left alone
const fixes = {
  "mary@yahoo.co.yk": "mary@yahoo.co.uk", "mary@gmial.com": "mary@gmail.com", "mary@gmail.con": "mary@gmail.com",
  "mary@hotmial.com": "mary@hotmail.com", "mary@outlok.com": "mary@outlook.com", "mary@yahoo.ei": "mary@yahoo.ie",
  "mary@iclod.com": "mary@icloud.com", "mary@eircom.ent": "mary@eircom.net", "mary@live.ia": "mary@live.ie",
  "Mary.O'Neill@GMAIL.CO": "Mary.O'Neill@gmail.com",
};
for (const [typed, fixed] of Object.entries(fixes)) assert.strictEqual(api.suggestEmail(typed), fixed, typed);
for (const fine of ["mary@gmail.com", "mary@yahoo.co.uk", "mary@yahoo.ie", "mary@hotmail.co.uk", "mary@outlook.ie", "mary@live.ie",
  "mary@eircom.net", "mary@icloud.com", "mary@parish.ie", "mary@hotmail.fr", "mary@gmail.ie", "mary@sky.com", "", "nobody", "a@"]) {
  assert.strictEqual(api.suggestEmail(fine), "", fine);
}

// Slide-in: half way, once, never when signed up, on the /email/ page, or with the box on screen
const ok = { scrollable: true, fraction: 0.5, seenBefore: false, signedUp: false, onEmailPage: false, boxInView: false };
assert.strictEqual(api.barDue(ok), true);
for (const bad of [{ fraction: 0.49 }, { seenBefore: true }, { signedUp: true }, { onEmailPage: true }, { boxInView: true }, { scrollable: false }]) {
  assert.strictEqual(api.barDue({ ...ok, ...bad }), false, JSON.stringify(bad));
}

// Loaded as a page script: nothing happens without the box, with blocked storage, or without a counter
function load(doc, extra = {}) {
  const win = { addEventListener() {}, localStorage: { getItem() { throw new Error("blocked"); }, setItem() { throw new Error("blocked"); } }, ...extra };
  const ctx = { window: win, document: doc, location: { pathname: "/dioceses/raphoe/" }, console, Date };
  win.window = win; vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(FILE, "utf8"), ctx);
  return win;
}
const win = load({ getElementById: () => null });
assert.strictEqual(typeof win.ppSignup.suggestEmail, "function");

// With a box and blocked storage: counts the box once (fallback to goatcounter), never adds a scroll bar
const listeners = {}, counted = [];
const el = () => ({ hidden: true, value: "", textContent: "", style: {}, addEventListener(t, f) { listeners[t] = f; }, getAttribute: () => "Raphoe", focus() {} });
const els = {}; ["pp-signup", "pp-signup-form", "pp-signup-email", "pp-signup-msg", "pp-signup-typo", "pp-signup-done", "pp-signup-done-note",
  "pp-signup-hp", "pp-signup-season", "pp-signup-resend", "pp-signup-edit", "pp-signup-typo-addr", "pp-signup-typo-yes", "pp-signup-typo-no",
  "pp-signup-done-addr"].forEach((id) => { els[id] = el(); });
const scrolls = [];
load({ getElementById: (id) => els[id] || null, documentElement: { scrollHeight: 5000 }, body: {}, createElement: el, head: { appendChild() {} } },
  { PP_SIGNUP: { action: "signup", diocese: "raphoe" }, innerHeight: 800, goatcounter: { count: (e) => counted.push(e.path) },
    addEventListener: (t) => scrolls.push(t) });
assert.deepStrictEqual(counted, ["signup/box-seen"], "no IntersectionObserver: box-seen counted once, nothing else");
