# Parish uploader — switch it on (about 10 minutes, once)

The WordPress "Parish Press Uploader" plugin (16.0.23), rebuilt for the
static parishpress.ie (GAMEPLAN G1, 03/12/2026). Free: no new account, no
card. It runs on the nonprofit Google account that already owns the
"Parish Press archive" shared drive.

How it works:

```
Parish office opens its private link  https://www.parishpress.ie/upload/#p=<parish>&k=<code>
  → chooses a PDF, a Word document or photos, presses "Publish newsletter"
     (photos and several PDFs are joined into one PDF in the browser)
  → Google Apps Script (uploader/apps_script/Code.gs) checks the code,
     the type (PDF/DOCX/JPG/PNG, checked by the file's first bytes),
     the size (20 MB) and the rate (12 an hour per parish, 300 an hour in all)
  → saves "<date> <time> <parish>.pdf" in the shared drive folder
     "Uploaded by parishes"
  → parish-uploads.yml (every 30 min) re-harvests that diocese; the harvest
     uses the upload instead of the parish's recipe for that week
     (harvester/parish_uploads.py), then OCR, pages and the Drive archive
     run as for any newsletter.
```

The code in the link is made from a secret that only the Apps Script holds.
The link's `#` part never reaches parishpress.ie or the visitor counter. One
parish's link cannot upload for another.

## Steps for Frank

Signed in to Google as the account that owns the "Parish Press archive"
shared drive (digitaladmin@):

1. Go to https://script.google.com and press **New project**. Name it
   "Parish Press uploader".
2. Delete what is in `Code.gs`, and paste in the whole of
   [`uploader/apps_script/Code.gs`](apps_script/Code.gs).
   On line ~20, put the shared drive's id between the quotes of
   `var ARCHIVE_DRIVE_ID = '';` — open the shared drive in Drive; the id is
   the last part of the web address (the same value as the GitHub secret
   `GDRIVE_ARCHIVE_DRIVE_ID`). Press the save icon.
3. In the function box at the top choose **setup** and press **Run**. Google
   asks for permission (Drive, external requests): allow it. The log says
   "Ready". A folder "Uploaded by parishes" now exists on the shared drive.
4. **Deploy → New deployment → ⚙ Select type → Web app.** Description
   "Parish uploader"; **Execute as: Me**; **Who has access: Anyone**. Press
   **Deploy** and copy the **Web app URL** (ends in `/exec`). Send that URL
   to Claude (it is not secret; it goes into `docs/upload/config.js`).
   If "Anyone" is not offered, the account's Google Workspace settings
   block public web apps; tell Claude and we will look at it together.
5. When you are ready to hand out links: choose **makeUploadLinks** and
   press **Run**. A Google Sheet "Parish Press upload links (private)"
   appears in your My Drive with every parish's private link. Share each
   link only with that parish's office. **Nothing is sent to anyone** by
   this step.

Optional: to publish within minutes instead of at the next half-hour check,
make a GitHub fine-grained token (this repository only, permission
"Actions: Read and write"), and in the Apps Script editor add it under
**Project Settings → Script properties** as `GITHUB_TOKEN`.

## Looking after it

- **A link has leaked / a secretary left:** in `Code.gs`, put the parish key
  in `replaceLinkForParish`, run it, and give the parish the new link from
  the log. The old link stops at once.
- **Changing Code.gs later:** Deploy → Manage deployments → ✏ → Version:
  New version → Deploy. The `/exec` URL stays the same.
- **Wrong file uploaded:** the parish uploads the right one; the newest
  upload of the week is used. Files are never deleted from the drive.
- **Is it working?** Uploads appear in "Uploaded by parishes"; the run log of
  "Pick up parish uploads" on GitHub lists each new upload and the diocese
  re-harvest; the parish's page shows the newsletter after OCR.

## Not done (yet), compared with the WordPress plugin

- No separate public "latest bulletin" redirect per parish: the parish's
  Parish Press page is that.
- No year ZIP downloads (the Drive archive keeps every week instead).
- No problem-report email alerts (Frank's rule: no emails); failures show on
  the upload page with a reference, and in the Apps Script executions log.
- QR posters and handing out links wait for Frank (outreach is parked).
