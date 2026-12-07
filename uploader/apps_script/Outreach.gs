/**
 * Parish Press outreach: find each parish's email address, check it can take
 * mail, send Frank's request ONLY to rows he has marked "yes", and keep score
 * of what happened (Apps Script, same project as Code.gs and EmailIn.gs).
 *
 * Everything lives in the "Mailing list" tab of the private senders sheet —
 * never in the public GitHub repo. No tracking pictures: an address is judged
 * by what really happens to the email, and by whether the parish opens the link
 * to its own page (the page tells outreachClick_; Frank 07/12/2026).
 *
 *   findParishEmails()  reads each parish's own website (homepage + contact
 *                       page) for its email address and checks the address's
 *                       domain has a mail server. Runs in batches by itself
 *                       until every parish is done. Sends nothing.
 *   checkAddresses()    checks addresses Frank typed in by hand.
 *   sendRequests()      sends the request to rows with "yes" in "Send?" that
 *                       have not been sent yet (at most SEND_PER_RUN a run).
 *   sendFollowUps()     ONE follow-up to rows sent FOLLOW_UP_DAYS+ days ago
 *                       that never answered. Run by hand, never on a timer.
 *
 * Every 15 minutes checkBulletinEmails() (EmailIn.gs) calls trackOutreach_():
 *   bounced            the address does not exist (a "not delivered" reply)
 *   auto-reply         an out-of-office came back: the address works
 *   replied            a person answered
 *   sending newsletters  their newsletter arrived at bulletins@ and was saved
 *   no reply yet       sent FOLLOW_UP_DAYS+ days ago, nothing back
 *
 * Uses from Code.gs / EmailIn.gs: PARISH_LIST_URL, EMAIL_ADDRESS,
 * sendersBook_(), emailAddress_(), isAutoReply_().
 */

var OUTREACH_TAB = 'Mailing list';
var OUTREACH_HEADERS = ['Parish key', 'Parish', 'Diocese', 'Email', 'Found on',
  'Address check', 'Send? (type yes)', 'Status', 'Sent on', 'Follow-up on', 'Last news', 'Website notes',
  'Page link', 'P.S.', 'Clicked'];
var COL = { key: 1, parish: 2, diocese: 3, email: 4, foundOn: 5, check: 6, send: 7,
  status: 8, sent: 9, followUp: 10, news: 11, siteNotes: 12, page: 13, ps: 14, clicked: 15 };
// First parish email (Frank 07/12/2026): nothing goes to parishes before this day.
var FIRST_SEND = new Date('2027-01-04T00:00:00Z');
var TRIAL_LIST_URL = 'https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/main/parishes/outreach_trial_2027.json';
var SEND_PER_RUN = 40;
var FOLLOW_UP_DAYS = 14;
var FIND_PER_RUN = 120;
var FIND_TIME_LIMIT_MS = 4.5 * 60 * 1000;

var REQUEST_SUBJECT = 'Parish Press — your parish newsletter online, free';
var REQUEST_BODY = [
  'Dear {parish} Parish Office,',
  '',
  'My name is Frank Mc Neill, and I run Parish Press (www.parishpress.ie), a free, not-for-profit website that ' +
  'brings this week\'s parish newsletters from across Ireland together in one place, so parishioners, visitors ' +
  'and families abroad can easily find Mass times and parish news.',
  '',
  '{page_line}',
  '',
  'We would love to include the {parish} parish newsletter. If you already email it out each week, simply add ' +
  '{address} to your list. Your newsletter will then appear automatically every week, free of charge.',
  '',
  'Could you reply with a quick "yes" or "no thanks", so I know this has reached the right person? ' +
  'If you\'d prefer not to take part, that\'s absolutely fine and I won\'t contact you again.',
  '',
  'With thanks for all you do for the parish,',
  '',
  'Frank Mc Neill',
  'Parish Press · www.parishpress.ie{ps}'
].join('\n');
var FOLLOW_UP_SUBJECT = 'Re: ' + REQUEST_SUBJECT;
var FOLLOW_UP_BODY = [
  'Hello again,',
  '',
  'Just a gentle follow-up in case my note about Parish Press got buried. If your parish emails a weekly ' +
  'newsletter, adding {address} to the list is all that is needed.',
  '',
  '{page_line}',
  '',
  "If it's not for you, no need to reply — this is the last you'll hear from me.",
  '',
  'Many thanks,',
  'Frank Mc Neill'
].join('\n');

