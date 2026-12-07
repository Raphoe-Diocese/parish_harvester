# Email-in — parishes email their newsletter to bulletins@parishpress.ie

Free. No new account, no card. Runs on the same nonprofit Google account as
the uploader (digitaladmin@), in the same Apps Script project.

```
Parish office adds bulletins@parishpress.ie to the list it already emails
  → Gmail filter labels the email "Parish bulletins"
  → every 15 minutes checkBulletinEmails() (uploader/apps_script/EmailIn.gs):
       PDF attachment  → saved as it is
       Word .docx      → saved; the harvest converts it
       photos          → one photo saved, or several joined into one PDF
       a link to a PDF or Google Drive file in the email → fetched
       a newsletter written in the email itself (Mailchimp etc.) → made into a PDF
  → saved in "Uploaded by parishes" as "<date> <time> <parish>.pdf",
    exactly like an upload; parish-uploads.yml puts it on the site within ~30 min
```

**Nothing from a new sender is published** until you say which parish it is.
Emails that are not clearly a newsletter wait for you. Subscription
confirmation emails ("please confirm") wait for you to click.

## Steps for Frank (about 10 minutes, once)

Signed in as **digitaladmin@** (the account that owns the "Parish Press
archive" shared drive):

1. **Make the address.** Google Admin console (admin.google.com) → Directory
   → Users → digitaladmin → **User information → Alternate email addresses
   (email aliases)** → add `bulletins` @raphoepastoral.ie → Save. (Free. It
   can take up to an hour to start receiving.)
2. **Make the Gmail filter.** In Gmail as digitaladmin@: search box → show
   search options → **To:** `bulletins@parishpress.ie OR bulletins@raphoepastoral.ie` → **Create filter** (both addresses deliver to this inbox)
   → tick **Skip the Inbox**, **Apply the label: New label… "Parish
   bulletins"**, **Never send it to Spam** → Create filter.
3. **Add the script.** Open the "Parish Press uploader" project at
   https://script.google.com (if you have not made it yet, do steps 1–3 of
   `uploader/SETUP.md` first). Press **+ → Script**, name it `EmailIn`, and
   paste in the whole of
   [`uploader/apps_script/EmailIn.gs`](apps_script/EmailIn.gs). Save.
4. Choose **setupEmailIn** in the function box and press **Run**. Google asks
   for permission (Gmail, Drive, Sheets, triggers): allow it. The log says
   "Ready" and gives the link to a new private sheet **"Parish Press
   bulletin senders (private)"** in your My Drive.
5. **Test.** From your own email, send a PDF to bulletins@parishpress.ie.
   Within 15 minutes your address appears in the sheet's **Senders** tab and
   the email gets the label "Parish bulletins/Check". Type a parish key in
   column B (there is a drop-down; the **Parishes** tab lists every key).
   Within the next 15 minutes the PDF is in "Uploaded by parishes" and the
   **Log** tab says "saved". Then delete that test file from "Uploaded by
   parishes", or it will show on that parish's page this week.

## Each week (a minute or two)

- Gmail label **Parish bulletins/Check**: a new sender (put their parish key
  in the Senders sheet) or an email with no newsletter found (the Log tab
  says why). One sender can serve several parishes: `ardara, glenties`.
- Gmail label **Parish bulletins/Confirm**: a mailing list asking you to
  confirm. Open it and click their confirm link.
- **Gmail Drafts**: on Mondays the script writes ONE friendly reminder for a
  parish that has emailed before but sent nothing for 3 Sundays. Read it and
  press Send, or delete it. It never sends anything itself, and never writes
  a second reminder for the same quiet spell.

Optional: to send reminders *from* bulletins@, add it in Gmail → Settings →
Accounts → **Send mail as**. Without that, drafts come from digitaladmin@.

## 6. Mailing list (Outreach.gs) — finding and checking parish addresses

1. Add `Outreach.gs` to the same Apps Script project (and paste the updated `EmailIn.gs`).
2. Run **findParishEmails** once. It reads each parish's own website (parishes we
   could not get first), writes the address it finds into the **Mailing list** tab
   of the private senders sheet and checks the address's domain can take mail.
   It carries on by itself, a batch a minute, until every parish is done. It sends nothing.
3. Type an address into the **Email** column for any parish it missed, then run **checkAddresses**.
4. When Frank is happy with the wording, type **yes** in "Send?" for the rows to
   email and run **sendRequests** (40 a run). Nothing is ever sent on a timer.
5. Every 15 minutes the Status column updates itself: bounced (dead address),
   auto-reply (address works), replied, sending newsletters, no reply yet.
6. After the agreed interval run **sendFollowUps**: one follow-up, only to rows
   that never answered.
