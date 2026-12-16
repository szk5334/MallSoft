# The third icon sheet (Dec 10, Seth's ChatGPT): a 5 x 4 sheet of black silhouettes (icons-sheet-3.png) for the cards that
# had only a name, Clunk's, Clink's and Robot lifts' own, and the Grapevine, the Floor column and the Promotion in place
# of Claude's placeholders. Each cell's ink is traced with potrace as trace-icons.py traces its sheets: one even-odd path
# in a 100 x 100 box, longest side 88, written to icons-3.json ({name: path}). In src/data/icons.js, 'promo' goes in
# FIX_SVG (the Promotion's tile silhouette); the rest go in ICONS.
import numpy as np, os, json
from PIL import Image
import cv2, potrace
HERE = os.path.dirname(os.path.abspath(__file__))
COLS, ROWS = 5, 4
NAMES = ['grape', 'promo', 'column', 'chair', 'timecard',
         'bracket', 'tipjar', 'chain', 'rooster', 'giftbox',
         'sandwich', 'boomerang', 'dolly', 'spike', 'magnifier',
         'oilcan', 'funnel', 'clunk', 'clink', 'lift']
def trace(mask):
    ys, xs = np.where(mask); crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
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
    return ''.join(d)
ink = np.array(Image.open(os.path.join(HERE, 'icons-sheet-3.png')).convert('L')) < 128
H, W = ink.shape
n, lab, stats, cent = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
cells = [[] for _ in range(COLS * ROWS)]
for i in range(1, n):
    if stats[i][4] < 30: continue
    cx, cy = cent[i]; cells[min(ROWS - 1, int(cy / (H / ROWS))) * COLS + min(COLS - 1, int(cx / (W / COLS)))].append(i)
out = {nm: trace(np.isin(lab, cells[k])) for k, nm in enumerate(NAMES)}
json.dump(out, open(os.path.join(HERE, 'icons-3.json'), 'w'))
print(len(out), 'icons,', sum(len(v) for v in out.values()), 'path chars;', 'pieces:', {nm: len(cells[k]) for k, nm in enumerate(NAMES)})
