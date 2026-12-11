# Parish Press | Forensic review, 11 December 2026

**Hold the national Christmas and weekly media lists for correction.** The site has nine demonstrably unsafe parish-to-document links and 98 broken PDF links. The evidence does not establish that every bulletin belongs to the parish shown or was issued this week. This was a read-only review. No production files were changed and nothing was sent to media.

## Scope and date

The census covers the public parish readers found on 10 December, with selected rechecks on 11 December, Irish time. It covers all 26 dioceses. Results describe the captured pages. Rolling links can change between checks. Historical archive collections and unlinked server files are outside this count.

**7–13 December** is the calendar week requested. The harvester targeted **Sunday 6 December**, the most recent completed Sunday. The two dates must be kept separate. Of the 616 reader-to-PDF links, 81 had a parish or named joint group and a reviewed 6 December issue date. None of those 81 satisfies a strict 7–13 December issue-date rule. Gortahork, ID 578, shows 13ú Nollaig 2026 in the scanned heading. Its recorded source returned a different file, so independent provenance remains open. No universal certificate can be issued.

| Census | Result |
|---|---:|
| Main readers fetched | 1,316 |
| Additional PDF viewer pages inspected | 650 |
| Main readers linking to PDFs | 610 |
| Readers without a PDF link | 706, including 20 empty targets |
| Reader-to-document links | 616 across 615 URLs |
| Readable links | 517 across 516 distinct file hashes |
| HTTP 404 | 98 |
| HTML returned with HTTP 202 | 1 |
| Readable links with parish and 6 December issue checked | 81 |
| Wrong parish, wrong destination, wrong edition or invalid content | 9 |
| Clearly labelled archives | 3 |
| Following Sunday | 1 |
| Other readable links needing review | 423 |

The five categories from the 81 checked links onwards sum to 517. The 423 comprise 396 general reviews, 14 possible matches, six year checks, five date checks, Ardmore’s conflicting heading and Lucan’s unclear publication type. A web-only bulletin can be legitimate. A failed fetch cannot establish that the parish has stopped publishing.

## How to inspect the proof

In **Parish-register.xlsx**, open **PDF checks**. Filter by diocese and assessment. Use ID to identify a specific link and Evidence sheet to open the corresponding page of **Parish-PDF-evidence.pdf**. Each panel shows the top of the original first page, with a link to the full file. Use the workbook for other pages, excerpts, date signals, SHA-256 fingerprints and recorded source URLs. Blank evidence sheets mean no readable PDF was obtained. All 517 panel destinations were reconciled in order with the register. A strip may miss a heading, and OCR can corrupt names, numbers or Irish text.

Of 324 source comparisons, five returned identical bytes, 225 had matching extracted text on all pages after removing the site footer and 94 differed. The other 193 readable links lack a recorded comparison. Of the 81 checked for 6 December, 46 had matching text, eight differed and 27 lacked a comparison. The source URL may itself be assigned to the wrong parish. The most striking example is ID 46. A perfect file match still sent a Tyrone reader to Newry.

## Priority 1 | Remove or replace these nine destinations

