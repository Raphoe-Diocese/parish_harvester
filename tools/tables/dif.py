import pickle,sys,difflib
a=pickle.load(open('/tmp/lines_prev.pkl','rb')); b=pickle.load(open('/tmp/lines_new.pkl','rb'))
for q in sys.argv[1:]:
    d,p=q.split(':'); x,y=a[d][int(p)-1],b[d][int(p)-1]; print('=====',q); n=0
    for l in difflib.unified_diff(x,y,lineterm='',n=1):
        if l[:3] in('---','+++'): continue
        print(l[:105]); n+=1
        if n>34: break
