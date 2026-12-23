"""Internal links that lead to no file, in a private build."""
import os,re,sys,html,collections
from urllib.parse import urljoin,unquote,urlsplit
B=sys.argv[1].rstrip('/'); bad=collections.defaultdict(list); n=0; have={}
for d,_,fs in os.walk(B):
    for f in fs:
        if not f.endswith('.html'): continue
        p=os.path.join(d,f); rel='/'+os.path.relpath(p,B); t=open(p,encoding='utf-8',errors='ignore').read()
        for u in set(re.findall(r'(?:href|src|data-own)="([^"]+)"',t)):
            u=html.unescape(u); 
            if re.match(r'(?i)(https?:|mailto:|tel:|javascript:|data:|#|//)',u) and not u.startswith('https://www.parishpress.ie/'): continue
            s=urlsplit(urljoin('https://www.parishpress.ie'+rel,u)); path=unquote(s.path)
            if path.endswith('/'): path+='index.html'
            n+=1
            if path not in have: have[path]=os.path.exists(B+path) or os.path.exists(B+path+'/index.html')
            if not have[path]: bad[path].append(rel)
print(n,'links',len(bad),'missing')
for p,l in sorted(bad.items(),key=lambda x:-len(x[1]))[:40]: print(len(l),p,l[:2])
