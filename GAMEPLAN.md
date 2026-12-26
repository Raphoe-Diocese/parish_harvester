# Game plan

## Christmas and What's On release queue (18/12/2026)

The Christmas and weekly events lists are not complete. Keep the media drafts on hold. New work does not replace an unfinished row. Use [Review Findings](docs/REVIEW_FINDINGS.md) for individual evidence and keep the queue here.

| Order | Work | Status and finish line |
|---|---|---|
| 1 | Publish the next source-verified corrections | **Live and checked.** [PR #795](https://github.com/Raphoe-Diocese/parish_harvester/pull/795) · [Pages run 50294893814](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50294893814). Seven Christmas Masses: Seapatrick (three) and Clonduff (four). Two near-term events: Cliffoney Bingo, Sat 19 Dec 9pm, and Annaclone Bingo, Sun 20 Dec 3pm. Checked against [Seapatrick p.3](https://www.parishpress.ie/parishes/dromore/seapatrick.pdf#page=3), [Clonduff p.1](https://www.parishpress.ie/parishes/dromore/clonduff.pdf#page=1), [Ahamlish p.2](https://www.parishpress.ie/parishes/elphin/ahamlish.pdf#page=2), and [Dromore p.1](https://www.parishpress.ie/parishes/dromore/dromoreparish.pdf#page=1). The live reader, media draft and copied text match the originals and retain the correct sources. Do not guess the conflicting Cabra confession date. |
| 2 | Clear the other confirmed gaps | **Live:** [#796](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50321379758) restored nineteen Masses and the Dromore clinic; [#797](https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/50341666348) restored eighteen and lists the shared Enniscorthy timetable once. The latter was checked in reader, draft and copied text with both dated originals. **Staged, not live:** seven Dundrum Masses, Donore Avenue 8am Christmas Day, Dundrum’s two printed confession times, and Donore’s 21 December prayer service. Do not infer Donore’s bare ‘10.30’ or the prayer-service venue. These corrections do not clear media drafts. |
| 3 | Improve the checks that find missing items without an agent | **Partly done.** PR #793 is live and reports source coverage. Use [the spatial PDF trial](https://github.com/Raphoe-Diocese/parish_harvester/tree/codex/spatial-listing-evidence-trial) for a second extraction independent of the existing feed. Test bounding boxes and page rotation with [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/app1.html) and [Tesseract](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html); benchmark [Docling](https://github.com/docling-project/docling) on difficult columns before adding a dependency. Build a verified test set of native PDFs, scans, rotated pages, mixed columns, Irish text, shared bulletins and same-clock events. Measure misses, wrong rows and duplicates separately. |
| 4 | Prove release coverage across every diocese | **Open.** Start from the dated original bulletin inventory, even if an item is not already on a list. Match every eligible notice to reader, draft and copied output; then check every published row back to the exact parish, issue and original PDF passage, with its OCR citation where available. Record missing, unreadable and ambiguous sources separately. Latest run screened 407 parish sources and left 931 unverified. Of the 95 marked current but not text-screened, 17 were missing direct PDF map keys and 78 contained weak-text pages. Independent OCR recovered text on 107 of 115 such pages; this is triage, not verification. The latest 947 candidate differences are not confirmed mistakes. No release on a green build alone. |
| 5 | Verify the separate false-bulletin guard and identify real missed issues | **Open, separate from the media work.** [PR #794](https://github.com/Raphoe-Diocese/parish_harvester/pull/794) passed independent review; GitHub CI and release approval are separate. Compare old/new pickup against publisher-verified issues from the 91 leads, never count the entire lead list as confirmed misses. Keep late pickup off and do not run a production harvest without approval. |

Already live and checked: #791 restored 14 Dromore Masses; #792 restored 16 across Limerick, Tuam and Elphin and consolidated the Westport concert; #793 added the audit and fixed the Killimer event. Those batches do not close this queue.

## Suggestions from the other AI (pasted by Frank 18/12/2026, to review, not agreed or started)

Idea: make the next improvement a rehearsal the Harvester can run without an agent, not another batch of hand-entered corrections.

1. **Make past mistakes test cases.** Give the Harvester originals we already know the answers to: Tullamore's timetable hidden in a picture, Clonduff's sideways scan, Edenderry's logo beside a real bulletin, and Stamullen's conflicting dates. It must produce the right result from scratch. Every confirmed mistake leaves behind a test that would have caught it.
2. **Search flexibly, publish strictly.** If a regular parish is missing, try its known archive, previous filename patterns and shared parish sources before giving up. A changed file size or a date off by a day is a reason to look, not proof. For Sunday's run, show genuine issues recovered, wrong files rejected and publishers still unresolved as three numbers; one pickup total hides all three.
3. **Check the lists in both directions.** Start from the original bulletins to find what the lists missed, then check each listed item back to the exact source passage. #817 flags large pictures for review; the next step is a second reading of those pages that proposes missing entries without publishing guesses. Keep the public newsletter pages available, but don't clear the radio and newspaper copy while gaps are unresolved.

Suggested first step: a publish-nothing replay of last Sunday showing which known misses the current code recovers, which bad files it rejects and what it still gets wrong; better evidence before Sunday than another green test count.

Notes for review (Claude, 18/12): item 3's second reading is what the picture-only work did tonight (two readers, then sharp copies); item 1 fits the feature freeze (tests only); item 2's three-number split needs report.json changes and is a harvest-side change, so it needs Frank's yes.

## Website suggestions from the other AI (pasted by Frank 18/12/2026, to discuss, not agreed or started)

Idea: make Parish Press quicker to use on a phone and clearer about what it knows. Three changes, in this order:

1. **Give missing bulletins a useful next step.** On pages like [Kilmore & Killyleagh](https://www.parishpress.ie/parishes/down_and_connor/kilmoreandkillyleagh.html), say "We haven't collected this week's bulletin yet." Show the last verified issue with its date, the parish's own bulletin page, and "Send us a missing bulletin link" right there. Later, show "Usually posts on Saturday" only where the parish's publishing history backs it up.
2. **Put the bulletin before the extras.** Keep the photos, but make the issue date and Read bulletin easy to find without scrolling past a big banner. Load the diocesan combined PDF when someone opens it, not when they land on the page. Remove repeated explanatory text before removing any useful links.
3. **Make every listing easy to double-check.** Give Masses and events one clearly labelled "Check the source" link that lands on the exact highlighted text on the parish page, with the original PDF one tap away. Add "Report a mistake" beside it, with the listing already filled in. If the link only opens a Drive folder, label it "Bulletin archive", not "Source text".

Longer term: make [What's On](https://www.parishpress.ie/events/) filterable by Today, This weekend and Diocese, before adding more seasonal pages. Suggested next website change: the missing-bulletin page, so readers still get somewhere useful when the Harvester misses something.

Notes for discussion (Claude, 18/12): all three are website changes, so they wait for the feature freeze to end (three clean Sundays). Item 1 overlaps the "No newsletter this week" grouping already live on diocese pages (#773) and the reader-report form; item 3's per-listing source links already exist in the Christmas lists, so the new part is the exact highlight and the pre-filled report.

## Frank's requests: every one is tracked here until it is done (started 15/12/2026)

Overseer rule: when Frank asks for something, add a row the same day. A row leaves this table only when the referees in AGENTS.md have passed (say where the proof is) or Frank drops it. Ideas are never just "noted".

| Asked | Request | Status (16/12/2026) |
|---|---|---|
| 25/12 | The Sunday harvest finds by itself the newsletters that were put in by hand; one patient visit for slow websites; only the newsletter from a typed page | On branch `claude/teach-last-look`, not merged: undated pictures on newsletter pages, frames in frames, one wait of up to 4 minutes per visit, Kiltubrid and Lisdoonvarna cut from their long pages. Proved offline with last Sunday's files only. Not done: Mount Merrion (file called Missalette), Magheralin (refuses us, 401), typed newsletters on a page that nobody dates. Proof still to come: review, CI, the run of 27/12. |
| 16/12 | Implement reader review, parish PDF navigation and wrong-parish checks. Merge and deploy with Friday handover. | PR #775. Verification and remaining work in docs/WEBSITE_OCR_BACKLOG.md. |
| 14/12 | Keep published Christmas Mass times until a newer newsletter updates them | Partly done. #743 is live 15/12: Iskaheen from 06/12 and Ballyhale from 13/12 (live probe run 49583773913). Not done: 12 parishes' times are hidden on older-issue or failed rows, and an older checked entry beats a newer newsletter's times; fix both in the gate's Christmas step (STATUS item 2). The 13/12 times for 29 parishes are in review (`api/christmas-1312`). |
| 14/12 | Fix the Ballyhale, Thomastown and Mooncoin recipes before 20/12, with proof packs | PR #762: proof packs; Opus review, fix and re-review approve. Waiting for CI and Frank's merge, then single-parish test runs. |
| 14/12 | Guard: no job replaces a current newsletter with an older or undated file | Folded into the one gate (`api/gate`). #746 is superseded. |
| 14/12 | Stats: subscribers, site views, reader reports | Delivered 15/12 (aggregates only). Email open rates and daily trends are not collected. |
| 14/12 | Midweek late pickups off for good | Done: workflow switched off 15/12, #744 merged. Sunday-evening pickups stay off until one-diocese runs use the same checks as Sunday (Fable plan, 28/12). |
| 14/12 | Hide the wrong Ossory files (Ballyhale, Thomastown, Mooncoin) | Done, live 15/12: #754, deploy 49580825109, scoreboard 1537 to 1558 (Ossory this week 14 to 11, holding 26 to 29). |
| 14/12 | Forensic audit, slim-down plan, Fable second opinion | Done 15/12 (api/audit, api/slim, api/fable). Acting on Fable's two-week plan. |
| 14/12 | One gate (right date, right parish, real newsletter) before 20/12 14:00 | In review (api/gate). Deploy-side only for 20/12. |
| 15/12 | Reader form reworded and redesigned, plus a triage rule per report type | Draft on api/reader-form; Frank sees the wording before it goes live. |
| 15/12 | Why far fewer newsletters this week; fix the wrongly missing | Diagnosis done (api/missing-1213): 5 probable, 14 uncertain. Fix run api/missing-fix-1215. |
| 15/12 | Precise count of right, current newsletters this week vs last | Running: api/count-1213 (rules plus Haiku). |
| 15/12 | Count shares by type, sign-ups and PDF opens | PR #752 in independent review (api/review-752), then merge with scoreboard. |
| 15/12 | Email visitors: how long they stay | Not measured yet: GoatCounter gives time buckets for all visitors only. Needs the email visits tagged in the engagement events. |
| 15/12 | PDFs out of git: archive older ones, delete the rest | Planned: Release and Drive hold every PDF; the harvest must fetch last week's PDF from the Release first (the guards read it from git today); then stop committing PDFs; history clean-up after a full backup. |
| 15/12 | Drive archive easy to browse (not hundreds of files in one folder) | To do. Asked again 23/12: it is still "one big lump". Wanted: year, then month, about eight files a month for each parish (the PDF and the text of each week), and Irish dates in the names (20-12-2026, not 2026-12-20). |
| 15/12 | New Year and Epiphany Mass times page (next holy days after Christmas) | To do: same method as Christmas; build from 28/12, live before 01/01/2027. |
| 15/12 | Weekly events page good enough to offer local news | Not ready: 107 date mismatches found 15/12. Needs a weekly accuracy check under 2% for 2 to 3 weeks. Sending to outlets is Frank's call. |
| 15/12 | Activate the pending website sign-ups that look genuine | Frank chose one reminder (15/12). Built into Readers.gs (one only, 24 hours to 14 days); goes out within 15 minutes of Frank pasting the script. |
| 15/12 | Massively improve email sign-ups (industry standards) | Live 15/12: #769 and #770 (parish box "with Annagry first", gentle bar, typo check, check-your-inbox panel, form on /email/). The reminder and the parish-named confirm email start when Frank pastes the new Readers.gs. |
| 18/12 | Review the website improvements made 16 to 18/12 and say which useful ones are still missing | Asked 18/12 night; list pasted by Frank; answer given in chat 18/12, no build yet (feature freeze). |
| 18/12 | Read picture-only pages, compare with live Christmas pages, propose only missing lines | Done as a proposal 18/12: 78 Masses/services and 41 dated confessions found missing, read from sharp copies; waiting for Frank's yes or no. Doubts stay off the site. |
| 19/12 | Prove the negative as well: show every bulletin was checked line by line and that it holds no missed Masses, confessions, Christmas items or events | Asked 19/12 00:00. Partly there: scripts/listing_completeness.py screens text pages and flags picture pages (407 of 1,338 text-screened last run; 931 unverified). Needed: a per-bulletin ledger that says, for every page, text-checked, picture read by two readers, or unverified, with the reason. Never say 'nothing missed' for an unverified page. Not built yet. |
| 15/12 | Scan the website for rookie mistakes | Done, live 15/12: #768 (deploy 49645288962; two Opus reviews; scoreboard no drops; live 404 page, one h1, "and" names, no dead PDF buttons checked). Left: heavy diocese pages (load in parts), small tap targets and small print. |
| 15/12 | More newsletters, fewer wrongly rejected; a "watcher" that notices when a parish page changes | Frank said go ahead 15/12. Hunt: 2 new recipes merged (#767 Sruleen, Rathfarnham); 113 finds mostly already published or false; Merrion Road is the only text-only candidate. Watcher: build after 20/12, log-only 27/12. |
| 15/12 | Parish sign-ups get only their parish's newsletter, whenever available; Claude to paste the script | Done, live 15/12 22:49: #772 (reviewed twice); Readers.gs pasted, web app Version 8, setupReaders run, reminders sent 22:51. |
| 15/12 | Diocese page: this week's links at the top, "No newsletter this week" at the bottom; parish pages: links to other parishes | Done, live 15/12 22:49: #773 (Opus review and re-review; scoreboard identical; live-checked Raphoe). |
| 15/12 | Advice on diocese and parish page layout from a reader's view | Advice given 15/12; no changes until Frank discusses it. |
| 19/12 | Christmas Masses and confessions out before Sunday 20/12; lines stay until a newer bulletin has its own times for that day, with the source bulletin archived and linked | Done, live 19/12: #826 (reader notice), #827 (archive and keep rule), #828 (35 parishes, 189 Masses), #830 (6 more confession notices). Each reviewed by a separate reader; scoreboard no drops. After the 20/12 harvest: check live that the lines remain. |
| 19/12 | Plain notice that times are picked out automatically and readers must check the bulletin | Done, live 19/12 (#826). |
| 19/12 | Highlight the source text inside the archived bulletin | Nice to have; parked. |
| 19/12 | Website menus and clutter in HTML bulletins getting into the PDF and OCR | Not started. After Christmas and the freeze. |
| 19/12 | What mistakes the harvest makes and what checks and balances exist | Not started. First answer: the audit of what drops bulletins is in STATUS.md. |
| 19/12 | Get more bulletins, more reliably | Not started. Audit lists the biggest losses (our own filters). Needs Frank's yes per change. |
| 19/12 | What's On: missing events and repeat events | Being measured 23/12 (branch `api/events-check-2312`: 40 newsletters read in full against our list). Frank 23/12: events are not found, or only half of one is shown and nobody can tell what it is. |
| 19/12 | Contacts: look at the contacts pages | Partly done, live 23/12: #857. Schools, a hotel (Lordship) and a missionary order's offices (Sacred Heart, Cork) stood there as "Parish office". Out, and the office's own number and email are in for 234 parishes of Kildare & Leighlin, Killaloe, Galway, Clonfert, Elphin and Cork & Ross, read from the dioceses' own pages. Landlines in west Cork, Mayo, Tuam and Monaghan (five-digit numbers) were never listed; now they are. 705 of 1,271 cards promised "This week's newsletter" where there was none; now only those that have one. Seventy numbers that were somebody else's (MABS, a helpline, a private person) are out as well. Lordship, Broadford (Killaloe) and Ballycroy have no number now: a hotel's, a school's and the county council's stood there. Still to do: office numbers in the other dioceses, and a look at the whole page with Frank. |
| 19/12 | Feature freeze until three weeks of more or less bang-on bulletins | Agreed. Definition of a "clean Sunday" still to be written for Frank's approval. |
| 07/12 | Outreach emails to parishes from 04/01/2027 | Fable advises 11/01 at the earliest; "clean Sunday" to be defined (suspected wrong 5 or fewer, no open reader reports). |
| 07/12 | Church-year pages, community events page per diocese, ads (stats first) | In GAMEPLAN sections below. |
| 21/12 | Every parish page links to the parish's own newsletter or website; say plainly before anyone taps when we haven't got it ("wasting a reader's time") | Live 23/12: #856. All 546 pages with a newsletter of this week link to the parish's own copy. A page without one is now one plain page: it says so at the top with one button to where the parish itself puts its news (117 of them were an old newsletter or the text of a website's menu, under three warnings). The diocese lists have that button beside each name, and the search box finds every parish by its own name (73 were "not found"). 20 more parishes lead to a neighbour's newsletter that is theirs too (Leixlip, Coleraine, Saval, Durrow, Finglas and others; `parishes/neighbour_newsletters.json`), found by reading every newsletter of 20/12. 46 websites that were not the parish's (schools, payment pages, a hotel, another parish of the same name) taken out. Each parish's Christmas Masses are on its own page too. |
| 21/12 | A button on Irish-language newsletters that opens an English translation in a new tab; the Irish itself stays untouched | To do. Frank 23/12: it has to be a good translation, from Donegal Irish (Gortahork first). |
| 22/12 | Christmas Masses: "get that nailed"; put website fixes live when they pass every check, then tell Frank | Live 22/12: #850 and #851. All 507 current newsletters read in full, single readings read a second time, every picture inside a newsletter read, differences settled on the paper itself. 608 parishes with times (338 before). |
| 23/12 | "Check all the diocese websites while you are at it" | Live 23/12: #852. All 26 checked: four publish their own list (Derry, Limerick, Kerry, Waterford & Lismore); Achonry, Ossory and Tuam's parish pages refuse our computers. Also read: 80 parishes from parish websites, 45 from church webcam timetables, 10 earlier December newsletters lost to a late or wrong file. 816 parishes with times (608 before). Our times checked against 112 parish websites that print theirs: one was wrong (Saul and Ballee; the newsletter's own table is wrong). |
| 22/12 | Late harvest Monday to Wednesday afternoon again, and "usually posts on a Monday/Tuesday" on the parish page | To do. The days are in `arrival_log.json`. Frank 23/12: cut-off Wednesday 12 noon; find out first why it was stopped (things overwritten, or old newsletters brought in) and what stops that now. Switching the harvest on needs Frank's yes. |
| 22/12 | Page text as near 100% as can be: take typed text from the PDF, use a paid or free reader only for the pictures | To do. Typed PDFs often carry their timetable as a picture (Beaumont, Navan, Swords, Tullamore and others). |
| 22/12 | Make the whole site beautiful, phone first | To do: Frank sees pictures before anything changes. |
| 22/12 | Reader feedback: what came in, and who sees it | Answered 22/12. Seven real reports since 14/12, none about the site itself. To do: (1) find the newsletters readers say exist: Urlingford, Hacketstown, Ardrahan, Blackpool/The Glen/Ballyvolane, and Cross (Kilballyowen); (2) a nudge when a report arrives, because nobody is told now; (3) Blackpool's page gives two different dates for its latest newsletter. |
| 22/12 | Wrong or empty papers found while reading them all ("getting a stale one is a lot worse") | Live 23/12: #853. 49 parishes' own newsletters of 20/12 fetched by hand from their websites, each read in full before it went in (`parishes/read_by_a_person.json` keeps which and why). Wrong papers taken down by exact file: Dromore (June poster), Greystones and Kilquade (blurred picture), Fairview (13 to 19 December), Moville (the parish put last week's paper up again under this week's name), St Gerard's (Mass leaflet) and Killina (a picture of a candle); the last two have their real newsletter now. Three pages of scanner rubbish read by eye: Clonduff, Ardagh-Carrickerry, Castlepollard. A second harvest can no longer bring a wrong paper back or drop one a person read. New checks in every harvest: the very file of an earlier week is never this week's under a new name, and a picture with hardly a word on it is no newsletter. |
| 23/12 | More Christmas times ("get that nailed") | Live 23/12: #853. 855 parishes with Mass times (814 before). 472 parish websites asked again, 51 newsletters read in full, two independent readers checked 72 parishes and found no wrong time, day or church for 24 or 25 December. |
| 23/12 | More Christmas times, from local papers and village websites | Live 23/12: #855 (846 Christmas cards). Two helpers searched local papers, radio notices, village websites and family-of-parishes pages for the parishes still without times. Added: Clonakilty, Barryroe, Ardfield & Rathbarry, Kilmeen & Castleventry, Rosscarbery and Timoleague (a card each now, with 26 and 27 December too), Kilcullen, Roundwood and Glendalough, Lanesboro, Kilgefin, St Joseph's Mayfield; Armagh city now has all four churches. |
| 23/12 | "You can do your harvest now. It's pointless waiting" | Live 23/12: #854. Only the 384 parishes with no newsletter were asked again, so nothing good could be disturbed. The parishes' own recipes found 2 new ones and turned away 52 old ones; a plain look at each parish's website found 7 more. Nine newsletters of this week added, each read in full before it went in: Ferbane, Grange Park, Kimmage Manor, Bohernabreena, Malahide, Clontarf St Anthony's, Ratoath, Moycarkey, Sacred Heart Galway; Mourne Road's Christmas newsletter was turned away by the referee (it came out for the weekend of 13/12); only its Christmas times are kept, under that date. Christmas times for Lavey (Kilmore) and Kinsealy. Next: teach the Sunday harvest the same plain look. |
| 23/12 | Drumholm's permanent link is https://www.parishpress.net/bulletin/raphoe/drumholm-parish ("is permanent page but not this weeks") | Live 23/12: #857. The harvest reads that link now, and the parish's page leads there. The paper there on 23/12 was the one for 13/12/2026, so it stays off and the page says so before anybody taps. The same sentence is on 30 other pages where the harvest found an older paper. |
| 22/12 | As many current newsletters as possible, never a stale one: the Sundays of the Christmas break | Done, live 23/12: #858 (deploy 51447234294, tests 51444273520, two reviewers in four rounds; live site before and after: 543 newsletters, 846 Christmas cards, no difference). Whether it works shows on Sunday 27/12. In a trial on 23/12 the harvest, asked for 27/12, brought home a 2021 newsletter for Newry, one of September for Mountrath and an order form for Longford: such papers are now turned away. Many parishes brought out one newsletter for 20 and 27 December; the harvest of 27/12 would have dropped every one of them as last week's. 427 papers of 20/12 that cover 27/12 too are listed by exact file with the words that prove it (`parishes/also_for_later_sundays.json`). 46 of them say themselves that no other comes out ("no newsletter until 10th January"). 21 papers announce a new one for 27/12 ("notices for next weekend's newsletter by Tuesday") and are never kept: the first list of 432 had them in. Finding nothing is no proof either: on 20/12 the harvest came back empty from 113 parishes that had a paper the week before, and 72 of them had a new one. So a paper stays only when it says itself that no other comes out, when the parish still has that very paper up as its newest, or when its page has none for this Sunday and still hands over that very paper. The page says "The bulletin of 20/12/2026 ... We found no newer one, and it covers this Sunday too, 27/12/2026", and the diocese list says so beside the name. After Sunday 27/12 the same list is needed for 03/01/2027: start with `python -m scripts.also_for_later_sundays 2027-01-03 --next`. |
| 23/12 | "Remember where each bulletin was found", "prove it", "as many as possible", "it's embarrassing to have old bulletins or something just grabbed from the website" (Frank, 17:36 to 17:56) | Live 23/12: #859 (tests 51463926112, two reviewers in eight rounds, a trial on the real websites of Raphoe, Clogher and Killala: 38 newsletters for 27/12, every one the right parish's, run 51461172124). Whether it works shows on Sunday 27/12. A second way in for every parish that comes back empty (`harvester/last_look.py`). It remembers the addresses of the last ten Sundays (`parishes/where_found.json`, 821 parishes), asks for this Sunday's own address, then goes through the parish's own pages and its WordPress list. Nobody pointed us to such a paper, so it has to prove itself: this Sunday's date or this week's Masses printed on it, a newsletter's words, and whose it is. For that every parish's newsletter now has its marks (`harvester/paper_marks.py`): the office's phone and e-mail, the priests, the churches that hardly any other newsletter has; learnt again after every harvest, 541 parishes from the newsletters of 20/12 and 494 more by their office's own number. The Sunday harvest uses them too. On 87 papers that parish websites gave for 27/12 they knew all 74 real ones but Downpatrick's (it has its name at the head) and none of the junk: a factsheet on Daniel O'Connell, a prayer, an order form, an appeal for donations. Practised on the Sunday we know (20/12, runs 51417124668, 51426520105, 51434198493, 51436614430, 51438933742, 51441004640): asked for 504 parishes whose paper we had, without being told which one was right, it brought back the same or a newer one for all but about 20, and every wrong paper that it met (23 known ones) is turned away. The harvest says who it is everywhere: until now it called itself Chrome. Of 550 parish websites 503 open for our own name, 457 for "Chrome" (run 51420368399). A website that asks for proof of a human is asked once and left alone; the harvest used to ask up to sixty times. Still not found, and why: Clonskeagh (no date on it), City Quay (only a picture), Clontarf St Anthony's (website broken), Lucan and Dalkey (they refuse us), Terryglass (website error). |
| 23/12 | New Year and Epiphany Masses (the handover's job 2) | Live 25/12: #860 (deploy 51773724534, tests 51773724541, one reviewer in four rounds; live site before and after: 543 newsletters, 844 Christmas cards, the same but for what is over or was wrong; the live pages are letter for letter the copy that was looked at with the clock at 26/12). From St Stephen's Day the Christmas banner, the menu entry and the box on each parish's page turn into New Year and Epiphany by the reader's own calendar, with no rebuild (`docs/assets/season.js`, `data-from` and `data-until`). `/new-year/` and a page for each diocese: 216 parishes with a Mass for New Year or the Epiphany from the newsletters of 20/12, and St Stephen's Day and Holy Family Sunday until they are over. Every newsletter of 20/12 was gone through for the four days: the Masses of Ballymena, Dunsford and Ardglass, and Limavady were missing and are in now. Left: read the newsletters of 27/12 for more, by 28/12. |
| 25/12 | Sunday's harvest practised on all parish websites, and what it lost for no good reason | Branch `claude/sunday-ready`. Three complete practices (24/12 01:00, 25/12 12:00 and 13:15: all 26 dioceses, read only, for 27/12) and four small ones. This week's newsletters found: 124, 173, 171; 184 in one of the three. What the last one missed was shut out at the door (11) or down (Ballinamore: its month's traffic was used up). (1) We ask less and more precisely, so that fewer doors shut: no names of other websites, WordPress's lists only from WordPress, a missing file once (`harvester/not_there.py`), a website that does not answer rests three minutes. (2) Last Sunday's paper once more is not taken for the newest without a look (Fossa, Castleblayney, Rathdowney). (3) A file called after the parish next door is refused (St Peter's Lurgan had St Paul's; in ten weeks 14 such, ten of them Ardfert's in Kerry on 01/11). (4) The words of unwanted files in thirty instructions were never read by the most common way in: a policy on social media and a Lenten programme had been published three times each. (5) Up to 16 pages, and small files, when the paper has the parish's own marks, a Mass and this week's days. (6) A feast at the head of a newsletter ("The Nativity of the Lord") no longer makes it another parish's. (7) One diocese that hangs no longer holds up the country (`harvest.yml`: a limit for each step, the first one tried twice; GitHub's own first step hung twice that day, Killala's for 46 minutes). (8) Eight of the nine parishes held since 13/12 are asked again (Curry has no newsletter online); none brought a wrong paper. The doors depend on the machine that GitHub gives us: Dublin met 2 at noon and 39 at one o'clock, Armagh 9 and none. Next: a second harvest on Sunday evening and up to Wednesday noon (needs Frank's yes), and an address of our own that does not change. |
| 23/12 | The text pages: gold standard, easy to read (no stretches of capitals) | To do. Measured first, in the check of every request below. |
| 23/12 | Every idea ever asked for, checked against the live site: done, half done, said done but is not | Running 23/12 on the API credit (branch `api/requests-audit-2312`). |
| 25/12/2026 | Two harvest runs every Sunday: 13:00 all parishes, 16:00 only those still missing; emails 18:00. 'Not in yet' until six, then 'we couldn't find it'; no sign-up box for parishes we never had | Live 25/12 (#862, #863; live site checked, nothing lost). First real proof: Sunday 27/12/2026. |
| 25/12/2026 | The old search job (batch scanner) asks parish websites once a week, Sunday 10:15, not 33 times a week | Branch `claude/search-once`. Its two schedules are now one, and finding new websites no longer starts it. Nothing else changed. |
| 26/12/2026 | (Found while testing) The website search saved five camera companies' front pages as parish websites | Branch `claude/camera-sites`: the five wrong rows are removed and a camera page is now recorded whole. The harvest still does not ask camera pages found this way, as before; to be tried in the practice websites. |
| 26/12/2026 | Practice parish websites: fake sites for every way we have seen (and can imagine) a newsletter published, to test the harvest without visiting anybody | Not started; next after the text version. Each scenario has a known right answer. |

## Handover 07/12/2026 — a colleague runs this from today

**Current state, rules, daily tools and what's in flight: HANDOVER.md section 0.** Order of work there:
(1) false "missing" bulletins (agent started 07/12), (2) auto-convert old Word .doc uploads/emails,
(3) Ardboe picker, (4) six unclear stale parishes, (5) add Aclare + Kentstown. Outreach waits for January.

## Refreshed 06/12/2026 (Claude, after the Sunday harvest — Frank: "re-run the game plan")

**Where we are:** 456 parishes published this week (Sunday run 454 vs ≈382 last Sunday; Clonfert 14/24 after the
evening re-run). 1,276 parishes on the list; 801 not found this week. Email-in works end to end (test saved
06/12 01:32). Mailing list built privately: 344 of the 801 missing parishes have a checked address. **Nothing has
been sent to any parish.** Frank's rule stands: nothing goes out without his say-so.

### 1. Frank decides (nothing moves on these until he does)

**Decided 06/12/2026 19:40 (Frank):**
- D1 → **bulletins@parishpress.ie**, in its own Parish Press account. Frank: create a free Gmail for Parish Press
  and say who the parishpress.ie registrar is; Claude then moves the email-in and outreach scripts there and sets
  up forwarding + the sending record (SPF). EMAIL_ADDRESS in EmailIn.gs is the one-line switch.
- **No emails to parishes before Monday 04/01/2027** (Frank 07/12/2026, brought forward from 11/01). Trial first:
  Raphoe, Derry, Down & Connor — parishes missing, 3+ weeks stale, or spotty (list: parishes/outreach_trial_2027.json). Put on the January list below. The mailing list stays private and unsent.
- Sample parish pages: not answered → built with plain photo placeholders and **no priests' names** until
  Frank says otherwise.

### Parishes found on MCN but not on our list (06/12/2026)
- Aclare (The Church of the Most Holy Rosary, MCN 607) and Kentstown (Church of the Assumption, MCN 628) upload
  weekly newsletters (06/12 current). Add each to its diocese list + an MCN recipe (`mcn_live_parish_page`).
- MCN church 503 has a current newsletter but no name in its profile — identify.

### Weekly reader email — restart, Raphoe first (Frank 07/12/2026)

Old MailerLite list (Raphoe readers, stopped 28/06/2026): 332 active; cleaned 07/12 to **326** (removed 6: 3 with 0 opens
from 10+ emails, 2 with ≤2 opens from 14 and no clicks, 1 misspelt duplicate). Healthy list: 267 open half or more.
**The list itself is private — never commit addresses to this public repo.** It goes into a private Google Sheet.

Plan (all free, inside the raphoepastoral.ie Workspace, sent as Parish Press <bulletins@parishpress.ie>):
1. **One list per diocese** — private sheet "Parish Press readers (private)": email, diocese, token, status
   (active / unsubscribed / bounced), dates. A sign-up box on each diocese page (Raphoe first), double opt-in
   (confirm link) so nobody is signed up by someone else.
2. **Easy way out, no blocking**: every email has (a) a one-click *Unsubscribe* link at the top and bottom → Apps Script
   web app marks the row unsubscribed at once, no login; (b) a `List-Unsubscribe` mailto header
   (bulletins+unsubscribe@parishpress.ie) so Gmail/Outlook show their own Unsubscribe button — the script processes those
   too. Honour within minutes (Google asks 2 days). Bounces mark the row bounced and stop.
3. **Re-introduction email first** to the 326: short, says the weekly email is back, from a new address, one tap to
   stop. Anyone who unsubscribes or bounces drops out before week 1.
4. **Clicks**: every link carries `?utm_source=email&utm_campaign=<diocese>-<date>`; GoatCounter (already on
   parishpress.ie) counts them per diocese and week. No per-person tracking, no open pixels.
5. **Limits**: Apps Script sends to 1,500 recipients/day, Workspace 2,000/day; sends from an alias count against the
   same limit. Raphoe (326) is fine weekly. Rolling out to all dioceses: stagger by day, or move to a free newsletter
   service if the total passes ~1,500 (check free tiers then). Stay under 5,000/day to Gmail (bulk-sender rules).
6. Then roll out diocese by diocese.

### January 2027 (first send Monday 04/01) — outreach decisions
- Pilot or full send (344 addresses found 06/12; refresh the list first — run findParishEmails again).
- Follow-up interval (14 or 21 days) and "remind me" Friday reminders.
- Website safety note (D4) — separate week from the request.
- Charleville recipe → /newsletters-2027/.
- **Email these parishes for their bulletin** (Frank 07/12 — websites broken, blocked or a mess; taken off the
  Problems tab): Ederney (culmaine.co.uk — "all over the shop"), St Mary's Belfast (bad certificate), Three Patrons
  and Iskaheen (block GitHub), Lucan South (blocks GitHub), Bandon (bulletin page empty), Kiltulla and
  Fohenagh & Killure (no website found). Frank updated the rest himself (Portglenone). Ardboe = Claude's picker job.

| # | Decision | Recommendation |
|---|---|---|
| D1 | Which address parishes add | **Decided 07/12/2026 (Frank): bulletins@parishpress.ie, attached to the existing raphoepastoral.ie Google Workspace (nonprofit) — mail arrives in the bulletins@raphoepastoral.ie inbox but every email goes OUT as bulletins@parishpress.ie.** Replaces the 06/12 separate-account plan. Frank's steps (Admin console + DNS, no cost): add parishpress.ie as a secondary domain (or alias domain) and verify it; add Google MX records for parishpress.ie (keep the GitHub Pages A/CNAME records); add bulletins@parishpress.ie as an alias of the bulletins mailbox; turn on DKIM for parishpress.ie; SPF `v=spf1 include:_spf.google.com ~all`; DMARC `p=none` to start. Then Claude changes `EMAIL_ADDRESS` in EmailIn.gs (scripts already send with `from: EMAIL_ADDRESS`). Alias sends share the same daily limit (Workspace 2,000/day; Apps Script 1,500 recipients/day). Do before any outreach. |
| D2 | First send | **Monday 04/01/2027 (Frank 07/12/2026). Rolling trial: Raphoe, Derry, Down & Connor only — missing (incl. Facebook-only Gweedore, Mevagh), 3+ weeks stale, or spotty. Ask: add bulletins@parishpress.ie to their weekly newsletter list. One-line P.S. offering a simple website ("reply to this email"), no prices, only to parishes with no / Facebook-only / broken site. Tell Derry and Down & Connor diocesan offices first (D5), or keep the P.S. to Raphoe.** |
| D3 | Follow-up | **Decide after the 04/01/2027 trial.** |
| D4 | Website safety note | 27 missing parishes (59 overall) show real risk signs. Separate email, different week (uploader/SECURITY_ADVICE_DRAFT.md). |
| D5 | Paid parish-website service | Tell the diocese before launch; run it under its own name; parish owns its .ie. Pricing never in the first email. |

### 2. Claude does now (no approval needed — find first)
1. **Recipes still failing this week:** Clonfert's last 10 (Kiltulla, Fohenagh & Killure, the stale cards),
   Melmount (17 pages — supplement?), Monasterboice (yearless slug), Dungannon, Cong-Cross-the-Neale,
   Killorglin, Derriaghy, Magherafelt (crash). Prove each on GitHub before calling it done.
2. **The hard core:** the ~370 missing parishes with no website (180) or no findable address (193) —
   diocesan directory pages for addresses and newsletter links; Facebook-only parishes stay parked.
3. **Generated parish pages (F) — prototype.** Frank's parishpress.net pages (Kilmacrenan, Pobal Chríost Rí,
   Iniskeel) are the model: welcome, newsletter, Mass times per church, gallery, sacraments, information,
   contact/map. Weekly parts come from the newsletter; fixed parts from the diocese directory. Build three for
   parishes with no website, shown to Frank only. Needs from Frank: photos, and whether to show priests' names.
4. **Repo size (C1–C3)** — was due "after 06/12 is proved": parish PDFs to the Release, stop committing PDFs.
5. **Mega PDF split** into ≤ 20 MB parts so Dublin moves to Cloudflare too.
6. Small dated jobs: Charleville recipe → /newsletters-2027/ in January; weekly stats meaningful from 14/12;
   Search Console still needs the service account added as a user (Frank, 2 minutes).

### Getting the word out (Frank 07/12/2026 — ideas, not started)
- **Thank-you email with a newsletter notice** (later, not in the first email): when a parish says yes or its newsletter
  starts arriving, a thank-you asks them to print a short notice ("Find this newsletter online at www.parishpress.ie …")
  plus a QR code to their own page. trackOutreach_ already sees replies/newsletters, so it can go automatically.
- Christmas Mass times are the big search of the year: Google "Event" data on the Christmas pages, and offer the
  Christmas tables to local radio / papers (Highland Radio, Donegal News) early in the week before Christmas.
- Embed widget offered to diocese sites. (RSS for every diocese: no — /feeds/ publishing was switched off on purpose, S3.)
- Share button: blue with the share arrow (done 07/12/2026); WhatsApp is how parish news spreads.

### Church year pages (Frank 07/12/2026 — build after Christmas, ready early February)
Turn the Christmas engine (scripts/enrich_site.py build_christmas + banner) into a general "season" engine: one line
on the home page and each diocese page in season, linking to /<season>/ and /<season>/<diocese>/ with times and notices
taken from this week's newsletters. Helper builds, Claude reviews. Seasons in order:
St Brigid's Day (1 Feb) · Ash Wednesday (10/02/2027) & Lent (Stations, penitential services) · St Patrick's Day ·
Holy Week & Easter (28/03/2027) · First Communions & Confirmations (May–June) · Cemetery Sundays / blessing of graves
(summer — likely the biggest draw after Christmas) · Pilgrimages incl. buses (Knock Novena 14–22 Aug, Reek Sunday,
Lough Derg) · Assumption, All Saints, Immaculate Conception (check the Irish bishops' list of holy days first) ·
November Holy Souls · Advent & Christmas again.

### Community events page (Frank 07/12/2026)
One page per diocese (and all Ireland) of upcoming events from the newsletters: bingo, dances, courses, coffee mornings,
fundraisers, clubs. Same engine as the seasons: dated items only, future dates only, each linked to its parish page
as the source; keep the newsletter's own wording short; no personal phone numbers pulled out on their own.

### 3. Parked
Media, diaspora, QR posters, podcast — until the pilot shows what parishes say.

---

## Next work — written 01/12/2026 (Claude, agreed with Frank)

Do these in order. Each item says how to prove it worked. Do not tick an item
until the proof is on the live site or in an `ops-reports` run report.

### Priority — find first, ask later (Frank, 03/12/2026)

**Exhaust every way of finding parish newsletters ourselves before any
emailing of parishes.** A lot of parishes can't be found yet, and that
avenue has to be worked to the end first: diocese directory pages, parish
websites, WordPress media, PDF hosts, webcam/churchservices pages, Google
Drive and Dropbox links, diocese-wide bulletins (GAMEPLAN E, discovery
tools, the 03/12 survey's placeholder dioceses: Cashel, Ferns, Elphin,
Killala, Armagh, Dromore). Only after that:

1. the parish upload option (Frank's uploader, ported to this site — the
   secretary clicks a link, presses a button, the newsletter is on
   parishpress.ie that week; **built 03/12, item G**, switched off until
   Frank does `uploader/SETUP.md`), then
2. outreach to parishes asking them to use it, and generated pages for the
   parishes that have no website (item F).

Outreach stays parked (B) until Frank says so; this order holds when it
starts.

### H. Clonfert — added 05/12/2026 (Frank's yes); 05/12 card buttons wired: ~17 of 24 current
- 05/12/2026: every clonfertgalway.ie parish card has a 'Download Newsletter' PDF (old 2021/01 folder reused; the file name carries the date). 18 recipes scrape the card. Still to do: Kiltulla and Fohenagh & Killure (card has no PDF / card address unknown), Hero slide live 05/12. Old on card: Lawrencetown (May), Lusmagh (July), Mullagh (July), Killimor (Dec 2025), Fahy (3 Nov).
- 25 of Ireland's 26 dioceses have a parish list. **Clonfert has none** (Ballinasloe, Loughrea, Portumna, Eyrecourt, Kilconnell, Caltra, Woodford …). It shares a bishop and website (clonfertgalway.ie) with Galway, which is probably why it was missed.
- Head start: churchtv.ie already hosts weekly PDFs for Aughrim-Kilconnell and Caltra (found with fetch-check `mode: wp-media`).
- Work: parish list from clonfertgalway.ie → `parishes/clonfert_diocese_bulletin_urls.txt` + recipes → diocese page on the site.

### I. Webcam / aggregator hosts (04/12/2026)
- MCN.live: `scripts/mcn_sweep.py` (all church ids). churchtv.ie: WordPress media library lists every hosted parish newsletter (`mode: wp-media`). Mayo County Council (mayo.ie) hosts 26 parishes. ChurchMedia.tv swept 04/12 (`scripts/churchmedia_sweep.py`, 25 newsletters); churchservices.tv has no weekly newsletters. Re-run MCN and ChurchMedia sweeps monthly.

### A. Visitor stats (do first, not on 30/11 — Frank's instruction)

Today the site has **no analytics at all**, so the number of real visitors is
unknown. GitHub Pages gives no visitor figures; the repo's Insights → Traffic
page counts visits to the *repository*, not to parishpress.ie.

1. Add a cookie-free, consent-banner-free counter to every generated page
   (one `<script>` in the shared page chrome: `harvester/site_chrome.py` and
   the OCR viewer shell). Candidates: GoatCounter (free for non-commercial)
   or Cloudflare Web Analytics (free). Pick one; no Google Analytics (cookies
   → consent banner, GDPR work). Proof: today's visit shows in the dashboard.
   **Built 01/12 — GoatCounter**: `scripts/inject_site_stats.py` adds it to
   every page of `_site` at deploy (`deploy-pages.yml`), plus
   `docs/assets/site-stats.js` events: `pdf/…` opens, `out/<host>` links,
   `search/…` and `filter/…` terms. **Live and proved 01/12/2026 16:00**:
   repo variable `GOATCOUNTER_CODE=parishpress`, deploy 46685181200 added it
   to 1,597 pages, Frank's first visits (Armagh, home, Ballybay) show at
   parishpress.goatcounter.com. Next: items 3–4 (Search Console, weekly line).
2. Count the things that matter, not just page views: diocese page views,
   parish page views, PDF opens, OCR text searches, "Download PDF" clicks,
   referrers (Google, Facebook, email, direct), and county/country.
3. Add Google Search Console + Bing Webmaster Tools for parishpress.ie
   (DNS TXT record). Proof: the first search-query report.
   **Google done 01/12/2026**: URL-prefix property `https://www.parishpress.ie/`
   verified by file `docs/googlec15831f07604e4bd.html` (**never delete it**),
   sitemap.xml submitted — read OK, 1,595 pages. Deploy now writes
   `sitemap.xml` + `robots.txt` (`scripts/build_search_files.py`). Search
   data appears after a few days. **Bing done 01/12/2026**: added manually
   (Bing account digitaladmin@, signed in with Google), verified by meta tag
   `msvalidate.01` on the home page (`BING_SITE_VERIFICATION` in
   `scripts/build_search_files.py` — never remove), sitemap submitted.
4. Weekly stats line in the Sunday email digest and on `ops-reports`
   (visitors this week vs last week, top 10 parishes, top search terms).
   **Built 02/12** (`scripts/weekly_stats.py`, `weekly-stats.yml`, Monday
   08:15 Dublin → `ops-reports` `weekly-stats/`). Needs secret
   `GOATCOUNTER_API_TOKEN`; Google numbers need the Drive service account
   added as a user in Search Console.
   **03/12**: Frank added a GoatCounter token secret, but a test run
   (47105638627) still got no `GOATCOUNTER_API_TOKEN`, so it was saved under
   another name. The workflow now also accepts `GOATCOUNTER_TOKEN`,
   `GOATCOUNTER_API_KEY`, `GOATCOUNTER_KEY`, `GOATCOUNTER_API`, `GOATCOUNTER`,
   `GOAT_COUNTER_TOKEN`, `GOAT_COUNTER_API_TOKEN`, `GOATCOUNTER_SECRET`.
   Search Console now answers (service account is set) but refuses: the
   service account's email must be added as a user of the property.
   **GoatCounter proved 03/12/2026 13:10** (run 47112424042): the token was
   missing, Frank added `GOATCOUNTER_API_TOKEN`; API start/end now full
   date-times. Week 26/11–02/12: 287 visitors, 3 PDF opens, top parish
   pages listed. Search Console still 403. Meaningful from 14/12 (two weeks of
   figures). Email digest line still to do (digest SMTP secrets unset).

### B. Grow the audience organically

1. **Be findable for "<parish> newsletter".** Each parish page gets a real
   `<title>` ("Ardara Parish Newsletter — 29 November 2026 | Parish Press"),
   a meta description, canonical URL, and schema.org `Organization` +
   `Event` markup for notices/Masses with dates. One `sitemap.xml` (all
   diocese + parish pages, `lastmod` = harvest date) and `robots.txt`
   pointing to it. Submit the sitemap in Search Console.
2. **Weekly freshness signal.** Search engines reward pages that change
   every week — ours do; make sure `lastmod` and the visible date say so.
3. **Tell the parishes.** Email each parish office (contacts are in
   `parishes/*_contacts.json`): "your newsletter is searchable here" + a
   link they can add to their website/Facebook. Ask diocesan
   communications officers to link the diocese page. Parish links are the
   strongest free backlinks we can get.
4. **Share where parishioners already are**: a short weekly post per
   diocese for parish Facebook groups and WhatsApp ("This week across Raphoe
   …" with the link), and the email digest with a subscribe form.
5. **Community events page** (backlog item 7): events extracted from
   bulletins, by county and date — the most shareable page we can make.
6. **Podcast** (backlog item 8) later, once stats show which dioceses read.
7. Measure each step with A (referrers + Search Console), keep what moves
   the numbers.

**Outreach is PARKED (Frank, 01/12/2026: "not ready for primetime").** No
emails to parishes, dioceses, media or groups until Frank says so. Items
3–4 above wait too. On-site growth only for now:

8. **Christmas pages — built 01/12** (`scripts/enrich_site.py`, at deploy):
   `/christmas/` + `/christmas/<diocese>/`, Christmas Masses, carol and
   penitential services and parish events from this week's newsletter text,
   current parishes only, linked to each newsletter; home banner 22/11–07/01.
   First run: 178 parishes, 25 dioceses. Most parishes print Christmas
   timetables mid-December, so it fills up weekly.
   **Mass times table — built 02/12**: each diocese's Christmas page opens
   with a Parish | Christmas Eve | Christmas Day table of the times as
   printed (churches kept), from text right after a Christmas Eve / Day /
   24th / 25th December heading. Choir practice, dinners, collections,
   confession hours, reader rotas and OCR-garbled times are left out. On
   29/11 newsletters: 31 parishes. Phones show one card per parish.
9. **Titles, descriptions, share previews — built 01/12**: parish pages
   "X Parish Newsletter – DD/MM/YYYY | Diocese | Parish Press", meta
   description + og: tags (nice WhatsApp/Facebook previews); diocese pages
   "X parish newsletters – date | Mass times & notices". Watch Search
   Console for which wording gets clicks.
10. **Share button — built 01/12** (`docs/assets/share.js`): phone share
    sheet / WhatsApp, Facebook, email, copy link; GoatCounter `share/<how>`.
11. QR-code A4 poster per parish (script, ~1,300 PDFs) — build when outreach
    starts; nothing gets printed or sent before then.
12. Diaspora angle ("your home parish, wherever you are"): page copy + later
    outreach to county associations abroad (parked).
13. Links from diocese/parish websites using `embed-examples.html` (parked).
14. Weekly "your newsletter by email" — needs a free mailing service; check
    zero-cost rule first (parked).
15. Local media story (parked).

### G. Parish uploader — parishes send their own newsletter (Frank, 03/12/2026)

Frank's WordPress plugin (Parish Press Uploader 16.0.23: a secretary opens a
private link, presses one button, the PDF/photo is on the site) rebuilt for
the static site, zero cost. **Not to be offered to parishes until Frank
says so** — first exhaust finding parishes' newsletters ourselves (E).

1. **Built 03/12** — upload page `docs/upload/` (`docs/assets/uploader.js`,
   noindex, not in sitemap; photos/PDFs joined into one PDF in the browser
   with vendored pdf-lib), receiver = Google Apps Script web app on Frank's
   nonprofit Google account (`uploader/apps_script/Code.gs`: per-parish HMAC
   link codes, type check by first bytes, 20 MB, 12/hour per parish, link
   replacement), files saved to "Uploaded by parishes" on the archive shared
   drive. Harvest jobs copy the last 15 days (`scripts/fetch_parish_uploads.sh`)
   and `harvester/parish_uploads.py` uses the newest upload of the week
   (Monday before → Saturday after the Sunday) instead of the recipe; it then
   goes through freshness, mega PDF, OCR, pages and the Drive archive as
   usual. `parish-uploads.yml` re-harvests a diocese within 30 min of an
   upload. Cloudflare R2 was ruled out (card needed, C2); a Worker would have
   needed a new account plus a GitHub token.
   **Waiting on Frank:** the 5 steps in `uploader/SETUP.md` (paste the
   script, run setup, deploy as web app, send Claude the `/exec` URL for
   `docs/upload/config.js`). Proof: a test upload for one parish appears in
   "Uploaded by parishes", the pickup run re-harvests its diocese, and the
   parish page shows it live.
2. Later (with outreach): QR poster per parish (B11), "add to home screen"
   shortcut, and the plugin's per-parish "latest bulletin" short link.

3. **Email-in (05/12/2026, Frank: bulletins@raphoepastoral.ie)** — parishes add
   that address to the list they already email their newsletter to.
   `uploader/apps_script/EmailIn.gs` (same Apps Script project as the
   uploader) checks the Gmail label "Parish bulletins" every 15 min and saves
   the newsletter (PDF / .docx / photos / linked PDF / newsletter written in
   the email) into "Uploaded by parishes" with the upload name, so nothing
   downstream changes. New senders wait under "Parish bulletins/Check" until
   Frank names the parish in the private senders sheet. Reminders: none
   weekly; ONE draft (Frank sends) when a parish that emailed goes quiet for
   3 Sundays; ONE follow-up to non-repliers of the first request
   (`uploader/EMAIL_REQUEST_DRAFT.md`). **Waiting on Frank:** the 5 steps in
   `uploader/EMAIL_SETUP.md`; sending the request is his decision.

### C. Repo size — needs paring

Measured 30/11/2026: full checkout ~1.4 GB, `.git` pack **1.17 GiB**,
`docs/` 564 MB (published site), `Bulletins/` 244 MB, `mega_pdf/` 136 MB,
8,251 tracked files including 745 PDFs. GitHub recommends Pages source repos
stay under **1 GB**, and a published Pages site may be **no larger than 1 GB**
(docs.github.com, "GitHub Pages limits"). We are over the first and at
about half of the second, growing every week.

1. Stop committing PDFs: mega PDFs go to Releases/artifacts only (the stated
   "S2" rule; the one-diocese harvest job still commits them), parish PDFs in
   `docs/parishes/*/*.pdf` (~1 MB each) served from Releases or jsDelivr.
2. Publish only this week's generated pages (already the rule for
   `docs/bulletins/`) and build `docs/` in the deploy job instead of
   committing 1,389 parish pages every week.
3. Move generated `docs/` to a separate `gh-pages` branch, or deploy from
   artifacts only.
4. Then shrink history once with `git filter-repo` (strip `*.pdf`,
   `docs/parishes/`, `Bulletins/current/`), force-push, re-clone. Agree a
   date with Frank first; every clone and the extension's repo URL keep
   working but local clones must re-clone.
5. Cut commit noise: recipe-brain-hunt commits its cursor 4×/day (about 240
   commits a month for 1 win in 60 runs) — commit only when a recipe changes.
   **Done 02/12** (see E11).

**Measured 02/12/2026:** 1,096 PDF adds/changes committed since 23/11 (ten
days); 712 MB of PDFs tracked now (367 parish PDFs in `docs/parishes`, 25+25
mega PDFs, 11 in `Bulletins/current`). This is where the repo grows.
**Plan for C1–C3 (after Sunday 06/12 is proved, together with the OCR work,
because harvest, OCR and deploy all change at once):**
a. Harvest/OCR attach parish PDFs to the week's Release (as the mega PDFs
   already are); deploy downloads mega + parish PDFs from the Release into
   `_site` instead of reading them from git.
b. Stop `git add` of `*.pdf` in harvest.yml (one-diocese path) and
   ocr-bulletin.yml; add `docs/parishes/**/*.pdf`, `docs/mega_pdf/*.pdf`,
   `mega_pdf/*.pdf` to `.gitignore`; `git rm --cached` them once.
c. Prove one Sunday live with no PDF commits; the Drive archive keeps every
   week's files.
d. Then C4 (history rewrite) on a date Frank picks.

### D. How many visitors before GitHub Pages complains

GitHub Pages has a **soft bandwidth limit of 100 GB per month** and no fixed
visitor count; above it GitHub may contact us or stop serving the site.
Rough sums from today's page sizes: a diocese page ~160 KB, a parish page
~220 KB, a diocese mega PDF ~10 MB (25 PDFs, 10.1 MB average).

- Visitors who only read pages (~0.5 MB a visit): about **200,000 visits a
  month**.
- Visitors who open a diocese PDF served from Pages (~10 MB a visit): about
  **10,000 visits a month**.

So the PDFs are what would hit the limit. Serving PDFs from Releases /
jsDelivr / Cloudflare (C1) moves almost all bandwidth off Pages. If the
audience grows past ~50,000 visits a month, put Cloudflare (free) in front of
parishpress.ie for caching and analytics, or move hosting to Cloudflare
Pages. A once-a-month bandwidth estimate goes in the stats report (A4).

### C2. Where the PDFs live — zero cost only (Frank: volunteer project, must never charge)

Checked 01/12/2026:

- **Not Cloudflare R2.** A payment method is required before a bucket can be
  made, and usage past the free tier is billed monthly; no hard spending
  cap was found. Ruled out.
- **Not Google Drive / OneDrive for the live site.** The in-page PDF viewer
  cannot fetch them (no CORS), busy files hit "download quota exceeded",
  and links/preview pages change. Fine for an archive, not for serving.
- **Live site → Cloudflare Pages, free plan (no card).** Unlimited requests
  and bandwidth; limits are 20,000 files per site and 25 MiB per file
  (developers.cloudflare.com/pages/platform/limits). Our site is 1,978 files.
  Blocker to fix first: Dublin's mega PDF is 28.8 MB (72 MB in the old
  docs copy) and will grow — Dublin has ~200 parishes and only ~68 are
  found, so ~80–90 MB once most are in; other dioceses will grow too.
  **Fix: split every mega PDF into volumes of ≤ 20 MB ("Dublin — part 1 of
  4"), cut at parish boundaries** using the existing `.pages.json` page
  index, so no bulletin straddles two files. The diocese viewer loads the
  part that holds the clicked parish; OCR still runs on the whole diocese
  (one pass, then split, per AGENTS.md). Parish pages keep their own small
  PDFs (~1 MB). The full single mega PDF goes to the Drive/OneDrive archive
  as a "download the whole diocese" link. No size ceiling however many
  bulletins are found; the only limit left is 20,000 files per site (we use
  1,978). Deploy from the same GitHub Actions
  workflow (`wrangler pages deploy`), keep parishpress.ie on Cloudflare DNS.
  Gives free Cloudflare Web Analytics too (item A1).
- **Archive → Frank's nonprofit Google Drive (1 TB) or OneDrive (1–2 TB).**
  After each Sunday harvest, copy every mega PDF, parish PDF, report.json
  and OCR page to `Parish Press archive/<YYYY>/<YYYY-MM-DD>/` with rclone.
  One secret: a Google service account (Drive folder shared with it) or a
  OneDrive app registration. Nothing is deleted from the archive; GitHub and
  the live site then only keep the current week. Frank to choose Google or
  Microsoft.
- **GitHub keeps code + recipes + small JSON only** (see C1–C5).
- **02/12/2026: Frank chose Google Drive** (nonprofit account, 1 TB).
  `archive-to-drive.yml` copies each week (Release mega PDFs, parish PDFs
  and OCR pages, diocese OCR viewers, events, report/status/manifest) to the
  shared drive "Parish Press archive" as `<YYYY>/<YYYY-MM-DD>/`, Monday and
  Tuesday 07:30 Dublin, copy-only (never deletes). Needs secrets
  `GDRIVE_SERVICE_ACCOUNT_JSON` + `GDRIVE_ARCHIVE_DRIVE_ID`; without them it
  skips green. Push `.github/archive-now.txt` (`week: YYYY-MM-DD`) to run it.
  **Re-laid out 02/12/2026 (Frank: the first layout was unusable)**:
  `<Diocese>/<Parish>/<date> <Parish> newsletter.pdf` + `.txt` of its
  text, `<Diocese>/Whole diocese each week/`, `<Diocese>/Contents/`,
  `Read me.txt`; raw JSON in "Technical data (for the website team)". No
  OCR HTML. `scripts/build_drive_archive.py`.
  First layout (superseded) proved 02/12/2026 (run 46924819606): week 29/11 on the drive —
  2,343 files, 359 MiB (events, mega_pdf, ocr, parishes, reports). Older
  weeks back to 20/09 copied from their Releases (mega PDFs only).

**03/12/2026 — PDFs to free Cloudflare Pages, built and switched off until
Frank makes a free account (Frank: "offload the PDF weight to Cloudflare").**
R2 stays ruled out (needs a card). Cloudflare Pages free plan checked again
03/12 (developers.cloudflare.com/pages/platform/limits): no card, 20,000
files per site, 25 MiB per file, 500 deploys a month, no bandwidth limit
listed. Design — smallest change, nothing moves until it is proved:

- GitHub Pages keeps all the HTML at www.parishpress.ie. A second,
  **PDF-only Cloudflare Pages project `parishpress-files`** serves every PDF
  at the same path (`/parishes/<diocese>/<key>.pdf`, `/mega_pdf/…`), first
  at `https://parishpress-files.pages.dev`, later `files.parishpress.ie`
  (one CNAME at the domain's DNS host; the domain does not have to move to
  Cloudflare for a subdomain).
- `deploy-pages.yml` step "Serve PDFs from Cloudflare Pages (free)" with
  `scripts/offload_pdfs.py`: **stage** copies PDFs ≤ 24 MiB to `_files`
  (+ `_headers` with CORS so the in-page viewer's fetch/Range reads work,
  + `manifest.json` of every file and URL), `wrangler pages deploy`, checks
  one file answers, then **apply** points links at Cloudflare and drops
  those PDFs from the GitHub Pages copy. No secrets, upload failure or
  unreachable file → PDFs stay on GitHub Pages as today.
- PDFs over 24 MiB (Dublin's mega PDF, 28.8 MB) stay on GitHub Pages until
  mega PDFs are split into ≤ 20 MB volumes (above).
- Known side effect to check on the first live run: browsers ignore
  `download=` on another host, so "Download PDF" may open the PDF instead of
  saving it (the viewer's own blob save still works).
- **Frank's one step**: make a free Cloudflare account (no card), then add
  two repo secrets: `CLOUDFLARE_ACCOUNT_ID` (dashboard → Workers & Pages,
  right-hand side) and `CLOUDFLARE_API_TOKEN` (My Profile → API Tokens →
  Create Custom Token → Account · Cloudflare Pages · Edit). The next deploy
  creates the project itself. Proof: a parish PDF link on the live site
  opens from parishpress-files.pages.dev and the in-page viewer shows it.
- **LIVE 03/12/2026 13:37** (deploy 47117124344): Frank added both secrets;
  440 PDFs (356 MB) moved to parishpress-files.pages.dev, 4,552 links
  repointed. Dublin's mega PDF (now 38.6 MB) stays on GitHub Pages. Proved by
  `live-pdf-check.yml` run 47117834495: Raphoe diocese page and Ardara parish
  page load their PDFs from Cloudflare in Chromium ("PDF fully loaded — 31 /
  4 pages"), no console errors, CORS `*`. Note: pages.dev answers Range
  requests with a full 200, so the viewer's Range path (files > 24 MiB) must
  not be used for Cloudflare files; it isn't today (those stay on GitHub).
  Next: `files.parishpress.ie` CNAME (optional), split mega PDFs so Dublin
  moves too.
- **Uploader compatibility**: the parish uploader was built 03/12 (item G)
  as a Google Apps Script on the nonprofit Google account, not a Worker: no
  extra account or GitHub token. It saves to the archive shared drive and
  the next harvest/deploy publishes it, so it never writes into
  `parishpress-files`. Keep the `/parishes/<diocese>/<key>.pdf` layout as
  the shared contract.

### F. A generated page for every parish without its own website (Frank, 03/12/2026)

**Status: plan only. Frank has example web pages to show — do not build
past this plan until he has shared them** (layout, tone and sections come
from his examples).

Why: many parishes have no website, or one that never carries the
newsletter. Parish Press can give each a decent, findable page of its own,
and it becomes the natural home for an uploaded newsletter (Priority above).

What a page holds, all from public diocesan sources:
1. Parish name, diocese, churches (name, townland/address, map link),
   priest(s) and parish office phone/email **as printed on the diocesan
   site** — no guessing, every fact linked to where it came from.
2. Mass times per church from the diocesan directory (and the newsletter
   when we have it, which wins because it is weekly).
3. Church photos: only images the diocese or parish published, credited
   and linked; a plain placeholder where none can be used. No images
   from random sites.
4. This week's newsletter where one exists — from our harvest, from a
   diocese-wide bulletin that has the parish's section, or later from the
   uploader — with the in-page viewer and text, as on today's parish pages.
5. "Is this your parish? Send us corrections / upload your newsletter"
   link (switched on only when outreach starts).

How (when approved):
- Source per diocese: the diocesan parish-directory pages we already know
  from recipes that only point at a directory (the 03/12 survey's ~150
  placeholder parishes — Cashel, Ferns, Elphin, Killala, Armagh, Dromore)
  are the first candidates. A small per-diocese reader writes
  `parishes/profiles/<diocese>/<key>.json` (facts + source URL + date read),
  refreshed monthly, never overwriting a hand correction.
- Generator builds the page at deploy into the existing parish page slot
  (`/parishes/<diocese>/<key>.html`), using the shared site chrome, so no new
  URLs to learn and Search Console sees one page per parish.
- Pages for parishes **with** their own website keep linking out to it;
  generated pages are only for parishes without one (or a dead one).
- Zero cost: static pages on the same hosting; images stay at their source
  URL or are copied small to the Cloudflare files site (C2).
- Proof: three parishes from one placeholder diocese, checked by Frank
  against his examples, then the rest of that diocese.

Questions for Frank before building: the example pages; whether to show
priests' names; whether photos may be copied or only linked.

### E. Fix recommendations (from the 30/11/2026 forensic assessment and audit)

Harvest and recipes
1. Late pickup is live (`late-pickup.yml`). Prove it on 06/12: scanner-found
   parishes become `ok`, then OCR + reports follow. 01/12: parallel one-diocese
   runs could not push (6 of 7 hit rebase conflicts on shared files) — now
   serial (`9818a1e4`). Meath: 37 of its 29/11 "ok" rows were the **same
   render of dioceseofmeath.ie** (identical text hash) filed under each parish
   — not bulletins. Real Meath ≈ 12–16 of 67. **Guard done 01/12**
   (`reject_duplicate_page_renders` in `harvester/report_quality.py`): a web-page
   *print* whose text matches another parish's print that week goes to
   `failed` (reason `duplicate_page_render`); shared PDF bulletins are kept.
   On the 30/11 report it rejects Crosshaven, Passage West, Tracton Abbey
   (ourparish.ie homepage) and Drumlane, Glenfarne (kilmorediocese.ie
   homepage) — these need real recipes.
2. Ballinteer and Roslea (and any similar) have recipes but **no evidence-file
   row**, so the harvest never sees them. Add a test that every active recipe
   has an evidence row, then fix the rows.
   **Done 02/12** (8223db40): none really lacked a row — they were shared
   parishes or duplicate recipes. Test added.
2b. **Freshness trap — fixed 01/12** (`7e3448be2`): the date check fell back
   to the old proof copy `Bulletins/<key>.pdf` when the download had moved,
   and a stale verdict never refreshes that copy, so parishes stayed stale
   for weeks (Arklow "04/10", Carndonagh "13/09", Mullingar "04/10"). Probe
   (`freshness-probe.yml`): 13 of 19 such parishes print 29/11/2026 on page
   1. Arklow proved ok 29/11 by test run 46696580377. Re-harvest of 8
   dioceses started 01/12 17:15 (late pickup, hand-picked list).
   Still open: year misreads — Straide body heading read as 2020-11-29,
   Ballymoney as 2025-11-29 (yearless "29th November"?); Wilton,
   Doora-Barefield, Naomh Fionán have no readable printed date (URL only).
3. Recipe status as a real field (`active | placeholder | facebook_only |
   dead | shared_with:<key>`) with a JSON schema in CI; delete logic that
   reads the free-text `reason`.
4. Ban dated pins and month-name selectors in recipes (119 recipes with month
   names, 103 with dated pins) — CI check, then fix in batches.
   **CI ratchet done 02/12**: 96 active recipes frozen in
   `tests/data/dated_pin_recipes.txt`; new pins fail the tests. Batches next.
5. Honest success rates in `docs/manifest.json` (Cashel showed 100%, really
   3/46; Tuam 100%, really 10/51).
   **Done 02/12** (17cd2d78): rate = found / every parish in the diocese;
   manifest adds stale/skipped/tracked and keeps other dioceses' rows on a
   one-diocese run. Cashel now 6.5%, Tuam 19.6%. Ardagh's contacts file had
   a byte-order mark (counted as 0 parishes) — fixed, test added.
6. Retry stale/failed parishes Monday 09:00 as well as Sunday evening.
   **Removed 14/12/2026 (Frank): the Monday-Wednesday late pickups were deleted (wasted resources, unread, and one run replaced correct newsletters with older or wrong files); Sunday-evening pickups remain.**
   Was done 02/12: the scanner already rescans every stale/failed parish
   every 6 hours; late pickup now re-harvests its proved finds on Monday at
   09:30 and 15:30 (was one run at 08:40, often before the 08:15 UTC scan had
   finished). A full Monday re-harvest was ruled out: a one-diocese run does
   not keep Sunday's `ok` rows if a site is down on Monday.
7. Diocese assignment fixes: Cloghan-Banagher is filed under Achonry
   (check: Ardagh & Clonmacnoise), `keash`/`keashparish` duplicate, two Galway
   folders in `docs/dioceses/`.
   **Done 02/12** (3125067b): Achonry copy of Cloghan-Banagher removed (it is
   harvested under `ardagh/cloghanbanagher`), `keashparish` marked
   `duplicate_of: keash`. The second Galway folder
   (`kilfenora-and-kilmacduagh`) is a deliberate redirect page — kept.

Brain and Referee (one engine, one memory)
8. Merge `harvester/site_discovery.py` into the batch scanner
   (`scripts/batch_bulletin_probe.py`) so there is one finding engine.
9. Every masthead-proved scanner find writes to `parishes/discovery_memory.json`
   (site discovery already does) so the harvest tries it first next week.
   **E8 + E9 done 02/12**: when the scanner's quick look finds nothing it
   now runs the harvest's own site search (`site_discovery`: WordPress
   media search, remembered page, newsletter pages one click away), keeping
   its stricter rule (printed heading must be this Sunday). Skipped parishes
   with their own website join the scan queue. Every masthead-proved find is
   written to `parishes/discovery_memory.json` (`remember_wins`), with the
   page it was found on; the scanner job commits it. Prove: a scanner run
   whose ledger has `found_by: site_discovery:*` rows and a memory commit.
10. Generate `extension/site_memory.js` from `site_patterns.json` instead of
    hand-editing a copy.
    **Done 02/12**: catalog moved to `site_patterns.json` → `trainer_catalog`
    (42 tricks); `scripts/build_site_memory_js.py` writes the JS block; a
    test fails if they drift. Same catalog object in the extension (checked
    with node), so no trainer change for Frank.
11. Recipe Brain hub scan: once a day, commit only on a real change.
    **Done 02/12** (with C5): daily at 03:20 UTC, 100 parishes, cursor kept
    in the Actions cache, commits only when a recipe or site_patterns.json
    changes.
12. Fix `docs/RECIPE_BRAIN.md` (says harvest 09:00 UTC; it is 14:00 Dublin)
    and the "harvest does not call this" docstring in `recipe_brain.py`.
    **Done 02/12.**

OCR
13. Gold sets: 50 real PDFs with hand-checked dates (freshness) and 30 pages
    with hand-checked text (OCR, incl. Irish); no freshness/OCR change merges
    if its score drops.
    **Done 02/12**: `tests/gold/` 60 dates (50 bulletins + 10 wrong-week
    checks) and 30 text lines from 30 bulletins (6 Irish); floors in
    `tests/test_gold_sets.py` (dates 58/60, text 0.996). Raise a floor when
    a change improves it.
14. Vision providers — free only (checked 01/12/2026). Need at 90% of Ireland:
    ~2,400 pages/week, of which ~25% (~600; worst case 40%) need vision.
    a. **Gemini model is wrong — fix first.** `ocr/convert_bulletin.py` hard-codes
       `gemini-2.5-flash`. Logs from 23/11–30/11 show 429 "exceeded your current
       quota" (free Flash is now 20 requests/day) and a 404 from
       `harvester.ai_router` (model gone). Switch to a **Flash-Lite** model
       (free tier 500 requests/day ≈ 3,500 pages/week — covers everything).
       Read the exact model ID from the API/AI Studio, put it in one constant
       or env var (`GEMINI_OCR_MODEL`), never in two places. Use the same
       constant in `harvester/ai_router.py`.
    b. **Add OCR.space as the last fallback** (free, no card: 25,000 requests/
       month, 500/day per IP, 1 MB per file, 3 pages per PDF). Send one JPEG
       page ≤1 MB at a time. Plain OCR, rougher layout — better than a blank
       page. Frank: sign up for a free key, add secret `OCR_SPACE_API_KEY`.
    c. Optional extras: OpenRouter free models (50 requests/day without credit;
       `baidu/qianfan-ocr-fast:free` is built for OCR); Cloudflare Workers AI
       (10,000 neurons/day free, vision models — roughly ~100 pages/day, fits if
       we move hosting to Cloudflare); Tesseract on the runner (unlimited, no
       account, weakest on layout).
    d. Order: PyMuPDF text → Gemini Flash-Lite → Groq (~60 pages/day) → GitHub
       Models → OpenRouter → OCR.space. Mistral has no credit — remove the key
       or top it up. Watch `Bulletins/ocr_quota.json` monthly.
    e. **Not used (card on file breaks the zero-cost rule):** Google Cloud
       Vision (1,000/month), Azure Document Intelligence F0 (500 pages/month),
       the Microsoft nonprofit Azure grant ($2,000/yr credit — needs a card in
       case usage goes over). Revisit only if Frank decides a card is OK.
    f. **Paid fallback, only if Frank agrees:** Claude Haiku 5.5 via the Batch
       API ≈ $0.55/week for ~600 scanned pages (~$28/yr); ceiling ~$3.60/week
       if every page went through it. Prepaid credit ($5 minimum), auto-reload
       OFF, so it stops rather than bills. One page per request — over 100k
       tokens in one request costs 5×. Free if Frank's plan includes API credits.
    h. **01/12 evening:** Gemini Flash-Lite hit its ~15/minute limit after
       14 pages and the run switched it off for good, so Kerry, Limerick and
       Galway's scanned pages (128–150 each) went to OCR.space. Fixed: 5 s
       between pages, per-minute 429 → wait and retry, switch off only on
       the PER-DAY quota. **GitHub Models** answers a bare "OK" (not JSON)
       from models.github.ai with `models: read` — auto switched off; parked.
       Groq hits its 200k tokens/day early — expected.
    g. Free limits change without notice (Gemini cut 250 → 20/day in 12/2025),
       so keep at least two working free providers and log per-page which one
       was used (see item 13 gold set) — weekly provider count in the OCR run
       summary. **Done 02/12**: `ocr/reader_count.py`,
       `Bulletins/ocr_readers.json` (8 weeks), table in the run summary.
15. Delete the single-bulletin regex patches in `ocr/convert_bulletin.py`
    (Cunningham, Seattle, Jessie, Cathleen, `late r → later`).
    **Done 02/12**: 76 patches gone; `join_split_words` (word frequency +
    parish names) does it for every bulletin.

Workflows and repo hygiene
16. Tests that write into the repo (`Bulletins/events/*`, `retry_queue.json`)
    must use temp dirs.
    **Done 02/12**: conftest sends the retry queue to a temp dir; the H1
    test no longer writes Bulletins/events. The suite leaves the tree clean.
17. Remove version-pin tests so a pin can never throw away a harvest again.
    **Done 02/12**: the two extension-version pins are now format checks.
18. Internal `.md` files in `docs/` (GROK_PLAN, AUDIT …) are published on
    parishpress.ie — move them out of `docs/` or exclude `*.md` from `_site`.
    **Done 02/12**: deploy deletes every `*.md` from `_site` (13 files).
19. `requirements.txt`: drop duplicates (PyPDF2, schedule,
    google-generativeai listed twice); move to `pypdf` and `google-genai`.
    **Duplicates dropped 02/12**; `requirements-dev.txt` pinned a
    types-setuptools version that does not exist (fixed). The move to `pypdf`
    / `google-genai` touches the OCR code — left for the OCR work.
    **Done 02/12**: pypdf held at 4.3.1 (same text as PyPDF2 on 120 real
    bulletins; 5.x/6.x broke fadas and dates — do not bump without the gold
    set). Gemini OCR now calls the REST API directly, no Google SDK.
20. Split `replay_recipe` (1,145 lines) into step handlers; one date module
    instead of 186 date functions; page templates out of Python strings.
21. Chrome extension: inject scripts on demand (not `<all_urls>`), a
    fine-grained PAT for this repo only, recipes as PRs, unlisted Web Store
    for auto-updates, refuse brittle selectors before push.
22. Upgrade actions off Node 20 (`checkout@v5`, `setup-python@v6`, …) before
    GitHub removes it.
    **Partly done 02/12**: checkout@v5, setup-python@v6, setup-node@v5 in
    every workflow. Still on Node 20: upload/download-artifact@v4, cache@v4,
    upload-pages-artifact@v3, deploy-pages@v4, action-gh-release@v1 — check
    each new major's breaking changes (e.g. upload-pages-artifact v4 drops
    dotfiles) before bumping.

- 30/11/2026 — (1) `openai==1.54.3` crashed with httpx>=0.28 (`Client.__init__() got an unexpected keyword argument 'proxies'`), so Groq, GitHub Models and OpenAI OCR never ran; now `openai>=1.55.3,<2`. (2) New `.github/workflows/run-reports.yml` saves each harvest/OCR/deploy/test run's result, warnings/errors and failed-step log to the `ops-reports` branch so Claude can read run results with git. (3) `.github/ocr-now.txt` push reruns OCR; an optional `skip_providers:` line switches providers off for that one run only.
- 30/11/2026 — Harvest/OCR flow repair (branch `fix/harvest-ocr-flow-2026-11-30`). (1) OCR Tier-0 text no longer dies on one bad PyPDF2 page — that froze Ardagh, Armagh, Clogher, Cork & Ross and Dublin viewers on 22/11. PyMuPDF text is preferred (PyPDF2 split "cof fee", "1 1am" and glued "4thDecember"). Printed headings come from font size / bold capitals. (2) `mistralai` was pinned at 1.0.3, which has no OCR endpoint, so every Mistral call failed; now >=1.5.1, and scanned pages go to Mistral as a sub-PDF (cap 80 pages with a key). Tesseract can no longer overwrite a page that reads as better words. (3) Cleanup keeps Irish mutations (tAifreann, i dTeach), brands and Mc/Mac names; fixes superscript ordinals, letter-spaced headings and space-before-punctuation. (4) Parish pages were only written for 7 dioceses (hand-written name table); now all 25. (5) Skipped parishes with a real website are searched every Sunday (`harvester/site_discovery.py`: WordPress media, start page, newsletter pages one click away; date evidence required). Placeholder recipes are no longer replayed as fake "wrong file" failures. Failed trained recipes get the same search. (6) OCR workflow: single-parish runs skip cleanly instead of failing red; OCR runs are queued. Not live until merged and the next Sunday harvest + OCR + Pages run are checked.

- 29/11/2026 — Full Sunday harvests stage diocese slices until the combined publication check. Keep the 10% guard for same-week or incomplete runs. A complete newer week with at least half the baseline can publish with a coverage warning. Verify the next run through OCR and Pages.

- 29/11/2026 — Run 46294608920 completed all 25 slices but its old check compared 373 usable bulletins with a moving 417 baseline (floor 375). Reproduced those counts in a regression test. Reject Mass-time references in notices as evidence of a current Sunday schedule.

- 29/11/2026 — Matrix reports contain only their own parishes. The final stitch makes diocesan PDFs from current, filtered parish files in a new output directory before approving them for OCR and Pages.

- 29/11/2026 — Coverage drops and missing slices produce warnings. Publish available verified newsletters without a count floor. Keep empty and older harvest protections.

- 29/11/2026 — Raphoe source audit found Falcarragh and Gartan/Termon schedule coverage for 29 November. Read issue dates fused with a website address in PDF text; replayed both fetched PDFs. The 25 live diocesan indexes contained 38 entries classified stale by the final report, including five in Raphoe. Verify final report and public indexes against the same build.


### 11/12/2026 · Parish evidence

Open · Harden parish scan, issue selection, identity and release checks. Keep unresolved links and publisher claims visible in the review log.
