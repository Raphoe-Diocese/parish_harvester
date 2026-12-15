// Standalone web app bound to a dedicated private spreadsheet. No mail or URL fetching.
const kinds = ['correct','parish','week','broken','pages','text','event','source','other'];
const columns = ['Received','Week','Diocese','Parish','Edition','Report','View','Page',
                 'Source','Frequency','Link','Note','Resolved',
                 'Resolution','Resolved by','Resolved on','Page URL','Reply email'];
const RETENTION_DAYS = 365;

function initialise() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  PropertiesService.getScriptProperties().setProperty('book', book.getId());
  if (!book.getSheetByName('Inbox')) {
    const sheet = book.insertSheet('Inbox');
    sheet.appendRow(columns);
    sheet.setFrozenRows(1);
    sheet.getRange('B:E').setNumberFormat('@');
  }
  // Older Inbox tabs have 13 columns: write the full header row so the new columns are named. Never touches data rows.
  book.getSheetByName('Inbox').getRange(1, 1, 1, columns.length).setValues([columns]);
  const installed = ScriptApp.getProjectTriggers().some(t => t.getHandlerFunction() === 'purgeOld');
  if (!installed) ScriptApp.newTrigger('purgeOld').timeBased().everyWeeks(1).onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(3).create();
  refreshSummary();
}

// Deletes Inbox rows older than RETENTION_DAYS. Runs weekly from the trigger made by initialise().
function purgeOld() {
  const book = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('book'));
  const sheet = book.getSheetByName('Inbox');
  const cutoff = Date.now() - RETENTION_DAYS * 86400000;
  const dates = sheet.getRange(1, 1, sheet.getLastRow(), 1).getValues();
  for (let i = dates.length - 1; i >= 1; i--) {
    const when = dates[i][0];
    if (when && typeof when.getTime === 'function' && when.getTime() < cutoff) sheet.deleteRow(i + 1);
  }
  refreshSummary();
}

function digest(text) {
  return Utilities.base64Encode(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, text));
}

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Parish Press').addItem('Refresh summary','refreshSummary').addToUi();
}

function validate(p) {
  if (p.website || !kinds.includes(p.kind) || !['reader','pdf','text'].includes(p.view) ||
      !/^[a-f0-9]{20}$/.test(p.edition || '') || !/^\d{4}-\d\d-\d\d$/.test(p.week || '') ||
      !/^[a-f0-9-]{36}$/.test(p.token || '') || !/^\d{0,4}$/.test(p.page || '') ||
      ![p.folder,p.parish].every(x => x && /^[a-z0-9][a-z0-9_-]{0,119}$/i.test(x)) ||
      (p.link && !/^https?:\/\/[^\s/@]+(?:[/?#][^\s]*)?$/i.test(p.link)) ||
      (p.link || '').length > 500 || (p.note || '').length > 300 ||
      (p.pageurl && !/^https:\/\/[^\s/@]+(?:[/?#][^\s]*)?$/i.test(p.pageurl)) || (p.pageurl || '').length > 300 ||
      (p.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email)) || (p.email || '').length > 120) return false;
  return p.kind !== 'source' ||
    (['Facebook','Photo','PDF','Parish website','Other','In church only'].includes(p.source) &&
     ['Unsure','Weekly','Occasionally','Christmas or Easter'].includes(p.frequency));
}

function saveFeedback(p, sheet, cache) {
  if (!validate(p)) return 'Sorry, we could not send that. Please check the form and try again.';
  const group = [p.week,p.folder,p.parish,p.edition,p.kind].join('/');
  const key = 'dup:' + digest(p.token + '/' + group);
  if (cache.get(key)) return 'Thank you. We already have this report.';
  const tokenKey = 'tok:' + digest(p.token);
  const minuteKey = 'min:' + Math.floor(Date.now() / 60000);
  const attempts = Number(cache.get(tokenKey) || 0);
  const total = Number(cache.get(minuteKey) || 0);
  if (attempts >= 10 || total >= 120) return 'Too many reports just now. Please try again later.';
  const note = (p.note || '').trim();
  sheet.appendRow([new Date(), p.week, p.folder, p.parish, p.edition, p.kind, p.view, p.page || '',
    p.kind === 'source' ? p.source : '', p.kind === 'source' ? p.frequency : '',
    p.link || '', note ? "'" + note : '', false,
    '', '', '', p.pageurl || '', p.email ? "'" + p.email : '']);
  cache.put(key, '1', 21600);
  cache.put(tokenKey, String(attempts + 1), 600);
  // Fixed per-minute window: the key changes each minute, so writes never extend it.
  cache.put(minuteKey, String(total + 1), 120);
  return 'Thank you. Your report has been recorded and we will check it.';
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  let reply = 'Sorry, we could not confirm receipt. Please try again later.';
  try {
    lock.waitLock(5000);
    const book = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('book'));
    reply = saveFeedback(e.parameter, book.getSheetByName('Inbox'), CacheService.getScriptCache());
  } catch (error) {
    // Never echo reader input or private spreadsheet details.
  } finally {
    if (lock.hasLock()) lock.releaseLock();
  }
  return HtmlService.createHtmlOutput('<p style="font:1.3rem sans-serif">' + reply + '</p>')
    .addMetaTag('viewport','width=device-width, initial-scale=1');
}

function aggregate(rows) {
  const counts = new Map();
  for (const row of rows) {
    if (row[12] === true) continue;
    const values = row.slice(1,6);
    const key = JSON.stringify(values);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const priority = ['parish','week','broken','event','pages','text','source','other','correct'];
  return [...counts].map(([key,n]) => [...JSON.parse(key),n]).sort((a,b) =>
    String(b[0]).localeCompare(String(a[0])) || priority.indexOf(a[4]) - priority.indexOf(b[4]));
}

function refreshSummary() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = book.getSheetByName('Summary') || book.insertSheet('Summary');
  const data = aggregate(book.getSheetByName('Inbox').getDataRange().getValues().slice(1));
  sheet.clearContents();
  sheet.getRange(1,1,data.length+1,6).setValues([[...columns.slice(1,6),'Count'], ...data]);
  sheet.setFrozenRows(1);
}
