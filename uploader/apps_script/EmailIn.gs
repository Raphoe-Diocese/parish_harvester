/**
 * Parish Press email-in (Google Apps Script, same project as Code.gs).
 *
 * Parishes add bulletins@raphoepastoral.ie to the list they already email
 * their newsletter to. Gmail labels those emails "Parish bulletins"; every
 * 15 minutes checkBulletinEmails() takes the newsletter out of each email and
 * saves it in "Uploaded by parishes" exactly as an upload would be saved
 * ("<YYYY-MM-DD HH-MM-SS> <parish key>.<ext>"), so the harvest, OCR, pages
 * and the archive treat it like any upload (harvester/parish_uploads.py).
 *
 * Nothing is published from a sender until Frank has said which parish it
 * is (one line in the private "Parish Press bulletin senders" sheet). Emails
 * that are not clearly a newsletter wait under "Parish bulletins/Check".
 * Subscription confirmations wait under "Parish bulletins/Confirm" for Frank
 * to click. Free: no new account, no card. Setup: uploader/EMAIL_SETUP.md.
 *
 * Uses from Code.gs: uploadFolder_(), looksLike_(), TYPES, PARISH_LIST_URL,
 * pingGitHub_(), MAX_BYTES.
 */

// Public address since 07/12/2026: an alias on the raphoepastoral.ie Workspace, so mail lands in the same inbox.
var EMAIL_ADDRESS = 'bulletins@parishpress.ie';
// Addresses parishes may still use (all deliver here); never treated as a parish sender.
var OUR_ADDRESSES = ['bulletins@parishpress.ie', 'bulletins@raphoepastoral.ie'];
var LABEL_IN = 'Parish bulletins';
var LABEL_DONE = 'Parish bulletins/Done';
var LABEL_CHECK = 'Parish bulletins/Check';
var LABEL_CONFIRM = 'Parish bulletins/Confirm';
var SENDERS_SHEET_NAME = 'Parish Press bulletin senders (private)';
var MIN_IMAGE_BYTES = 60 * 1024;      // smaller pictures are logos and signatures
var MIN_LINKED_PDF_BYTES = 20 * 1024;
var MIN_EMAIL_TEXT = 1500;            // characters, for a newsletter written in the email itself
var MIN_SIGNALS = 3;
var THREADS_PER_RUN = 25;

// ── Run these from the editor ───────────────────────────────────────────

/** Run once (safe to run again): labels, the private senders sheet, the 15-minute check. */
function setupEmailIn() {
  [LABEL_IN, LABEL_DONE, LABEL_CHECK, LABEL_CONFIRM].forEach(label_);
  var book = sendersBook_();
  refreshParishList_(book);
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'checkBulletinEmails') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('checkBulletinEmails').timeBased().everyMinutes(15).create();
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'draftQuietReminders') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('draftQuietReminders').timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(9).create();
  uploadFolder_();
  Logger.log('Ready. Emails to ' + EMAIL_ADDRESS + ' labelled "' + LABEL_IN +
    '" are checked every 15 minutes. Senders sheet: ' + book.getUrl());
}

/** The 15-minute job. Also safe to run by hand. */
function checkBulletinEmails() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    var book = sendersBook_();
    var senders = readSenders_(book);
    var seen = readLoggedIds_(book);
    var me = (Session.getEffectiveUser().getEmail() || '').toLowerCase();
    // Not "-label:Done": Gmail puts a parish's weekly emails with the same
    // subject into one conversation, so a done conversation can get a new
    // week's email. The Log tab says which emails were already handled.
    var query = 'label:"' + LABEL_IN + '" newer_than:21d';
    var threads = GmailApp.search(query, 0, THREADS_PER_RUN);
    threads.forEach(function (thread) {
      thread.getMessages().forEach(function (msg) {
        if (seen[msg.getId()]) return;
        var outcome = handleMessage_(msg, senders, me, book);
        if (outcome.final) {
          logRow_(book, msg, outcome);
          seen[msg.getId()] = true;
        }
      });
      settleLabels_(thread);
    });
    // Outreach.gs: bounces, replies and "no reply yet" for the mailing list.
    try {
      trackOutreach_(book);
    } catch (err) {
      console.error('Outreach tracking failed', err && err.stack || err);
    }
  } finally {
    lock.releaseLock();
  }
}

