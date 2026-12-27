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
assert.deepStrictEqual(plain(ctx.READER_HEADERS.slice(9)), ['Parish', 'Reminded', 'Parish page', 'Parish week sent'], 'new columns only after Last sent');

// Parish from the page: odd values mean no parish; the name can never carry a link or markup
assert.deepStrictEqual(JSON.parse(JSON.stringify(ctx.cleanParish_('raphoe/annagryparish', 'Annagry'))), { name: 'Annagry', page: 'raphoe/annagryparish' });
assert.strictEqual(ctx.cleanParish_('../../etc/passwd', 'X'), null);
assert.strictEqual(ctx.cleanParish_('raphoe/annagryparish', ''), null);
assert.strictEqual(ctx.cleanParish_('', 'Annagry'), null);
assert.strictEqual(ctx.cleanParish_('raphoe/annagryparish', '<b>Visit http://evil.example/x</b>').name, 'bVisit httpevilexamplexb');
assert.strictEqual(ctx.cleanParish_('raphoe/ardara', 'Ard an Rátha').name, 'Ard an Rátha');

// Confirm email names the parish, or the diocese when there is none
const pr = { email: 'mary@example.ie', diocese: 'raphoe', token: 'tok_ABCDEFGHIJKLMNOPQRSTUV', parish: 'Annagry', parishPage: 'raphoe/annagryparish' };
assert.strictEqual(ctx.confirmEmail_(pr).subject, 'Please confirm: Annagry newsletter by email');
assert.strictEqual(ctx.confirmEmail_(reader).subject, 'Please confirm: Raphoe parish newsletters by email');
assert.ok(ctx.confirmEmail_(pr).text.includes('Annagry\'s newsletter by email every Sunday') && !ctx.confirmEmail_(pr).text.includes('first') && ctx.confirmEmail_(pr).text.includes('nothing more will be sent'));
const rem = ctx.confirmEmail_(pr, true), rem2 = ctx.confirmEmail_(reader, true);
assert.strictEqual(rem.subject, 'Reminder: please confirm your Annagry newsletter by email');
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
assert.deepStrictEqual(mails, [{ to: 'new@example.ie', subject: 'Reminder: please confirm your Annagry newsletter by email' }], 'one reminder, once, to the right row only');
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
assert.strictEqual(mails[0].subject, 'Please confirm: Ardara newsletter by email');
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

