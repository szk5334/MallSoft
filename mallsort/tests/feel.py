# The feedback: what you see (dust, a full pile's squash, perfect services, the 🔥 combo, the stars' green bounce and
# gold hundred).
from lib import *
FX = "(s=>document.querySelectorAll('#fx '+s).length)"
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # no Vibration switch in Options
        r = await g("""(async()=>{const q=s=>document.querySelector(s),wait=()=>new Promise(r=>setTimeout(r,60));q('#menuB').click();await wait();
          [...document.querySelectorAll('#ovc button')].find(b=>/Options/.test(b.textContent)).click();await wait();
          const a=[!q('#mV'),![...document.querySelectorAll('#ovc button')].some(b=>/Vibrat/.test(b.textContent)),!!q('#mCf')];q('#oX').click();await wait();__wh.closeOv();
          const w=__wh,G=w.G,p=w.knownProds()[0];G.items[10]=p;G.cnt[10]=2;G.hand=[];w.floorTap(10%w.W,1);w.floorTap(5,2);return[...a,'buzz' in w,'HAP' in w]})()""")
        c(r == [True, True, True, False, False], f"Options has no Vibration switch any more (the rest stay); pick-ups and put-downs only click {r}")
        # a full pile: a thunk, the squash; dust from an emptied spot
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[1],k=3*w.W+3;G.items[k]=p;G.cnt[k]=2;G.hand=[p,p];w.addAt(k);
          return[G.cnt[k],w.SQ.has(k)||[...document.querySelectorAll('#fx .fxtile')].length>0]})()""")
        await pg.wait_for_timeout(500)
        c(r[0] == 4, f"filling a pile to its cap {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[1],k=4*w.W+1;G.items[k]=p;G.cnt[k]=3;G.hand=[p];w.SQ.clear();w.putAt(4*w.W+2);G.hand=[p];w.addAt(k);
          return new Promise(res=>setTimeout(()=>res([w.SQ.has(k),w.SQ.has(4*w.W+2)]),330))})()""")
        c(r == [True, False], f"…and squashes (a pile not filled doesn't) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[2],k=5*w.W+5;G.hand=[];G.items[k]=p;G.cnt[k]=1;const n0=document.querySelectorAll('#fx .fxdust').length;w.floorTap(5,5);
          return[G.items[k],document.querySelectorAll('#fx .fxdust').length-n0]})()""")
        c(r[0] == -1 and r[1] >= 4, f"emptying a spot puffs dust {r}")
        # shoving: pushed piles trail dust; a merge taps
        r = await g("""(()=>{const w=__wh,G=w.G,[p,q]=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.items[14]=p;G.cnt[14]=1;G.items[15]=q;G.cnt[15]=1;
          const n0=document.querySelectorAll('#fx .fxdust').length;w.digShove(14,[1,0]);return[G.items[15],G.items[16],document.querySelectorAll('#fx .fxdust').length-n0]})()""")
        c(r[2] >= 6, f"a shove: each pile pushed along trails a puff of dust {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items.fill(-1);G.cnt.fill(0);G.items[21]=p;G.cnt[21]=2;G.items[22]=p;G.cnt[22]=2;
          const [x,y]=w.w2s(0.5,3.5),[x2]=w.w2s(1.5,3.5);return[x,y,x2]})()""")
        await pg.mouse.move(r[0], r[1]); await pg.mouse.down()
        for i in range(1, 9): await pg.mouse.move(r[0] + (r[2] - r[0]) * i / 8, r[1]); await pg.wait_for_timeout(16)
        await pg.mouse.up(); await pg.wait_for_timeout(120)
        r = await g("__wh.G.cnt[22]")
        c(r == 4, f"like piles shoved together merge {r}")
        # services
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];w.CF.length=0;w.startRush(false);G.items.fill(-1);G.cnt.fill(0);G.items[0]=p;G.cnt[0]=4;w.HS.forEach(h=>{h.cust=null;h.cd=999});
          const wait=ms=>new Promise(r=>setTimeout(r,ms));return(async()=>{w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:0,t3:99};G.hand=[p];await wait(120);w.serveAt(0);const a=w.comboNow();
          w.HS[0].cust={order:[{p,n:1,got:0}],t:0,t3:99};G.hand=[p];await wait(120);w.serveAt(0);
          return[a,w.comboNow()]})()})()""")
        await pg.wait_for_timeout(120)
        f = await g(f"[{FX}('.fxstamp'),__wh.CF.filter(p=>p.k==='c').length,icText(document.querySelector('#combo')),document.querySelector('#combo').classList.contains('hidden')]")
        c(r[0] == 1 and f[0] >= 1 and f[1] >= 160, f"a perfect service: 80 chips of confetti each and a ★★★ stamp {r[0], f[:2]}")
        c(r[1] == 2 and f[2] == '🔥×2' and not f[3], f"two perfect services in a row: 🔥×2 on the bar {r[1], f[2:]}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];
          w.HS[0].cust={order:[{p,n:1,got:0}],t:150,t3:20};G.hand=[p];w.serveAt(0);return w.comboNow()})()""")
        await pg.wait_for_timeout(80)
        f = await g(f"[document.querySelector('#combo').classList.contains('hidden'),{FX}('.fxshard')]")
        c(r == 0 and f[0] and f[1] >= 3, f"a slow service: the streak breaks apart {r, f}")
        # ---- confetti whenever a finger lifts off the play screen, streaming down; not over the menu, a card or the
        # store; a switch in Options, off to start ("Make the confetti off by default. It's just a joke that I
        # love having in the game")
        await g("__wh.closeOv();__wh.CF.length=0"); await pg.mouse.click(200, 300); await pg.wait_for_timeout(60)
        n0 = await g("[__wh.CF.length,__wh.CONFETTI,localStorage.getItem('stockroom.tapcf')]")
        await g("document.querySelector('#menuB').click()"); await pg.wait_for_timeout(150); await g("document.querySelector('#mO').click()"); await pg.wait_for_timeout(150)
        lb = await g("document.querySelector('#mCf').textContent")
        await g("document.querySelector('#mCf').click()"); await pg.wait_for_timeout(100); await g("__wh.closeOv()"); await pg.wait_for_timeout(100)
        c(n0 == [0, False, None] and lb == 'Tap confetti: off' and await g("__wh.CONFETTI"), f"Tap confetti is off to start; ☰ → Options switches it on {n0, lb}")
        await g("__wh.CF.length=0")
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(60)
        r = await g("(()=>{const C=__wh.CF,k=x=>C.filter(p=>p.k===x).length;return[k('c'),k('s'),k('p'),C.every(p=>Math.hypot(p.x-200,p.y-300)<120)]})()")
        c(r == [32, 6, 6, True], f"a tap bursts 32 chips, 6 stars and 6 sparkles where it lands {r}")
        await pg.mouse.move(100, 400); await pg.mouse.down(); await pg.wait_for_timeout(500); await pg.mouse.up(); await pg.wait_for_timeout(40)
        n = await g("__wh.CF.length")
        c(n == 88, f"a hold bursts too, where it lifts {n}")
        await pg.mouse.move(100, 500); await pg.mouse.down(); await pg.mouse.move(160, 500, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(40)
        c(await g("__wh.CF.filter(p=>p.t<0.15).length") == 44 and await g("__wh.CF.filter(p=>p.t<0.15).every(p=>Math.hypot(p.x-160,p.y-500)<120)"), "the end of a drag bursts too, where the finger lifts")
        r = await g("""(()=>{const w=__wh,y0=w.CF.map(p=>p.y);for(let i=0;i<40;i++)w.cfStep(0.05);const down=w.CF.filter((p,i)=>p.y>y0[i]).length/w.CF.length,falling=w.CF.every(p=>p.vy>0);
          for(let i=0;i<400&&w.CF.length;i++)w.cfStep(0.05);return[+down.toFixed(2),falling,w.CF.length]})()""")
        c(r[0] > 0.9 and r[1] and r[2] == 0, f"they explode out, then stream down the screen and off it {r}")
        await g("document.querySelector('#menuB').click()"); await pg.wait_for_timeout(150)
        await g("__wh.CF.length=0"); await pg.mouse.click(200, 250); await pg.wait_for_timeout(40)
        n = await g("__wh.CF.length")
        await g("__wh.closeOv();__wh.storeSlide(1)"); await pg.wait_for_timeout(400); await pg.mouse.click(300, 400); await pg.wait_for_timeout(40)
        n2 = await g("__wh.CF.length"); await g("__wh.storeSlide(0)"); await pg.wait_for_timeout(400)
        c(n == 0 and n2 == 0, f"none while the menu, a card or the store is up {n, n2}")
        await g("document.querySelector('#menuB').click()"); await pg.wait_for_timeout(150)
        await g("document.querySelector('#mO').click()"); await pg.wait_for_timeout(150)
        r = await g("(()=>{const b=document.querySelector('#mCf');return b&&b.textContent})()")
        await g("document.querySelector('#mCf').click()"); await pg.wait_for_timeout(100)
        r1 = await g("document.querySelector('#mCf').textContent")
        await g("__wh.closeOv();__wh.CF.length=0"); await pg.wait_for_timeout(100); await pg.mouse.click(200, 250); await pg.wait_for_timeout(40)
        r2 = await g("[__wh.CF.length,localStorage.getItem('stockroom.tapcf'),__wh.CONFETTI]")
        await g("document.querySelector('#menuB').click()"); await pg.wait_for_timeout(150); await g("document.querySelector('#mO').click()"); await pg.wait_for_timeout(150)
        await g("document.querySelector('#mCf').click()"); await pg.wait_for_timeout(100); await g("__wh.closeOv()")
        c(r == 'Tap confetti: on' and r1 == 'Tap confetti: off' and r2 == [0, '0', False] and await g("__wh.CONFETTI"), f"☰ → Options → Tap confetti switches it off again, kept on this phone {r, r1, r2}")
        await pg.emulate_media(reduced_motion='reduce'); await g("__wh.closeOv();__wh.CF.length=0"); await pg.mouse.click(200, 250); await pg.wait_for_timeout(40)
        n = await g("__wh.CF.length"); await pg.emulate_media(reduced_motion='no-preference')
        c(n == 0, f"none with reduced motion asked for {n}")
        await g("__wh.closeOv();__wh.CF.length=0")
        # the rush's last seconds; everyone served
        await g("""(()=>{const w=__wh,G=w.G;G.phaseT=5.6;return new Promise(res=>setTimeout(res,1500))})()""")
        await g("""(()=>{const w=__wh,G=w.G;w.RS.served=3;w.endRush(true)})()""")
        await g("__wh.closeOv()")
        # the stars: green while the floor's worth grows in a put-away, gold at each hundred
        r = await g("""(async()=>{const w=__wh,G=w.G,el=document.querySelector('#stars'),wait=ms=>new Promise(r=>setTimeout(r,ms));G.phase='stock';G.phaseT=Infinity;await wait(300);
          G.stars=Math.floor(G.stars/100)*100+95;await wait(1200);el.className='pill';G.stars+=3;await wait(200);const grow=el.classList.contains('grow');G.stars+=10;await wait(500);
          return[grow,el.classList.contains('hund')]})()""")
        c(r == [True, True], f"★ bounces green while the floor's worth grows, and glows gold passing a hundred {r}")
        await g("""(()=>{const w=__wh;w.showLevelUp&&w.showLevelUp();w.closeOv()})()""")
        r = await g("""(()=>{const w=__wh;w.G.stars=999;return w.storeBuy('arms')})()""")
        c(r, f"buying in the store {r}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
