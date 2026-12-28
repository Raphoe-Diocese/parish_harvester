"""Practice only: ask a free reader (Gemini free tier) the saved questions and keep its answers. No harvest, nothing published."""
import gzip,json,os,sys,time,re,urllib.request,urllib.error
KEY=os.environ['GEMINI_API_KEY']; plan=json.load(open('trial/plan.json')); P=json.loads(gzip.open('trial/prompts.json.gz').read())
OUT=os.environ['OUT']; os.makedirs(OUT,exist_ok=True); URL="https://generativelanguage.googleapis.com/v1beta/models"
def call(url,body=None):
    r=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,headers={"Content-Type":"application/json","x-goog-api-key":KEY})
    return json.loads(urllib.request.urlopen(r,timeout=240).read())
names=sorted(m['name'].split('/')[1] for m in call(URL+"?pageSize=200")['models'] if 'generateContent' in m.get('supportedGenerationMethods',[]))
json.dump(names,open(f'{OUT}/models.json','w')); print(names,flush=True)
for job in plan:
    model=job['model']; got={}; bad=0; f=f"{OUT}/{job['name']}.json"
    for k,p in P.items():
        if not re.match(job['keys'],k): continue
        for go in range(3):
            t=time.time()
            try:
                conf={"temperature":job.get('temperature',0),"maxOutputTokens":16000,**job.get('config',{})}
                r=call(f"{URL}/{model}:generateContent",{"contents":[{"role":"user","parts":[{"text":p}]}],"generationConfig":conf})
                c=r['candidates'][0]; got[k]=dict(text=''.join(x.get('text','') for x in c['content']['parts'] if not x.get('thought')),end=c.get('finishReason'),use=r.get('usageMetadata'),model=r.get('modelVersion')); break
            except urllib.error.HTTPError as e:
                m=e.read().decode('utf-8','replace')[:500]; print(k,e.code,m[:300],flush=True); bad+=1
                if e.code==404 or 'PerDay' in m or bad>12: go=9
                time.sleep(35 if e.code in(429,503) else 5)
                if go==9: break
            except Exception as e: print(k,type(e).__name__,str(e)[:200],flush=True); time.sleep(8)
        json.dump(got,open(f,'w'),ensure_ascii=False); time.sleep(max(0,job.get('gap',5)-(time.time()-t)))
        if bad>12 or go==9: print('stopped',job['name']); break
    print(job['name'],len(got),'answers',flush=True)
