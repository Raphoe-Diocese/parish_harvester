# Second opinion on Parish Press, 15/12/2026

## 0. Do this today, before anything else

**The midweek late pickup is still running.** `late-pickup.yml` still has its Monday-to-Wednesday cron lines (09:30, 15:30 and 19:10 slots). This morning's run replaced Carrickfergus's 13/12 newsletter with a one-page Mass Times sheet, and status still says "ok" with no date (`audit-pickup-0930-check.md`, carrickparish row). Removal is "approved but not merged", so it will fire again today and three times tomorrow.

Disable the workflow in the Actions settings now. That needs no merge and no code.

## 1. Where the project stands

**Solid**
- **Plumbing.** 26/26 collated PDFs, 488/488 parish PDFs returning 200, 0 broken links out of 2,639, reader form on every page (`scoreboard-live-2026-12-15.md`).
- **Sunday full harvest.** Matrix by diocese, with a single stitch job as the only publisher, a coverage guard, and a forensic copy kept before the guard (`harvest.yml`, `stitch` job).
- **Process.** The referees in `AGENTS.md`, the reader-reports sheet, and the Haiku second opinion, which proved its worth (below).
- **Demand.** 4,514 Google clicks in the week, and `/christmas` is the top page (`weekly-stats-latest.md`).

**Fragile**
- **Correctness is not measured.** The scoreboard says "470 this week" while the audit finds 21 of 476 published PDFs wrong on rules and/or Haiku, with 101 more unsure (`audit-by-diocese.md`, class counts). The scoreboard measures links, not whether the newsletter is right.
- **Anything that writes midweek.** That is late pickup, but also `parish-uploads.yml` (every 30 minutes, starts harvests), `recipe-brain-hunt.yml` (pushes recipes daily at 03:20), and `parish-scan.yml` (pushes recipes and `parish_status.json` on Sunday at 05:30, 8.5 hours before the harvest) (`slim-workflows.csv`; `slim-plan.md` section 1).
- **The checks depend on the run mode.** The full run goes through `generate_report`, which applies the wrong-copy and identity guards. A one-diocese run, which is what every late pickup is, goes through `patch_report_for_parishes`, which applies neither (`report.py`; `main.py`, branch `elif args.diocese != "all"`). That is how a pickup could publish Sutton's safeguarding newsletter.
- **Dating.** The "one date reader" is really six or more functions in a 2,540-line file with parish-specific branches (`bulletin_freshness.py`: `_palmerstown_weekend_issue`, `_publisher_scan_masthead_date`, `_KING_OF_UNIVERSE_HEADING_RE`). It still misses "12th/13th December" (your note on the gate).

**Over-built**
- **About 15 guard layers between download and reader:**
  - at fetch: in-fetch stale recovery;
  - in `main.py`: `keep_this_weeks_good`, `guard_current_newsletters`, the freshness safety net, `keep_this_weeks_downloads`, the late reclassify, four `report_quality` rejects, `week_audit`;
  - at stitch: `old_issue_for_mega`;
  - at deploy: `stage_mega_pdf_pair`, `verify_ocr_sources`, the withhold incidents, the gate, `publication_guard`, the Christmas validators, `verify-generated`.
  
  Each was a patch for one incident, and wrong files still got through all of them.
- **About 20 post-processing scripts** rewriting finished HTML at deploy time (`deploy-pages.yml`, from "Withhold verified wrong-parish copies" to "Add sitemap").
- **34 workflows, 14 of which push**, and three writers of `parish_status.json` (`STATUS.md`, Facts).
- **Several ways to find a file.** `fetcher._fetch_entry` shows evidence-file patterns, recipes, manual overrides, site discovery, batch discovery and a missed-week probe. I could not judge `replay.py`, which was left out.

## 2. The five biggest risks, ranked

**1. Old or wrong files accepted as "ok" with no date, then protected for the week.** Likelihood: certain, it happens weekly. Impact: high.
- The audit lists the old ones: Antrim (2017), Killanny (2021), Ballyhale (January 2025), Nenagh (April), Clonskeagh (October), Maghera (29/11), Thomastown (March), and Killeeshil, Claudy, Enniskerry and Cloone (06/12).
- **The 400-day cap.** `old_issue_from_pages` returns nothing for any date more than 400 days back (`(target - printed).days > 400`). So the gate treats the oldest files as merely "unproven". Antrim would not be positively held. Ballyhale has no printed year, so it is plain "undated".
- **Switching `UNDATED_POLICY` to "publish" lets exactly these through at deploy time.**
- **Lock-in.** `refusal_for_candidate` refuses any replacement without a readable in-week date ("no_issue_date") once an incumbent exists for the week. If the incumbent is itself a wrongly accepted undated file, a correct replacement in an unread format is refused and the wrong one stays. Only hand-reviewed digests are exempt (`held_digests`). `keep_this_weeks_good` has the same weakness: it re-publishes the incumbent on any failed re-run.