/**
 * Weekly (Monday). A parish that has emailed its newsletter before but
 * nothing for QUIET_WEEKS Sundays gets ONE friendly reminder — written into
 * Frank's Gmail Drafts, never sent by this script. No weekly reminders.
 */
var QUIET_WEEKS = 3;

function draftQuietReminders() {
  var book = sendersBook_();
  var senders = readSenders_(book);
  var last = lastSavedByKey_(book);
  var props = PropertiesService.getScriptProperties();
  var now = new Date();
  var drafted = [];
  Object.keys(senders).forEach(function (email) {
    senders[email].forEach(function (key) {
      var when = last[key];
      if (!when) return;
      var quietDays = (now - when) / 86400000;
      var remindedFor = props.getProperty('REMINDED|' + key);
      if (quietDays < QUIET_WEEKS * 7) {
        if (remindedFor) props.deleteProperty('REMINDED|' + key); // they came back
        return;
      }
      if (remindedFor) return; // one reminder per quiet spell
      var body = reminderText_(Utilities.formatDate(when, 'Europe/Dublin', 'dd/MM/yyyy'));
      try {
        GmailApp.createDraft(email, 'Parish newsletter for Parish Press', body, { from: EMAIL_ADDRESS });
      } catch (err) {
        // bulletins@ not set up under Gmail "Send mail as": draft from the account itself.
        GmailApp.createDraft(email, 'Parish newsletter for Parish Press', body);
      }
      props.setProperty('REMINDED|' + key, Utilities.formatDate(now, 'Etc/UTC', 'yyyy-MM-dd'));
      drafted.push(key);
    });
  });
  Logger.log(drafted.length ? 'Drafts made for: ' + drafted.join(', ') : 'No parish is quiet.');
}

function reminderText_(lastDate) {
  return 'Hello,\n\n' +
    'Thank you for sending your parish newsletter to Parish Press (www.parishpress.ie). ' +
    'The last one we received was on ' + lastDate + '. If you are still sending it out, ' +
    'could you check that ' + EMAIL_ADDRESS + ' is still on your list?\n\n' +
    'If you have stopped for a while, no need to reply.\n\nMany thanks,\nFrank\nParish Press';
}

