# Frank's requests, checked against the real site (23/12/2026)

I am the referee, not the builder. I changed no code. This is the only file I wrote.
I looked at the live site (parishpress.ie, fetched on 23/12/2026), at GitHub's own status pages for the workflows, at the code, and at the notes. A tick or "Done" in a note counted only as a claim.

**What I could not do:** I could not open the parish PDFs (no PDF reader on the runner), so I never compared a page with its paper original. I did not look at the private sign-up sheet, Google Drive itself, or Frank's phone. Where that mattered, the verdict says CANNOT TELL. I checked a sample of the live site, not every page.

## 1. The counts

I merged everything into 65 separate requests and ideas (the table in section 6).

| Verdict | How many |
|---|---|
| DONE (seen live or on GitHub) | 11 |
| HALF DONE | 21 |
| SAID DONE, IS NOT | 3 |
| NOT STARTED | 18 |
| DROPPED | 2 |
| CANNOT TELL (what would settle it is in the table) | 10 |
| **Total** | **65** |

I read the whole of GAMEPLAN.md's request tables, STATUS.md, HANDOVER.md, AGENTS.md (Parked), and searched the long files (docs/WEBSITE_OCR_BACKLOG.md: 64 ticked and 87 unticked boxes; docs/REVIEW_FINDINGS.md: 133 closed and 184 open findings) by key words rather than line by line. Individual open findings and old backlog boxes are therefore not listed one by one; they are grouped into the rows below.

The honest picture: I found fewer outright false "done" claims than Frank feared. The bigger problems are (1) things that are half done and described as finished or "folded into" something that never arrived, (2) notes that are out of date in both directions, and (3) good ideas that sit in a table with "To do" and no owner.

## 2. Said done, but is not

1. **"Never replace a good newsletter with an older or undated one" (row 2).** GAMEPLAN.md:50 says: "Folded into the one gate (`api/gate`). #746 is superseded." The one gate was never merged (no such pull request among the 760 I fetched; STATUS.md still lists it under "Waiting for Frank"; its 20/12 deadline has passed). #746 was closed without being merged and the file it created does not exist. The rule that caused the 14/12 damage is still in the code (replay.py:2930-2938). Readers are protected only by smaller pieces (see row 2).
2. **"Late pickup runs on Sunday evening only" (row 5).** docs/RUN_NOW.md:72 says it runs at 18:40 and 21:40. GitHub reports that workflow as "disabled_manually" since 15/12/2026, so nothing runs at all. Anyone following that page would think Sunday-evening pickups still happen.
3. **The old site-map page promises feeds and calendars that do not exist (row 62).** /sitemap.html links `feeds/derry_diocese.xml` and `calendars/all.ics`. Both give "page not found" today. GAMEPLAN.md says the feeds were switched off on purpose.

