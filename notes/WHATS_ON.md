# "What's on": how it is made (28/12/2026)

Free and automatic. No AI, no list kept by hand. Made again every time the site is built.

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

## Every other diocese (28/12/2026)
Same boxes, same dates, plus one more step: `scripts/whats_on_gate.py`. Raphoe's 22 newsletters are tidy; the other 460 or so also
print Mass names in a dozen shorthands, feast days, reflections, office hours and support groups, and often put several things in one box. So there:
- a card must SAY what is on (an activity is named) or it is left out;
- a box is cut into its separate things, and a day must stand in the words about that thing, never borrowed from the next one;
- lines and sentences with the names of the dead are taken out; support groups, AA, parish group meetings, draws and jobs are left out;
- when a notice says something is off, put off or changed, no day is shown: the card says to read the notice.
Raphoe is NOT sent through the gate (`gated=False`): it was proven without it, and the gate would cost it 3 or 4 events in 100.
Events checked by hand (`parishes/events_reviewed*.json`, official web events) always win and are shown under "Also coming up".

Marks (helpers read the newsletters by hand without seeing the method; "first try" = before anything was changed because of that set):
| Newsletters | First try | Now |
|---|---|---|
| 24 of 27/12/2026 (set B) | 81% (51 of 63) | 79% |
| 24 of 13/12/2026 (set C) | 78% (81 of 104) | 84% |
The old pages showed 13% of the same events (19 of 148 on 27/12/2026).
Raphoe's five weeks through the gate: 94.5%. Check: `python scripts/whats_on_check.py <full clone> gate`.
Wrong days: a helper read 300 random cards of the week of 06/12/2026, which no rule had ever seen: 5 showed a wrong day (1.7%), 1 a
Mass name, 8 were not events, 22 had a clumsy heading. The causes were then fixed, and so were the 10 faults found by reading all 656 dated cards of 27/12/2026. Not measured again on a new week: expect 1 or 2 in 100.
Mostly missed: events printed only as a picture, a notice whose heading and date sit in two different boxes, and plays or shows named by title only.
If you change a rule in the gate, build two whole weeks of all dioceses before and after and read every card that changed.

## The PDF reader's version matters
The build uses `pymupdf==2.3` for this page only (deploy step "Add Christmas pages"). With 1.28 two real events of 27/12/2026 were lost. Before changing it, build with both and compare the cards.