function lastSavedByKey_(book) {
  var tab = book.getSheetByName('Log');
  var out = {};
  if (tab.getLastRow() < 2) return out;
  tab.getRange(2, 1, tab.getLastRow() - 1, 5).getValues().forEach(function (r) {
    var m = String(r[4]).match(/^saved (.+) \(/);
    if (!m) return;
    m[1].split(', ').forEach(function (name) {
      var parts = name.match(/^(\d{4})-(\d{2})-(\d{2}) \S+ ([a-z0-9_-]+)\./);
      if (!parts) return;
      var d = new Date(Date.UTC(+parts[1], +parts[2] - 1, +parts[3]));
      if (!out[parts[4]] || d > out[parts[4]]) out[parts[4]] = d;
    });
  });
  return out;
}

// ── One email ───────────────────────────────────────────────────────────

function handleMessage_(msg, senders, me, book) {
  var from = emailAddress_(msg.getFrom());
  var subject = msg.getSubject() || '';
  var thread = msg.getThread();
  if (!from || from === me || OUR_ADDRESSES.indexOf(from) >= 0) return { final: true, result: 'skipped (our own email)' };
  if (isAutoReply_(subject)) return { final: true, result: 'skipped (automatic reply)' };
  if (/^\s*unsubscribe\b/i.test(subject) || /\+unsubscribe@/i.test(msg.getTo() || '')) {
    return { final: true, result: 'skipped (reader unsubscribe — Readers.gs handles it)' };
  }
  if (isConfirmSubject_(subject)) {
    thread.addLabel(label_(LABEL_CONFIRM));
    return { final: true, result: 'waiting for Frank: subscription confirmation' };
  }
  var keys = senders[from];
  if (!keys || !keys.length) {
    noteNewSender_(book, from, msg);
    thread.addLabel(label_(LABEL_CHECK));
    return { final: false, result: 'waiting for Frank: which parish is ' + from + '?' };
  }
  var found;
  try {
    found = newsletterFrom_(msg);
  } catch (err) {
    console.error('Could not read email', msg.getId(), err && err.stack || err);
    thread.addLabel(label_(LABEL_CHECK));
    return { final: false, result: 'could not read this email: ' + err };
  }
  if (!found.blob) {
    thread.addLabel(label_(LABEL_CHECK));
    return { final: true, result: 'waiting for Frank: ' + found.reason };
  }
  var stamp = Utilities.formatDate(msg.getDate(), 'Etc/UTC', 'yyyy-MM-dd HH-mm-ss');
  var saved = keys.map(function (key) {
    var name = stamp + ' ' + key + '.' + found.ext;
    var file = uploadFolder_().createFile(found.blob.copyBlob().setName(name));
    file.setDescription('Emailed to ' + EMAIL_ADDRESS + ' by ' + from + ' on ' +
      Utilities.formatDate(msg.getDate(), 'Europe/Dublin', 'dd/MM/yyyy HH:mm') +
      ' (' + found.how + '). Subject: ' + subject.slice(0, 200));
    return name;
  });
  thread.removeLabel(label_(LABEL_CHECK));
  thread.addLabel(label_(LABEL_DONE));
  try {
    markSendingNewsletters_(book, keys, msg.getDate());
  } catch (err) {
    console.error('Could not update the mailing list', err && err.stack || err);
  }
  pingGitHub_();
  return { final: true, result: 'saved ' + saved.join(', ') + ' (' + found.how + ')' };
}

/** The newsletter in one email: {blob, ext, how} or {reason}. */
function newsletterFrom_(msg) {
  var files = msg.getAttachments({ includeInlineImages: false, includeAttachments: true })
    .map(function (a) {
      return { blob: a, name: a.getName() || '', type: a.getContentType() || '', size: a.getSize() };
    });
  var kinds = sortAttachments_(files);
  if (kinds.pdfs.length) {
    var pdf = pickPdf_(kinds.pdfs);
    var bytes = pdf.blob.getBytes();
    if (looksLike_('pdf', bytes)) return { blob: pdf.blob, ext: 'pdf', how: 'PDF attachment ' + pdf.name };
  }
  if (kinds.docx.length) {
    var doc = kinds.docx[0];
    if (looksLike_('docx', doc.blob.getBytes())) return { blob: doc.blob, ext: 'docx', how: 'Word attachment ' + doc.name };
  }
  if (kinds.images.length === 1) {
    var one = kinds.images[0];
    var ext = /png/i.test(one.type) ? 'png' : 'jpg';
    if (looksLike_(ext, one.blob.getBytes())) return { blob: one.blob, ext: ext, how: 'photo ' + one.name };
  }
  if (kinds.images.length > 1) {
    return { blob: imagesToPdf_(kinds.images), ext: 'pdf', how: kinds.images.length + ' photos joined' };
  }
  if (kinds.oldWord.length) {
    var old = kinds.oldWord[0];
    if (looksLike_('doc', old.blob.getBytes())) return { blob: old.blob, ext: 'doc', how: 'old Word attachment ' + old.name };
    return { reason: 'old Word .doc attachment that could not be read' };
  }
  var html = msg.getBody() || '';
  var links = newsletterLinks_(html);
  for (var i = 0; i < links.length; i++) {
    var got = fetchPdf_(links[i]);
    if (got) return { blob: got, ext: 'pdf', how: 'linked PDF ' + links[i] };
  }
  var text = msg.getPlainBody() || '';
  if (looksLikeNewsletterText_(text)) {
    var blob = Utilities.newBlob(cleanEmailHtml_(html), 'text/html', 'newsletter.html').getAs('application/pdf');
    return { blob: blob, ext: 'pdf', how: 'newsletter written in the email' };
  }
  return { reason: 'no newsletter found in this email' };
}

// ── Pure helpers (tested by uploader/apps_script/emailin_selftest.js) ───

function emailAddress_(from) {
  var m = String(from || '').match(/<([^>]+)>/);
  var addr = (m ? m[1] : String(from || '')).trim().toLowerCase();
  return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(addr) ? addr : '';
}

function isAutoReply_(subject) {
  return /^(automatic reply|auto[- ]?reply|out of (the )?office|away from)/i.test(String(subject || '').trim());
}

function isConfirmSubject_(subject) {
  return /\b(confirm|verify|activate)\b.*\b(subscri|sign[- ]?up|email|list)|\bplease confirm\b|\bsubscription confirm/i
    .test(String(subject || ''));
}

/** "ardara" or "ardara, glenties" → ["ardara","glenties"] (keys only). */
function parseKeys_(cell) {
  return String(cell || '').toLowerCase().split(/[\s,;]+/).filter(function (k) {
    return /^[a-z0-9_-]{1,80}$/.test(k);
  });
}

function sortAttachments_(files) {
  var out = { pdfs: [], docx: [], images: [], oldWord: [] };
  files.forEach(function (f) {
    var name = f.name.toLowerCase();
    var type = f.type.toLowerCase();
    if (type === 'application/pdf' || /\.pdf$/.test(name)) out.pdfs.push(f);
    else if (/\.docx$/.test(name) || type.indexOf('wordprocessingml') !== -1) out.docx.push(f);
    else if (/\.doc$/.test(name) || type === 'application/msword') out.oldWord.push(f);
    else if ((/^image\/(jpe?g|png)$/.test(type) || /\.(jpe?g|png)$/.test(name)) && f.size >= MIN_IMAGE_BYTES) out.images.push(f);
  });
  return out;
}

/** Prefer a PDF called newsletter/bulletin/notices; then the biggest. */
function pickPdf_(pdfs) {
  return pdfs.slice().sort(function (a, b) {
    var na = /newsletter|bulletin|notices|nuacht|parish/i.test(a.name) ? 1 : 0;
    var nb = /newsletter|bulletin|notices|nuacht|parish/i.test(b.name) ? 1 : 0;
    if (na !== nb) return nb - na;
    return b.size - a.size;
  })[0];
}

/** PDF or Google Drive file links in an email's HTML, newsletter-looking first. */
function newsletterLinks_(html) {
  var seen = {};
  var out = [];
  var re = /href\s*=\s*["']([^"']+)["']/gi;
  var m;
  while ((m = re.exec(String(html || '')))) {
    var url = m[1].replace(/&amp;/g, '&');
    var drive = url.match(/drive\.google\.com\/(?:file\/d\/|open\?id=)([A-Za-z0-9_-]{20,})/);
    if (drive) url = 'https://drive.google.com/uc?export=download&id=' + drive[1];
    else if (!/^https?:\/\/[^\s]+\.pdf(\?[^\s]*)?$/i.test(url)) continue;
    if (seen[url]) continue;
    seen[url] = true;
    out.push(url);
  }
  return out.sort(function (a, b) {
    return (/newsletter|bulletin|notices/i.test(b) ? 1 : 0) - (/newsletter|bulletin|notices/i.test(a) ? 1 : 0);
  });
}

/** Words a parish newsletter uses. Several must appear, and the email must be long. */
function newsletterSignals_(text) {
  var words = [/\bmass(es)?\b/i, /\bsunday\b/i, /\bparish\b/i, /\bintentions?\b/i, /\bbaptism/i,
    /\brosary\b/i, /\bconfessions?\b/i, /\banniversary\b/i, /\bnovena\b/i, /\bvigil\b/i,
    /\bcollection\b/i, /\bprayers?\b/i, /\bweek(day)?\b/i, /\badvent\b|\blent\b|\bordinary time\b/i];
  return words.filter(function (w) { return w.test(text || ''); }).length;
}

function looksLikeNewsletterText_(text) {
  var t = String(text || '');
  return t.replace(/\s+/g, ' ').trim().length >= MIN_EMAIL_TEXT && newsletterSignals_(t) >= MIN_SIGNALS;
}

/** Drop scripts, tracking pixels and "unsubscribe/view in browser" footers. */
function cleanEmailHtml_(html) {
  return String(html || '')
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/<img[^>]+(width|height)=["']?1["']?[^>]*>/gi, '')
    .replace(/<a[^>]*>[^<]*(unsubscribe|update (your )?preferences|view (this email )?in (your )?browser)[^<]*<\/a>/gi, '');
}

// ── Google helpers ──────────────────────────────────────────────────────

function label_(name) {
  return GmailApp.getUserLabelByName(name) || GmailApp.createLabel(name);
}

function settleLabels_(thread) {
  var names = thread.getLabels().map(function (l) { return l.getName(); });
  if (names.indexOf(LABEL_DONE) !== -1 && names.indexOf(LABEL_CHECK) !== -1) {
    thread.removeLabel(label_(LABEL_CHECK));
  }
}

function imagesToPdf_(images) {
  var html = '<html><body style="margin:0">' + images.map(function (f) {
    var type = /png/i.test(f.type) ? 'image/png' : 'image/jpeg';
    return '<div style="page-break-after:always"><img style="width:100%" src="data:' + type +
      ';base64,' + Utilities.base64Encode(f.blob.getBytes()) + '"></div>';
  }).join('') + '</body></html>';
  return Utilities.newBlob(html, 'text/html', 'photos.html').getAs('application/pdf');
}

function fetchPdf_(url) {
  try {
    var resp = UrlFetchApp.fetch(url, { muteHttpExceptions: true, followRedirects: true });
    if (resp.getResponseCode() !== 200) return null;
    var blob = resp.getBlob();
    var bytes = blob.getBytes();
    if (bytes.length < MIN_LINKED_PDF_BYTES || bytes.length > MAX_BYTES || !looksLike_('pdf', bytes)) return null;
    return blob.setContentType('application/pdf');
  } catch (err) {
    return null;
  }
}

function sendersBook_() {
  var files = DriveApp.getFilesByName(SENDERS_SHEET_NAME);
  var book = files.hasNext() ? SpreadsheetApp.open(files.next()) : SpreadsheetApp.create(SENDERS_SHEET_NAME);
  var tabs = { Senders: ['Sender email', 'Parish key(s) — fill in', 'Name in email', 'First seen', 'First subject'],
               Log: ['When', 'Message id', 'From', 'Subject', 'Result'],
               Parishes: ['Diocese', 'Parish', 'Parish key'] };
  Object.keys(tabs).forEach(function (name) {
    var tab = book.getSheetByName(name) || book.insertSheet(name);
    if (tab.getLastRow() === 0) {
      tab.getRange(1, 1, 1, tabs[name].length).setValues([tabs[name]]).setFontWeight('bold');
      tab.setFrozenRows(1);
    }
  });
  var first = book.getSheets()[0];
  if (first.getName() !== 'Senders' && first.getLastRow() <= 1 && book.getSheets().length > 3) book.deleteSheet(first);
  return book;
}

function refreshParishList_(book) {
  var parishes = JSON.parse(UrlFetchApp.fetch(PARISH_LIST_URL).getContentText()).parishes;
  var tab = book.getSheetByName('Parishes');
  tab.getRange(2, 1, Math.max(tab.getMaxRows() - 1, 1), 3).clearContent();
  var rows = parishes.map(function (p) { return [p.diocese_name, p.name, p.key]; });
  tab.getRange(2, 1, rows.length, 3).setValues(rows);
  var rule = SpreadsheetApp.newDataValidation()
    .requireValueInRange(tab.getRange(2, 3, rows.length, 1), true).setAllowInvalid(true).build();
  book.getSheetByName('Senders').getRange('B2:B1000').setDataValidation(rule);
}

function readSenders_(book) {
  var tab = book.getSheetByName('Senders');
  var out = {};
  if (tab.getLastRow() < 2) return out;
  tab.getRange(2, 1, tab.getLastRow() - 1, 2).getValues().forEach(function (row) {
    var email = emailAddress_(row[0]);
    var keys = parseKeys_(row[1]);
    if (email && keys.length) out[email] = keys;
  });
  return out;
}

function noteNewSender_(book, from, msg) {
  var tab = book.getSheetByName('Senders');
  if (tab.getLastRow() >= 2) {
    var known = tab.getRange(2, 1, tab.getLastRow() - 1, 1).getValues().some(function (r) {
      return emailAddress_(r[0]) === from;
    });
    if (known) return;
  }
  var name = String(msg.getFrom() || '').replace(/<[^>]+>/, '').replace(/"/g, '').trim();
  tab.appendRow([from, '', name, Utilities.formatDate(msg.getDate(), 'Europe/Dublin', 'dd/MM/yyyy HH:mm'),
    (msg.getSubject() || '').slice(0, 200)]);
}

function readLoggedIds_(book) {
  var tab = book.getSheetByName('Log');
  var out = {};
  var last = tab.getLastRow();
  if (last < 2) return out;
  var start = Math.max(2, last - 3000);
  tab.getRange(start, 2, last - start + 1, 1).getValues().forEach(function (r) { out[r[0]] = true; });
  return out;
}

function logRow_(book, msg, outcome) {
  book.getSheetByName('Log').appendRow([
    Utilities.formatDate(new Date(), 'Europe/Dublin', 'dd/MM/yyyy HH:mm'),
    msg.getId(), emailAddress_(msg.getFrom()), (msg.getSubject() || '').slice(0, 200), outcome.result
  ]);
}
