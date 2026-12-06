// Self-test for the pure helpers in EmailIn.gs (node uploader/apps_script/emailin_selftest.js).
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const ctx = { MAX_BYTES: 20 * 1024 * 1024, console };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/EmailIn.gs', 'utf8'), ctx);
vm.runInContext(fs.readFileSync(__dirname + '/Outreach.gs', 'utf8'), ctx);

assert.strictEqual(ctx.emailAddress_('"St Mary\'s Parish" <Office@StMarys.ie>'), 'office@stmarys.ie');
assert.strictEqual(ctx.emailAddress_('office@stmarys.ie'), 'office@stmarys.ie');
assert.strictEqual(ctx.emailAddress_('nonsense'), '');

assert.ok(ctx.isAutoReply_('Automatic reply: Parish newsletter'));
assert.ok(ctx.isAutoReply_('Out of Office'));
assert.ok(!ctx.isAutoReply_('Parish Newsletter 6th December'));

assert.ok(ctx.isConfirmSubject_('Please confirm your subscription'));
assert.ok(ctx.isConfirmSubject_('Confirm your email for the St Mary\'s list'));
assert.ok(ctx.isConfirmSubject_('Parish News: Subscription Confirmed'));
assert.ok(!ctx.isConfirmSubject_('Confirmation Mass times 6th December'));
assert.ok(!ctx.isConfirmSubject_('Parish Newsletter – 2nd Sunday of Advent'));

assert.deepStrictEqual(Array.from(ctx.parseKeys_('Ardara, glenties')), ['ardara', 'glenties']);
assert.deepStrictEqual(Array.from(ctx.parseKeys_('  ')), []);

