# Second opinion by diocese: live-site audit, 15/12/2026

Scope: 1286 parish pages on parishpress.ie, of which 476 link a published PDF. Each PDF's rule audit was joined to Haiku's read of its page 1 (custom_id joins: 476 of 476 matched; 0 Haiku lines had no audit row). Files are in the classes below; full details are in `final.csv` in this folder.

Haiku replies: 250 of 476 parsed on the first run. The other 226 were empty (99) or cut off mid-JSON (127); they were re-asked (haiku-second-opinion-retry.jsonl). Retried: 226. Still unusable after the retry: 0 (all 226 retry replies parse). Code fences were stripped before parsing; none of the replies had fences. Merged replies: haiku-second-opinion-merged.jsonl.

Dates are DD/MM/YYYY. Wrong parish, old or next week, and not-a-newsletter below are the BOTH and HAIKU_ONLY files, meaning the rules and/or Haiku say the file is wrong, and Haiku's confidence is at least 0.7 (BOTH) or 0.8 (HAIKU_ONLY).

## Class counts (published PDFs)

| Class | Files | Meaning |
|---|---|---|
| BOTH | 9 | rules flag and Haiku agrees it is wrong (confidence 0.7+) |
| HAIKU_ONLY | 12 | Haiku says wrong at 0.8+; rules did not flag it |
| RULES_ONLY | 39 | rules flag, but Haiku says yes to all three at 0.8+ (probably rule false alarms) |
| UNSURE | 101 | either side unsure or low confidence, or Haiku could not read the file |
| CLEAN | 315 | no flag on either side |

## Table by diocese

| Diocese | Parish pages | This week | Holding | Older issue | Undated | Published PDFs | Wrong parish, old/next week or not a newsletter (BOTH + HAIKU_ONLY) | Garbled text | Christmas/events mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| achonry | 22 | 13 | 6 | 1 | 2 | 13 | 0 | 0 | 1 |
| ardagh-and-clonmacnoise | 37 | 14 | 22 | 1 | 0 | 14 | 1 | 0 | 3 |
| armagh | 59 | 20 | 33 | 6 | 0 | 21 | 1 | 0 | 9 |
| cashel-and-emly | 46 | 4 | 41 | 1 | 0 | 4 | 0 | 0 | 1 |
| clogher | 35 | 16 | 16 | 3 | 0 | 16 | 1 | 0 | 5 |
| clonfert | 23 | 8 | 7 | 8 | 0 | 8 | 0 | 0 | 1 |
| cloyne | 44 | 7 | 33 | 4 | 0 | 7 | 0 | 0 | 0 |
| cork-and-ross | 59 | 26 | 10 | 23 | 0 | 27 | 1 | 0 | 6 |
| derry | 54 | 32 | 17 | 5 | 0 | 33 | 2 | 0 | 3 |
| down-and-connor | 77 | 38 | 29 | 8 | 2 | 38 | 1 | 0 | 6 |
| dromore | 20 | 12 | 6 | 2 | 0 | 12 | 0 | 1 | 0 |
| dublin | 189 | 70 | 90 | 28 | 1 | 72 | 3 | 2 | 9 |
| elphin | 38 | 6 | 29 | 3 | 0 | 6 | 0 | 0 | 1 |
| ferns | 49 | 9 | 37 | 3 | 0 | 10 | 0 | 0 | 3 |
| galway-kilmacduagh-and-kilfenora | 36 | 10 | 23 | 3 | 0 | 10 | 0 | 0 | 1 |
| kerry | 53 | 34 | 7 | 12 | 0 | 37 | 0 | 0 | 11 |
| kildare-and-leighlin | 52 | 22 | 27 | 3 | 0 | 22 | 0 | 0 | 5 |
| killala | 22 | 2 | 18 | 1 | 1 | 2 | 1 | 0 | 1 |
| killaloe | 51 | 21 | 27 | 3 | 0 | 22 | 1 | 0 | 6 |
| kilmore | 36 | 7 | 25 | 4 | 0 | 7 | 0 | 0 | 3 |
| limerick | 56 | 8 | 47 | 1 | 0 | 8 | 0 | 0 | 2 |
| meath | 66 | 28 | 8 | 29 | 1 | 28 | 1 | 1 | 6 |
| ossory | 40 | 14 | 26 | 0 | 0 | 14 | 2 | 0 | 3 |
| raphoe | 30 | 21 | 7 | 2 | 0 | 22 | 1 | 0 | 7 |
| tuam | 50 | 17 | 31 | 2 | 0 | 17 | 4 | 0 | 6 |
| waterford-and-lismore | 42 | 6 | 33 | 3 | 0 | 6 | 1 | 0 | 8 |
| **All** | 1286 | 465 | 655 | 159 | 7 | 476 | 21 | 4 | 107 |

Older issue includes the 10 pages marked older_no_banner. Christmas/events counts every problem row on the Christmas and events pages for that diocese (rules only, no second opinion).

## The 15 worst cases

Only 21 files are BOTH or HAIKU_ONLY, so this list is drawn from all 85 files with a rule flag or a Haiku 'no'. Order: wrong parish first, then an old issue shown as this week, then non-newsletters; within each group, BOTH, then HAIKU_ONLY, then UNSURE, then RULES_ONLY, and highest Haiku confidence first.

