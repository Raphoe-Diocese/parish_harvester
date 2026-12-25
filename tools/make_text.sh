#!/bin/bash
# make_text.sh REPO OUT DIOCESE... : the real text step for last Sunday's newsletters, without any paid or free reader on the net (pages already read come from the store)
REPO=$1; OUT=$2; shift 2; WEEK=${WEEK:-2026-12-20}
export GITHUB_WORKSPACE=$REPO PYTHONPATH=$REPO GEMINI_API_KEY=none HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 PYTHONDONTWRITEBYTECODE=1
mkdir -p $OUT/log $OUT/tmp; export TMPDIR=$OUT/tmp; for r in gemini groq github-models openai ocrspace; do echo local > $TMPDIR/parishpress-$r-off; done
for d in "$@"; do
  s=$(date +%s); w=$OUT/work/$d; mkdir -p $w; pdf=$REPO/docs/mega_pdf/${d}_mega_bulletin.pdf
  (cd $w && python3 $REPO/ocr/convert_bulletin.py $pdf $WEEK) > $OUT/log/$d.convert 2>&1 || echo "convert failed: $d"
  (cd $REPO && python3 ocr/generate_bulletin_pages.py --diocese $d --date $WEEK --pdf $pdf --ocr-html $w/bulletin-$WEEK.html) > $OUT/log/$d.pages 2>&1 || echo "pages failed: $d"
  mkdir -p $OUT/parishes/$d; cp $REPO/docs/parishes/$d/*-ocr.html $OUT/parishes/$d/ 2>/dev/null
  echo "$d $(( $(date +%s)-s )) s, saved reads $(grep -c 'saved read from' $OUT/log/$d.convert), $(grep -h 'sparse pages sent' $OUT/log/$d.convert | head -1)"
done