| ID | Reader | Captured PDF | Finding |
|---|---|---|---|
| 8 | [Curry · Achonry](https://www.parishpress.ie/parishes/achonry/curry.html) | [Open](https://parishpress-files.pages.dev/parishes/achonry/curry.pdf) | The attached PDF is a photograph with a website label. |
| 46 | [Donaghmore · Armagh](https://www.parishpress.ie/parishes/armagh/donaghmore.html) | [Open](https://donaghmoreparish.org/wp-content/uploads/2026/12/Donaghmore-Bulletin-6-th-December-2026pub.pdf) | Armagh fallback points to Glenn, Newry in Dromore. The Armagh parish is in Co Tyrone. |
| 143 | [Sacred Heart · Cork And Ross](https://www.parishpress.ie/parishes/cork_and_ross/sacred-heart.html) | [Open](http://sacredheartparishwaterford.com/newsletter/curr_newsletter.pdf) | Waterford PDF on Cork and Ross fallback. |
| 256 | [Ashford · Dublin](https://www.parishpress.ie/parishes/dublin/ashford.html) | [Open](https://parishpress-files.pages.dev/parishes/dublin/ashford.pdf) | Wicklow & Rathnew masthead. |
| 311 | [Kilbride and Barndarrig · Dublin](https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.html) | [Open](https://parishpress-files.pages.dev/parishes/dublin/kilbrideandbarndarrig.pdf) | Wicklow & Rathnew masthead. |
| 381 | [Sacred Heart · Galway](https://www.parishpress.ie/parishes/galway/sacred-heart.html) | [Open](http://sacredheartparishwaterford.com/newsletter/curr_newsletter.pdf) | Waterford PDF on Galway fallback. |
| 413 | [Killarney · Kerry](https://www.parishpress.ie/parishes/kerry/killarney.html) | [Open](https://parishpress-files.pages.dev/parishes/kerry/killarney.pdf) | The reader labels this Advent 2026. The document is for Holy Week 2025. |
| 570 | [Raphoe · Raphoe](https://www.parishpress.ie/parishes/raphoe/drive-1jmslbrliw.html) | [Open](https://parishpress-files.pages.dev/parishes/raphoe/drive-1jmslbrliw.pdf) | A screenshot of the test page. No parish newsletter content. |
| 599 | [Cong-Cross-The Neale · Tuam](https://www.parishpress.ie/parishes/tuam/congcrosstheneale.html) | [Open](https://parishpress-files.pages.dev/parishes/tuam/congcrosstheneale.pdf) | Christmas weekdays match 2025 and contradict 2026. Withhold this timetable. |

### Independent checks and replacements

- Donaghmore ID 46 links to the bulletin headed 2 Moneymore Road, Glenn, Newry. The [Dromore directory](https://dromorediocese.org/wp-content/uploads/2022/03/List-of-clergy.pdf#page=2) and Dromore PDF ID 242 agree. The [Armagh directory](https://www.armagharchdiocese.org/parishes/parish-details/?parishID=26) places its parish at Castlecaulfield Road, Co Tyrone. The [Tyrone site](https://www.donaghmoreparish.ie/) is the correct lead. Its current-newsletter link yielded an October pastoral letter during the check. Do not substitute it as a 6 December issue.
- The publisher has separate 6 December files for [Ashford & Glenealy](https://www.stmantan.ie/wp-content/uploads/af-news-06.12.26.pdf) and [Kilbride, Barndarrig & Brittas Bay](https://www.stmantan.ie/wp-content/uploads/kbb-news-06.12.26.pdf). Retain Wicklow & Rathnew only for its intended readership.
- [Killarney’s parish file](https://www.killarneyparish.com/app/uploads/2026/12/Newsletter-December-7th-2026.pdf) covers intentions for 7–13 December. Check the publication label before replacing the Holy Week file.

The 98 failed paths were also missing from the repository’s docs tree. Meath accounts for 29, Cork and Ross 22 and Dublin 16. The remaining 31 span 16 dioceses. One additional Shanagolden–Robertstown–Foynes target returned HTML. Validate both the final response and PDF contents before showing a download button. Check fallback links on holding pages too.

## Christmas services

The 26 live tables yielded 615 timed lines. The register records 492 curated quotations and two other passages located, 68 requiring manual comparison and 12 without a resolved reader PDF. Raphoe accounts for the remaining 41. Finding a quotation leaves the church, date, service type and time to be checked. Missing services cannot be detected by checking displayed rows alone.

### Raphoe | 38 supported times, three qualifications

33 lines were checked in the 6 December harvest group. Five Cathedral services come from 29 November. The issue year still needs separate confirmation on some group bulletins. Times below are local. Midnight begins Christmas Day.

| Source and page | Christmas Eve | Christmas Day |
|---|---|---|
| [St Eunan’s Cathedral, Letterkenny, p4](https://parishpress-files.pages.dev/parishes/raphoe/steunanscathedral-issue-2026-11-29.pdf#page=4) | Family 18:00 and midnight | 08:00, 10:00, 12:00 |
| [Gartan and Termon group, p1](https://parishpress-files.pages.dev/parishes/raphoe/drive-1kna8f6t54.pdf#page=1) | Coole 16:00, Kilmacrenan 18:30 and 22:00, Glendowan 21:00, Termon 21:00 | Termon 09:00, Golan 09:30, Glendowan 10:30, Kilmacrenan 11:00 |
| [Inver, p1](https://parishpress-files.pages.dev/parishes/raphoe/inverparish.pdf#page=1) | Ardaghey and Mountcharles 18:00, Drimarone 19:30, Frosses 20:00 | Frosses 10:00, Mountcharles 11:30 |
| [Kincasslagh, p1](https://parishpress-files.pages.dev/parishes/raphoe/kincasslagh.pdf#page=1) | St Columba’s children 17:30, St Mary’s 19:30, St Crone’s Arranmore 21:30 | Arranmore 09:00, St Columba’s 11:00 |
| [Milford group, p1](https://parishpress-files.pages.dev/parishes/raphoe/milfordrathmullanparishes.pdf#page=1) | Rathmullan and Milford each 16:00 children and 20:00, Kerrykeel 18:00 | Rathmullan 09:00, Kerrykeel 09:30, Oughterlin and Milford 11:00 |
| [Tawnawilly, p2](https://parishpress-files.pages.dev/parishes/raphoe/tawnawillyparish.pdf#page=2) | Clar 18:30, Donegal Town 21:00 | Clar 10:00, Donegal Town 11:30 |

Hold the three 18:00 entries until resolved. Glenvar has conflicting church names, Star of the Sea and St Mary’s. Killybegs lacks an explicit venue. Templecrone’s St Crona’s wording is provisional. The separate Rathmullan reader returned 404 despite the working group PDF. Raphoe’s 24 PDF associations include 15 checked for 6 December, six year queries, the Raphoe test image, the Rathmullan failure and Gortahork’s following edition.

### Other issues which affect publication

- [Palmerstown, page 2](https://palmerstownparish.com/wp-content/uploads/2026/12/01-Dec-No.-1-05-06-Nov-2026.pdf#page=2) gives St Philomena’s Christmas Day times as “9.3oam” and noon. The Dublin table omitted these. Confirm the apparent 09:30 typo before adding it. The filename itself says November.
- Tuesday 15 December, Randalstown penitential service. [Local PDF](https://parishpress-files.pages.dev/parishes/down_and_connor/stmacnissirandalstown.pdf) gives 19:00 and [Antrim](https://parishpress-files.pages.dev/parishes/down_and_connor/antrimparish.pdf) gives 19:30. The public listing uses 19:30. Confirm with the host and keep this separate from Masses.

## Weekly events

The 26 pages contained 641 displayed items with 736 source references. The search located 607 passages. Another 127 require direct comparison and two lacked a resolved reader PDF. One event can cite two bulletins. Multiple citations alone do not prove duplication.

| Area | Finding | Correction |
|---|---|---|
| [Meath](https://www.parishpress.ie/events/meath/) | Killina school carols on 10 December at 19:00 repeated, including unrelated No Mass text | Merge the historical entries and separate the Mass notice. See ID 529. |
| Meath | Athboy concert on Friday 11 December at 19:30 appears via Ballivor and Athboy | Retain one event with both sources, IDs 498 and 500. |
| Meath | Donore’s Drogheda Male Voice Choir notice stops at 7:30 | Restore 19:30 and St Mary’s Church, Drogheda. See ID 515. |
| [Clogher](https://www.parishpress.ie/events/clogher/) | Aghadrumsee concert split into three fragments | Combine as St Macartan’s, Friday 11 December, doors 19:00, concert 19:30. |
| Clogher | Lisdoonan cake sale still under 13 December despite postponement | Suppress the date. January day unspecified. See ID 72. |
| [Down and Connor](https://www.parishpress.ie/events/down-and-connor/) | Ballymoney Town Hall Snow White Friday listing misses Saturday performances | Include 12 December at 14:30 and 19:30. See ID 198. |

Earlier fixes visible in the checks include Castleblayney’s separate MMSC dance on 12 December at 20:00 and Faith Mission on 20 December at 15:30, a single Stranorlar Cursillo entry on 13 December at 15:00, a single Athlone Samaritans entry and restored Feeney material. Stamullen’s choir listing uses a 29 November web source. It cannot count as proof from this week’s PDF.

## Fresh parish search

The additional scan tested 1,066 configured parish records across 4,923 unique probe URLs. It excluded 64 aliases, 161 no-web entries and 38 Facebook entries. It returned 94 candidate records at 91 distinct URLs. Date signals were 77 for 6 December, four for 5 December, two for 7 December and 11 for 29 November. The other 972 include network failures and timeouts. Up to eight probes per eligible record and a nine-second request limit mean a miss is inconclusive.

**No previously unlisted parish was established.** These existing parish sources are useful recovery leads. Their 6 December material was located separately from the reader failures.

- [Saint Malachy's](https://www.saintmalachysparish.com/documents/bulletin.pdf)
- [Midleton](https://midletonparish.ie/wp-content/uploads/2026/12/6b12a0db65418_6th_December.pdf)
- [Tourlestrane](https://d3gxiup807zlof.cloudfront.net/live/Uploads/606/NewsLetter/d5715590-b483-4e7a-90a7-05e5fd3dd8c7.pdf)
- [Drogheda (St Mary's)](https://stmarysdrogheda.ie/wp-content/uploads/2026/12/a3-bulletin-06.12.2026.pdf)
- [Palmerstown](https://palmerstownparish.com/wp-content/uploads/2026/12/01-Dec-No.-1-05-06-Nov-2026.pdf)
- [Roscrea](http://stcronanscluster.ie/files/12.06.26.pdf) carries 6 December despite its ambiguous filename.

[Aghaviller](https://stoneyford.ie/2026/12/04/aghaviller-parish-newsletter-426/) has a web newsletter where the reader lacked a working download. Newtown Killea’s rolling link yielded 15 November. Keep it out of the current list. The separate 11 December repository run screened 706 unresolved leads and reported 72 candidates, 43 with masthead evidence and 29 with link and file checks only. These populations overlap. Do not add them together.

## Repository and Markdown verification

Reviewed [the repository snapshot](https://github.com/Raphoe-Diocese/parish_harvester/tree/f50d31464c5ae56f9054dd21bcf519e9f49259cb), including HANDOVER.md, GAMEPLAN.md, docs/WEBSITE_OCR_BACKLOG.md, docs/IDENTITY_CHECK.md, regional notes and [docs/REVIEW_FINDINGS.md](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/docs/REVIEW_FINDINGS.md). The change since 36d36cff was limited to five documentation and discovery files. The register preserves 124 ticked and 104 open entries with line links. They include repeated issues. I checked selected claims against live output and replayed the relevant checks. The ticks do not represent 124 independently verified fixes.

- **Title correction is narrower than document correction.** The 9 December note says the 11 page titles were verified. Armagh Donaghmore’s title is correctly scoped. Its fallback still serves Dromore. Test the final outbound PDF and parish address as well as the page title.
- **The existing withholding run leaves bad files available.** On a disposable copy, the six cases involving hosted content survived the replay, including the Raphoe test page and Curry photograph. Removing pages from a combined volume does not remove standalone copies.
- **The identity report is incomplete.** The saved count was 561. A rerun produced 564 records, including 46 suspect, 39 date flags and 145 undated. The categories can overlap. These are review signals. A Fintona draw and a Dalkey concert demonstrate how an event date can be mistaken for an edition.
- **Tests pass while the outputs disagree.** 113 tests passed in nine selected suites covering Christmas, events, Clogher, Stamullen, discovery and parish identity. The local audit reconstructed 609 Christmas lines and 738 event references, holding 11 and 114 respectively. It returned zero mismatches and zero hard curated errors. There were 20 warnings including 19 missing quote matches and a withheld Stamullen source. The live census counted 615 and 736. Reconcile the deployed build, filters and counting units before treating any difference as an omission.

### Repair order and acceptance checks

| Priority | Code location at the reviewed revision | Failure and required test |
|---|---|---|
| 1 | [Withholding script, lines 305–317](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/scripts/withhold_misfiled_kerry.py#L305) | Known hashes and reader HTML can miss the served file. Curry’s expected 009deb20 prefix differs from status 76cddf69. Compare the final PDF bytes, reader and OCR together. Replay all nine failures including external fallback links. |
| 1 | [Identity guard, line 372](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/harvester/parish_identity.py#L372) | Very short text returns OK. Require OCR or visual verification, including parish, diocese and distinctive address or church. Test two Donaghmores, three Sacred Hearts and genuine joint bulletins. |
| 1 | [Identity verifier, lines 133, 209, 395](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/scripts/verify_parish_identity.py#L133) | A schedule Sunday can satisfy date matching. Limited status selection misses fallback links. Replace fixed claims with checks on every public destination. Require a heading date and year or documented equivalent. |
| 1 | [Deployment, line 495](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/.github/workflows/deploy-pages.yml#L495) | A single probe cannot detect 98 missing paths. Check the full release manifest before deploying and repeat on the public host. Reject empty, HTML and broken targets. Include weekly media output in the broadcast check. |
| 2 | [Recipe selection, lines 693 and 973](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/harvester/recipe_brain.py#L693) | Previous-week candidates can pass discovery and filenames can outrank headings. Separate discovery from publication and test Palmerstown’s misleading filename. |
| 2 | [Parish scan, lines 141, 184, 215](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/harvester/parish_scan.py#L141) | Retain request errors, preserve deliberate skips and require parish-specific evidence for shared hosts. Reproduce the Gurteen ChurchTV case before applying candidates. |
| 2 | [Listing audit, lines 73 and 110](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/scripts/audit_christmas_events.py#L73) and [curated check, line 153](https://github.com/Raphoe-Diocese/parish_harvester/blob/f50d31464c5ae56f9054dd21bcf519e9f49259cb/scripts/check_christmas_curated.py#L153) | Reviewed entries and soft warnings can pass without matched evidence. Bind each row to the file hash, page, passage, venue, date, service and time. Recheck after file changes. Compare PDF to list for omissions as well as list to PDF for inventions. |

For weekly events, merge only when event, venue, date and time agree. Preserve all sources and separate repeat performances. Process cancellations and postponements before calendar assignment. Treat doors opening and the start time as separate fields.

**Release criterion.** Every published row needs a working citation, a checked parish and edition, and a matching original passage. Document exceptions such as an earlier Christmas announcement explicitly. Keep unresolved material out of media exports. Retest the live reader, PDF, OCR, weekly page and broadcast copy after deployment. This review does not certify every line, all prior fixes, the entire codebase or the security of the deployment.
