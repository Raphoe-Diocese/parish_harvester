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


// ── 16/12/2026: parish sign-ups, new confirm subjects, ONE reminder, parish first ──
const plain = (x) => JSON.parse(JSON.stringify(x));
assert.deepStrictEqual(plain(ctx.READER_HEADERS.slice(0, 9)), ['Email', 'Diocese', 'Status', 'Token', 'Added', 'Confirmed', 'Unsubscribed', 'Source', 'Last sent']);
assert.deepStrictEqual(plain(ctx.READER_HEADERS.slice(9)), ['Parish', 'Reminded', 'Parish page'], 'new columns only after Last sent');

// Parish from the page: odd values mean no parish; the name can never carry a link or markup
assert.deepStrictEqual(JSON.parse(JSON.stringify(ctx.cleanParish_('raphoe/annagryparish', 'Annagry'))), { name: 'Annagry', page: 'raphoe/annagryparish' });
assert.strictEqual(ctx.cleanParish_('../../etc/passwd', 'X'), null);
assert.strictEqual(ctx.cleanParish_('raphoe/annagryparish', ''), null);
assert.strictEqual(ctx.cleanParish_('', 'Annagry'), null);
assert.strictEqual(ctx.cleanParish_('raphoe/annagryparish', '<b>Visit http://evil.example/x</b>').name, 'bVisit httpevilexamplexb');
assert.strictEqual(ctx.cleanParish_('raphoe/ardara', 'Ard an Rátha').name, 'Ard an Rátha');

// Confirm email names the parish, or the diocese when there is none
const pr = { email: 'mary@example.ie', diocese: 'raphoe', token: 'tok_ABCDEFGHIJKLMNOPQRSTUV', parish: 'Annagry', parishPage: 'raphoe/annagryparish' };
assert.strictEqual(ctx.confirmEmail_(pr).subject, 'Please confirm: Annagry parish newsletters by email');
assert.strictEqual(ctx.confirmEmail_(reader).subject, 'Please confirm: Raphoe parish newsletters by email');
assert.ok(ctx.confirmEmail_(pr).text.includes('with Annagry first') && ctx.confirmEmail_(pr).text.includes('nothing more will be sent'));
const rem = ctx.confirmEmail_(pr, true), rem2 = ctx.confirmEmail_(reader, true);
assert.strictEqual(rem.subject, 'Reminder: please confirm your Annagry parish newsletters email');
assert.strictEqual(rem2.subject, 'Reminder: please confirm your Raphoe parish newsletters email');
assert.ok(rem.text.includes('nothing more will be sent') && rem.html.includes('nothing more will be sent'), 'reminder still says that ignoring it stops everything');
assert.ok(rem.text.startsWith('Recently you asked') && rem.html.includes('Recently you asked') && !/few days ago/.test(rem.text + rem.html), 'reminder wording');
assert.ok(rem.text.includes('only reminder') && rem.transactional && rem.html.includes('/email/#confirm=tok_') && !rem.html.includes('#unsub='));

// Weekly email: the reader's own parish first (text and html), nothing extra without a parish
const wp = ctx.weeklyEmail_(pr, '13/12/2026');
assert.ok(wp.text.startsWith('Annagry newsletter: https://www.parishpress.ie/parishes/raphoe/annagryparish.html?utm_source=email&utm_campaign=raphoe-2026-12-13'));
assert.ok(wp.html.indexOf('annagryparish.html') > 0 && wp.html.indexOf('annagryparish.html') < wp.html.indexOf('/dioceses/raphoe/'));
assert.ok(!weekly.text.includes('/parishes/'), 'no parish, no parish line');
assert.ok(ctx.weeklyEmail_({ ...pr, parishPage: '../x' }, '13/12/2026').text.indexOf('/parishes/') < 0, 'a bad stored page is ignored');

