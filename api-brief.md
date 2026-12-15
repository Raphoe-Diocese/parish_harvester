---
title: Check the 15/12 09:30 midweek pickup (commit e240f556, Down and Connor)
model: claude-haiku-5-5
effort: medium
max_turns: 30
max_usd: 0.40
sparse: none
prefetch: repos/{repo}/commits/e240f556 repos/{repo}/compare/9db59bb...e240f556
---
The midweek late pickup ran at 09:36 on 15/12/2026. Removing it was approved on 14/12, but that change isn't merged yet. Its commit e240f556 ("chore: add harvested bulletins for 2026-12-15") changed docs/mega_pdf/down_and_connor_mega_bulletin.pdf, the .pages.json files, parishes/parish_status.json and every diocese page. On 14/12 a pickup like this replaced correct newsletters with old or wrong files. Did this one?

The prefetch files api-data/prefetch-00.json (the commit) and api-data/prefetch-01.json (compare 9db59bb...e240f556) list the changed files with their patches where small.
1. Fetch the two versions of docs/mega_pdf/down_and_connor_mega_bulletin.pages.json and parishes/parish_status.json from GitHub. The repo is public, so use `https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/<sha>/<path>` with sha 9db59bb and e240f556. Never use git. Find which parishes' entries changed: new file, new pages, new date or new outcome.
2. For each changed parish, download the two versions of its pages in the collated PDF, or its parish file if one is named, to api-data/. Extract the first-page text (`pip install -q pymupdf`) and judge whether the new file is that parish's own newsletter for Sunday 13/12/2026 (or its week), or an older or different document. Quote the date words and the masthead as evidence.
3. Write the answer to audit/2026-12-15/pickup-0930-check.md: a table of parish, before, after, verdict and evidence, plus one line for Frank.
Final message: the table.
