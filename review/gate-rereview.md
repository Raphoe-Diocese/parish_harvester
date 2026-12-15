# The one gate: independent re-review after step 4 (15/12/2026)

Reviewer: Opus 5.5 (API worker). I did not write this branch. Code reviewed: `origin/api/gate` (HEAD 3ee74ad), compared with `origin/main`. Step 4 is commit 6741834.

**Verdict: APPROVE WITH FIXES** for Sunday 20/12/2026, in Fable's mode (holds enforced at deploy, harvest holds log-only). The fixes are listed at the end.

## Evidence I ran myself
- Gate tests: `pytest tests/test_gate*.py tests/test_christmas_held_carryover_2026_12_15.py`: **89 passed**.
- Full Python suite: `pytest -q`: **2178 passed, 7 skipped, 1 xfailed** in 141 s. I did not run the extension JS tests.
- Mutation checks (scratch script `api-data/mut/mut.py`): I undid each fix, ran the tests, put the file back, and confirmed with `git status`.
- Dry run of the deploy gate (`api-data/dry/dry.py`): `gate_verdicts` on the live `docs/` with `parishes/parish_status.json`, target week 2026-12-13, read-only.

## 1. Blockers: are they fixed, and does a test fail without the fix?

| Item | Fixed in code | Test that fails when the fix is undone |
|---|---|---|
| B1: collection line skipped (`strip_collection_phrases`) | yes | `test_donore_avenue_is_a_good_case_and_is_not_held_by_its_collection_line`, `test_collection_dates_are_not_issue_dates`, `test_correct_current_week_newsletters_are_never_held[*-donoreavenue_good]` (4 fail) |
| B1: target Sunday's title rescues the paper (`front_names_target_sunday`) | yes | `test_front_page_naming_the_target_sundays_title_is_never_held_on_date` |
| B2: error judging one parish (`gate_verdicts`) | yes | `test_date_reader_error_publishes_that_parish_and_never_stops_the_deploy` |
| B2: whole gate fails (`apply()`) | yes | `test_a_failing_gate_still_applies_the_reviewed_incident_holds` |
| S1: judge only rows for the target week | yes | `test_gate_judges_only_rows_for_the_target_week`, `test_only_ok_parishes_for_the_target_week_are_judged` |
| S1: cap of 15 | yes | **Not observed.** With the cap disabled the test run used 100% CPU for over 10 minutes and I stopped it. `test_circuit_breaker_holds_only_positive_non_date_reasons_and_raises_an_error` should fail, but I did not see it fail. |
| S2: date in the upload folder path | yes | `test_ballyhale_real_url_is_an_old_upload_even_with_no_text[False/True]`, `test_upload_path_dates` |
| S2: printed dates older than 400 days now count | yes | `test_a_clearly_printed_old_date_is_positive_however_old` |
| S4: one date decision at harvest | yes | **None.** Forcing `refusal_for_candidate` to run `judge()` again still passes all 23 tests in `test_gate_review_fixes.py`. The S4 test only proves that `saved_bulletin_issue_date` is not called again. |
| F1, F2, F3 (from the step-4 brief) | yes, by reading the code | Tests exist by name (`test_undated_incumbent_does_not_block_...`, `test_default_is_log_only_...`, `test_held_file_is_copied_to_rejected_by_guard_...`). I did not mutation-test them because of the budget. |
| F4: gold set | yes | `test_gold_set_no_false_holds_and_every_must_hold_is_held` passes |

**The claim about Fable's points is overstated.** Step 4 adopted the step-4 brief's F1-F4: lock-in, log-only, copying refused files, and the gold set. Of Fable's section 3.2 list, these are **not done**:
- the "12th/13th December" date reader (the brief deferred it);
- the third policy for undated files (only "publish" and "hold" exist);
- moving the hold list to `parishes/holds.json`.

"Out-of-week dated front pages are positive" is only partly done. An old date counts only when `old_issue_from_pages` picks it as the issue date. Any other out-of-week front-page date is still only "unproven" (`front_page_date_unclear`).

## 2. Dry run on `docs/` for week 2026-12-13

- 476 parishes judged. **12 held**, below the cap of 15. 48 more are unproven and published under "publish".
- Reviewed digest holds that apply first: `iskaheenparish`, `stmarysparishcreggan`.
- **Donore Avenue is not held** (printed date 2026-12-13).