// Who gets the ONE reminder: pending + website sign-up + never reminded + 24 hours to 14 days old
const NOW = Date.UTC(2026, 11, 15, 12, 0);
const base = { status: 'pending', source: 'website sign-up', reminded: '', added: '14/12/2026 09:00' };
assert.strictEqual(ctx.parseAdded_('14/12/2026 09:00'), Date.UTC(2026, 11, 14, 9, 0));
assert.strictEqual(ctx.parseAdded_(new Date(NOW)), NOW);
assert.strictEqual(ctx.parseAdded_('junk'), 0);
assert.strictEqual(ctx.reminderDue_(base, NOW), true);
assert.strictEqual(ctx.reminderDue_({ ...base, added: '15/12/2026 09:00' }, NOW), false, 'under 24 hours');
assert.strictEqual(ctx.reminderDue_({ ...base, added: '08/12/2026 09:00' }, NOW), true, '7 days old is still in the 14-day window');
assert.strictEqual(ctx.reminderDue_({ ...base, added: '01/12/2026 09:00' }, NOW), false, 'older than 14 days');
assert.strictEqual(ctx.reminderDue_({ ...base, reminded: '15/12/2026 11:00' }, NOW), false, 'never a second reminder');
for (const st of ['active', 'unsubscribed', 'bounced']) assert.strictEqual(ctx.reminderDue_({ ...base, status: st }, NOW), false, st);
assert.strictEqual(ctx.reminderDue_({ ...base, source: 'MailerLite list (2026)' }, NOW), false, 'imported readers');
assert.strictEqual(ctx.reminderDue_({ ...base, added: '' }, NOW), false);

// A tiny fake sheet: sign-up stores the parish, reminder goes out once and is stamped
function fakeBook(rows) {
  const data = [ctx.READER_HEADERS.slice()].concat(rows);
  const tab = {
    getDataRange: () => ({ getValues: () => data.map((r) => r.slice()) }),
    getRange: (r, c) => ({ setValue: (v) => { while (data[r - 1].length < c) data[r - 1].push(''); data[r - 1][c - 1] = v; return { setFontWeight() {} }; } }),
    appendRow: (r) => { data.push(r); },
  };
  return { data, book: { getSheetByName: (n) => (n === 'Readers' ? tab : { appendRow() {} }) } };
}
const props = {};
ctx.PropertiesService = { getScriptProperties: () => ({ getProperty: (k) => props[k] || null, setProperty: (k, v) => { props[k] = v; } }) };
ctx.Utilities.formatDate = () => '15/12/2026 12:00';
ctx.json_ = (o) => o;
ctx.fail_ = (code, message) => ({ status: 'error', code, message });
ctx.signupAllowed_ = () => true;
const mails = [];
ctx.sendOne_ = (r, msg) => { mails.push({ to: r.email, subject: msg.subject }); };
const fb = fakeBook([['new@example.ie', 'raphoe', 'pending', 'tok_AAAAAAAAAAAAAAAAAAAAAA', '14/12/2026 09:00', '', '', 'website sign-up', '', 'Annagry', '', 'raphoe/annagryparish'],
  ['done@example.ie', 'raphoe', 'pending', 'tok_BBBBBBBBBBBBBBBBBBBBBB', '14/12/2026 09:00', '', '', 'website sign-up', '', '', '15/12/2026 01:00'],
  ['live@example.ie', 'raphoe', 'active', 'tok_CCCCCCCCCCCCCCCCCCCCCC', '14/12/2026 09:00', '15/12/2026 09:00', '', 'website sign-up', ''],
  ['old@example.ie', 'raphoe', 'pending', 'tok_DDDDDDDDDDDDDDDDDDDDDD', '14/12/2026 09:00', '', '', 'MailerLite list (2026)', '']]);
