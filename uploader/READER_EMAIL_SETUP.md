# Weekly reader email — setup (Raphoe first)

Code: `uploader/apps_script/Readers.gs`, in the same "Parish Press Uploader" Apps
Script project as `Code.gs` and `EmailIn.gs`. Sends as **Parish Press
<bulletins@parishpress.ie>** (Gmail "Send mail as", DKIM on parishpress.ie).
The reader list is **private**: it lives only in the Google Sheet "Parish Press
readers (private)" in Frank's Drive, never in this repository.

## What it does

- **Sunday 18:00–21:00 (Irish time)**: each hour it checks whether the diocese
  page shows this Sunday's date; the first time it does, it sends the short
  weekly email to every *active* reader of that diocese, once.
- **Every reader email** has the reader's own one-tap Unsubscribe link
  (parishpress.ie/email/) and `List-Unsubscribe` headers (mailto + one-click),
  so Gmail/Outlook show their own Unsubscribe button. Unsubscribes take effect
  at once. Bounces (mailer-daemon) mark the reader *bounced*. Both are checked
  every 15 minutes.
- **Sign-up box** on every diocese page and every parish page (deploy step
  `scripts/inject_signup_box.py`; behaviour in `docs/assets/signup.js`) →
  confirmation email → the reader is active only after clicking it. On a parish
  page the box also saves the parish (see "Parish readers" below).
- **Parish readers (Frank, 15/12/2026: "that's all they'll get is the parish
  newsletter, whenever that's available").** A reader who signed up on a parish page
  has a Parish and a Parish page stored. They get **only** that parish's email, never
  the diocese one: subject "<Parish> parish newsletter – DD/MM/YYYY", one link to the
  parish page (and its PDF link if the page has one) and the usual Unsubscribe line.
  The confirm email is "Please confirm: <Parish> newsletter by email".
  - *Available* = the live parish page shows its own line "This week's bulletin for
    <Parish> — DD/MM/YYYY" with this week's Sunday (the same line the site writes;
    a stale page says "This is the newsletter from … — this week's isn't online yet").
    The page is fetched, nothing new is stored in the repo.
  - *This week* runs from Sunday 18:00 (Irish time) to the next Sunday 18:00 (Frank, 25/12/2026: the emails go after both harvests of the day).
    The 15-minute `readerMailJob` checks every active parish reader: if the page shows
    this week's newsletter and the reader has not been sent one this week, it sends
    it. So it goes out on Sunday evening if the page is ready, otherwise the first run
    after it appears (Monday, Tuesday, ... Saturday), once. If it never appears that
    week, nothing is sent.
  - *Never twice:* the week's Sunday is written to the **Parish week sent** column
    (column M, after "Parish page") **before** sending, like the reminder; a failed send
    is not retried. A reader who already got an email this week (Last sent) is skipped.
  - Nothing is sent unless `READER_SENDING` is on. Readers with no parish (the
    MailerLite import and /email/ sign-ups) still get the diocese email exactly as
    before; the Sunday diocese job skips parish readers. Add the header **Parish week
    sent** in M1 (or run **setupReaders**); the sheet works without it.
- **One reminder** (every 15 minutes, in `readerMailJob`): a *pending* reader who
  signed up on the website 24 hours to 14 days ago and was never reminded gets the
  confirm email once more ("Reminder: please confirm your … parish newsletters
  email"). It says it is the only reminder and that ignoring it sends nothing
  more. The **Reminded** column is stamped first, so it can never go twice;
  active, unsubscribed, bounced and imported readers never get one.
  To stop reminders: Project Settings → Script properties → add
  `READER_REMINDERS` = `off` (delete it to turn them back on).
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

## Updating Readers.gs for parish sign-ups and the reminder (Frank, once)

The sheet keeps working if you skip step 3 (new columns just fill in from the
right), but do all four.

1. Open the Apps Script project → file **Readers** → select all → paste the whole
   new `uploader/apps_script/Readers.gs` over it → **Save**.
2. **Deploy → Manage deployments → pencil → Version: New version → Deploy**
   (the web app address stays the same; the sign-up box needs this version).
3. Add the four new column headers **after "Last sent"** (cells J1 to M1 of the
   *Readers* tab of "Parish Press readers (private)"), spelled exactly:
   `Parish`   `Reminded`   `Parish page`   `Parish week sent`
   (Or run **setupReaders** once: it writes any missing headers and refreshes the
   triggers; it sends nothing.) Never insert columns before "Last sent".
4. Check: on a parish page on parishpress.ie sign up with your own address. The
   email should be titled "Please confirm: <Parish> newsletter by email",
   and the new row should show the parish in **Parish**. Then delete that row.

**What happens on the first run after pasting (read before step 1).** The
reminder job runs every 15 minutes, so within about 15 minutes of pasting it
sends **one reminder to every pending website sign-up from the last 14 days**
who has not been reminded. Today that is about 5 rows, one of them the admin's
own test address. Each gets it once only. If you would rather not send them,
turn reminders off **before** pasting: Project Settings → Script properties →
add `READER_REMINDERS` = `off`. Delete that property later to turn them on.

**Google's re-authorisation prompt.** After you paste and save, the next time
you run a function or deploy, Google may show "Authorization required" (the
script now needs a permission it did not ask for before). Click **Review
permissions** → choose the digitaladmin@ account → if it says "Google hasn't
verified this app", click **Advanced** → **Go to (project name) (unsafe)** →
**Allow**. It is your own script, so this is expected. Then deploy the new
version as in step 2.

Test without sending anything: `node uploader/apps_script/readers_selftest.js`
(prints "Readers self-test: all passed").
