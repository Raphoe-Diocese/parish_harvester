#!/bin/bash
# the reading step, as in ocr-bulletin.yml, on the rehearsal's books; no reading service (no keys)
T=/home/claude/work/rehearse; cd $T
unset MISTRAL_API_KEY GEMINI_API_KEY GROQ_API_KEY OPENAI_API_KEY OCR_SPACE_API_KEY ANTHROPIC_API_KEY GITHUB_TOKEN GH_TOKEN
export PYTHONPATH=$T OCR_PAGE_CACHE_DIR=/home/claude/work/reh/pagecache OCR_TESSERACT_WORKERS=2 OMP_THREAD_LIMIT=1 AI_ROUTER_GEMINI_MAX=0
mkdir -p $OCR_PAGE_CACHE_DIR; WEEK=2026-12-27
for d in "$@"; do
  pdf=$T/_approved_mega/${d}_mega_bulletin.pdf; t0=$(date +%s)
  [ -f $pdf ] || { echo "$d: no book"; continue; }
  cp $pdf ${pdf%.pdf}.pages.json docs/mega_pdf/; w=/home/claude/work/reh/ocr/$d; mkdir -p $w
  (cd $w && python3 -W ignore $T/ocr/convert_bulletin.py $pdf $WEEK > read.log 2>&1); a=$?
  python3 -W ignore ocr/generate_bulletin_pages.py --diocese $d --date $WEEK --pdf $pdf --ocr-html $w/bulletin-$WEEK.html > $w/pages.log 2>&1; b=$?
  python3 -W ignore -m scripts.put_in_parish_paper typed $d > $w/typed.log 2>&1; c=$?
  python3 -W ignore -m ocr.ocr_done record $d $WEEK $pdf >> $w/typed.log 2>&1
  echo "$d read=$a pages=$b typed=$c $(( $(date +%s)-t0 ))s $(grep -c "words of pages" $w/typed.log) typed"
done
python3 -W ignore -c "from pathlib import Path; from harvester.site_builder import run; run(report_path=Path('Bulletins/report.json'), docs_dir=Path('docs'))" > /home/claude/work/reh/pages_site.log 2>&1; echo "site $?"
