---
title: Forensic audit of the live site, step 1 (rule-based checks)
model: claude-sonnet-5-5
effort: high
max_turns: 70
max_usd: 2.00
sparse: harvester scripts tests parishes
---
Frank wants a forensic look at the live site, https://www.parishpress.ie. Readers in every diocese must get the right newsletter for their parish, for this week, with no missing pages. This run is READ-ONLY on the site: you only fetch pages and files. Do not change any repo code outside audit/.

First run `pip install -q pymupdf requests` (they are not preinstalled).

Reuse what exists rather than writing new logic. Read only the parts you need:
- scripts/site_scoreboard.py: it already crawls the live site (its Fetcher, parse_diocese and measure functions know the page structure, the "this week" and holding states, the PDFs and the mega PDF page indexes).
- scripts/verify_parish_identity.py: its identity classes (OK, LIKELY_OK, SHARED, SUSPECT, NO_TEXT) and date classes (THIS_WEEK, OLD, UNDATED), and its date_evidence.
- scripts/publication_guard.py (pdf_problem), and harvester/bulletin_freshness.py (saved_bulletin_issue_date).
The target week is the one the live site says it shows (Sunday 13/12/2026 unless the site says otherwise). Use the repo's own date classes and say which you used.

Write audit/site_audit.py (it stays on this branch only), run it over the WHOLE live site, and fix it until it runs clean. Keep downloads under api-data/ and fetch politely (about 8 at a time, with retries). For every diocese page and every parish page, check:
1. The state: this week, holding page, or an older issue shown with a banner.
2. For every published parish PDF: it downloads and opens; its page count; and, where the diocese collated PDF's page index lists the parish, that the index's page count matches.
3. The printed newsletter date against the target week, with the date text found as evidence.
4. The parish name: does the file belong to this parish (identity class, with the matching or clashing names as evidence)?
5. Is it a parish newsletter, or a poster, prayer card, accounts page, diocesan safeguarding newsletter, Christmas timetable only, or an archive/listing page? Use plain, explainable rules (page count, word count, telling phrases such as "income and expenditure", "statement of accounts", "safeguarding", "prayer card", "archive") and show the phrase that decided it.
6. The text version (the parish -ocr page): present, and not garbled. Killina (Meath) reads "Page 1 Killina" over and over. Flag text where repeated lines dominate, where it is mostly the parish name and page numbers, or where it is near-empty while the PDF has pages.
7. The Christmas page(s), the What's on / events page(s) and the contacts page (find them from the home page and diocese navigation): every link works (HTTP status), every parish they name links to a real parish page, and they agree with the parish pages. For example, flag Christmas times shown for a parish whose newsletter is held or is an older issue, with the source issue date if shown.
8. Every diocese page: its links work, its counts match its parish pages, and its collated PDF opens.

Write, under audit/2026-12-15/:
- site-audit.csv: one row per parish page: diocese, parish key, parish name, page URL, state, PDF URL, pdf_opens, pages, index_pages, printed_date, date_class, identity_class, doc_type, text_ok, problems (semicolon-separated short codes), evidence (short quotes).
- pages-audit.csv: one row per problem found on diocese, Christmas, events and contacts pages: page, problem, evidence, link.
- first-pages.jsonl: for every published parish PDF, one line {"custom_id": "<diocese>__<key>" with only letters, digits, _ and - and at most 64 characters, "text": ...}. The text must say "Parish: <name> (<diocese>). Target week: Sunday 13/12/2026." and then give the first page's text, cut to 3,000 characters. A second run sends these to Haiku as a second opinion.
- summary.md: counts of each problem by diocese, then every problem with its evidence, worst first. Worst means a reader gets the wrong parish, an old week, missing pages, or a file that is not a newsletter.
Your final message gives the headline counts, the ten worst problems, and anything you could not check.