const big = 200 * 1024;
const kinds = ctx.sortAttachments_([
  { name: 'logo.png', type: 'image/png', size: 8000 },
  { name: 'Newsletter 6 Dec.pdf', type: 'application/pdf', size: 300000 },
  { name: 'Poster.pdf', type: 'application/pdf', size: 900000 },
  { name: 'page1.jpg', type: 'image/jpeg', size: big },
  { name: 'old.doc', type: 'application/msword', size: big },
  { name: 'notes.docx', type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', size: big },
]);
assert.strictEqual(kinds.pdfs.length, 2);
assert.strictEqual(kinds.images.length, 1, 'small logo is skipped');
assert.strictEqual(kinds.oldWord.length, 1);
assert.strictEqual(kinds.docx.length, 1);
assert.strictEqual(ctx.pickPdf_(kinds.pdfs).name, 'Newsletter 6 Dec.pdf', 'named newsletter beats a bigger poster');

const links = Array.from(ctx.newsletterLinks_(
  '<a href="https://x.ie/wp-content/uploads/2026/12/Poster.pdf">p</a>' +
  '<a href="https://x.ie/wp-content/uploads/2026/12/Newsletter-6-Dec.pdf?ver=2">n</a>' +
  '<a href="https://drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/view?usp=sharing">d</a>' +
  '<a href="https://x.ie/about">a</a>'));
assert.strictEqual(links[0], 'https://x.ie/wp-content/uploads/2026/12/Newsletter-6-Dec.pdf?ver=2');
assert.ok(links.indexOf('https://drive.google.com/uc?export=download&id=1AbCdEfGhIjKlMnOpQrStUvWxYz') !== -1);
assert.strictEqual(links.length, 3);

const newsletter = ('Second Sunday of Advent. Mass times this week: Saturday Vigil 7pm, Sunday 10am. ' +
  'Mass intentions: anniversary of John Smith. Baptisms by appointment. Confessions Saturday. ' +
  'Parish collection last week. Rosary every evening. ').repeat(8);
assert.ok(ctx.looksLikeNewsletterText_(newsletter));
assert.ok(!ctx.looksLikeNewsletterText_('Thanks, I have added you to our list. Mary, Parish Office'));
assert.ok(!ctx.looksLikeNewsletterText_('Lorem ipsum '.repeat(300)), 'long but not a newsletter');

const cleaned = ctx.cleanEmailHtml_('<p>Hi</p><script>x()</script><img src="t.gif" width="1" height="1"><a href="u">Unsubscribe</a>');
assert.ok(!/script|width="1"|Unsubscribe/.test(cleaned));


// ── Outreach.gs ──
// Real Cloudflare encoding of "office@stmarys.ie" with key 0x42:
const enc = (s, k) => k.toString(16).padStart(2, '0') + Array.from(s).map(c => (c.charCodeAt(0) ^ k).toString(16).padStart(2, '0')).join('');
assert.strictEqual(ctx.decodeCfEmail_(enc('office@stmarys.ie', 0x42)), 'office@stmarys.ie');
assert.strictEqual(ctx.decodeCfEmail_('zz'), '');

const html = '<a href="mailto:Office@StMarys.ie">Email us</a> <span class="__cf_email__" data-cfemail="' +
  enc('priest@stmarys.ie', 0x17) + '">[email protected]</span> secretary [at] stmarys [dot] ie ' +
  '<img src="logo@2x.png"> webmaster@designco.ie noreply@stmarys.ie';
const found = Array.from(ctx.emailsInHtml_(html));
assert.ok(found.includes('office@stmarys.ie'), found);
assert.ok(found.includes('priest@stmarys.ie'), found);
assert.ok(found.includes('secretary@stmarys.ie'), found);
assert.ok(ctx.scoreEmail_('office@stmarys.ie', 'stmarys.ie') > ctx.scoreEmail_('priest@stmarys.ie', 'stmarys.ie'));
assert.ok(ctx.scoreEmail_('priest@stmarys.ie', 'stmarys.ie') > ctx.scoreEmail_('webmaster@designco.ie', 'stmarys.ie'));
assert.ok(ctx.scoreEmail_('noreply@stmarys.ie', 'stmarys.ie') <= -50);
assert.ok(ctx.scoreEmail_('logo@2x.png', 'stmarys.ie') <= -50);
assert.ok(ctx.scoreEmail_('stmarysparish@gmail.com', 'stmarys.ie') > 0, 'gmail parish office is fine');

assert.strictEqual(ctx.siteRoot_('http://ardara.ie/news/'), 'http://ardara.ie/');
assert.strictEqual(ctx.hostOf_('https://www.Ardara.ie/news/'), 'ardara.ie');
assert.deepStrictEqual(Array.from(ctx.contactLinks_(
  '<a href="/contact-us/">Contact</a><a href="https://facebook.com/x">Contact on FB</a>' +
  '<a href="https://other.ie/contact">Contact</a><a href="about.html">About the parish</a><a href="/mass">Mass</a>',
  'https://stmarys.ie/')), ['https://stmarys.ie/contact-us/', 'https://stmarys.ie/about.html']);

const byEmail = { 'office@stmarys.ie': {}, 'info@deadparish.ie': {} };
assert.deepStrictEqual(Array.from(ctx.bouncedAddresses_('', "Your message wasn't delivered to info@deadparish.ie because the address couldn't be found.", byEmail)),
  ['info@deadparish.ie']);
assert.deepStrictEqual(Array.from(ctx.bouncedAddresses_('Office@StMarys.ie', '', byEmail)), ['office@stmarys.ie']);
assert.deepStrictEqual(Array.from(ctx.bouncedAddresses_('', 'mailer-daemon@googlemail.com', byEmail)), []);

assert.strictEqual(ctx.domainVerdict_({ Status: 3 }, null), 'dead domain');
assert.strictEqual(ctx.domainVerdict_({ Status: 0, Answer: [{ type: 15, data: '10 mx.stmarys.ie.' }] }, null), 'ok');
assert.strictEqual(ctx.domainVerdict_({ Status: 0, Answer: [{ type: 15, data: '0 .' }] }, { Status: 0 }), 'no mail server');
assert.strictEqual(ctx.domainVerdict_({ Status: 0 }, { Status: 0, Answer: [{ type: 1, data: '1.2.3.4' }] }), 'ok');
assert.strictEqual(ctx.domainVerdict_({ Status: 0 }, { Status: 0 }), 'no mail server');

assert.ok(ctx.isYes_('Yes') && ctx.isYes_(' y ') && ctx.isYes_(true) && !ctx.isYes_('') && !ctx.isYes_('no'));
const day = 86400000, now = new Date('2026-12-20T12:00:00Z');
assert.ok(ctx.needsFollowUp_({ status: 'sent', sent: new Date(now - 15 * day), followUp: '', email: 'a@b.ie' }, now));
assert.ok(ctx.needsFollowUp_({ status: 'no reply yet', sent: new Date(now - 20 * day), followUp: '', email: 'a@b.ie' }, now));
assert.ok(!ctx.needsFollowUp_({ status: 'sent', sent: new Date(now - 5 * day), followUp: '', email: 'a@b.ie' }, now), 'too soon');
assert.ok(!ctx.needsFollowUp_({ status: 'replied', sent: new Date(now - 30 * day), followUp: '', email: 'a@b.ie' }, now));
assert.ok(!ctx.needsFollowUp_({ status: 'no reply yet', sent: new Date(now - 30 * day), followUp: new Date(), email: 'a@b.ie' }, now), 'only one follow-up');
assert.ok(ctx.STATUS_RANK['sending newsletters'] > ctx.STATUS_RANK['replied'] && ctx.STATUS_RANK['replied'] > ctx.STATUS_RANK['bounced (dead address)'] &&
  ctx.STATUS_RANK['bounced (dead address)'] > ctx.STATUS_RANK['sent']);
assert.ok(ctx.fillIn_(ctx.REQUEST_BODY, 'Ardara').includes('include the Ardara parish newsletter'));
assert.ok(!ctx.fillIn_(ctx.FOLLOW_UP_BODY, '').includes('{parish}'));
assert.ok(ctx.fillIn_(ctx.REQUEST_BODY, "St Mary's Parish").includes("the St Mary's parish newsletter"));
assert.ok(ctx.fillIn_(ctx.REQUEST_BODY, '').includes('include your parish newsletter'));
assert.ok(ctx.fillIn_(ctx.REQUEST_BODY, 'Ardara').startsWith('Dear Ardara Parish Office,'));
assert.ok(ctx.fillIn_(ctx.REQUEST_BODY, '').startsWith('Dear Parish Office,'));
const hubs = ctx.hubHosts_([{ website: 'https://www.ardaghdiocese.org/a' }, { website: 'https://ardaghdiocese.org/b' },
  { website: 'https://ardaghdiocese.org/c' }, { website: 'https://ardara.ie/' }, { website: '' }]);
assert.ok(hubs['ardaghdiocese.org'] && !hubs['ardara.ie']);
assert.strictEqual(ctx.sharedCounts_(['a@x.ie', 'a@x.ie', 'b@x.ie', ''])['a@x.ie'], 2);
const page = '<header>info@ardaghdiocese.org</header><main>Parish office: granardparish@gmail.com</main><footer>info@ardaghdiocese.org</footer>';
assert.deepStrictEqual(Array.from(ctx.emailsInHtml_(ctx.stripChrome_(page))), ['granardparish@gmail.com']);
assert.strictEqual(ctx.websiteNotes_('<meta name="viewport" content="x"><p>© 2025 St Marys</p>' + 'x'.repeat(600), 'https://a.ie/', true, 2026), '');
const old = ctx.websiteNotes_('<meta name="generator" content="WordPress 4.9.8"><p>Copyright © 2012 - 2016 Parish</p>' + 'x'.repeat(600), 'http://a.ie/', false, 2026);
assert.ok(old.includes('not secure (no https)') && old.includes('copyright 2016') && old.includes('old WordPress 4.9') && old.includes('not made for phones'), old);
assert.ok(ctx.websiteNotes_('<meta name="GENERATOR" content="Microsoft FrontPage 4.0"><frameset>', 'http://a.ie/', true, 2026).includes('very old'));
assert.ok(ctx.scoreEmail_('info@mysite.com', 'dundalkparish.ie') <= -50);
assert.ok(ctx.scoreEmail_('info@stdavogsps.belleek.ni.sch.uk', 'belleekparish.com') <= -50);
assert.ok(ctx.scoreEmail_('office@scoilmhuire.ie', 'parish.ie') <= -50);
const letter = ctx.fillIn_(ctx.REQUEST_BODY, 'Ardara');
assert.ok(letter.includes(ctx.EMAIL_ADDRESS + ' to your list') && !letter.includes('{address}'));
assert.ok(!/Digital Administrator|Diocese of Raphoe/.test(letter), 'no diocesan role in the request');
console.log('EmailIn self-test: all passed');
