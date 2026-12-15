# Reader report form: proposal for Frank (15/12/2026)

Status: **draft for your approval. Nothing is deployed.** This branch (`api/reader-form`) becomes a PR only after you approve the wording below. To see it: open `notes/reader-form-preview.html` in a browser. It shows the real form at phone width (390px) in four states.

What changed in one paragraph: the form is now a short list of plain questions with big tap targets, in the site's menu-header teal (`#166678`), headed by the parish and the week the reader is looking at. An optional email box (for a reply only) is built but stays **off** until the Google script is updated. Every report records the exact file the reader saw. Every type of report has a named checker, a deadline, a fix and a way to close the row. Nothing is ever emailed automatically.

PR #750 kept: the button text "Report a problem", the "Help us find this newsletter" variant for holding pages, and the second button above the PDF box on parish pages. Everything else is new.

---

## 1. Wording: old and new, side by side

"Old" is what is on the live site now (PR #750 wording, plus the older labels it left in place).

### Buttons and headings

| Where | Old | New |
|---|---|---|
| Button under a newsletter | Report a problem | **Report a problem** (kept) |
| Button on a holding page | Help us find this newsletter | **Help us find this newsletter** (kept) |
| Dialog heading | Report a problem with this newsletter | **Report a problem with this newsletter** (kept), now on a teal band |
| Line under the heading | (none) | **Ardara · Week of 13/12/2026** (parish page) or **Week of 13/12/2026** (diocese page). Shows the reader exactly what we think they are looking at |
| Holding page: intro | (none) | **If you know where this newsletter is published, please tell us. We will check it before we use it.** |
| Send button | Send feedback | **Send report** |
| Cancel button | Cancel | **Cancel** (kept) |

### Questions and options

| Where | Old | New |
|---|---|---|
| Parish (diocese pages only; parish pages show it in the heading) | Parish / Choose a parish | **Which parish is this about?** / Choose a parish |
| Main question | What would you like to tell us? / Choose an option (drop-down) | **What is the problem?** (a list of big buttons, no drop-down) |
| wrong parish | Wrong parish | **This is the wrong parish** |
| wrong week | Wrong week | **This is the wrong week** |
| missing pages | Missing pages | **Pages are missing** |
| won't open | Won’t open | **It will not open** |
| Mass time or event | Mass time or event is wrong | **A Mass time or event is wrong** |
| text wrong | Text is wrong | **The text version has mistakes** |
| reader knows source | I know where to find it | **I know where it is published** |
| other | Something else | **Something else** (kept) |
| correct | ✓ Right parish and week | Under a small line **Or, if nothing is wrong:** → **This is the right newsletter** |
| Source question | Where is it published? / Choose a source | **Where is it published?** / Choose one (same six answers: Parish website, Facebook, PDF, Photo, In church only, Other) |
| Frequency | How often? | **How often is it published?** (same four answers: Unsure, Weekly, Occasionally, Christmas or Easter) |
| Link | Public link (optional) | **Link (optional)** (shown only for "I know where it is published", "A Mass time or event is wrong" and "Something else") |
| Free text | Details (optional), always the same | The question changes with the choice, always "(optional)": wrong parish **Which parish should it be?**; wrong week **Which week is it for?**; pages **Which pages are missing?**; won't open **What happened when you tried to open it?**; event **What should it say?**; text **What is wrong, and on which page?**; source **Anything else we should know?**; something else **Please tell us more**; right newsletter **Anything you would like to add?** |
| Email (new) | (none) | **Your email, only if you would like a reply (optional)** with the line **We use your email only to reply about this report. We delete it within a year.** (box is off until the script is updated; see section 3) |
| Privacy note | Private review by Parish Press via Google. Please leave out personal details. A new tab will confirm receipt. | **Only the Parish Press team sees your report. Please do not include personal details. A new tab will confirm that we have received it.** |

### Thank-you and error messages (these come from the Google script, not the page)

| Situation | Old | New |
|---|---|---|
| Received | Thank you. Your feedback has been recorded for review. | **Thank you. Your report has been recorded and we will check it.** |
| Sent twice | Thank you. This report has already been received. | **Thank you. We already have this report.** |
| Form problem | Please check the form and try again. | **Sorry, we could not send that. Please check the form and try again.** |
| Too many | Too many reports. Please try again later. | **Too many reports just now. Please try again later.** |
| Could not save | Could not confirm receipt. Please try again later. | **Sorry, we could not confirm receipt. Please try again later.** |

The thank-you still opens in a new tab, as today. That is the only way to be sure Google accepted the report (the old rule "only a confirmation in the new tab means accepted" still holds). Showing it inside the form would need a different script reply; I have not done that.

## 2. Layout (mobile first)

One column, same on a phone and a desktop (it is just wider than the phone on a desktop, max 26rem):

1. Teal band: heading, then parish and week in smaller text.
2. (Diocese pages only) Which parish is this about? A drop-down, already set to the parish the reader was looking at when they pressed the button (from the PDF page or the text they were reading).
3. What is the problem? Eight big rows, each at least 44px tall with a 22px round button, the chosen row turns pale teal. Then "Or, if nothing is wrong:" and the ninth row.
4. Only what the choice needs appears: "I know where it is published" adds the source and how-often boxes; a link box appears for source, event and other.
5. The free-text question (300 characters, as today).
6. Email box (only when switched on) with its one-line note.
7. The privacy line, then **Send report** (solid teal) above **Cancel** (outlined teal) on a phone; side by side from 30rem wide.

Holding pages: the question list is hidden. The reader sees the intro line, where it is published, how often, link, note, email. The report is sent as the usual "source" type, so the Sheet and the script do not change.

Other points: one form per page (one `id="pp-feedback"`; the second button above the PDF box just opens the same form); every tap target is 44px or more (a test measures them in a real browser at 390px); no horizontal scrolling at 390px (also tested); colours are the menu-header teal only; a spam-trap box stays hidden off-screen.

## 3. How an answer lands in the Sheet

Sheet "Parish Press reader reports (private)", tab **Inbox**. One row per report. Columns A to M are exactly as today, so existing rows and the Summary tab are untouched. N to R are new and are added after them.

| Col | Header | Type | What it holds | Posted field (unchanged name) |
|---|---|---|---|---|
| A | Received | date and time | when Google got it | (set by script) |
| B | Week | text `YYYY-MM-DD` | the harvest week the page was built for | `week` |
| C | Diocese | text | diocese folder key, e.g. `raphoe` | `folder` |
| D | Parish | text | parish key, e.g. `ardara` | `parish` |
| E | Edition | text, 20 hex characters | **file hash of the newsletter shown**: the first 20 characters of the SHA-256 of that page's PDF (or of the diocese combined PDF; or of the page itself if there is no PDF) | `edition` |
| F | Report | text | one of the nine types: parish, week, pages, broken, text, event, source, correct, other | `kind` |
| G | View | text | `pdf`, `text` or `reader` | `view` |
| H | Page | text | page number in the combined PDF when the reader was on a diocese page | `page` |
| I | Source | text | only for "source" reports | `source` |
| J | Frequency | text | only for "source" reports | `frequency` |
| K | Link | text | reader's link, `http`/`https` only | `link` |
| L | Note | text | reader's words (saved with a leading `'` so a spreadsheet cannot run them as a formula) | `note` |
| M | Resolved | TRUE/FALSE | closed or not (FALSE on arrival) | (set by script) |
| N | Resolution | text | **new**, filled by us when closing (section 4) | none |
| O | Resolved by | text | **new**, who closed it | none |
| P | Resolved on | date `DD/MM/YYYY` | **new**, when it was closed | none |
| Q | Page URL | text | **new**: the address of the page the reader was on, without anything after `?` or `#` | `pageurl` (new) |
| R | Reply email | text | **new**, only if the reader typed one | `email` (new) |

The hidden `token` (random per browser tab) is used only to stop duplicates and floods; it is not stored.

**Tying a report to the exact file.** Parish + Week + Edition identify the file. To fetch it: find the PDF named on the Page URL and run `sha256sum <file> | cut -c1-20`. If the number differs from column E, the file was replaced after the reader saw it (a later harvest). Say so in Resolution. Limit: the hash is worked out when the site is built. A reader who kept a tab open across a rebuild is still reporting on the old file, and the hash shows that.

### What the Apps Script must change (you paste this; I cannot deploy it)

The new form works with the **old** script, because every old field is still posted with the same name and value. Only the new optional extras are ignored. To use them, replace the script with `reader_feedback/Feedback.gs` from this branch. The changes are exactly:

1. `columns`: add `Resolution`, `Resolved by`, `Resolved on`, `Page URL`, `Reply email` after `Resolved`.
2. `initialise`: also rewrite the header row so old tabs get the new headers (data rows untouched).
3. `validate`: accept optional `pageurl` (https, at most 300 characters) and optional `email` (looks like an address, at most 120 characters). A bad value rejects the report. The nine `kind` values are unchanged.
4. `saveFeedback`: append five more cells (three empty, then the page URL and the email; the email is saved with a leading `'`).
5. The five reply messages in the table above.

Steps are in `reader_feedback/README.md` ("Form v2"): paste, run `initialise` once, Deploy > Manage deployments > New version (the URL stays the same). Then add a file `docs/assets/feedback-reply-enabled.txt` (any text) and rebuild. That file is the switch for the email box. Until it exists the form never asks for an email, so no reader can type an address that gets thrown away. To turn the email box off again, delete the file.

Emails are deleted with the row after 365 days (the existing weekly purge). Better still: clear the Reply email cell as soon as the reader has been answered (section 4).

## 4. What we do with each report

**Who checks.** You, or someone you name. The API worker can prepare evidence (open the page, read the printed date, compare hashes) but cannot close a row, change a live file or send anything without your yes.

**When we read the Sheet.** Saturday evening, Sunday morning before 12:00, and Monday after the deploy (the same rhythm as your existing referee 5). Use Parish Press > Refresh summary first: it lists open reports by week, diocese, parish and type, wrong parish first.

**Deadlines.**
- Wrong parish, wrong week, missing pages: **fixed or held before the Sunday 14:00 harvest** if they arrive before Sunday 12:00. If they arrive later, they are handled on Monday after the deploy and the Resolution says "after Sunday harvest".
- It will not open: within one day.
- Mass time or event: within two days, the same day if it is the next Mass.
- Source, text, something else: within seven days.
- Right newsletter: not urgent; counted weekly.

| Type | Evidence we gather first | Fix we apply | If it turns out the site was right |
|---|---|---|---|
| **parish** (wrong parish) | The Page URL and Edition; open that exact file; compare the masthead or parish name with the parish key; check the recipe's address and the alias list (an alias gap such as Kilmoremoy / Ballina is not a wrong file) | **Hold** the file so the holding page shows (as in #754), then **recipe fix** for that one parish with a proof pack (source page, chosen URL, HTTP and PDF check, date) | Resolution "checked, correct"; add the alias if the name was just spelt differently |
| **week** (wrong week) | Printed Sunday date in the file versus the Week column; the parish's own source page | Old file: **hold** it and **recipe fix** if the recipe grabbed a stale link. Double Christmas issue: follow your decision on the 21-day rule, do not hold | Printed date is right: "checked, correct" |
| **pages** (missing pages) | Page count in the file against the source; for diocese pages, the parish's page range in the combined PDF | **Recipe fix** and re-fetch if the capture was cut short; if the source itself is short, say so in Resolution | Source and file match: "checked, source is short" |
| **broken** (will not open) | Open the Page URL and the PDF link directly; HTTP status; try a second browser | Re-fetch or rebuild; if the file is bad, **hold** until a good one is captured | Opens fine: "cannot reproduce" (ask by email if they left one) |
| **event** (Mass time or event) | The printed line in the PDF; the Christmas/events data (`parishes/christmas_2026/<diocese>.json`) and the What's on page | **Christmas/events correction** in that data, shown to you before it goes live | Printed text matches: "checked, correct" |
| **text** (text version mistakes) | The reader's page and text against the PDF page | Re-read that page; log a pattern for the OCR list. Not a hold (the PDF is still right) | Text matches: "checked, correct" |
| **source** (reader knows where) | Treated as unverified. Confirm the publisher, the parish and the printed Sunday. Never follow a link automatically; avoid private groups and logins; never publish an advance copy early | If verified: queue a **recipe trial** for that one parish (proof pack first) | Not the right publisher: "not usable", say why |
| **other** | Read it, then re-type it as one of the above in Resolution | As that type | n/a |
| **correct** | none | Used as confirmation, see below | n/a |

**Thanking the reader.** There are **no automatic emails**. If a row has a Reply email, the worker can write a short draft for you:

> Thank you for telling us about the newsletter for [parish], week of [DD/MM/YYYY]. [We have corrected it. / We checked it and it is right. / We could not fix it yet and will look again.] Parish Press

You read it and send it yourself, or don't. Nothing is sent without your yes. After replying, write "Thanked by email on DD/MM/YYYY" in Resolution and **clear the Reply email cell**. With no email, there is no reply and no thanks, only the fix.

**Closing a row.** Set Resolved to TRUE, then fill:
- **Resolution:** one word from this list, then one line: *fixed recipe*, *held*, *corrected text*, *corrected event*, *checked correct*, *cannot reproduce*, *source verified and queued*, *not usable*, *duplicate*, *after Sunday harvest*. Add the evidence in the line (PR or run number, or the printed date).
- **Resolved by:** your name or the checker's.
- **Resolved on:** `DD/MM/YYYY`.

Closed rows drop out of the Summary. Several readers reporting the same Week + Diocese + Parish + Edition + type are one job; close them all with the same Resolution.

**What "right newsletter" reports are for.** A "right newsletter" report for a given Parish + Week + Edition is evidence that the recipe delivered the right parish and week to a real reader. It goes into the proof pack when a recipe is repaired or promoted (Phase 3 and 4 of AGENTS.md). Rules: it never overrides a problem report on the same edition; one report is a weak signal (counts are tabs, not verified people), so it supports but never replaces the HTTP, PDF and date checks; a parish with no reports at all is not "unproven wrong", only unconfirmed.

## 5. Decisions I made and what I need from you

1. Kept the nine report types and every field name, so the old script keeps working. New labels only.
2. Kept "Report a problem" and "Help us find this newsletter". Please say if you want different words for the button.
3. Hid the question list on holding pages (they have no newsletter to be wrong). A reader there can only say where it is published.
4. The email box is off by default behind a switch file, so we never collect an address that is not saved.
5. Not done: showing the thank-you inside the form (needs a script reply that the page can read), automatic emails (you said no), changing the live site.
6. **Your yes needed** on: the wording tables above; the deadlines in section 4; the draft thank-you; pasting `Feedback.gs` and adding the switch file.

## 6. What has been tested (15/12/2026)

- `python -m pytest tests/test_reader_form.py tests/test_reader_feedback.py`: new tests run the real form in headless Chromium at 390px and capture what is posted for each of the nine types, check 44px tap targets, the teal band, one form per page, the holding variant and the email switch, and feed each posted form to the real script's `validate()`.
- `node reader_feedback/selftest.cjs` covers the script changes.
- **Not tested:** a real submission to Google, a real sheet, and the live site. A test with dummy records in a signed-out browser is the first step after you paste the script (README step 9).
