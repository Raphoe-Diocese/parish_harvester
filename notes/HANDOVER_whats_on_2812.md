# What's On handover, 28/12/2026 (read HANDOVER.md on claude/handover-2712 first for the rules)

## Owner's requirement (28/12)
Raphoe "What's on" must be correct and complete: 95-100% of real events, minimum. Cost-effective: he does not
want a big chunk of the Claude API credit ($40) used. No rollout to other dioceses as things stand.
"Keep powering away, research, think outside the box." He has a practice repo and is happy for many test runs there
(still ask before running anything on the main repo, spending, or changing schedules).

## State
- Live page: unchanged (old layout, PR #877). Nothing below is merged or deployed. This branch: claude/whats-on-layout.
- New layout (filter buttons, tap to open, weekly prayer list by parish, lotto numbers, outside links in new tab):
  scripts/whats_on_page.py, parishes/whats_on/raphoe_page.json (hand-made for the 27/12 newsletters only).
- Automatic reading: scripts/whats_on_auto.py (Gemini/Groq), scripts/whats_on_haiku.py.

## Test results (found / real items; wrong = wrong fact, junk or repeat cards)
- 29/11 (145): Gemini 114, 28 wrong; Groq 56 (free limit nearly used up); Haiku 103 (Cathedral ran out of room), 24 wrong.
- 15/11 (78), after weekday/date, repeat and room fixes: Haiku 63, 7 wrong (~5c); Gemini 51, 13 wrong; both 63, 15 wrong.
- Known code faults: year of "September 2027" read as 2026 and dropped; pilgrimage dropped as support group because
  "AA" on same line; a Monday covering a list of dates gives a Sunday; adoration "volunteer needed" hours shown as times.
- Results on branches claude/trial-*-results. Hand readings: claude/trial-two-readers, claude/trial-test15.

## Ideas to try next (free first)
1. Do not ask AI to FIND events: REMOVE what is clearly not one (Masses, intentions, deaths, collections, rotas),
   keep the rest in the newsletter's own words, keep when unsure; date only when code is sure.
2. Small free classifier (scikit-learn) trained on labelled newsletter lines.
3. Also: Cloudflare Workers AI free daily allowance (keys already in repo), GLiNER (open source). Untested.
No ready-made open-source non-AI tool found (similar projects use Gemini / GPT).
A helper had just started on 1 and 2 and was stopped to save allowance; check scripts/experiments/ for any start.

## Also waiting
- 7 pages (picture pages) not fully readable: Ballymun + one more Dublin, Haggardstown, Killenaule, Wilton,
  New Ross, Kilcock. Owner wants them read; asked to re-read with free readers, Claude only for leftovers; no yes yet.
- Some live text pages show junk (404, cookies, verification messages, blank filler).
- Outside links open in same tab on Christmas, New Year and "Masses after Christmas" pages.
- Parents' Liturgy Group and parish groups belong on a later Contacts page; then a Jobs page.
- Reader reports/replies due Monday 28/12 (HANDOVER.md); show wording before sending.
