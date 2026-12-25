#!/bin/bash
# the stitch job, as in harvest.yml, on the rehearsal's slices
set -e
T=/home/claude/work/rehearse; cd $T; export PYTHONPATH=$T HARVEST_MEGA_PDF=1
git checkout -q -- parishes Bulletins docs; rm -rf Bulletins/current _approved_mega _slices _guard raw; ln -sfn /home/claude/work/reh/_slices _slices; mkdir -p _guard
cp docs/manifest.json _guard/published_manifest.json; cp parishes/parish_status.json _guard/parish_status_before.json
python3 -W ignore scripts/normalise_guard_baseline.py --status _guard/parish_status_before.json --report Bulletins/report.json | tail -1
python3 -W ignore scripts/merge_diocese_harvests.py --slices-dir _slices --mega --diocese-mega-dir _approved_mega > /home/claude/work/reh/merge_1.log 2>&1; tail -2 /home/claude/work/reh/merge_1.log
python3 -W ignore scripts/date_saved_bulletins.py > /home/claude/work/reh/merge_2.log 2>&1; tail -1 /home/claude/work/reh/merge_2.log
python3 -W ignore -c "from harvester.parish_status import write_parish_status; write_parish_status()" > /home/claude/work/reh/merge_3.log 2>&1
python3 -W ignore - <<'PY' > /home/claude/work/reh/merge_4.log 2>&1
from pathlib import Path
from harvester.manifest_builder import build_manifest
d = sorted(a.name.removeprefix("harvest-slice-") for a in Path("_slices").glob("harvest-slice-*"))
build_manifest(Path("Bulletins/report.json"), d, Path("docs/manifest.json"), mega_dir=Path("_approved_mega"))
PY
python3 -W ignore -c "from pathlib import Path; from harvester.site_builder import run; run(report_path=Path('Bulletins/report.json'), docs_dir=Path('docs'))" > /home/claude/work/reh/merge_5.log 2>&1
python3 scripts/guard_ok_count.py --previous _guard/parish_status_before.json --new parishes/parish_status.json --published-manifest _guard/published_manifest.json --max-drop-ratio 0.10
