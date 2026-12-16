# Traces one picture drawn on its own (a black silhouette on white, e.g. the pineapple that replaced the second sheet's
# strawberry) the way trace.py traces a sheet's cells: the ink cut to its box, scaled so its longest side is about a
# sheet cell's (SIDE px, so the trace has the sheet's level of detail), traced with potrace (pip install potracer) with
# trace.py's settings, longest side 88 in a 100 x 100 box. Prints {"p": path}.
# python3 trace-one.py IMAGE [SIDE]
import numpy as np, json, sys
from PIL import Image
import cv2, potrace
SIDE = int(sys.argv[2]) if len(sys.argv) > 2 else 130
im = np.array(Image.open(sys.argv[1]).convert('L'))
ys, xs = np.where(im < 128); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
h, w = im.shape; k = SIDE / max(h, w)
im = cv2.resize(im, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
crop = im < 128
h, w = crop.shape; S = max(h, w)
pl = potrace.Bitmap(~crop).trace(turdsize=8, alphamax=1.1, opticurve=True, opttolerance=0.6)
sc = 88 / S; ox = 50 - w * sc / 2; oy = 50 - h * sc / 2
f = lambda p: f"{round(p.x * sc + ox, 1):g} {round(p.y * sc + oy, 1):g}"
d = []
for curve in pl:
    d.append('M' + f(curve.start_point))
    for seg in curve.segments:
        d.append('L' + f(seg.c) + 'L' + f(seg.end_point) if seg.is_corner else 'C' + f(seg.c1) + ' ' + f(seg.c2) + ' ' + f(seg.end_point))
    d.append('Z')
print(json.dumps({"p": ''.join(d)}, separators=(',', ':')))
