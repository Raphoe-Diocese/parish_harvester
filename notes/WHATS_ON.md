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
Now, all five weeks together: 97.9% (709 of 724; the newer `whats_on_exam.py` counts 710 of 722, 98.3%), no wrong day or time found. A scan that cannot be read clearly is left out, and the page says so with a link. Check any time, free: `python scripts/whats_on_check.py` (needs the full git history).
Before changing a rule run it, change the rule, run it again: no week may drop.

## Not perfect
- A scanned newsletter (Annagry, Gortahork, Dunfanaghy, Kilbarron) is cut less cleanly than a PDF.
- About one card in six is not really an event (kept because in doubt); most of those are in the last section.

## Every other diocese (since 29/12/2026): a small AI reader points, the code checks
Raphoe's 22 newsletters are tidy; the other 440 or so are not, and every new one is laid out in a way no rule has seen. Rules were
tuned until they found 9 in 10 on newsletters they knew, and then found 7 or 8 in 10 on the next ones (sets E and F below). So a small AI reader does the
finding, and nothing else:

1. `scripts/whats_on_reader.py` cuts the newsletter into its boxes (as for Raphoe) and asks Claude Haiku 5.5 one question: go through every box and
   write "box | name | day as printed | the day it is". A line that only says whom a Mass is for is cut to its day and hour before it is sent (`_nameless`); phone numbers and emails are taken out.
2. Nothing it says is shown unless it is printed. The name must stand in the newsletter; a heading holds only printed words. A day is shown only when the printed words
   bear it out: day, date and weekday agree, and as far as the rules can tell it is not another thing's by where it stands (a column of days, the next day's heading) or by what
   it is for (a deadline, tickets on sale, "cancelled", "moved to"). Otherwise the card says to read the notice. These are rules about words: a way of saying it that nobody has met yet can get past them.
3. A weekly thing says "from ..." or "but not always: read the notice" when the notice says so in words the code knows (resumes, no bingo on, 1st and 3rd Monday, school term ...).
   What the rest of the newsletter says of it is looked for as well: "There will be NO Adoration in any of our churches this coming week" or "The Parish Centre will reopen on 4th January" in another box
   goes on the card when it is put in words the code knows (`_told_off`, `_hall_shut`; 20 cards in 14 newsletters of the week of 27/12/2026). Another place, another weekday or another kind ("Chair Yoga") is not taken for it.
4. A second reading only where the free rules saw an activity on a certain day that the reader did not list (about 1 newsletter in 12).
5. Frank's rules hold here too, and for the free rules' cards as well (`owner_leaves_out`, `tidied`): support groups, parish and finance committees, draws, rotas and ordinary Masses are left out
   (a Mass that is more than the usual one stays: thanksgiving, First Communion, Taizé, for the sick, sensory friendly, with the bishop ...: `_MORE_THAN_MASS`);
   names of the dead, of the sick, of people prayed for and of winners are cut (`_clean`; `_FIRST` is a list of first names, to tell a person from a place).
   A walk or run named after somebody ("the Plume Memorial Walk") is kept. This is done by rules, so now and then one can slip through: when Frank or a reader sees one, make it a test and mend it.
6. No answer, or one with nothing in it that is printed? `scripts/whats_on_gate.py`'s free rules make that parish's cards, as before 29/12. A corrected newsletter
   is read again; until then the old answer is used, and every word and day of it is checked against the print there is now.
7. A card that has no day and says no more than its heading is left out. Two events of one newsletter are never joined into one card; two parishes' events only when they look like the same one
   (`_each_its_own` in `scripts/whats_on_cards.py`: another school's open day or another parish's adoration is another event). Two parishes that print the very same general words
   ("Parish Hall Bingo, Friday 8pm") share one card, which names both.

