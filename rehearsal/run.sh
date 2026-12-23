#!/bin/bash
# the harvest job, one diocese after the other, as in harvest.yml
T=/home/claude/work/rehearse; cd $T; rm -rf /home/claude/work/reh/_slices; mkdir -p /home/claude/work/reh/_slices
for d in "$@"; do
  git checkout -q -- parishes Bulletins docs/mega_pdf 2>/dev/null; rm -rf Bulletins/current raw
  t0=$(date +%s); python3 -W ignore /home/claude/work/reh/slice.py $d > /home/claude/work/reh/$d.log 2>&1; c=$?
  PYTHONPATH=$T python3 -W ignore scripts/date_saved_bulletins.py >> /home/claude/work/reh/$d.log 2>&1
  s=/home/claude/work/reh/_slices/harvest-slice-$d; mkdir -p $s/Bulletins $s/parishes; cp -r Bulletins/report.json Bulletins/report.txt Bulletins/current $s/Bulletins/ 2>/dev/null; cp parishes/consecutive_failures.json $s/parishes/
  echo "$d $c $(( $(date +%s)-t0 ))s $(ls $s/Bulletins/current 2>/dev/null | wc -l)"
done
git checkout -q -- parishes Bulletins
