import assert from "node:assert";
import fs from "node:fs";
import vm from "node:vm";

const content = fs.readFileSync(new URL("../../extension/content.js", import.meta.url), "utf8");
const start = content.indexOf("  const _invokeSendAndTest = ");
const end = content.indexOf("\n  };", start) + "\n  };".length;
const overlay = content.match(/pushBtn\.addEventListener\("click", \(event\) => \{\n\s*if \(event\.isTrusted\) _invokeSendAndTest\(sendAndTest\);\n\s*\}\);/);
const runtime = content.slice(
  content.indexOf('if (message.type === "ph_send_and_test")'),
  content.indexOf('if (message.type === "push_recipe_followup")')
);
assert.ok(start >= 0 && end > start && overlay);
assert.match(runtime, /_sendAndTestByToolbar\.get\(bar\)/);
assert.doesNotMatch(runtime, /\.click\(/);
let handler, calls = 0;
const button = {
  isConnected: true,
  disabled: false,
  addEventListener(_type, callback) { handler = callback; },
};
const context = {
  pushBtn: button,
  sendAndTest: { button, run: () => { calls += 1; } },
};
vm.createContext(context);
vm.runInContext(content.slice(start, end) + "\n" + overlay[0], context);
handler({ isTrusted: false });
assert.strictEqual(calls, 0, "page-generated click must not send a recipe");
handler({ isTrusted: true });
assert.strictEqual(calls, 1, "operator click still runs Send & test");
assert.strictEqual(vm.runInContext("_invokeSendAndTest(sendAndTest)", context), true);
assert.strictEqual(calls, 2, "extension-runtime path can call the same action");
button.isConnected = false;
assert.strictEqual(vm.runInContext("_invokeSendAndTest(sendAndTest)", context), false);
assert.strictEqual(calls, 2, "stale toolbar cannot send a recipe");
