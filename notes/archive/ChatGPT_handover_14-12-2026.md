# Parish Press handover for Claude · 14/12/2026

## Latest checkpoint · 14/12/2026 at 5% credit · read this first

This section supersedes the earlier snapshot below. No merges or deployments in this run. Last checked main 91110ec5b21696740dfd65681adb884fbc21c25e. Fetch again before continuing. Use the GitHub branch names and hashes below, not local scratch commit IDs.

1. [Draft #735](https://github.com/Raphoe-Diocese/parish_harvester/pull/735) on `repair/dec14-follow-up`, 83c7990cba162ef87f5271d15b9ef1dc46bd174d. [Full live evidence and hashes](https://github.com/Raphoe-Diocese/parish_harvester/blob/83c7990cba162ef87f5271d15b9ef1dc46bd174d/audit/2026-12-14/Weekly-release.md). Confirmed cause of lost ZIPs. Both harvest jobs deleted and recreated the weekly release. A single diocese reattached 26 books, including 17 with older indexes. All 26 live readers and PDFs opened. None of those 17 older files matched the linked live bytes. This does not certify their contents. Proposed fix in scripts/publish_weekly_release.py updates only verified, in-scope books and preserves sibling assets. 33 local tests passed with simulated GitHub writes. [CI](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/49336547101) was running. Verify after an authorised build, including ZIP inventory and restored parish files. No deleted files were restored by this patch.
2. [Draft #734](https://github.com/Raphoe-Diocese/parish_harvester/pull/734) on `audit/live-parish-evidence` now at 1b9343ceda9192033c9651304b15fab14af20e8e. Earlier green CI applies to the earlier commit only. Six findings now, including two older issues. 62 other open identity warnings still need independent sign-off. The [Iskaheen publisher](https://www.iskaheenparish.com/bulletin.html) uses content/bulletin.json with image1 and image2. The first image shows Second Sunday of Advent, 06/12/2026. A diary entry for 13/12 on page two is not its issue date. Same older issue on live reader and Derry pages 71–72. Added an exact-file hold with dated standalone banner. Randalstown now has a genuine 12–13 December source in main but the live standalone and live collection page 78 still printed 5–6 December. Preserve the newer book when an older reader remains.
3. Rehearsed #734 against docs and parish_status.json from 91110ec. Nine targeted tests passed. Derry index ended at page 101 with Iskaheen removed. Down and Connor ended at 95 and retained the updated Randalstown at 77–78. Both old standalone readers received dated banners. Christmas validation returned zero errors and 146 warnings. These are staged results only. The older counts below describe the previous build.
4. **Next action for Claude** — check CI on BOTH current PR heads and reconcile the HANDOVER.md insertions on a fresh integration branch. Run the combined full tests and complete Pages staging with actual Release assets. Recheck Iskaheen, Randalstown, Creggan, City Quay, Killina and Durrow across the site including OCR, Christmas and events. Test new replacement files and the 20/12 embargo. Keep the 62 unresolved entries open until there is independent evidence. Do not rely on templated AI judgements. Investigate image-stack first-page dating before trusting dates later in a scan. Confirm with Frank before merging or deploying. Reader feedback #726 remains disabled and the Raphoe range experiment remains local only. Do not send invitations.

## Earlier baseline and detailed reproduction steps

Frank wants bulletin reliability first, private reader feedback second, then a Raphoe-only trial of loading pages as people scroll. Budget is limited. Use one writer, brief summaries and small targeted tests. No radio invitations, parish outreach, email, public reports about individual readers or automatic corrections. Leave main and the live site alone until Frank approves the specific release. Respect the three-clean-Sundays feature freeze. This note is on branch `notes/claude-14-dec`. It changes no site files.

## Start here

1. Fetch the latest main of Raphoe-Diocese/parish_harvester. Read AGENTS.md, docs/REVIEW_FINDINGS.md and HANDOVER.md. Check PR heads and CI again. Last observed main was ef94ae1 with checker #725 merged. Use separate worktrees. Never reset someone else's branch. The SHA references below are on GitHub.
2. Open [the 231-row audit](https://github.com/Raphoe-Diocese/parish_harvester/blob/66993710a5752c4b6d55a812d842d636339952fc/audit/2026-12-14/Live-bulletins.md). It is on [draft #734](https://github.com/Raphoe-Diocese/parish_harvester/pull/734), branch `audit/live-parish-evidence`, commit 66993710a5752c4b6d55a812d842d636339952fc. [GitHub tests passed](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/49332717954). It is unmerged. Do not duplicate the patch.
3. **First open task** — establish which files actually went into the 13/12 Pages build. The public GitHub release response for [bulletins-2026-12-13](https://github.com/Raphoe-Diocese/parish_harvester/releases/tag/bulletins-2026-12-13) listed 26 combined PDFs and zero parish ZIPs. The separate assets API check was inconclusive. Confirm with authenticated GitHub and the actual workflow logs. Inspect .github/workflows/parish-pdfs-to-release.yml and the “Fill missing parish PDFs” step in deploy-pages.yml. Check whether the OCR workflow succeeded and whether ZIP upload ran. Do not rerun deployment to investigate. The ZIP job packages existing parish PDFs, so even a successful upload cannot recreate a newsletter the harvester never found.

## Bulletin repairs and remaining proof

All 158 absent files returned 404 directly. All corresponding readers returned 200 and none linked to the absent file. 145 showed older notices and 13 holding pages. Among 73 identity warnings, five were held and 68 PDFs opened and matched the checkout. 31 original source downloads matched their harvest receipts. This alone proves neither parish nor printed week. Review the 63 remaining open copies individually. Start with sideways scans and weak text. Log the publisher URL, parish masthead or declared sharing, printed issue and page, SHA-256, decision and any uncertainty. Check the original image when OCR fails. A liturgical heading is supporting evidence. Never treat a stamped date, generated label or URL alone as proof. Keep 20/12 copies out until the 20/12 Sunday harvest, including direct files, text, collections, events and Christmas.

The scoped staging guard in scripts/withhold_misfiled_kerry.py checks exact public file bytes and the 13/12 harvest. It removes a combined range only if all rendered pages match. Creggan was a three-page archive, City Quay an incomplete capture, Killina a prayer card and Durrow a concert poster. Randalstown printed 5–6 December. Keep it dated 06/12 on its own reader, PDF view and text view. Eight pages came out in staging. All four fallback websites responded. A new file or Sunday bypasses these rules. Fix the source selection separately with examples and tests. Do not broadly reject legitimate image bulletins.

Run from the #734 checkout with project dependencies, pytest, PyMuPDF and pypdf installed. Use a disposable staging directory. The following is a local rehearsal. Repeat using the complete staged inputs and remaining build steps from deploy-pages.yml before sign-off.

```bash
python -m pytest -q tests/test_reviewed_public_copies.py tests/test_kerry_identity_guard.py tests/test_published_bulletin_pdfs.py
work=$(mktemp -d)
cp -R docs "$work/site"
python scripts/withhold_misfiled_kerry.py "$work/site" parishes/parish_status.json "$work/status.json"
python -m scripts.publication_guard "$work/site" "$work/status.json"
python scripts/check_christmas_curated.py --site "$work/site" --public-status "$work/status.json"
```

19 targeted tests passed. Last indexed pages matched PDF lengths in Derry 103, Dublin 145, Meath 48, Ossory 23 and Down and Connor 94. Christmas validation had zero errors but 146 warnings, including 143 carried-over issue warnings. Verify those against archived sources. After enrichment run `python -m scripts.publication_guard verify-generated "$work/site"`. Check all five affected ranges, neighbouring jumps, A–Z lists, OCR, standalone links, weekly events, Christmas citations and replacement copies. Compare before and after. Once an authorised deployment completes, repeat against www.parishpress.ie with fresh GET requests. Report missing evidence explicitly.

## Private reader feedback

[Draft #726](https://github.com/Raphoe-Diocese/parish_harvester/pull/726) is off. Branch `review/reader-feedback`, commit d34426d0feeffacdec4a5580631592478850e28e. Read reader_feedback/README.md. Rechecked two Python tests, JS syntax and the fake-storage self-test successfully.

```bash
python -m pytest -q tests/test_reader_feedback.py
node --check docs/assets/reader-feedback.js
node reader_feedback/selftest.cjs
```

The proposed inbox is a restricted Google Sheet, not public GitHub issues. Keep only verified aggregate findings in the repo. No inbox emails. Confirm the private destination, retention period and privacy wording with Frank. Use a separate bound Apps Script, never the existing uploader. Run initialise, verify Inbox and Summary and test an approved anonymous owner-run web app signed out. Only the public /exec endpoint goes into assets/feedback-endpoint.txt in a clean test build. Never commit credentials or raw reports. Verify an actual saved row and summary, mobile parish and missing readers, PDF and text, a collection crossing two parishes, manual correction, duplicates, refusal and a public Facebook suggestion. Check form policy and spam controls. Keep off if any proof is missing. To roll back remove the setting, rebuild and disable the endpoint.

## Raphoe scrolling trial

No viewer change committed. See docs/assets/pdf-inpage-viewer.js around prefetchPdfBytes, openPdfDocument and both early prefetch calls. Pages draw on scroll but files up to 24 MiB are fetched in full. Live Raphoe and Dublin returned HTTP 206 for bytes 0–1023. Dublin has 146 pages and requested many ranges up front. Raphoe has 33 pages and fetched all 16,935,644 bytes.

A local Chromium replay at 390 × 844 used the captured live Raphoe HTML and PDF with the matching viewer. Bypassing the whole-file prefetch in memory to exercise the existing range fallback requested 6,974,172 bytes over 28 requests including HEAD by 4.5 seconds, with pages 1–3 drawn. Scrolling halfway requested 7,498,460 bytes cumulatively over 30 requests. These are requested bytes in a replay, not real network timings. Current “fully loaded” wording can appear before the whole file arrives.

On a separate opt-in test branch, select range mode directly for Raphoe and skip both eager prefetch calls. Preserve preview, jumps, zoom, text and full download. Test 206, ignored ranges returning 200, absent length, interruptions and fallback without duplicate downloads. Compare cold mobile first readable page, bytes and request count on throttled 4G with the existing viewer. Earlier range loading was slow. Keep the existing default unless the trial is demonstrably better. Do not roll out to all dioceses.

## End each run

Save a dated Markdown checkpoint on the work branch with the exact commit, tests, live versus staged evidence, blockers and next action. Give Frank a short plain-English update. Do not count a green test as a clean Sunday or a draft as deployed.
