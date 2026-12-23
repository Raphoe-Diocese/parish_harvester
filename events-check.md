# Events check, 23/12/2026 (papers dated 20/12/2026)

**For the owner (five lines)**
1. In 40 randomly picked parish papers I found 61 events a reader could go to from 21/12/2026. Our list shows **5 right, 8 half, 1 wrong, 47 not at all**.
2. Half means the line stops after the first sentence, so the time, the place or what it is goes missing. Wrong means two notices were glued together.
3. The published list (213 entries on 23/12/2026) also has 52 entries that are not events (mostly Mass times for Christmas), 10 repeats of the same event, and 5 that stop in the middle of a sentence.
4. Put right first: (1) show the whole notice, not just its first sentence; (2) read dates written in words ("St Stephen's Day", "Christmas Eve", "this Tuesday") and look further than 6 weeks ahead; (3) stop Mass times and confession services getting into the list, and join repeats of one event.
5. Part of the loss is not a code fault: papers dated 20/12 reached the site on 23/12, so events on 21/12 and 22/12 were already over (8 of the 47).

---

## Details for the builder

### How I worked, and how far to trust it
- Sample: `random.seed(2312)`, parishes with `outcome == "ok"` in `parishes/parish_status.json` (551 of them) that have a text page `docs/parishes/<diocese>/<key>-ocr.html` (the file the events builder reads; same text as the diocese page). First one `random.choice` from each of the 26 dioceses (sorted), then `random.sample` of 14 more. Script: `api-data/sample.py`, list: `api-data/sample40.json`. Note: the checkout's sparse list was broken, so I pulled the files with `git archive HEAD ... | tar -x -C api-data/repo`.
- Reading: the first four parishes (Tourlestrane, Rathowen, Magherafelt, Caherconlish) I read in full. For the other 36 a script (`api-data/show.py`) printed only sentences that have a date, time or event word and dropped Mass-intention, obituary and reading lines. So an event with no date, no time and no event word would not have been seen by me: **47 missed is a floor.** Portlaoise (5,603 paragraphs of memorial adverts) was read only through the same filter. Eleven of the 40 parishes had no event from 21/12 on.
- Live list: I fetched all 25 `https://www.parishpress.ie/events/<diocese>/` pages on 23/12/2026 (213 entries, `api-data/live_events.json`). I then ran the repo's own `event_entries()` on the same data with today = 23/12/2026 and got the same 213 (one text differs only in "&" against "and") plus the 50 notices it holds back. So the "held" reasons below are real, not guessed. Run with today = 21/12/2026 it gives 332 entries: that is how I proved the "past at build" cause.
- Not done: I did not look at the PDFs to see whether OCR dropped words (only where the text itself showed it). Whole-list counts in section 4 are my reading of the 213 lines; the lists are in `events-check.jsonl` (lines starting "(whole list)").

### 1. How the list is made (all in `scripts/enrich_site.py`)
- `main` (line 4496) takes `today = date.today()` and calls `build_events` (4168), which writes `docs/events/<diocese>/index.html`, a `/broadcast/` page, and `docs/events/index.html`. `docs/events/` is **not in git**: it is generated at deploy. The held-back notices go to `events_review.md` beside the site (not public).
- `event_entries` (4000) goes parish by parish (only `outcome == "ok"`, text page found, not withheld, not "same text as other parishes"), then:
  1. `event_items` (3328): split the text into sentences (`_EVENT_SENTENCE_SPLIT` 3134); keep a sentence only if it holds a readable date (`_DATE_DM/MD/NUM/ORD` 3041-3062) **between today and today+42 days** (`EVENT_WINDOW_DAYS` 3032, `_parse_date` 3189) and an event word (`_EV_KEEP` 3102); drop it if a hard word is in it (`_EV_HARD` 3137: funeral, collection, confession, rota, adoration, "Mass" etc.). Sentences with a date but no event word borrow up to 3 sentences before it, or the next one (under 60 chars).
  2. `complete_event_items` (3519): widen to the whole printed sentence, strip phone, email and web address (`_strip_contact` 3170), **drop** if over 300 characters (3580), cancelled/postponed (`_EV_DROP`), unfinished, or a blood clinic not in one bounded block.
  3. `_event_problem` (3802): **hold back** if the text is not one exact quote of the paper (this trips whenever contact details were cut out), starts mid-sentence, names a second upcoming date, or a past date.
  4. `_merge_published_notices` (3765): join same-day notices from different parishes only if their words, clocks and venue agree closely (`_same_published_notice` 3712). `parishes/events_reviewed.json` can replace the automatic result for a parish.
- Reading rules that cut or join: one sentence is the unit; a notice's later sentences (time, price, contact) are only added in a few hard-coded cases in `_event_lines` (3282) and `_line_continues` (3441).