Also out of date (not false claims about readers, but they mislead Frank): GAMEPLAN.md:49 says the Ossory recipes (#762) are "waiting for Frank's merge" but it was merged. docs/WEBSITE_OCR_BACKLOG.md:61, :65 and :69 still say "not live yet" for work that GAMEPLAN says is live. GAMEPLAN.md:77 calls "highlight the source text" parked, yet the What's On "Source text" links already do it.

## 3. Half done (most useful to readers first)

- **Christmas times that stay until a newer newsletter has its own (row 17).** Works: the rule is merged (#743, #827). Missing: #812 (keep held lines) is still open, and nobody wrote down the check "after the 20/12 harvest, do the lines remain?".
- **Christmas lists "nailed" (row 19).** The live page now covers 869 parishes. But GAMEPLAN.md:5 still says the Christmas and What's On lists "are not complete", and 931 parishes are "unverified".
- **Picture-only pages (row 21).** 78 Masses and 41 confessions were found by hand and proposed; none are on the site because #812, #814, #818 are open.
- **What's On (rows 25, 27).** The pages exist for 25 of the 26 dioceses I fetched, but see section 5c: sentences without a name, Masses mixed in, and thin lists.
- **One check before publishing (row 1).** The deploy-time half works. The harvest-time half does not exist.
- **Missing-newsletter page (row 36).** It says plainly "No newsletter here this week" with the last date found and the parish's link. No "send us the link" box.
- **"Check the source / Report a mistake" (row 37).** The source link works on What's On. No "report a mistake" on listings.
- **Reading pictures (rows 29, 34).** Typed text is used first, but pages with a little text and a big picture timetable are never sent to a picture reader.
- **Reader form (row 46), reader review (row 51), contacts (row 52).** Merged, but the live checks were never ticked, or the notes say "still to do".
- **More newsletters / watcher (rows 10, 11).** Nine more newsletters added (#854); the watcher is not built.
- **Rookie mistakes (row 50).** 404 page is good. /christmas/ is 1,937,736 bytes (about 1.9 MB); the notes call heavy pages "left".
- **Pages for parishes with no website (row 54), embed widget (row 57), feature-freeze rule (row 59), stats (row 43), midweek rule (row 65).** See the table.

## 4. Good ideas nobody has started (ten best first)

| # | Idea | Why readers gain | Size |
|---|---|---|---|
| 1 | **New Year and Epiphany Mass times page** (due live before 01/01/2027) | People search for it in the week after Christmas; the pages are 404 today. | medium |
| 2 | **Give every What's On entry a name, place and time** (row 26 and section 5c) | Today a reader sees "The course begins on Wednesday 13 January" with no idea what course. | small to medium |
| 3 | **Late pickup Monday to Wednesday noon, with Frank's cut-off** (section 5b) | Catches parishes that post Sunday evening to Wednesday; 278 first sightings in the last five weeks were Monday to Wednesday. | medium |
| 4 | **Translation link on Irish-language newsletters** (section 5e) | Non-Irish speakers can read a Gaeltacht newsletter. | small (link) to medium (deciding which pages) |
| 5 | **"Send us a missing newsletter link" and "Report a mistake" with the listing filled in** | Readers fix our gaps for us; at the moment nobody is told when a report arrives (GAMEPLAN.md:93). | medium |
| 6 | **Tell Frank when a reader report arrives** (GAMEPLAN.md:93) | Reports do not sit unseen. | small |
| 7 | **Filter What's On: Today / This weekend / Diocese** | Quick answer to "what is on near me this weekend". | medium |
| 8 | **Drive archive by year and month with Irish dates** (section 5a) | Easy to browse; matches what Frank asked. | small to medium |
| 9 | **Repeat events ("every Tuesday", "first Friday")**; about 113 sentences in 86 parishes are skipped on purpose (HANDOVER.md) | Weekly bingo, adoration, clubs: the things people actually look for. | large |
| 10 | **Every past mistake becomes an automatic test** (GAMEPLAN.md:19-25) | The same wrong file (Edenderry, Kilmore, Youghal...) stops coming back. | medium |

Also unstarted: the proof-of-nothing-missed ledger (large), "usually posts on a Monday" lines on parish pages (medium, needs the late-pickup data), moving PDFs out of the repository (1,024 PDFs, 1,384 MB sit in git today; medium).

## 5. The five you asked about

### a. The Google Drive archive

**Is it one big lump?** Not quite, but it is not what you asked for. It is three levels deep: Diocese, then Parish, then every week's files sitting flat in the parish folder. There is no year folder and no month folder.

**What is really made** (scripts/build_drive_archive.py lines 3-14 and 164-262; run by .github/workflows/archive-to-drive.yml):
- `<Diocese>/<Parish>/2026-12-20 <Parish> newsletter.pdf` and `.../2026-12-20 <Parish> newsletter - text.txt` (lines 213 and 220).
- `<Diocese>/Whole diocese each week/2026-12-20 <Diocese> - all parishes.pdf` (line 184).
- `<Diocese>/Contents/2026-12-20 <Diocese> contents.txt` (line 243): what was found and not found.
- `Technical data (for the website team)/<2026-12-20>/` with report and status files.
- Names start with year-month-day (2026-12-20). Inside the text files the dates are already DD/MM/YYYY (`uk()`, line 57), but the file names are not.
- The job runs Monday and Tuesday at 07:30 Dublin time. GitHub's list of runs shows success on 14/12, 15/12, 21/12 and 22/12/2026. `parishes/drive_archive_folders.json` records 26 diocese folders (all marked public) and 603 parish folders. I did not open Drive itself.

**Your wish vs reality.** Two files a week gives about eight a month per parish, exactly your number, and about 104 a year in one flat list. A year/month folder would make it fit. Nothing does this today (GAMEPLAN.md:62 says "To do"). The text files are not in their own folder; they sit beside the PDF.

**Things you would not guess:**
- The parish PDF and text are only added for the week in which the job runs (workflow: `--parish-files` only when the week equals the current report). Earlier weeks get only the whole-diocese PDF.
- Copy is "copy only, never delete", so renaming files would leave the old ones next to the new ones.
- **A trap:** the workflow contains a clean-up step (around lines 114-120) that runs `rclone purge archive:2026` if a top-level folder named "2026" exists. A year folder at the top of the drive would be deleted. A year folder inside each parish folder is safe, but remove that step first.
- The website links to each diocese and parish folder by Google's folder ID, so keep those folders where they are.

**Smallest safe way to finish:** (1) delete the purge step; (2) in build_drive_archive.py put each parish's files in `<Parish>/2026/12 December/` and name them `20-12-2026 Annagry newsletter.pdf` (use `week.strftime("%d-%m-%Y")`; the same for the whole-diocese and contents files); (3) update tests/test_build_drive_archive.py and the "Read me.txt" wording (lines 265-285); (4) leave the old flat files alone; tidy them later by hand, with Frank's yes; (5) run the workflow once for one week and list the folder before trusting it. Because the file name no longer sorts by year, the folders do the sorting. This changes Drive, not the live site, but it still needs Frank's yes.

### b. Late newsletters (Sunday evening to Wednesday)

**Why it was switched off.** PR #744 (merged 15/12/2026, Frank said yes on 14/12) says the midweek runs "waste resources, nobody looks at them, and one run replaced correct newsletters with older or wrong files". On 15/12/2026 the whole workflow was switched off in GitHub: the API shows `disabled_manually`, updated 15/12/2026 10:16 (STATUS.md:50 agrees).

**What actually went wrong on 14/12** (PR #746 text and STATUS.md "Open work" items 3 and 4):
1. A late pickup and a robot commit (0c418da, 18:14) replaced correct 13/12 Ossory newsletters: Ballyhale with a January 2025 issue, Thomastown with its 17/03/2026 St Patrick's Day issue, Mooncoin with an accounts page. The report said "ok" with no date, so no date check fired.
2. Cause one: on a second run in the same week, the good file drops out of the pool and a file with no date but a new web address counts as this Sunday's (replay.py:2930-2938, still in the code).
3. Cause two: one-diocese runs use a shortcut (`patch_report_for_parishes`) that skips the checks the full Sunday run has.
Your memory is right on both: old newsletters were brought in, and good ones were overwritten.

**Fixed since**
- A file we already had before the Wednesday cannot come back under a new name as this week's (bulletin_freshness.py:2209-2230, `_an_earlier_weeks_file`; GAMEPLAN.md:94 says #853, 23/12). Works only for the same file contents.
- A good file from this week is kept on a re-run (harvester/keep_this_week.py, called at main.py:338-340).
- Papers dated for the coming Sunday are refused Monday to Wednesday (`PP_MIDWEEK_PICKUP`, harvest.yml:189 and 673).
- The three Ossory files hidden (#754) and exact-address recipes for several parishes (#762, #794, #799).

**Not fixed**
- The "undated file with a new address counts as this Sunday" rule (replay.py:2930-2938).
- #746's guard never arrived; the "one gate" never arrived.
- One-diocese runs still skip the full checks (no fix among the pull requests I read).
- **No Wednesday noon cut-off exists.** The code only knows whole days: Monday to Wednesday on, Thursday on off (`date +%u -le 3`). A comment in harvester/config.py:55-61 says parishes upload next week's newsletter "not until Wednesday/Thursday", so noon Wednesday fits.

**What the data says** (parishes/arrival_log.json, 732 parishes, 2,666 first sightings, 22/11 to 20/12/2026): Sunday 2,257; Saturday 87; Monday 80; Tuesday 136; Wednesday 62; Thursday 28; Friday 16. Monday to Wednesday is 278 (10%); 222 of those were before Wednesday noon, 56 after. Caution: the date is when our harvest first saw the file, not when the parish posted it, and midweek runs stopped after 14/12.

**Smallest safe way:** do not just switch the workflow back on. First fix the two causes (the undated-new-address rule; run one-diocese pickups through the Sunday checks). Then add crons Monday, Tuesday, Wednesday at about 09:30 Dublin time only, plus a line that refuses to run after Wednesday 12:00. Try one diocese by hand and compare before/after. Needs Frank's yes.

### c. Weekly events (What's On, /events/)

**You are right.** What I saw on 23/12/2026:
- The 25 diocese pages I fetched hold **213 events** in all (median 8 a diocese; Waterford & Lismore 1; Cashel & Emly, Elphin, Galway and Limerick 2 each). It was Christmas week, so that looks thin, but I did not read the originals, so I cannot count the missed ones.
- **Half-shown:** each entry prints one sentence (enrich_site.py:4096 prints only `ev['text']`). Examples: "The course begins on Wednesday 13 January at 7pm in the Columban Hall, Newtown" (Raphoe: which course?), "The next QUIZ will be held on Friday 8th of January." (Glenfin: where, what?), "Wednesday 6th January 2027 8:30pm. €2250 in Prizes Standup Bingo / Raffle Welcome Aboard!" (Inver), "Bingo resumes on 6th January." (Tuosist).
- **Masses in the events list:** 48 of the 213 (23%) look like Masses or confessions, e.g. "Fri 25th 11am THE NATIVITY OF OUR LORD Dannie O'Donnell, County Lane & deceased..." (Templecrone).
- The AI step that finds events is told to return a title, time and location (harvester/events_extractor.py:40), but the page shows only the sentence.
- The same step cuts each newsletter to its **first 12,000 characters** (events_extractor.py:26 and :162), so events near the end of a long newsletter can be lost. I did not count how many newsletters are that long, and did not trace whether every live event comes through this step.
- Repeat events are skipped on purpose (about 113 sentences, 86 parishes; HANDOVER.md).
- docs/REVIEW_FINDINGS.md has 83 open findings about events pages (25 closed): e.g. line 83 (carol service cut off before its start time), line 339 (one carol service as three entries, one a fragment), line 441 (a reconciliation shown without its time). One saved-events file I opened (Ferns, Oylegate) is empty with the error "parish_text_missing".
- GAMEPLAN.md:64 says the page is "Not ready": 107 date mismatches on 15/12 and a target of under 2% wrong for 2 to 3 weeks. I found no measurement of that.

**Smallest safe way:** (1) show the title, place and time the extractor already returns, and when there is no title show the whole sentence plus "from the Raphoe newsletter" (display only, no new data); (2) keep Mass and confession lines off the events list or in their own group; (3) raise the 12,000-character limit or read long newsletters in two parts; (4) start the weekly accuracy count Frank asked for. Do (1) and (2) first.

### d. The text pages (capitals and hard-to-read things)

- **Where:** a text page per diocese (e.g. /bulletins/raphoe-2026-12-20-ocr.html, 204 KB, 3,119 paragraphs, 152 headings) and one per parish (e.g. /parishes/raphoe/annagryparish-ocr.html).
- **Capitals:** the page copies what the parish printed. On the Raphoe page, 21 of 152 headings are ALL CAPITALS ("MASS TIMES", "ANNIVERSARIES/INTENTIONS", "4TH SUNDAY OF ADVENT") and a couple of whole paragraphs are ("ITEMS FOR THE NEWSLETTER MAY BE EDITED OR OMITTED..."). Nothing softens them; the only rule I found (ocr/bulletin_layout.py:250) uses capitals to spot a heading. **I searched every note you listed for "capital", "all caps", "uppercase", "title case": this request is written down nowhere.** It was never tracked.
- **Other things:** small labels such as "Tel" and "Email" show up as headings many times over; one parish page shows "Sat Dec 6.30pm Annie Boyle..." with no day number (I cannot tell whether the paper has it); all 26 Raphoe parishes are on one very long page. Your 07/10 complaint about split words ("S ept", "C ather ine") is still marked "NOW · doing" (backlog line 297); I found none of your five examples on two live pages, which is a thin check.
- Irish stays as printed (rule: do not translate or change Irish).
- **Smallest safe way:** show only the headings, not the body text, in normal capitals, as a display effect (the words copied stay as printed), keep Irish names and short ones such as RNLI and GAA as they are, and show Frank three sample pages before anything goes live (GAMEPLAN.md:92 says he sees pictures first). Small.

### e. The English translation button

- **Verdict: NOT STARTED.** GAMEPLAN.md:87: "To do." On the home page, the Raphoe diocese page, the Annagry page and the text page, the word "translate" appears only in styling code. No code, branch or pull request (none of the 760 titles mention it) does this. The only "translate" in the code is the instruction to the AI: "Do NOT translate Irish/Gaeilge" (events_extractor.py:38).
- **Smallest safe way:** on a parish page whose newsletter is mostly Irish, add a link that opens Google's page-translation of that page in a new tab (`target="_blank"`), for example `https://translate.google.com/translate?sl=ga&tl=en&u=<text page address>`. The Irish stays untouched, nothing is stored, nothing is paid for. **I have not tested that link on our pages**, so test it first.
- **Not advised:** putting our own machine translation on the page, because a mistranslated Mass time next to the parish's own words is worse than none.
- **Decision for Frank:** how Irish is "mostly Irish" (Annagry's page mixes both). Needs the language check (medium) plus the link (small). Frank's yes first.

## 6. The full table

For verdicts: DONE / HALF DONE / SAID DONE, IS NOT / NOT STARTED / DROPPED / CANNOT TELL. "Seen" is what I saw on the live site or in GitHub on 23/12/2026.

| # | Asked | The idea | Verdict | Evidence (what I saw) | For the builder |
|---|---|---|---|---|---|
| 1 | 14/12/2026 | One check (right date, parish, real newsletter) before 20/12 14:00 | HALF DONE | Deploy-time check exists; the harvest-time part never merged; deadline passed | deploy-pages.yml:464,535 run scripts/publication_guard.py; no api/gate PR in 760; GAMEPLAN.md:55 |
| 2 | 14/12/2026 | Never replace a current newsletter with an older or undated one | SAID DONE, IS NOT | GAMEPLAN.md:50 "Folded into the one gate (`api/gate`). #746 is superseded." | #746 closed unmerged; harvester/current_guard.py absent; replay.py:2930-2938; partial: keep_this_week.py, bulletin_freshness.py:2209 |
| 3 | 14/12/2026 | Midweek late pickups off for good | DONE | GitHub API: late-pickup.yml state `disabled_manually`, updated 15/12/2026 | #744 merged; Sunday crons still in file but workflow disabled |
| 4 | 22/12/2026 | Late harvest Mon to Wed again, cut-off Wed 12 noon, "usually posts on..." on parish page | NOT STARTED | GAMEPLAN.md:90 "To do"; no noon rule; no such line on pages I opened | arrival_log.json has the days; harvest.yml:189,673 whole-day rule |
| 5 | 14/12/2026 | (Docs) late pickup runs Sunday evenings | SAID DONE, IS NOT | docs/RUN_NOW.md:72 "Late pickup runs on Sunday evening only (18:40 and 21:40 Dublin)"; workflow is disabled | RUN_NOW.md:20,72 out of date |
| 6 | 14/12/2026 | Hide the wrong Ossory files (Ballyhale, Thomastown, Mooncoin) | CANNOT TELL | #754 merged 15/12; /parishes/ossory/ballyhale.html loads with Christmas Masses; I did not open the PDF | settle by opening the three PDFs |
| 7 | 14/12/2026 | Fix the three Ossory recipes with proof packs | CANNOT TELL | #762 merged; GAMEPLAN.md:49 still says "Waiting for CI and Frank's merge" | notes out of date |
| 8 | 15/12/2026 | Why far fewer newsletters; fix those wrongly missing (Clones, Dalkey, Allihies, Ballinskelligs, Boyle) | CANNOT TELL | GAMEPLAN.md:57 "Fix run api/missing-fix-1215"; STATUS.md "not reviewed yet"; no matching PR found | check the 5 live parish pages |
| 9 | 15/12/2026 | Exact count of right newsletters, this week vs last | CANNOT TELL | GAMEPLAN.md:58 "Running: api/count-1213"; no result written down | find the api/count-1213 run |
| 10 | 15/12/2026 | More newsletters, fewer wrongly rejected; a "watcher" for parish page changes | HALF DONE | 2 recipes (#767) and 9 newsletters (#854) added; watcher not built | STATUS.md "Waiting" item 1 |
| 11 | 19/12/2026 | Get more bulletins more reliably; what mistakes the harvest makes | HALF DONE | GAMEPLAN.md:79-80 say "Not started" but #853/#854 did part; audit of drops is in STATUS.md/HANDOVER.md | notes out of date |
| 12 | 22/12/2026 | Wrong or empty papers taken down ("a stale one is a lot worse") | CANNOT TELL | #853 merged; on live Drumholm a 13/12 paper is kept off and the page says so; other named files not opened | parishes/read_by_a_person.json |
| 13 | 23/12/2026 | "Do your harvest now" | DONE | harvest.yml run 22/12/2026 16:45 UTC: success (GitHub API); #854 merged | |
| 14 | 23/12/2026 | Drumholm's permanent link used and shown | DONE | Live /parishes/raphoe/drumholm-parish.html: "No newsletter here this week... newest one we found was for 13/12/2026" | #857 |
| 15 | 21/12/2026 | Every parish page links to its own newsletter/website and says plainly when we have none | DONE | Same page; Raphoe diocese page lists "No newsletter online" with buttons | #856 |
| 16 | 15/12/2026 | Diocese page: this week's links on top, "No newsletter" below | DONE | /dioceses/raphoe/ headings: "This week's newsletters", "Newsletter on Facebook only", "No newsletter online", "Not posted yet this week" | #773 |
| 17 | 14/12/2026 | Keep Christmas Mass times until a newer newsletter has its own | HALF DONE | #743, #827 merged; #812 (held lines) open; GAMEPLAN.md:75 asks for a live check after 20/12; none recorded | HANDOVER.md "Next jobs" 2 |
| 18 | 19/12/2026 | Christmas Masses and confessions out before 20/12 | DONE | Live /christmas/: "869 parishes", all 26 dioceses listed | #826-#830 |
| 19 | 22/12/2026 | "Get Christmas nailed" | HALF DONE | Live and larger than claimed (869 vs 855); but GAMEPLAN.md:5 "lists are not complete"; 931 unverified (GAMEPLAN.md:12) | #850-#855 |
| 20 | 19/12/2026 | Plain notice that times are picked out by machine | DONE | On /events/, /events/raphoe/ and parish pages: "we do not catch everything yet" | #826 |
| 21 | 18/12/2026 | Read picture-only pages, add the missing lines | HALF DONE | 78 Masses and 41 confessions proposed (GAMEPLAN.md:68); not on the site | #812, #814, #818 open |
| 22 | 15/12/2026 | New Year and Epiphany Mass times page, live before 01/01/2027 | NOT STARTED | /new-year/, /epiphany/, /new-year-and-epiphany/ all 404 | GAMEPLAN.md:63 "build from 28/12"; reuse Christmas builder |
| 23 | 07/12/2026 | Church-year pages (St Brigid, Lent, Easter, graves, pilgrimages) | NOT STARTED | /lent/ 404 | GAMEPLAN "Church year pages"; due early February |
| 24 | 19/12/2026 | Highlight the source text in the bulletin | HALF DONE | GAMEPLAN.md:77 "parked", yet What's On "Source text" opens the parish page at the passage (`?find=...#pp-source-92`) | seen on events only |
| 25 | 07/12/2026 | Community events page for each diocese | DONE | /events/ and 25 diocese pages loaded 200 (26 dioceses listed) | quality: see 26, 27 |
| 26 | 19/12/2026 | What's On: missing events and repeat events | NOT STARTED | GAMEPLAN.md:81 "Not started. Report-only first."; 213 events, entries without names | events_extractor.py:26,162,40; enrich_site.py:4096 |
| 27 | 15/12/2026 | Events page good enough to offer local news | HALF DONE | GAMEPLAN.md:64 "Not ready"; 23% Mass lines; no weekly accuracy count found | |
| 28 | 19/12/2026 | Prove nothing missed: a ledger for every bulletin | NOT STARTED | GAMEPLAN.md:69 "Not built yet"; only counts (#793, #817) | scripts/listing_completeness.py |
| 29 | 22/12/2026 | Page text near 100%: typed text first, reader only for pictures | HALF DONE | GAMEPLAN.md:91 "To do"; HANDOVER.md next job 4 | ocr/text_extract.py:23-41 |
| 30 | 23/12/2026 | Capitals and other things that make text pages hard to read | NOT STARTED | Not in any note; 21 of 152 headings all capitals on Raphoe page | see 5d |
| 31 | 21/12/2026 | Button opening an English translation of Irish newsletters in a new tab | NOT STARTED | GAMEPLAN.md:87 "To do"; no button on any page | see 5e |
| 32 | 19/12/2026 | Website menus/clutter stay out of PDFs and OCR | NOT STARTED | GAMEPLAN.md:78 | |
| 33 | 07/10/2026 | OCR splits ordinary words | CANNOT TELL | backlog:297 "NOW · doing"; 0 of 5 examples found on 2 live pages | settle by a wider scan |
| 34 | 29/10/2026 | Scanned/picture newsletters read properly | HALF DONE | backlog:295 "todo · QUEUE"; 18/12 work was by hand | |
| 35 | 18/12/2026 | Filter What's On: Today / This weekend / Diocese | NOT STARTED | /events/ is only a list of dioceses | GAMEPLAN.md:37 |
| 36 | 18/12/2026 | Missing-newsletter page: last issue, parish link, "send us a link" | HALF DONE | Drumholm page has date and link; no send box | GAMEPLAN.md:33 |
| 37 | 18/12/2026 | "Check the source" and "Report a mistake" on each listing | HALF DONE | Source link yes; "mistake" appears 0 times on events, parish and text pages | GAMEPLAN.md:35 |
| 38 | 18/12/2026 | Past mistakes become tests; recovered/rejected/unresolved numbers | NOT STARTED | GAMEPLAN.md:19-27 "to review, not agreed" | needs report.json change |
| 39 | 15/12/2026 | Drive archive easy to browse (year, month, Irish dates) | NOT STARTED | GAMEPLAN.md:62 "To do"; flat per-parish folders, names 2026-12-20 | see 5a |
| 40 | 05/12/2026 | Archive links on diocese and parish pages | DONE | /dioceses/raphoe/ "Past weeks — the archive"; Annagry page links a Drive folder | enrich_site.py `add_archive_links` |
| 41 | 02/12/2026 | Weekly copy to Google Drive | DONE | archive-to-drive.yml runs 14/12, 15/12, 21/12, 22/12/2026 success | |
| 42 | 15/12/2026 | PDFs out of git | NOT STARTED | 1,024 PDFs, 1,384 MB in the repo; GAMEPLAN.md:61 "Planned" | |
| 43 | 14/12/2026 | Stats: subscribers, views, reader reports | HALF DONE | GAMEPLAN.md:51 says delivered; open rates and trends not collected; not seen by me | |
| 44 | 15/12/2026 | Count shares, sign-ups, PDF opens | CANNOT TELL | #752 closed without merge; GAMEPLAN.md:59 still says "in independent review" | find where the counts went |
| 45 | 15/12/2026 | How long email visitors stay | NOT STARTED | GAMEPLAN.md:60 | |
| 46 | 15/12/2026 | Reader form reworded and redesigned | HALF DONE | GAMEPLAN.md:56 "Draft on api/reader-form"; a form is on pages; wording not checked | |
| 47 | 22/12/2026 | Reader feedback follow-ups (five missing newsletters, a nudge on arrival, Blackpool's two dates) | NOT STARTED | GAMEPLAN.md:93 "To do" | |
| 48 | 15/12/2026 | Activate pending sign-ups; parish-only emails; weekly email restart | CANNOT TELL | Private sheet and script; GAMEPLAN.md:65,72 | Frank can confirm |
| 49 | 15/12/2026 | Better email sign-ups | DONE | /email/ loads (200) with a form; I did not submit it | #769, #770 |
| 50 | 15/12/2026 | Scan the site for rookie mistakes | HALF DONE | Branded 404 live; /christmas/ is 1,937,736 bytes | #768; GAMEPLAN.md:70 "Left: heavy diocese pages" |
| 51 | 16/12/2026 | Reader review, PDF navigation, wrong-parish checks | HALF DONE | #775 merged; live checks backlog:53-57 never ticked | |
| 52 | 11/12/2026 | Contacts directory and clean-up | HALF DONE | /directory/ live; GAMEPLAN.md:82 "Still to do: office numbers in the other dioceses" | #857 |
| 53 | 03/12/2026 | Parish uploader | CANNOT TELL | /upload/ is live ("Upload your newsletter"); whether it is switched on not seen | uploader/SETUP.md |
| 54 | 03/12/2026 | A page for each parish with no website | HALF DONE | One-page holding pages exist; the fuller page not seen | |
| 55 | 07/12/2026 | Outreach emails to parishes from 04/01/2027 | NOT STARTED | Future date; GAMEPLAN.md:84 "11/01 at the earliest" | |
| 56 | 07/12/2026 | Thank-you notice and QR code; ads | NOT STARTED | Marked "ideas, not started" | |
| 57 | 07/12/2026 | Embed widget offered to dioceses | HALF DONE | /embed-examples.html loads; no sign it was offered | |
| 58 | 22/12/2026 | Make the whole site beautiful, phone first | NOT STARTED | GAMEPLAN.md:92 "To do" | AGENTS.md Phase 6 |
| 59 | 19/12/2026 | Feature freeze until three clean Sundays | HALF DONE | Agreed; "clean Sunday" not yet defined (GAMEPLAN.md:83) | |
| 60 | 30/07/2026 | Remove the bulletin archive page and nav | NOT STARTED | Parked (AGENTS.md); /bulletins/index.html loads | harvester/site_builder.py falls back to it |
| 61 | 07/12/2026 | RSS feed for every diocese | DROPPED | GAMEPLAN.md "no: /feeds/ publishing switched off on purpose" | |
| 62 | n/a | (Site map page) feeds and calendars | SAID DONE, IS NOT | /sitemap.html links feeds/derry_diocese.xml and calendars/all.ics: both 404 | stale generated page |
| 63 | 15/09/2026 | Use Tesseract as the bulletin reader | DROPPED | Frank: "tesseract is a crap bulletin reader"; parked (backlog:335) | |
| 64 | 01/09/2026 | Phone PDF speed and download items | CANNOT TELL | backlog:341-361 all "Needs Frank's phone" | |
| 65 | 08/12/2026 | Midweek pickups only for the week just past | HALF DONE | Rule in code and docs (RUN_NOW.md:66), by whole day not noon | harvest.yml:189,673 |

*End of report.*
