# Parish Harvester — Agent guide

## Product (what this repo does)

1. **Train** parish bulletin recipes in the Chrome extension (Parish Trainer).
2. **Push** recipes to GitHub (`parishes/recipes/<diocese>/<key>.json`).
3. **Harvest** current-week PDFs via GitHub Actions (`python main.py`).
4. **Fix** failures from the extension Problems tab → retrain → Send & test.

Collated Bulletin (mega PDF) stitching is **core production behaviour, not optional**. Production GitHub Actions harvests must generate the collated mega PDF (`harvest.yml` sets `HARVEST_MEGA_PDF=1`), because OCR and the public diocesan text-bulletin viewer pages depend on it. Do not disable mega PDF generation unless the user explicitly asks. (Single-parish `--target-parish` test runs still skip it — that's separate and intentional, see `main.py`.)

**Mega PDF is core.** The whole product depends on: harvest parish bulletins → collated mega PDF → OCR → searchable diocesan viewer.

## Locked decisions (do not re-argue)

- Harvest in **diocese-sized** batches first. Full `all` runs are allowed but slow.
- Prefer OCR of the diocesan mega PDF. Parish OCR pages are **split from** that mega OCR, not a second full OCR per parish.
- Recipe repair needs a proof pack (source page, chosen URL, HTTP/PDF, date) before commit.
- The extension may propose a recipe. The repo is the source of truth (`parishes/parish_status.json`).
- No site-look / UI polish until capture, OCR, and recipes are reliable (Phase 6).
- Live public site is **https://www.parishpress.ie/** — see [`docs/DOMAIN.md`](docs/DOMAIN.md).

**Website / OCR backlog:** before any viewer, OCR, or `docs/` page work, read and update [`docs/WEBSITE_OCR_BACKLOG.md`](docs/WEBSITE_OCR_BACKLOG.md). That file is the living checklist (A4-shaped PDF/text boxes since 11/12/2026, was 850px desktop / 450px mobile, parish OCR headers, new-tab links, mega PDF stays on). Do not start a second competing list.

**New here?** Read [`HANDOVER.md`](HANDOVER.md) first (29/12/2026; where it and this page disagree, it is the newer one). [`STATUS.md`](STATUS.md) was the page to start with until 19/12; it is left alone until the draft #833, which changes it too, is settled. Never append a running log to a note. Old handovers and audits are in [`notes/archive/`](notes/archive/): read them only when a task needs the history.

**Working rules (Frank, 14/12/2026):** one writer at a time (Claude as overseer, with its helpers). Other AIs review only. Every change goes on its own branch and PR, with the tests and the live-site scoreboard before and after. Website fixes that have passed every check below may go live, and Frank is told then (Frank, 22/12/2026); what needs his yes first is listed in [`HANDOVER.md`](HANDOVER.md).

**Referees: when a change counts as done (Frank, 14/12/2026).** Readers must get the right newsletter, on time, every time. A change is done only when every referee below has passed. Report each one with its evidence (run ID, numbers, link). If a referee hasn't run, the change is "not done yet", never "done".
1. **Tests:** the full Python suite and the extension JS tests pass on the PR in CI.
2. **Independent review:** a helper that did not write the change reviews the diff, including every workflow or page it can reach, and re-reviews the fixes.
3. **Scoreboard:** `scripts/site_scoreboard.py compare` of the live site before and after shows no drop, unless Frank agreed the reason first. Until the scoreboard reaches main it lives on branch `claude/scoreboard`.
4. **Live check:** after the deploy, the live URL shows the change (see "Do not lie about done" below).
5. **Readers:** the private reader-reports Google Sheet is read before each Sunday harvest and again on Monday after the deploy. Every "wrong parish", "wrong week" or "missing pages" report is fixed or explained.

Never change a test just so an unproven change passes. Never call something fixed on the strength of a commit message or a headline. Never leave half a fix on main.

**Helpers run on Frank's plan (Frank, 15/12/2026; this replaces "API first" of 14/12).** The API credit is for the What's On reader (at most 50 cents a week) and for what he has agreed beforehand. On 29/12/2026 it had run out. When he has agreed to a paid run, it goes through the API worker below, which spends the `ANTHROPIC_API_KEY` credit. Never use the Claude Code GitHub Action: it bills as Claude Code.
- **Brief it:** on a new branch `api/<task>`, commit `api-brief.md` (front matter `model`, `effort`, `max_turns`, `max_usd`, and optionally `mode` agent/single/batch, `tests`, `sparse`, `prefetch`; the full list is at the top of `scripts/api_worker.py`) and push. `.github/workflows/api-worker.yml` runs it and commits the model's changes back to that branch only: never main, never workflows.
- **Models:** Haiku 5.5 to crawl, count and list (Message Batches for per-file checks); Sonnet 5.5 for code; a separate run with a fresh context for every review (Opus 5.5 for the gate, the harvest or the deploy). Effort medium for bulk work, high for code and reviews. $2 a run unless Frank agrees more; the script refuses anything over $8, and xhigh or max effort.
- **Proof:** each run appends a row to `api-spend.csv` and writes `api-runs/<date>_<branch>_<run>.md` on branch `ops-reports`. A failed run goes red and is never reported as passed.
- **Before a merge:** remove `api-brief.md` in your own commit and open the PR yourself, so the real CI runs on it.

**Everything else** (repo cleanup, workflow fixes, dead code) goes in [`GAMEPLAN.md`](GAMEPLAN.md). Three lists only: this file for product order, the backlog for website/OCR, `GAMEPLAN.md` for the rest.

**Do not lie about done.** Never tell Frank a website/OCR/viewer job is finished unless you have checked the **generated files that GitHub Pages deploys** (`docs/index.html`, `docs/dioceses/`, `docs/parishes/`) AND, after merge+Pages, the **live URL** (e.g. https://www.parishpress.ie/). Tests or Python-only edits are not enough. If it is not on the live page, say “not live yet”. Do not tick backlog items done without the live check.

## Confetti cannon (hard wins only)

When a **major** step is proved — not routine work — fire the Cursor confetti cannon (`show_confetti` on `cursor-app-control`). Once per milestone. Skip silently if the tool is missing.

**Fire after:** a hard multi-turn fix lands; a PR opens after a long fight; CI goes green after repeated fails; Frank’s harvest/trainer result is proved on GitHub; a locked-list level is actually done (live URL or run ID).

**Do not fire** for ordinary edits, version bumps, “written down”, Reload reminders, or the first try that just works. Do not spam.

## PHASE PLAN

### Phase 1: Core capture reliability
- PDF capture
- HTML bulletin capture
- image bulletin capture
- Google Drive / OneDrive / cloud links
- timeout handling
- stale/outdated recipe handling

### Phase 2: OCR reliability
- OCR failure must be visible
- reject obvious junk pages
- preserve Irish/Gaeilge/bilingual text exactly
- do not delete short real notices

### Phase 3: Recipe repair A-Z
- fix failed parishes in A-Z order
- one parish at a time or small batches of 3
- every fix needs a proof pack before commit
- proof pack must include source page, found bulletin URL, HTTP check, PDF check, date check, files changed, tests run

### Phase 4: Recipe Brain / Referee
- classify failures more intelligently
- distinguish stale-but-working from broken recipe
- remember successful patterns
- use confidence scores
- flag human review cases
- **Diocese hunt command (all ~24 remaining dioceses):** follow [`docs/DIOCESE_HUNT.md`](docs/DIOCESE_HUNT.md). Kitchen-sink search + fingerprint/snapshot. When a new trick works, write it into `extension/html_fingerprint.js` and `parishes/site_patterns.json` (the trainer catalog is its `trainer_catalog` section), then run `python scripts/build_site_memory_js.py` to regenerate `extension/site_memory.js` — never hand-edit its CATALOG.

### Phase 5: Chrome extension
- simplify recipe maker
- use fingerprint tools
- hide confusing extras
- make success/failure obvious

### Phase 6: UI polish
- only after capture, OCR, and recipes are reliable

## Single source of truth for “what’s wrong?”

| File | Role |
|------|------|
| **`parishes/parish_status.json`** | **Primary.** One row per parish outcome; `actionable_keys` drives Problems tab. |
| `Bulletins/report.json` | Raw harvest buckets (downloaded/failed/stale_rejected/…). Feeds parish_status. |
| `parishes/consecutive_failures.json` | Failure streak counter. Merged into parish_status. |
| `parishes/recipes/…` | How to download; `skip`/`dead_url` = inactive. |

Extension **must not** invent parish health in `chrome.storage.local`. Storage is only for UX (fix visited, last dispatch time).

## End-to-end flow

```
Extension Send & test
  → pushRecipe() + dispatchHarvestTest()
  → harvest.yml (target_parish set)
  → main.py --target-parish KEY
  → patch_report_for_parishes() + write_parish_status()
  → git commit report.json + parish_status.json + PDF
  → Extension polls parish_status.json (last_tested_at)
  → Problems tab refreshes from actionable_keys
```

## Key files

| Area | Path |
|------|------|
| CLI / orchestration | `main.py` |
| Download engine | `harvester/fetcher.py`, `harvester/replay.py` |
| Reports | `harvester/report.py` |
| **Unified status** | `harvester/parish_status.py` |
| Workflow | `.github/workflows/harvest.yml` |
| Extension push/poll | `extension/github_recipe_push.js` |
| Problems UI | `extension/sidepanel.js` |
| Training toolbar | `extension/content.js` |
| **Diocese hunt command** | [`docs/DIOCESE_HUNT.md`](docs/DIOCESE_HUNT.md) |

## Outcome categories (parish_status)

- `ok` — PDF downloaded for harvest week (not shown in Problems).
- `stale` — Recipe worked; bulletin too old (still actionable).
- `failed` — Harvest/recipe error.
- `html_only` — No PDF captured.
- `disabled` — `# DISABLED` in evidence file.
- `skipped` — Inactive/dead recipe.

## When changing harvest results

1. Update `_result_to_report_entry` / `patch_report_for_parishes` if buckets change.
2. Update `build_parish_status()` in `parish_status.py` (category/outcome logic).
3. Update extension only if new fields are user-visible.
4. Add/update tests in `tests/test_parish_status.py` and `tests/test_patch_report.py`.

## Locked fix order (replaced)

Since 28/12/2026 the order of the work is the table at the top of [`GAMEPLAN.md`](GAMEPLAN.md): one job at a time. The list below is kept for the history.

1. **OCR reader** — prefer embedded PDF text on born-digital pages; vision only for image/banner pages; one pass per diocese (max ~26) then split. Reader UI live.
2. **Problems console** — full work-queue polish
3. **Recipe success** — one parish at a time
4. **parishpress.ie** — live at https://www.parishpress.ie/
5. **Site look** — modern pages after OCR

## Parked (later list — do not start yet)

- **Remove the bulletin archive page and nav entirely** — the wider "delete every trace of `…/parish_harvester/bulletins/`" request (2026-07-30) stays parked. The narrower, safe half — publish **this week only** — is **done and live-proved 24/08/2026** (N1 PR #115 merge `41c13064`, N2 PR #127 merge `7fb20550`): `docs/bulletins/` is 14 files, old weeks 404 on parishpress.ie. See the `done` row in [`docs/WEBSITE_OCR_BACKLOG.md`](docs/WEBSITE_OCR_BACKLOG.md) and items N1/N2 in [`GAMEPLAN.md`](GAMEPLAN.md). `docs/bulletins/index.html` must survive — `harvester/site_builder.py` (`_ocr_standalone_url`) falls back to it.

## Dates (user-facing)

Always show **DD/MM/YYYY** (UK) in the extension, dashboards, emails, and site pages.
Keep machine JSON fields as ISO `YYYY-MM-DD` / timestamps. Use `harvester.utils.format_uk_date`
and extension `formatUkDate()`.

## HTML bulletin gotchas (recipe replay)

- Click with no URL change → force navigate to `href` (`replay._click_locator_match`).
- `html` / `print_to_pdf` after click → set `skip_listing_nav: true` so `html_capture` does not leave the article.
- Hide-chrome must use `child.contains(root)` (not `root.contains(child)`) or parents get hidden → blank ~1KB PDF.
- A4 image bulletins may be ~595×841 — keep image_stack min sides low enough.

## Do not

- Add new extension-only “status” keys for harvest outcomes.
- Use `continue-on-error: true` on the report commit step.
- Block single-parish runs behind full-harvest concurrency (see `harvest-${{ target_parish }}` group).
- Delete `fetcher.py` / `content.js` wholesale — slice gradually.

## Local commands

```bash
python main.py --target-parish bangorparish --diocese all
python -c "from harvester.parish_status import write_parish_status; write_parish_status()"
python -m pytest tests/test_parish_status.py tests/test_patch_report.py -q
```

Reload extension from `extension/` after manifest version bump.
