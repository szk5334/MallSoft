# Traces the shelf rack's silhouette from rack-icon.png, the rack with boxes Seth picked (black on white, from ChatGPT;
# cut from rack-sheet.png, its four drafts),
# the same way trace.py traces the 48: potrace, one even-odd path in a 100 x 100 box, longest side 88. Prints the path
# for RACK_SVG in src/data/icons.js; tests/pictures.py gates it against the 48.
import numpy as np, os
from PIL import Image
import potrace
HERE = os.path.dirname(os.path.abspath(__file__))

im = np.array(Image.open(os.path.join(HERE, 'rack-icon.png')).convert('L'))
ink = im < 128
ys, xs = np.where(ink); crop = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
h, w = crop.shape; S = max(h, w)
pl = potrace.Bitmap(~crop).trace(turdsize=8, alphamax=1.1, opticurve=True, opttolerance=0.6)
sc = 88 / S; ox = 50 - w * sc / 2; oy = 50 - h * sc / 2
f = lambda p: f"{round(p.x * sc + ox, 1):g} {round(p.y * sc + oy, 1):g}"
d = []
for curve in pl:
    d.append('M' + f(curve.start_point))
    for seg in curve.segments:
        if seg.is_corner: d.append('L' + f(seg.c) + 'L' + f(seg.end_point))
        else: d.append('C' + f(seg.c1) + ' ' + f(seg.c2) + ' ' + f(seg.end_point))
    d.append('Z')
path = ''.join(d)

print(path)
