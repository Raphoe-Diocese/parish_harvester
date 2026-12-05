// Self-test for the pure helpers in EmailIn.gs (node uploader/apps_script/emailin_selftest.js).
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const ctx = { MAX_BYTES: 20 * 1024 * 1024, console };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/EmailIn.gs', 'utf8'), ctx);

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

console.log('EmailIn self-test: all passed');
