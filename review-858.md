FIX FIRST

## Findings, most serious first

**1. Blocker: old scans still go up for 27/12. `harvester/keep_this_week.py:256` and `:610`.**
`another_document` lets any image page with fewer than 25 words of embedded text through as "a picture", before it looks at dates or the URL. In the 23/12 trial, two such papers pass:
- avoca: `…/uploads/2024/07/Holiday-Mass-Schedule-July-2024.pdf`, the July 2024 holiday Mass schedule.
- kilronan: `…/uploads/23.-.01.2022-.pub-Kilronan-2-pdf-1024x724.jpg`, the bulletin of 23/01/2022.

Both have a valid 20/12 paper on the list. The old scan comes back `ok` and is not the same paper, so line 610 drops the listed paper. The safety net misses the scan too: `freshness_verdict_for_ok_result` gives `unknown / no_date_in_url`, and `picture_without_a_newsletter` only refuses pages where tesseract finds under 4 newsletter words. Both images are clearly readable. On 27/12 a reader would see a 2024 holiday schedule for Avoca and a 2022 bulletin for Kilronan.
Smallest fix: before the picture exemption, refuse when the URL's date or `uploads/YYYY/MM` is more than about 60 days before the target.

**2. Should fix: a real Christmas paper is thrown away whenever the harvest found something else first. `keep_this_week.py:551` and `fetcher.py:2335`.**
`_what_is_there` checks `file_path` before `refused_path`. When the parish's 20/12 paper is refused for its date and the harvest then brings home a rota or an old paper, `refuse_other_documents` correctly refuses that find. But the find is still `file_path`, so the parish's own paper (kept aside in `refused_path`) is never compared. Also, when the further look succeeds, `fetcher.py` returns a new `FetchResult` (`scraped`, `refreshed`, `rescued`), and `refused_path` was only set on the old object. So in exactly this case it is always `None`.
Probe with the PR's fixtures: `refused_path` = our paper, find = a September paper → `kept: []`.
All 17 refused trial parishes are on the list and only 2 are `no_other`, so about 15 (crosshaven, mountrath, newry, longford, …) show nothing on 27/12 although their 20/12 paper is valid for it.
Fix: copy `refused_path` onto the result that `_recover_stale_bulletin` returns. Check `refused_path` first. Treat a result whose `stale_reason` starts with `not_this_sundays_newsletter` as "" (not "other"), and add that reason to `_NONE_FOR_THIS_SUNDAY` so the parish is asked again for 20/12.

**3. Should fix: Irish-language newsletter refused. `keep_this_week.py:219` and `:274`.**
anspideal `Nollaig 2026.pdf` is the real Christmas newsletter: 2,068 words, "Dé Domhnaigh 27ú 11:00r.n.". It is refused with "it names no day from this week on" because no Irish month or day form is read. By finding 2, the listed paper is then not kept either. Fix: treat "Nollaig" as December (and the other Irish months, e.g. Eanáir) in `_FULL_DATE_RE` and `_line_dates`. Or do not refuse for lack of a date when it shares ≥12% of its words with `last`.

**4. Should fix: the forward window lets last year's January paper through, and `--target-parish` runs have no safety net. `keep_this_week.py:274`.**
Adare `…/2026/01/Newsletter-2425-January-2026.pdf` passes. Its "Saturday 24th January" carries no year, is read as 24/01/2027, and so falls inside `target + 28 days`. So does murraghtemplemartin, an 8-word page listing the 20/12 paper ("a picture", line 256). A full run's safety net catches both (`date_behind_of_target`). But `apply_freshness_safety_net` is skipped when `target_parish_key` is set (main.py, around line 407), so a Send & test run would publish both.
Fix: no more than 14 days ahead for dates without a year, and the URL-age rule from finding 1.

**5. Minor: the check after apt-get can pass with nothing installed. `.github/workflows/harvest.yml:140`.**
Under `set -e`, a failing `command -v soffice` on the left of `&&` does not stop the script. In the first job the next line, `gs --version`, then decides the step. Checked: `bash -c 'set -euo pipefail; command -v nosuch && command -v bash; echo STILL'` prints STILL, exit 0. If all three attempts fail and gs is present, the harvest runs without LibreOffice or tesseract. Without tesseract the picture check is silently off.
Fix: one `command -v` per line. Also, `sudo dpkg --configure -a` (lines 137 and 675) has no timeout, and `timeout` cannot kill the root apt-get that `playwright --with-deps` starts through sudo.

**6. Minor: a sure date is accepted without checking the week. `keep_this_week.py:245`.**
A "sure" date returns "" even outside the week (no case seen in the 87). Fix: also require `start <= found <= target`.

**7. Tests that pass although the rule is wrong.** `test_the_harvest_turns_it_away_before_it_decides_what_stays` only covers `no_other`, so finding 2 goes unseen. Nothing covers an old-URL picture, an Irish paper, a year-less January date or a rescued result's `refused_path`.

## What I checked and how
- Ran `another_document(file, url, 27/12/2026, last=docs/parishes/*/KEY.pdf from HEAD)` on all 87 files on `claude/trial-results` (script `/tmp/rv/run87.py`, verdicts in `api-data/verdicts.json`). It refused 17 and passed 70.
- Refusals: 16 right (rota, form, O'Connell sheet, prayer, 2021, Holy Week 2025, June, September, 13/12, listing page, 2025 twice, "not uploaded", donation page, Mass-times card), 1 wrong (anspideal).
- Passes: opened the text of all 70 and rendered avoca, kilronan and parishofmaghera. Wrong: avoca, kilronan, adare, murraghtemplemartin. killardcloughjohnstown is a blog list page. The rest name 27/12 or Christmas 2026.
- main.py order: refuse → `keep_this_weeks_good` (full runs) → keep → safety net (full runs).
- Same-week re-run: a kept paper stays by rule (d) and a proved new paper replaces it. 03/01/2027: the list has only `2026-12-27`, so nothing is kept.
- `look_again`: errors caught, 600 s cap per diocese; no crash path found.
- Ran the PR's three test files: 34 passed, 1 failed (`FileNotFoundError: docs/discovery/batch-bulletin-probes.json`, because the sparse checkout has no `docs/`).
- Full suite and JS tests not run here.
