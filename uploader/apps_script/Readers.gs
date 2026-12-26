/**
 * Parish Press reader email (Google Apps Script, same project as Code.gs).
 *
 * One weekly email per diocese, sent as "Parish Press <bulletins@parishpress.ie>"
 * on Sunday evening once that diocese's page shows this Sunday's date.
 * Readers who signed up on a parish page (a Parish is stored) get ONLY that
 * parish's newsletter instead (Frank, 15/12/2026): sent once a week, on Sunday
 * evening if the parish page already shows this week's newsletter, otherwise by
 * the 15-minute job as soon as it does, until the week ends (next Sunday 18:00).
 * Every email is sent to one reader at a time, so it carries that reader's own
 * one-tap unsubscribe link and the List-Unsubscribe headers that make Gmail and
 * Outlook show their own "Unsubscribe" button (people leave instead of
 * reporting spam). Unsubscribes take effect at once; bounces stop at once.
 *
 * The list lives only in the private sheet "Parish Press readers (private)" —
 * never in the public repository. Sign-ups need a confirm click (double opt-in).
 * Nothing is ever sent to readers by setup or tests: sendRelaunch() and the
 * weekly trigger are the only senders, and both need READER_SENDING = on.
 *
 * Uses from Code.gs: json_(), fail_(). From EmailIn.gs: EMAIL_ADDRESS.
 * Needs the Gmail advanced service (Services → Gmail API).
 * Setup: uploader/READER_EMAIL_SETUP.md.
 */

var READERS_SHEET_NAME = 'Parish Press readers (private)';
var READER_FROM_NAME = 'Parish Press';
var SITE = 'https://www.parishpress.ie';
var READER_PAGE = SITE + '/email/';
// The uploader web app (same deployment as the upload page; docs/upload/config.js).
var WEB_APP_URL = 'https://script.google.com/macros/s/AKfycbwXlNQQiaey6t9q6AuppbUVilWBMBSJsb5DX4LjFeSQYgrHKF7XYeKQTAPp4NoE_EtEFQ/exec';
var UNSUB_MAILTO = 'bulletins+unsubscribe@parishpress.ie';
var READER_HEADERS = ['Email', 'Diocese', 'Status', 'Token', 'Added', 'Confirmed', 'Unsubscribed', 'Source', 'Last sent',
  'Parish', 'Reminded', 'Parish page', 'Parish week sent'];   // 16/12/2026: new columns are only ever added AFTER 'Last sent'