**2. Christmas times wrong or missing in the fortnight they matter.** Likelihood: high. Impact: highest for readers.
- `/christmas` pages are the top traffic (`weekly-stats-latest.md`).
- The audit counts 107 Christmas/events mismatches, checked by rules only with no second opinion (`audit-by-diocese.md`).
- Ballyhale lost its times when its file changed, and Iskaheen's are hidden (`STATUS.md` items 1 and 3).
- The Christmas validation step hard-fails the whole deploy; it did so five times on 14/12 (`slim-plan.md` section 1).

**3. Christmas-week publishing patterns breaking the date rules on 27/12 and 03/01.** Likelihood: high. Impact: medium to high. This is a prediction, not something measured.
- Many parishes print one double issue and nothing on 27/12. Claudy's 06/12 issue already says "no bulletin next weekend".
- The code treats such a file as old. `old_issue_from_pages` even has a "next newsletter will issue on…" branch that marks it old.
- Under the gate that becomes a holding page ("help us find it") just when people want Mass times.

**4. Unreviewed automation writing to main around the harvest.** Likelihood: medium. Impact: high when it hits.
- The Sunday 05:30 parish scan, the daily recipe brain, uploads and Send & test all write to main.
- Runs triggered by `GITHUB_TOKEN` never start `test.yml` (`slim-plan.md`, "Side facts"), so these bot changes get no CI.

**5. Deploy fragility and PDFs with no second home.** Likelihood: medium. Impact: medium.
- "No artifacts named github-pages" has no proven cause (`STATUS.md` item 4).
- My guess only: the site artifact is about 1.2 GB (`slim-plan.md`), which is at or above GitHub Pages' documented 1 GB site limit. Get the log text before believing me.
- The 13/12 Release holds 26 collated PDFs and no parish ZIPs (`slim-inventory.md`, Releases), so git is still the only home for parish PDFs.

**Where I disagree with the audit.** Several of its "wrong parish" worst cases are probably alias gaps, not wrong files:
- Kilmoremoy is Ballina's parish name.
- Kiltimagh's parish is Killedan.
- The Corcaghan page title itself says "(Kilmore & Drumsnatt)".
- Castlebar's "14 to 20 December" intentions are the normal content of a 13/12 issue, the same pattern the audit accepts for St John's (Ossory).

This is local knowledge, not something I can prove from the files. My rough count, which is a guess: about 12 to 14 genuinely old issues, 3 to 5 genuinely wrong parishes (Kilbride and Barndarrig, Ballinora, Cummer), and 4 to 5 non-newsletters (Ratoath, Sacred Heart, Ballindine, Carrickfergus, the Kilmore form). Call it 4% to 5% of published files. Fix the alias table before trusting any identity hold.

## 3. Simplest target design

**One path, one judge, one writer.**

1. **One harvest path.** Every run (full, one diocese, one parish, upload) goes through the same report function and the same guards. Delete the difference between `generate_report` and `patch_report_for_parishes`.

2. **One gate (`gate.judge`) and one holds file.** I agree with the gate idea. Before it merges, it needs these changes:
   - **Incumbents.** An incumbent is protected only if it has itself proved an in-week date. Otherwise the candidate is judged on its own merits.
   - **Out-of-week dates.** A front-page date with a year that is outside the week, including more than 400 days back, is positive evidence, not "unproven".
   - **Date format.** Teach the reader "12th/13th December". `keep_this_week._DATE_TITLE_RE` already matches that shape.
   - **Held files.** `_held_result` discards the refused file. Copy it to `_rejected_by_guard` as the kept-current branch already does.
   - **Hold list.** `held_digests` parses `withhold_misfiled_kerry.py` with `ast`. Move the rows to `parishes/holds.json` (slim plan section 4, agreed) and fold `publication_exceptions.json` and `mega_excludes.json` into it.
   - **Undated files: a third policy.** Neither "hold" nor "publish" is right. Publish an undated file only if the parish name is proven and the text differs from last week's (`last_pdf_text_sha256` already exists). Otherwise show the last proven issue with a dated banner.

