const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const ctx = {};
vm.runInNewContext(fs.readFileSync(__dirname + "/Feedback.gs","utf8"),ctx);
const p = {folder:"raphoe",parish:"ardara",week:"2026-12-13",edition:"a".repeat(20),
  kind:"source",source:"Facebook",frequency:"Weekly",note:"=1+1",view:"text",
  token:"1".repeat(36),link:"https://example.org/"};
const rows = [], cache = new Map();
cache.put = cache.set;
const send = edits => ctx.saveFeedback({...p,...edits},{appendRow:r=>rows.push(r)},cache);
assert.match(send({}),/recorded/);
assert.match(send({}),/already/);
assert.equal(rows[0][11],"'=1+1");
for (const edits of [{website:"spam"},{link:"javascript:alert(1)"},{source:"=cmd"},{folder:"../foo"}]) {
  assert.match(send(edits),/check/);
}
send({token:"2".repeat(36)});
send({kind:"parish"});
send({week:"2026-12-20"});
const summary = ctx.aggregate(rows);
assert.equal(summary.length,3);
assert.equal(summary[0][0],"2026-12-20");
assert.equal(summary[1][4],"parish");
assert.equal(summary[2][5],2);
assert.ok(!JSON.stringify(summary).includes("example.org"));
rows[0][12] = true;
assert.equal(ctx.aggregate(rows)[2][5],1);
cache.set(p.token,"10");
assert.match(send({kind:"event"}),/Too many/);
