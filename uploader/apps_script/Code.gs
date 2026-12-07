/**
 * Parish Press uploader — receiver (Google Apps Script web app).
 *
 * Free: runs on Frank's nonprofit Google account, saves into the
 * "Parish Press archive" shared drive. No card, no other service.
 * Setup steps: uploader/SETUP.md in the parish_harvester repository.
 *
 * A parish's private link is
 *   https://www.parishpress.ie/upload/#p=<parish key>&k=<token>
 * where token = first 32 characters of web-safe base64
 *   HMAC-SHA256(secret, "v<version>|<parish key>").
 * The secret is made by setup() and never leaves this script's properties.
 * Uploads are saved as "<YYYY-MM-DD HH-MM-SS> <parish key>.<ext>" (UTC) in
 * the folder "Uploaded by parishes"; the harvest picks them up from there.
 */

// Paste the shared drive's id here: the last part of its web address
// (https://drive.google.com/drive/folders/<THIS PART>), the same value as the
// GitHub secret GDRIVE_ARCHIVE_DRIVE_ID.
var ARCHIVE_DRIVE_ID = '';

var UPLOAD_FOLDER_NAME = 'Uploaded by parishes';
var LINKS_SHEET_NAME = 'Parish Press upload links (private)';
var UPLOAD_PAGE = 'https://www.parishpress.ie/upload/';
var PARISH_LIST_URL = 'https://www.parishpress.ie/upload/parishes.json';
var GITHUB_WORKFLOW_URL =
  'https://api.github.com/repos/Raphoe-Diocese/parish_harvester/actions/workflows/parish-uploads.yml/dispatches';

var MAX_BYTES = 20 * 1024 * 1024;      // after decoding
var PER_PARISH_PER_HOUR = 12;
var ALL_PARISHES_PER_HOUR = 300;
var KEY_RE = /^[a-z0-9_-]{1,80}$/;
var TOKEN_RE = /^[A-Za-z0-9_-]{32}$/;
var TYPES = {
  pdf: 'application/pdf',
  jpg: 'image/jpeg',
  png: 'image/png',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  doc: 'application/msword'
};

// ── Run these from the editor ───────────────────────────────────────────

/** Run once. Makes the secret and the upload folder. Safe to run again. */
function setup() {
  var props = PropertiesService.getScriptProperties();
  if (!props.getProperty('SECRET')) {
    var bytes = [];
    for (var i = 0; i < 4; i++) bytes.push(Utilities.getUuid());
    var raw = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes.join('|') + new Date().getTime());
    props.setProperty('SECRET', Utilities.base64EncodeWebSafe(raw));
  }
  var folder = uploadFolder_();
  Logger.log('Ready. Uploads will be saved in: ' + folder.getName() + ' (' + folder.getUrl() + ')');
}

/** Writes every parish's private upload link to a Google Sheet in My Drive. */
function makeUploadLinks() {
  var parishes = JSON.parse(UrlFetchApp.fetch(PARISH_LIST_URL).getContentText()).parishes;
  var rows = [['Diocese', 'Parish', 'Parish key', 'Private upload link (share only with that parish office)']];
  parishes.forEach(function (p) {
    rows.push([p.diocese_name, p.name, p.key, linkFor_(p.key)]);
  });
  var files = DriveApp.getFilesByName(LINKS_SHEET_NAME);
  var sheet = files.hasNext() ? SpreadsheetApp.open(files.next()) : SpreadsheetApp.create(LINKS_SHEET_NAME);
  var tab = sheet.getSheets()[0];
  tab.clear();
  tab.getRange(1, 1, rows.length, rows[0].length).setValues(rows);
  tab.setFrozenRows(1);
  tab.autoResizeColumns(1, 3);
  Logger.log(rows.length - 1 + ' links written to ' + sheet.getUrl());
}

/**
 * A link has leaked or a secretary has left: put the parish key below and
 * run this. The old link stops working at once; the log shows the new one.
 */
function replaceLinkForParish() {
  var key = 'PUT-PARISH-KEY-HERE';
  if (!KEY_RE.test(key)) throw new Error('Put the parish key in replaceLinkForParish first.');
  var versions = linkVersions_();
  versions[key] = (versions[key] || 1) + 1;
  PropertiesService.getScriptProperties().setProperty('LINK_VERSIONS', JSON.stringify(versions));
  Logger.log('New link for ' + key + ': ' + linkFor_(key));
}