1. **Killeeshil** (armagh, BOTH), group: Wrong parish
   - Rule codes: ID_SUSPECT;OLD_IN_MEGA;OLD_NO_BANNER
   - Class: BOTH (rules: ID_SUSPECT;OLD_IN_MEGA;OLD_NO_BANNER; Haiku this week=no at 0.93)
   - Rule evidence: title shows 06/12/2026, no banner: Killeeshil Parish Newsletter – 06/12/2026 | Armagh | Parish Press | printed 06/12/2026 (printed): L E E S H I L P A R I S H Second Sunday of Advent 6th December 2026 Fr Pat Hannigan PP Tel: 028 8776 1211 INTE | another parish in masthead: 'tullyallen' (mellifont); own name only in body; masthead: St Joseph’s Church, Ackinduff & Church of the Assumption, Tullyalle
   - Haiku: This is the Killeeshil parish newsletter for the Second Sunday of Advent (6 December), one week before the target week of 13 December.
   - Haiku date_text: "Second Sunday of Advent, 6th December 2026"; printed date (Haiku): 06/12/2026; confidence 0.93
   - Page: https://www.parishpress.ie/parishes/armagh/killeeshil.html; PDF: https://www.parishpress.ie/parishes/armagh/killeeshil.pdf
2. **Kilbride and Barndarrig** (dublin, BOTH), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: BOTH (rules: ID_SUSPECT; Haiku parish=no at 0.90)
   - Rule evidence: another parish in masthead: 'wicklow' (wicklow); own name only in body; masthead: PARISH NEWSLETTER Wicklow & Rathnew RCN 20016166 Third Sunday of Advent - Year B 13th Dece | same file/first page as dublin/wicklow
   - Haiku: The masthead names Wicklow & Rathnew, not Kilbride and Barndarrig, though it is a parish newsletter dated the target Sunday.
   - Haiku date_text: "13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.90
   - Page: https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.html; PDF: https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.pdf
3. **An Cheathrú Rua** (tuam, BOTH), group: Wrong parish
   - Rule codes: NOT_NEWSLETTER
   - Class: BOTH (rules: NOT_NEWSLETTER; Haiku parish=no at 0.90)
   - Rule evidence: unclear: 1423 words, none of newsletter/mass/sunday/readings
   - Haiku: Masthead names Paróiste an Chillín, Gharumna & Leitir Mealláin, not An Cheathrú Rua, though it is a Mass-times newsletter dated the target Sunday; it is a group parish covering An Cheathrú Rua churches only in the sense of Mass listings.
   - Haiku date_text: "AN TRÍÚ DOMHNACH DEN AIDBHINT 13ú Nollaig 2026"; printed date (Haiku): 13/12/2026; confidence 0.90
   - Page: https://www.parishpress.ie/parishes/tuam/ancheathruarua.html; PDF: https://www.parishpress.ie/parishes/tuam/ancheathruarua.pdf
4. **Cummer & Kilmoylan** (tuam, HAIKU_ONLY), group: Wrong parish
   - Rule codes: none
   - Class: HAIKU_ONLY (rules: none; Haiku parish=no at 0.90)
   - Rule evidence: none
   - Haiku: The masthead names Corofin & Belclare, not Cummer & Kilmoylan, though it is a weekly parish newsletter dated to the target Sunday.
   - Haiku date_text: "Third Sunday of Advent - 13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.90
   - Page: https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.html; PDF: https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.pdf
5. **Ballinora** (cork-and-ross, HAIKU_ONLY), group: Wrong parish
   - Rule codes: none
   - Class: HAIKU_ONLY (rules: none; Haiku parish=no at 0.80)
   - Rule evidence: none
   - Haiku: The masthead names The Parishioner for Ballincollig Parish, not Ballinora, though the date matches the target Sunday and it is a parish newsletter.
   - Haiku date_text: "Sunday 13-December-2026"; printed date (Haiku): 13/12/2026; confidence 0.80
   - Page: https://www.parishpress.ie/parishes/cork_and_ross/ballinora.html; PDF: https://www.parishpress.ie/parishes/cork_and_ross/ballinora.pdf
6. **Kilmoremoy** (killala, HAIKU_ONLY), group: Wrong parish
   - Rule codes: none
   - Class: HAIKU_ONLY (rules: none; Haiku parish=no at 0.80)
   - Rule evidence: none
   - Haiku: The masthead names Ballina parish, not Kilmoremoy, though the date is the target Sunday and the page is a parish bulletin padded with local advertisements.
   - Haiku date_text: "13th December, 2026 • Third Sunday of Advent • Year B"; printed date (Haiku): 13/12/2026; confidence 0.80
   - Page: https://www.parishpress.ie/parishes/killala/kilmoremoy.html; PDF: https://www.parishpress.ie/parishes/killala/kilmoremoy.pdf
