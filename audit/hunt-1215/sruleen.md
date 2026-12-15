# Proof pack: sruleen (Dublin) - draft, not yet live-proved

| Item | Evidence |
|---|---|
| Status before | `failed`, skipped placeholder recipe (`link_only`), 66 failures in a row. Error: "Parish website checked this Sunday: no file dated this week found". Last tested 15/12/2026 11:21 UTC. |
| Source page | `https://sruleenparish.com` (homepage; `found_on` in the probe, also remembered in `parishes/discovery_memory.json`, `how: scanner`, last proved 13/12/2026). |
| Chosen file (probe) | `https://sruleenparish.com/wp-content/plugins/sruleen-parish/assets/newsletters/2026-12-13.pdf` |
| Probe evidence | `batch-bulletin-probes.json` (15/12/2026 14:37 UTC, target 13/12/2026): verdict `candidate_verified_masthead`, issue_date 2026-12-13, masthead_verified true, 1,204,234 bytes, PDF. |
| Own host | Yes, same host as the parish website the repo already records (`found_website_for`). Not a shared host. |
| Recipe | `parishes/recipes/dublin/sruleen.json`: `http_scrape_newest_pdf`, start page = homepage, `href_patterns: ["/assets/newsletters/"]`. No dated file pinned. |
| How it finds next week | The scraper only accepts a link whose name/label dates to the target Sunday (`same_sunday_urls`). File names are `YYYY-MM-DD.pdf`, so 20/12 is `2026-12-20.pdf`. Last week's `2026-12-06.pdf` is not accepted for 13/12. |
| Offline checks | `tests/test_hunt_1215_recipes.py` (found 13/12 file, picks 20/12 file for 20/12, ignores 6/12 file, no pin). |
| Normal referees still apply | PDF check, freshness (printed heading date) and identity gate in the harvest. |
| Not proved | No live fetch from this sandbox. A targeted `--target-parish sruleen` harvest is needed. Homepage may need a browser if the plain fetch is blocked (the scanner used plain HTTP and got it). |
| Files changed | `parishes/recipes/dublin/sruleen.json`, `tests/test_hunt_1215_recipes.py` |
| Tests | see commit message / final report |
