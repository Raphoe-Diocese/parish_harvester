# Right newsletters, 06/12/2026 vs 13/12/2026 (count-1213)

Generated 15/12/2026 by `audit/count-1213/scripts/count_1213.py` (`snapshot` for each cut-off, then `merge`). Final numbers come from one clean run: the four snapshots in parallel, then one merge (`numbers.json`, 15/12 run). Earlier runs overlapped and were discarded. Nothing outside `audit/count-1213/` was changed in git. Scratch (code archives, logs, pypdf page text) is in `api-data/count-1213/`, not committed.

## Snapshots (git commits read with `git show`, never checked out)

| Label | Week | Cut-off | Commit | Report `downloaded` rows | Unique parish keys |
|---|---|---|---|---|---|
| 0612_mon | 06/12/2026 | Monday | 564f2350f4ee8ac38ad4089d3a883c6f8038f894 | 505 | 504 |
| 0612_wed | 06/12/2026 | Wednesday | e14f9eb3c935d5457f8bd9dd207900b05cb6610e | 534 | 533 |
| 1213_mon | 13/12/2026 | Monday | 8808ce375ef89aa3cc06cc01b29e18280567a55c | 499 | 499 |
| 1213_wed | 13/12/2026 | Wednesday (current main) | 97221e5fb6fd191770a954bb79f3dd35bf86fa2b | 503 | 503 |

- Wednesday cut-off for 06/12: last main commit touching `Bulletins/report.txt` before 2026-12-09T23:59Z is `e14f9eb3c` (09/12/2026 21:34:48Z). `git fetch --depth=1 origin <sha>` printed "couldn't find remote ref" for the two Wednesday shas, but both objects were already present from the depth-400 main fetch, so I read them with `git show`.
- Duplicates: 06/12 Monday and Wednesday each list one parish key twice in report.json (`aughavas`, shown as "Aughavas" and "Cloone", one file `NL1777.pdf`). Counted once, by key.
- Which PDF is counted: the **published** copy `docs/parishes/<diocese>/<key>.pdf` (what readers get), else the harvest cache `Bulletins/<file>`. The two copies often differ. In 1213_wed, 488 keys use the docs copy, 3 use Bulletins, 12 have no PDF. In several parishes the Bulletins copy is an older newsletter (Carrickmacross Bulletins shows "Sunday 13th September 2026"; docs shows 13/12/2026).
- Per-file hashes: `snapshots/<label>.csv` gives `pdf_path`, `pdf_sha256`, `pdf_source`, `bulletins_path`, `bulletins_sha256`, `docs_path`, `docs_sha256` for every parish key. Summaries: `snapshots/<label>.summary.json`.
- The report's `last_pdf_sha256` matches almost no published file: 1213_wed 0 of 491; 1213_mon 10 of 485 (475 mismatches); 06/12 Wednesday 11 of 522 (511 mismatches); 06/12 Monday 0 of 489 (489 mismatches). So the report hash cannot prove which PDF was published.

## Headline counts (rule-verified)

Rule-verified means the repo's own date reader (`harvester/bulletin_freshness.py`) and identity code (`harvester/parish_identity.py`, via `scripts/verify_parish_identity.py`, with main's code for every snapshot) agree.
- **right** = printed date in the target week AND masthead / page 1 names the own parish.
- **wrong** = printed date before the target week, OR another parish named in the masthead.
- **unsure** = everything else (undated, ahead, no text, weak or no identity).
- "Real newsletter" is only checked as "at least 60 characters of text". Flyers and timetables are not detected by rules.

| Cut-off | Week | Downloaded (keys) | Rule right | Rule wrong | Rule unsure |
|---|---|---|---|---|---|
| Monday | 06/12/2026 | 504 | **223** | 34 | 247 |
| Monday | 13/12/2026 | 499 | **234** | 19 | 246 |
| Wednesday | 06/12/2026 | 533 | **243** | 29 | 261 |
| Wednesday | 13/12/2026 | 503 | **239** | 21 | 243 |

Rule-right moves 223 → 234 (+11) on Monday and 243 → 239 (−4) on Wednesday. Those are rule numbers, not audited numbers, and the rule check below shows they overstate "right" by about 15%. No reliable difference between the weeks is shown yet.

## 13/12/2026 with the 15/12 audit verdicts (`audit/2026-12-15/final.csv`, branch api/audit `5ea1c33`)

Audit class maps to: right = CLEAN; wrong = BOTH; unsure = UNSURE, RULES_ONLY or HAIKU_ONLY. The audit covers 476 parish keys, all of which are in the 13/12 snapshots.

