import sys,glob,os,re,pickle,time; sys.path.insert(0,'/home/claude/work/text'); sys.dont_write_bytecode=True; os.chdir('/home/claude/work/text')
from collections import Counter
from ocr import mass_tables as mt
def one(f):
    from ocr.text_extract import extract_all_page_lines
    t=time.time(); r=extract_all_page_lines(f); return os.path.basename(f)[:-18],r,time.time()-t
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    old=pickle.load(open('/tmp/lines_prev.pkl','rb'))
    fs=sorted(glob.glob('docs/mega_pdf/*_mega_bulletin.pdf'),key=lambda f:-os.path.getsize(f)); t=time.time()
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(one,fs))
    new={d:r for d,r,_ in R}; pickle.dump(new,open('/tmp/lines_new.pkl','wb')); print(round(time.time()-t),'s')
    w=lambda L: Counter(re.findall(r'[^\W_]+',' '.join(L).lower()))
    ch=[]
    for d in new:
        for p,(a,b) in enumerate(zip(old[d],new[d])):
            if a!=b:
                lost=w(a)-w(b); more=w(b)-w(a); ch.append((d,p+1,mt.piles(a),mt.piles(b),mt.lists(a),mt.lists(b),sum(lost.values()),sum(more.values()),' '.join(list(lost)[:6])))
    print(len(ch),'pages changed; piles',sum(mt.piles(x) for d in old for x in old[d]),'->',sum(mt.piles(x) for d in new for x in new[d]))
    pickle.dump(ch,open('/tmp/changed2.pkl','wb'))
    for c in ch: print(*c)