var PARISH_FETCHES_PER_RUN = 60;   // distinct parish pages fetched per run (UrlFetch quota)
var PARISH_SENDS_PER_RUN = 150;    // parish emails per 15-minute run; the rest go in the next run
var REMINDER_AFTER_HOURS = 24;     // one reminder to a pending website sign-up, at least this long after it
var REMINDER_MAX_AGE_DAYS = 14;     // ...and never to an old pending row (nobody gets a surprise months later)
var REMINDERS_PER_RUN = 40;
var READER_DIOCESES = {  // every diocese page has a sign-up box (07/12/2026); generated from harvester/hero_slides.py
  "achonry": {"name": "Achonry", "page": "dioceses/achonry/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/BallaghaderreenCathedral.jpg/1280px-BallaghaderreenCathedral.jpg", "place": "Cathedral of the Annunciation and St Nathy, Ballaghaderreen", "credit": "JohnArmagh / Wikimedia Commons / CC BY-SA 3.0"},
  "ardagh-and-clonmacnoise": {"name": "Ardagh and Clonmacnoise", "page": "dioceses/ardagh-and-clonmacnoise/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c7/St_Mel%27s_Cathedral%2C_Longford_%2816168208807%29.jpg/1280px-St_Mel%27s_Cathedral%2C_Longford_%2816168208807%29.jpg", "place": "St Mel's Cathedral, Longford", "credit": "J.W Photographic Collection / Wikimedia Commons / CC BY 2.0"},
  "armagh": {"name": "Armagh", "page": "dioceses/armagh/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d3/Armagh_Roman_Catholic_Cathedral_of_St._Patrick_2013_09_24.jpg/1280px-Armagh_Roman_Catholic_Cathedral_of_St._Patrick_2013_09_24.jpg", "place": "St Patrick's Cathedral, Armagh", "credit": "Andreas F. Borchert / Wikimedia Commons / CC BY-SA 3.0"},
  "cashel-and-emly": {"name": "Cashel and Emly", "page": "dioceses/cashel-and-emly/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/Thurles_-_Cathedral_of_the_Assumption%2C_Thurles_-_20200803112839.jpg/1280px-Thurles_-_Cathedral_of_the_Assumption%2C_Thurles_-_20200803112839.jpg", "place": "Cathedral of the Assumption, Thurles", "credit": "Dieglop / Wikimedia Commons / CC BY-SA 4.0"},
  "clogher": {"name": "Clogher", "page": "dioceses/clogher/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/St_Macartans_Cathedral_Monaghan_Ireland.jpg/1280px-St_Macartans_Cathedral_Monaghan_Ireland.jpg", "place": "St Macartan's Cathedral, Monaghan", "credit": "Whoisjohngalt / Wikimedia Commons / CC BY-SA 4.0"},
  "clonfert": {"name": "Clonfert", "page": "dioceses/clonfert/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/af/Loughrea_Cathedral.jpg/1280px-Loughrea_Cathedral.jpg", "place": "St Brendan's Cathedral, Loughrea", "credit": "Vanessa Kennedy / Wikimedia Commons / CC BY 2.0"},
  "cloyne": {"name": "Cloyne", "page": "dioceses/cloyne/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d4/St_Colman%27s_Cathedral%2C_Cobh.jpg/1280px-St_Colman%27s_Cathedral%2C_Cobh.jpg", "place": "St Colman's Cathedral, Cobh", "credit": "DeFacto / Wikimedia Commons / CC BY-SA 4.0"},
  "cork-and-ross": {"name": "Cork and Ross", "page": "dioceses/cork-and-ross/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ea/Cathedral_of_St._Mary_and_St._Anne%2C_Cork.jpg/1280px-Cathedral_of_St._Mary_and_St._Anne%2C_Cork.jpg", "place": "Cathedral of St Mary and St Anne, Cork", "credit": "William Murphy / Wikimedia Commons / CC BY-SA 2.0"},
  "derry": {"name": "Derry", "page": "dioceses/derry/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/Derry_St._Eugene%27s_Cathedral_2019_09_29.jpg/1280px-Derry_St._Eugene%27s_Cathedral_2019_09_29.jpg", "place": "St Eugene's Cathedral, Derry", "credit": "Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0"},
  "down-and-connor": {"name": "Down & Connor", "page": "dioceses/down-and-connor/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c0/BELFAST%2C_St_Peter%27s_Cathedral_Ext_%2851103078079%29.jpg/1280px-BELFAST%2C_St_Peter%27s_Cathedral_Ext_%2851103078079%29.jpg", "place": "St Peter's Cathedral, Belfast", "credit": "The National Churches Trust / Wikimedia Commons / CC BY 2.0"},
  "dromore": {"name": "Dromore", "page": "dioceses/dromore/", "photo": "https://upload.wikimedia.org/wikipedia/commons/e/e0/Newry_Cathedral_-_geograph.org.uk_-_1497510.jpg", "place": "Cathedral of St Patrick and St Colman, Newry", "credit": "Henry Clark / Wikimedia Commons / CC BY-SA 2.0"},
  "dublin": {"name": "Dublin", "page": "dioceses/dublin/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9e/St_Mary%27s_Pro-Cathedral_Interior%2C_Dublin%2C_Ireland_-_Diliff.jpg/1280px-St_Mary%27s_Pro-Cathedral_Interior%2C_Dublin%2C_Ireland_-_Diliff.jpg", "place": "St Mary's Pro-Cathedral, Dublin", "credit": "Diliff / Wikimedia Commons / CC BY-SA 3.0"},
  "elphin": {"name": "Elphin", "page": "dioceses/elphin/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2c/County_Sligo_-_Cathedral_of_the_Immaculate_Conception%2C_Sligo_-_20240616012546.jpg/1280px-County_Sligo_-_Cathedral_of_the_Immaculate_Conception%2C_Sligo_-_20240616012546.jpg", "place": "Cathedral of the Immaculate Conception, Sligo", "credit": "Olliebailie / Wikimedia Commons / CC BY-SA 4.0"},
  "ferns": {"name": "Ferns", "page": "dioceses/ferns/", "photo": "https://upload.wikimedia.org/wikipedia/commons/4/47/St_Aidan%27s_Cathedral%2C_Enniscorthy_-_geograph.org.uk_-_1543592.jpg", "place": "St Aidan's Cathedral, Enniscorthy", "credit": "Eirian Evans / Wikimedia Commons / CC BY-SA 2.0"},
  "galway-kilmacduagh-and-kilfenora": {"name": "Galway Kilmacduagh and Kilfenora", "page": "dioceses/galway-kilmacduagh-and-kilfenora/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fa/Galway_Cathedral_(6915116802).jpg/1280px-Galway_Cathedral_(6915116802).jpg", "place": "Cathedral of Our Lady Assumed into Heaven and St Nicholas, Galway", "credit": "Miguel Mendez / Wikimedia Commons / CC BY 2.0"},
  "kerry": {"name": "Kerry", "page": "dioceses/kerry/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Killarney_-_St._Mary%27s_Cathedral_-_20170430213818.jpg/1280px-Killarney_-_St._Mary%27s_Cathedral_-_20170430213818.jpg", "place": "St Mary's Cathedral, Killarney", "credit": "Dieglop / Wikimedia Commons / CC BY-SA 4.0"},
  "kildare-and-leighlin": {"name": "Kildare and Leighlin", "page": "dioceses/kildare-and-leighlin/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4b/Carlow_Cathedral_-_geograph.org.uk_-_4195280.jpg/1280px-Carlow_Cathedral_-_geograph.org.uk_-_4195280.jpg", "place": "Cathedral of the Assumption, Carlow", "credit": "Humphrey Bolton / Wikimedia Commons / CC BY-SA 2.0"},
  "killala": {"name": "Killala", "page": "dioceses/killala/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/Ballina_St._Muredach%27s_Cathedral_2013_09_14.jpg/1280px-Ballina_St._Muredach%27s_Cathedral_2013_09_14.jpg", "place": "St Muredach's Cathedral, Ballina", "credit": "Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0"},
  "killaloe": {"name": "Killaloe", "page": "dioceses/killaloe/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/Ennis_-_Ennis_Cathedral_-_20180705195117.jpg/1280px-Ennis_-_Ennis_Cathedral_-_20180705195117.jpg", "place": "Cathedral of Saints Peter and Paul, Ennis", "credit": "Ruhrfisch / Wikimedia Commons / CC BY-SA 4.0"},
  "kilmore": {"name": "Kilmore", "page": "dioceses/kilmore/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ae/Cavan_-_Cathedral_of_Saint_Patrick_and_Saint_Felim_-_20231116102819.jpg/1280px-Cavan_-_Cathedral_of_Saint_Patrick_and_Saint_Felim_-_20231116102819.jpg", "place": "Cathedral of St Patrick and St Felim, Cavan", "credit": "Olliebailie / Wikimedia Commons / CC BY-SA 4.0"},
  "limerick": {"name": "Limerick", "page": "dioceses/limerick/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/59/Limerick_-_St_Johns_Cathedral_-_20240120031001.jpg/1280px-Limerick_-_St_Johns_Cathedral_-_20240120031001.jpg", "place": "St John's Cathedral, Limerick", "credit": "Dieglop / Wikimedia Commons / CC BY-SA 4.0"},
  "meath": {"name": "Meath", "page": "dioceses/meath/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/34/Cathedral_of_Christ_the_King%2C_Mullingar%2C_2019.jpg/1280px-Cathedral_of_Christ_the_King%2C_Mullingar%2C_2019.jpg", "place": "Cathedral of Christ the King, Mullingar", "credit": "Scaramanga731 / Wikimedia Commons / CC BY-SA 4.0"},
  "ossory": {"name": "Ossory", "page": "dioceses/ossory/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/54/St_Mary%27s_Cathedral%2C_Kilkenny_-_geograph.org.uk_-_1537876.jpg/1280px-St_Mary%27s_Cathedral%2C_Kilkenny_-_geograph.org.uk_-_1537876.jpg", "place": "St Mary's Cathedral, Kilkenny", "credit": "Eirian Evans / Wikimedia Commons / CC BY-SA 2.0"},
  "raphoe": {"name": "Raphoe", "page": "dioceses/raphoe/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e8/Letterkenny_-_Cathedral_of_St._Eunan_and_St._Columba_-_20190421142600.jpg/1280px-Letterkenny_-_Cathedral_of_St._Eunan_and_St._Columba_-_20190421142600.jpg", "place": "Cathedral of St. Eunan and St. Columba, Letterkenny", "credit": "Dieglop / Wikimedia Commons / CC BY-SA 4.0"},
  "tuam": {"name": "Tuam", "page": "dioceses/tuam/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/Tuam_Cathedral_of_the_Assumption_2009_09_14.jpg/1280px-Tuam_Cathedral_of_the_Assumption_2009_09_14.jpg", "place": "Cathedral of the Assumption, Tuam", "credit": "Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0"},
  "waterford-and-lismore": {"name": "Waterford and Lismore", "page": "dioceses/waterford-and-lismore/", "photo": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/02/Waterford_Holy_Trinity_Cathedral_2014_09_22.jpg/1280px-Waterford_Holy_Trinity_Cathedral_2014_09_22.jpg", "place": "Holy Trinity Cathedral, Waterford", "credit": "Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0"}
};
var SEND_HOURS = [18, 19, 20, 21];       // Sunday, Irish time, after both harvests: send at the first hour the page is ready
var MAX_SENDS_PER_DAY = 1400;             // Workspace allows 2,000 a day for the whole account
var SIGNUPS_PER_HOUR = 60;

// ── Run these from the editor ───────────────────────────────────────────

/** Run once (safe to run again): the private sheet and the hourly/Sunday jobs. Sends nothing. */
function setupReaders() {
  var book = readersBook_();
  ensureHeaders_(book);
  ScriptApp.getProjectTriggers().forEach(function (t) {
    var f = t.getHandlerFunction();
    if (f === 'readerMailJob' || f === 'sundaySendJob') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('readerMailJob').timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger('sundaySendJob').timeBased().everyHours(1).create();
  Logger.log('Ready. Reader list: ' + book.getUrl() + '\nSending is ' +
    (sendingOn_() ? 'ON' : 'OFF (run turnSendingOn when you are ready)') + '.');
}

var IMPORT_FILE_NAME = 'Raphoe subscribers - keep.csv';

/**
 * Adds the old MailerLite readers as active Raphoe readers: from the file
 * "Raphoe subscribers - keep.csv" in your Google Drive (email in column A,
 * diocese in B), or from rows pasted into the Import tab. Sends nothing.
 */
function importReaders() {
  var book = readersBook_();
  var imp = book.getSheetByName('Import');
  var rows = imp.getDataRange().getValues();
  var files = DriveApp.getFilesByName(IMPORT_FILE_NAME);
  if (files.hasNext()) rows = Utilities.parseCsv(files.next().getBlob().getDataAsString('UTF-8'));
  var existing = readerIndex_(book);
  var tab = book.getSheetByName('Readers');
  var now = stamp_();
  var added = 0, skipped = 0;
  rows.forEach(function (r) {
    var email = cleanEmail_(r[0]);
    if (!email) return;                       // header line or blank
    var diocese = String(r[1] || 'raphoe').trim().toLowerCase();
    if (!READER_DIOCESES[diocese]) diocese = 'raphoe';
    if (existing[email + '|' + diocese]) { skipped++; return; }
    tab.appendRow([email, diocese, 'active', newToken_(), now, now, '', 'MailerLite list (2026)', '']);
    existing[email + '|' + diocese] = true;
    added++;
  });
  Logger.log(added + ' readers added, ' + skipped + ' already on the list. You can now clear the Import tab.');
}

/** Sends the relaunch email and one weekly email to YOU only, to check how they look. */
function sendTestToMe() {
  var me = Session.getEffectiveUser().getEmail();
  var fake = { email: me, diocese: 'raphoe', token: 'TEST-ONLY' };
  sendOne_(fake, relaunchEmail_(fake, '[date]'));
  sendOne_(fake, weeklyEmail_(fake, lastSunday_()));
  Logger.log('Two test emails sent to ' + me + '.');
}

/** Frank's switch. Until this is run, nothing is ever sent to readers. */
function turnSendingOn() {
  PropertiesService.getScriptProperties().setProperty('READER_SENDING', 'on');
  Logger.log('Reader sending is ON.');
}

function turnSendingOff() {
  PropertiesService.getScriptProperties().deleteProperty('READER_SENDING');
  Logger.log('Reader sending is OFF.');
}

/** One-off "we're back" email, sent INSTEAD of that diocese's first weekly email, on this Sunday (DD/MM/YYYY). */
var RELAUNCH_DATES = { raphoe: '13/12/2026' };

/** Manual fallback only: sends the relaunch email now. Normally sundaySendJob sends it at 18:00 on the date above. */
function sendRelaunch() {
  var firstSunday = RELAUNCH_DATES.raphoe;
  if (!sendingOn_()) throw new Error('Sending is OFF. Run turnSendingOn first.');
  var props = PropertiesService.getScriptProperties();
  if (props.getProperty('RELAUNCH_SENT|raphoe')) throw new Error('The relaunch email was already sent on ' + props.getProperty('RELAUNCH_SENT|raphoe') + '.');
  var result = sendToDiocese_('raphoe', function (r) { return relaunchEmail_(r, firstSunday); }, 'relaunch');
  if (result.done) props.setProperty('RELAUNCH_SENT|raphoe', stamp_());
  Logger.log('Relaunch: ' + result.sent + ' sent' + (result.done ? '.' : ' so far; run sendRelaunch again to finish.'));
}

// ── Jobs (triggers) ─────────────────────────────────────────────────────

/** Every 15 minutes: unsubscribe emails, bounces, the one confirm reminder, and parish newsletters that have just appeared. */
function readerMailJob() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    var book = readersBook_();
    handleUnsubscribeEmails_(book);
    handleBounces_(book);
    sendReminders_(book);
    sendParishNewsletters_(book, new Date());
  } finally {
    lock.releaseLock();
  }
}

/** Hourly: on Sunday evening, send each diocese's weekly email once its page shows this Sunday. */
function sundaySendJob() {
  if (!sendingOn_()) return;
  var now = new Date();
  if (Utilities.formatDate(now, 'Europe/Dublin', 'u') !== '7') return;     // Sunday only
  var hour = Number(Utilities.formatDate(now, 'Europe/Dublin', 'H'));
  if (SEND_HOURS.indexOf(hour) < 0) return;
  var sunday = Utilities.formatDate(now, 'Europe/Dublin', 'dd/MM/yyyy');
  var props = PropertiesService.getScriptProperties();
  Object.keys(READER_DIOCESES).forEach(function (key) {
    var flag = 'WEEKLY_SENT|' + key + '|' + sunday;
    if (props.getProperty(flag)) return;
    if (!pageShowsDate_(READER_DIOCESES[key].page, sunday)) {
      if (hour === SEND_HOURS[SEND_HOURS.length - 1]) log_('weekly', key, 'not sent: page never showed ' + sunday);
      return;
    }
    var relaunch = RELAUNCH_DATES[key] === sunday && !props.getProperty('RELAUNCH_SENT|' + key);
    var result = relaunch
      ? sendToDiocese_(key, function (r) { return relaunchEmail_(r, sunday); }, 'relaunch')
      : sendToDiocese_(key, function (r) { return weeklyEmail_(r, sunday); }, 'weekly ' + sunday, true);   // parish readers get their parish email instead
    if (result.done) {
      props.setProperty(flag, stamp_());
      if (relaunch) props.setProperty('RELAUNCH_SENT|' + key, stamp_());
    }
  });
}

// ── Web app (called from Code.gs doGet / doPost) ────────────────────────

/** GET ?action=unsub|confirm&t=<token> → JSON for parishpress.ie/email/. */
function readerGet_(q) {
  var token = String(q.t || '');
  if (!/^[A-Za-z0-9_-]{20,40}$/.test(token)) return json_(fail_('token', 'This link is not valid.'));
  var book = readersBook_();
  var row = findByToken_(book, token);
  if (!row) return json_(fail_('token', 'This link is not valid or has already been used.'));
  if (q.action === 'unsub') {
    setStatus_(book, row, 'unsubscribed');
    return json_({ status: 'success', result: 'unsubscribed', diocese: row.diocese });
  }
  if (q.action === 'confirm') {
    if (row.status === 'pending' || row.status === 'unsubscribed') setStatus_(book, row, 'active');
    return json_({ status: 'success', result: 'confirmed', diocese: row.diocese });
  }
  return json_(fail_('action', 'Unknown request.'));
}

/** POST one-click unsubscribe (Gmail/Outlook button): ?action=unsub&t=<token>. */
function readerOneClick_(e) {
  readerGet_({ action: 'unsub', t: (e.parameter || {}).t });
  return ContentService.createTextOutput('Unsubscribed');
}

/** POST {"action":"signup","email":..,"diocese":..,"parish":"<dir>/<key>"?,"parish_name":..?,"hp":""} from a diocese or parish page. */
function readerSignup_(body) {
  if (body.hp) return json_({ status: 'success', result: 'check_email' });     // bot: pretend
  var email = cleanEmail_(body.email);
  var diocese = String(body.diocese || '').toLowerCase();
  if (!email) return json_(fail_('email', 'Please check the email address.'));
  if (!READER_DIOCESES[diocese]) return json_(fail_('diocese', 'Email updates are not available for this diocese yet.'));
  var parish = cleanParish_(body.parish, body.parish_name);   // optional: {name, page} or null
  var book = readersBook_();
  var row = findReader_(book, email, diocese);
  if (row && parish && !row.parishPage) {                       // fill in a missing parish, never overwrite one
    var tab = book.getSheetByName('Readers');
    tab.getRange(row.row, 10).setValue(parish.name);
    tab.getRange(row.row, 12).setValue(parish.page);
    row.parish = parish.name; row.parishPage = parish.page;
  }
  if (row && row.status === 'active') return json_({ status: 'success', result: 'already' });
  if (!signupAllowed_(email)) {
    // Asked again within 10 minutes: tell them where they stand instead of a bare "try again".
    if (row && row.status === 'pending') return json_({ status: 'success', result: 'pending' });
    return json_(fail_('rate_limit', 'Too many sign-ups just now. Please try again in a few minutes.'));
  }
  if (!row) {
    book.getSheetByName('Readers').appendRow([email, diocese, 'pending', newToken_(), stamp_(), '', '', 'website sign-up', '',
      parish ? parish.name : '', '', parish ? parish.page : '']);
    row = findReader_(book, email, diocese);
  }
  sendOne_(row, confirmEmail_(row));
  return json_({ status: 'success', result: 'check_email' });
}

/** ONE reminder: pending website sign-ups, 24 hours to 14 days old, never reminded. Stamps first, so never twice. */
function sendReminders_(book) {
  if (PropertiesService.getScriptProperties().getProperty('READER_REMINDERS') === 'off') return;
  var now = Date.now(), sent = 0;
  var tab = book.getSheetByName('Readers');
  readAll_(book).forEach(function (r) {
    if (sent >= REMINDERS_PER_RUN || sentToday_() >= MAX_SENDS_PER_DAY) return;
    if (!reminderDue_(r, now)) return;
    tab.getRange(r.row, 11).setValue(stamp_());               // before sending: a failure loses a reminder, never repeats one
    try {
      sendOne_(r, confirmEmail_(r, true));
      sent++;
    } catch (err) {
      log_('reminder', r.diocese, 'failed for ' + r.email + ': ' + (err && err.message || err));
    }
  });
  if (sent) log_('reminder', '', sent + ' sent');
}

/** True only for: status pending, source "website sign-up", never reminded, added 24 hours to 14 days ago. */
function reminderDue_(r, nowMs) {
  if (r.status !== 'pending' || r.source !== 'website sign-up' || r.reminded) return false;
  var added = parseAdded_(r.added);
  if (!added) return false;
  var age = nowMs - added;
  return age >= REMINDER_AFTER_HOURS * 3600000 && age <= REMINDER_MAX_AGE_DAYS * 86400000;
}

/** The "Added" cell: text "dd/MM/yyyy HH:mm" (Irish time) or a Date the sheet made from it. Milliseconds, or 0. */
function parseAdded_(v) {
  if (Object.prototype.toString.call(v) === '[object Date]') return v.getTime() || 0;
  var m = /^(\d{2})\/(\d{2})\/(\d{4}) (\d{2}):(\d{2})/.exec(String(v || ''));
  return m ? Date.UTC(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]) : 0;   // Irish time read as UTC: at most 1 hour out, harmless for a 24-hour gate
}

