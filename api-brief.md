---
title: Fable second opinion (final attempt: adaptive thinking at medium effort, room for 32,000 output tokens)
model: claude-fable-5-2
effort: medium
mode: single
thinking: adaptive
max_input_tokens: 400000
max_output_tokens: 32000
max_usd: 4.20
sparse: harvester .github fable-inputs
inputs: STATUS.md AGENTS.md fable-inputs/*.md fable-inputs/*.txt fable-inputs/*.csv main.py harvester/gate.py harvester/bulletin_freshness.py harvester/fetcher.py harvester/keep_this_week.py harvester/report.py harvester/parish_status.py harvester/parish_identity.py scripts/withhold_misfiled_kerry.py scripts/publication_guard.py scripts/add_holding_pages.py .github/workflows/harvest.yml .github/workflows/deploy-pages.yml .github/workflows/late-pickup.yml .github/workflows/ocr-bulletin.yml
output: notes/fable-review-2026-12-15.md
---
You are giving an independent, senior second opinion on the Parish Press project: the GitHub repo Raphoe-Diocese/parish_harvester, which harvests Irish Catholic parish newsletters every Sunday and publishes them at https://www.parishpress.ie. Frank owns it and is a demanding lead who knows what he wants. An AI overseer (Claude) runs the work through cheaper AI workers. The files above are the evidence: STATUS.md and AGENTS.md (the rules and the current state); a forensic audit of the live site from 15/12/2026; the slim-down inventory and plan; the repo tree with line counts; the core decision code (how a file is found, chosen, dated, held and published: main.py, harvester/*, the proposed one gate in harvester/gate.py, scripts/withhold_misfiled_kerry.py, scripts/publication_guard.py, scripts/add_holding_pages.py, and the harvest, deploy, late-pickup and OCR workflows); the latest live-site scoreboard; and the weekly visitor stats.

FRANK'S GOALS (14/12/2026)
- Readers in every diocese get the right newsletter for their parish, on time, every Sunday: no wrong parish, no old week, no missing pages.
- The site and repo run smoothly on their own, with no amateur mistakes and no fixing one thing while breaking another.
- The repo and the code are cut down hard: 7.57 GiB today, 34 workflows (14 push to the repo), scripts/enrich_site.py over 3,400 lines, patch-on-patch scripts (withhold_misfiled_kerry.py now holds files for every diocese), date-stamped one-off tests, 505 branches.
- Later plans: parish outreach emails from 04/01/2027, church-year pages, a community events page per diocese, and possibly selling ads, so visitor stats matter.
- Nothing is deferred to January without a reason. Nothing is called done without proof.
Today is Tuesday 15/12/2026. The next Sunday harvests are on 20/12 and 27/12, at 14:00 Irish time. Christmas Mass times matter most to readers this fortnight.

WHAT HAPPENED RECENTLY (context)
- A midweek "late pickup" on 14/12 replaced correct 13/12 newsletters with an older issue, a St Patrick's Day issue and an accounts page (Ballyhale, Thomastown, Mooncoin), and another pickup published a diocesan safeguarding newsletter as Sutton's. Exact-bytes holds and a proposed "one gate" (date in week, right parish, is a newsletter) are in review. Removing the midweek pickups is approved but not merged.
- About half the deploy runs show as failed. The slim plan finds most were queue cancellations rather than real failures.
- The weekly GitHub Release for 13/12 held the collated PDFs but no parish ZIPs.

PLEASE ANSWER, in plain English, with dates as DD/MM/YYYY, citing the file (and line or section, where you can) for every factual claim:
1. An honest assessment of where the project stands: what is solid, what is fragile, and what is over-built.
2. The five biggest risks to "the right newsletter, on time, every time", ranked, each with the evidence and how likely and how bad it is.
3. The simplest target design with the fewest moving parts. Name what to delete or merge to get there: workflows, scripts, modules, state files, and patch layers.
4. A step-by-step plan for the next two weeks (16/12 to 31/12/2026). Each step needs the proof check that shows it worked, and the step must not put the Sunday harvests on 20/12 and 27/12 at risk.
5. Anything we are missing.
Be concrete and blunt. Where the evidence is thin or you are guessing, say so. Where you disagree with the audit, the slim plan or the proposed gate, say why. Keep the answer under about 3,500 words, and think efficiently: your thinking and the answer share one output budget, and an earlier attempt ran out before it wrote anything.

Note on the gate: harvester/gate.py is the version under review on 15/12/2026. A follow-up run is switching UNDATED_POLICY to "publish" (holding undated files would hide 32 likely-correct newsletters, because the date reader misses formats such as "12th/13th December") and making held parishes keep Christmas times from earlier newsletters.
Left out for size: the full audit summary (the by-diocese file has the counts, the worst cases and every flagged file) and harvester/replay.py, the recipe replay engine (7,446 lines in one file; replay_recipe alone is about 1,217 lines). Its line count is in the repo tree.