**It runs by itself**: `.github/workflows/whats-on-reader.yml` after every deploy. (GitHub starts nothing after a run that its own token started, seen 27/12/2026; after those the last job of `deploy-pages.yml` starts it.) It reads only newsletters it has not read, keeps the answers in the
release `whats-on-readings` (not in git; two copies, the newest one that is whole counts), and starts one deploy when there is something new.
**Cost**: about 0.07 cents a newsletter, 30 to 35 cents a week.
**The limit is 50 cents a week, Monday to Sunday** (Frank, 28/12/2026; `LIMIT`): before a portion is asked, the most it could cost (0.42 cents a newsletter) is set aside and put
away in the release; what it did cost takes its place. Nothing is asked while the answers cannot be kept, nor after Sunday midnight by a run that began before it.
The number of the batch is put away too: when a run is cut off, or a batch takes over 80 minutes, the next run fetches those answers instead of paying again
(unless GitHub refused the number at that very moment: then that portion is paid for twice, inside the limit).
If GitHub or the API breaks at the very moment of asking and nobody can tell whether the batch was made, or the batch is gone, the most it could cost stays counted: then there may be no money left that week, and the free rules do the rest.
If both copies are spoilt or gone, that week's money is taken as spent, good copies are put up at once, and the next week goes on as always.
When the money is used up the log says so ("::warning::What's on"). A row in `api-spend.csv` on `ops-reports` is written by the run that fetches a portion's answers (a run that finds nothing new writes none).
**First real run, 29/12/2026:** 444 newsletters in 16 minutes, 27 cents; the second look at 27 of them was refused because the API credit had run out ("credit balance is too low", free). Without credit nothing breaks: the answers there are stay in use, and new newsletters get the free rules' cards.
The live pages then were the same as the practice copy, card for card: 1,397 cards on 25 pages.
Raphoe is not sent through it: the rules alone were proven there, with no wrong day. (Tried 28/12: the reader would add 1 event in 100 there, and a wrong day now and then.)

Marks. Helpers read the newsletters by hand without seeing the method; "first" = the first time that set was ever used:
| Newsletters | Rules alone | With the reader |
|---|---|---|
| F: 23 of 29/11 and 13/12/2026, parishes in no other set | 80% first (114 of 143) | **98.6% first** (141 of 143; the other two were there under another name) |
| E: 24 of 06/12 and 20/12/2026, one from each diocese | 71% first (80 of 112) | **95.5% first** (107 of 112), 98% now |
| D: 25 of 29/11/2026 | 77% first (173 of 225) | 96% now (215 of 223) |
| C: 24 of 13/12/2026 | 78% first | 97% now |
| A and B: 48 of 27/12/2026 | 81% first (B) | 97% now |
| Raphoe, five weeks (not used on the site) | 98.3% | 98.2% now |
The other dioceses' sets together (A to F, 144 newsletters): 710 of 729 events = 97.4% now; for 639 of them (88%) the right day is shown, 48 say "read the notice", 23 a person would have to look at.
**"First" is the honest mark: "now" is after mending what that set showed.**
**Wrong days.** Helpers who had not written the code read the dated cards of the week of 27/12/2026 against the print, a new lot each time; what they found was mended before the next lot:
| Lot | Dated cards read | Certainly wrong |
|---|---|---|
| 1 (28/12): every one not plain from its own words, and 120 others | 373 | 3 |
| 2: set F, every card | 181 | 1 |
| 3 (29/12) | 143 | 0 |
| 4 (29/12) | 100 | 4: weekly things that had not begun again ("resumes on 14 January", further down the notice or in another box) |
| 5 (29/12) | 140 | 3: two said "from" a day that belonged to the thing beside them, one had its date printed two ways |

The last two lots were drawn at random: 7 wrong in 240, about 3 in a hundred. Six of the seven are mended (not the one that the newsletter prints two ways), but nothing was measured after that,
so reckon with 2 or 3 in a hundred, most of them a weekly thing shown a week too early or too late. Reviewers also tried some 300 awkward notices
(cancelled, moved, "week from Friday", closing dates, names, support groups ...): what came out wrong was mended and is a test now, but for a few that are far-fetched or left on purpose.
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
