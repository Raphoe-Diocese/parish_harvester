// Self-test for Readers.gs (node uploader/apps_script/readers_selftest.js). Sends nothing.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const b64 = (s) => Buffer.from(s, 'utf8').toString('base64');
const ctx = {
  console,
  EMAIL_ADDRESS: 'bulletins@parishpress.ie',
  Utilities: {
    base64Encode: (s) => b64(s),
    Charset: { UTF_8: 'utf8' },
    getUuid: () => '12345678-1234-1234-1234-123456789abc',
  },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/Readers.gs', 'utf8'), ctx);

// Addresses
assert.strictEqual(ctx.cleanEmail_('  Mary@Example.IE '), 'mary@example.ie');
assert.strictEqual(ctx.cleanEmail_('not an email'), '');
assert.strictEqual(ctx.cleanEmail_('a@b'), '');
assert.strictEqual(ctx.cleanEmail_('a,b@c.ie'), '');

// Unsubscribe-by-email subject
assert.strictEqual(ctx.tokenFromUnsubSubject_('unsubscribe 0123456789abcdef0123456789abcdef'), '0123456789abcdef0123456789abcdef');
assert.strictEqual(ctx.tokenFromUnsubSubject_('Re: hello'), '');

// MIME: headers, both parts, UTF-8 subject, one-click headers only when asked
const mime = ctx.buildMime_({
  from: 'Parish Press <bulletins@parishpress.ie>', to: 'mary@example.ie', subject: 'This week’s newsletters – 13/12/2026',
  text: 'Hello', html: '<p>Hello</p>',
  listUnsubscribe: '<mailto:bulletins+unsubscribe@parishpress.ie?subject=unsubscribe%20TOKEN>, <https://x/exec?action=unsub&t=TOKEN>',
});
assert.ok(mime.includes('From: Parish Press <bulletins@parishpress.ie>\r\n'));
assert.ok(mime.includes('Subject: =?UTF-8?B?'), 'non-ASCII subject is encoded');
assert.ok(mime.includes('List-Unsubscribe: <mailto:bulletins+unsubscribe@parishpress.ie'));
assert.ok(mime.includes('List-Unsubscribe-Post: List-Unsubscribe=One-Click'));
assert.ok(mime.includes('Content-Type: text/plain; charset=UTF-8') && mime.includes('Content-Type: text/html; charset=UTF-8'));
const noUnsub = ctx.buildMime_({ from: 'a <b@c.ie>', to: 'd@e.ie', subject: 'Confirm', text: 't', html: 'h', listUnsubscribe: '' });
assert.ok(!noUnsub.includes('List-Unsubscribe'), 'confirmation emails carry no list headers');

// Templates: unsubscribe link with the reader's token, tagged links to the diocese page, no "no hard feelings"
const reader = { email: 'mary@example.ie', diocese: 'raphoe', token: 'tok_ABCDEFGHIJKLMNOPQRSTUV' };
const relaunch = ctx.relaunchEmail_(reader, '13/12/2026');
assert.ok(relaunch.html.includes('https://www.parishpress.ie/email/#unsub=tok_ABCDEFGHIJKLMNOPQRSTUV'));
assert.ok(relaunch.html.includes('https://www.parishpress.ie/dioceses/raphoe/?utm_source=email&amp;utm_campaign=raphoe-relaunch'));
assert.ok(relaunch.text.includes('Sunday 13/12/2026'));
assert.ok(relaunch.html.includes('CC BY-SA 4.0'), 'photo credit present');
assert.ok(!/hard feelings/i.test(relaunch.text + relaunch.html));
const weekly = ctx.weeklyEmail_(reader, '13/12/2026');
assert.ok(weekly.subject.includes('13/12/2026'));
assert.ok(weekly.html.includes('utm_campaign=raphoe-2026-12-13'));
assert.ok(weekly.html.includes('upload.wikimedia.org') && weekly.html.includes('CC BY-SA 4.0'), 'weekly email shows the cathedral with its credit');
const confirm = ctx.confirmEmail_(reader);
assert.ok(confirm.transactional && confirm.html.includes('/email/#confirm=tok_'));
assert.ok(!confirm.html.includes('#unsub='));

console.log('Readers self-test: all passed');