// ── Web app ─────────────────────────────────────────────────────────────

/** GET ?action=check&p=<key>&k=<token> → is the link good, last upload. */
function doGet(e) {
  var q = (e && e.parameter) || {};
  if (q.action === 'unsub' || q.action === 'confirm') return readerGet_(q);   // Readers.gs
  if (q.action !== 'check') return json_({ status: 'ok', service: 'Parish Press uploader' });
  if (!validLink_(q.p, q.k)) return json_(fail_('key', 'This upload link is not valid. Ask Parish Press for a new link.'));
  return json_({ status: 'success', parish: q.p, last_upload: lastUpload_(q.p) });
}

/**
 * POST body (sent as text/plain so the browser needs no CORS preflight):
 * {"p": key, "k": token, "ext": "pdf", "name": "file name", "data": base64,
 *  "reference": "PPU-…"}
 */
function doPost(e) {
  var reference = '';
  if (e && e.parameter && e.parameter.action === 'unsub') return readerOneClick_(e);   // Gmail/Outlook unsubscribe button
  try {
    var body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (body.action === 'signup') return readerSignup_(body);   // Readers.gs
    if (body.action === 'outreach_click') return outreachClick_(body);   // Outreach.gs
    reference = /^PPU-[0-9A-F]{16}$/.test(body.reference) ? body.reference : '';
    if (!validLink_(body.p, body.k)) {
      return json_(fail_('key', 'This upload link is not valid. Ask Parish Press for a new link.', reference));
    }
    var ext = String(body.ext || '').toLowerCase();
    if (ext === 'jpeg') ext = 'jpg';
    if (!TYPES[ext]) {
      return json_(fail_('type', 'Choose a PDF, a Word document (.docx or .doc) or photos (JPG or PNG).', reference));
    }
    if (typeof body.data !== 'string' || body.data.length > Math.ceil(MAX_BYTES / 3) * 4 + 8) {
      return json_(fail_('size', 'The file is too big. Choose a file under 20 MB.', reference));
    }
    var bytes = Utilities.base64Decode(body.data);
    if (bytes.length === 0) return json_(fail_('missing_file', 'No file arrived. Choose the file and try again.', reference));
    if (bytes.length > MAX_BYTES) return json_(fail_('size', 'The file is too big. Choose a file under 20 MB.', reference));
    if (!looksLike_(ext, bytes)) {
      return json_(fail_('type', 'This file could not be read as a ' + ext.toUpperCase() + '. Open it to check, or save it as a PDF.', reference));
    }
    if (!underRateLimit_(body.p)) {
      return json_(fail_('rate_limit', 'Too many uploads in the last hour. Please try again later.', reference));
    }
    var stamp = Utilities.formatDate(new Date(), 'Etc/UTC', 'yyyy-MM-dd HH-mm-ss');
    var name = stamp + ' ' + body.p + '.' + ext;
    var blob = Utilities.newBlob(bytes, TYPES[ext], name);
    var file = uploadFolder_().createFile(blob);
    PropertiesService.getScriptProperties().setProperty('LAST|' + body.p,
      Utilities.formatDate(new Date(), 'Etc/UTC', "yyyy-MM-dd'T'HH:mm:ss'Z'"));
    file.setDescription('Uploaded through the Parish Press uploader. Original name: ' +
      String(body.name || '').slice(0, 200) + (reference ? '. Reference ' + reference : ''));
    pingGitHub_();
    return json_({ status: 'success', reference: reference, saved_as: name,
      message: 'Thank you. Your newsletter has arrived and will be on Parish Press within about an hour.' });
  } catch (err) {
    console.error('Upload failed', reference, err && err.stack || err);
    return json_(fail_('server', 'Parish Press could not save the file just now. Please try again in a few minutes.', reference));
  }
}

// ── Helpers ─────────────────────────────────────────────────────────────

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function fail_(code, message, reference) {
  return { status: 'error', code: code, message: message, reference: reference || '' };
}

function secret_() {
  var s = PropertiesService.getScriptProperties().getProperty('SECRET');
  if (!s) throw new Error('Run setup() first.');
  return s;
}

