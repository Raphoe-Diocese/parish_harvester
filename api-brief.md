---
title: Fix the 5 probable wrongly-missing parishes (Clones, Dalkey, Allihies, Ballinskelligs, Boyle)
model: claude-sonnet-5-5
effort: high
max_turns: 70
max_usd: 1.50
tests: true
---
Read AGENTS.md first (recipe repair needs a proof pack). Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 62, stop and write it.

The diagnosis (audit/missing-1213/report.md on branch api/missing-1213; fetch it read-only) found five parishes with a working 13/12 newsletter that we failed to publish:
- Clones (Clogher): "Total timeout exceeded"; the file `Sunday 13th December 2026.pdf` exists.
- Dalkey (Dublin): see section 5 of the report.
- Boyle (Elphin): recipe landed on the diocese card ("directory_html_false_positive"); 06/12 was a real PDF.
- Allihies and Ballinskelligs (Kerry): held by the wrong-copy guard (commit c45a8a78) because both point at the same file and are not declared `shared_bulletin_with`; on 13/12 the file is `Newsletter-13th-Dec-2026.pdf`, a real 13/12 issue.

For each: check the parish website from the runner (it has internet), confirm the current newsletter and its printed date, and make the smallest safe fix (recipe change, `shared_bulletin_with` declaration if the two Kerry parishes genuinely share one newsletter, timeout raise for that one recipe). Write a proof pack per parish to audit/missing-fix-1215/<key>.md (source page, chosen URL, HTTP status, PDF check, printed date, files changed). Do NOT run a harvest and do not touch docs/. Add a test per fix where the code allows (e.g. the shared-bulletin declaration). If a fix is unsafe or the evidence is weak, say so and leave it.
