---
title: Forensic audit step 3 - merge rules and Haiku second opinion; problems by diocese
model: claude-haiku-5-5
effort: medium
max_turns: 35
max_usd: 0.60
sparse: audit
---
Files in audit/2026-12-15/:
- site-audit.csv: the rule-based audit of every parish page on the live site (one row per parish page; the "problems" column holds short codes).
- pages-audit.csv: problems on the diocese, Christmas, events and contacts pages.
- haiku-second-opinion.jsonl: one line per published parish PDF, {"custom_id": "<diocese>__<key>", "result", "text"}. "text" is a JSON object with parish_matches, parish_named, printed_date, date_text, in_target_week, is_parish_newsletter, doc_type, confidence and reason. Parse it defensively: strip code fences, and treat bad JSON as "unparsed".
- summary.md: the rule-based summary.

Write ONE Python script under api-data/ (never committed), run it, and check the output by eye. It should do this:
1. Join each published PDF's audit row with its Haiku verdict on custom_id. Build the id from the diocese and parish key exactly as first-pages.jsonl did; check that every id matches, and report any that don't.
2. Put each published file in one class:
   - BOTH: rules flagged wrong parish, old or following week, or not a newsletter, AND Haiku agrees with confidence 0.7 or more (parish_matches "no", in_target_week "no", or is_parish_newsletter "no").
   - HAIKU_ONLY: Haiku says one of those "no"s with confidence 0.8 or more, but the rules did not flag it.
   - RULES_ONLY: the rules flagged it, but Haiku says yes to all three with confidence 0.8 or more.
   - UNSURE: either side unsure or low confidence, with any flag.
   - CLEAN: no flag on either side.
3. Write audit/2026-12-15/final.csv: the audit columns, the Haiku fields, and the class.
4. Write audit/2026-12-15/by-diocese.md, for Frank, in plain English with dates as DD/MM/YYYY:
   - A table with one row per diocese. Columns: parish pages, this week, holding, older issue, and the published files that are wrong parish, old or next week, or not a newsletter (BOTH plus HAIKU_ONLY), garbled text, and Christmas/events mismatches.
   - The 15 worst cases, in this order: wrong parish first, then an old issue shown as this week, then non-newsletters. Give each one's evidence: the rule codes, Haiku's reason and date_text, and the page URL.
   - Every BOTH and HAIKU_ONLY file in a full list, with one line of evidence each.
   - The RULES_ONLY count, with 5 examples. These are probably the rules' false alarms.
   - What the audit could not check.
5. Put a 10-line "Second opinion" section at the top of summary.md, keeping the rest of the file as it is.
Your final message gives the class counts, the per-diocese table and the 15 worst cases.
