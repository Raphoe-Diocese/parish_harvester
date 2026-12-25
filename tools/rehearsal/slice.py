"""Rehearsal of Sunday's harvest of one diocese: every address answers nothing new. Everything after the fetching is the real program."""
import sys,os,json,asyncio
T='/home/claude/work/rehearse'; sys.path.insert(0,T); os.chdir(T)
os.environ.update(HARVEST_MEGA_PDF='1',HARVEST_KEEP_CURRENT_PDFS='1',HARVEST_MATRIX_SLICE='1')
import main
from harvester.fetcher import FetchResult
from harvester.replay import load_recipe, recipe_path_for
async def nothing(entries, raw, target):
    out=[]
    for e in entries:
        try: r=load_recipe(recipe_path_for(e.key, main.PARISHES_DIR)) or {}
        except Exception: r={}
        off=bool(r.get('skip'))
        out.append(FetchResult(key=e.key,display_name=e.display_name,status='skipped' if off else 'error',url=e.example_url or '',error='rehearsal: nothing new'))
    return out
main.fetch_all=nothing
main.apply_dns_inactive_flags=lambda **k: {}
sys.argv=['main.py','--diocese',sys.argv[1],'--target-date','2026-12-27']
sys.exit(main.main())
