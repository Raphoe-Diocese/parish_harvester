# Proof pack: rathfarnham (Dublin) - draft, not yet live-proved

| Item | Evidence |
|---|---|
| Status before | `failed`, skipped placeholder recipe (`link_only`), 70 failures in a row, but `last_pdf_week` 22/11/2026 (site discovery has worked on some Sundays). Last tested 15/12/2026 11:21 UTC. |
| Source page | `https://rathfarnhamparish.ie/` (homepage; probe `found_on`; remembered in `discovery_memory.json`, how `scanner`, proved twice, last 13/12/2026). |
| Chosen file (probe) | `https://rathfarnhamparish.ie/wp-content/uploads/K-Third-Sunday-of-Advent-Cycle-B-December-13th-2026.pdf` |
| Probe evidence | verdict `candidate_verified_masthead`, issue_date 2026-12-13, masthead_verified true, 2,797,231 bytes, PDF. |
| Own host | Yes; the same site as `found_website_for("rathfarnham")` (www.rathfarnhamparish.ie). |
| Recipe | `parishes/recipes/dublin/rathfarnham.json`: `http_scrape_newest_pdf`, start page = homepage, `href_patterns: ["/uploads/k-", "-cycle-"]` (either matches). No dated file pinned. |
| How it finds next week | Name carries the written date (`December-13th-2026`), so 20/12 is `...-December-20th-2026.pdf`. Only a file dated to the target Sunday is accepted. |
| Offline checks | `tests/test_hunt_1215_recipes.py`. |
| Weak spot | One sample name only. If the parish drops the `K-` prefix and the `Cycle-` word, the scrape finds nothing and the recipe fails honestly (no wrong file). `Cycle-B` ends in Nov 2027 (the `-cycle-` pattern still matches Cycle-C). |
| Not proved | No live fetch from this sandbox. Needs a targeted harvest. |
| Files changed | `parishes/recipes/dublin/rathfarnham.json`, `tests/test_hunt_1215_recipes.py` |
