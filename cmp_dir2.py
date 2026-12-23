"""Contacts pages before/after: per parish, the numbers, emails and links lost or gained."""
import re,sys,html,os,json
A,B=sys.argv[1],sys.argv[2]
def parishes(p):
    t=open(p,encoding='utf-8').read(); o={}
    parts=re.split(r'(?=<[a-z]+[^>]* id="p-)',t)
    for x in parts[1:]:
        k=re.search(r' id="(p-[^"]+)"',x)[1]
        o[k]={'tel':set(re.findall(r'href="tel:([^"]+)"',x)),'mail':set(html.unescape(m) for m in re.findall(r'href="mailto:([^"?]+)',x)),
              'link':set(html.unescape(u) for u in re.findall(r'<a [^>]*href="(https?://[^"]+)"',x))}
    return o
tot={}; empty=[]; rows=[]
for d in sorted(os.listdir(B)):
    fa,fb=os.path.join(A,d,'index.html'),os.path.join(B,d,'index.html')
    if not (os.path.isfile(fa) and os.path.isfile(fb)): continue
    a,b=parishes(fa),parishes(fb)
    for k in sorted(set(a)|set(b)):
        x,y=a.get(k),b.get(k)
        if x is None or y is None: rows.append((d,k,'PARISH '+('NEW' if x is None else 'GONE'))); continue
        for f in ('tel','mail','link'):
            lost,new=x[f]-y[f],y[f]-x[f]
            tot[f]=tuple(map(sum,zip(tot.get(f,(0,0)),(len(lost),len(new)))))
            if lost or new: rows.append((d,k,f,'LOST',sorted(lost),'NEW',sorted(new)))
        if (x['tel'] or x['mail']) and not (y['tel'] or y['mail']): empty.append((d,k,sorted(x['tel']|x['mail'])))
print(tot,'parishes with no number or email any more:',len(empty))
json.dump(rows,open('/tmp/dirdiff.json','w'),indent=0,ensure_ascii=False); json.dump(empty,open('/tmp/dirempty.json','w'),ensure_ascii=False,indent=0)
