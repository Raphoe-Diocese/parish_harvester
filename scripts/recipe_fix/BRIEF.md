# Helper brief — fix weekly-newsletter recipes (Parish Press, Monday 14/12/2026)

You are one of several helpers. Each has its own batch of parishes. Work through YOUR batch only.
Repo (read-only for you): /home/claude/parish_harvester (GitHub Raphoe-Diocese/parish_harvester).
Your batch: /home/claude/job1/batches/<you>.json (one entry per parish, with the old recipe path,
a copy of the original recipe, the 13/12 status, and sometimes a note — read the note).

## Hard rules (owner Frank's)
- Never use or scrape Facebook. Never send emails or messages to anyone. Never enter passwords or
  approve permission screens. Free things only.
- Dates for people are DD/MM/YYYY (in reasons and notes). Today is 14/12/2026 (Monday).
- Never write "no this-week" or "not proved yet" (or "this week") in a reason: those words make the
  harvest retry the parish every week. The save script refuses them.
- Only change the recipe files of your own parishes. Do not edit any other file. Do NOT run git
  commands that change /home/claude/parish_harvester (no checkout/reset/commit/pull there) — other
  helpers share it. Saving and testing go ONLY through the scripts below.
- Do not run pytest. Do not read HANDOVER.md/GAMEPLAN.md (long, not needed). Keep tool output small.

## Reaching parish websites: SEARCH FIRST, then fetch (most important rule in this brief)
The shell cannot reach parish sites. WebFetch can, but ONLY for a URL that already appeared in one
of YOUR WebSearch results or in one of YOUR earlier WebFetch answers. A URL you type yourself (from
the batch file, the recipe, shell output, or by editing a path) sends Frank a permission request he
cannot answer; it fails with PROVENANCE_REQUIRED and blocks fetching for a while. So, every parish:
1. WebSearch with the parish's domain as a filter, e.g. query "parish newsletter",
   allowed_domains ["cabraparish.ie"] (domain without "www."). Try "bulletin" too if needed.
   No results? WebSearch "<parish name> parish <county> newsletter" with no filter (the site may
   have moved, e.g. a new domain).
2. WebFetch only a URL exactly as it appears in those results (e.g. the site's /newsletter/ page).
   Search snippets are old crawled copies — always confirm the newest issue with a live WebFetch.
3. Ask WebFetch for exact full URLs: "List every link to a newsletter/bulletin (PDF, Word, image or
   post): the exact full href URL, the link text, and any date. Which is newest?" Then WebFetch the
   newest file itself (its URL is now in a WebFetch answer) and ask: "Which parish is this for, and
   what date or Sunday is printed on it?"
If one fetch fails with PROVENANCE_REQUIRED, do NOT give up on the batch and do not retry that URL:
search for the page instead. A parish is C only if search + fetch truly cannot reach its site.
The start_url in the batch file may be out of date. Leads may also be in
`grep -i <key> /home/claude/parish_harvester/parishes/*_bulletin_urls.txt | head`.

## Decide for each parish
- A) The parish's own weekly or monthly newsletter is online and the newest issue is recent (dated
  on or after 15/11/2026) -> write a recipe that always picks the NEWEST issue (never pin a dated file).
- B) No newsletter on the site, or the newest issue is older than 15/11/2026, or it is Facebook only ->
  mark inactive: `"skip": true`, `"status": "inactive"`,
  `"reason": "Checked 14/12/2026: <what you found, with the newest issue's date>"`.
- C) Site down, blocked, or WebFetch cannot read it -> leave the recipe unchanged; record why.
- If the parish already comes in correctly (its own 13/12 issue), change nothing: record NO-CHANGE.
- Joint newsletters of amalgamated parishes count as the parish's own. A diocese page, leaflet,
  policy, form, logo, photo, flyer, old seasonal sheet or Mass-times sheet does NOT count.

## Writing an A recipe
Write the whole JSON to /home/claude/job1/pending/<you>/<key>.json. Start from the original recipe
(keep parish_key, display_name, diocese exactly), then set: "version" (old + 1, or 2),
"recorded_date": "2026-12-14", "start_url" = the listing page (not a file), "steps":
[{"action":"goto","url": <start_url>}], "site_type", patterns, "status": "active", "skip": false,
"parish_scoped_only": true (stops the harvester grabbing a random document if the listing fails),
"timeout_ms": 45000, "total_timeout_s": 180, "bulletin_layout": {"strategy":"newest_dated","position":"top"},
"operator_notes": ["14/12/2026: <where the issues are listed, how files are named, newest date>"],
"do_not": ["Do not pin a dated filename.", "Do not harvest Facebook.", ...]. Delete any old "reason".
Pick the type that fits; read the model recipe first:
- PDF/Word links on a listing page -> `http_scrape_newest_pdf` with `href_patterns` (lower-case
  substrings of the file URL; ANY one matching is enough, so make them specific to newsletter files)
  and `href_skip_patterns` for other documents (leaflets, forms, policies...); "max_bulletin_pages": 16.
  Models: parishes/recipes/dublin/kilmorewest.json, parishes/recipes/down_and_connor/stjohnsfallsroad.json,
  parishes/recipes/cloyne/youghal.json (Wix `_files/ugd` links, month in link text).
