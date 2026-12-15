# Reader feedback pilot · 14/12/2026

**Live on every parish and diocese page since 14/12/2026** (Frank's decision, all dioceses). The switch is `docs/assets/feedback-endpoint.txt`; deleting it turns the form off at the next build. This is separate from office outreach and reader subscriptions. No mail, automatic corrections or new harvest sources.

## Setup (Frank's clicks)

1. Use the private Google Sheet "Parish Press reader reports (private)". If it is ever lost, create a new blank Sheet in Google Drive and keep it private (do not share it).
2. In the Sheet, click Extensions > Apps Script. Delete the starter code, paste in all of reader_feedback/Feedback.gs, and click Save.
3. In the function drop-down at the top choose initialise and click Run. Approve the permission prompt. Back in the Sheet, check that the Inbox and Summary tabs have appeared.
4. Click Deploy > New deployment. Click the cog and choose Web app. Set Execute as: Me and Who has access: Anyone. Click Deploy.
5. Copy the Web app URL. It must end in /exec.
6. Put that URL, and nothing else, in docs/assets/feedback-endpoint.txt and rebuild the site. Never put credentials there.
7. If "Anyone" is not offered, the Google Workspace admin must allow it in the admin settings. Until then leave the file out and the buttons stay off.
8. Any later change to the script only goes live after Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy. The URL stays the same.
9. Test in a signed-out browser with dummy records. Only a confirmation in the new tab means a report was accepted.

Rollback: delete docs/assets/feedback-endpoint.txt, rebuild the site, then disable the deployment (Deploy > Manage deployments > Archive).

If the endpoint file is empty or not a valid https://script.google.com/macros/s/.../exec URL, the build prints a ::warning:: line and publishes without the form. It never fails the deploy.

Reports can be made from every parish page, every diocese page and the combined bulletins (PDF and text views).

## Form v2 (draft 15/12/2026, not deployed until Frank approves `notes/reader-form-proposal.md`)

The new form still posts every old field name, so the old script keeps working. The new script adds five columns after Resolved (Resolution, Resolved by, Resolved on, Page URL, Reply email) and keeps the first 13 columns where they are. To switch it on: paste the new `Feedback.gs`, run `initialise` once (it only rewrites the header row), then Deploy > Manage deployments > New version. Only after that, add a file `docs/assets/feedback-reply-enabled.txt` (any text) so the optional email box appears. Without the file the form never asks for an email, because the old script would drop it.

## Retention

Reports older than 365 days are deleted automatically. initialise installs a weekly trigger (Mondays, early morning) that runs purgeOld; running initialise again does not add a second one.

## Sunday review

Use Parish Press → Refresh summary in the sheet. The harvest week is the batch label. The edition fingerprint identifies the local PDF or fallback reader page. Check printed dates separately. Wrong parish reports come first within a week. Tick off a reviewed row by setting Resolved to TRUE. Share only verified aggregate findings in the repository review log. There is no automatic GitHub or email notification.

Treat every submission as unverified. Confirm the publisher, parish and printed Sunday before changing a source. Never publish advance copies early. Facebook pages may require a login. Avoid private groups. Never follow untrusted links automatically.

The form requests no name. An email is asked for only when the reply switch above is on, is optional, and is used only to reply to that report. Google handles the submission. Review the privacy notice before enabling. Retention is 365 days. The random tab token is used in a short-lived cache for duplicate and volume control. Counts are reports, not verified people. Cache limits are best effort and a public endpoint can attract spam. Monitor the pilot and close access if abused.

Run the local tests with python -m pytest tests/test_reader_feedback.py and node --check docs/assets/reader-feedback.js. The tests use fake storage. A real submission and review on Google still need proof.