7. **Corcaghan-Threemilehouse (Kilmore & Drumsnatt)** (clogher, UNSURE), group: Wrong parish
   - Rule codes: none
   - Class: UNSURE (rules: none; Haiku parish=no at 0.60)
   - Rule evidence: masthead names own parish AND monaghanrackwallace, tyholland (undeclared joint)
   - Haiku: This is a Kilmore & Drumsnatt parish sheet with Mass intentions dated in the target week, but the named parish does not match the target Corcaghan-Threemilehouse.
   - Haiku date_text: "Sunday 13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.60
   - Page: https://www.parishpress.ie/parishes/clogher/corcaghanthreemilehouse.html; PDF: https://www.parishpress.ie/parishes/clogher/corcaghanthreemilehouse.pdf
8. **Culfeightrin** (down-and-connor, UNSURE), group: Wrong parish
   - Rule codes: none
   - Class: UNSURE (rules: none; Haiku parish=no at 0.60)
   - Rule evidence: none
   - Haiku: A Ballycastle-area parish bulletin dated to the target Sunday, but its masthead names Ramoan and Ballintoy and never mentions Culfeightrin.
   - Haiku date_text: "13 December 2026 - Third Sunday of Advent"; printed date (Haiku): 13/12/2026; confidence 0.60
   - Page: https://www.parishpress.ie/parishes/down_and_connor/culfeightrin.html; PDF: https://www.parishpress.ie/parishes/down_and_connor/culfeightrin.pdf
9. **Tawnawilly** (raphoe, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.60)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Mass Times Intentions for this Week Day St. Agatha’s St. Patrick’s Intention Saturday 12th
   - Haiku: A weekly Mass-times and intentions newsletter dated Sunday 13 December 2026 covering a Donegal Town cluster, but the page never names Tawnawilly, so the parish match is uncertain.
   - Haiku date_text: "Sunday 13th December 2026, Third Sunday of Advent/B"; printed date (Haiku): 13/12/2026; confidence 0.60
   - Page: https://www.parishpress.ie/parishes/raphoe/tawnawillyparish.html; PDF: https://www.parishpress.ie/parishes/raphoe/tawnawillyparish.pdf
10. **Ballymun St Pappin’s** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.50)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Parish Newsletter New Roof on Holy Spirit Church St. Pappin's Parish Goes Solar More St. P
   - Haiku: The text names St. Pappin's Parish and the target Sunday, but it is mainly website news headlines and shows no Mass times, notices or readings, so it is unclear whether it is a weekly newsletter.
   - Haiku date_text: "3rd Sunday of Advent ~ 13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.50
   - Page: https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.html; PDF: https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.pdf
11. **St Patrick's Loughguile** (down-and-connor, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.40)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: TUESDAY’S CHILD - FOLLOWING YONDER STAR CHRISTMAS APPEAL 2026 For children exhausted by wa
   - Haiku: The excerpt has no masthead naming St Patrick's, and no printed issue date; it mentions the parish of Loughguile and upcoming 17 and 19 December events, but also a Diocese of Down and Connor item, so it could be a diocesan or cluster sheet.
   - Haiku date_text: ""; printed date (Haiku): n/a; confidence 0.40
   - Page: https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.html; PDF: https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.pdf
12. **City Quay** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.40)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Newsletter ~ 3rd Sunday of Advent 13th December 2026 | text: 2 lines, 27 chars
   - Haiku: The text is titled as a newsletter for the Third Sunday of Advent, 13th December 2026, but no parish name appears in the excerpt, so the parish match cannot be confirmed.
   - Haiku date_text: "13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.40
   - Page: https://www.parishpress.ie/parishes/dublin/cityquay.html; PDF: https://www.parishpress.ie/parishes/dublin/cityquay.pdf
13. **Glounthaune** (cork-and-ross, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.35)
   - Rule evidence: another parish in masthead: 'carraig na bhfear' (carraignabhfear); own name only in body; masthead: Live Streaming in Progress. Anyone approaching the Sanctuary should be aware they may be s | same file/first page as cork_and_ross/carraignabhfear
   - Haiku: A weekly parish newsletter dated 13 December 2026, but the masthead names Carraig na bhFear rather than Glounthaune, which appears only as a Tuesday Mass time in a Family of Parishes list.
   - Haiku date_text: "Sunday 13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.35
   - Page: https://www.parishpress.ie/parishes/cork_and_ross/glounthaune.html; PDF: https://www.parishpress.ie/parishes/cork_and_ross/glounthaune.pdf
14. **Kiltimagh** (achonry, UNSURE), group: Wrong parish
   - Rule codes: none
   - Class: UNSURE (rules: none; Haiku parish=no at 0.35)
   - Rule evidence: none
   - Haiku: Masthead names Killeadan parish, not Kiltimagh, though the church of the Holy Family in Kiltimagh appears; the Third Sunday of Advent heading places it in the target week but the parish identity is contradictory.
   - Haiku date_text: ""; printed date (Haiku): n/a; confidence 0.35
   - Page: https://www.parishpress.ie/parishes/achonry/kiltimagh.html; PDF: https://www.parishpress.ie/parishes/achonry/kiltimagh.pdf