- Newsletter as weekly JPEG images -> `http_scrape_newest_images`. Model: parishes/recipes/dublin/ballyboden.json
- WordPress site with newsletters in the media library -> `wp_json_newest_media`. Model: parishes/recipes/ossory/kilmacow.json
- One web page/post per week -> `http_scrape_newest_html` with `post_slug_patterns`. Model: parishes/recipes/dublin/rush.json
- mcn.live parish page -> `mcn_live_parish_page` (model parishes/recipes/dublin/donoreavenue.json);
  churchmedia.tv -> `churchmedia_newsletter` (model parishes/recipes/dublin/porterstownclonsilla.json).
The harvester chooses the newest file by the date in the link URL/text, so prefer listings whose links
carry dates. Watch for undated old files listed first (e.g. an undated "(45)" file above the dated issues).

## Writing a B recipe
Copy the shape of parishes/recipes/dublin/meathstreet.json: keep parish_key, display_name, diocese;
"recorded_date": "2026-12-14", "start_url" (the parish site), "site_type": "link_only",
"playbook_type": "link_only", "status": "inactive", "skip": true, "reason": "Checked 14/12/2026: ...",
"steps": [{"action":"goto","url": <start_url>}], "version". Say concretely what you saw, e.g.
"Checked 14/12/2026: newsletter page lists issues only up to 21/09/2025; nothing newer online."

## Save (one commit per parish, straight to main)
  /home/claude/job1/bin/save_recipe.sh <you> <folder> <key> /home/claude/job1/pending/<you>/<key>.json "Recipe: <key> — A, <short what> (Frank 14/12/2026)"
(use "— B, <short what>" for B). It checks the JSON and the reason wording, then commits and pushes
with retries. It must print SAVED (or UNCHANGED). If it prints NOT SAVED, fix the file and rerun.

## Test every A on main
  /home/claude/job1/bin/test_parish.sh <folder> <key>      -> prints RUN <id>
  /home/claude/job1/bin/check_run.sh <id> <key>            -> exit 3 = not finished yet
Runs take 5–15 minutes. Do NOT sit waiting: start the test, move on to your next parish, and come back.
When only waiting is left, check with `sleep 240` between checks (not many quick polls).
PASS only if ALL of: the run shows "✅ ok" / "Downloaded : 1"; the picked URL is the parish's own
newsletter; and the date PRINTED in that file is 13/12/2026 or later. Check this BEFORE testing by
WebFetching the newest issue (step 3 above), then after the test compare the picked URL with it
(ignore any ?bulletin_date= stamp). Never WebFetch a URL that only appeared in shell output — if the
run picked a different file you have not seen in a WebFetch answer, treat it as a fail. Trust the
printed date, not the upload folder. For JPEGs, if WebFetch cannot read the picture, the date in the
file name is acceptable.
If it fails: fix the recipe, save, test again. At most 3 tests per parish. After 3 failed tests,
restore the original exactly:
  /home/claude/job1/bin/save_recipe.sh <you> <folder> <key> <original_copy from your batch file> "Recipe: <key> — restored original after 3 failed tests (Frank 14/12/2026)"
Special case A-LATE: the run picks the parish's correct newest issue, but the parish simply hasn't
posted 13/12 yet (the site's newest is earlier) -> keep the recipe, record A-LATE (no restore).

## Record every parish as you go (so you can be restarted if you are stopped)
Append one JSON line per event to /home/claude/job1/results/<you>.jsonl, e.g.
  {"key":"cabra","folder":"dublin","state":"B","newest":"21/09/2025","detail":"newsletter page stops at Sept 2025"}
States: A-TESTING (with "run": id, after each test start), then a final state: A-PASS, A-LATE,
A-RESTORED, B, C, NO-CHANGE. Final lines need "detail" (one plain sentence) and "newest" (DD/MM/YYYY or "").
If your results file already has lines when you start, you are a restart: skip parishes with a final
state, and for A-TESTING ones check the recorded run first.

## When your batch is done
Reply with a short table: key | state | newest issue | one-line detail. Nothing else.