// One line at most, only where it is true (Frank 07/12/2026). No prices; "free" is only the newsletter listing.
var PS_LINES = {
  website: 'Separately, Parish Press also designs and looks after websites for parishes. ' +
    'If that would be of interest, just reply and I\'ll send you the details.',
  https: 'I noticed your website doesn\'t yet open with a secure (https://) connection, so some browsers show ' +
    'visitors a "Not secure" warning. Separately, Parish Press also offers website support for parishes, ' +
    'including security. If you\'d like the details, just reply.',
  slow: 'I noticed your website can be slow to load, especially on phones. Separately, Parish Press also offers ' +
    'website support for parishes, including speeding sites up. If you\'d like the details, just reply.'
};

/** The parish's page with the click counter: the page tells this sheet when it is opened from the email. */
function pageLink_(r) {
  var page = String(r && r.page || '');
  if (!/^https:\/\/www\.parishpress\.ie\//.test(page)) return '';
  return page + (page.indexOf('?') >= 0 ? '&' : '?') + 'from=parish-email&p=' + encodeURIComponent(r.key);
}

/** The email text with the parish's name, page link and P.S. in it. */
function fillIn_(text, parish, r) {
  var name = String(parish || '').replace(/\s+parish$/i, '').trim();
  var link = pageLink_(r);
  var pageLine = !link ? '' : (/\/dioceses\//.test(link)
    ? 'You can see this week\'s newsletters from your diocese here:\n' + link
    : (name || 'Your parish') + ' already has its own page on Parish Press:\n' + link);
  var ps = r && PS_LINES[String(r.ps || '').toLowerCase()];
  text = String(text).replace(/\{address\}/g, EMAIL_ADDRESS)
    .replace(/\{page_line\}\n\n/g, pageLine ? pageLine + '\n\n' : '')
    .replace(/\n\n\{page_line\}/g, pageLine ? '\n\n' + pageLine : '')
    .replace(/\{ps\}/g, ps ? '\n\nP.S. ' + ps : '');
  return text.replace(/Dear \{parish\} Parish Office/g, name ? 'Dear ' + name + ' Parish Office' : 'Dear Parish Office')
    .replace(/the \{parish\} parish/g, name ? 'the ' + name + ' parish' : 'your parish')
    .replace(/\{parish\}/g, name || 'your parish');
}

// Higher number wins: a later, stronger sign never gets overwritten by a weaker one.
var STATUS_RANK = { '': 0, 'not sent': 0, 'sent': 1, 'no reply yet': 2, 'follow-up sent': 3,
  'auto-reply (address works)': 4, 'clicked (someone read it)': 4.5, 'bounced (dead address)': 5, 'replied': 6,
  'sending newsletters': 7 };

// ── Run these from the editor ───────────────────────────────────────────

/** Finds addresses on parish websites. Carries on by itself until done. Sends nothing. */
function findParishEmails() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) {
    Logger.log('The finder (or another job) is already running. Try again in a few minutes.');
    return;
  }
  try {
    findParishEmailsLocked_();
  } finally {
    lock.releaseLock();
  }
}

function findParishEmailsLocked_() {
  var started = Date.now();
  var book = sendersBook_();
  var tab = outreachTab_(book);
  var rows = readOutreach_(tab);
  var have = {};
  rows.forEach(function (r) { have[r.key] = true; });
  var everyone = JSON.parse(UrlFetchApp.fetch(PARISH_LIST_URL).getContentText()).parishes;
  if (!everyone.some(function (p) { return 'website' in p; })) {
    Logger.log('The parish list on parishpress.ie has no websites yet (site not redeployed). Try again later.');
    return;
  }
  var parishes = everyone
    .filter(function (p) { return !have[p.key]; })
    .sort(function (a, b) { return (a.found ? 1 : 0) - (b.found ? 1 : 0); }); // missing parishes first
  var todo = parishes.slice(0, FIND_PER_RUN);
  var hubs = hubHosts_(everyone);
  var domainCache = {};
  for (var i = 0; i < todo.length && Date.now() - started < FIND_TIME_LIMIT_MS; i += 20) {
    var batch = todo.slice(i, i + 20);
    var found = findEmailsFor_(batch, hubs);
    var out = batch.map(function (p, j) {
      var f = found[j];
      var check = f.email ? checkDomain_(domainOf_(f.email), domainCache) :
        (p.website ? 'no email found on website' : 'no website');
      return [p.key, p.name, p.diocese_name, f.email, f.page, check, '', 'not sent', '', '', '', f.notes || ''];
    });
    tab.getRange(tab.getLastRow() + 1, 1, out.length, OUTREACH_HEADERS.length).setValues(out);
    SpreadsheetApp.flush();
  }
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'findParishEmails') ScriptApp.deleteTrigger(t);
  });
  markSharedAddresses_(tab);
  var left = readOutreach_(tab).length;
  if (parishes.length > todo.length || Date.now() - started >= FIND_TIME_LIMIT_MS) {
    ScriptApp.newTrigger('findParishEmails').timeBased().after(60 * 1000).create();
    Logger.log('Batch done (' + left + ' parishes in the list). Carrying on in a minute.');
  } else {
    Logger.log('All parishes looked at. ' + summary_(tab) + ' Sheet: ' + book.getUrl());
  }
}

