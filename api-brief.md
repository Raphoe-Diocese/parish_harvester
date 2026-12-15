---
title: The one gate, step 4 - fix the Opus review blockers and adopt Fable's points
model: claude-sonnet-5-5
effort: high
max_turns: 75
max_usd: 2.00
tests: true
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test. An independent Opus review of this branch (run 49523914743, 15/12/2026) approved with fixes, and a Fable second opinion added design points. Make these changes, smallest first, with a test for each. Your FINAL MESSAGE is the report; by turn 65, stop and write it.

BLOCKERS
B1. Donore Avenue (Dublin) is held wrongly. Its 13/12/2026 newsletter says "Collections for Sunday 6 December 2026" near the top, and old_issue_from_pages / text_date_before_harvest_week (harvester/bulletin_freshness.py, around line 2520) takes that as the issue date.
  - Skip dates inside "collection(s) for/from/last Sunday ..." phrases.
  - Never hold on date when the front page names the target Sunday's own title (13/12/2026 is "Third Sunday of Advent" / "Gaudete").
  - Add Donore Avenue's real text (docs/parishes/dublin/donoreavenue-ocr.html) to tests/fixtures/gate_texts.json as a GOOD case.
  - Fix gate.py's comment that says all 5 extra holds are wrong files.
B2. An error inside the gate at deploy stops the whole deploy (`apply_gate` → `gate_verdicts` → `judge()` has no try/except).
  - Catch errors per parish: print `::warning::` and publish that parish.
  - Wrap apply_gate in apply() so the reviewed-incident holds still apply.
  - Add a deploy-time test with the date reader forced to raise.

SHOULD FIX
S1. Circuit breaker. With the status target week one week ahead of the files (as can happen mid-way through a Sunday diocese-by-diocese harvest), the gate held 270 of 473 parishes.
  - Judge only rows whose last_pdf_week equals target_date (the test test_only_ok_parishes_for_the_target_week_are_judged claims this; make the code do it).
  - Add a cap: if the gate would hold more than 15 parishes in one run, hold only the positive non-date reasons (not a newsletter, wrong parish, error page), raise `::error::` with the count, and publish the rest.
  - Test both.
S2. Old undated files such as Ballyhale's January 2025 issue pass under "publish".
  - Add cheap positive evidence: an upload path date in the file's source URL (for example /wp-content/uploads/2025/01/) more than 60 days before the target Sunday is "date outside week".
  - Fable also found that old_issue_from_pages ignores printed dates more than 400 days old (bulletin_freshness.py:2536, `(target - printed).days > 400`). Make a clearly printed date with a year, outside the week, positive evidence however old.
  - Test with Ballyhale's real URL from parishes/parish_status.json and with an Antrim-style 2017 date.
S4. Harvest time: refusal_for_candidate re-reads the date next to judge(). Use judge(...).printed_date for both, so there is one date decision.

FABLE'S POINTS (adopted by the overseer)
F1. Lock-in: an incumbent current-week file is protected from replacement only if it has itself proved an in-week date. An undated incumbent must not block a candidate that proves an in-week date.
F2. For Sunday 20/12, make the harvest-time "held, no incumbent" rule LOG-ONLY behind one named constant (default log-only): record the reason in the report and parish_status, but don't hold. Keep the never-replace rule enforced. Deploy-time holds stay enforced: they are reversible by re-running the deploy.
F3. The held refused file is copied to Bulletins/raw/_rejected_by_guard/ as the kept-current branch already does (_held_result discards it now).
F4. Gold set. From the audit on branch api/audit (`git fetch --depth 1 origin api/audit`, then `git show origin/api/audit:audit/2026-12-15/final.csv`), build tests/fixtures/gate_gold.json: up to 40 "must pass" parishes from the CLEAN class and 10 from RULES_ONLY, plus the must-hold files (thomastown, mooncoin, killeeshil, newtownforbes). Store only keys and short page-1 text excerpts taken from docs/ (no PDFs). Add one test that runs judge() on every gold case: 0 false holds on must-pass, and every must-hold held.

LEAVE FOR LATER (do not do now): moving the incident digests to a JSON file (S5), the Christmas overlap with PR #743 (S3), and the date reader's "12th/13th December" format.

PROVE IT
- Dry run of the deploy-time gate on docs/ for target week 2026-12-13 (default policy): the parishes held, each with its reason. Donore Avenue must NOT be held.
- The mixed-week simulation (target 2026-12-20) must hold at most the cap, and only for positive non-date reasons.
- The deploy chain (see deploy-pages.yml) on two temp copies of docs/: origin/main's scripts against this branch's. Characterise the differences, including the Christmas entries before and after (zero lost).
- Run the full Python suite yourself. The workflow reruns it, plus the JS tests.
