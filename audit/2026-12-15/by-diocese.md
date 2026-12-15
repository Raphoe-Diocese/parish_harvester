# Second opinion by diocese: live-site audit, 15/12/2026

Scope: 1286 parish pages on parishpress.ie, of which 476 link a published PDF. Each PDF's rule audit was joined to Haiku's read of its page 1 (custom_id joins: 476 of 476 matched; 0 Haiku lines had no audit row). Files are in the classes below; full details are in `final.csv` in this folder.

Dates are DD/MM/YYYY. Wrong parish, old or next week, and not-a-newsletter below are the BOTH and HAIKU_ONLY files, meaning the rules and/or Haiku say the file is wrong, and Haiku's confidence is at least 0.7 (BOTH) or 0.8 (HAIKU_ONLY).

## Class counts (published PDFs)

| Class | Files | Meaning |
|---|---|---|
| BOTH | 3 | rules flag and Haiku agrees it is wrong (confidence 0.7+) |
| HAIKU_ONLY | 2 | Haiku says wrong at 0.8+; rules did not flag it |
| RULES_ONLY | 14 | rules flag, but Haiku says yes to all three at 0.8+ (probably rule false alarms) |
| UNSURE | 291 | either side unsure or low confidence, or Haiku could not read the file |
| CLEAN | 166 | no flag on either side |

## Table by diocese

| Diocese | Parish pages | This week | Holding | Older issue | Undated | Published PDFs | Wrong parish, old/next week or not a newsletter (BOTH + HAIKU_ONLY) | Garbled text | Christmas/events mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| achonry | 22 | 13 | 6 | 1 | 2 | 13 | 0 | 0 | 1 |
| ardagh-and-clonmacnoise | 37 | 14 | 22 | 1 | 0 | 14 | 0 | 0 | 3 |
| armagh | 59 | 20 | 33 | 6 | 0 | 21 | 0 | 0 | 9 |
| cashel-and-emly | 46 | 4 | 41 | 1 | 0 | 4 | 0 | 0 | 1 |
| clogher | 35 | 16 | 16 | 3 | 0 | 16 | 0 | 0 | 5 |
| clonfert | 23 | 8 | 7 | 8 | 0 | 8 | 0 | 0 | 1 |
| cloyne | 44 | 7 | 33 | 4 | 0 | 7 | 0 | 0 | 0 |
| cork-and-ross | 59 | 26 | 10 | 23 | 0 | 27 | 0 | 0 | 6 |
| derry | 54 | 32 | 17 | 5 | 0 | 33 | 0 | 0 | 3 |
| down-and-connor | 77 | 38 | 29 | 8 | 2 | 38 | 1 | 0 | 6 |
| dromore | 20 | 12 | 6 | 2 | 0 | 12 | 0 | 1 | 0 |
| dublin | 189 | 70 | 90 | 28 | 1 | 72 | 1 | 2 | 9 |
| elphin | 38 | 6 | 29 | 3 | 0 | 6 | 0 | 0 | 1 |
| ferns | 49 | 9 | 37 | 3 | 0 | 10 | 0 | 0 | 3 |
| galway-kilmacduagh-and-kilfenora | 36 | 10 | 23 | 3 | 0 | 10 | 0 | 0 | 1 |
| kerry | 53 | 34 | 7 | 12 | 0 | 37 | 0 | 0 | 11 |
| kildare-and-leighlin | 52 | 22 | 27 | 3 | 0 | 22 | 0 | 0 | 5 |
| killala | 22 | 2 | 18 | 1 | 1 | 2 | 0 | 0 | 1 |
| killaloe | 51 | 21 | 27 | 3 | 0 | 22 | 0 | 0 | 6 |
| kilmore | 36 | 7 | 25 | 4 | 0 | 7 | 0 | 0 | 3 |
| limerick | 56 | 8 | 47 | 1 | 0 | 8 | 0 | 0 | 2 |
| meath | 66 | 28 | 8 | 29 | 1 | 28 | 1 | 1 | 6 |
| ossory | 40 | 14 | 26 | 0 | 0 | 14 | 0 | 0 | 3 |
| raphoe | 30 | 21 | 7 | 2 | 0 | 22 | 0 | 0 | 7 |
| tuam | 50 | 17 | 31 | 2 | 0 | 17 | 1 | 0 | 6 |
| waterford-and-lismore | 42 | 6 | 33 | 3 | 0 | 6 | 1 | 0 | 8 |
| **All** | 1286 | 465 | 655 | 159 | 7 | 476 | 5 | 4 | 107 |

Older issue includes the 10 pages marked older_no_banner. Christmas/events counts every problem row on the Christmas and events pages for that diocese (rules only, no second opinion).

