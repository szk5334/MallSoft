# The silhouettes of what the store sells as tiles, from a 4 x 3 sheet of black silhouettes on white Seth had ChatGPT draw
# (fixtures-sheet.png), in CHG_IDS order (src/game/59-fixtures.js): flashlight, sweep, flash sale, freeze / late truck,
# rush delivery, send it back, clearout / heart refill, happy hour, second wind, and a last cell no tile uses. Each
# cell's ink is traced with potrace like the 48 (trace.py): one even-odd path in a 100 x 100 box, longest side 88, written
# to fixtures-traced.json ({id: path}) for FIX_SVG in src/data/icons.js; tests/pictures.py gates them.
import numpy as np, os, json
from PIL import Image
import cv2, potrace
HERE = os.path.dirname(os.path.abspath(__file__))
IDS = ['torch', 'sweep', 'flash', 'freeze', 'late', 'rushdel', 'back', 'clearout', 'refill', 'happy', 'second', None]

def cells(ink):
    # each connected piece of ink goes to the cell (4 x 3, even) its center falls in
    H, W = ink.shape
    n, lab, stats, cent = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
    out = [[] for _ in range(12)]
    for i in range(1, n):
        if stats[i][4] < 30: continue
        cx, cy = cent[i]; out[min(2, int(cy / (H / 3))) * 4 + min(3, int(cx / (W / 4)))].append(i)
    return lab, out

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

im = np.array(Image.open(os.path.join(HERE, 'fixtures-sheet.png')).convert('L'))
lab, cl = cells(im < 128)
paths = {IDS[k]: trace(np.isin(lab, ids)) for k, ids in enumerate(cl) if ids and IDS[k]}
json.dump(paths, open(os.path.join(HERE, 'fixtures-traced.json'), 'w'))

print(len(paths), 'silhouettes,', sum(len(p) for p in paths.values()), 'path chars')