3. **"Older issue with a dated banner" as the default for a genuine but old own-parish file.** `_keep_with_banner` already does this. A holding page should be for wrong-parish files and non-newsletters only. Apply the same rule to Christmas times ("from the 06/12 newsletter"). That answers `STATUS.md` item 3 and risk 3.

4. **A correctness referee every Sunday.** Run the rules plus the Haiku page-1 read after the deploy and add "suspected wrong: N" to the scoreboard. It found 12 wrong files that the rules missed (`audit-by-diocese.md`, HAIKU_ONLY).

5. **Binaries in the Release, not in git.** One thing the slim plan missed: the guards read the incumbent from committed PDFs (`gate._existing_current_file`, `keep_this_week._published_pdf`, `report._saved_copies` all look in `docs/parishes`). Steps P4 and P6 as written would switch that protection off without any error. The harvest must fetch the week's parish PDFs from the Release before fetching, as the deploy already does.

6. **About ten workflows, not 17.**
   - Core: `publish` (harvest, OCR and deploy as jobs of one workflow, which removes the three-way `workflow_run` chain and the cancelled runs), `deploy` (push or manual only), `test`.
   - Supporting: `uploads`, `discovery` (batch, recipe brain, scan, websites, probe; opens PRs or writes to a data branch, never pushes recipes to main), `archive-to-drive`, `housekeeping` (stats, site-health, contacts), `tools`, `extension-latest`.
   - Delete: `run-reports` (replace it with step summaries plus a log tail on failure), `site-look-gameplan`, `webcam-dig`, `bump-extension-version`, `retention`, `cleanup_branches`, `release-extension`.
   - Only `publish`, `uploads` and `archive` write to main, and only `publish` writes `parish_status.json`.
   - Late pickup becomes a Sunday-evening schedule on `publish`. No Monday-to-Wednesday runs.

7. **One site build script** replacing the 20 deploy-time post-processors, then fold each into its generator (slim plan section 4, agreed).

## 4. Plan, 16/12 to 31/12/2026

Rule for every step: its own PR, the referees, and Frank's yes for anything live.

**Tue 15/12 (today)**
- Disable `late-pickup.yml`. Proof: no "Harvest <diocese>" runs at 15:30 or 19:10.
- Pause `parish-scan` and `recipe-brain-hunt` until 28/12.

**Wed 16/12**
- **Holds.** Hold or banner the solid wrong files using the existing reviewed mechanism:
  - Ossory: Ballyhale, Thomastown, Mooncoin.
  - Old issues: Antrim, Killanny, Nenagh, Clonskeagh, Maghera.
  - Not newsletters: Carrickfergus, Ratoath, Sacred Heart.
  
  Proof: each live URL shows a holding page or banner; scoreboard compare, with drops explained.
- **Recipes.** Fix the four recipes (three Ossory plus Carrickfergus). Proof: a single-parish run returns a file dated 13/12 for each.
- **Gold set.** Build it from the audit's `final.csv`: the files I call solid above as "must hold", and the 315 CLEAN plus 39 RULES_ONLY as "must pass". This becomes the gate's acceptance test and stays in `tests/`.

**Thu 17/12**
- **Merge the gate** with the changes in section 3.2. Proof: the gold set shows 0 false holds on the 354 and catches all the must-holds; full suite green; independent review.
- **Mode for 20/12.** Enforce at deploy, which is reversible: re-run the deploy to release a file. At harvest, enforce only the kept-current rule, which matters only midweek. Keep the "held, no incumbent" rule in log-only mode at harvest. Reasons: a false hold at harvest drops the file from the collated PDF and OCR, and you will have no midweek re-harvest to recover it. This also honours your own rule that Sunday runs on code that has been through a Sunday.
- **Christmas times.** Make them sticky: a parish's times never disappear because its file was held; only a newer accepted newsletter replaces them. Proof: a per-parish diff of the 210 entries (175 with times) before and after, with no parish lost; Ballyhale and Iskaheen back, with a "from the DD/MM newsletter" label.

**Fri 18/12**
- Add the deploy retry and the failed-log capture (slim plan items c and d only). Proof: the next failure leaves its error text in ops-reports.
- Delete the five provably dead files (slim plan section 2). Proof: 2,016 tests still pass.
- **Freeze at 18:00.**

**Sat 19/12**
- Reader sheet at 17:54.
- Confirm the three paused workflows are still off.

