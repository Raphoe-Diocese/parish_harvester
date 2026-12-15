# Missing newsletters, 13/12/2026 vs 06/12/2026 (diagnosis only)

Written 15/12/2026. Nothing in the repo was changed except this folder. Per-parish rows: `parishes.csv` (257 rows: every lost, gained and newly skipped parish, plus parishes the site shows as holding or older while the harvest says downloaded).

## Short answer

* Frank is right that fewer parishes had a real this-week newsletter, but the gap is smaller than the headline and **no single switch-off caused it**. Like-for-like on the same weekday (Monday evening, `564f2350` on 07/12 17:31 and `8808ce37` on 14/12 20:39): **504 unique parishes downloaded on 06/12 vs 499 on 13/12, a net drop of 5**. The report line says 505 because one parish is listed twice. 74 parishes were gained and 79 lost.
* **The bigger gap is later in the week.** The 06/12 count kept climbing after the Monday snapshot, to 526 on 08/12 01:43, then 534–535 by 09/12 (Bulletins/report.txt history). The 13/12 count was 503 on 15/12 12:32. That is about 31 short at the same point in the week. The late pickups added nothing like last week. 29 of the 79 lost parishes (see 1e) are ones where the harvest found last week's file again, i.e. the parish had not posted the new one yet. The Mon–Wed late-pickup crons were then removed (`89bd1b07`, 14/12 21:57).
* **Part of the 06/12 number was false.** At least 16 of the 504 "this week" parishes on 06/12 were not their own newsletter: 9 were wrong files (leaflets, a 2013 photo, Holy Week 2025, a policy document) and 7 were Kerry parishes all given the diocese-wide misfiled `06.12.2026.pdf`. Removing them is correct. The reader never should have had them.
* **The 92 extra "skipped" are mostly right.** 92 net (95 changed to skipped, 3 left skipped): 9 held wrong files, 2 held wrong links, 26 stale or borrowed-date cards, 59 failed parishes where a person checked the site and found no newsletter. I count **about 91 right, 4 uncertain** (text-only newsletters switched off because there is no PDF; counted inside the 59/26). No working PDF source was found switched off.
* **Best count of newsletters wrongly missing on 13/12: 5 probable, 14 uncertain.** Probable: Clones, Dalkey, Allihies, Ballinskelligs, Boyle. Uncertain (a human must open the file): Culmore, Steelstown, Saggart, Drogheda St Mary's, Terenure, Crossmolina, St Patrick's Belfast, the 3 Bray parishes, plus Stamullen, Rathkenny, Merrion Road, Jobstown (switched off as no PDF).
* **parish-scan.yml and recipe-brain-hunt.yml: net small good, no harm found.** They can only switch recipes on, never off. In 01/12–14/12 they changed 4 recipe files in 4 commits. None caused a loss. Midleton (+1, real file dated 13/12) is a clear gain. Details in section 6.

## 1. Parishes with a this-week newsletter on 06/12 and not on 13/12 (79)

Reason counts (one reason each): (a) 9, (b) 10, (c) 17, (d) 2, (e) 29, (f) 12. Total 79. Every row is in the CSV with `change = lost`.