/** Checks the domain of every address that has no check yet (e.g. typed in by hand). */
function checkAddresses() {
  var tab = outreachTab_(sendersBook_());
  var cache = {};
  readOutreach_(tab).forEach(function (r) {
    var email = emailAddress_(r.email);
    if (email && (!r.check || /no email found|no website/.test(r.check))) {
      tab.getRange(r.row, COL.check).setValue(checkDomain_(domainOf_(email), cache));
    }
  });
  Logger.log(summary_(tab));
}

/** Sends the request to rows marked "yes" that have not had it. Frank runs this. */
function sendRequests() {
  if (new Date() < FIRST_SEND) throw new Error('Parish emails start on ' + dmy_(FIRST_SEND) + '. Nothing was sent.');
  var tab = outreachTab_(sendersBook_());
  var sent = 0;
  readOutreach_(tab).some(function (r) {
    if (sent >= SEND_PER_RUN) return true;
    if (!isYes_(r.send) || (r.status && r.status !== 'not sent') || r.check !== 'ok') return false;
    var email = emailAddress_(r.email);
    if (!email) return false;
    GmailApp.sendEmail(email, REQUEST_SUBJECT, fillIn_(REQUEST_BODY, r.parish, r), sendOptions_());
    var now = new Date();
    tab.getRange(r.row, COL.status, 1, 2).setValues([['sent', now]]);
    tab.getRange(r.row, COL.news).setValue('request sent ' + dmy_(now));
    sent += 1;
    return false;
  });
  Logger.log('Sent ' + sent + ' request(s). ' + summary_(tab));
}

/** ONE follow-up to rows that never answered after FOLLOW_UP_DAYS days. Frank runs this. */
function sendFollowUps() {
  var tab = outreachTab_(sendersBook_());
  var sent = 0;
  readOutreach_(tab).some(function (r) {
    if (sent >= SEND_PER_RUN) return true;
    if (!needsFollowUp_(r, new Date())) return false;
    GmailApp.sendEmail(emailAddress_(r.email), FOLLOW_UP_SUBJECT, fillIn_(FOLLOW_UP_BODY, r.parish, r), sendOptions_());
    var now = new Date();
    tab.getRange(r.row, COL.status).setValue('follow-up sent');
    tab.getRange(r.row, COL.followUp).setValue(now);
    tab.getRange(r.row, COL.news).setValue('follow-up sent ' + dmy_(now));
    sent += 1;
    return false;
  });
  Logger.log('Sent ' + sent + ' follow-up(s). ' + summary_(tab));
}

// ── Called every 15 minutes from checkBulletinEmails() ─────────────────

function trackOutreach_(book) {
  var tab = book.getSheetByName(OUTREACH_TAB);
  if (!tab || tab.getLastRow() < 2) return;
  var rows = readOutreach_(tab);
  var byEmail = {};
  var earliest = null;
  rows.forEach(function (r) {
    var e = emailAddress_(r.email);
    if (!e || !(isDate_(r.sent))) return;
    byEmail[e] = r;
    if (!earliest || r.sent < earliest) earliest = r.sent;
  });
  if (!earliest) return;
  var days = Math.min(60, Math.ceil((Date.now() - earliest.getTime()) / 86400000) + 1);

  // "Not delivered" replies from mail servers.
  GmailApp.search('from:(mailer-daemon OR postmaster) newer_than:' + days + 'd', 0, 100).forEach(function (t) {
    t.getMessages().forEach(function (m) {
      if (/delay|delayed|incomplete|will retry/i.test(m.getSubject() || '')) return;
      bouncedAddresses_(m.getHeader('X-Failed-Recipients'), m.getPlainBody(), byEmail).forEach(function (e) {
        update_(tab, byEmail[e], 'bounced (dead address)', 'not delivered ' + dmy_(m.getDate()));
      });
    });
  });

  // Anything a parish sent back after our email, to digitaladmin@ or bulletins@.
  GmailApp.search('newer_than:' + days + 'd -from:me -from:mailer-daemon -from:postmaster', 0, 200).forEach(function (t) {
    if (t.getLastMessageDate() < earliest) return;
    t.getMessages().forEach(function (m) {
      var r = byEmail[emailAddress_(m.getFrom())];
      if (!r || m.getDate() < r.sent) return;
      var auto = isAutoReply_(m.getSubject() || '') || !!m.getHeader('Auto-Submitted') &&
        m.getHeader('Auto-Submitted') !== 'no';
      update_(tab, r, auto ? 'auto-reply (address works)' : 'replied',
        (auto ? 'automatic reply ' : 'replied ') + dmy_(m.getDate()));
    });
  });

  // Quiet for FOLLOW_UP_DAYS days.
  var now = new Date();
  rows.forEach(function (r) {
    if (r.status === 'sent' && isDate_(r.sent) && now - r.sent >= FOLLOW_UP_DAYS * 86400000) {
      update_(tab, r, 'no reply yet', '');
    }
  });
}

