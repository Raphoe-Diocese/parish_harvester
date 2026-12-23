---
title: Referee for #858, the harvest of Sunday 27/12/2026
model: claude-opus-5-5
effort: high
max_turns: 60
max_usd: 2
sparse: none
tests: false
---
You are the independent referee of pull request #858 (this branch's code; compare with origin/main: `git fetch --depth=200 origin main && git diff origin/main...HEAD -- . ':!parishes/also_for_later_sundays.json' ':!parishes/words_by_a_person.json'`, or `git log`/`git diff` as the clone allows). You did not write it. Change no code. Write one file, `review-858.md`, in the repo root. If you need more files than the sparse checkout holds, use `git show HEAD:path` or `git sparse-checkout add <dir>`.

The site's owner says: a stale newsletter is ten times worse than none. The next harvest is Sunday 27/12/2026, 14:00, by .github/workflows/harvest.yml (main.py per diocese, then the books, then ocr-bulletin.yml makes the pages). What the change must do:
1. Many parishes have one newsletter for 20 and 27 December. 427 papers of 20/12 are listed by exact file (parishes/also_for_later_sundays.json). One stays for 27/12 only if (a) the paper itself says no other comes out ("no_other"), or (b) the harvest met that very paper as the newest there, or (c) the parish's page had none for this Sunday and, asked again for 20/12, still hands over that very paper, or (d) an earlier run of the same week proved it and nothing unplaceable was met since. 21 papers that announce a new one are never kept.
2. NEW and not yet reviewed: harvester/keep_this_week.py `another_document` and `refuse_other_documents`, called in main.py before anything is kept. When a parish has nothing new, the harvest looks further on its website and brings home whatever it finds. In a trial on 23/12 it took 87 papers for 27/12 from 421 parishes; 14 were a newsletter of September, of 2021, last Christmas's page, a rota, a form. Those 87 files are on branch claude/trial-results under got/files/, what each website gave is in got/<diocese>.json (`git fetch --depth=1 origin claude/trial-results`).
3. NEW: harvester/fetcher.py keeps the refused paper aside (`refused_path`); scripts/put_in_parish_paper.py stores typed words in parishes/words_by_a_person.json; scripts/diocese_links.py and scripts/enrich_site.py say which Sunday a paper is from; harvest.yml stops a hung apt-get or browser download and tries again.

Look for, with a small script where that settles it:
- any way that a stale or wrong paper goes up on 27/12, and any way that a parish's real new newsletter is thrown away. For `another_document` run it on the 87 files with target 27/12/2026 and the published paper docs/parishes/*/KEY.pdf as `last`, open the ones it refuses and ten that it passes, and say which verdicts are wrong. Think of other real newsletters it would refuse: Irish-language ones, scans with a few words of text, pages printed from a website, papers dated only by a feast.
- a crash or a long delay in one diocese's harvest; the order of the steps in main.py; a second run in the same week; a single-parish run (--target-parish); the harvest of 03/01/2027.
- the shell in harvest.yml: `set -euo pipefail` with the retry loop, `sudo timeout`, what happens when all three attempts fail.
- tests that would pass although the rule is wrong.

`review-858.md`: first line APPROVE or FIX FIRST. Then the findings, most serious first: severity (blocker / should fix / minor), file:line, the exact situation in which it goes wrong and what a reader would see, the smallest fix. Then what you checked and how. At most 900 words. No style remarks.