// ── 15/12/2026: parish readers get ONLY their parish's newsletter, whenever it is available ──
{
  // a real Irish-time clock for this block (Irish time is UTC in winter)
  const irish = (d, tz, pat) => {
    const p = {}; new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short' })
      .formatToParts(d).forEach((x) => { p[x.type] = x.value; });
    if (pat === 'u') return String({ Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[p.weekday]);
    if (pat === 'dd/MM/yyyy') return p.day + '/' + p.month + '/' + p.year;
    if (pat === 'dd/MM/yyyy HH:mm') return p.day + '/' + p.month + '/' + p.year + ' ' + p.hour + ':' + p.minute;
    if (pat === 'H') return String(Number(p.hour));
    return d.toISOString();
  };
  const savedFormat = ctx.Utilities.formatDate, savedDate = ctx.Date, savedSend = ctx.sendOne_, savedBook = ctx.readersBook_;
  ctx.Date = RealDate; ctx.Utilities.formatDate = irish;
  const store = { READER_SENDING: 'on' };
  ctx.PropertiesService = { getScriptProperties: () => ({ getProperty: (k) => store[k] || null, setProperty: (k, v) => { store[k] = v; }, deleteProperty: (k) => { delete store[k]; } }) };
  assert.strictEqual(ctx.parishWeekSunday_(new RealDate(Date.UTC(2026, 11, 20, 18, 0))), '20/12/2026', 'Sunday evening: this Sunday');
  assert.strictEqual(ctx.parishWeekSunday_(new RealDate(Date.UTC(2026, 11, 22, 9, 0))), '20/12/2026', 'Tuesday: last Sunday');
  assert.strictEqual(ctx.parishWeekSunday_(new RealDate(Date.UTC(2026, 11, 27, 17, 59))), '20/12/2026', 'next Sunday before 18:00 is still the old week');
  assert.strictEqual(ctx.parishWeekSunday_(new RealDate(Date.UTC(2026, 11, 27, 18, 0))), '27/12/2026');

  // the site's own "this week" line, pure test of the page
  const pageHtml = (date, pdf) => '<p class="meta">This week&#x27;s bulletin for Annagry — ' + date + '. Also in the Raphoe Diocese newsletters.</p>' + (pdf ? '<a href="annagryparish.pdf">Download (PDF)</a>' : '');
  const stale = '<p class="stale-note">This is the newsletter from 13/12/2026 — this week&#x27;s isn&#x27;t online yet</p><p class="meta">This is the newsletter from 13/12/2026 — this week&#x27;s isn&#x27;t online yet.</p>';
  assert.deepStrictEqual(plain(ctx.parishPageInfo_(pageHtml('20/12/2026', true), 'raphoe/annagryparish', '20/12/2026')), { available: true, pdf: 'https://www.parishpress.ie/parishes/raphoe/annagryparish.pdf' });
  assert.deepStrictEqual(plain(ctx.parishPageInfo_(pageHtml('20/12/2026', false), 'raphoe/annagryparish', '20/12/2026')), { available: true, pdf: '' });
  assert.strictEqual(ctx.parishPageInfo_(pageHtml('13/12/2026', true), 'raphoe/annagryparish', '20/12/2026').available, false, 'last week\'s page');
  assert.strictEqual(ctx.parishPageInfo_(stale, 'raphoe/annagryparish', '13/12/2026').available, false, 'stale banner');
  assert.strictEqual(ctx.parishPageInfo_('<p class="meta">There is no bulletin for this Sunday.</p>', 'raphoe/annagryparish', '20/12/2026').available, false);

  // the email itself: parish-only, one link, PDF if there, unsubscribe line
  const tokP = 'tok_PPPPPPPPPPPPPPPPPPPPPP';
  const prd = { email: 'p@example.ie', diocese: 'raphoe', token: tokP, parish: 'Annagry', parishPage: 'raphoe/annagryparish' };
  const pe = ctx.parishEmail_(prd, '20/12/2026', { available: true, pdf: 'https://www.parishpress.ie/parishes/raphoe/annagryparish.pdf' });
  assert.strictEqual(pe.subject, 'Annagry parish newsletter – 20/12/2026');
  assert.ok(!pe.transactional, 'carries the List-Unsubscribe headers');
  for (const body of [pe.text, pe.html]) {
    assert.ok(body.includes('https://www.parishpress.ie/parishes/raphoe/annagryparish.html?utm_source=email'));
    assert.ok(body.includes('annagryparish.pdf'));
    assert.ok(body.includes('https://www.parishpress.ie/email/#unsub=' + tokP), 'unsubscribe link with the reader\'s token');
    assert.ok(!body.includes('/dioceses/'), 'no diocese link');
  }
  assert.ok(pe.text.includes('Unsubscribe: ') && pe.html.includes('>Unsubscribe</a>'));
  assert.ok(!ctx.parishEmail_(prd, '20/12/2026', { available: true, pdf: '' }).text.includes('.pdf'), 'no PDF link when the page has none');

  // the weekly job
  const W = 'website sign-up';
  const mkRows = () => fakeBook([
    ['par@x.ie', 'raphoe', 'active', 'tok_1AAAAAAAAAAAAAAAAAAAAA', '10/12/2026 09:00', '', '', W, '', 'Annagry', '', 'raphoe/annagryparish'],
    ['dio@x.ie', 'raphoe', 'active', 'tok_2AAAAAAAAAAAAAAAAAAAAA', '10/12/2026 09:00', '', '', 'MailerLite list (2026)', ''],
    ['pen@x.ie', 'raphoe', 'pending', 'tok_3AAAAAAAAAAAAAAAAAAAAA', '10/12/2026 09:00', '', '', W, '', 'Annagry', '', 'raphoe/annagryparish'],
    ['bad@x.ie', 'raphoe', 'active', 'tok_4AAAAAAAAAAAAAAAAAAAAA', '10/12/2026 09:00', '', '', W, '', 'Annagry', '', '../x'],
    ['got@x.ie', 'raphoe', 'active', 'tok_5AAAAAAAAAAAAAAAAAAAAA', '10/12/2026 09:00', '', '', W, '20/12/2026 17:05', 'Annagry', '', 'raphoe/annagryparish'],
  ]);
  const sentMail = [];
  ctx.sendOne_ = (r, msg) => { sentMail.push({ to: r.email, subject: msg.subject }); };
  ctx.sentToday_ = () => 0; ctx.log_ = () => {};
  let shows = '13/12/2026';          // what the live parish page says, per test step
  let fetches = 0;
  ctx.parishAvailability_ = (page, sunday) => { fetches++; return ctx.parishPageInfo_(pageHtml(shows, true), page, sunday); };
  let cacheNow = 0, cacheStore = {};
  ctx.CacheService = { getScriptCache: () => ({ get: (k) => (cacheStore[k] && cacheStore[k].exp > cacheNow ? cacheStore[k].v : null), put: (k, v, ttl) => { cacheStore[k] = { v, exp: cacheNow + ttl * 1000 }; } }) };
  const at = (y, m, d, h, mi) => { const t = new RealDate(Date.UTC(y, m - 1, d, h, mi || 0)); cacheNow = t.getTime(); return t; };
  // The job's own "now" follows the made-up clock too, or these checks change with the day they are run.
  ctx.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : [cacheNow || RealDate.now()])); } static now() { return cacheNow || RealDate.now(); } };
  const f = mkRows();

  // Sunday evening, page still last week's: nothing sent, nothing stamped
  ctx.sendParishNewsletters_(f.book, at(2026, 12, 20, 18)); ctx.sendParishNewsletters_(f.book, at(2026, 12, 20, 21, 45));
  assert.strictEqual(sentMail.length, 0, 'not available on Sunday: nothing');
  assert.ok(!f.data[1][12], 'and not stamped, so it can still go');
  // Monday: the page now shows this week's: ONE email to the parish reader only
  shows = '20/12/2026';
  ctx.sendParishNewsletters_(f.book, at(2026, 12, 21, 10, 15));
  assert.deepStrictEqual(sentMail, [{ to: 'par@x.ie', subject: 'Annagry parish newsletter – 20/12/2026' }], 'becomes available Monday: one email, to the parish reader only');
  assert.strictEqual(f.data[1][12], '20/12/2026'); assert.ok(f.data[1][8], 'Last sent stamped');
  // never twice: every later run that week, and a failing fetch cannot reset it
  fetches = 0;
  for (const t of [at(2026, 12, 21, 10, 30), at(2026, 12, 22, 12), at(2026, 12, 26, 23, 45), at(2026, 12, 27, 16, 45)]) ctx.sendParishNewsletters_(f.book, t);
  assert.strictEqual(sentMail.length, 1, 'never twice in a week');
  // next week, page unchanged (last week's): nothing; once it shows the new date: one more
  ctx.sendParishNewsletters_(f.book, at(2026, 12, 27, 18));
  assert.strictEqual(sentMail.length, 1, 'new week, not available yet');
  shows = '27/12/2026';
  ctx.sendParishNewsletters_(f.book, at(2026, 12, 27, 19)); ctx.sendParishNewsletters_(f.book, at(2026, 12, 27, 19, 15));
  assert.deepStrictEqual(sentMail.slice(1).map((m) => m.to), ['par@x.ie', 'got@x.ie'], 'once each in the new week (got@ had its 20/12 email already, so skipped then)'); assert.strictEqual(sentMail[1].subject, 'Annagry parish newsletter \u2013 27/12/2026');
  // available on Sunday evening: sent straight away
  cacheStore = {}; const f2 = mkRows(); sentMail.length = 0; shows = '20/12/2026';
  ctx.sendParishNewsletters_(f2.book, at(2026, 12, 20, 18, 0));
  assert.deepStrictEqual(sentMail.map((m) => m.to), ['par@x.ie'], 'Sunday evening, available: sent; pending, bad page, diocese-only and already-sent readers are not');
  // sending switched off: nothing
  cacheStore = {}; const f3 = mkRows(); sentMail.length = 0; delete store.READER_SENDING;
  ctx.sendParishNewsletters_(f3.book, at(2026, 12, 21, 10)); assert.strictEqual(sentMail.length, 0, 'READER_SENDING off sends nothing');
  store.READER_SENDING = 'on';
  // stamped BEFORE sending, and a failed send is never retried
  cacheStore = {}; const f4 = mkRows(); let stampedAtSend = null, tries = 0;
  ctx.sendOne_ = () => { tries++; stampedAtSend = f4.data[1][12]; throw new Error('boom'); };
  ctx.sendParishNewsletters_(f4.book, at(2026, 12, 21, 10)); ctx.sendParishNewsletters_(f4.book, at(2026, 12, 21, 10, 15));
  assert.strictEqual(stampedAtSend, '20/12/2026', 'stamped before the send'); assert.strictEqual(tries, 1, 'a failed send is not retried');
  // the parish page is fetched once per parish per run, not once per reader
  ctx.sendOne_ = (r, msg) => { sentMail.push({ to: r.email }); };
  const f5 = fakeBook([1, 2, 3].map((n) => ['r' + n + '@x.ie', 'raphoe', 'active', 'tok_' + n + 'BBBBBBBBBBBBBBBBBBBBB', '10/12/2026 09:00', '', '', W, '', 'Annagry', '', 'raphoe/annagryparish']));
  cacheStore = {}; fetches = 0; ctx.sendParishNewsletters_(f5.book, at(2026, 12, 21, 10)); assert.strictEqual(fetches, 1);

  // fetch cap, hourly cache of "not available", rotation, and exactly one send when a page appears
  {
    cacheStore = {}; for (const k of Object.keys(store)) if (k !== 'READER_SENDING') delete store[k];
    const many = []; for (let n = 0; n < 150; n++) many.push(['q' + n + '@x.ie', 'raphoe', 'active', 'tok_' + String(n).padStart(3, '0') + 'CCCCCCCCCCCCCCCCCCC', '10/12/2026 09:00', '', '', W, '', 'P' + n, '', 'raphoe/parish' + n]);
    const f7 = fakeBook(many); const asked = []; sentMail.length = 0; let live = {};
    ctx.sendOne_ = (r) => { sentMail.push({ to: r.email }); };
    ctx.parishAvailability_ = (page, sunday) => { asked.push(page); return { available: !!live[page], pdf: '' }; };
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 10, 0));
    assert.strictEqual(asked.length, ctx.PARISH_FETCHES_PER_RUN, 'cap holds'); assert.strictEqual(ctx.PARISH_FETCHES_PER_RUN, 60);
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 10, 15));
    assert.strictEqual(asked.length, 120, 'next run picks up the next pages, cached ones are not re-fetched');
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 10, 30));
    assert.strictEqual(asked.length, 150); assert.strictEqual(new Set(asked).size, 150, 'every page asked once inside the hour');
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 10, 45));
    assert.strictEqual(asked.length, 150, 'all cached as not available: no fetches at all');
    assert.strictEqual(sentMail.length, 0);
    live['raphoe/parish7'] = true;                                 // appears; cache entries run out after an hour
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 11, 30));
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 11, 45)); ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 12, 0));
    assert.deepStrictEqual(sentMail.map((m) => m.to), ['q7@x.ie'], 'available: exactly one send');
    ctx.sendParishNewsletters_(f7.book, at(2026, 12, 21, 12, 15)); ctx.sendParishNewsletters_(f7.book, at(2026, 12, 22, 12, 15));
    assert.strictEqual(sentMail.length, 1, 'never twice');
  }

  // the diocese email is unchanged for readers without a parish, and skips parish readers
  const f6 = mkRows(); ctx.readersBook_ = () => f6.book; sentMail.length = 0;
  ctx.sendOne_ = (r, msg) => { sentMail.push({ to: r.email, subject: msg.subject }); };
  const res = ctx.sendToDiocese_('raphoe', (r) => ctx.weeklyEmail_(r, '20/12/2026'), 'weekly 20/12/2026', true);
  assert.ok(res.done);
  assert.deepStrictEqual(sentMail.map((m) => m.to).sort(), ['bad@x.ie', 'dio@x.ie'], 'diocese readers (and a reader whose stored parish page is invalid) get the diocese email');
  assert.strictEqual(sentMail[0].subject, 'This week\'s Raphoe parish newsletters – 20/12/2026');
  const dioMail = ctx.weeklyEmail_({ email: 'dio@x.ie', diocese: 'raphoe', token: 'tok_2AAAAAAAAAAAAAAAAAAAAA' }, '20/12/2026');
  assert.ok(dioMail.text.startsWith('This week\'s parish newsletters from the Diocese of Raphoe are now available.\n\nRead them here: https://www.parishpress.ie/dioceses/raphoe/?utm_source=email'));
  assert.ok(dioMail.text.includes('#unsub=tok_2AAAAAAAAAAAAAAAAAAAAA') && !dioMail.text.includes('/parishes/'));
  // relaunch (not weekly) still goes to every active reader
  sentMail.length = 0; ctx.sendToDiocese_('raphoe', (r) => ctx.relaunchEmail_(r, '20/12/2026'), 'relaunch');
  assert.ok(sentMail.map((m) => m.to).includes('par@x.ie'));

  ctx.Utilities.formatDate = savedFormat; ctx.Date = savedDate; ctx.sendOne_ = savedSend; ctx.readersBook_ = savedBook;
}

console.log('Readers self-test: all passed');
