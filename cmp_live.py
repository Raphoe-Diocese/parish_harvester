"""Every card on the live Christmas pages against the private build: lost cards, lost lines."""
import re,glob,html,os,subprocess,sys
import os as _o
N=_o.environ.get('SITE','/home/claude/work/prev/new/_site')+'/christmas/'; L='/tmp/lv/'
def cards(t):
    o={}
    for m in re.finditer(r'<article class="px".*?</article>',t,re.S):
        b=m.group(0); h=html.unescape(re.sub('<[^>]+>','',re.search(r'<h3>(.*?)</h3>',b,re.S)[1])); day=''; rows=set()
        for x in re.finditer(r'<h4 class="day">(.*?)</h4>|<summary>(.*?)</summary>|<li[^>]*>(.*?)</li>',b,re.S):
            if x[1]: day=re.sub('<[^>]+>','',x[1])
            elif x[3]: rows.add((day,re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',x[3]))).strip()))
        o[h]=rows
    return o
tot=[0,0]; lost=0
for d in sorted(os.listdir(N)):
    f=N+d+'/index.html'
    if not os.path.isfile(f): continue
    if not os.path.exists(L+d+'.html') or '-f' in sys.argv: subprocess.run(['curl','-s','-o',L+d+'.html',f'https://www.parishpress.ie/christmas/{d}/'])
    a=cards(open(L+d+'.html',encoding='utf-8').read()); b=cards(open(f,encoding='utf-8').read()); tot[0]+=len(a); tot[1]+=len(b)
    for k in a:
        if k not in b: 
            hit=[x for x in b if a[k]&b[x]]; print('CARD GONE',d,k,'-> now in',hit[:3]); lost+=1; continue
        miss=a[k]-b[k]
        if miss: print('LINES CHANGED',d,k,sorted(miss)[:6],'NEW',sorted(b[k]-a[k])[:8])
print('live cards',tot[0],'new cards',tot[1],'gone',lost)
