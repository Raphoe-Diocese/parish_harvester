#!/bin/bash
# preview.sh CODE_TREE OUT_DIR : builds the whole public site the way the deploy does, from CODE_TREE, into OUT_DIR/_site
set -u; T=$1; O=$2; rm -rf "$O"; mkdir -p "$O/_site"; cd "$T"
( cd docs && tar --exclude='*.pdf' -cf - . ) | tar -xf - -C "$O/_site"
( cd docs && find . -type f -name '*.pdf' -print0 | while IFS= read -r -d '' f; do ln -s "$T/docs/${f#./}" "$O/_site/${f#./}"; done )
S=$O/_site; P=$O/public-status.json; export PYTHONPATH=$T
run(){ local t0=$(date +%s); "$@" >"$O/step.log" 2>&1; local c=$?; echo "$c $(( $(date +%s)-t0 ))s ${*:2:2}" | cut -c1-110; [ $c -ne 0 ] && tail -4 "$O/step.log"; cat "$O/step.log" >> "$O/all.log"; return 0; }
run python3 -c "from pathlib import Path; from harvester.diocese_intro import refresh_published_diocese_intros; refresh_published_diocese_intros(Path('$S'))"
run python3 scripts/withhold_misfiled_kerry.py $S parishes/parish_status.json $P
run python3 scripts/reword_pages.py $S
run python3 scripts/add_holding_pages.py $S $P
run python3 scripts/normalize_derry_coleraine.py $S $P
run python3 scripts/inject_page_heroes.py $S
run python3 scripts/photo_credits.py $S
run python3 scripts/inject_signup_box.py $S
run python3 scripts/inject_site_stats.py $S ""
run python3 -m scripts.publication_guard $S $P
run python3 scripts/check_christmas_curated.py --site $S --public-status $P
run python3 scripts/enrich_site.py $S $P ${3:-}
run python3 scripts/diocese_links.py $S $P
run python3 scripts/build_upload_parish_list.py $S $P
run python3 scripts/contact_directory.py build $S parishes/contact_directory.json
run python3 scripts/tidy_footer.py $S
run python3 scripts/site_header.py $S
run python3 scripts/advent_candles.py $S
run python3 scripts/recolour_site.py $S
run python3 scripts/site_text_fixes.py $S
run python3 scripts/site_polish.py $S
run python3 scripts/build_search_files.py $S ""