### 2 and 3. The 61 events, verdicts
Totals: SHOWN RIGHT 5, SHOWN HALF 8, SHOWN WRONG 1, MISSED 47. Also 3 entries in these parishes that are no event (2 Mass rows shown for Crossmolina, 1 for Glencolmcille). Each event is one line in `events-check.jsonl`.

SHOWN RIGHT: Roslea (Aisling Centre conference 23/01/2027), Lucan (Ecumenical Reading of the Nativity 24/12/2026), Miltown Malbay (Clonbony GAA quiz 27/12/2026, shown under neighbour Mullagh because both print the same notice), St John's Kilkenny (New Year's Eve Gala Concert 31/12/2026), Drumconrath (Irish dance class 13/01/2027).
SHOWN HALF: Roslea (Smithboro dance 01/01/2027: no doors/dancing times, supper), Tullow (Car and Tractor Run 03/01/2027: no meeting place, times, cause), Miltown Malbay (Tractor Run: no times; 5k Santa Run cut at "starting at 10." so minutes and fee lost), Adare (St Stephen's Day run: the paper's heading is missing in the OCR so "what" is lost), St John's (Wren Day: no time, no place), Clonegal (Active Retirement party: dinner time and how to join missing), Carlingford (Glenmore AC fundraiser: what it is is not said).
SHOWN WRONG: Crossmolina (Addergoole Titanic quiz 28/12/2026 printed with the tail of the sentence before it: "Birmingham & Manchester tickets available at Addergoole Titanic Christmas Quiz Fundraiser...").
Other: Moville is marked ok for week 20/12/2026 but its text is the paper of 13/12/2026 ("Dance tonight, Sunday 13 December"). It gives no events from 21/12, but it is a wrong-week page. Ferns has no `/events/ferns/` page at all; its one event in the sample (Kilmore Quay RNLI quiz 28/12/2026) was held back as "not one exact quote".

### 4. The whole published list (213 entries, 23/12/2026)
| Count | What |
|---|---|
| 52 (24%) | Not an event: 34 Mass or feast lines ("The Nativity of the Lord Saturday 26th December \| 8pm"), 6 confession or penitential services, 12 other (office closed, no lotto draw, hymn text, garbled) |
| 22 | A reader cannot tell **what** the event is (e.g. "Walk on Sat. 2nd January.", "Next Course: Wed. 6th January 2027 at 7.30 pm. in the Committee Room.") |
| 41 | A reader cannot tell **where** (e.g. "Special Christmas Bingo Wednesday 23 December.", "Carol Service Thurs. 24th Dec.") |
| 64 of 161 real events | No time of day printed |
| 52 of 161 | what or where missing (88 if no time is counted too) |
| 5 | End in the middle of a sentence ("...Festival Fundraiser Quiz 30th Dec in The Old"; "...CAROL SINGING in ALDI, Neil T."; "...starting at 10."; "...Continues every Friday night ... & every"; one stops at "under the direction of Captain") |
| 6 | Start in the middle of a sentence ("It will be on sale in the sacristy until Christmas. Christmas Eve...") |
| 8 | Two notices run together (e.g. a bingo line plus a school invitation; "Fundraiser Planning Meeting ... Weekend Masses Borrisokane: 7pm") |
| 10 extra lines in 8 groups | The same event twice or three times on one page (Inishowen Christmas dinner; Derry GOAL Mile Walk; Clonfert Christmas Bumper draw; Dominican College Open Day x3; Drumalis retreat x3; Kilnaspic carol service; Raphoe community dinner; Kiltimagh Nativity text). The same event also appears under two dioceses (Addergoole quiz in Achonry and Killala; Inishowen dinner in Derry and Raphoe). |

