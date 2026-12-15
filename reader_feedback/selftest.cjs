const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const crypto = require("node:crypto");
const triggers = [];
const trigger = {timeBased:()=>trigger,everyWeeks:()=>trigger,onWeekDay:()=>trigger,atHour:()=>trigger,
  create:()=>triggers.push("purgeOld")};
const ctx = {
  Utilities:{DigestAlgorithm:{SHA_256:"sha256"},
    computeDigest:(a,s)=>[...crypto.createHash(a).update(s).digest()].map(b=>b>127?b-256:b),
    base64Encode:b=>Buffer.from(b.map(x=>x&255)).toString("base64")},
  ScriptApp:{WeekDay:{MONDAY:1},newTrigger:()=>trigger,
    getProjectTriggers:()=>triggers.map(h=>({getHandlerFunction:()=>h}))},
  PropertiesService:{getScriptProperties:()=>({setProperty(){},getProperty:()=>"id"})},
  SpreadsheetApp:{getActiveSpreadsheet:()=>book,openById:()=>book},
};
const formats = [], headers = [];
const inbox = {data:[["Received"]],appendRow(r){this.data.push(r)},setFrozenRows(){},
  getRange:a=>({setNumberFormat:f=>formats.push([a,f]),setValues:v=>headers.push(v[0]),getValues:()=>inbox.data.map(r=>[r[0]])}),
  getLastRow(){return this.data.length},deleteRow(n){this.data.splice(n-1,1)},
  getDataRange:()=>({getValues:()=>inbox.data})};
const summarySheet = {clearContents(){},getRange:()=>({setValues(){}}),setFrozenRows(){}};
let made = false;
const book = {getId:()=>"id",getSheetByName:n=>n==="Inbox"?(made?inbox:null):n==="Summary"?summarySheet:null,
  insertSheet:n=>n==="Inbox"?(made=true,inbox):summarySheet};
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
cache.set("tok:" + ctx.digest(p.token),"10");
assert.match(send({kind:"event"}),/Too many/);

// Cache keys are hashed, so they stay far below the 250-character limit.
{
  const keys = [];
  const c = new Map(); c.put = (k,v)=>{keys.push(k);c.set(k,v)};
  ctx.saveFeedback({...p,folder:"a".repeat(119),parish:"b".repeat(119),token:"3".repeat(36)},{appendRow(){}},c);
  assert.ok(keys.length === 3 && keys.every(k => k.length < 100));
}
// The global limit is a fixed per-minute window; a write does not extend it.
{
  const c = new Map(); const ttl = {}; c.put = (k,v,s)=>{c.set(k,v);ttl[k]=s};
  ctx.saveFeedback({...p,token:"4".repeat(36)},{appendRow(){}},c);
  const minute = [...c.keys()].find(k => k.startsWith("min:"));
  assert.ok(minute.endsWith(String(Math.floor(Date.now()/60000))));
  c.set(minute,"120");
  assert.match(ctx.saveFeedback({...p,token:"5".repeat(36)},{appendRow(){}},c),/Too many/);
  assert.ok(!c.has("total"));
}
// initialise installs one weekly purge trigger only, and formats B:E as text.
ctx.initialise(); ctx.initialise();
assert.equal(triggers.length,1);
assert.ok(formats.some(([a,f]) => a === "B:E" && f === "@"));
// purgeOld removes rows older than RETENTION_DAYS and keeps recent ones.
assert.match(fs.readFileSync(__dirname + "/Feedback.gs","utf8"),/const RETENTION_DAYS = 365;/);
inbox.data = [["Received"],[new Date(Date.now()-400*86400000),"old"],[new Date(),"new"]];
ctx.purgeOld();
assert.equal(inbox.data.length,2);
assert.equal(inbox.data[1][1],"new");

// Reader form v2: the first 13 columns are unchanged; new optional fields land in new columns after them.
{
  const out = [], c = new Map(); c.put = c.set;
  const save = edits => ctx.saveFeedback({...p, token: "6".repeat(36), ...edits}, {appendRow: r => out.push(r)}, c);
  assert.match(save({}), /recorded/);
  assert.equal(out[0].length, 18);
  assert.equal(out[0].slice(13, 16).join("|"), "||");
  assert.equal(out[0][16], "");
  assert.equal(out[0][17], "");
  assert.match(save({token: "7".repeat(36), pageurl: "https://www.parishpress.ie/parishes/raphoe/ardara.html", email: "a@b.ie"}), /recorded/);
  assert.equal(out[1][16], "https://www.parishpress.ie/parishes/raphoe/ardara.html");
  assert.equal(out[1][17], "'a@b.ie");
  for (const bad of [{email: "not-an-email"}, {email: "=1+1@x.ie\n"}, {pageurl: "javascript:alert(1)"}, {pageurl: "http://x.ie/"}]) {
    assert.match(save({token: "8".repeat(36), ...bad}), /check/);
  }
  assert.equal(out.length, 2);
  assert.equal(headers.at(-1).slice(13).join("|"), "Resolution|Resolved by|Resolved on|Page URL|Reply email");
  assert.equal(headers.at(-1)[12], "Resolved");
}
console.log("reader feedback script v2 tests passed");