ctx.sentToday_ = () => 0;
ctx.log_ = () => {};
// run on a clock where the first row is 27 hours old
const RealDate = Date; ctx.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : [NOW + 3 * 3600000])); } static now() { return NOW + 3 * 3600000; } };
ctx.sendReminders_(fb.book);
ctx.sendReminders_(fb.book);
assert.deepStrictEqual(mails, [{ to: 'new@example.ie', subject: 'Reminder: please confirm your Annagry parish newsletters email' }], 'one reminder, once, to the right row only');
assert.ok(fb.data[1][10], 'Reminded is stamped');
props.READER_REMINDERS = 'off'; fb.data[1][10] = '';
ctx.sendReminders_(fb.book);
assert.strictEqual(mails.length, 1, 'switch off stops reminders');
delete props.READER_REMINDERS;

// Sign-up from a parish page: parish saved after Last sent, confirm email names it; diocese-only still works
const fs2 = fakeBook([]);
ctx.readersBook_ = () => fs2.book;
mails.length = 0;
let res = ctx.readerSignup_({ email: 'Kate@Example.ie', diocese: 'raphoe', parish: 'raphoe/ardara', parish_name: 'Ardara', hp: '' });
assert.strictEqual(res.result, 'check_email');
assert.deepStrictEqual(plain(fs2.data[1].slice(0, 3)), ['kate@example.ie', 'raphoe', 'pending']);
assert.strictEqual(fs2.data[1][7], 'website sign-up'); assert.strictEqual(fs2.data[1][9], 'Ardara'); assert.strictEqual(fs2.data[1][11], 'raphoe/ardara');
assert.strictEqual(mails[0].subject, 'Please confirm: Ardara parish newsletters by email');
res = ctx.readerSignup_({ email: 'joe@example.ie', diocese: 'raphoe', hp: '' });
assert.strictEqual(res.result, 'check_email'); assert.strictEqual(fs2.data[2].length, 12); assert.strictEqual(fs2.data[2][9], '');
assert.strictEqual(mails[1].subject, 'Please confirm: Raphoe parish newsletters by email');
ctx.signupAllowed_ = () => false;                       // asked again inside 10 minutes
assert.strictEqual(ctx.readerSignup_({ email: 'kate@example.ie', diocese: 'raphoe', hp: '' }).result, 'pending');
assert.strictEqual(mails.length, 2, 'no second email inside 10 minutes');
assert.strictEqual(ctx.readerSignup_({ email: 'nobody@example.ie', diocese: 'raphoe', hp: '' }).code, 'rate_limit');