/** handleMessage_() calls this when a newsletter from these parishes was saved. */
function markSendingNewsletters_(book, keys, when) {
  var tab = book.getSheetByName(OUTREACH_TAB);
  if (!tab || tab.getLastRow() < 2) return;
  readOutreach_(tab).forEach(function (r) {
    if (keys.indexOf(r.key) >= 0) update_(tab, r, 'sending newsletters', 'newsletter saved ' + dmy_(when));
  });
}

// ── January 2027 trial (Raphoe, Derry, Down & Connor) ──────────────────

/** Marks the trial parishes "yes" and fills in their page link and P.S. Sends nothing. Safe to run again. */
function loadTrialList() {
  var trial = JSON.parse(UrlFetchApp.fetch(TRIAL_LIST_URL).getContentText()).parishes;
  var tab = outreachTab_(sendersBook_());
  var rows = readOutreach_(tab);
  var byKey = {};
  rows.forEach(function (r) { byKey[r.key] = r; });
  var marked = 0, added = 0;
  trial.forEach(function (t) {
    var keys = [t.parish_key].concat(t.merged_keys || []);
    var r = null;
    for (var i = 0; i < keys.length && !r; i++) r = byKey[keys[i]] || null;
    if (!r) {
      tab.appendRow([t.parish_key, t.parish_name, t.diocese, '', '', 'no email found yet', '', 'not sent', '', '', '', t.detail || '']);
      r = { row: tab.getLastRow(), key: t.parish_key, status: 'not sent' };
      added++;
    }
    if (!r.status || r.status === 'not sent') tab.getRange(r.row, COL.send).setValue('yes');
    tab.getRange(r.row, COL.page, 1, 2).setValues([[t.page_url || '', r.ps || t.ps || '']]);
    marked++;
  });
  Logger.log('Trial list: ' + marked + ' parishes marked yes (' + added + ' new rows with no email yet). ' +
    'Nothing is sent before ' + dmy_(FIRST_SEND) + '. ' + summary_(tab));
}