## The 15 worst cases

Only 5 files are BOTH or HAIKU_ONLY, so this list is drawn from all 69 files with a rule flag or a Haiku 'no'. Order: wrong parish first, then an old issue shown as this week, then non-newsletters; within each group, BOTH, then HAIKU_ONLY, then UNSURE, then RULES_ONLY, and highest Haiku confidence first.

1. **Kilbride and Barndarrig** (dublin, BOTH), group: Wrong parish
   - Rule codes: ID_SUSPECT;DUP_FILE
   - Class: BOTH (rules: ID_SUSPECT; Haiku no at 0.90)
   - Rule evidence: another parish in masthead: 'wicklow' (wicklow); own name only in body; masthead: PARISH NEWSLETTER Wicklow & Rathnew RCN 20016166 Third Sunday of Advent - Year B 13th Dece | same file/first page as dublin/wicklow
   - Haiku: The masthead names Wicklow & Rathnew, not Kilbride and Barndarrig, though it is a parish newsletter dated the target Sunday.
   - Haiku date_text: "13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.90
   - Page: https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.html; PDF: https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.pdf
2. **Cummer & Kilmoylan** (tuam, HAIKU_ONLY), group: Wrong parish
   - Rule codes: none
   - Class: HAIKU_ONLY (Haiku no at 0.90; rules raised no family flag)
   - Rule evidence: none
   - Haiku: The masthead names Corofin & Belclare, not Cummer & Kilmoylan, though it is a weekly parish newsletter dated to the target Sunday.
   - Haiku date_text: "Third Sunday of Advent - 13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.90
   - Page: https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.html; PDF: https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.pdf
3. **City Quay** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT;TEXT_NEAR_EMPTY
   - Class: UNSURE (rules: ID_SUSPECT; Haiku unsure; Haiku low confidence 0.40)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Newsletter ~ 3rd Sunday of Advent 13th December 2026 | text: 2 lines, 27 chars
   - Haiku: The text is titled as a newsletter for the Third Sunday of Advent, 13th December 2026, but no parish name appears in the excerpt, so the parish match cannot be confirmed.
   - Haiku date_text: "13th December 2026"; printed date (Haiku): 13/12/2026; confidence 0.40
   - Page: https://www.parishpress.ie/parishes/dublin/cityquay.html; PDF: https://www.parishpress.ie/parishes/dublin/cityquay.pdf
4. **Donnycarney** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (rules: ID_SUSPECT; Haiku unsure; Haiku low confidence 0.30)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Family Offering Envelopes. Our new Family Offering Boxes are available from the back of th
   - Haiku: Text has Mass times, notices and Advent hymns but no masthead naming Donnycarney and no printed date, so the parish and target week cannot be confirmed.
   - Haiku date_text: ""; printed date (Haiku): n/a; confidence 0.30
   - Page: https://www.parishpress.ie/parishes/dublin/donnycarney.html; PDF: https://www.parishpress.ie/parishes/dublin/donnycarney.pdf
5. **Clonduff (Hilltown)** (dromore, UNSURE), group: Wrong parish
   - Rule codes: UNDATED;ID_SUSPECT;NOT_NEWSLETTER;TEXT_GARBLED
   - Class: UNSURE (rules: ID_SUSPECT, NOT_NEWSLETTER; Haiku unsure; Haiku low confidence 0.05)
   - Rule evidence: no printed date found in the PDF | own parish/town/church name not found anywhere; masthead: v', &, lr.l v1 z E (J l-v, E !I lrJ E L) .; 6 (o (,{,o (n 3gl =o (J5 C {Joa o c J an 91 lr | unclear: 1257 words, none of newsletter/mass/sunday/readings | text: 854 lines, 2924 chars; only 4% common words
   - Haiku: The extracted text is unreadable symbol noise with no legible parish name, date, or Mass content to verify against Clonduff (Hilltown) or the target week.
   - Haiku date_text: ""; printed date (Haiku): n/a; confidence 0.05
   - Page: https://www.parishpress.ie/parishes/dromore/clonduff.html; PDF: https://www.parishpress.ie/parishes/dromore/clonduff.pdf
