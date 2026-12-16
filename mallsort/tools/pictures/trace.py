# Traces 48 pictures from a sheet (python3 trace.py [SHEET]: sheet.png, the first 48, by default; sheet-2.png the second,
# whose strawberry the game leaves out for pineapple.png, traced by trace-one.py): an 8 x 6 sheet of black silhouettes on
# white that Seth had ChatGPT draw, in grid order (src/data/pictures.js: what it is x where it lives). Finds the rows and columns from the white gaps,
# cuts each cell, traces it with potrace (pip install potracer) and writes traced.json: one even-odd path per picture in
# a 100 x 100 box, longest side 88. Paste them into GL as {"p": path} (with "z" where a picture is drawn smaller to pass
# tests/pictures.py: acorn 0.86, onion 0.93, clam 0.9). cells.png shows the cut.
import numpy as np, json
from PIL import Image
import cv2, potrace
import sys, os
HERE=os.path.dirname(os.path.abspath(__file__))
im=np.array(Image.open(sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'sheet.png')).convert('L'))
H,W=im.shape
ink=(im<128).astype(np.uint8)
n,lab,stats,cent=cv2.connectedComponentsWithStats(ink,8)
def runs(v):
    o=[];inr=False
    for i,x in enumerate(v):
        if x==0 and not inr: inr=True; s=i
        if x>0 and inr: inr=False; o.append((s,i))
    if inr: o.append((s,len(v)))
    return o
# rows: the 5 widest white bands inside; columns per row: its 7 widest white gaps
rg=sorted([g for g in runs(ink.sum(1)) if g[0]>0 and g[1]<H],key=lambda g:g[1]-g[0])[-5:]
rb=[0]+sorted((a+b)//2 for a,b in rg)+[H]
cells=[[] for _ in range(48)]
for r in range(6):
    band=ink[rb[r]:rb[r+1]]
    cg=sorted([g for g in runs(band.sum(0)) if g[0]>0 and g[1]<W],key=lambda g:g[1]-g[0])[-7:]
    cb=[0]+sorted((a+b)//2 for a,b in cg)+[W]
    for i in range(1,n):
        x,y,w,h,a=stats[i]
        if a<6: continue
        cx,cy=cent[i]
        if not (rb[r]<=cy<rb[r+1]): continue
        c=max(j for j in range(8) if cb[j]<=cx)
        cells[r*8+c].append(i)
out=[]; dbg=Image.new('L',(8*110,6*110),255)
for k,ids in enumerate(cells):
    m=np.isin(lab,ids)
    ys,xs=np.where(m); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    crop=m[y0:y1,x0:x1]
    h,w=crop.shape; S=max(h,w)
    # upscale x3 for a smoother trace
    up=~crop
    bm=potrace.Bitmap(up)
    pl=bm.trace(turdsize=8,alphamax=1.1,opticurve=True,opttolerance=0.6)
    sc=88/S; ox=50-w*sc/2; oy=50-h*sc/2
    f=lambda p:(lambda x,y:f"{x:g} {y:g}")(round(p.x*sc+ox,1),round(p.y*sc+oy,1))
    d=[]
    for curve in pl:
        d.append('M'+f(curve.start_point))
        for seg in curve.segments:
            if seg.is_corner: d.append('L'+f(seg.c)+'L'+f(seg.end_point))
            else: d.append('C'+f(seg.c1)+' '+f(seg.c2)+' '+f(seg.end_point))
        d.append('Z')
    out.append(''.join(d))
    t=Image.fromarray((~crop*255).astype(np.uint8)); t.thumbnail((100,100)); dbg.paste(t,((k%8)*110,(k//8)*110))
dbg.save(os.path.join(HERE,'cells.png'))
json.dump(out,open(os.path.join(HERE,'traced.json'),'w'))
print(len(out), [len(c) for c in cells], sum(len(s) for s in out))
