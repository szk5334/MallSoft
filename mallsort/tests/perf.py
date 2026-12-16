# Performance: a shop with Clunk and Clink, in real time at 411 × 770 (DPR 2.625). The floor is drawn only as
# often as something on it moves (30 a second for robots on the move; robots standing or napping hold still, so none, as while a
# card is up); the game sleeps between what's due: a still put-away wakes about once a second for its clock and runs
# no animation frames, a card up wakes it not at all; no canvas filter is ever set (Clink is drawn in his own colours); a minute of play leaves
# no growing pile of DOM nodes or listeners once garbage is collected, and the page's heap stays small.
import sys, os
from lib import *
PLAY = """(()=>{const w=__wh,G=w.G;
 if(w.ovOpen()){const b=document.querySelector('#nx,#luS,#rbX,#seaX,#colX');if(b)b.click();else w.closeOv()}
 if(G.phase==='down')document.querySelector('#act')?.click();
 if(G.phase==='stock'){for(let i=0;i<6;i++){const bi=G.box.findIndex(b=>b[1]>0&&b[0]>=0);if(bi<0)break;G.hand=[];w.takeBox(bi);
   const v=G.hand[0];if(v==null)break;let k=G.items.findIndex((x,j)=>x===v&&G.cnt[j]<w.capAt(j,v)&&!w.RACKM[j]);if(k<0)k=G.items.findIndex((x,j)=>x===-1&&w.canPlace(j)&&!w.RACKM[j]);if(k<0)break;
   if(G.items[k]===v)w.addAt(k);else w.putAt(k)}
   if(!G.box.some(b=>b[1]>0))document.querySelector('#act')?.click()}
 if(G.phase==='rush')for(let h=0;h<5;h++){const cu=w.HS[h].cust;if(!cu||cu.custom)continue;const o=w.nextLine(cu);if(!o)continue;const k=G.items.findIndex(v=>v===o.p);if(k<0)continue;G.hand=[];w.pickAt(k);w.serveAt(h)}
 return G.phase})()"""
