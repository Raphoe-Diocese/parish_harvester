---
title: Independent review of PR #752 (share, sign-up and PDF-open counting)
model: claude-sonnet-5-5
effort: high
max_turns: 35
max_usd: 0.60
tests: true
---
Read AGENTS.md first. You are an independent reviewer: you did not write this branch. Change NOTHING except writing review/pr-752.md. Your FINAL MESSAGE is the review; by turn 30, stop and write it.

This branch is PR #752 (claude/stats-events): it makes the site count share clicks by type (WhatsApp, Facebook, copy link, email), sign-ups, reader reports and PDF opens through GoatCounter, and makes scripts/weekly_stats.py report them, always listing the contacts, What's on/events, Christmas and home pages. Background: the 07-13/12 report showed 0 shares, 0 sign-ups and 0 PDF opens, while the subscribers Sheet shows 8 website sign-ups that week. Frank wants to know how many shares we get and where to.

This branch is main plus the PR #752 diff applied as one commit, so the worker can run here. Review that commit (`git show HEAD~1` after the brief commit, or `git diff origin/main -- . ":!api-brief.md"`): check the event names match between share.js, site-stats.js and weekly_stats.py; events fire even if GoatCounter loads late (queue) and never block the page; the deploy-pages.yml change is safe (a deploy that fails is worse than no stats); nothing sends personal data; the tests really exercise the counting. Say APPROVE, APPROVE WITH FIXES (list them) or REJECT.
