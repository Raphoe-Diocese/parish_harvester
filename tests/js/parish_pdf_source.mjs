import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(new URL("../../docs/assets/parish-pdf-source.js", import.meta.url), "utf8");
// Exercise the actual private matcher, without initializing the PDF viewer or DOM.
const probe = source.replace("  async function geometry(", "  globalThis.matchPdf = find; return;\n  async function geometry(");
const node = { prepend() {}, setAttribute() {} };
const sandbox = { document: { getElementById: () => node, querySelector: () => node, createElement: () => node } };
vm.runInNewContext(probe, sandbox);
assert.equal(typeof sandbox.matchPdf, "function");

const sample = (pages) => ({
  numPages: pages.length,
  getPage: async (number) => ({
    pageNumber: number,
    getTextContent: async () => ({ items: pages[number - 1].map((str) => ({ str })) }),
  }),
});
const wanted = ["6", "pm"];
const context = ["st", "peter", "church", "6", "pm"];
const active = () => true;
const pdf = sample([["St Joseph Church", "6 pm"], ["St Peter Church", "6 pm"]]);
assert.equal(await sandbox.matchPdf(pdf, wanted, [], active), null);
const found = await sandbox.matchPdf(pdf, wanted, context, active);
assert.equal(found.page.pageNumber, 2);
assert.equal(found.hit.length, 2);
assert.equal(found.hit[0].index, 1);
assert.equal(await sandbox.matchPdf(sample([["St Peter Church 6 pm"], ["St Peter Church 6 pm"]]), wanted, context, active), null);
assert.equal(await sandbox.matchPdf(pdf, wanted, ["wrong", "church", "6", "pm"], active), null);
assert.equal(await sandbox.matchPdf(pdf, wanted, context, () => false), null);
