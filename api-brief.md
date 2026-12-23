---
title: Every request Frank ever made, checked against the live site
model: claude-sonnet-5-5
effort: high
max_turns: 70
max_usd: 1.6
sparse: docs/dioceses, docs/events, docs/christmas, docs/assets, notes, scripts, harvester, ocr, tests, uploader, .github, parishes/christmas_2026
prefetch: repos/{repo}/pulls?state=all&sort=created&direction=desc&per_page=100
---
You are the referee, not the builder. Change no code. Write one file: `audit-requests.md` (in the repo root), and nothing else.

Frank owns Parish Press (https://www.parishpress.ie, a free site with Irish parish newsletters). He is not a coder. He says that other AI agents told him things were done when they were not, or were half done, and that good ideas of his were written down and dropped. He wants one honest list.

1. Collect EVERY request, idea or promise of Frank's: the table "Frank's requests" and every other section of GAMEPLAN.md, STATUS.md, AGENTS.md (Parked), docs/WEBSITE_OCR_BACKLOG.md, docs/REVIEW_FINDINGS.md, every file in notes/ and notes/archive/, and docs/*.md. Merge the ones that say the same.
2. For each, look at what is REALLY there today, not at what a note claims: the code, the workflow (switched on? scheduled?), the generated pages under docs/, and above all the live website (`curl -s https://www.parishpress.ie/...`; pages are public; a few fetches a page are enough, wait a second between fetches). A tick, "Done" or "Live" in a note is a claim to be tested, never evidence.
3. Give each a verdict: DONE (say where you saw it live) / HALF DONE (what works, what does not) / SAID DONE, IS NOT (quote the claim with file and line) / NOT STARTED / DROPPED (who, why) / CANNOT TELL (what would settle it).

He asked about these five by name today, so dig deeper there (facts, file:line, PR numbers, what exactly is missing, and the smallest safe way to finish):
a. The Google Drive archive: is it one big lump? What folders and file names does scripts/build_drive_archive.py with .github/workflows/archive-to-drive.yml really make? He wants year / month, about eight files a month for each parish (the PDF and the text for each week), and Irish dates in the names (20-12-2026, not 2026-12-20).
b. Late newsletters (parishes that post on Sunday evening to Wednesday): why exactly was the late pick-up switched off (late-pickup.yml, #744 and around it, notes)? He remembers things being overwritten or old newsletters being brought in. Which of those causes has been fixed since, which not? He wants a cut-off at Wednesday 12 noon.
c. The weekly events (What's On, /events/): he is certain that events are missed, or only half of one is shown so that nobody can tell what it is.
d. The text pages (the words of each newsletter): capitals and other things that make them hard to read.
e. The button that opens an English translation of an Irish-language newsletter in a new tab.

`audit-requests.md`, in plain English that a man who is not a coder understands (developer words only in a last column "for the builder"):
- first the counts: how many done, half done, said done but not, not started, dropped;
- then "Said done, but is not" and "Half done", most useful to readers first;
- then "Good ideas nobody has started", the ten best first, each with one line why readers would gain and a size (small, medium, large);
- then the five named ones, half a page each;
- then the full table: number, date asked, the idea, verdict, evidence (URL or file:line), for the builder.
Dates as DD/MM/YYYY. Never write an email address or a subscriber's name. Never invent: if you did not see it, say so.