6. **Coalisland (Ballyclog & Donaghenry)** (armagh, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: another parish in masthead: 'dungannon' (dungannon); own name only in body; masthead: For those Parishioners who wish to talk or consult. I will always be available a half hour
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/armagh/coalisland.html; PDF: https://www.parishpress.ie/parishes/armagh/coalisland.pdf
7. **Killeeshil** (armagh, UNSURE), group: Wrong parish
   - Rule codes: OLD_NO_BANNER;ID_SUSPECT;OLD_IN_MEGA
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT, OLD_IN_MEGA, OLD_NO_BANNER)
   - Rule evidence: title shows 06/12/2026, no banner: Killeeshil Parish Newsletter – 06/12/2026 | Armagh | Parish Press | printed 06/12/2026 (printed): L E E S H I L P A R I S H Second Sunday of Advent 6th December 2026 Fr Pat Hannigan PP Tel: 028 8776 1211 INTE | another parish in masthead: 'tullyallen' (mellifont); own name only in body; masthead: St Joseph’s Church, Ackinduff & Church of the Assumption, Tullyallen & St Patrick’s Church | state older_no_banner but listed in collated PDF p.39-40
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/armagh/killeeshil.html; PDF: https://www.parishpress.ie/parishes/armagh/killeeshil.pdf
8. **Doon** (cashel-and-emly, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: another parish in masthead: 'pallasgreen' (pallasgreentemplebraden); own name only in body; masthead: Anniversaries Saturday 12th December 6.30 Brendan o Connell 1 Hillview Grove anniversary a
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/cashel_and_emly/doon.html; PDF: https://www.parishpress.ie/parishes/cashel_and_emly/doon.pdf
9. **Taughmaconnell (Moore)** (clonfert, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Christmas Time in Our Parish Third Sunday of Advent~Gaudete Sunday Sun 13th 11am Mrs. Kath
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/clonfert/taughmaconnell.html; PDF: https://www.parishpress.ie/parishes/clonfert/taughmaconnell.pdf
10. **Glounthaune** (cork-and-ross, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT;DUP_FILE
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: another parish in masthead: 'carraig na bhfear' (carraignabhfear); own name only in body; masthead: Live Streaming in Progress. Anyone approaching the Sanctuary should be aware they may be s | same file/first page as cork_and_ross/carraignabhfear
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/cork_and_ross/glounthaune.html; PDF: https://www.parishpress.ie/parishes/cork_and_ross/glounthaune.pdf
11. **Greenlough** (derry, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: another parish in masthead: 'bellaghy' (bellaghyparish); own name only in body; masthead: Deaths: We offer our sympathy to the family and friends of Enda Quinn, Ballynease, Mary Mc
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/derry/greenlough.html; PDF: https://www.parishpress.ie/parishes/derry/greenlough.pdf
12. **Aghagallon and Ballinderry** (down-and-connor, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: WEEKLY BULLETIN 13th December 2026 Gaudete Sunday Weekly Collection £1,045.00 Online £633.
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/down_and_connor/aghagallonandballinderryparish.html; PDF: https://www.parishpress.ie/parishes/down_and_connor/aghagallonandballinderryparish.pdf
13. **St Patrick's Loughguile** (down-and-connor, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: TUESDAY’S CHILD - FOLLOWING YONDER STAR CHRISTMAS APPEAL 2026 For children exhausted by wa
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.html; PDF: https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.pdf
14. **Ballyfermot** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Concordat cum originali: + Eamon Martin Archbishop of Armagh. Commentary by Fr. Derek Ryan
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.html; PDF: https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.pdf
15. **Ballymun St Pappin’s** (dublin, UNSURE), group: Wrong parish
   - Rule codes: ID_SUSPECT
   - Class: UNSURE (Haiku text unparsed or missing; rule flags: ID_SUSPECT)
   - Rule evidence: own parish/town/church name not found anywhere; masthead: Parish Newsletter New Roof on Holy Spirit Church St. Pappin's Parish Goes Solar More St. P
   - Haiku: no usable verdict (empty or cut off)
   - Page: https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.html; PDF: https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.pdf

## Every BOTH and HAIKU_ONLY file

- **BOTH** dublin / kilbrideandbarndarrig (Kilbride and Barndarrig): rules [ID_SUSPECT;DUP_FILE]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.90); date_text "13th December 2026"; The masthead names Wicklow & Rathnew, not Kilbride and Barndarrig, though it is a parish newsletter dated the target Sunday.; https://www.parishpress.ie/parishes/dublin/kilbrideandbarndarrig.html
- **BOTH** meath / ratoath (Ratoath): rules [UNDATED;NOT_NEWSLETTER]; Haiku parish=yes, this week=unsure, newsletter=no (conf 0.80); date_text ""; This is a donation appeal with bank details and no Mass times, notices or readings, and it carries no date tying it to the target week.; https://www.parishpress.ie/parishes/meath/ratoath.html
- **BOTH** waterford-and-lismore / sacredheart (Sacred Heart): rules [UNDATED;NOT_NEWSLETTER]; Haiku parish=yes, this week=unsure, newsletter=no (conf 0.80); date_text ""; This is a website welcome page and mission statement with no date, Mass times, or notices, so it is not a weekly newsletter.; https://www.parishpress.ie/parishes/waterford_and_lismore/sacredheart.html
- **HAIKU_ONLY** down-and-connor / antrimparish (Antrim): rules [none]; Haiku parish=yes, this week=no, newsletter=yes (conf 0.95); date_text "2nd APRIL 2017 – 5th SUNDAY OF LENT"; A parish newsletter for Antrim with Mass times and intentions, but it is dated 2 April 2017, nine years before the target week of 13/12/2026.; https://www.parishpress.ie/parishes/down_and_connor/antrimparish.html
- **HAIKU_ONLY** tuam / cummerkilmoylan (Cummer & Kilmoylan): rules [none]; Haiku parish=no, this week=yes, newsletter=yes (conf 0.90); date_text "Third Sunday of Advent - 13th December 2026"; The masthead names Corofin & Belclare, not Cummer & Kilmoylan, though it is a weekly parish newsletter dated to the target Sunday.; https://www.parishpress.ie/parishes/tuam/cummerkilmoylan.html

## RULES_ONLY: 14 files (probably rule false alarms)

Rules flagged these, but Haiku says the parish, week and newsletter are all right at 0.8 or more. Examples:

- armagh / cookstown (Cookstown (Desertcreight & Derryloran)): rules [WRONG_WEEK_AHEAD]; Haiku date_text "Sunday 13th December 2026 – Third Sunday in Advent"; Parish newsletter for the named Cookstown group, dated Sunday 13 December 2026 with Mass intentions and notices.; https://www.parishpress.ie/parishes/armagh/cookstown.html
- down-and-connor / ballyclareballygowan (Ballyclare and Ballygowan): rules [NOT_NEWSLETTER]; Haiku date_text "13 December 2026"; Parish masthead with 13 December 2026 date, Mass times, offertory and baptism notices, matching the target Sunday week.; https://www.parishpress.ie/parishes/down_and_connor/ballyclareballygowan.html
- down-and-connor / saintannesparish (Saint Annes): rules [NOT_NEWSLETTER]; Haiku date_text "Third Sunday of Advent, Gaudete Sunday"; Masthead names St. Anne's Parish, the liturgical name matches Sunday 13/12/2026, and it lists Mass times and a 'We Remember' intentions section.; https://www.parishpress.ie/parishes/down_and_connor/saintannesparish.html
- down-and-connor / stmacnissirandalstown (St MacNissi Randalstown): rules [ID_SUSPECT]; Haiku date_text "12th & 13th DECEMBER 2026"; The masthead names St MacNissi and the weekend of 12-13 December 2026 (Third Sunday of Advent), with Mass times, intentions and parish notices.; https://www.parishpress.ie/parishes/down_and_connor/stmacnissirandalstown.html
- dromore / dromara (Dromara (Drumgooland)): rules [NOT_NEWSLETTER]; Haiku date_text "13th December 2026 – 3rd Sunday of Advent"; Parish masthead for Dromara and Drumgooland with Mass times, anniversaries, and notices dated Sunday 13th December 2026, the target Sunday.; https://www.parishpress.ie/parishes/dromore/dromara.html

## What this audit could not check

- Holding pages (655) and their 'last newsletter found' links: the external files were not read, so holding pages were not judged against the newsletter they link to.
- Parish websites, Google Drive and other outside links were not opened.
- Haiku read only page 1 (first 3,000 characters). Wrong-parish or wrong-week text on later pages of a mega PDF was not seen.
- 55 published PDFs had no extractable text on page 1 (image-only). Haiku's verdict on those is based on nothing, so they are not reliable; none was OCR'd (tesseract absent).
- 226 Haiku verdicts could not be used and went to UNSURE: 99 came back empty, and 127 were cut off mid-JSON (the output stopped part-way through a field, so it is not valid JSON). Of the cut-off ones, 5 already show a 'no' in a visible field; they need a human look: clogher/killanny, dublin/lucan, ossory/thomastown, cork-and-ross/kilmurry, tuam/ballindinekilvine.
- Haiku's verdicts are a second model opinion, not a check against the Sunday's date or the parish's own website. Confidence is what Haiku reported.
- Christmas and events mismatches come from the rules only; no second opinion was taken on those pages.
- Garbled text is the rules' TEXT_* codes only; it was not re-read by Haiku.
- Files with a flag outside the three families (for example ID_SHARED_UNDECLARED, UNDATED, DUP_FILE) were not counted as wrong for classing; they show in the rule codes.
