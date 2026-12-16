# Photos and GIFs (the Shop): photo mode, the 📷 prompt at the big moments, the GIF maker.
from lib import *
from PIL import Image
import os

# a GIF's frames and seconds
def gif_info(path):
    im = Image.open(path); d = 0
    for i in range(im.n_frames): im.seek(i); d += im.info.get('duration', 0)
    return im.size, im.n_frames, d / 1000

# a three-bay shop with things on every bay and its robots hired (Clunk and Clink, and each bay's)
WIDE = """(()=>{const w=__wh,G=w.G;w.closeOv();G.help=false;G.stars=1e6;G.batch=12;w.syncBord();for(let i=0;i<14;i++)w.growFloor();
 G.cards.clunk=1;w.hireBot();G.cards.clink=1;w.hireClink();w.ensureBayCards();
 const kp=w.knownProds().slice(0,12);let i=0;for(let k=0;k<w.FN;k++){if(w.botSq(k)||G.items[k]!==-1)continue;if(i++%3===0){G.items[k]=kp[i%kp.length];G.cnt[k]=2}}
 G.box=[];G.phase='stock';G.phaseT=1e9;w.tidyReset();w._prof.dirty();return w.W})()"""
# a pixel of a canvas, in its own pixels
PX = "((c,x,y)=>Array.from(c.getContext('2d').getImageData(Math.round(x),Math.round(y),1,1).data))"