15. **Ballyfermot** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku yes or unsure on the three fields at 0.30)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Concordat cum originali: + Eamon Martin Archbishop of Armagh. Commentary by Fr. Derek Ryan
   - Haiku: The text is a Mass booklet's liturgical texts and copyright notices with no masthead naming Ballyfermot, so the parish match cannot be confirmed from what is shown.
   - Haiku date_text: "Sunday 13/12/2026 (Third Sunday of Advent, Gaudete readings, from the target-week heading supplied in the file text)"; printed date (Haiku): 13/12/2026; confidence 0.30
   - Page: https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.html; PDF: https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.pdf

## Every BOTH and HAIKU_ONLY file

- **BOTH** armagh / killeeshil (Killeeshil): rules [ID_SUSPECT;OLD_IN_MEGA;OLD_NO_BANNER]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.93); date_text "Second Sunday of Advent, 6th December 2026"; This is the Killeeshil parish newsletter for the Second Sunday of Advent (6 December), one week before the target week of 13 December.; https://www.parishpress.ie/parishes/armagh/killeeshil.html
- **BOTH** dublin / kilbrideandbarndarrig (Kilbride and Barndarrig): rules [ID_SUSPECT]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.90); date_text "13th December 2026"; The masthead names Wicklow & Rathnew, not Kilbride and Barndarrig, though it is a parish newsletter dated the target Sunday.; https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.html
- **BOTH** meath / ratoath (Ratoath): rules [NOT_NEWSLETTER]; Haiku parish=yes, this week=unsure, newsletter=no (conf 0.80); date_text ""; This is a donation appeal with bank details and no Mass times, notices or readings, and it carries no date tying it to the target week.; https://www.parishpress.ie/parishes/meath/ratoath.html
- **BOTH** ossory / thomastown (Thomastown): rules [WRONG_WEEK_OLD]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.80); date_text "17th MARCH 2026"; Parish newsletter for Thomastown with Mass times and notices, but it is dated March 2026 (St Patrick's Day, Easter upcoming), not the week of 13 December 2026.; https://www.parishpress.ie/parishes/ossory/thomastown.html
- **BOTH** raphoe / kincasslagh (Kincasslagh): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.70); date_text "4th – 12th Dec"; Kincasslagh parish newsletter with Mass times, but it covers 4th–12th December, which is the week before the target Sunday 13 December, so it is not in the target week.; https://www.parishpress.ie/parishes/raphoe/kincasslagh.html
- **BOTH** tuam / ancheathruarua (An Cheathrú Rua): rules [NOT_NEWSLETTER]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.90); date_text "AN TRÍÚ DOMHNACH DEN AIDBHINT 13ú Nollaig 2026"; Masthead names Paróiste an Chillín, Gharumna & Leitir Mealláin, not An Cheathrú Rua, though it is a Mass-times newsletter dated the target Sunday; it is a group parish covering An Cheathrú Rua churches only in the sense of Mass listings.; https://www.parishpress.ie/parishes/tuam/ancheathruarua.html
- **BOTH** tuam / ballindinekilvine (Ballindine (Kilvine)): rules [WRONG_WEEK_AHEAD]; Haiku parish=unsure, this week=no, newsletter=no (conf 0.80); date_text "Mon Aug 3rd (fixtures); Christmas party on Sunday December 13th"; The visible text is a local notices page with GAA fixtures for early August and no masthead or Mass times, so it reads as a community notices sheet from summer rather than a parish weekly newsletter for the week of 13 December.; https://www.parishpress.ie/parishes/tuam/ballindinekilvine.html
- **BOTH** tuam / castlebar (Castlebar (Aglish)): rules [NOT_NEWSLETTER]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.80); date_text "Mass intentions for Monday 14th December to Sunday 20th December"; It is a Castlebar parish newsletter, but its Mass intentions run from Monday 14 to Sunday 20 December, the week after the target Sunday 13/12/2026, with no printed issue date.; https://www.parishpress.ie/parishes/tuam/castlebar.html
- **BOTH** waterford-and-lismore / sacredheart (Sacred Heart): rules [NOT_NEWSLETTER]; Haiku parish=yes, this week=unsure, newsletter=no (conf 0.80); date_text ""; This is a website welcome page and mission statement with no date, Mass times, or notices, so it is not a weekly newsletter.; https://www.parishpress.ie/parishes/waterford_and_lismore/sacredheart.html
- **HAIKU_ONLY** ardagh-and-clonmacnoise / aughavas (Cloone): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.85); date_text "NewsleƩer Date: 6th December | Second Sunday of Advent"; Parish newsletter with Mass times and notices, but dated 6th December (Second Sunday of Advent), one week before target Sunday 13/12/2026.; https://www.parishpress.ie/parishes/ardagh/aughavas.html
- **HAIKU_ONLY** clogher / killanny (Killanny): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.90); date_text "Sunday 16th May"; The bulletin is for Killanny's St. Enda's parish but is dated May 2021 (Sunday 16th May, Pentecost 23rd May), not the week of 13/12/2026.; https://www.parishpress.ie/parishes/clogher/killanny.html
- **HAIKU_ONLY** cork-and-ross / ballinora (Ballinora): rules [none]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.80); date_text "Sunday 13-December-2026"; The masthead names The Parishioner for Ballincollig Parish, not Ballinora, though the date matches the target Sunday and it is a parish newsletter.; https://www.parishpress.ie/parishes/cork_and_ross/ballinora.html
- **HAIKU_ONLY** derry / magheraparishderry (Maghera (Derry)): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.90); date_text "today (Sunday) 29 November"; A Maghera parish newsletter whose text says 'today (Sunday) 29 November', two weeks before the target Sunday 13/12/2026.; https://www.parishpress.ie/parishes/derry/magheraparishderry.html
- **HAIKU_ONLY** derry / parishofclaudy (Claudy): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.85); date_text "NEWSLETTER 6/12/26"; A Claudy parish newsletter dated Sunday 6 December 2026, one week before the target week, which says there is no bulletin next weekend (13 December).; https://www.parishpress.ie/parishes/derry/parishofclaudy.html
- **HAIKU_ONLY** down-and-connor / antrimparish (Antrim): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.95); date_text "2nd APRIL 2017 – 5th SUNDAY OF LENT"; A parish newsletter for Antrim with Mass times and intentions, but it is dated 2 April 2017, nine years before the target week of 13/12/2026.; https://www.parishpress.ie/parishes/down_and_connor/antrimparish.html
- **HAIKU_ONLY** dublin / clonskeagh (Clonskeagh): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.90); date_text "Sunday 18th October"; Clonskeagh parish newsletter with Mass intentions, but it is dated Sunday 18th October (29th Sunday in Ordinary Time), not the week of 13 December 2026.; https://www.parishpress.ie/parishes/dublin/clonskeagh.html
- **HAIKU_ONLY** dublin / enniskerry (Enniskerry): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.80); date_text "Sunday December 6th"; A Bray and Enniskerry cluster December newsletter with Mass intentions and notices, but it refers to the event on Sunday 6 December as this afternoon, so it belongs to the week of 6 December, not 13 December.; https://www.parishpress.ie/parishes/dublin/enniskerry.html
- **HAIKU_ONLY** killala / kilmoremoy (Kilmoremoy): rules [none]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.80); date_text "13th December, 2026 • Third Sunday of Advent • Year B"; The masthead names Ballina parish, not Kilmoremoy, though the date is the target Sunday and the page is a parish bulletin padded with local advertisements.; https://www.parishpress.ie/parishes/killala/kilmoremoy.html
- **HAIKU_ONLY** killaloe / nenagh (Nenagh): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.90); date_text "Divine Mercy Sunday 2026; Anniversaries Sat 11 - Sun 19 April; Readers 18-19 April 2026"; Nenagh parish newsletter with Mass times and intentions, but it is for Divine Mercy Sunday in April 2026, not the week of 13 December 2026.; https://www.parishpress.ie/parishes/killaloe/nenagh.html
- **HAIKU_ONLY** ossory / ballyhale (Ballyhale): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.85); date_text "Second Sunday Of Christmas; St. Vincent De Paul collection 'this weekend, January 4th & 5th'"; This is a Ballyhale parish newsletter for the Second Sunday of Christmas, with January 4th and 5th dates, so it is from January 2025, not the Third Sunday of Advent 13/12/2026.; https://www.parishpress.ie/parishes/ossory/ballyhale.html
- **HAIKU_ONLY** tuam / cummerkilmoylan (Cummer & Kilmoylan): rules [none]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.90); date_text "Third Sunday of Advent - 13th December 2026"; The masthead names Corofin & Belclare, not Cummer & Kilmoylan, though it is a weekly parish newsletter dated to the target Sunday.; https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.html