| Cut-off | Downloaded | Audit right (CLEAN) | Audit wrong (BOTH) | Audit unsure | No 15/12 verdict | File changed after Monday |
|---|---|---|---|---|---|---|
| Wednesday (current main) | 503 | **315** | 9 | 152 (UNSURE 101 + RULES_ONLY 39 + HAIKU_ONLY 12) | 27 | — |
| Monday | 499 | **209** | 7 | 93 | 19 | 171 (their Monday status has no verdict, so unknown) |

- Monday row: 209 + 7 + 93 + 19 = 328, the 499 keys minus the 171 whose published file changed by Wednesday.
- 13/12 right by audit is 315 of 503 (Wednesday). The 27 keys with no verdict are "unknown", not wrong.

## 06/12/2026: no audit verdicts yet

- Verdicts reused from the 15/12 audit: **0**. No 06/12 published PDF is byte-identical (same sha256) to any 13/12 PDF, and none is identical across different keys. Nothing was skipped on that basis.
- So there is **no audit-verified count for 06/12**. Only the rule counts above exist.
- Rule evidence, Wednesday 06/12 (533 keys):
  - Printed-date class: in_week 281, undated 167, old 11, ahead 9, NO_TEXT 54, NO_PDF 11.
  - Identity: own_parish 400, other 18, unsure 115.
- Rule evidence, Wednesday 13/12 (503 keys):
  - Printed-date class: in_week 271, undated 152, old 10, ahead 5, NO_TEXT 53, NO_PDF 12.
  - Identity: own_parish 383, other 12, unsure 108.
- Monday 06/12 (504 keys): in_week 262, undated 155, old 12, ahead 9, NO_TEXT 51, NO_PDF 15. Identity: own_parish 363, other 22, unsure 119.
- Monday 13/12 (499 keys): in_week 266, undated 151, old 8, ahead 5, NO_TEXT 55, NO_PDF 14. Identity: own_parish 376, other 12, unsure 111.

## Rule check against the 15/12 audit (13/12 Wednesday, the 476 audited keys)

| Rule verdict | Audit CLEAN | Audit UNSURE | Audit RULES_ONLY | Audit HAIKU_ONLY | Audit BOTH |
|---|---|---|---|---|---|
| right (235) | 199 | 19 | 13 | 3 | 1 |
| unsure | 115 | 80 | 14 | 9 | 5 |
| wrong (18) | 1 | 2 | 12 | 0 | 3 |

- Of the 235 rule-"right" parishes the audit reviewed, 199 (85%) are audit CLEAN. So rule "right" **overstates** right by up to about 36 of 235 (about 15%).
- One rule "wrong" is audit CLEAN (a possible false alarm).
- Treat the rule "right" figures as an upper bound. Use the audit where it exists.

## Step 2: first-page texts for 06/12 (for the Haiku batch)

- File: `audit/count-1213/first-pages-0612.jsonl`, 526 rows, 1,194,792 bytes.
- custom_id: `2026-12-06|<diocese slug>|<parish key>` (ISO date for the week).
- text: `Parish: <display name> (<diocese display name>). Target Sunday: 06/12/2026.` then the pypdf page-1 text, first 2,500 characters. Page text is from the published copy, not Bulletins/.
- Keys: 539 for 06/12 (533 Wednesday, plus 6 that appear only in the Monday snapshot, whose Monday file is used).
- Not written (`unreadable-0612.csv`): 13 keys with no readable PDF.
- 4 rows have no body text (image-only or unreadable page 1). They are in the JSONL so the batch can mark them NO_TEXT.
- Body-text check on the 526 rows (header excluded): 274 name 6 December, 143 name 13 December, 219 name neither. Some 06/12 newsletters name 13 December, probably for next Sunday's Mass, but this could also mean wrong-week files. The batch has to settle it.

## What the Haiku batch over first-pages-0612.jsonl still has to settle

1. Printed issue date: 06/12/2026 (in week), earlier (old), or none?
2. Own parish: own parish, another parish, joint newsletter, or unclear?
3. Real newsletter, not a timetable, flyer, poster, prayer card or link card.
4. The 4 empty and 13 unreadable keys: NO_TEXT or NO_PDF, not a verdict.

The batch output must use the same CLEAN / UNSURE / BOTH categories as the 15/12 audit, so 06/12 and 13/12 compare like for like.

## Unknown

- 06/12 right count by audit: **unknown** until the batch runs.
- 13/12 Monday right count for the 171 keys whose file changed after Monday: **unknown**.
- 13/12 right count for the 27 keys with no 15/12 verdict: **unknown**.
- Whether the Wednesday rule difference (243 vs 239) or Monday (223 vs 234) is a real change: **unknown** until both weeks have audit verdicts.