/** For trial parishes with a website and no P.S. yet: "https" when it has no secure address, "slow" when slow 3 times. */
function checkTrialWebsites() {
  var trial = JSON.parse(UrlFetchApp.fetch(TRIAL_LIST_URL).getContentText()).parishes;
  var site = {};
  trial.forEach(function (t) { if (/^https?:\/\//.test(t.website || '') && !/facebook\.com/.test(t.website)) site[t.parish_key] = t.website; });
  var tab = outreachTab_(sendersBook_());
  var done = 0;
  readOutreach_(tab).forEach(function (r) {
    var url = site[r.key];
    if (!url || r.ps) return;
    var host = url.replace(/^https?:\/\//, '').split('/')[0];
    var verdict = '';
    try {
      var res = UrlFetchApp.fetch('https://' + host + '/', { muteHttpExceptions: true, followRedirects: true });
      if (res.getResponseCode() >= 400) verdict = 'https';
    } catch (e) {
      verdict = 'https';
    }
    if (!verdict) {
      var slow = 0;
      for (var i = 0; i < 3; i++) {
        var t0 = Date.now();
        try { UrlFetchApp.fetch('https://' + host + '/', { muteHttpExceptions: true }); } catch (e) { /* counted below */ }
        if (Date.now() - t0 > 5000) slow++;
      }
      if (slow === 3) verdict = 'slow';
    }
    if (verdict) tab.getRange(r.row, COL.ps).setValue(verdict);
    done++;
  });
  Logger.log('Checked ' + done + ' trial websites.');
}

/** POST {"action":"outreach_click","key":...} from the parish's page when opened from our email. */
function outreachClick_(body) {
  var key = String(body && body.key || '');
  if (!/^[a-z0-9_-]{2,80}$/.test(key)) return json_({ status: 'ok' });
  var tab = sendersBook_().getSheetByName(OUTREACH_TAB);
  if (!tab) return json_({ status: 'ok' });
  readOutreach_(tab).some(function (r) {
    if (r.key !== key || !isDate_(r.sent)) return false;
    var m = String(r.clicked).match(/\((\d+)\)$/);
    var first = r.clicked ? String(r.clicked).replace(/\s*\(\d+\)$/, '') : dmy_(new Date());
    tab.getRange(r.row, COL.clicked).setValue(first + ' (' + ((m ? Number(m[1]) : (r.clicked ? 1 : 0)) + 1) + ')');
    update_(tab, r, 'clicked (someone read it)', 'opened their page ' + dmy_(new Date()));
    return true;
  });
  return json_({ status: 'ok' });
}

// ── Sheet helpers ───────────────────────────────────────────────────────

function outreachTab_(book) {
  var tab = book.getSheetByName(OUTREACH_TAB) || book.insertSheet(OUTREACH_TAB);
  if (tab.getLastRow() === 0 || tab.getRange(1, OUTREACH_HEADERS.length).getValue() !== OUTREACH_HEADERS[OUTREACH_HEADERS.length - 1]) {
    tab.getRange(1, 1, 1, OUTREACH_HEADERS.length).setValues([OUTREACH_HEADERS]).setFontWeight('bold');
    tab.setFrozenRows(1);
    tab.getRange('I2:J').setNumberFormat('dd/mm/yyyy');
  }
  return tab;
}

function readOutreach_(tab) {
  if (tab.getLastRow() < 2) return [];
  return tab.getRange(2, 1, tab.getLastRow() - 1, OUTREACH_HEADERS.length).getValues().map(function (v, i) {
    return { row: i + 2, key: String(v[0]), parish: v[1], email: String(v[3] || ''), check: String(v[5] || ''),
      send: v[6], status: String(v[7] || ''), sent: v[8], followUp: v[9],
      page: String(v[12] || ''), ps: String(v[13] || ''), clicked: String(v[14] || '') };
  }).filter(function (r) { return r.key; });
}

function update_(tab, r, status, news) {
  if (!r || (STATUS_RANK[status] || 0) <= (STATUS_RANK[r.status] || 0)) return;
  tab.getRange(r.row, COL.status).setValue(status);
  if (news) tab.getRange(r.row, COL.news).setValue(news);
  r.status = status;
}

function summary_(tab) {
  var counts = {};
  readOutreach_(tab).forEach(function (r) {
    var k = r.status && r.status !== 'not sent' ? r.status : (r.check === 'ok' ? 'address ready' : r.check || 'no address');
    counts[k] = (counts[k] || 0) + 1;
  });
  return Object.keys(counts).sort().map(function (k) { return k + ': ' + counts[k]; }).join(', ') + '.';
}

function sendOptions_() {
  var opts = { name: 'Frank — Parish Press', replyTo: EMAIL_ADDRESS };
  try {
    if (GmailApp.getAliases().map(function (a) { return a.toLowerCase(); }).indexOf(EMAIL_ADDRESS) >= 0) {
      opts.from = EMAIL_ADDRESS;
    }
  } catch (e) { /* send from the account itself; replies still go to bulletins@ */ }
  return opts;
}

// ── Finding addresses on websites ───────────────────────────────────────

function findEmailsFor_(parishes, hubs) {
  hubs = hubs || {};
  var results = parishes.map(function () { return { email: '', page: '', notes: '' }; });
  var homeIdx = [];
  var homeReqs = [];
  parishes.forEach(function (p, i) {
    if (!p.website) return;
    homeIdx.push(i);
    // A page on a diocese's site shared by many parishes: read only this parish's own page,
    // never the diocese homepage (its address is the diocese office's).
    homeReqs.push(fetchRequest_(hubs[hostOf_(p.website)] ? p.website : siteRoot_(p.website)));
  });
  var homes = safeFetchAll_(homeReqs);
  // Sites given as http://: does the secure https:// version work at all?
  var httpIdx = [];
  var httpsReqs = [];
  homeIdx.forEach(function (i) {
    var w = parishes[i].website;
    if (/^http:\/\//i.test(w) && !hubs[hostOf_(w)]) {
      httpIdx.push(i); httpsReqs.push(fetchRequest_(siteRoot_(w).replace(/^http:/i, 'https:')));
    }
  });
  var httpsOk = {};
  safeFetchAll_(httpsReqs).forEach(function (res, n) { httpsOk[httpIdx[n]] = !!(res && res.html); });
  var nextIdx = [];
  var nextReqs = [];
  var htmlSoFar = {};
  homes.forEach(function (res, n) {
    var i = homeIdx[n];
    var p = parishes[i];
    var html = res ? res.html : '';
    if (hubs[hostOf_(p.website)]) {
      htmlSoFar[i] = [{ url: p.website, html: stripChrome_(html) }];
      return;
    }
    results[i].notes = res ? websiteNotes_(html, p.website, i in httpsOk ? httpsOk[i] : true, new Date().getFullYear())
      : 'website did not open';
    htmlSoFar[i] = [{ url: siteRoot_(p.website), html: html }];
    if (p.website !== siteRoot_(p.website)) {
      nextIdx.push(i); nextReqs.push(fetchRequest_(p.website));
    }
    contactLinks_(html, siteRoot_(p.website)).forEach(function (u) {
      nextIdx.push(i); nextReqs.push(fetchRequest_(u));
    });
  });
  safeFetchAll_(nextReqs).forEach(function (res, n) {
    if (res) htmlSoFar[nextIdx[n]].push({ url: res.url, html: res.html });
  });
  Object.keys(htmlSoFar).forEach(function (i) {
    var host = hostOf_(parishes[i].website);
    var best = null;
    htmlSoFar[i].forEach(function (pg) {
      emailsInHtml_(pg.html).forEach(function (e) {
        var s = scoreEmail_(e, host);
        if (s > -50 && (!best || s > best.score)) best = { email: e, page: pg.url, score: s };
      });
    });
    if (best) { results[i].email = best.email; results[i].page = best.page; }
  });
  return results;
}

function fetchRequest_(url) {
  return { url: url, muteHttpExceptions: true, followRedirects: true, validateHttpsCertificates: false,
    headers: { 'User-Agent': 'Mozilla/5.0 (compatible; ParishPress/1.0; +https://www.parishpress.ie)' } };
}

/** fetchAll that never throws: one bad site must not stop the batch. */
function safeFetchAll_(reqs) {
  if (!reqs.length) return [];
  var out;
  try {
    out = UrlFetchApp.fetchAll(reqs);
  } catch (e) {
    out = reqs.map(function (r) {
      try { return UrlFetchApp.fetch(r.url, r); } catch (err) { return null; }
    });
  }
  return out.map(function (res, i) {
    if (!res || res.getResponseCode() >= 400) return null;
    var html = '';
    try { html = res.getContentText().slice(0, 600000); } catch (e) { return null; }
    return { url: reqs[i].url, html: html };
  });
}

/** Run once to empty the Mailing list tab and stop the finder (e.g. before a fresh run). */
function resetMailingList() {
  var lock = LockService.getScriptLock();
  // Waits for a running finder batch to finish (up to 5½ minutes), then stops the rest.
  if (!lock.tryLock(330000)) throw new Error('The finder is still running. Wait a few minutes and try again.');
  try {
    resetMailingListLocked_();
  } finally {
    lock.releaseLock();
  }
}

function resetMailingListLocked_() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'findParishEmails') ScriptApp.deleteTrigger(t);
  });
  var tab = outreachTab_(sendersBook_());
  var sent = readOutreach_(tab).some(function (r) { return isDate_(r.sent); });
  if (sent) throw new Error('Some rows have been emailed already — not clearing the list.');
  if (tab.getLastRow() > 1) tab.deleteRows(2, tab.getLastRow() - 1);
  Logger.log('Mailing list emptied. Run findParishEmails to start again.');
}

