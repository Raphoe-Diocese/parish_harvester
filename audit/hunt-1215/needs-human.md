# Candidates left for a human (not committed)

Source of truth: `candidates.csv` columns `triage` and `triage_reason`. Short list of the ones that matter:

- Wrong parish matched by the probe (do not use): johnstownossory (file is Johnstown-Killiney, Dublin, already ok), kilmoreparish (site is Kilmore, Ferns; key kilmoreferns is ok), dungarvan (Faith at Home family sheet).
- Same file already ok under another key: kilmoreerris (= belmullet, mayo.ie), plus the shared-bulletin aliases (grangepark, stmarys, streete, sallins, caheragh, monkstown-cork, castlehavenmyross, blackpool) and duplicate keys (baldoyleparish, ballinteerparish, parishofroslea).
- laraghkilmore: right file proved (13th-December-2026.pdf, masthead), but held 13/12 after publishing a 2023 Lenten programme and `tests/test_site_fixes_2026_12_12.py` requires `skip: true`. Release only after a test harvest.
- glasnevin, booterstown, saggart, stmarysdrogheda, crossmolina, drumcliffe: the recipe already uses the right site; the miss is timing, picking order or a bot block. Needs a live harvest and look, not a new recipe.
- clontarfstanthonys (thumbnail), castlerea (image only, no masthead), dundrum (MCN file shared by several churches): evidence too weak.
- 6 unmatched MCN church pages (Ballykinlar, Kentstown, Gneeveguilla, Monaghan, Tyholland, Aclare): no parish key. Monaghan and Tyholland files are byte-identical (335815), so identity is unproven.