| Parish | Reason | My verdict |
|---|---|---|
| dublin/avoca | upload folder 07/2024: "Holiday-Mass-Schedule-July-2024.pdf" | correct hold |
| ossory/ballyhale | upload folder 01/2025 | correct hold (known wrong) |
| clogher/dromore | printed 19/06/2026, a Diamond Jubilee invitation | correct hold (poster) |
| kildare_and_leighlin/kildareparish | printed 06/12/2026 ("Sunday 6th December 2026 ... NEWSLETTER") | real wrong week, but its own parish's previous issue. Fable 3.3 would show it with a dated banner, not the holding page. This is a choice for Frank, not a false hold. |
| armagh/killeeshil | printed 06/12/2026 | correct (gold must-hold) |
| down_and_connor/kilmoreandkillyleagh | `policy_or_form`: a one-page "Media Permission Form" | correct hold |
| ossory/mooncoin | `accounts_page`: "Notes re Accounts" | correct hold (known wrong) |
| kildare_and_leighlin/mountrath | printed 27/09/2026 | correct hold |
| killaloe/nenagh | upload folder 04/2026 ("divine-mercy") | correct hold (known wrong) |
| ardagh/newtownforbes | printed 06/12/2026 | correct (gold must-hold) |
| derry/staroftheseacatholic | `website_error_page`: "404. That's an error" | correct hold |
| ossory/thomastown | printed 17/03/2026 (St Patrick's Day) | correct hold (known wrong) |

**False holds: none found.**

**Known wrong files it lets through:**
- **sutton**: a one-page "St. Fintan's Church, Sutton Christmas 2026" timetable. Its reason is only `front_page_date_unclear`, so it is published. The `christmas_timetable_only` rule needs the page to *start* with "Christmas ...". Sutton's reviewed hold (line 158 of `withhold_misfiled_kerry.py`) does not match this file's bytes.
- **carrickparish** (Carrickfergus): a one-page "Mass Times" card. `no_readable_date`, so it is published.
- **killanny**: a captured website page that opens with the menu ("HOME CLOGHER WALKS ... PARISH BULLETIN"). `no_readable_date`, so it is published.
- **clonskeagh**: "CLONSKEAGH PARISH NEWSLETTER", undated. Published. I cannot tell whether this week's file is wrong.
- **antrimparish** and **parishofmaghera** pass. The files now on `docs/` look correct:
  - Antrim's page 1 prints "13th DECEMBER 2026 – 3rd SUNDAY OF ADVENT", next to a leftover "2nd APRIL 2017" template header.
  - Maghera's OCR shows "SUNDAY 13TH DECEMBER 2026 THIRD SUNDAY OF ADVENT".

  So I do not count either as a miss for this week.

The gate catches all three known wrong files that carry a date (Ballyhale, Thomastown, Nenagh), plus Mooncoin, which has none. Undated non-newsletters still depend on the reviewed exact-bytes holds and on readers reporting them.

## 3. Circuit breaker

- **Mixed-week status.** The status week running ahead of the files can no longer mass-hold. Only rows whose `last_pdf_week` equals `target_date` are judged. Today all 502 ok rows have `last_pdf_week` 2026-12-13, so a status set to 2026-12-20 judges 0 parishes; `test_gate_judges_only_rows_for_the_target_week` covers this.
- **Errors fail open.**
  - At deploy, an error on one parish prints `::warning::` and that parish is published; an error in the whole gate leaves only the reviewed holds.
  - At harvest, `_harvest_verdict` and the guard call in `main.py` both catch exceptions.
  - A failed OCR API call means no text, which is "unproven", and that is published under "publish". The only exception is a file in an old uploads folder, which is held on the URL alone.
- **Weakness 1: the cap has little room.** A normal week already holds 12, against a cap of 15. If 4 more wrong files arrive, for example in Christmas week, the breaker trips and every date-only hold is released: Thomastown, Ballyhale, Nenagh, Mountrath and the 06/12 papers all go live. That is no worse than having no gate, but the protection disappears.
- **Weakness 2: nobody would notice.** `::error::` is only printed. It does not fail the deploy step.

## 4. Safe for Sunday 20/12?

Yes, in Fable's mode (`HARVEST_HOLD_NO_INCUMBENT = False`, deploy enforced), after these fixes.

### Fixes (small)
1. **Cap:** count only date-only holds against the cap. Non-date holds are kept anyway. Raise the cap to about 25, or about 5% of the parishes judged. Put the "breaker tripped" count in the step summary or scoreboard so a human sees it.
2. **S4 test:** make it fail when `judge()` runs a second time, for example by counting calls to `gate.judge`.
3. **Cap test:** find out why the suite runs for more than 10 minutes when the cap is disabled. The breaker test should fail quickly, not hang.

### Not blocking, but tell Frank
- The non-newsletters listed in section 2 (Sutton, Carrickfergus, Killanny) are still published. Hold them by exact bytes before 20/12, or widen `christmas_timetable_only`, with a gold-set run as proof.
- Kildare's 06/12 paper goes to the holding page, not a dated banner.
- Fable's "12th/13th December" reader and the undated third policy are still open, so `UNDATED_POLICY` must stay "publish".

Referees still to run: the JS tests in CI, the scoreboard before and after, and the live check after the deploy. Until they pass, this change is "not done yet".
