---
title: Reader report form - full redesign proposal and build (supersedes #750)
model: claude-sonnet-5-5
effort: high
max_turns: 70
max_usd: 2.00
tests: true
sparse: docs/assets,scripts,tests,parishes
---
Read AGENTS.md first. Never edit STATUS.md. Never weaken or delete a test. Your FINAL MESSAGE is the report; by turn 62, stop and write it.

Frank (owner) says the reader form under each newsletter ("Is this newsletter right?") reads as unprofessional. He wants the whole form relooked: the button, the layout, the questions, how answers are recorded in the private Google Sheet "Parish Press reader reports (private)" (tab Inbox), and what we DO when a reader tells us something. PR #750 (branch claude/report-a-problem) only renamed the button to "Report a problem" and added a second button above the PDF box; reuse what is good in it.

Current code: docs/assets/reader-feedback.js, scripts/reader_feedback.py (injects the form; exactly ONE id="pp-feedback" per page), the site CSS, and the Apps Script endpoint it posts to (find it from the JS; you cannot change the deployed script, so keep the posted field names backwards-compatible or list exactly what the script must change). Current report types: parish = wrong parish, week = wrong week, pages = missing pages, broken = won't open, text = text wrong, event = Mass time or event wrong, source = reader says where to find it, correct, other.

Deliver on this branch:
1. notes/reader-form-proposal.md for Frank, plain English, DD/MM/YYYY dates:
   - old vs new wording for every label, question, option, button and thank-you message, side by side. Calm, professional, short; suitable for parish staff and older readers; no "Is this right?".
   - the new layout (mobile first), and an optional field for the reader's email ONLY if they want a reply, with a one-line privacy note.
   - how each answer lands in the Sheet (columns, types, page URL, week, diocese, parish key, file hash of the newsletter shown), so a report can always be tied to the exact file the reader saw.
   - the triage rule for each type: who checks it, how fast (before Sunday 14:00 harvest for wrong parish/week/missing pages), what evidence is gathered, what fix is applied (hold, recipe fix, Christmas/events correction), how the reader is thanked if they left an email (NO automatic emails; Frank sends nothing without his yes), and how the row is closed (Resolved, Resolution, Resolved by, Date).
   - what "correct" reports are used for (confirming a recipe).
2. The implementation of the new form in the JS/Python/CSS, keeping one form per page, 44px tap targets, the site's menu-header teal (not the dark teal), and the "Help us find this newsletter" variant for holding pages.
3. Tests for: one form per page, every type posts the right fields, holding-page variant, backwards-compatible fields.
4. A rendered preview: write notes/reader-form-preview.html (self-contained, the dialog open, mobile width) so Frank can see it.
Do not deploy; this branch becomes a PR only after Frank approves the wording.