/** Optional parish from the page: {name, page:"<folder>/<file>"}; anything odd means no parish. Name is letters/digits/space/'&,()- only. */
function cleanParish_(page, name) {
  page = String(page || '').trim();
  if (!/^[a-z0-9_]{2,60}\/[a-z0-9_-]{2,80}$/.test(page)) return null;
  name = String(name || '').replace(/[^A-Za-z0-9\u00C0-\u017F '&,()-]/g, '').replace(/\s+/g, ' ').trim().slice(0, 60);
  return name ? { name: name, page: page } : null;
}

// ── Sending ─────────────────────────────────────────────────────────────

function sendToDiocese_(key, build, what, skipParishReaders) {
  var book = readersBook_();
  var readers = readAll_(book).filter(function (r) {
    return r.diocese === key && r.status === 'active' && !(skipParishReaders && hasParish_(r));
  });
  var props = PropertiesService.getScriptProperties();
  var doneKey = 'SENDING|' + key + '|' + what;
  var done = JSON.parse(props.getProperty(doneKey) || '{}');   // resume after the 6-minute limit
  var started = Date.now();
  var sent = 0;
  for (var i = 0; i < readers.length; i++) {
    var r = readers[i];
    if (done[r.email]) continue;
    if (Date.now() - started > 4.5 * 60 * 1000 || sentToday_() >= MAX_SENDS_PER_DAY) {
      props.setProperty(doneKey, JSON.stringify(done));
      log_(what, key, sent + ' sent; paused, will continue');
      return { sent: sent, done: false };
    }
    try {
      sendOne_(r, build(r));
      book.getSheetByName('Readers').getRange(r.row, 9).setValue(stamp_());
      sent++;
    } catch (err) {
      log_(what, key, 'failed for ' + r.email + ': ' + (err && err.message || err));
    }
    done[r.email] = 1;
  }
  props.deleteProperty(doneKey);
  log_(what, key, sent + ' sent');
  return { sent: sent, done: true };
}

/** A reader signed up on a parish page: a name and a valid "<folder>/<file>" page are both stored. */
function hasParish_(r) {
  return !!(r.parish && /^[a-z0-9_]{2,60}\/[a-z0-9_-]{2,80}$/.test(r.parishPage || ''));
}

/** The Sunday (DD/MM/YYYY, Irish time) of the week we are in: a week runs from Sunday 18:00 to the next Sunday 18:00. */
function parishWeekSunday_(now) {
  var d = new Date(now.getTime() - 18 * 3600000);
  while (Utilities.formatDate(d, 'Europe/Dublin', 'u') !== '7') d = new Date(d.getTime() - 86400000);
  return Utilities.formatDate(d, 'Europe/Dublin', 'dd/MM/yyyy');
}

/**
 * Pure: is this the parish page showing THIS week's newsletter? Same test as the site: the page's own
 * "This week's bulletin for <Parish> — DD/MM/YYYY" line (ocr/parish_pages.py) with the week's Sunday.
 * A stale page says "This is the newsletter from ... — this week's isn't online yet" instead.
 * Returns {available, pdf} where pdf is the page's own PDF link if it has one.
 */
function parishPageInfo_(htmlText, page, sunday) {
  var out = { available: false, pdf: '' };
  var m = /<p class="meta">\s*This week(?:&#x27;|'|&apos;)s bulletin for [^<]*?(\d{2}\/\d{2}\/\d{4})[^<]*<\/p>/i.exec(String(htmlText || ''));
  if (!m || m[1] !== sunday) return out;
  out.available = true;
  var stem = String(page).split('/')[1];
  if (String(htmlText).indexOf('href="' + stem + '.pdf"') !== -1) out.pdf = SITE + '/parishes/' + page + '.pdf';
  return out;
}

/** Fetches the live parish page (the data the site itself shows). Any error means "not available yet". */
function parishAvailability_(page, sunday) {
  try {
    var res = UrlFetchApp.fetch(SITE + '/parishes/' + page + '.html?t=' + Date.now(), { muteHttpExceptions: true });
    if (res.getResponseCode() !== 200) return { available: false, pdf: '' };
    return parishPageInfo_(res.getContentText(), page, sunday);
  } catch (err) {
    return { available: false, pdf: '' };
  }
}

/**
 * Parish readers: ONE email a week, only when that parish's page shows this week's newsletter.
 * Runs every 15 minutes (Sunday 18:00 to the next Sunday 18:00 is "this week"). The week is stamped on the
 * row BEFORE sending, so a failure loses an email and never repeats one. A reader already sent anything
 * this week (Last sent) is skipped, so nobody gets the diocese email and this one for the same week.
 */
function sendParishNewsletters_(book, now) {
  if (!sendingOn_()) return;
  var sunday = parishWeekSunday_(now);
  var p = sunday.split('/');
  var weekStart = Date.UTC(+p[2], +p[1] - 1, +p[0], 17, 0);       // Sunday 18:00 Irish time, read as UTC (at most 1 hour out)
  var tab = book.getSheetByName('Readers');
  var waiting = readAll_(book).filter(function (r) {
    return r.status === 'active' && hasParish_(r) && r.parishWeek !== sunday && parseAdded_(r.lastSent) < weekStart;
  });
  // Which pages say "this week is here"? Not-available answers are remembered for an hour, and at most
  // PARISH_FETCHES_PER_RUN pages are fetched per run, starting where the last run stopped, so nobody is starved.
  var pages = [];
  waiting.forEach(function (r) { if (pages.indexOf(r.parishPage) < 0) pages.push(r.parishPage); });
  var info = {}, fetched = 0;
  if (pages.length) {
    var props = PropertiesService.getScriptProperties();
    var start = (Number(props.getProperty('PARISH_CURSOR') || 0) || 0) % pages.length;
    var cache = CacheService.getScriptCache();
    for (var i = 0; i < pages.length; i++) {
      var page = pages[(start + i) % pages.length];
      var ckey = 'pn|' + sunday + '|' + page;
      var cached = null;
      try { cached = cache.get(ckey); } catch (e) { cached = null; }
      if (cached === '0') { info[page] = { available: false, pdf: '' }; continue; }
      if (fetched >= PARISH_FETCHES_PER_RUN) break;
      fetched++;
      info[page] = parishAvailability_(page, sunday);
      if (!info[page].available) { try { cache.put(ckey, '0', 3600); } catch (e) { /* fetch again next time */ } }
    }
    props.setProperty('PARISH_CURSOR', String((start + i) % pages.length));
  }
  var sent = 0;
  waiting.forEach(function (r) {
    if (sent >= PARISH_SENDS_PER_RUN || sentToday_() >= MAX_SENDS_PER_DAY) return;
    if (!info[r.parishPage] || !info[r.parishPage].available) return;
    tab.getRange(r.row, 13).setValue(sunday);                      // before sending
    try {
      sendOne_(r, parishEmail_(r, sunday, info[r.parishPage]));
      tab.getRange(r.row, 9).setValue(stamp_());
      sent++;
    } catch (err) {
      log_('parish', r.diocese, 'failed for ' + r.email + ': ' + (err && err.message || err));
    }
  });
  if (sent) log_('parish ' + sunday, '', sent + ' sent');
}

function sendOne_(reader, msg) {
  var unsubUrl = WEB_APP_URL + '?action=unsub&t=' + encodeURIComponent(reader.token);
  var mime = buildMime_({
    from: READER_FROM_NAME + ' <' + EMAIL_ADDRESS + '>',
    to: reader.email,
    subject: msg.subject,
    text: msg.text,
    html: msg.html,
    listUnsubscribe: msg.transactional ? '' :
      '<mailto:' + UNSUB_MAILTO + '?subject=unsubscribe%20' + reader.token + '>, <' + unsubUrl + '>'
  });
  Gmail.Users.Messages.send({ raw: Utilities.base64EncodeWebSafe(mime, Utilities.Charset.UTF_8) }, 'me');
  countSend_();
}

// ── Emails ──────────────────────────────────────────────────────────────

function readerLinks_(reader, campaign) {
  var utm = 'utm_source=email&utm_campaign=' + encodeURIComponent(campaign);
  var d = READER_DIOCESES[reader.diocese] || READER_DIOCESES.raphoe;
  return {
    campaign: campaign,
    page: SITE + '/' + d.page + '?' + utm,
    home: SITE + '/?' + utm,
    unsub: READER_PAGE + '#unsub=' + encodeURIComponent(reader.token),
    dioceseName: d.name,
    diocese: d,
    parishPage: reader.parishPage || ''
  };
}

/** Link to the reader's own parish page (folder/file saved at sign-up; checked again here). */
function parishPageUrl_(reader, campaign) {
  if (!/^[a-z0-9_]{2,60}\/[a-z0-9_-]{2,80}$/.test(reader.parishPage || '')) return '';
  return SITE + '/parishes/' + reader.parishPage + '.html?utm_source=email&utm_campaign=' + encodeURIComponent(campaign);
}

function relaunchEmail_(reader, firstSunday) {
  var L = readerLinks_(reader, reader.diocese + '-relaunch');
  var paras = [
    'In June we regretfully had to suspend our weekly email. We are pleased to let you know that it will resume, free of charge, every Sunday.',
    'Parish Press has also grown. We now gather parish newsletters from all 26 dioceses in Ireland, so the service will be available beyond ' + L.dioceseName + '. This wider service is in its pilot phase, and we welcome your feedback as we develop it.',
    'From today, Sunday ' + firstSunday + ', you will receive one short email every Sunday evening with a link to all of this week\'s parish newsletters from the Diocese of ' + L.dioceseName + '. The email will come from our new address, ' + EMAIL_ADDRESS + '. Please add it to your contacts so that it reaches your inbox.'
  ];
  return {
    subject: 'Your weekly parish newsletter email is returning',
    text: 'Dear Reader,\n\n' + paras.join('\n\n') + '\n\nRead this week\'s ' + L.dioceseName + ' newsletters: ' + L.page +
      '\n\nIf you would prefer not to receive these emails, unsubscribe here and you will be removed from the list immediately: ' + L.unsub +
      '\n\nThank you for your continued support of Parish Press.\n\nYours sincerely,\nFrank Mc Neill\nParish Press\n\n' + footerText_(),
    html: emailHtml_({
      eyebrow: 'Diocese of ' + L.dioceseName,
      title: 'Your weekly parish newsletter email is returning',
      bodyHtml: '<p style="margin:0 0 16px;">Dear Reader,</p>' + paras.map(function (p) {
        return '<p style="margin:0 0 16px;">' + esc_(p) + '</p>';
      }).join(''),
      button: { text: 'Read this week\'s ' + L.dioceseName + ' newsletters', href: L.page },
      afterHtml: '<p style="margin:0 0 16px;">If you would prefer not to receive these emails, please select <a href="' + esc_(L.unsub) + '" style="color:#166678;">Unsubscribe</a> and you will be removed from the list immediately.</p>' +
        '<p style="margin:0 0 4px;">Thank you for your continued support of Parish Press.</p>' +
        '<p style="margin:16px 0 0;">Yours sincerely,<br><br>Frank Mc Neill<br>Parish Press</p>',
      links: L,
      photo: true,
      pixel: true
    })
  };
}

function weeklyEmail_(reader, sunday) {
  var L = readerLinks_(reader, reader.diocese + '-' + sunday.split('/').reverse().join('-'));
  var line = 'This week\'s parish newsletters from the Diocese of ' + L.dioceseName + ' are now available.';
  var mine = L.parishPage ? parishPageUrl_(reader, reader.diocese + '-' + sunday.split('/').reverse().join('-')) : '';   // their parish comes first
  var first = mine ? reader.parish + ' newsletter: ' + mine + '\n\n' : '';
  return {
    subject: 'This week\'s ' + L.dioceseName + ' parish newsletters – ' + sunday,
    text: first + line + '\n\nRead them here: ' + L.page + '\n\nUnsubscribe: ' + L.unsub + '\n\n' + footerText_(),
    html: emailHtml_({
      eyebrow: 'Diocese of ' + L.dioceseName + ' · ' + sunday,
      title: 'This week\'s parish newsletters',
      bodyHtml: (mine ? '<p style="margin:0 0 16px;font-weight:bold;"><a href="' + esc_(mine) + '" style="color:#166678;">' + esc_(reader.parish) + ': read this week\'s newsletter</a></p>' : '') +
        '<p style="margin:0 0 16px;">' + esc_(line) + '</p>',
      button: { text: 'Read this week\'s newsletters', href: L.page },
      afterHtml: '',
      links: L,
      photo: true,
      pixel: true
    })
  };
}

/** The parish-only weekly email: one link to the reader's parish page (and its PDF), the unsubscribe line, nothing else. */
function parishEmail_(reader, sunday, info) {
  var campaign = reader.diocese + '-' + sunday.split('/').reverse().join('-');
  var L = readerLinks_(reader, campaign);
  var mine = parishPageUrl_(reader, campaign);
  var pdf = info && info.pdf ? info.pdf : '';
  var line = reader.parish + '\'s newsletter for Sunday ' + sunday + ' is now available.';
  return {
    subject: reader.parish + ' parish newsletter \u2013 ' + sunday,
    text: line + '\n\nRead it here: ' + mine + (pdf ? '\n\nPDF: ' + pdf : '') + '\n\nUnsubscribe: ' + L.unsub + '\n\n' + footerText_(),
    html: emailHtml_({
      eyebrow: reader.parish + ' \u00b7 ' + sunday,
      title: reader.parish + ' parish newsletter',
      bodyHtml: '<p style="margin:0 0 16px;">' + esc_(line) + '</p>' +
        (pdf ? '<p style="margin:0 0 16px;"><a href="' + esc_(pdf) + '" style="color:#166678;">Open the PDF</a></p>' : ''),
      button: { text: 'Read ' + reader.parish + '\'s newsletter', href: mine },
      afterHtml: '',
      links: L,
      photo: false,
      pixel: true
    })
  };
}

/** The confirm email. reminder=true: the one reminder, same link, says it is the only one. */
function confirmEmail_(reader, reminder) {
  var L = readerLinks_(reader, reader.diocese + (reminder ? '-reminder' : '-signup'));
  var confirm = READER_PAGE + '#confirm=' + encodeURIComponent(reader.token);
  var what = reader.parish || L.dioceseName;            // "Annagry" or "Raphoe"
  var ask = reader.parish
    ? 'Please confirm that you would like ' + reader.parish + '\'s newsletter by email every Sunday, as soon as it is available. It is the only email you will get.'
    : 'Please confirm that you would like a weekly email with the parish newsletters from the Diocese of ' + L.dioceseName + '.';
  var lead = reminder ? 'Recently you asked for this email, but we have not had your confirmation yet. This is the only reminder we will send.' : '';
  var ignore = 'If you did not ask for this, or you ignore this email, nothing more will be sent.';
  return {
    transactional: true,
    subject: reader.parish
      ? (reminder ? 'Reminder: please confirm your ' + reader.parish + ' newsletter by email' : 'Please confirm: ' + reader.parish + ' newsletter by email')
      : (reminder ? 'Reminder: please confirm your ' + what + ' parish newsletters email' : 'Please confirm: ' + what + ' parish newsletters by email'),
    text: (lead ? lead + '\n\n' : '') + ask + ':\n\n' + confirm + '\n\n' + ignore + '\n\n' + footerText_(),
    html: emailHtml_({
      eyebrow: 'Diocese of ' + L.dioceseName,
      title: 'Please confirm your email',
      bodyHtml: (lead ? '<p style="margin:0 0 16px;">' + esc_(lead) + '</p>' : '') + '<p style="margin:0 0 16px;">' + esc_(ask) + '</p>',
      button: { text: 'Confirm my email', href: confirm },
      afterHtml: '<p style="margin:0;">' + esc_(ignore) + '</p>',
      links: L,
      photo: false,
      noUnsub: true
    })
  };
}

function footerText_() {
  return 'Parish Press · Falcarragh, County Donegal, F92 A4Y6 · ' + SITE;
}

/**
 * Open counter (Frank, 19/12/2026): a 1x1 picture that GoatCounter counts as the event "email-open/<campaign>".
 * No address or token is in it, so it says how many emails were opened, never who opened them.
 * Mail apps that preload pictures (Apple Mail, Gmail) can count an email that was not read, so treat opens as a rough guide.
 */
function openPixel_(campaign) {
  if (!campaign) return '';
  return '<img src="https://parishpress.goatcounter.com/count?p=' + encodeURIComponent('email-open/' + campaign) +
    '&e=true&t=Email%20opened" width="1" height="1" alt="" style="display:block;border:0;width:1px;height:1px;">';
}

function emailHtml_(o) {
  var d = o.links.diocese || {};
  var showPhoto = o.photo && d.photo;
  var photo = showPhoto ? '<tr><td style="padding:0;"><img src="' + esc_(d.photo) + '" width="600" alt="' + esc_(d.place) + '" style="display:block;width:100%;max-width:600px;height:auto;border:0;"></td></tr>' : '';
  var credit = showPhoto ? '<br><span style="color:#8a9796;">Photo: ' + esc_(d.place) + ' — ' + esc_(d.credit) + '</span>' : '';
  var unsub = o.noUnsub ? '' : '<a href="' + esc_(o.links.unsub) + '" style="color:#166678;">Unsubscribe</a> · ';
  return '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>' +
    '<body style="margin:0;padding:0;background:#eef4f3;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef4f3;"><tr><td align="center" style="padding:24px 12px;">' +
    '<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;background:#ffffff;border:1px solid #d6e3e1;">' +
    '<tr><td style="background:#166678;padding:22px 28px;"><div style="font-family:Georgia,\'Times New Roman\',serif;font-size:26px;color:#ffffff;">Parish Press</div>' +
    '<div style="font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#cfe8e6;letter-spacing:2px;text-transform:uppercase;margin-top:4px;">Parish newsletters for Ireland</div></td></tr>' +
    photo +
    '<tr><td style="padding:30px 28px 8px;font-family:Arial,Helvetica,sans-serif;color:#1a1a2e;font-size:16px;line-height:1.6;">' +
    '<div style="font-size:12px;color:#166678;letter-spacing:2px;text-transform:uppercase;font-weight:bold;">' + esc_(o.eyebrow) + '</div>' +
    '<h1 style="font-family:Georgia,\'Times New Roman\',serif;font-weight:normal;font-size:26px;line-height:1.3;color:#166678;margin:8px 0 18px;">' + esc_(o.title) + '</h1>' +
    o.bodyHtml + '</td></tr>' +
    '<tr><td align="center" style="padding:10px 28px 30px;"><table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:#166678;border-radius:4px;">' +
    '<a href="' + esc_(o.button.href) + '" style="display:inline-block;padding:14px 30px;font-family:Arial,Helvetica,sans-serif;font-size:16px;font-weight:bold;color:#ffffff;text-decoration:none;">' + esc_(o.button.text) + '</a></td></tr></table></td></tr>' +
    (o.afterHtml ? '<tr><td style="padding:0 28px 28px;font-family:Arial,Helvetica,sans-serif;color:#1a1a2e;font-size:16px;line-height:1.6;">' + o.afterHtml + '</td></tr>' : '') +
    '<tr><td style="background:#f5f8f8;border-top:1px solid #d6e3e1;padding:20px 28px;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.6;color:#5a6a68;">' +
    '<strong style="color:#166678;">Parish Press</strong> · Falcarragh, County Donegal, F92 A4Y6<br>' +
    'You are receiving this email because you signed up on the Parish Press website.<br>' +
    unsub + '<a href="' + esc_(o.links.home) + '" style="color:#166678;">parishpress.ie</a>' + credit +
    '</td></tr></table></td></tr></table>' + (o.pixel ? openPixel_(o.links.campaign) : '') + '</body></html>';
}

// ── Pure helpers (tested by uploader/apps_script/readers_selftest.js) ───

function esc_(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function cleanEmail_(value) {
  var e = String(value || '').trim().toLowerCase();
  return /^[^@\s<>"',;]+@[^@\s<>"',;]+\.[a-z]{2,}$/.test(e) && e.length <= 254 ? e : '';
}

function encodeHeader_(text) {
  return /^[\x20-\x7e]*$/.test(text) ? text :
    '=?UTF-8?B?' + Utilities.base64Encode(text, Utilities.Charset.UTF_8) + '?=';
}

function wrap76_(b64) {
  return b64.replace(/(.{76})/g, '$1\r\n');
}

/** RFC 5322 message with a plain and an HTML part, and List-Unsubscribe (RFC 2369 / 8058). */
function buildMime_(m) {
  var boundary = 'pp-' + Utilities.getUuid().replace(/-/g, '');
  var head = [
    'MIME-Version: 1.0',
    'From: ' + m.from,
    'To: ' + m.to,
    'Subject: ' + encodeHeader_(m.subject)
  ];
  if (m.listUnsubscribe) {
    head.push('List-Unsubscribe: ' + m.listUnsubscribe);
    head.push('List-Unsubscribe-Post: List-Unsubscribe=One-Click');
  }
  head.push('Content-Type: multipart/alternative; boundary="' + boundary + '"');
  var part = function (type, body) {
    return '--' + boundary + '\r\nContent-Type: ' + type + '; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n' +
      wrap76_(Utilities.base64Encode(body, Utilities.Charset.UTF_8)) + '\r\n';
  };
  return head.join('\r\n') + '\r\n\r\n' + part('text/plain', m.text) + part('text/html', m.html) + '--' + boundary + '--\r\n';
}

function tokenFromUnsubSubject_(subject) {
  var m = String(subject || '').match(/unsubscribe\s+([A-Za-z0-9_-]{20,40})/i);
  return m ? m[1] : '';
}

// ── Sheet and state ─────────────────────────────────────────────────────

function readersBook_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('READERS_SHEET_ID');
  if (id) {
    try { return SpreadsheetApp.openById(id); } catch (err) { /* deleted: make again */ }
  }
  var book = SpreadsheetApp.create(READERS_SHEET_NAME);
  var tab = book.getSheets()[0];
  tab.setName('Readers');
  tab.getRange(1, 1, 1, READER_HEADERS.length).setValues([READER_HEADERS]).setFontWeight('bold');
  tab.setFrozenRows(1);
  book.insertSheet('Import').getRange(1, 1, 1, 2).setValues([['Paste emails in column A (and diocese key in B, e.g. raphoe), then run importReaders', '']]);
  book.insertSheet('Log').getRange(1, 1, 1, 4).setValues([['When', 'What', 'Diocese', 'Result']]).setFontWeight('bold');
  props.setProperty('READERS_SHEET_ID', book.getId());
  return book;
}

/** Write any missing column headers (only ever after 'Last sent'); safe to run again. */
function ensureHeaders_(book) {
  var tab = book.getSheetByName('Readers');
  for (var c = 10; c <= READER_HEADERS.length; c++) {
    var cell = tab.getRange(1, c);
    if (!cell.getValue()) cell.setValue(READER_HEADERS[c - 1]).setFontWeight('bold');
  }
}

function readAll_(book) {
  var values = book.getSheetByName('Readers').getDataRange().getValues();
  var out = [];
  for (var i = 1; i < values.length; i++) {
    var v = values[i];
    if (!v[0]) continue;
    out.push({ row: i + 1, email: String(v[0]).toLowerCase(), diocese: String(v[1]), status: String(v[2]), token: String(v[3]),
      added: v[4], source: String(v[7] || ''), parish: String(v[9] || ''), reminded: String(v[10] || ''), parishPage: String(v[11] || ''), lastSent: v[8], parishWeek: String(v[12] || '') });
  }
  return out;
}

function readerIndex_(book) {
  var idx = {};
  readAll_(book).forEach(function (r) { idx[r.email + '|' + r.diocese] = true; });
  return idx;
}

function findReader_(book, email, diocese) {
  return readAll_(book).filter(function (r) { return r.email === email && r.diocese === diocese; })[0] || null;
}

function findByToken_(book, token) {
  return readAll_(book).filter(function (r) { return r.token === token; })[0] || null;
}

function setStatus_(book, row, status) {
  var tab = book.getSheetByName('Readers');
  tab.getRange(row.row, 3).setValue(status);
  if (status === 'active') tab.getRange(row.row, 6).setValue(stamp_());
  if (status === 'unsubscribed' || status === 'bounced') tab.getRange(row.row, 7).setValue(stamp_());
}

function setStatusByEmail_(book, email, status) {
  readAll_(book).forEach(function (r) {
    if (r.email === email && r.status !== status) setStatus_(book, r, status);
  });
}

function newToken_() {
  return Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '').slice(0, 8);
}

function stamp_() {
  return Utilities.formatDate(new Date(), 'Europe/Dublin', 'dd/MM/yyyy HH:mm');
}

function lastSunday_() {
  var d = new Date();
  while (Utilities.formatDate(d, 'Europe/Dublin', 'u') !== '7') d = new Date(d.getTime() - 86400000);
  return Utilities.formatDate(d, 'Europe/Dublin', 'dd/MM/yyyy');
}

function sendingOn_() {
  return PropertiesService.getScriptProperties().getProperty('READER_SENDING') === 'on';
}

function log_(what, diocese, result) {
  readersBook_().getSheetByName('Log').appendRow([stamp_(), what, diocese, result]);
}

function sentToday_() {
  var key = 'SENT_COUNT|' + Utilities.formatDate(new Date(), 'Europe/Dublin', 'yyyy-MM-dd');
  return Number(PropertiesService.getScriptProperties().getProperty(key) || 0);
}

function countSend_() {
  var props = PropertiesService.getScriptProperties();
  var key = 'SENT_COUNT|' + Utilities.formatDate(new Date(), 'Europe/Dublin', 'yyyy-MM-dd');
  props.setProperty(key, String(Number(props.getProperty(key) || 0) + 1));
}

function signupAllowed_(email) {
  var cache = CacheService.getScriptCache();
  var hour = Utilities.formatDate(new Date(), 'Etc/UTC', 'yyyyMMddHH');
  var all = Number(cache.get('su|' + hour) || 0);
  if (all >= SIGNUPS_PER_HOUR || cache.get('su|' + email)) return false;
  cache.put('su|' + hour, String(all + 1), 3600);
  cache.put('su|' + email, '1', 600);   // one confirmation email per address per 10 minutes
  return true;
}

function pageShowsDate_(page, ddmmyyyy) {
  try {
    var res = UrlFetchApp.fetch(SITE + '/' + page + '?t=' + Date.now(), { muteHttpExceptions: true });
    if (res.getResponseCode() !== 200) return false;
    var head = res.getContentText().slice(0, 4000);
    return head.indexOf(ddmmyyyy) !== -1;
  } catch (err) {
    return false;
  }
}

// ── Mail the script reads: unsubscribe emails and bounces ───────────────

function handleUnsubscribeEmails_(book) {
  var label = GmailApp.getUserLabelByName('Reader mail/Done') || GmailApp.createLabel('Reader mail/Done');
  var threads = GmailApp.search('to:' + UNSUB_MAILTO + ' -label:"Reader mail/Done" newer_than:30d', 0, 50);
  threads.forEach(function (thread) {
    thread.getMessages().forEach(function (msg) {
      var token = tokenFromUnsubSubject_(msg.getSubject());
      var row = token ? findByToken_(book, token) : null;
      if (row) setStatus_(book, row, 'unsubscribed');
      else {
        var from = cleanEmail_((String(msg.getFrom()).match(/<([^>]+)>/) || [])[1] || msg.getFrom());
        if (from) setStatusByEmail_(book, from, 'unsubscribed');
      }
    });
    thread.addLabel(label).moveToArchive();
  });
}

function handleBounces_(book) {
  var label = GmailApp.getUserLabelByName('Reader mail/Done') || GmailApp.createLabel('Reader mail/Done');
  var threads = GmailApp.search('from:mailer-daemon -label:"Reader mail/Done" newer_than:7d', 0, 50);
  threads.forEach(function (thread) {
    thread.getMessages().forEach(function (msg) {
      var failed = String(msg.getHeader('X-Failed-Recipients') || '').split(',');
      failed.map(cleanEmail_).filter(String).forEach(function (email) {
        setStatusByEmail_(book, email, 'bounced');
      });
    });
    thread.addLabel(label);
  });
}
