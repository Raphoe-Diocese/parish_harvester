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
tuned until they found 9 in 10 on newsletters they knew, and then found 7 in 10 on the next ones (set E below). So a small AI reader does the
finding, and nothing else:

1. `scripts/whats_on_reader.py` cuts the newsletter into its boxes (as for Raphoe) and asks Claude Haiku 5.5 one question: go through every box and
   write "box | name | day as printed | the day it is". Names of those prayed for, phone numbers and emails are taken out before it is sent.
2. Nothing it says is shown unless it is printed: the name must stand in the newsletter, and a day is shown only when the printed words bear it
   out (day, date and weekday agree; no other day's heading in between). Otherwise the card says to read the notice. All text on a card is the newsletter's own.
3. A second reading only where the free rules saw an activity on a certain day that the reader did not list (about 1 newsletter in 10).
4. Frank's rules hold here too: no support groups, parish committees, draws, ordinary Masses or names of the dead.
5. No answer (reader down, money used up, newsletter just in)? `scripts/whats_on_gate.py`'s free rules make the cards, as before 29/12.

**It runs by itself**: `.github/workflows/whats-on-reader.yml` after every deploy. It reads only newsletters it has not read, keeps the answers in the
release `whats-on-readings` (not in git), and starts one deploy when there is something new. **Cost**: about 0.07 cents a newsletter, 30 to 35 cents a week.
The script stops at 50 cents for one week's newsletters (Frank's limit, 28/12/2026) and says so in the log. Every run is listed in `api-spend.csv` on `ops-reports`.
Raphoe is not sent through it: the rules alone were proven there, with no wrong day. (Tried 28/12: the reader would add 1 event in 100 there, and a wrong day now and then.)

Marks. Helpers read the newsletters by hand without seeing the method; "first" = the first time that set was ever used:
| Newsletters | Rules alone | With the reader |
|---|---|---|
| E: 24 of 06/12 and 20/12/2026, one from each diocese | 71% first (80 of 112) | **95.5% first** (107 of 112), 97% now |
| D: 25 of 29/11/2026 | 77% first (173 of 225) | 95% |
| C: 24 of 13/12/2026 | 78% first | 98% |
| A and B: 48 of 27/12/2026 | 81% first (B) | 95% |
A day shown was wrong on 1 or 2 in 500 cards of these sets. The figures miss a little on both sides: about 1 in 4 of the "missed" ones is on the page in other
words, and support groups and draws are left out on purpose.

**To test**: `scripts/whats_on_exam.py` (its first lines say how). It takes the newsletters out of git's history, so it needs a clone with the whole history. The questions go to
the reader as a batch through the API worker: branch `api/<name>`, `api-brief.md` with `model: claude-haiku-5-5`, `effort: low`, `mode: batch`, `thinking: adaptive`,
`max_output_tokens: 16000`, `input`/`output` a JSONL, and the text of `RULES` in whats_on_reader.py as the body. 224 newsletters cost 18 cents.
A set is an exam only once: after a change made because of it, draw a new one (`new`), have a helper read it by hand, and give Frank the FIRST mark.
Changing `RULES` makes every newsletter new to the reader, so it costs a week's money again.

Mostly missed: events printed only as a picture, things told in two boxes that do not touch, and names that the print has broken up.

## The PDF reader's version matters
The build uses `pymupdf==2.3` for this page only (deploy step "Add Christmas pages"). With 1.28 two real events of 27/12/2026 were lost. Before changing it, build with both and compare the cards.
