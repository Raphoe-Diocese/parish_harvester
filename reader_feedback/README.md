# Reader feedback pilot · 14/12/2026

**Off by default.** Do not enable until Frank approves the pilot after the reliability review. This is separate from office outreach and reader subscriptions. No mail, automatic corrections or new harvest sources.

## Review before release

1. Use a new private Google spreadsheet with restricted access. In its own bound Apps Script project paste Feedback.gs, run initialise once as the owner and check the Inbox and Summary tabs. Do not mix this with the uploader project.
2. With approval, deploy that project as a web app running as owner and accepting anonymous submissions. If anonymous access is unavailable, leave the buttons off. Test in a signed-out browser with dummy records. Only a confirmation in the new tab indicates acceptance.
3. Put the public web app /exec URL alone in assets/feedback-endpoint.txt in a **test build** before site enrichment. Never put credentials there. Rebuild from clean pages. For rollback remove the setting, rebuild and disable the web app. Never commit the spreadsheet, private notes or links.
4. Check an individual reader, a missing newsletter, a collection spanning two parishes and both text and PDF views on mobile. Check the parish selection, a correction, repeat submission, a Facebook suggestion, a refused submission and the summary. Check the live site's form policy and Google access before any public rollout.

## Sunday review

Use Parish Press → Refresh summary in the sheet. The harvest week is the batch label. The edition fingerprint identifies the local PDF or fallback reader page. Check printed dates separately. Wrong parish reports come first within a week. Tick off a reviewed row by setting Resolved to TRUE. Share only verified aggregate findings in the repository review log. There is no automatic GitHub or email notification.

Treat every submission as unverified. Confirm the publisher, parish and printed Sunday before changing a source. Never publish advance copies early. Facebook pages may require a login. Avoid private groups. Never follow untrusted links automatically.

The form requests no name or email. Google handles the submission. Review the privacy notice and set a retention period before enabling. The random tab token is used in a short-lived cache for duplicate and volume control. Counts are reports, not verified people. Cache limits are best effort and a public endpoint can attract spam. Monitor the pilot and close access if abused.

Run the local tests with python -m pytest tests/test_reader_feedback.py and node --check docs/assets/reader-feedback.js. The tests use fake storage. A real submission and review on Google still need proof.
