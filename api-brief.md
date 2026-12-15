---
title: Slim-down plan (judge the inventory, with dates)
model: claude-sonnet-5-5
effort: high
max_turns: 60
max_usd: 2.00
sparse: .github harvester scripts tests extension ocr uploader wordpress audit docs/assets slim
---
Read AGENTS.md and STATUS.md first. Frank wants the repo and the code cut down hard, with no fixing one thing while breaking another. Today: 7.57 GiB, 34 workflows (14 push to the repo), scripts/enrich_site.py over 3,400 lines, patch-on-patch scripts (withhold_misfiled_kerry.py now holds files for every diocese), date-stamped one-off tests, 505 branches. Nothing is deferred to January without a reason. Today is Tuesday 15/12/2026. The next Sunday harvests are 20/12 and 27/12, at 14:00 Irish time.

The facts are in slim/: inventory.md, workflows.csv, code-files.csv, tree-size.csv, branches.csv and pdf-facts.csv. They were counted by a Haiku run, so check any fact you rely on against the code (the workflows are in .github/workflows/). The big PDF folders are not checked out.

Write slim/plan.md (at most about 300 lines, plain English, dates as DD/MM/YYYY). It needs these parts:
1. WORKFLOWS. One row per workflow: keep, merge into X, or delete. Give the reason and evidence: 30-day runs and success rate, what it writes, and what depends on it. Find why deploy-pages.yml succeeds only about 52% of the time (1,002 runs in 30 days), and why run-reports.yml ran 2,500 times. Read their triggers and concurrency, and say what to change. Say how many workflows, and how many that push, the plan leaves.
2. DEAD CODE. List the files that are PROVABLY dead: never imported, never run by a workflow, never named in another code file, a test or a doc that is still in use. Give the evidence for each. These are the candidates for the first safe cuts, which a later run deletes with a byte-identical site build and green tests. List separately the files that are probably dead but need Frank's eye (referenced only by tests or docs, or only by a workflow that is itself a delete candidate).
3. ONE-OFFS. The date-stamped and one-off scripts and tests: delete, fold into a normal test, or keep, with the reason for each.
4. BIG FILES. For enrich_site.py, withhold_misfiled_kerry.py and the next three biggest: how to split them into a few modules, with names and line ranges. Mark which split is safe now (pure moves, proved by a byte-identical build) and which needs tests first. For withhold_misfiled_kerry.py, say how its holds could become ONE gate (see harvester/current_guard.py, which may be moving to harvester/gate.py).
5. PDFs AND HISTORY. Use pdf-facts.csv, tree-size.csv and the workflows. Plan: stop committing PDFs, because the weekly Release and the Google Drive archive hold them and the deploy can fill from the Release (check parish-pdfs-to-release.yml, archive-to-drive.yml, harvest.yml and deploy-pages.yml for what exists). Mega PDF generation must stay on (AGENTS.md). Note that mega_pdf/ and docs/mega_pdf/ look like duplicates. Then a one-off history clean-up with a full backup, straight after Sunday 20/12 is proven. Give each step with its date, its proof check, and what needs Frank's yes.
6. BRANCHES. How many can go: merged, no open PR, old prefixes. The rule for deciding, and a list file slim/branches-to-delete.txt for Frank to approve. Delete nothing.
7. ORDER. A dated plan for 16/12 to 31/12/2026, smallest-risk first, each step with its proof check. The Sunday harvests on 20/12 and 27/12 must not be put at risk.
Your final message is a 15-line summary of the plan.
