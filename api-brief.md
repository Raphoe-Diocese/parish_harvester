---
title: Wrong files live on 15/12 - holds, Carrickfergus restore, recipe proof packs
model: claude-sonnet-5-5
effort: high
max_turns: 75
max_usd: 2.00
tests: true
---
Read AGENTS.md and STATUS.md first. Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 66, stop and write it.

Main now has #754 (Ossory Ballyhale, Thomastown, Mooncoin and Sutton holds by exact bytes in scripts/withhold_misfiled_kerry.py, REVIEWED list, week 2026-12-13). Use exactly that mechanism; do not invent a new one.

1. CARRICKFERGUS (Down and Connor, key carrickparish or similar). The 15/12 09:30 midweek pickup replaced its correct 13/12 newsletter with a one-page Mass-times sheet (evidence: audit/2026-12-15/pickup-0930-check.md on branch api/pickup-check; fetch it read-only). Restore the correct 13/12 file from git history (find the commit before the pickup, `git fetch --depth=50 origin main`), and its OCR text page, and make sure the status row is consistent. If a restore is unsafe, hold the wrong file instead and say why.
2. CANDIDATE HOLDS from the 15/12 audit (audit/2026-12-15/final.csv and by-diocese.md on branch api/audit) and the Fable review (notes/fable-review-2026-12-15.md on api/fable): old issues Antrim (2017), Killanny (2021), Nenagh (April), Clonskeagh (October), Maghera (29/11); not newsletters Ratoath, Sacred Heart, Ballindine; wrong parish Kilbride and Barndarrig, Ballinora, Cummer.
   - For EACH, open the PDF text yourself and decide: hold (wrong parish / not a newsletter), banner (genuine own-parish but older issue: use the existing older-issue banner, not a hold), or leave (an alias or a misread; e.g. Kilmoremoy = Ballina, Killedan = Kiltimagh). Write the evidence line you relied on.
   - Hold only by exact bytes, week 2026-12-13, with a reason per row.
3. Recipe proof packs (do not change recipes): for Ballyhale, Thomastown, Mooncoin and Carrickfergus, find from their parish websites (the runner has internet) where the current newsletter lives, and write the proof pack per AGENTS.md (source page, URL, HTTP, PDF, printed date) to audit/recipes-1215/<key>.md with the exact recipe change you propose.
4. Tests for every hold and the restore (built from the real files).
Expected scoreboard effect: list it per diocese (this week -N, holding +N, older-issue +N) so the overseer can check the compare.
