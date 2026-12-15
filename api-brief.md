---
title: Email sign-ups - parish-level box, typo check, junk-folder page, one reminder, funnel counts
model: claude-sonnet-5-5
effort: high
max_turns: 80
max_usd: 1.80
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 72, stop and write it. Do not deploy anything.

Frank (owner, 15/12/2026) wants far more email sign-ups. Last week: 8 sign-ups from 10,041 visitors (0.08%; the usual average is about 2%), and only 7 of 12 real sign-ups confirmed (benchmark 65-90%). One was lost to a typo ("yahoo.co.yk"). Today the sign-up box is per diocese (scripts/inject_signup_box.py, docs/email/, docs/assets/), and the Apps Script backend is uploader/apps_script/Readers.gs (sheet columns: Email, Diocese, Status, Token, Added, Confirmed, Unsubscribed, Source, Last sent). The weekly email stays per diocese.

Build, smallest safe changes, each with tests:
1. PARISH PAGES: a sign-up box on every parish page next to the newsletter: "Get the <Diocese> parish newsletters by email every Sunday, with <Parish> first". One field (email); diocese and parish filled in from the page. Keep exactly one sign-up form per page; 44px tap targets; the site's menu-header teal, not the dark teal.
2. GENTLE SLIDE-IN: after the reader scrolls 50% of a parish or diocese page, a small dismissible bar at the bottom (never a full-screen popup), shown at most once per visitor (localStorage in try/catch), never on the /email/ page or when already signed up.
3. TYPO CHECK in the browser before sending: suggest fixes for common domain typos (gmail, hotmail, outlook, yahoo.co.uk, yahoo.ie, icloud, eircom.net, live.ie): "Did you mean ...?" with a one-tap fix. Never change the address without the reader's tap.
4. AFTER SUBMIT: a clear panel: "Nearly done: we've sent a confirm link to <address>. Please check your inbox and your junk or spam folder." with a "Wrong address?" edit link and a "Send it again" button (the backend already re-sends the confirm email to a pending address; respect its 10-minute limit message).
5. FUNNEL COUNTS through the same GoatCounter event mechanism as PR #752 (branch claude/stats-events; read docs/assets/share.js and site-stats.js there and use the SAME naming scheme): signup/box-seen, signup/submit, signup/resend, signup/typo-fixed. No personal data in events.
6. APPS SCRIPT (Readers.gs, keep everything backwards-compatible; append any new columns AFTER "Last sent", e.g. "Parish", "Reminded"):
   - store the optional parish key/name from the sign-up;
   - confirm email subject names the parish or diocese: "Please confirm: <Parish> parish newsletters by email";
   - ONE reminder: in readerMailJob, for rows with Status pending and Source "website sign-up", Added at least 24 hours ago, never reminded: send the confirm email once more with subject "Reminder: please confirm your <Parish/Diocese> parish newsletters email", then stamp Reminded. Never a second reminder. Never to any other status. Its text must still say that if they ignore it nothing more will be sent.
   - weekly email: if the reader has a parish, put that parish's entry first (only if simple and safe; otherwise list it as a follow-up).
   - extend uploader/apps_script/readers_selftest.js for all of this.
   - update uploader/READER_EMAIL_SETUP.md with exact steps for Frank to paste the new Readers.gs into the Apps Script project and add the new column headers.
7. Copy: plain, warm, professional; DD/MM/YYYY dates. A seasonal line is fine: "Includes New Year and Epiphany Mass times".
Report: what changed, test results, screenshots are not possible so describe the box and panel exactly, and list anything left for a follow-up.
