import sys,pickle,os
repo,out=sys.argv[1:3]
sys.path.insert(0,repo); sys.dont_write_bytecode=True; os.chdir(repo)
from ocr import convert_bulletin as cb
L=pickle.load(open('/tmp/lines_new.pkl','rb'))
seen={}
for d,pages in L.items():
    for p,lines in enumerate(pages):
        for l in lines:
            if l not in seen: seen[l]=(cb.clean_ocr_line(l),f"{d}:{p+1}")
pickle.dump(seen,open(out,'wb')); print(len(seen))
