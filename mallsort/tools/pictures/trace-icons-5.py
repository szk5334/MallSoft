# The fifth icon sheet (Dec 15, Seth's ChatGPT): a 5 x 2 sheet of black silhouettes (icons-sheet-5.png) for what had
# plain geometric stand-ins: the Night Crew (FIX_SVG.night), Rehome a color, Repack a bay, the museum's mark (curate),
# the album, Reissue, Share, the camera, Clank and the robots' beacons (bcnbot). Traced as trace-icons-3.py traces its
# sheet, into icons-5.json ({name: path}) for src/data/icons.js.
import numpy as np, os, json
from PIL import Image
import cv2, potrace
HERE = os.path.dirname(os.path.abspath(__file__))
COLS, ROWS = 5, 2
NAMES = ['night', 'rehome', 'repack', 'curate', 'album', 'reissue', 'share', 'camera', 'clank', 'bcnbot']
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
ink = np.array(Image.open(os.path.join(HERE, 'icons-sheet-5.png')).convert('L')) < 128
H, W = ink.shape
n, lab, stats, cent = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
cells = [[] for _ in range(COLS * ROWS)]
for i in range(1, n):
    if stats[i][4] < 30: continue
    cx, cy = cent[i]; cells[min(ROWS - 1, int(cy / (H / ROWS))) * COLS + min(COLS - 1, int(cx / (W / COLS)))].append(i)
out = {nm: trace(np.isin(lab, cells[k])) for k, nm in enumerate(NAMES)}
json.dump(out, open(os.path.join(HERE, 'icons-5.json'), 'w'))
print(len(out), 'icons,', sum(len(v) for v in out.values()), 'path chars;', 'pieces:', {nm: len(cells[k]) for k, nm in enumerate(NAMES)})
