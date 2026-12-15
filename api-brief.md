---
title: The one gate, step 1 - three proofs before publishing (rules)
model: claude-sonnet-5-5
effort: high
max_turns: 80
max_usd: 2.00
tests: true
---
Read AGENTS.md first. Frank's goal: readers get the right newsletter for their parish, for this week, every Sunday. No wrong parish, no old week, no non-newsletter. He wants ONE gate, not patch on patch, and no fix that breaks something else. It must be ready before the Sunday harvest on 20/12/2026 at 14:00, Irish time.

THE RULE. Every harvested file must prove three things before it is published:
1. Its printed date is in the target week.
2. It belongs to the right parish.
3. It is a parish newsletter: not a poster, prayer card, accounts page, diocesan safeguarding newsletter, Christmas timetable only, website error page, or archive/listing page.
A file that fails is held: the parish gets the holding page. It is never published, and never put over a newer file.

THE REAL FAILURES (build the tests from these):
- Ballyhale (Ossory): a January 2025 issue replaced the 13/12/2026 one.
- Thomastown (Ossory): its 17/03/2026 St Patrick's Day issue.
- Mooncoin (Ossory): a church accounts page for the year to 31/12/2024.
- Sutton (Dublin, St Fintan's): the diocesan "Child Safeguarding & Protection Service NEWSLETTER DECEMBER 2026", not Sutton's own.
All four wrong files are in this checkout now (docs/parishes/ossory/ and docs/parishes/dublin/). Extract SHORT text fixtures from them for the tests (first-page text cut to what the test needs; never commit PDFs). Also add passing fixtures from three or four correct current-week newsletters, so the gate is shown NOT to hold good files.

WHAT EXISTS. This branch is current main plus PR #746 (harvester/current_guard.py, hooked into main.py straight after fetch): it stops a newly fetched file replacing an accepted current-week file unless the new one proves a readable in-week issue date. It reuses bulletin_freshness.saved_bulletin_issue_date (the ONE date reader: never add a second), _pdf_error_page_reason and is_archive_landing_page. Other pieces to reuse, not duplicate:
- scripts/verify_parish_identity.py: identity classes OK, LIKELY_OK, SHARED, SUSPECT, NO_TEXT.
- scripts/publication_guard.py.
- scripts/withhold_misfiled_kerry.py: the deploy's first step; it holds REVIEWED files by exact bytes and knows how to withhold a parish everywhere (parish page, text page, diocese page, collated PDF index).
- scripts/add_holding_pages.py.

BUILD (smallest change that does the job):
a) One module, harvester/gate.py, growing out of current_guard.py (move it; don't keep two). It holds one function that returns a verdict with reasons and evidence for (pdf path or text, parish, diocese, target week). Keep current_guard's "never replace current" rule inside it.
b) Harvest time, at #746's hook in main.py: a newly fetched file is held when it fails a proof on POSITIVE evidence, meaning a printed date outside the week, another parish's name, or non-newsletter phrases. OCR has not run yet at that point, so a file with no readable date is not held here.
c) Deploy time, inside scripts/withhold_misfiled_kerry.py (no workflow edits): every parish PDF in docs/ for the target week (parishes/parish_status.json target_date) goes through the same gate, using the PDF text and, when the PDF has no text layer, the parish -ocr.html text. A failure is withheld through the existing withhold path. This catches files that come by late pickup, uploads or OCR commits.
d) Files with no readable date, or no readable text, at deploy time: Frank's rule says they must prove their date, so the default is HOLD. Put that policy in one clearly named constant and report its effect (below). Do not decide it silently.
e) Make the reasons visible in the report and parish_status (#746 already adds kept_current; extend it, don't duplicate it).

PROVE IT:
- Tests: the four failures are held, for the right reason. The good fixtures pass. A current-week file is never replaced by an older or undated one. Keep #746's tests passing, renamed if the module moves.
- Dry run: run the deploy-time gate over every parish PDF now in docs/parishes for target week 2026-12-13. Give the totals held by reason, per diocese, and list every held parish with its evidence in your report. Give the counts with the undated policy set to HOLD and set to PUBLISH, so Frank can choose with numbers.
- Build: run the deploy chain (see .github/workflows/deploy-pages.yml for the exact order and arguments: withhold_misfiled_kerry.py, then add_holding_pages.py, then enrich_site.py; skip network steps) on two temp copies of docs/ under api-data/, one with origin/main's scripts and one with this branch's. List the differing files. The only differences may be the parishes the gate holds, and the pages that list them.
- Delete what the gate makes redundant only where that is provable, and say what you deleted.
Your final message gives the design in a few lines, the dry-run numbers by reason and diocese with the worst examples, the build diff summary, the tests run, and the open questions for Frank.
