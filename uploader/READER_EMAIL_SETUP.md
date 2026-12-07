# Weekly reader email — setup (Raphoe first)

Code: `uploader/apps_script/Readers.gs`, in the same "Parish Press Uploader" Apps
Script project as `Code.gs` and `EmailIn.gs`. Sends as **Parish Press
<bulletins@parishpress.ie>** (Gmail "Send mail as", DKIM on parishpress.ie).
The reader list is **private**: it lives only in the Google Sheet "Parish Press
readers (private)" in Frank's Drive, never in this repository.

## What it does

- **Sunday 17:00–21:00 (Irish time)**: each hour it checks whether the diocese
  page shows this Sunday's date; the first time it does, it sends the short
  weekly email to every *active* reader of that diocese, once.
- **Every reader email** has the reader's own one-tap Unsubscribe link
  (parishpress.ie/email/) and `List-Unsubscribe` headers (mailto + one-click),
  so Gmail/Outlook show their own Unsubscribe button. Unsubscribes take effect
  at once. Bounces (mailer-daemon) mark the reader *bounced*. Both are checked
  every 15 minutes.
- **Sign-up box** on the diocese page (deploy step `scripts/inject_signup_box.py`)
  → confirmation email → the reader is active only after clicking it.
- **Clicks**: links carry `utm_source=email&utm_campaign=<diocese>-<date>`;
  see them in GoatCounter (parishpress.goatcounter.com). No open tracking.
- **Limits**: stops at 1,400 a day (Workspace allows 2,000); resumes later.

## One-time setup (Frank, signed in as digitaladmin@)

1. Apps Script project → **Services (+)** → **Gmail API** → Add.
2. Add the file **Readers** (paste `Readers.gs`) and the updated `Code.gs`
   and `EmailIn.gs`. Save. **Deploy → Manage deployments → edit → New version**.
3. Run **setupReaders** (allow the permissions Google asks for). The log shows
   the private sheet's link. Sending stays **OFF**.
4. Put the file **"Raphoe subscribers - keep.csv"** in your Google Drive and
   run **importReaders**. Check the Readers tab, then delete the CSV from Drive.
5. Run **sendTestToMe** and look at both emails on phone and computer.
6. When happy: put the first Sunday's date in **sendRelaunch**, run
   **turnSendingOn**, then **sendRelaunch** once. The weekly email then goes
   every Sunday evening by itself. **turnSendingOff** stops everything.

To add a diocese: add it to `READER_DIOCESES` in Readers.gs **and**
`SIGNUP_DIOCESES` in `scripts/inject_signup_box.py`, redeploy.