### 5. Causes, most frequent first (counts are from the 56 half, wrong or missed events in the sample, then the list)
1. **Beyond 6 weeks: 14.** Pilgrimages, galas, plays in Feb to Sep 2027. Examples: Diocesan Gala Ball 19/02/2027 (Roslea, Ballybay); Ossory Lourdes pilgrimage 14/05/2027. Code: `EVENT_WINDOW_DAYS = 42` (3032), used in `_parse_date` (3189). Fix: 120 days, or no limit for notices that print a full date with a year, and sort the page by date. Risk: a longer, thinner list; old-paper repeats; check the paper is current.
2. **Past by the time of the build: 8.** Papers dated 20/12 were seen on 22/12 (`last_pdf_first_seen` in the status file) and built on 23/12, so 21/12 and 22/12 events (carol services, Progressive 25, the Ecumenical Carol Service at Kinsale) are gone. Code: `_parse_date` 3189, `today` at 4496. With today = 21/12 four of these appear (Clontuskert, Kinsale, Crossmolina, Miltown Malbay); the other four are lost for other reasons too (weekday only, no number date, no event word). Fix: not in the code; publish the same day as the harvest, or rebuild daily. Risk: none to the code.
3. **Event word list: 7.** "Comedies", "Seminars", "Turkey Trot", "Open Evening", "25 Card Game", "Pints, Plots & Proposals" are not in `_EV_KEEP` (3102). Fix: also accept a dated notice that has a clock time plus a place or "all welcome / tickets / in aid of / admission". Risk: more junk (Mass rows) unless the hard-word list (3137) stays.
4. **Date written in words: 6 (+2 weekday only).** "St Stephen's Day" (Drumcliffe swim, Tullow walk, Kilkenny Crib Walk, Glencolmcille walk), "Christmas Eve", "New Year's Day 2027", "this Tuesday", "Monday evening". Code: date regexes 3041-3062 need a number. Fix: map St Stephen's Day/Christmas Eve/Christmas Day/New Year's Day/Epiphany to their dates and "this/next <weekday>" to the day after the paper's date. Risk: "Christmas Eve" is mostly a Mass line, so keep the Mass filter first.
5. **Only the first sentence kept: 5 half (plus 41 where-unclear and 22 what-unclear in the list).** The time, price and place are in the next sentences ("Doors open 8.00pm. Dancing 9.00pm. Supper served.") and are lost. Code: sentence unit in `event_items` (3328) and `complete_event_items` (3519). Fix: when the next sentence(s) have no date of their own and no new heading, and carry a time, a price or a place, add them up to the 300 limit. Risk: swallowing the next unrelated notice (guard: stop at an all-capitals heading, a new date, or a sentence that starts a new subject).
6. **Held back by the exact-quote or length rule: 4** (Kilmore Quay quiz, Gaelscoil fun run, a Galway course list over 300 characters, Lucan coffee mornings "starts mid-sentence"). Code: `_event_problem` 3802, 300 limit 3580, `_strip_contact` 3170. Fix: compare the text after contact removal on both sides; do not hold for a removed phone number. Risk: low.
7. **No date at all: 4** (weekly classes and dances "every Wednesday", "Purcell's Christmas Lights nightly", "Sunday Big Banter bingo" with no Sunday named). Code: `_event_dates` 3229 needs a date. Fix: accept "every <weekday>" as a recurring entry on its next date. Risk: weekly notices crowd the list.
8. **Mass rows shown as events: 34 in the list.** `_EV_KEEP` has `(?:christmas )?nativity(?: play)?` (3102-3110), which matches "The Nativity of the Lord ..." and Mass times; "reconciliation" and "penitential" are also in `_EV_KEEP` (6 entries) though the owner's rule says no confessions. Fix: keep "nativity" only with play/pageant/reading/celebration; drop reconciliation/penitential. Risk: a few real services missed.
9. **Run-together, cut-off and repeated lines: 1 wrong in the sample, 8 run together, 5 cut at the end, 10 repeats in the list.** Cut at the end: a clock like "10.00am" is split at "10." by the sentence splitter (`_SENTENCE_SPLIT` line 72 / 3134). Repeats: `_same_published_notice` (3712) refuses to merge when clocks or wording differ a little (Dominican College x3, Drumalis x3). Fix: do not split after a digit followed by two digits; merge same-day notices with the same venue word and same first three event words. Risk: merging two real sessions on the same day (the code already refuses different clocks; keep that).
10. **Upstream, not our code: 3.** OCR lost the heading (Adare), a date number is missing in the paper (Drumcliffe Bible course "beginning on Jan"), Moville's text is last week's paper.

### The three fixes that would help most
1. **Keep the whole notice (cause 5, plus 6).** Helps the 8 half, the "where/what unclear" lines (63 in the list), and removes most mid-sentence endings. Risk: pulling in the wrong neighbour; test on the 41 where-unclear entries.
2. **Read dates in words and look 120 days ahead (causes 1 and 4).** Would bring back about 22 of the 47 missed events in the sample (14 + 6 + 2). Risk: bigger list and some far-off events printed from old papers; guard with the paper's date.
3. **Keep Mass rows and confessions out, and merge repeats (causes 8 and 9).** Removes about 40 of 213 lines and 10 repeats, so the real events are easier to see. Risk: dropping a real "Nativity pageant" (keep that word pair) and merging two real sessions.
Smaller wins: widen the event words (cause 3, 7 events) and stop holding back for cut-out phone numbers (cause 6, 4 events).

### Files
`events-check.jsonl`: 203 lines. 61 sample verdict lines plus 3 NOT_AN_EVENT and 1 NOTE for the 40 parishes; then 138 whole-list lines marked "(whole list)". Working files (not committed): `api-data/`.