**Sun 20/12**
- Watch. Sunday-evening pickups stay off this week.
- After the deploy: scoreboard, plus the rules-and-Haiku audit. Proof: the "suspected wrong" count is published and is below 15/12's 21.

**Mon 21/12**
- Reader sheet at 08:56.
- Compare the log-only harvest holds with the audit. If they agree, turn on harvest enforcement for 27/12.
- Check Release `bulletins-2026-12-20` has 26 PDFs and 26 parish ZIPs, with the ZIP PDF count equal to `docs/parishes`. This is the proof of #735.
- Fix what Sunday's audit found.

**Tue 22/12**
- Merge the Christmas-week rule: a genuine own-parish issue up to 21 days old shows with a banner, not a holding page. It is deploy-side only. Proof: staged-site diff on a 13/12 snapshot treated as 27/12.
- Delete the dead workflows and add the run-reports branch filter. Proof: 34 workflows down to 29, kept cron lines byte-identical.
- Delete tier-1 branches (225, already merged) after a mirror backup.

**Wed 23/12**
- Final Christmas-page check: Haiku second opinion on the Christmas entries against their source snippets, the same method as the PDF audit. Proof: a list of mismatches fixed or held.
- Freeze from 18:00 to 28/12.

**Sun 27/12**
- Watch, then scoreboard and audit.

**Mon 28/12**
- Review. Second Release proof.
- Re-enable Sunday-evening pickups (18:40 and 21:40 only), now behind the gate.
- Un-pause discovery, with its output going to PRs.

**Tue 29/12 to Thu 31/12**
- Merge `tools.yml` (seven into one).
- Move holds to `holds.json`, with a byte-identical test over all current holds.
- Add "harvest fetches incumbents from the Release", switched off for now.
- Delete tier-2 branches.
- Update `STATUS.md`.

**What I would move out of December, and why**
- **History rewrite (slim plan P5, 29/12).** No reader benefit. The guards still depend on committed PDFs. The parish-ZIP proof does not exist yet. The `refs/pull` problem needs GitHub Support over a holiday. Do it after 03/01, once the Release-fetch step has run on two Sundays.
- **Deploy trigger surgery (slim plan items a and b).** The cancelled runs are noise, not harm. The repo's own note says removing OCR's dispatch caused "nothing deployed" on 01/12 (`ocr-bulletin.yml`, "Start the Pages deploy" comment). OCR also skips or exits with nothing processed in several cases, so "OCR is the single publisher" can leave a harvest undeployed. The real fix is the single `publish` workflow, in January.
- **Splitting `enrich_site.py`, renaming tests.** Pure tidying. Not while Christmas pages are live.

## 5. What you are missing

- **A parish-alias source of truth.** The identity check and the audit both stumble on civil versus church names (Kilmoremoy, Killedan). Without it, an identity hold will hide correct newsletters.
- **Outreach on 04/01/2027.** "Three clean Sundays" would be 20/12, 27/12 and 03/01, two of them untypical Christmas weeks, and "clean" is undefined. Define it, for example: suspected-wrong count of 5 or fewer and zero unresolved reader reports. Expect 11/01 at the earliest. You would be emailing parish offices links to pages that today sometimes show another parish's newsletter.
- **Stats before any ad talk.**
  - The "+851%" is partly the counter starting on 30/11; earlier weeks show 0.
  - "Cork and Ross" appears twice in the diocese table (a slug duplicate).
  - Sign-ups are 0 and PDF opens are 0 against about 10,000 visitors. Either the tracking or the sign-up box is broken; check which.
  - Only about 22% of visitors stay 30 seconds.
  - Traffic is a Christmas-search spike and will fall after 26/12.
- **Stale data on the public site.** St Agnes is "disabled" yet its 06/12 pages are in the collated PDF (`audit-pickup-0930-check.md`). `docs/discovery` scanner output is also published (`slim-plan.md` section 1).
- **Bot commits get no CI at all** (risk 4). Until discovery writes via PRs, recipes change on main untested.
- **`?bulletin_date=` in a URL is trusted first** by `extract_bulletin_date`. `STATUS.md` item 5 already lists it; it is a one-line fix and should not wait.
- **Thin evidence, stated plainly.**
  - I have not seen `replay.py`, the deploy error text, or `final.csv`.
  - My reading of the gate is of the review version only.
  - My wrong-file counts rest on Haiku's page-1 reads; 55 PDFs had no text, so their verdicts are unreliable (`audit-by-diocese.md`, "could not check").