// ── sendReminders_ itself: stamp before send, never twice, cap, off switch, only the right rows ──
{
  const row = (email, st, src, reminded) => [email, 'raphoe', st, 'tok_' + email.slice(0, 1).repeat(22), '14/12/2026 09:00', '', '', src, '', '', reminded || ''];
  const W = 'website sign-up';
  const mk = () => fakeBook([row('a@x.ie', 'pending', W), row('b@x.ie', 'pending', W), row('c@x.ie', 'pending', W),
    row('act@x.ie', 'active', W), row('uns@x.ie', 'unsubscribed', W), row('bnc@x.ie', 'bounced', W), row('ml@x.ie', 'pending', 'MailerLite list (2026)')]);
  const sent = [];
  const stampedAtSend = [];
  let holder = null;
  ctx.sendOne_ = (r, msg) => { stampedAtSend.push(!!holder.data[r.row - 1][10]); sent.push(r.email); };
  const untouched = (f) => JSON.stringify(f.data.slice(4));   // active, unsubscribed, bounced, MailerLite rows

  // normal run: three pending rows, each stamped BEFORE its send; a second run sends nothing
  let f = mk(); holder = f; const before = untouched(f);
  ctx.sendReminders_(f.book);
  assert.deepStrictEqual(sent, ['a@x.ie', 'b@x.ie', 'c@x.ie']);
  assert.deepStrictEqual(stampedAtSend, [true, true, true], 'stamped before sending');
  ctx.sendReminders_(f.book); ctx.sendReminders_(f.book);
  assert.strictEqual(sent.length, 3, 'never sends twice');
  assert.strictEqual(untouched(f), before, 'active, unsubscribed, bounced and MailerLite rows are never touched');

  // a failed send is still stamped, so it is not retried
  sent.length = 0; f = mk(); holder = f;
  ctx.sendOne_ = (r) => { throw new Error('boom'); };
  ctx.sendReminders_(f.book); ctx.sendReminders_(f.book);
  assert.ok(f.data[1][10] && f.data[2][10] && f.data[3][10], 'failures are stamped');
  let attempts = 0; ctx.sendOne_ = () => { attempts++; };
  ctx.sendReminders_(f.book);
  assert.strictEqual(attempts, 0, 'a failed reminder is never retried');

  // per-run cap
  sent.length = 0; stampedAtSend.length = 0; f = mk(); holder = f;
  ctx.sendOne_ = (r) => { sent.push(r.email); };
  const cap = ctx.REMINDERS_PER_RUN; ctx.REMINDERS_PER_RUN = 2;
  ctx.sendReminders_(f.book);
  assert.deepStrictEqual(sent, ['a@x.ie', 'b@x.ie'], 'cap of 2 per run');
  assert.ok(!f.data[3][10], 'row over the cap is left for the next run');
  ctx.sendReminders_(f.book);
  assert.deepStrictEqual(sent, ['a@x.ie', 'b@x.ie', 'c@x.ie'], 'next run picks up the rest, once');
  ctx.REMINDERS_PER_RUN = cap;

  // off switch: nothing sent, nothing stamped
  sent.length = 0; f = mk(); holder = f; const snap = JSON.stringify(f.data);
  props.READER_REMINDERS = 'off';
  ctx.sendReminders_(f.book);
  assert.strictEqual(sent.length, 0); assert.strictEqual(JSON.stringify(f.data), snap, 'off: no stamps either');
  delete props.READER_REMINDERS;
}

// ── readerSignup_ parish backfill: fills a missing parish, never overwrites one, same row (no duplicate) ──
{
  const rowOf = (email, st, parish, page) => [email, 'raphoe', st, 'tok_' + email.slice(0, 1).repeat(22), '14/12/2026 09:00', '', '', 'website sign-up', '', parish, '', page];
  const f = fakeBook([rowOf('old@x.ie', 'pending', '', ''), rowOf('has@x.ie', 'pending', 'Ardara', 'raphoe/ardara'), rowOf('live@x.ie', 'active', '', '')]);
  ctx.readersBook_ = () => f.book; ctx.signupAllowed_ = () => true;
  const m = []; ctx.sendOne_ = (r, msg) => m.push(r.email);
  ctx.readerSignup_({ email: 'old@x.ie', diocese: 'raphoe', parish: 'raphoe/annagryparish', parish_name: 'Annagry', hp: '' });
  assert.strictEqual(f.data[1][9], 'Annagry'); assert.strictEqual(f.data[1][11], 'raphoe/annagryparish'); assert.strictEqual(f.data.length, 4, 'no duplicate row');
  ctx.readerSignup_({ email: 'has@x.ie', diocese: 'raphoe', parish: 'raphoe/annagryparish', parish_name: 'Annagry', hp: '' });
  assert.strictEqual(f.data[2][9], 'Ardara'); assert.strictEqual(f.data[2][11], 'raphoe/ardara', 'an existing parish is never overwritten');
  const r = ctx.readerSignup_({ email: 'live@x.ie', diocese: 'raphoe', parish: 'raphoe/annagryparish', parish_name: 'Annagry', hp: '' });
  assert.strictEqual(r.result, 'already'); assert.strictEqual(f.data[3][9], 'Annagry', 'active reader also gets the parish filled in');
  assert.strictEqual(m.filter((e) => e === 'live@x.ie').length, 0, 'no email to an active reader');
}

console.log('Readers self-test: all passed');