**(a) Recipe switched off or held, 9.** All by `b7a0a3b3` (13/12 12:30, Claude session, "hold 11 links that picked leaflets, flyers, old sheets or a photo", Frank 13/12), except Loughlinstown by `7601d7c2` (12/12, site sweep). Not #737, not parish-scan, not recipe-brain-hunt. All 9 were wrong files published as this week's, so holding them is right:
Ballyhea (Cloyne, bishops' leaflet), Congcross-Theneale (Tuam, Christmas 2025 newsletter), Curry (Achonry, 2013 photo), Eyeries (Kerry, blank placeholder), Fossa (Kerry, old June issue), Glenariffe (Down & Connor, All Saints sheet), Killarney (Kerry, Holy Week 2025), Loughlinstown (Dublin, 2021 social media policy), St Colmcille's (Down & Connor, Holy Week sheet; later downloaded again by 15/12). Each still needs its real source found. These 9 are not a regression.

**(b) Fetch failed, 10.** Clones (Clogher: "Total timeout exceeded", the 13/12 file `Sunday 13th December 2026.pdf` exists), Dalkey (Dublin, section 5), Boyle (Elphin: recipe landed on the diocese card, "directory_html_false_positive"; 06/12 was a real PDF), Crossmolina (Killala: predicted dated URL did not resolve), Beechwood Avenue (Dublin: only the 06/12 issue found), 3 Bray parishes (Dublin: one shared "December-Newsletter-Final.pdf" on 06/12, nothing dated this week on 13/12), St Patrick's Belfast (Down & Connor: WAF-flaky site), Greencastle (Derry: the download was a website error page; recipe now disabled).

**(c) Stale or older file, 17.** The harvest found an older file or a late-dated one: Whitecross (29/11), Carrigtwohill (21/12/2025), Murragh-Templemartin, Ovens-Farran, The Cathedral (Cork), Ardstraw East (22/03), Booterstown (01/12), Ferns (JPG of the 06/12 issue), Shrule (later downloaded), Ballybunion (25/10), Castlegregory and Killorglin (dated 05/12, same file as last week), Clonaslee (6 Dec file), Kildare (later downloaded), Bekan (06/12 post), Dungarvan (30/11), St Joseph/St Benildus/St Mary's. Most are really "(e) not posted yet" with a slightly different date; I kept the split the script gives.

**(d) Held by a guard, 2.** Allihies and Ballinskelligs (Kerry): wrong-copy guard `c45a8a78` (Claude, 08/12) held both because they point at the same file and are not declared `shared_bulletin_with`. On 13/12 the file is `Newsletter-13th-Dec-2026.pdf`, a real 13/12 issue.

**(e) Parish had not posted yet, 29.** Same URL as 06/12 and the printed issue date is still 06/12 at the Monday 20:39 snapshot. Examples: Adamstown, Ballybrack-Killiney, Ballymacwardgurteen, Ballymote, Bonnybrook, Boherbue, Castlepollard, Cloughjordan, Cullyhanna, Derriaghy, Derrygonnelly, Drumcliffe, Dundrum, Eyrecourt, Holy Cross Church (Raphoe), Kilnadeema, Kilnamanagh, Leitrim-Clonfert, Mourne Road, Newbridge, Newtownbutler, Quin, Sandyford and others (full list in the CSV). How I know: identical URL and identical printed date to the previous week in report.json. By 15/12 only 4 of the 79 lost had recovered (Clonegal from this group; Kildare, Shrule and St Colmcille's from others), so these were not just a few hours late. This is the group the removed midweek pickups would have caught.

**(f) Other, 12.** Seven Kerry parishes had a bogus 06/12 (only some of them show as "this week" lost; the rest failed) (diocese-wide `06.12.2026.pdf` filed under many parishes; withheld by `d7a0945e`, 07/12): Adrigole, Ballylongford, Ballymacelligott, Brosna, Glengarriff, Knocknagoshel, Sneem. Plus 5 where the file name says 13/12 but the date check read an older date: Culmore, Steelstown (both identical file sha to 06/12, shared Derry bulletin), Saggart (file `2026-12-Dec-13-News.pdf`, saved sha equals 06/12), Drogheda St Mary's (`a3-bulletin-13.12.2026.pdf`, date read as 13/12/2020), Terenure (file name says 2023). These five are the "uncertain" ones in section 5.

## 2. The 92 extra "skipped"

95 parishes moved to skipped; 3 left it; net 92 (332 to 424). Which commits (all by "Claude" session with Frank's instruction unless noted):

| Commits | Count | What | Verdict |
|---|---|---|---|
| `b7a0a3b3` 13/12 12:30 | 10 (8 held wrong files + 2 stale held links) | wrong file held | right |
| `065d156e` 12/12 | 9 Cashel & Emly cards | stopped borrowing the diocese page's 21/07 date | right |
| `7687263d` 08/12 | 8 Cork & Ross cards | the directory card was being published as the newsletter | right |
| `7601d7c2` 12/12 | 7 Kildare & Leighlin + Loughlinstown | borrowed dates / policy file | right |
| `f3740360`, `400cc517`, `27d41d01` 13/12 | 12 | Artane, Drumcondra, Drumcree, East Wall, Keady, Killucan; Armagh Bessbrook, Coagh, Dromintee, Dundalk St Patrick's, Eglish, Lordship | right (newest bulletin months/years old, each checked and dated in the recipe reason) |
| "Recipe: x — B" 13/12 22:06 – 14/12 07:19 | about 45 | no recent newsletter online (Dublin, Galway, Meath, Waterford...) | 41 right, 4 uncertain |
| other single commits | 4 | caragh duplicate card (`c72c5465`), Saval, Stamullen (`b261c335`, Frankytyrone 09/12), Donaghmore Armagh | right (Stamullen uncertain) |

Totals: **right 91, uncertain 4, wrong 0 proven.** The 4 uncertain are working text-only sources switched off because there is no PDF: Stamullen (weekly HTML newsletters), Rathkenny, Merrion Road (weekly notices on the homepage), Jobstown (news posts only; probably right). None of the 95 was switched off by #737, parish-scan or recipe-brain-hunt. #737 (`ff4cd41f`/`a345b978`, merged 14/12 18:36) only restored recipes. 59 of the 95 were already failing on 06/12 so no newsletter was lost by switching them off.

## 3. Gained on 13/12 (74) and the net

Gained 74: 44 were stale on 06/12 and on time on 13/12, 29 failed on 06/12, 1 was skipped (Midleton came in via parish-scan). 33 of the 74 have a recipe commit between the snapshots (Frank's 14/12 "A" fixes, the 13/12 pilot, identity reviews); 41 simply published on time (28 stale-then-fresh, 13 failed-then-fresh with no recipe change). **Net 504 − 79 + 74 = 499** (report line says 505 − 6 because of one duplicate row).

## 4. Gap between 499 downloaded and 470 "this week" on the site

The scoreboard (`scoreboard/live-2026-12-15_0919.json`) lists holding and older-notice parishes by display name only, so I matched by diocese and name. **25 of the 29 are identified.** Downloaded in the 13/12 report but shown as holding or older: Ballyvaughan/Fanore, Buncrana, Culdaff, Drumquin, Fahan, Lavey, Maghera (Derry parishes), Castleconnell, Clonard, Dollymount, Dromod/Waterville, Dromore (Clogher), Dromtariffe, Edenderry, Emly, Glenamaddy-Williamstown, Kilgarvan, Killeeshil, Kilmichael, Kilmore-and-Killyleagh, Kincasslagh, Narraghmore, Star of the Sea (Magilligan), St Mary's Creggan, Sutton. 11 of these are the scoreboard's "older notice" list (a kept older issue, e.g. Christmas times), the rest are held by the publication guard (`publication_exceptions.json` or the "Following edition" check, e.g. Sutton). **4 not identified**: all in Down & Connor (42 downloaded vs 38 on site). This comparison uses the 13/12 snapshot against the site as built before the 15/12 runs, so it is approximate.

## 5. Best count of newsletters wrongly missing on 13/12

**5 probable** (working source, we failed or held it):

| Parish (diocese) | Evidence | Smallest safe fix |
|---|---|---|
| Clones (Clogher) | 13/12 file exists: `clonesparish.com/uploads/downloads/Sunday 13th December 2026.pdf`; harvest "Total timeout exceeded"; Frank's 14/12 fix `2787704` (raise timeouts) was reverted by #737 | re-apply `2787704`, one test harvest |
| Dalkey (Dublin) | `dalkey.pdf` downloaded in 3 of 5 tests on 14/12 07:18–07:26 with the new recipe; #737 restored the failing original | re-apply `da95944` + `ef814a9`, retest |
| Allihies, Ballinskelligs (Kerry) | real `Newsletter-13th-Dec-2026.pdf`; wrong-copy guard `c45a8a78` held both | alias: declare `shared_bulletin_with` after a person confirms they share one bulletin |
| Boyle (Elphin) | 06/12 had a real Elphin PDF, 13/12 recipe lands on the diocese card | fix recipe |

**14 uncertain**, need someone to open the file: Culmore, Steelstown, Saggart, Drogheda St Mary's, Terenure, Crossmolina, St Patrick's Belfast, Beechwood Avenue (printed issue 06/12, probably not published), Bray ×3 (one monthly joint newsletter), Stamullen, Rathkenny, Merrion Road (text-only). Fix for each in the CSV `smallest_safe_fix` column. Not counted as wrong: the 29 "(e) not posted yet" (nothing existed to download); a later pickup would recover some.

**Not found:** any mass switch-off of working PDF recipes. #737 is a small reverter (14 recipes) and cost at most Clones, Dalkey and perhaps Bekan.

## 6. parish-scan.yml and recipe-brain-hunt.yml, 01/12–14/12

Both only turn a skipped recipe **on** after proving a dated file; neither writes `skip`. So neither can be behind the 92 extra skipped. Their recipe commits in the window:

* `15bea067` recipe-brain 03/12 03:56: un-skipped Achonry `cloghanbanagherparish`, a duplicate of an Ardagh parish. Claude re-skipped it at 12:01 (`74668d19`).
* `f522fa92` parish-scan 06/12 05:44: un-skipped the same duplicate again (re-skipped 18:04, `c5992036`) and un-skipped Waterford Sacred Heart. Sacred Heart downloaded on both weeks, but on 13/12 the recorded URL is the site home page with no bulletin date, so please check it is not a wrong capture. (Related: `publication_exceptions.json` already withholds Cork and Galway "sacred-heart" copies from that same host.)
* `b0b545bc` parish-scan 13/12 05:46: un-skipped **Midleton** (Cloyne), proved `13th-December-updated.pdf`, downloaded on 13/12 (failed on 06/12). Clear gain.

The other scan commits in the window only moved the recipe-brain cursor or `site_patterns.json`. **Net good: +1 certain (Midleton), Sacred Heart neutral or unproven, the duplicate un-skip had no effect on any count (no status row exists for that key).** Net harm found: none. One thing to check: the current tree shows `cloghanbanagherparish` active again after #710 moved recipes on 11/12; I did not chase why. Evidence: the harvest has one row, `cloghanbanagher`, downloaded both weeks. My view: safe to switch both back on; the duplicate guard `c5992036` is already in.

## What failed or is uncertain in this audit

* Parish pages and PDFs were not re-fetched; "(e) parish had not posted" rests on identical URL and printed date, not a live check. The PDF text of Culmore, Steelstown, Saggart was not read (no PDF text tool in this runner).
* The 4 Down & Connor gap parishes are unidentified; the scoreboard has no per-parish list.
* The scoreboard branch file is read-only evidence from 15/12 09:19; the 13/12 snapshot is a Monday-evening state, not the final state.
* Recipe-fix proof for Clones and Dalkey relies on test-harvest lines in `Bulletins/report.txt` history, not on opening the PDFs.

## Needs a human

1. Open the 5 "file named for 13/12 but read as older" PDFs (Culmore, Steelstown, Saggart, Drogheda, Terenure).
2. Confirm Allihies and Ballinskelligs share one Kerry bulletin.
3. Decide whether to re-apply the Clones and Dalkey fixes (needs a new proof run).
4. Decide whether the removed Mon–Wed late pickups should return: 29 parishes were simply a few days late.
