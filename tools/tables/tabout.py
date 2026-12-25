import sys; sys.path.insert(0,'/home/claude/work/text'); sys.dont_write_bytecode=True
import pymupdf
from ocr import text_extract as te, mass_tables as mt
P=[a.split(':') for a in sys.argv[1:]]
for a in P:
    d,p=a[0],int(a[1]); pg=pymupdf.open(f'/home/claude/work/text/docs/mega_pdf/{d}_mega_bulletin.pdf')[p-1]
    keep=mt.worth_a_look; seen=[]; old=[]
    mt.worth_a_look=lambda b,l: (old.append(l),keep(b,l))[1]
    out=te._page_lines_with_headings(pg); mt.worth_a_look=keep
    o=old[0]; print('=====',d,p,'piles',mt.piles(o),'->',mt.piles(out),'lists',mt.lists(o),'->',mt.lists(out),'taken' if out!=o else '-')
    if len(a)>2:
        new=[l for l in out if l not in set(o)]; print('\n'.join(new)[:int(a[2])])