function linkVersions_() {
  try {
    return JSON.parse(PropertiesService.getScriptProperties().getProperty('LINK_VERSIONS') || '{}');
  } catch (err) {
    return {};
  }
}

function tokenFor_(key) {
  var version = linkVersions_()[key] || 1;
  var sig = Utilities.computeHmacSha256Signature('v' + version + '|' + key, secret_());
  return Utilities.base64EncodeWebSafe(sig).slice(0, 32);
}

function linkFor_(key) {
  return UPLOAD_PAGE + '#p=' + encodeURIComponent(key) + '&k=' + tokenFor_(key);
}

/** Constant-time compare, so the token cannot be guessed a letter at a time. */
function validLink_(key, token) {
  if (typeof key !== 'string' || typeof token !== 'string') return false;
  if (!KEY_RE.test(key) || !TOKEN_RE.test(token)) return false;
  var good = tokenFor_(key);
  var diff = 0;
  for (var i = 0; i < good.length; i++) diff |= good.charCodeAt(i) ^ token.charCodeAt(i);
  return diff === 0;
}

function startsWith_(bytes, sig) {
  if (bytes.length < sig.length) return false;
  for (var i = 0; i < sig.length; i++) {
    if ((bytes[i] & 0xff) !== sig[i]) return false;
  }
  return true;
}

function looksLike_(ext, bytes) {
  if (ext === 'pdf') {
    var head = [];
    for (var i = 0; i < Math.min(bytes.length, 1024); i++) head.push(bytes[i] & 0xff);
    return String.fromCharCode.apply(null, head).indexOf('%PDF-') !== -1;
  }
  if (ext === 'jpg') return startsWith_(bytes, [0xff, 0xd8, 0xff]);
  if (ext === 'png') return startsWith_(bytes, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (ext === 'docx') return startsWith_(bytes, [0x50, 0x4b, 0x03, 0x04]);
  // Old Word .doc (Word 97–2003): an OLE compound file. Converted to PDF by the harvest.
  if (ext === 'doc') return startsWith_(bytes, [0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]);
  return false;
}

function underRateLimit_(key) {
  var cache = CacheService.getScriptCache();
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var hour = Utilities.formatDate(new Date(), 'Etc/UTC', 'yyyyMMddHH');
    var pk = 'n|' + hour + '|' + key;
    var ak = 'n|' + hour + '|*';
    var mine = Number(cache.get(pk) || 0);
    var all = Number(cache.get(ak) || 0);
    if (mine >= PER_PARISH_PER_HOUR || all >= ALL_PARISHES_PER_HOUR) return false;
    cache.put(pk, String(mine + 1), 3600);
    cache.put(ak, String(all + 1), 3600);
    return true;
  } finally {
    lock.releaseLock();
  }
}

function uploadFolder_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('UPLOAD_FOLDER_ID');
  if (id) {
    try {
      return DriveApp.getFolderById(id);
    } catch (err) {
      // Folder deleted: make it again below.
    }
  }
  if (!ARCHIVE_DRIVE_ID) throw new Error('Put the shared drive id in ARCHIVE_DRIVE_ID first.');
  var root = DriveApp.getFolderById(ARCHIVE_DRIVE_ID);
  var found = root.getFoldersByName(UPLOAD_FOLDER_NAME);
  var folder = found.hasNext() ? found.next() : root.createFolder(UPLOAD_FOLDER_NAME);
  props.setProperty('UPLOAD_FOLDER_ID', folder.getId());
  return folder;
}

function lastUpload_(key) {
  return PropertiesService.getScriptProperties().getProperty('LAST|' + key) || '';
}

/**
 * Optional: start the GitHub pickup straight away instead of at its next
 * 20-minute check. Only if a GitHub token was saved as script property
 * GITHUB_TOKEN (fine-grained, this repository, Actions: read and write).
 */
function pingGitHub_() {
  var token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) return;
  var cache = CacheService.getScriptCache();
  if (cache.get('pinged')) return;
  cache.put('pinged', '1', 300);
  try {
    UrlFetchApp.fetch(GITHUB_WORKFLOW_URL, {
      method: 'post',
      contentType: 'application/json',
      headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json' },
      payload: JSON.stringify({ ref: 'main' }),
      muteHttpExceptions: true
    });
  } catch (err) {
    console.warn('GitHub ping failed', err);
  }
}
