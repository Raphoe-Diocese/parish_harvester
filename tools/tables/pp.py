import sys,pymupdf
from PIL import Image
out=sys.argv[1]; ims=[]
for a in sys.argv[2:]:
    q=a.split(':'); d,p=q[0],int(q[1]); b=[float(x) for x in q[2].split(',')] if len(q)>2 else [0,0,1,1]
    pg=pymupdf.open(f'/home/claude/work/text/docs/mega_pdf/{d}_mega_bulletin.pdf')[p-1]; W,H=pg.rect.width,pg.rect.height; r=pymupdf.Rect(b[0]*W,b[1]*H,b[2]*W,b[3]*H); z=min(1100/r.height,900/r.width); x=pg.get_pixmap(matrix=pymupdf.Matrix(z,z),clip=r); ims.append(Image.frombytes('RGB',(x.width,x.height),x.samples))
o=Image.new('RGB',(sum(i.width for i in ims)+10*len(ims),max(i.height for i in ims)),'white'); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.save(out); print(o.size)
