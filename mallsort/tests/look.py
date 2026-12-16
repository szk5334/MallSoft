# The look: Catppuccin Mocha only, Windows 95 in its colours with striped
# title bars, its own tile colours (every pair of the 11 colours at least ΔE2000 16.0 apart, every colour at least 12 from another dimmed, four named pairs at least 20, every picture at least 2.36:1 on its tile:
# the game's first palette's marks) and a flower paper under the floor, the drawer, the orders list and the box.
import itertools, math, json
from lib import *

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)
def lab(h):
    r, g, b = [(lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]
    X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047; Y = 0.2126 * r + 0.7152 * g + 0.0722 * b; Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    t = lambda v: v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116
    return 116 * t(Y) - 16, 500 * (t(X) - t(Y)), 200 * (t(Y) - t(Z))
def de2000(c1, c2):
    (L1, a1, b1), (L2, a2, b2) = lab(c1), lab(c2)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2); Cb = (C1 + C2) / 2; G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2; C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1, h2 = math.degrees(math.atan2(b1, a1p)) % 360, math.degrees(math.atan2(b2, a2p)) % 360
    dL, dC, dh = L2 - L1, C2p - C1p, h2 - h1
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2)); Lb, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hb = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2
    if C1p * C2p == 0: hb = h1 + h2
    T = 1 - 0.17 * math.cos(math.radians(hb - 30)) + 0.24 * math.cos(math.radians(2 * hb)) + 0.32 * math.cos(math.radians(3 * hb + 6)) - 0.2 * math.cos(math.radians(4 * hb - 63))
    SL = 1 + 0.015 * (Lb - 50) ** 2 / math.sqrt(20 + (Lb - 50) ** 2); SC, SH = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    RT = -2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hb - 275) / 25) ** 2)))
    return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        await pg.click('#menuB'); await pg.wait_for_timeout(100); await pg.click('#mO'); await pg.wait_for_timeout(100)
        t = await pg.inner_text('#ovc')
        c('Look' not in t and not await g("!!document.querySelector('#mL')") and 'inset' in await g("getComputedStyle(document.querySelector('#menuB')).boxShadow"), "Options has no Look: Mocha is the only one, the Windows 95 way")
        await g("__wh.closeOv()")
        for old in ['latte', 'frappe', 'maple']:
            await g(f"localStorage.setItem('stockroom.theme','{old}')"); await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(200)
            c(await g("__wh.COLS[0]===__wh.MOCHA.pal.cols[0]&&getComputedStyle(document.body).getPropertyValue('--face').trim()===__wh.MOCHA.w.face"), f"a phone that had another look ({old}) gets Mocha")
        px = await g("""(()=>{const cv=document.querySelector('#c'),x=cv.getContext('2d'),d=devicePixelRatio;
          return Array.from(x.getImageData(Math.round(1*d),Math.round(innerHeight/2*d),1,1).data.slice(0,3))})()""")
        c(px == [49, 50, 68], f"the canvas: Mocha's face around the floor {px}")
        await g("__wh.closeOv()"); await g(BLANK)
        # 📋 counts the orders in its list
        await g("(()=>{const w=__wh,G=w.G;w.startRush(false);w.closeOv();G.phaseT=99;G.items[0]=0;G.cnt[0]=2;G.items[1]=1;G.cnt[1]=3;w.HS.forEach((h,i)=>{h.cust=i<3?{order:[{p:i%2,n:1+i,got:0}],t:0,t3:60}:null;if(i<3)h.open=true})})()"); await pg.wait_for_timeout(300)
        r = await g("[document.querySelector('#callB b')?.textContent, document.querySelectorAll('#boardS .br').length]")
        c(r[0] == '3' and r[1] == 3, f"📋 shows how many orders are in its list (three customers at the counter) {r}")
        # the orders list's rows fit inside it
        r = await g("(()=>{const b=document.querySelector('#boardS').getBoundingClientRect(),rs=[...document.querySelectorAll('#boardS .br')].map(e=>e.getBoundingClientRect());return[rs.every(x=>x.bottom<=b.bottom+0.5&&x.top>=b.top-0.5),Math.round(document.querySelector('#boardS .br img').getBoundingClientRect().width)]})()")
        c(r[0] and r[1] >= 40, f"the first three orders all show at once, their pictures shrunk to fit {r}")
        # an empty box looks like an empty orders list (the same field, each on a paper of its own)
        M = "(q=>{const e=document.querySelector(q),r=e.getBoundingClientRect(),cs=getComputedStyle(e);return [Math.round(r.height),Math.round(r.width),cs.backgroundImage,cs.boxShadow]})"
        await g("__wh.G.box=[];__wh.HS.forEach(h=>{h.cust=null;h.cd=1e9});__wh.endRush(false);__wh.closeOv();__wh.G.phase='stock';__wh.G.phaseT=1e6"); await pg.wait_for_timeout(300); await g("__wh.closeOv();if(__wh.panel!=='board')__wh.setPanel('board')"); await pg.wait_for_timeout(100)
        await pg.click('#boxB'); await pg.wait_for_timeout(200); a = await g(M + "('#tray .plist')"); ta = await pg.inner_text('#tray .plist')
        await pg.click('#callB'); await pg.wait_for_timeout(200); b2 = await g(M + "('#boardS')")
        c(a[:2] == b2[:2] and a[3] == b2[3] and 'Nothing in the box' in ta and 'url(' in a[2] and 'url(' in b2[2] and a[2] != b2[2], f"an empty box looks like an empty orders list, each on a flower paper of its own {a[:2]} {b2[:2]}")
        # ---- Mocha: Windows 95 in its colours, its tile colours far enough apart and readable, its paper
        k = await g("(()=>{const k=__wh.MOCHA,cs=q=>getComputedStyle(document.querySelector(q));return {pal:k.pal,w:k.w,cols:__wh.COLS.slice(),fg:[...Array(11).keys()].map(b=>__wh.FG(b)),cls:document.body.className,face:cs('body').getPropertyValue('--face').trim(),after:getComputedStyle(document.querySelector('#boardP h4'),'::after').backgroundImage,st:cs('body').getPropertyValue('--st0')}})()")
        cols = k['cols']
        dmin = min((de2000(a, b), i, j) for (i, a), (j, b) in itertools.combinations(enumerate(cols), 2))
        pic = min(contrast(cc, f) for cc, f in zip(cols, k['fg']))
        # a walled-in pile has the floor's Mantle at 30% over it
        dmin11 = min((de2000(a, b), i, j) for (i, a), (j, b) in itertools.combinations(enumerate(cols), 2))
        mantle = k['w']['sh']; dim = lambda h: '#' + ''.join(f'{round(int(h[i:i + 2], 16) * 0.7 + int(mantle[i:i + 2], 16) * 0.3):02x}' for i in (1, 3, 5))
        ddim = min((de2000(a, dim(b)), i, j) for i, a in enumerate(cols) for j, b in enumerate(cols) if i != j)
        named = [de2000(cols[10], cols[2]), de2000(cols[10], cols[7])]
        c(k['cols'] == k['pal']['cols'] and k['face'] == k['w']['face'], "Windows 95 in Mocha's colours, with its tile colours")
        c('linear-gradient' in k['after'] and k['st'].strip() != '', "title bars carry the pastel stripes")
        pp = await g("(()=>{const n=__wh.bayName(0),ok=__wh.papersOK();return [n,ok.includes(n),ok.length,!!__wh.TH.paper,__wh.TH.paperFade,__wh.TH.paperTint]})()")
        c(pp[1] and pp[2] == 36 and pp[3] and pp[4] == 0.3 and pp[5] == '#f3e7cf', f"a flower paper on the floor, under a 30% cream tint, from 36 {pp}")
        c(len(cols) == 11 and dmin11[0] >= 16.0 and pic >= 2.36, f"11 colours (no brown, no blank colour since blank tiles are the colours with no picture), every pair of the 11 at least ΔE 16 apart, every picture as readable (ΔE {dmin11[0]:.1f} {dmin11[1]}-{dmin11[2]}, {pic:.2f}:1)")
        c(ddim[0] >= 12.0, f"every colour at least ΔE 12 from every other colour dimmed as a walled-in pile (the floor's Mantle at 30%) ({ddim[0]:.1f} {ddim[1]}-{ddim[2]})")
        c(min(named) >= 20.0, f"the named pairs: cream–yellow and cream–pink at least ΔE 20 {[round(x, 1) for x in named]}")
        w = k['w']; tx = [contrast(w['btxt'], w['face']), contrast(w['wtxt'], w['win']), contrast(w['ttxt'], w['title']), contrast(w['hltxt'], w['hl'])]
        c(min(tx) >= 4.5, f"button, window, title bar and highlight text all readable (4.5:1) {[round(x, 2) for x in tx]}")
        # every place's paper at random each page load none muddy
        seen = set()
        for _ in range(6):
            await pg.reload(); await pg.wait_for_function('!!window.__wh'); seen.add(await g("__wh.bayName(0)"))
        c(len(seen) > 2 and not (seen & {'2D', '9D', '10D', 'KD'}), f"each page load, a paper at random {sorted(seen)}")
        # robot and unload squares on a solid plate, so they read on the bright paper (B6), at 411 and 360 wide
        for w_ in (411, 360):
            await pg.set_viewport_size({'width': w_, 'height': 829 if w_ == 411 else 740}); await pg.wait_for_timeout(300)
            px = await g("""(()=>{const w=__wh,G=w.G;G.uld=G.uld||new Array(w.N).fill(0);G.items.fill(-1);G.cnt.fill(0);const k=w.ix(3,2);G.uld[k]=1;w._prof.dirty();w._prof.draw();
              const cv=document.querySelector('#c'),r=cv.getBoundingClientRect(),S=w.S,[x,y]=w.spotXY(k),d=cv.width/r.width;
              const at=(fx,fy)=>[...cv.getContext('2d').getImageData(Math.round((x+fx*S)*d),Math.round((y+fy*S)*d),1,1).data].slice(0,3);
              const o=[at(0.16,0.5),at(0.5,0.84),at(0.84,0.3)];G.uld[k]=0;w._prof.dirty();return o})()""")
            plate = '#181825'; pr = [int(plate[i:i + 2], 16) for i in (1, 3, 5)]
            c(all(all(abs(a - b_) <= 3 for a, b_ in zip(p_, pr)) for p_ in px) and contrast('#cdd6f4', plate) >= 4.5,
              f"an unload square lies on a Mantle plate, its icon at full strength over it ({contrast('#cdd6f4', plate):.1f}:1) at {w_} wide {px}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