async def main():
    async with async_playwright() as p:
        c = Checks()
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width': 411, 'height': 770}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
        await ctx.add_init_script("""window.FILTERS=0;const d=Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype,'filter');
          if(d)Object.defineProperty(CanvasRenderingContext2D.prototype,'filter',{get(){return d.get.call(this)},set(v){if(v&&v!=='none')window.FILTERS++;d.set.call(this,v)},configurable:true});
          window.BLURS=0;const sb=Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype,'shadowBlur');
          Object.defineProperty(CanvasRenderingContext2D.prototype,'shadowBlur',{get(){return sb.get.call(this)},set(v){if(v>0)window.BLURS++;sb.set.call(this,v)},configurable:true});
          window.RAFS=0;window.TMOS=0;const rf=window.requestAnimationFrame.bind(window),st=window.setTimeout.bind(window);
          window.requestAnimationFrame=cb=>rf(t=>{window.RAFS++;cb(t)});window.setTimeout=(f,ms,...a)=>st(typeof f==='function'?(...x)=>{window.TMOS++;return f(...x)}:f,ms,...a);
          window.PAPERS=0;const di=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(i,...a){if(i instanceof HTMLImageElement)window.PAPERS++;return di.call(this,i,...a)};""")
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.evaluate('localStorage.clear()'); await pg.reload(); await pg.wait_for_function('!!window.__wh'); g = pg.evaluate
        cdp = await ctx.new_cdp_session(pg); await cdp.send('Performance.enable')
        async def metrics():
            await cdp.send('HeapProfiler.collectGarbage')
            m = {x['name']: x['value'] for x in (await cdp.send('Performance.getMetrics'))['metrics']}
            return {'heap': round(m['JSHeapUsedSize'] / 1e6, 1), 'nodes': int(m['Nodes']), 'listeners': int(m['JSEventListeners'])}
        async def rate(ms=3000):
            a = await g("__wh._prof.drawN"); await pg.wait_for_timeout(ms); return ((await g("__wh._prof.drawN")) - a) * 1000 / ms
        async def wakes(ms=3000):
            a = await g("[RAFS,TMOS]"); await pg.wait_for_timeout(ms); z = await g("[RAFS,TMOS]"); return [z[0] - a[0], z[1] - a[1]]
        await g("(()=>{const w=__wh,G=w.G;w.closeOv();G.help=false;G.phase='stock';G.phaseT=170})()"); await pg.wait_for_timeout(300)
        r = await rate(); c(r <= 1.5, f"no robots, nothing moving: the floor is hardly drawn ({r:.1f} a second)")
        await pg.wait_for_timeout(1500); r = await wakes()
        c(r[0] <= 4 and r[1] <= 6, f"a still put-away: no animation frames and about one wake a second ([frames, timers] over 3 s: {r})")
        await g("(()=>{const w=__wh,G=w.G;G.cards.clunk=1;w.hireBot();G.cards.clink=1;w.hireClink();w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=999})})()"); await pg.wait_for_timeout(500)
        r = await rate(); c(r <= 1.5, f"a rush, the robots napping: they hold still, so the floor is hardly drawn ({r:.1f} a second)")
        r = await g("[...document.querySelectorAll('#rb')].length && __wh.B.mode") ; c(r == 'nap', f"(Clunk is napping: {r})")
        await g("(()=>{const w=__wh;w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv();w.G.phase='stock';w.G.phaseT=1e6})()"); await pg.wait_for_timeout(500)
        # robots at work ask for 30 drawings a second; a sparkle or a pop playing asks for every frame, and Clink's tidying
        # sets off sparkles, so the count itself swings (30–55): check what the robots ask for on frames with no effect
        r = await g("""new Promise(res=>{const w=__wh,out={quiet:0,bad:0,frames:0},t0=performance.now();const f=()=>{out.frames++;
          if(w.fxQuiet()){out.quiet++;if(w.drawEvery()<1/30-1e-9)out.bad++}if(performance.now()-t0<3000)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})""")
        c(r['quiet'] >= 10 and r['bad'] == 0, f"a put-away, the robots at work: with no effect playing they ask for 30 drawings a second at most {r}")
        # a sparkle or a pop already playing finishes first (a tidy glow lasts up to 1.5 s), then nothing more is drawn
        await g("document.querySelector('#menuB').click()"); await pg.wait_for_timeout(2500)
        r = await rate(2000); c(r == 0, f"a card up: the game paused, the floor not drawn at all ({r:.1f})")
        r = await wakes(2000); c(r == [0, 0], f"a card up: no frames and no timers ({r})")
        await g("__wh.closeOv()")
        base = await metrics()
        import time; t0 = time.time()
        while time.time() - t0 < 60:
            if await g(PLAY) == 'over': break
            await pg.wait_for_timeout(400)
        after = await metrics()
        c(after['heap'] < 20 and after['nodes'] < base['nodes'] * 2 + 200 and after['listeners'] < base['listeners'] * 2 + 50,
          f"a minute of play with the robots: nothing piles up once garbage is collected {base} → {after}")
        c(await g("window.FILTERS") == 0, "no canvas filter is ever set (Clink has his own colours)")
        # Jamie, an hour in: "the sparkle animations are dragging, the robots drag at the same time". A blur on every
        # sparkle of every frame, and the whole floor (its flower paper too) repainted whenever a pile popped in, were the
        # costs: the glows are pictures painted once, the paper is painted only when the layout changes, and a moving pile
        # is drawn on its own over the still floor
        r = await g("""new Promise(res=>{const w=__wh,G=w.G,P=w._prof,kp=w.knownProds();G.phase='stock';G.phaseT=1e6;
          for(let k=0;k<w.FN;k++)if(!w.botSq(k)&&k%3){G.items[k]=kp[k%kp.length];G.cnt[k]=2}
          const ks=[];for(let k=0;k<w.N;k++)if(G.items[k]>=0)ks.push(k);
          const b0=window.BLURS,p0=window.PAPERS,f0=P.paintN,t0=performance.now();let last=0,worst=0,n=0;
          const f=()=>{if(performance.now()-last>500){last=performance.now();w.TD.glow.length=0;w.TD.fx.length=0;
              for(const k of ks){w.TD.glow.push({k,c:'#f9e2af',t:0,max:1.4});for(let j=0;j<4;j++)w.TD.fx.push({k,c:'#a6e3a1',t:-j*0.05,max:1.2,u:Math.random(),v:Math.random(),vx:0.1,vy:-0.5,s:0.18})}
              const k=ks[(Math.random()*ks.length)|0];w.POP&&0;w.feel('emptied',k)}
            const a=performance.now();P.draw();worst=Math.max(worst,performance.now()-a);n++;
            if(performance.now()-t0<3000)requestAnimationFrame(f);else res({frames:n,blurs:window.BLURS-b0,papers:window.PAPERS-p0,worst:+worst.toFixed(1)})};requestAnimationFrame(f)})""")
        c(r['blurs'] <= 4 and r['papers'] == 0 and r['worst'] < 8, f"a floor-wide sparkle every half second with the robots at work: no blur per frame, the paper never repainted, every drawing quick {r}")
        await pg.screenshot(path=f'{SHOTS}/perf.png')
        # the panel isn't rebuilt while nothing it shows changes (🛒's badge asks the museum every frame): the Shop, Clink tidying, nothing in the box
        r = await g("""new Promise(res=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;G.cards.clink=1;w.hireClink();G.box=[];G.phase='stock';G.phaseT=1e6;
          w.setPanel('tray');w.setPanel('board');let m=0,fr=0;const ob=new MutationObserver(l=>{m+=l.length});ob.observe(document.querySelector('#pane'),{childList:true,subtree:true});
          const t0=performance.now();const f=()=>{fr++;if(performance.now()-t0<2500)requestAnimationFrame(f);else{ob.disconnect();res({m,fr})}};requestAnimationFrame(f)})""")
        c(r['fr'] > 60 and r['m'] <= 2, f"the Shop, Clink at work, nothing new in the panel: the orders list isn't rebuilt frame after frame {r}")
        c(not errs, f"no page errors {errs[:3]}")
        await b.close(); c.done()
run(main)