/** Rows whose address turns up for 3+ parishes are an office address, not the parish's. */
function markSharedAddresses_(tab) {
  var rows = readOutreach_(tab);
  // Rows filled before a filter improved: drop addresses that are now judged junk (schools, templates).
  var foundOn = tab.getLastRow() > 1 ? tab.getRange(2, COL.foundOn, tab.getLastRow() - 1, 1).getValues() : [];
  rows.forEach(function (r) {
    var e = emailAddress_(r.email);
    if (e && !isDate_(r.sent) && scoreEmail_(e, hostOf_(String((foundOn[r.row - 2] || [''])[0]))) <= -50) {
      tab.getRange(r.row, COL.email, 1, 3).setValues([['', '', 'no email found on website (dropped ' + e + ')']]);
      r.email = '';
      r.check = 'no email found on website';
    }
  });
  var count = sharedCounts_(rows.map(function (r) { return emailAddress_(r.email); }));
  rows.forEach(function (r) {
    var e = emailAddress_(r.email);
    if (e && count[e] >= 3 && r.check === 'ok') {
      tab.getRange(r.row, COL.check).setValue('shared by ' + count[e] + ' parishes (office address?)');
    }
  });
}

// ── Pure helpers (tested by emailin_selftest.js) ───────────────────────

/**
 * Plain notes on a parish website's condition, for Frank's offer of help:
 * not secure (http only), last updated long ago, out-of-date WordPress/Joomla,
 * old site builders, not made for phones. Empty when nothing stands out.
 */
