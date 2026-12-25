import sys; sys.path.insert(0,'/home/claude/work/text'); sys.dont_write_bytecode=True
import pymupdf
from ocr import text_extract as te, mass_tables as mt
d,p=sys.argv[1].split(':')[:2]; pg=pymupdf.open(f'/home/claude/work/text/docs/mega_pdf/{d}_mega_bulletin.pdf')[int(p)-1]
T=mt.printed_tables(pg); print(len(T),'tables')
for t in T:
    print('TABLE',[round(v) for v in t.bbox]); 
    for r in t.rows: print('   ',[tuple(round(v) for v in c) if c else None for c in r.cells])
g=mt._grid; tw=mt._two_ways
def gg(tb,b,gone):
    r=g(tb,b,gone); print('grid of',[round(v) for v in tb.bbox],None if r is None else (len(r[0]),len(r[0][0]),'two ways' if tw(r[0]) else ''))
    if r:
        for c in r[0]: print('   ',[[f"{x['text'][:24]}@{round(x['y0'])}" for x in rows][:12] for rows,_ in c])
    return r
mt._grid=gg
rr=mt._read_row
def r2(cells,many=False):
    out=rr(cells,many)
    if out is None or many: print('   read',many,[[x['text'][:16] for x in rows][:8] for rows,_ in cells],'->',None if out is None else len(out))
    return out
mt._read_row=r2
out=te._page_lines_with_headings(pg)
if len(sys.argv)>2: print('\n'.join(out))
