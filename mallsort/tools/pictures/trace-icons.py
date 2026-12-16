# The game's own icons in place of emoji, from two 4 x 4 sheets of black silhouettes Seth had ChatGPT draw
# (icons-sheet-1.png, icons-sheet-2.png; the second's last two cells empty). Each cell's ink is traced with potrace like
# the 48 (trace.py): one even-odd path in a 100 x 100 box, longest side 88, written to icons.json ({name: path}) for
# ICONS in src/data/icons.js.
import numpy as np, os, json
from PIL import Image
import cv2, potrace
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = [['cart', 'box', 'orders', 'robot', 'nap', 'stopwatch', 'bell', 'truck', 'abacus', 'beach', 'wave', 'heart', 'broken', 'flame', 'sparkle', 'medal'],
         ['install', 'disk', 'gear', 'joystick', 'calendar', 'shop', 'party', 'stop', 'tag', 'arm', 'pancakes', 'bulb', 'handshake', 'alarm']]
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
out = {}
for sheet, names in zip(['icons-sheet-1.png', 'icons-sheet-2.png'], NAMES):
    ink = np.array(Image.open(os.path.join(HERE, sheet)).convert('L')) < 128
    H, W = ink.shape
    n, lab, stats, cent = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
    cells = [[] for _ in range(16)]
    for i in range(1, n):
        if stats[i][4] < 30: continue
        cx, cy = cent[i]; cells[min(3, int(cy / (H / 4))) * 4 + min(3, int(cx / (W / 4)))].append(i)
    for k, nm in enumerate(names): out[nm] = trace(np.isin(lab, cells[k]))
json.dump(out, open(os.path.join(HERE, 'icons.json'), 'w'))
print(len(out), 'icons,', sum(len(v) for v in out.values()), 'path chars')