## RULES_ONLY: 39 files (probably rule false alarms)

Rules flagged these, but Haiku says the parish, week and newsletter are all right at 0.8 or more. All of them:

- ardagh-and-clonmacnoise / drumshanbo (Drumshanbo): rules [NOT_NEWSLETTER]; Haiku date_text "Sunday 13th December (Third Sunday of Advent, Gaudete Sunday), Sunday 13/12/2026 referenced in masses and Gaudete reflection"; Parish weekly sheet with Mass times, intentions, altar society and notices for the Gaudete Sunday of the target week.; https://www.parishpress.ie/parishes/ardagh/drumshanbo.html
- ardagh-and-clonmacnoise / newtownforbes (Newtownforbes (Clonguish)): rules [WRONG_WEEK_OLD]; Haiku date_text "6th December2026"; Parish newsletter for St Mary's Clonguish with Mass times and intentions, dated 6 December 2026 and covering Second Sunday of Advent, with Third Sunday of Advent (13 Dec) intentions and 'Next Weekend' rota, so the week of 13/12/2026 is covered.; https://www.parishpress.ie/parishes/ardagh/newtownforbes.html
- armagh / coalisland (Coalisland (Ballyclog & Donaghenry)): rules [ID_SUSPECT]; Haiku date_text "Third Sunday in Advent 13th December 2026"; Parish bulletin for Ballyclog & Donaghenry dated Third Sunday in Advent, 13 December 2026, with parish office, clergy and notices.; https://www.parishpress.ie/parishes/armagh/coalisland.html
- armagh / cookstown (Cookstown (Desertcreight & Derryloran)): rules [WRONG_WEEK_AHEAD]; Haiku date_text "Sunday 13th December 2026 – Third Sunday in Advent"; Parish newsletter for the named Cookstown group, dated Sunday 13 December 2026 with Mass intentions and notices.; https://www.parishpress.ie/parishes/armagh/cookstown.html
- cashel-and-emly / doon (Doon): rules [ID_SUSPECT]; Haiku date_text "Sunday 13th December 11.00; Saturday 12th December 6.30"; A Doon parish weekly sheet with Mass times, anniversaries for Sat 12 and Sun 13 December, and Christmas Mass notices, all in the target week, though no masthead or print date is visible.; https://www.parishpress.ie/parishes/cashel_and_emly/doon.html
- clonfert / taughmaconnell (Taughmaconnell (Moore)): rules [ID_SUSPECT]; Haiku date_text "Third Sunday of Advent~Gaudete Sunday, Sun 13th"; Parish Mass-time newsletter for Taughmaconnell whose first page lists Sunday 13th and the Third Sunday of Advent, Gaudete Sunday, matching the target week.; https://www.parishpress.ie/parishes/clonfert/taughmaconnell.html
- cork-and-ross / ballinlough (Ballinlough): rules [NOT_NEWSLETTER]; Haiku date_text "THIRD SUNDAY OF ADVENT (GAUDETE) 13th December"; Parish weekly sheet for Ballinlough dated Third Sunday of Advent 13 December with Mass times, confessions, notices and deaths list.; https://www.parishpress.ie/parishes/cork_and_ross/ballinlough.html
- cork-and-ross / kilmichael (Kilmichael): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "Mass on Saturday 12th & Sunday, 13th December"; A Kilmichael parish newsletter with a call for items to the parish office, Mass notices for Sat 12 and Sun 13 December, and no printed issue date; the masthead name is not shown, but Kilmichael appears throughout.; https://www.parishpress.ie/parishes/cork_and_ross/kilmichael.html
- derry / greenlough (Greenlough): rules [ID_SUSPECT]; Haiku date_text "Sunday 13 December 2026"; Greenlough diary, Mass times, deaths and anniversaries for the Third Sunday of Advent 13 December 2026, a cluster with Bellaghy and Ballyscullion; the masthead does not print a parish name explicitly.; https://www.parishpress.ie/parishes/derry/greenlough.html
- down-and-connor / aghagallonandballinderryparish (Aghagallon and Ballinderry): rules [ID_SUSPECT]; Haiku date_text "13th December 2026"; Weekly parish bulletin for Aghagallon and Ballinderry dated 13th December 2026 (Gaudete Sunday) with Mass times and notices.; https://www.parishpress.ie/parishes/down_and_connor/aghagallonandballinderryparish.html
- down-and-connor / ballyclareballygowan (Ballyclare and Ballygowan): rules [NOT_NEWSLETTER]; Haiku date_text "13 December 2026"; Parish masthead with 13 December 2026 date, Mass times, offertory and baptism notices, matching the target Sunday week.; https://www.parishpress.ie/parishes/down_and_connor/ballyclareballygowan.html
- down-and-connor / saintannesparish (Saint Annes): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent, Gaudete Sunday"; Masthead names St. Anne's Parish, the liturgical name matches Sunday 13/12/2026, and it lists Mass times and a 'We Remember' intentions section.; https://www.parishpress.ie/parishes/down_and_connor/saintannesparish.html
- down-and-connor / stmacnissirandalstown (St MacNissi Randalstown): rules [ID_SUSPECT]; Haiku date_text "12th & 13th DECEMBER 2026"; The masthead names St MacNissi and the weekend of 12-13 December 2026 (Third Sunday of Advent), with Mass times, intentions and parish notices.; https://www.parishpress.ie/parishes/down_and_connor/stmacnissirandalstown.html
- dromore / dromara (Dromara (Drumgooland)): rules [NOT_NEWSLETTER]; Haiku date_text "13th December 2026 – 3rd Sunday of Advent"; Parish masthead for Dromara and Drumgooland with Mass times, anniversaries, and notices dated Sunday 13th December 2026, the target Sunday.; https://www.parishpress.ie/parishes/dromore/dromara.html
- dromore / dromoreparish (Dromore): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent, 13th December 2026"; Masthead names the Parish of Dromore, is dated Third Sunday of Advent 13th December 2026, and carries Mass times, anniversaries and notices.; https://www.parishpress.ie/parishes/dromore/dromoreparish.html
- dublin / johnstownkilliney (Johnstown): rules [NOT_NEWSLETTER]; Haiku date_text "13 Dec. 2026"; A Johnstown-Killiney partnership bulletin dated 13 Dec. 2026 with Mass, penance service and parish notices, though it is a cluster bulletin with Christmas-focused content.; https://www.parishpress.ie/parishes/dublin/johnstownkilliney.html
- dublin / monkstown (Monkstown): rules [ID_SUSPECT]; Haiku date_text "THIRD SUNDAY OF ADVENT - DECEMBER 12th / 13th 2026"; Monkstown Parish News masthead with Mass times, Third Sunday of Advent notices and intentions dated 12th/13th December 2026, the target week.; https://www.parishpress.ie/parishes/dublin/monkstown.html
- dublin / narraghmore (Narraghmore and Moone): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "3rd Sunday in Advent - 13th December 2026"; Parish bulletin for Narraghmore and Moone dated 13 December 2026 with Mass intentions, times and parish team notices.; https://www.parishpress.ie/parishes/dublin/narraghmore.html
- dublin / swords (Swords): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent – 13th December 2026"; Masthead names the Swords partnership and dates it Third Sunday of Advent, 13 December 2026, with weekend and weekday Mass intentions and parish notices.; https://www.parishpress.ie/parishes/dublin/swords.html
- galway-kilmacduagh-and-kilfenora / anspideal (An Spidéal): rules [NOT_NEWSLETTER]; Haiku date_text "An Triú Domhnach den Aidbhint B, 12ú & 13ú Nollaig 2026"; Irish-language parish weekly sheet for An Spidéal listing Mass times and intentions for 12-13 December 2026, the Third Sunday of Advent.; https://www.parishpress.ie/parishes/galway/anspideal.html
- kerry / baileanfheirtearaigh (Baile an Fheirtearaigh): rules [NOT_NEWSLETTER]; Haiku date_text "Fógraí na Seachtaine 12 - 18 Nollaig 2026"; Masthead names Paróiste an Fheirtéaraigh, covers week 12-18 December 2026 with Mass times, intentions and notices, so it is the parish weekly newsletter for the target Sunday 13 December.; https://www.parishpress.ie/parishes/kerry/baileanfheirtearaigh.html
- kerry / ballydesmond (Ballydesmond): rules [NOT_NEWSLETTER]; Haiku date_text "Masses and Intentions for week beginning Sunday 13th Dec. 2026"; St. Patrick's Ballydesmond weekly sheet with Mass times and intentions for the week beginning Sunday 13 December 2026 (Third Sunday of Advent).; https://www.parishpress.ie/parishes/kerry/ballydesmond.html
- kerry / cahersiveen (Cahersiveen): rules [NOT_NEWSLETTER]; Haiku date_text "13th Dec 2026 Third Sunday of Advent (Gaudete Sunday)"; Parish's own weekly newsletter dated 13 Dec 2026 with Mass times, intentions and notices for the target Sunday.; https://www.parishpress.ie/parishes/kerry/cahersiveen.html
- kerry / dromod (Dromod/Waterville): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "Sanctuary Candle 12th December 2026 - 18th December; Saturday 12th December vigil; Sunday 13th December Masses"; Weekly bulletin for the Dromod/Waterville group covering 12-18 December 2026 with Mass times, intentions, notices and rotas.; https://www.parishpress.ie/parishes/kerry/dromod.html
- kerry / dromtariffe (Dromtariffe): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "Mass times & intentions week beginning 12th December 2026; St Vincent de Paul collection 12th/13th December; Gaudete-style Advent notices"; Dromtariffe parish newsletter with Mass times, intentions and notices for the week beginning 12 December 2026, which contains Sunday 13 December.; https://www.parishpress.ie/parishes/kerry/dromtariffe.html
- kerry / kilgarvan (Kilgarvan): rules [NOT_NEWSLETTER;OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "Saturday 12th December; Sunday the 13th of December 2026"; Parish weekly sheet with Saturday Mass intentions, Advent confessions and notices for the week of Sunday 13 December 2026.; https://www.parishpress.ie/parishes/kerry/kilgarvan.html
- kerry / killeentierna (Killeentierna): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent, Gaudete Sunday, 13th December 2026"; Parish newsletter for Killeentierna with Mass times, notices and intentions, dated Sunday 13 December 2026, which is the target Sunday.; https://www.parishpress.ie/parishes/kerry/killeentierna.html
- kerry / listowel (Listowel): rules [ID_SUSPECT]; Haiku date_text "Sun 13th"; Mass intentions for Sat 12th through Sun 20th in Listowel style with Sun 13th in the target week, plus parish notices, though the masthead is not in the extract.; https://www.parishpress.ie/parishes/kerry/listowel.html
- kerry / tarbert (Tarbert): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent, 13th December 2026"; Masthead names St Mary's Parish Newsletter Tarbert, dated Third Sunday of Advent 13th December 2026 with Mass times and intentions.; https://www.parishpress.ie/parishes/kerry/tarbert.html
- kildare-and-leighlin / baltinglass (Baltinglass): rules [NOT_NEWSLETTER]; Haiku date_text "THIRD SUNDAY OF ADVENT – YEAR B – 13TH DECEMBER 2026"; Baltinglass parish masthead with Mass times, intentions, sick calls and a Gaudete Sunday reflection dated 13 December 2026, the target Sunday.; https://www.parishpress.ie/parishes/kildare_and_leighlin/baltinglass.html
- kildare-and-leighlin / balyna (Balyna): rules [WRONG_WEEK_OLD]; Haiku date_text "3rd Sunday of Advent – Gaudete (Joy) Sunday, 13 th Dec. 2026"; Balyna Parish weekly newsletter with Mass times, notices and Gaudete Sunday dated 13 December 2026, the target Sunday.; https://www.parishpress.ie/parishes/kildare_and_leighlin/balyna.html
- killaloe / castleconnell (Castleconnell and Ahane): rules [OLD_IN_MEGA;OLD_NO_BANNER]; Haiku date_text "Third Sunday of Advent; Mass intentions this week for 13th Dec; next week 19th/20th Dec"; Parish weekly sheet with Mass times and intentions for Sunday 13 December (Third Sunday of Advent), naming Castleconnell and Ahane.; https://www.parishpress.ie/parishes/killaloe/castleconnell.html
- meath / castletowngeoghegan (Castletown-Geoghegan): rules [ID_SUSPECT]; Haiku date_text "Sunday 13 December 2026"; Parish newsletter dated Sunday 13 December 2026 with parish office, weekday Mass-related devotions and notices for Castletown Geoghegan parish.; https://www.parishpress.ie/parishes/meath/castletowngeoghegan.html
- meath / donore (Donore): rules [ID_SUSPECT]; Haiku date_text "13TH DEC 2026"; Parish newsletter for Donore/Rossnaree dated 13 Dec 2026 with Mass intentions, notices and Gaudete Sunday naming, matching the target week.; https://www.parishpress.ie/parishes/meath/donore.html
- meath / kilcloon (Kilcloon): rules [NOT_NEWSLETTER;WRONG_WEEK_AHEAD]; Haiku date_text "13th December2026 – 3rd Sunday of Advent"; Parish weekly sheet for Kilcloon with Mass times, intentions, confession times and notices, dated the 3rd Sunday of Advent 13/12/2026.; https://www.parishpress.ie/parishes/meath/kilcloon.html
- ossory / stjohns (St John's): rules [WRONG_WEEK_AHEAD]; Haiku date_text "Mass Intentions for Week Beginning 14th December 2026"; A St John's parish weekly bulletin with Mass intentions, collections and notices, dated week beginning 14 December 2026, the week after the target Sunday 13 December 2026 (3rd Sunday of Advent).; https://www.parishpress.ie/parishes/ossory/stjohns.html
- raphoe / ardara (Ardara): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent – Week beginning: 13th December 2026"; Weekend Mass times for Ardara and Kilclooney with the week beginning 13 December 2026, though the masthead naming the parish is not in the excerpt.; https://www.parishpress.ie/parishes/raphoe/ardara.html
- tuam / ancnocindreabhn (An Cnoc Indreabhán): rules [ID_SUSPECT;NOT_NEWSLETTER]; Haiku date_text "AN TRÍÚ DOMHNACH DEN AIDBHINT 13ú Nollaig2026"; Masthead names the parish, the Third Sunday of Advent 13 December 2026 is printed, and it lists Mass intentions for the weekend.; https://www.parishpress.ie/parishes/tuam/ancnocindreabhn.html
- tuam / westportaughaval (Westport (Aughaval & Kilmeena)): rules [ID_SUSPECT]; Haiku date_text "Newsletter week beginning Sunday 13th December 2026"; Parish newsletter for Westport covering the week beginning Sunday 13 December 2026 (Gaudete Sunday), with Mass-related notices and carol service details.; https://www.parishpress.ie/parishes/tuam/westportaughaval.html

## What this audit could not check

- Holding pages (655) and their 'last newsletter found' links: the external files were not read, so holding pages were not judged against the newsletter they link to.
- Parish websites, Google Drive and other outside links were not opened.
- Haiku read only page 1 (first 3,000 characters). Wrong-parish or wrong-week text on later pages of a mega PDF was not seen.
- 55 published PDFs had no extractable text on page 1 (image-only). Haiku's verdict on those is based on nothing, so they are not reliable; none was OCR'd (tesseract absent).
- The 226 unusable first-run replies (99 empty, 127 cut off) were all re-asked and all 226 retry replies parsed; 0 are still unusable. 101 files remain UNSURE, mostly because Haiku was unsure or gave confidence under 0.8.
- The five cut-off replies that had a visible 'no' now have retried verdicts: clogher/killanny = HAIKU_ONLY (Haiku parish=yes, this week=no, newsletter=yes, conf 0.90); dublin/lucan = UNSURE (Haiku parish=unsure, this week=yes, newsletter=unsure, conf 0.30); ossory/thomastown = BOTH (Haiku parish=yes, this week=no, newsletter=yes, conf 0.80); cork-and-ross/kilmurry = UNSURE (Haiku parish=no, this week=yes, newsletter=no, conf 0.20); tuam/ballindinekilvine = BOTH (Haiku parish=unsure, this week=no, newsletter=no, conf 0.80).
- Haiku's verdicts are a second model opinion, not a check against the Sunday's date or the parish's own website. Confidence is what Haiku reported.
- Christmas and events mismatches come from the rules only; no second opinion was taken on those pages.
- Garbled text is the rules' TEXT_* codes only; it was not re-read by Haiku.
- Files with a flag outside the families (for example ID_SHARED_UNDECLARED, UNDATED, DUP_FILE) were not counted as wrong for classing; they show in the rule codes. OLD_IN_MEGA and OLD_NO_BANNER count as the old-issue family (they were only ever on UNSURE rows before the retry; kincasslagh and killeeshil are the first parsed ones).
