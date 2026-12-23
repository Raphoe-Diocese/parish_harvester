"""Pages with this week's newsletter that no diocese list leads to; and list entries that lead to none."""
import glob,re,os,html,sys
from urllib.parse import urljoin
B=sys.argv[1] if len(sys.argv)>1 else '/home/claude/work/prev/nd/_site/'
os.chdir(B); listed={}
for idx in glob.glob('dioceses/*/index.html'):
    t=open(idx,encoding='utf-8').read(); 
    if '<!--pp-dl:top-->' not in t: continue
    sec=t.split('<!--pp-dl:top-->',1)[1].split('<!--/pp-dl:top-->')[0].split('id="pp-missing-list"')[0]
    for h,x in re.findall(r'<a class="pp-dl-n" href="([^"]+)"[^>]*>(.*?)</a>',sec,re.S): listed.setdefault(urljoin('/'+idx,html.unescape(h)),[]).append(re.sub('<[^>]+>','',x))
week=set()
for f in glob.glob('parishes/*/*.html'):
    if f.endswith(('-ocr.html','-pdf.html')): continue
    t=open(f,encoding='utf-8',errors='ignore').read()
    if 'pp-holding-page' in t or 'class="stale-note"' in t or 'http-equiv="refresh"' in t or 'data-no-bulletin' in t: continue
    week.add('/'+f)
print('lists lead to',len(listed),'newsletters; pages with this week\'s',len(week))
print('NOT LISTED',sorted(week-set(listed))); print('LISTED, NO PAGE',sorted(set(listed)-week)); print('named twice',[(k,v) for k,v in listed.items() if len(v)>1][:20])