async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 411, 829)
        await pg.evaluate(BLANK)
        c(await pg.is_visible('#phoB'), '📷 on the bar in the Shop')
        await pg.click('#menuB'); await pg.wait_for_timeout(100)
        c(await pg.locator('#mPh').count() == 1, '☰ has Photo')
        await pg.click('#mPh'); await pg.wait_for_timeout(200)
        st = await pg.evaluate("""(()=>{const w=__wh,v=s=>getComputedStyle(document.querySelector(s)).visibility;
          return {on:!!w.PHOTO,out:w.robotsOut,ov:!document.querySelector('#ov').classList.contains('hidden'),hud:v('#hud'),dock:v('#dock'),bot:v('#bot'),rb:v('#rb'),mv:v('#mv'),pho:!document.querySelector('#pho').classList.contains('hidden'),seg:!!document.querySelector('#phW')}})()""")
        c(st['on'] and st['pho'] and not st['ov'], f'☰ → Photo: photo mode, the menu shut ({st})')
        c(st['hud'] == st['dock'] == st['bot'] == st['rb'] == st['mv'] == 'hidden', 'the bar, the dock, the moving piles and the robots step aside')
        c(st['out'], 'the robots are out of the picture (their squares show their heads)')
        c(not st['seg'], 'one bay: no Whole floor choice')
        # the game waits: its clock and the put-away's clock stand still
        await pg.evaluate("(()=>{const G=__wh.G;G.phaseT=60;window.__ct=G.ct})()")
        await pg.wait_for_timeout(1200)
        t = await pg.evaluate("[__wh.G.ct-__ct,__wh.G.phaseT]")
        c(t[0] == 0 and t[1] == 60, f'the game waits in photo mode (clock moved {t[0]:.2f}, put-away {t[1]})')
        # a tap on the floor takes nothing
        await pg.evaluate("(()=>{const G=__wh.G;G.items[8]=__wh.knownProds()[0];G.cnt[8]=3;__wh._prof.dirty()})()")
        r = await pg.evaluate("__wh.floorRect()")
        await pg.mouse.click(r['x'] + r['s'] * 1.5, r['y'] + r['s'] * 1.5); await pg.wait_for_timeout(150)
        c(await pg.evaluate("__wh.G.hand.length===0&&__wh.G.cnt[8]===3"), 'a tap on the floor in photo mode takes nothing')
        # the stamp
        c(await pg.evaluate("__wh.stampText()") == 'Day 2', f'the stamp: the day ({await pg.evaluate("__wh.stampText()")})')
        s = await pg.evaluate("(()=>{const T=__wh.TD,k=[T.spot,T.conn,T.whole];T.spot=true;T.conn=true;T.whole=new Set([0,3]);const s=__wh.stampText();[T.spot,T.conn,T.whole]=k;return s})()")
        c(s == 'Day 2 · Spotless · Connected · 2 whole colors', f'the stamp says what is true ({s})')
        c(await pg.evaluate("document.querySelector('#phS').textContent") == 'Day 2', 'photo mode shows the stamp')
        # the photo: the floor on screen and the stamp's strip, at twice the CSS size
        d = await pg.evaluate("""(()=>{const w=__wh,f=w.floorRect(),c=w.floorShot(w.PHOTO_U,false);return {w:c.width,h:c.height,ew:Math.round((7*f.s+6)*2),eh:Math.round((7*f.s+6+Math.round(Math.max(16,f.s*0.36)))*2)}})()""")
        c(d['w'] == d['ew'] and d['h'] == d['eh'], f'the photo: the floor on screen and its strip, twice its size ({d})')
        # the shot leaves the screen's own drawing alone: no repaint of the still floor, the view unchanged
        n = await pg.evaluate("(()=>{const w=__wh,P=w._prof,a=P.paintN,v=w.VIEWF;w.floorShot(2,false);return [P.paintN-a,w.VIEWF===v]})()")
        c(n == [0, True], f'a photo leaves the screen alone ({n})')
        # Take the photo: saved as a PNG where there's no share sheet
        async with pg.expect_download() as dl:
            await pg.click('#phP')
        f = await dl.value
        c(f.suggested_filename == 'Stockroom day 2.png', f'Take the photo saves "{f.suggested_filename}"')
        path = await f.path(); head = open(path, 'rb').read(8)
        c(head == b'\x89PNG\r\n\x1a\n', 'it is a PNG')
        await pg.click('#phX'); await pg.wait_for_timeout(200)
        st = await pg.evaluate("(()=>{const w=__wh;return {on:!!w.PHOTO,out:w.robotsOut,hud:getComputedStyle(document.querySelector('#hud')).visibility,pho:document.querySelector('#pho').classList.contains('hidden')}})()")
        c(not st['on'] and not st['out'] and st['hud'] == 'visible' and st['pho'], f'Done: back to the game ({st})')
        await pg.wait_for_timeout(600)
        c(await pg.evaluate("__wh.G.ct-__ct") > 0.3, 'the game runs again')

        # three bays: the whole floor, the rack under Bay 1 only
        await pg.evaluate(WIDE)
        await pg.click('#phoB'); await pg.wait_for_timeout(200)
        c(await pg.locator('#phW').count() == 1, 'more than a bay: On screen · Whole floor')
        await pg.click('#phW [data-w="1"]')
        c(await pg.evaluate("__wh.PHOTO.whole"), 'Whole floor picked')
        d = await pg.evaluate("""(()=>{const w=__wh,f=w.floorRect(),c=w.floorShot(1,true,{read:true}),g=c.getContext('2d');
          // the rack's orange edge along the top of its row: how much of each bay's stretch has it
          const edge=b=>{const a=g.getImageData(Math.round(3+(b*7+0.5)*f.s),Math.round(3+6*f.s),Math.round(6*f.s),4).data;let n=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-240)<30&&Math.abs(a[i+1]-140)<30&&Math.abs(a[i+2]-50)<40)n++;return n/(a.length/4)};
          return {w:c.width,ew:Math.round(21*f.s+6),rack:[edge(0),edge(1),edge(2)]}})()""")
        c(d['w'] == d['ew'], f'the whole floor: every bay side by side ({d["w"]} px)')
        q = d['rack']
        c(q[0] > 0.15 and q[1] < 0.02 and q[2] < 0.02, f'the clearance rack under Bay 1 only (its orange edge: {[round(x, 2) for x in q]})')
        async with pg.expect_download() as dl:
            await pg.click('#phP')
        f = await dl.value
        c(f.suggested_filename == 'Stockroom day 2 whole floor.png', f'the whole floor saves "{f.suggested_filename}"')
        # robots out: Clunk on his square, and the photo's square still shows his head (the screen's doesn't, under him)
        h = await pg.evaluate("""(()=>{const w=__wh,G=w.G;w.setViewF(0);const q=w.sqOf(G.bot),x=w.kx(q),y=w.ky(q);G.bot.x=x+0.5;G.bot.y=y+0.5;
          const f=w.floorRect(),light=(c,x0,y0,s,d)=>{const a=c.getContext('2d').getImageData(Math.round(x0*d),Math.round(y0*d),Math.round(s*d),Math.round(s*d)).data;let n=0;for(let i=0;i<a.length;i+=4)if(a[i]>180&&a[i+1]>180&&a[i+2]>180)n++;return n};
          w._prof.dirty();w._prof.draw();
          const sh=w.floorShot(1,false,{read:true,stamp:false}),scr=document.querySelector('#c'),D=w.DPR,s=f.s*0.4,ox=(x+0.3)*f.s,oy=(y+0.3)*f.s;
          return [light(sh,3+ox,3+oy,s,1),light(scr,f.x+ox,f.y+oy,s,D)]})()""")
        c(h[0] > 20, f'a robot at home: the photo square shows his head ({h[0]} light pixels)')
        await pg.click('#phX')

        # ---- the 📷 prompt at the big moments ----
        await pg.evaluate(BLANK)
        MOM = """(spec,box)=>{const w=__wh,G=w.G,TD=w.TD,id=(c,g)=>w.wholeId(c,g,0);w.MKEEP=null;w.chipHide();G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=box?[[id(2,9),1]]:[];
          w.tidyReset();TD.t=0;w.tidyEval(1);for(const [k,c,g] of spec){G.items[k]=id(c,g);G.cnt[k]=2}TD.cool.clear();TD.t=0;w.tidyEval(1);const m=w.MKEEP;
          return m&&{kind:m.kind,name:m.name,dur:m.dur,stamp:m.stamp,glow:m.glow.length,snap:[m.snap.width,m.snap.height]}}"""
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        c(m and m['kind'] == 'whole' and m['name'] == 'Pink, whole' and m['glow'] > 0, f'a whole color is kept for its prompt ({m})')
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2],[17,7,3],[24,3,1]],false)")
        c(m and m['kind'] == 'spotless' and m['stamp'].startswith('Day 2 · Spotless'), f'Spotless is kept, its stamp what was true ({m and m["stamp"]})')
        m = await pg.evaluate(f"({MOM})([[14,7,1],[15,7,2],[16,7,3],[17,5,3],[18,5,4],[19,5,5]],true)")
        c(m and m['kind'] == 'connected' and m['dur'] > 2, f'the connected floor is kept ({m})')
        r = await pg.evaluate("__wh.floorRect()")
        c(m and m['snap'] == [round((7 * r['s'] + 6) * 2), round((7 * r['s'] + 6 + round(max(16, r['s'] * 0.36))) * 2)], f'it keeps a photo of the floor as it was ({m and m["snap"]})')
        n = await pg.evaluate(f"({MOM})([[15,7,1]],true)")
        c(n is None, 'a plain sorted line: no prompt')
        # the chip: in once the glow is over, gone 8 s later
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        vis = "(document.querySelector('#phC')?getComputedStyle(document.querySelector('#phC')).visibility:'none')"
        await pg.wait_for_timeout(300)
        c(await pg.evaluate(vis) == 'hidden', 'the 📷 chip waits for the glow to end')
        await pg.wait_for_timeout(int(m['dur'] * 1000) + 400)
        c(await pg.evaluate(vis) == 'visible', 'then it shows')
        ch = await pg.evaluate("(()=>{const b=document.querySelector('#phC').getBoundingClientRect(),f=__wh.floorRect();return [b.width,b.height,Math.round(b.right),Math.round(f.x+7*f.s),b.top>=f.y]})()")
        c(ch[0] == 44 and ch[1] == 44 and abs(ch[2] - ch[3]) <= 6 and ch[4], f"at the floor's top-right corner, 44 px ({ch})")
        await pg.wait_for_timeout(8300)
        c(await pg.evaluate(vis) == 'none', 'gone 8 s later')
        # a press and drag moves the chip and opens nothing; held, it doesn't fade; let go, its 8 s start again; the
        # next chip comes up where it was left; a jiggle under 8 px is still a tap
        await pg.evaluate("localStorage.removeItem('stockroom.phc')")
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        await pg.wait_for_timeout(int(m['dur'] * 1000) + 400)
        b0 = await pg.evaluate("(()=>{const b=document.querySelector('#phC').getBoundingClientRect();return[b.x+22,b.y+22]})()")
        await pg.mouse.move(*b0); await pg.mouse.down()
        for i in range(1, 11): await pg.mouse.move(b0[0] - 18 * i, b0[1] + 30 * i)
        await pg.wait_for_timeout(8500)
        held = await pg.evaluate("(()=>{const b=document.querySelector('#phC');return b?[Math.round(b.getBoundingClientRect().x),Math.round(b.getBoundingClientRect().y),getComputedStyle(b).visibility,getComputedStyle(b).opacity]:null})()")
        await pg.mouse.up(); await pg.wait_for_timeout(200)
        r = await pg.evaluate("[__wh.ovOpen(),!!document.querySelector('#phC'),localStorage.getItem('stockroom.phc')]")
        c(held and abs(held[0] - (b0[0] - 22 - 180)) <= 2 and abs(held[1] - (b0[1] - 22 + 300)) <= 2 and held[2] == 'visible' and held[3] == '1', f"a press and drag moves the chip with the finger, and it stays while held past its 8 s ({held})")
        c(r[0] is False and r[1] and r[2], f"let go: no card opens, the chip stays, its place kept on the phone ({r})")
        await pg.wait_for_timeout(6500)
        c(await pg.evaluate(vis) == 'visible', 'still there 6.5 s after it was let go')
        await pg.wait_for_timeout(2000)
        c(await pg.evaluate(vis) == 'none', '…and gone 8 s after')
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        await pg.wait_for_timeout(int(m['dur'] * 1000) + 400)
        b1 = await pg.evaluate("(()=>{const b=document.querySelector('#phC').getBoundingClientRect();return[Math.round(b.x),Math.round(b.y)]})()")
        c(abs(b1[0] - held[0]) <= 1 and abs(b1[1] - held[1]) <= 1, f"the next chip comes up where it was left ({b1} {held[:2]})")
        await pg.mouse.move(b1[0] + 22, b1[1] + 22); await pg.mouse.down(); await pg.mouse.move(b1[0] + 26, b1[1] + 25); await pg.mouse.up(); await pg.wait_for_timeout(150)
        c(await pg.evaluate("__wh.ovOpen()&&!document.querySelector('#phC')"), 'a tap that jiggles under 8 px still opens its card')
        await pg.evaluate("__wh.closeOv()")
        # by touch, as on a phone
        m = await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        await pg.wait_for_timeout(int(m['dur'] * 1000) + 400)
        cdp = await pg.context.new_cdp_session(pg)
        t = lambda kind, x, y: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
        x0, y0 = b1[0] + 22, b1[1] + 22
        await t('touchStart', x0, y0)
        for i in range(1, 8): await t('touchMove', x0 + 10 * i, y0 - 20 * i); await pg.wait_for_timeout(16)
        await t('touchEnd', 0, 0); await pg.wait_for_timeout(250)
        r = await pg.evaluate("(()=>{const b=document.querySelector('#phC');return[__wh.ovOpen(),b?Math.round(b.getBoundingClientRect().x):null,b?Math.round(b.getBoundingClientRect().y):null]})()")
        c(r[0] is False and r[1] is not None and abs(r[1] - (b1[0] + 70)) <= 3 and abs(r[2] - (b1[1] - 140)) <= 3, f"a touch drag moves it too, no card ({r})")
        await pg.evaluate("__wh.chipHide();localStorage.removeItem('stockroom.phc')")
        # a tap: the card, the photo, the GIF of the glow
        m = await pg.evaluate(f"({MOM})([[14,7,1],[15,7,2],[16,7,3],[17,5,3],[18,5,4],[19,5,5]],true)")
        await pg.wait_for_timeout(int(m['dur'] * 1000) + 400)
        await pg.click('#phC'); await pg.wait_for_timeout(150)
        c(await pg.evaluate("document.querySelector('#ovc h2').textContent.trim()") == 'The connected floor', 'a tap opens its card')
        c(await pg.evaluate("!document.querySelector('#phC')"), 'the chip goes')
        async with pg.expect_download() as dl:
            await pg.click('#mkP')
        f = await dl.value
        c(f.suggested_filename == 'Stockroom day 2 connected.png', f'Photo saves "{f.suggested_filename}"')
        await pg.click('#mkG')
        await pg.wait_for_function("document.querySelector('#mkG')&&!document.querySelector('#mkG').disabled", timeout=60000)
        t = await pg.evaluate("document.querySelector('#mkG').textContent")
        c('Share the GIF' in t and 'MB' in t, f'GIF of the glow: made, then Share the GIF with its size ({t.strip()})')
        async with pg.expect_download() as dl:
            await pg.click('#mkG')
        f = await dl.value; data = open(await f.path(), 'rb').read()
        c(f.suggested_filename == 'Stockroom day 2 connected.gif' and data[:6] == b'GIF89a', f'it saves "{f.suggested_filename}", a GIF')
        frames = data.count(b'\x21\xf9\x04')
        c(frames >= 10, f'its frames: the moment played again ({frames} frames, {len(data) // 1024} kB, {m["dur"]:.1f} s)')
        await pg.click('#mkX')
        # photo mode takes the chip away; a run keeps nothing
        await pg.evaluate(f"({MOM})([[15,7,1],[16,7,2]],true)")
        await pg.click('#phoB'); await pg.wait_for_timeout(100)
        c(await pg.evaluate("!document.querySelector('#phC')"), 'photo mode takes the chip away')
        await pg.click('#phX')
        # ---- the GIF maker ----
        await pg.evaluate("__wh.setViewF(0)"); await pg.wait_for_timeout(500)
        await pg.click('#phoB'); await pg.wait_for_timeout(150)
        c(await pg.locator('#phG5').count() == 1 and await pg.locator('#phG10').count() == 1, 'photo mode: a GIF while you play, 5 s or 10 s')
        # Clunk on an empty spot in sight, to find him in the first frame
        bot = await pg.evaluate("""(()=>{const w=__wh,G=w.G;let k=-1;for(let y=2;y<5&&k<0;y++)for(let x=1;x<6;x++){const q=y*w.W+x;if(G.items[q]===-1&&!w.botSq(q)){k=q;break}}
          G.bot.x=w.kx(k)+0.5;G.bot.y=w.ky(k)+0.5;G.bot.on=false;const f=w.floorRect(),[sx,sy]=w.w2s(G.bot.x,G.bot.y);return {x:sx-(f.x-3),y:sy-(f.y-3)+0.1*0.46*f.s}})()""")
        await pg.click('#phG5'); await pg.wait_for_timeout(1200)
        r = await pg.evaluate("(()=>{const w=__wh,b=document.querySelector('#phoB');return {photo:!!w.PHOTO,rec:!!w.REC,secs:w.REC&&w.REC.secs,whole:w.REC&&w.REC.whole,cls:b.classList.contains('rec'),txt:b.textContent,hud:getComputedStyle(document.querySelector('#hud')).visibility}})()")
        c(not r['photo'] and r['rec'] and r['secs'] == 5 and not r['whole'] and r['hud'] == 'visible', f'5 s: photo mode closes, the game plays on, recording ({r})')
        c(r['cls'] and r['txt'] in ('●4', '●5'), f'📷 turns red and counts down ({r["txt"]})')
        # the menu up: the game waits, and so does the recording
        await pg.click('#menuB'); await pg.wait_for_timeout(150)
        t0 = await pg.evaluate("__wh.REC.t")
        await pg.wait_for_timeout(1500)
        t1 = await pg.evaluate("__wh.REC.t")
        c(t1 == t0, f'the menu up: no frames, the GIF waits too ({t0:.2f} → {t1:.2f})')
        await pg.click('#menuB')
        await pg.wait_for_function("!__wh.REC&&document.querySelector('#rgS')&&!document.querySelector('#ov').classList.contains('hidden')", timeout=30000)
        p_ = await pg.evaluate("document.querySelector('#ovc p').textContent")
        c(p_.startswith('5 s of the floor ·') and 'MB' in p_, f'done: Your GIF ({p_})')
        async with pg.expect_download() as dl:
            await pg.click('#rgS')
        f = await dl.value; path = await f.path()
        c(f.suggested_filename == 'Stockroom day 2 floor.gif' and open(path, 'rb').read(6) == b'GIF89a', f'Share the GIF saves "{f.suggested_filename}"')
        (w, h), n, secs = gif_info(path)
        fr = await pg.evaluate("__wh.floorRect()")
        c(w == round(7 * fr['s'] + 6) and abs(secs - 5) < 0.35, f'the floor on screen, 5 s ({w}×{h}, {n} frames, {secs:.2f} s)')
        c(n <= 3, f'a floor holding still: its frames fold into one another ({n} frames, {os.path.getsize(path) // 1024} kB)')
        im = Image.open(path).convert('RGB'); px = im.getpixel((round(bot['x']), round(bot['y'])))
        c(px[0] > 150 and 60 < px[1] < 170 and px[2] < 120, f'the robots are in the GIF (Clunk orange in its first frame: {px})')
        await pg.click('#rgX')
        # the whole floor, stopped early by a tap on 📷
        # Clunk at work this time (the box to unpack), so the frames change
        await pg.evaluate("(()=>{const w=__wh,G=w.G,kp=w.knownProds().slice(0,6);G.bot.on=true;G.box=[];for(let j=0;j<12;j++)G.box.push([kp[j%6],2])})()")
        await pg.click('#phoB'); await pg.click('#phW [data-w="1"]'); await pg.click('#phG10'); await pg.wait_for_timeout(1600)
        sh = await pg.evaluate("[__wh.REC.shots,__wh.REC.t]")
        c(abs(sh[0] / sh[1] - 12) < 2.5, f'12 frames a second of play ({sh[0]} in {sh[1]:.2f} s)')
        await pg.click('#phoB')
        await pg.wait_for_function("document.querySelector('#rgS')&&!document.querySelector('#ov').classList.contains('hidden')", timeout=10000)
        p_ = await pg.evaluate("document.querySelector('#ovc p').textContent")
        c(p_.startswith(('1 s', '2 s')) and 'the whole floor' in p_, f'a tap on 📷 stops it early ({p_})')
        async with pg.expect_download() as dl:
            await pg.click('#rgS')
        f = await dl.value; (w, h), n, secs = gif_info(await f.path())
        ew = round(min(1, await pg.evaluate("__wh.REC_W") / (21 * fr['s'] + 6)) * (21 * fr['s'] + 6))
        c(f.suggested_filename == 'Stockroom day 2 whole floor.gif' and w == ew and secs < 2.5, f'the whole floor: every bay ({w} px wide, {secs:.2f} s)')
        c(n > 3, f'Clunk at work: the frames change ({n} frames in {secs:.2f} s, {os.path.getsize(await f.path()) // 1024} kB)')
        await pg.click('#rgX')
        c(await pg.evaluate("__wh.REC===null"), 'nothing records once it is done')
        c(not errs, f'no page errors ({errs[:2]})')
        await b.close()
    c.done()

run(main)
