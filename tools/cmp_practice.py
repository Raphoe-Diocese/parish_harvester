"""Compare two practice runs: python3 cmp_practice.py OLD_DIR NEW_DIR"""
import json,glob,sys,os
from collections import Counter
from urllib.parse import unquote
old,new=sys.argv[1:3]
def load(d):
    out={}
    for f in glob.glob(d+'/*.json'):
        try: j=json.load(open(f))
        except Exception: continue
        if isinstance(j,dict) and 'rows' in j: out[os.path.basename(f)[:-5]]=j
    return out
a,b=load(old),load(new)
def good(r): return bool(r) and r['bucket']=='downloaded'
def date(r): return (r.get('bulletin_date') or '-') if r else '-'
def cur(r): return good(r) and date(r)>='2026-12-21'
tot=Counter()
print('dioceses',len(a),len(b),'missing in new',sorted(set(a)-set(b)))
lost=[];gain=[];moved=[];und=[];fail=[]
for dio in sorted(b):
    ra,rb=a.get(dio,{}).get('rows',{}),b[dio]['rows']
    tot['old_cur']+=sum(cur(r) for r in ra.values()); tot['new_cur']+=sum(cur(r) for r in rb.values())
    tot['old_dl']+=sum(good(r) for r in ra.values()); tot['new_dl']+=sum(good(r) for r in rb.values())
    print(f"{dio:32} s {a.get(dio,{}).get('seconds')}->{b[dio]['seconds']} current {sum(cur(r) for r in ra.values())}->{sum(cur(r) for r in rb.values())} downloaded {sum(good(r) for r in ra.values())}->{sum(good(r) for r in rb.values())} doors {len(b[dio].get('doors') or [])} asked {sum((b[dio].get('asked') or {}).values())}")
    for k in sorted(set(ra)|set(rb)):
        x,y=ra.get(k),rb.get(k)
        if cur(x) and not cur(y): lost.append((dio,k,x,y))
        elif cur(y) and not cur(x): gain.append((dio,k,x,y))
        elif cur(x) and cur(y) and (x.get('url')!=y.get('url')): moved.append((dio,k,x,y))
        if good(y) and not cur(y) and date(y)=='-': und.append((dio,k,x,y))
print(dict(tot))
def show(title,rows,n=200):
    print('\n==',title,len(rows))
    for dio,k,x,y in rows[:n]:
        f=lambda r: f"{r['bucket'][:6]} {date(r)} {unquote(str(r.get('url') or ''))[-90:]} {str(r.get('reason') or r.get('error') or '')[:90]}" if r else 'none'
        print(f" {dio[:14]}/{k}\n    old {f(x)}\n    new {f(y)}")
if len(sys.argv)>3: show('LOST',lost); show('GAINED',gain); show('OTHER ADDRESS',moved); show('UNDATED now',und)
