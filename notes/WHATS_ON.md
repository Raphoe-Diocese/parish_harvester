# "What's on": how it is made (28/12/2026)

Automatic, no list kept by hand. Made again every time the site is built. Raphoe: free, no AI (steps 1 to 4). Every other diocese: a small AI reader first, see below.

1. `scripts/whats_on_notices.py`: about 17 of the 22 newsletters are real PDFs where each notice sits in its own box, so the
   boxes are used as they stand. (The earlier AI tries read the text pages, where the boxes run into each other: that is where the
   mixed-up dates came from.) A scanned newsletter is cut at its headings. What is clearly not an event is taken out. The rest is
   kept word for word; when unsure it goes under "More from the newsletters".
2. `scripts/whats_on_dates.py`: a day is shown only when there is no doubt. Otherwise the card says to read the notice.
3. `scripts/whats_on_cards.py`: headings, one card for an event printed in several newsletters, lotto numbers.
4. `scripts/whats_on_page.py`: how it looks. If anything fails, the usual page is shown and the build goes on.

## Marks against hand readings (answer keys written by helpers who had not seen the method)
Honest first tries on weeks never seen before: 25/10: 90%; 06/09: 90%; 11/10: 96.8% (152 of 157).
Now, all five weeks together: 97.9% (709 of 724), no wrong day or time found. A scan that cannot be read clearly is left out, and the page says so with a link. Check any time, free: `python scripts/whats_on_check.py` (needs the full git history).
Before changing a rule run it, change the rule, run it again: no week may drop.

## Not perfect
- A scanned newsletter (Annagry, Gortahork, Dunfanaghy, Kilbarron) is cut less cleanly than a PDF.
- About one card in six is not really an event (kept because in doubt); most of those are in the last section.

## Every other diocese (since 29/12/2026): a small AI reader points, the code checks
Raphoe's 22 newsletters are tidy; the other 440 or so are not, and every new one is laid out in a way no rule has seen. Rules were
tuned until they found 9 in 10 on newsletters they knew, and then found 7 or 8 in 10 on the next ones (sets E and F below). So a small AI reader does the
finding, and nothing else:

1. `scripts/whats_on_reader.py` cuts the newsletter into its boxes (as for Raphoe) and asks Claude Haiku 5.5 one question: go through every box and
   write "box | name | day as printed | the day it is". A line that only says whom a Mass is for is cut to its day and hour before it is sent; phone numbers and emails are taken out.
2. Nothing it says is shown unless it is printed. The name must stand in the newsletter; a heading holds only printed words. A day is shown only when the printed words
   bear it out: day, date and weekday agree, and the day is not another thing's by where it stands (a column of days, the next day's heading, a deadline). Otherwise the
   card says to read the notice, and the day we did not believe is not shown in its words either. A weekly thing that starts later or is off now and then says so.
3. A second reading only where the free rules saw an activity on a certain day that the reader did not list (about 1 newsletter in 12).
4. Frank's rules hold here too: no support groups, parish or finance committees, draws, rotas or ordinary Masses. No names of the dead or of anyone prayed for, in heading
   or words: `_FIRST` in the script is a list of first names, to tell a person from a place. Out of a week's Mass list only the event's own line is shown.
5. No answer, an empty one, or one with nothing in it that is printed? `scripts/whats_on_gate.py`'s free rules make that parish's cards, as before 29/12. A corrected newsletter
   is read again; until then the old answer is used, and every word and day of it is checked against the print there is now.
6. A card with no day that only repeats its heading is left out.

**It runs by itself**: `.github/workflows/whats-on-reader.yml` after every deploy. It reads only newsletters it has not read, keeps the answers in the
release `whats-on-readings` (not in git; always two copies, so one is good when an upload breaks off), and starts one deploy when there is something new.
**Cost**: about 0.07 cents a newsletter, 30 to 35 cents a week.
**Never more than 50 cents in one week, Monday to Sunday** (Frank's limit, 28/12/2026): before a portion is asked, the most it could cost (0.42 cents each) is set aside and put
away in the release; what it did cost takes its place. So a run that is cut off cannot lead to paying twice, and nothing is asked while the answers cannot be kept.
When the money is used up the log says so and the free rules do the rest. Every run is listed in `api-spend.csv` on `ops-reports`.
Raphoe is not sent through it: the rules alone were proven there, with no wrong day. (Tried 28/12: the reader would add 1 event in 100 there, and a wrong day now and then.)

Marks. Helpers read the newsletters by hand without seeing the method; "first" = the first time that set was ever used:
| Newsletters | Rules alone | With the reader |
|---|---|---|
| F: 23 of 29/11 and 13/12/2026, parishes in no other set | 80% first (114 of 143) | **98.6% first** (141 of 143; the other two were there under another name) |
| E: 24 of 06/12 and 20/12/2026, one from each diocese | 71% first (80 of 112) | **95.5% first** (107 of 112), 98% now |
| D: 25 of 29/11/2026 | 77% first (173 of 225) | 95.5% now |
| C: 24 of 13/12/2026 | 78% first | 97% now |
| A and B: 48 of 27/12/2026 | 81% first (B) | 96% now |
| Raphoe, five weeks (not used on the site) | 98.3% | 98.2% now |
All 247 newsletters: 1,416 of 1,451 events = 97.6%. For most of them the right day is shown (1,307); 66 say "read the notice".
**Wrong days.** This week's 1,350 or so dated cards: a helper checked 373 against the print (every one not plain from its own words, and 120 others) and found 3 wrong; on set F,
all 181 cards read by eye, 1 wrong. All four kinds were mended and have a test. So expect one wrong day now and then, not none.
The marks miss a little on both sides: some "missed" ones are on the page in other words, and support groups and draws are left out on purpose.

**To test**: `scripts/whats_on_exam.py` (its first lines say how). It takes the newsletters out of git's history, so it needs a clone with the whole history. The questions go to
the reader as a batch through the API worker: branch `api/<name>`, `api-brief.md` with `model: claude-haiku-5-5`, `effort: low`, `mode: batch`, `thinking: adaptive`,
`max_output_tokens: 16000`, `input`/`output` a JSONL, and the text of `RULES` in whats_on_reader.py as the body. 224 newsletters cost 18 cents. An empty answer (nothing is on)
makes the worker say "1 request failed": it did not.
A set is an exam only once: after a change made because of it, draw a new one (`new`), have a helper read it by hand (`tests/gold/whats_on_all/RULES.md`), and give Frank the FIRST mark.
Changing `RULES` makes every newsletter new to the reader, so it costs a week's money again.

Mostly missed: events printed only as a picture, things told in two boxes that do not touch, and names that the print has broken up.
A badly scanned page can still show garbled words under a good heading (1 newsletter in 247 of the exams, none in the week of 27/12/2026).

## The PDF reader's version matters
The build uses `pymupdf==2.3` for this page only (deploy step "Add Christmas pages"). With 1.28 two real events of 27/12/2026 were lost. Before changing it, build with both and compare the cards.