function websiteNotes_(html, url, httpsWorks, thisYear) {
  html = String(html || '');
  var notes = [];
  if (/^http:\/\//i.test(url) && !httpsWorks) notes.push('not secure (no https)');
  var years = [];
  var re = /(?:©|&copy;|&#169;|copyright)[^<]{0,40}?((?:19|20)\d\d)(?:\s*[-–]\s*((?:19|20)\d\d))?/gi;
  var m;
  while ((m = re.exec(html))) years.push(parseInt(m[2] || m[1], 10));
  if (years.length) {
    var newest = Math.max.apply(null, years);
    if (newest <= thisYear - 3) notes.push('copyright ' + newest + ' (not updated since?)');
  }
  var gen = (html.match(/<meta[^>]+name=["']generator["'][^>]+content=["']([^"']+)["']/i) ||
             html.match(/<meta[^>]+content=["']([^"']+)["'][^>]+name=["']generator["']/i) || [])[1] || '';
  var wp = gen.match(/WordPress\s+(\d+)\.(\d+)/i);
  if (wp && parseInt(wp[1], 10) < 6) notes.push('old WordPress ' + wp[1] + '.' + wp[2]);
  var joomla = gen.match(/Joomla!?\s*(\d+(?:\.\d+)?)/i);
  if (joomla && parseFloat(joomla[1]) < 4) notes.push('old Joomla ' + joomla[1]);
  if (/FrontPage|Dreamweaver|iWeb|Microsoft Word|Publisher/i.test(gen)) notes.push('built with ' + gen.split(/\s/)[0] + ' (very old)');
  if (html.length > 500 && !/<meta[^>]+name=["']viewport["']/i.test(html)) notes.push('not made for phones');
  if (/<frameset|<marquee|<blink/i.test(html)) notes.push('1990s-style page');
  return notes.join('; ');
}

function sharedCounts_(emails) {
  var count = {};
  emails.forEach(function (e) { if (e) count[e] = (count[e] || 0) + 1; });
  return count;
}

/** Websites (hosts) that 3 or more parishes share: a diocese site with a page per parish. */
function hubHosts_(parishes) {
  var count = {};
  parishes.forEach(function (p) {
    var h = hostOf_(p.website);
    if (h) count[h] = (count[h] || 0) + 1;
  });
  var out = {};
  Object.keys(count).forEach(function (h) { if (count[h] >= 3) out[h] = true; });
  return out;
}

/** Drops the header, footer and side menus, where a diocese site puts its own office address. */
function stripChrome_(html) {
  return String(html || '')
    .replace(/<header\b[\s\S]*?<\/header>/gi, ' ')
    .replace(/<footer\b[\s\S]*?<\/footer>/gi, ' ')
    .replace(/<nav\b[\s\S]*?<\/nav>/gi, ' ')
    .replace(/<aside\b[\s\S]*?<\/aside>/gi, ' ');
}


function siteRoot_(url) {
  var m = String(url || '').match(/^(https?:\/\/[^\/?#]+)/i);
  return m ? m[1] + '/' : '';
}

function hostOf_(url) {
  var m = String(url || '').match(/^https?:\/\/([^\/?#:]+)/i);
  return m ? m[1].toLowerCase().replace(/^www\./, '') : '';
}

function domainOf_(email) {
  return String(email || '').split('@')[1] || '';
}

/** Cloudflare hides addresses as data-cfemail="<hex>"; this undoes it. */
function decodeCfEmail_(hex) {
  hex = String(hex || '');
  if (!/^[0-9a-f]{4,}$/i.test(hex) || hex.length % 2) return '';
  var key = parseInt(hex.substr(0, 2), 16);
  var s = '';
  for (var i = 2; i < hex.length; i += 2) s += String.fromCharCode(parseInt(hex.substr(i, 2), 16) ^ key);
  return s;
}

var EMAIL_RE_ = /[a-z0-9._%+\-]+@[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.[a-z]{2,}/ig;

function emailsInHtml_(html) {
  html = String(html || '');
  var found = [];
  var m;
  var cf = /data-cfemail="([0-9a-f]+)"|\/cdn-cgi\/l\/email-protection#([0-9a-f]+)/ig;
  while ((m = cf.exec(html))) found.push(decodeCfEmail_(m[1] || m[2]));
  var text = html
    .replace(/&#64;|&#x40;|&commat;/gi, '@').replace(/&#46;|&period;/gi, '.')
    .replace(/%40/g, '@')
    .replace(/\s*[\[\(\{]\s*at\s*[\]\)\}]\s*/gi, '@')
    .replace(/\s*[\[\(\{]\s*dot\s*[\]\)\}]\s*/gi, '.');
  (text.match(EMAIL_RE_) || []).forEach(function (e) { found.push(e); });
  var seen = {};
  return found.map(function (e) { return e.toLowerCase().replace(/^mailto:/, '').replace(/\.$/, ''); })
    .filter(function (e) {
      if (!e || seen[e] || !/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/.test(e)) return false;
      seen[e] = true;
      return true;
    });
}

function scoreEmail_(email, siteHost) {
  var local = email.split('@')[0];
  var domain = domainOf_(email);
  if (/\.(png|jpe?g|gif|webp|svg|css|js)$/.test(email) || /@\d+x\./.test(email)) return -100;
  if (/(^|\.)(example\.(com|org)|domain\.com|email\.com|yourdomain|sentry|wixpress\.com|sentry\.io|godaddy|wordpress\.(com|org)|squarespace\.com|schema\.org|w3\.org)$/.test(domain)) return -100;
  if (/(^|\.)(mysite|yoursite|yourwebsite|site|website|mydomain|company|test)\.(com|ie|org|net)$/.test(domain)) return -100;
  // Schools listed on parish pages are not the parish office.
  if (/\.sch\.uk$|school|scoil|(^|\.)ns\.ie$|nationalschool/.test(domain) || /^(principal|school|scoil|secretary\.school)/.test(local)) return -70;
  if (/^(no-?reply|donotreply|privacy|gdpr|abuse|postmaster|hostmaster|dpo|safeguarding|designated|childprotection)/.test(local)) return -60;
  var score = 0;
  var bareSite = siteHost.replace(/^www\./, '');
  if (bareSite && (domain === bareSite || domain.slice(-bareSite.length - 1) === '.' + bareSite)) score += 3;
  if (/office|parish|secretar|admin|info|newsletter|bulletin|contact|enquir|presbytery|church/.test(local)) score += 2;
  if (/webmaster|web|design|tech|site/.test(local)) score -= 3;
  return score;
}

function contactLinks_(html, root) {
  var out = [];
  var re = /<a\b[^>]*href=["']([^"'#]+)["'][^>]*>([\s\S]*?)<\/a>/ig;
  var m;
  var host = hostOf_(root);
  while ((m = re.exec(String(html || ''))) && out.length < 2) {
    var href = m[1];
    var label = m[2].replace(/<[^>]+>/g, ' ');
    if (!/contact|about|find.?us|office|get.?in.?touch/i.test(href + ' ' + label)) continue;
    if (/^mailto:|^tel:|facebook|twitter|instagram/i.test(href)) continue;
    var abs = /^https?:/i.test(href) ? href : root.replace(/\/$/, '') + '/' + href.replace(/^\.?\//, '');
    if (hostOf_(abs) !== host || out.indexOf(abs) >= 0) continue;
    out.push(abs);
  }
  return out;
}

/** Addresses named in a "not delivered" reply that we actually sent to. */
function bouncedAddresses_(failedHeader, body, byEmail) {
  var named = [];
  String(failedHeader || '').split(/[,\s]+/).forEach(function (e) { if (e) named.push(e.toLowerCase()); });
  (String(body || '').match(EMAIL_RE_) || []).forEach(function (e) { named.push(e.toLowerCase()); });
  var seen = {};
  return named.filter(function (e) {
    if (seen[e] || !byEmail[e]) return false;
    seen[e] = true;
    return true;
  });
}

function needsFollowUp_(r, now) {
  return (r.status === 'sent' || r.status === 'no reply yet') && isDate_(r.sent) && !r.followUp &&
    now - r.sent >= FOLLOW_UP_DAYS * 86400000 && !!emailAddress_(r.email);
}

function isYes_(v) {
  return /^\s*(yes|y|true|✓|x)\s*$/i.test(String(v === true ? 'yes' : v || ''));
}

/** Reading Google's public DNS answer for a domain: 'ok' | 'dead domain' | 'no mail server'. */
function domainVerdict_(mxJson, aJson) {
  if (mxJson && mxJson.Status === 3) return 'dead domain';
  var hasMx = mxJson && mxJson.Status === 0 && (mxJson.Answer || []).some(function (a) {
    return a.type === 15 && !/^0\s+\.$/.test(String(a.data || '').trim());
  });
  if (hasMx) return 'ok';
  var hasA = aJson && aJson.Status === 0 && (aJson.Answer || []).some(function (a) { return a.type === 1; });
  return hasA ? 'ok' : 'no mail server';
}

function checkDomain_(domain, cache) {
  domain = String(domain || '').toLowerCase();
  if (!domain) return '';
  if (cache && cache[domain]) return cache[domain];
  var ask = function (type) {
    try {
      var res = UrlFetchApp.fetch('https://dns.google/resolve?name=' + encodeURIComponent(domain) + '&type=' + type,
        { muteHttpExceptions: true });
      return res.getResponseCode() === 200 ? JSON.parse(res.getContentText()) : null;
    } catch (e) { return null; }
  };
  var mx = ask('MX');
  var verdict = mx ? domainVerdict_(mx, mx.Status === 0 ? ask('A') : null) : 'could not check';
  if (cache) cache[domain] = verdict;
  return verdict;
}

function dmy_(d) {
  return Utilities.formatDate(d, 'Europe/Dublin', 'dd/MM/yyyy');
}

function isDate_(v) {
  return Object.prototype.toString.call(v) === '[object Date]' && !isNaN(v.getTime());
}
