# two.py diocese:page ... : lines before the timetable code and after it
import sys; sys.path.insert(0,'/home/claude/work/text'); sys.dont_write_bytecode=True
import pymupdf
from ocr import text_extract as te, mass_tables as mt
for a in sys.argv[1:]:
    d,p=a.split(':')[:2]; pg=pymupdf.open(f'/home/claude/work/text/docs/mega_pdf/{d}_mega_bulletin.pdf')[int(p)-1]
    keep=mt.worth_a_look; old=[]
    mt.worth_a_look=lambda b,l: (old.append(l),False)[1]
    te._page_lines_with_headings(pg); mt.worth_a_look=keep
    out=te._page_lines_with_headings(pg)
    print('=====',d,p,'BEFORE'); print('\n'.join(old[0] if old else ['(not asked)'])); print('-----',d,p,'NOW'); print('\n'.join(out))
