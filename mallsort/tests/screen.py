# The panel and the cards: the orders list (tap to serve, time bars), the magnifier (real touch: hold, slide, lift), the
# menu, how to play, colour patterns.
from lib import *
SETUP = """(()=>{const w=__wh,G=w.G;w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});G.call=null;
  const kp=w.knownProds();
  [kp[1],kp[2],kp[3],kp[0],kp[0]].forEach((p,i)=>{G.items[i]=p;G.cnt[i]=1});
  const H=w.HS;H[0].open=H[1].open=true;
  H[0].cust={order:[{p:kp[1],n:1,got:0},{p:kp[2],n:1,got:0}],t:50,t3:60};
  H[1].cust={order:[{p:kp[0],n:2,got:0}],t:5,t3:60};
  if(w.panel!=='board')w.setPanel('board')})()"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        seen = []
        for ph in ['sum', 'down', 'stock']:
            await g(f"__wh.G.phase='{ph}'"); await pg.wait_for_timeout(80)
            seen.append(await g("!document.querySelector('#callB').classList.contains('hidden')"))
        c(all(seen), f"the 📋 orders button shows between rushes too (summary, day off, put-away) {seen}")
        await g(SETUP); await pg.wait_for_timeout(250)
        r = await g("[...document.querySelectorAll('#boardS .br')].map(r=>r.dataset.bh??'x')")
        c(r == ['0', '1'], f"the orders list in a rush: the counter's orders only {r}")
        r = await g("""(()=>{const w=__wh,HS=w.HS;HS[0].cust.no=5;HS[1].cust.no=2;w.setPanel('board');
          return [...document.querySelectorAll('#boardS .br[data-bh]')].map(r=>r.dataset.bh+':'+r.querySelector('.bn').textContent)})()""")
        c(r == ['1:2', '0:5'], f"counter orders are listed in the order they came in, whatever their place at the counter, numbered as they came {r}")
        await g("__wh.HS[0].cust.no=1;__wh.setPanel('board')")
        ws = []
        for i in range(4):
            await g("__wh.tick(12)"); await pg.wait_for_timeout(60)
            ws.append(await g("(()=>{const m=new DOMMatrix(getComputedStyle(document.querySelector('#boardS .br[data-bh=\"1\"] .pb')).transform);return m.a*100})()"))
        c(all(0 < ws[i] - ws[i + 1] < 3 for i in range(3)), f"time bars drain smoothly {ws}")
        # a wrong tap: the order shakes, no message
        await g("__wh.G.hand=[__wh.wholeId(10,35,3)]")
        await pg.locator('#boardS .br[data-bh="1"]').click(); await pg.wait_for_timeout(60)
        r = await g("[document.querySelector('#boardS .br[data-bh=\"1\"]').classList.contains('shk'),__wh.HS[1].cust.order[0].got]")
        c(r == [True, 0], f"tap an order holding the wrong thing: the order shakes, no message {r}")
        # any order within the hand: what the order wants goes over from anywhere in the hand, any line first
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),x=w.wholeId(10,35,3);
          const c={order:[{p:kp[1],n:1,got:0},{p:kp[2],n:2,got:0}],t:0,t3:60};w.HS[2].open=true;w.HS[2].cust=c;
          G.hand=[x,kp[2],x,kp[1],kp[2],kp[3]];const ok=w.serveAt(2);
          const r1=[ok,!w.HS[2].cust,G.hand.join()===[x,x,kp[3]].join()];
          w.HS[2].cust={order:[{p:kp[1],n:1,got:0},{p:kp[2],n:1,got:0}],t:0,t3:60};G.hand=[x,kp[2]];w.serveAt(2);
          const r2=[w.HS[2].cust.order.map(o=>o.got).join(),G.hand.join()===String(x)];
          w.HS[2].cust=null;w.HS[2].open=false;
          return [r1,r2]})()""")
        c(r == [[True, True, True], ['0,1', True]], f"orders take what they want from anywhere in the hand, in any order; the rest stays in order {r}")
        await g(SETUP); await pg.wait_for_timeout(150)
        await g("__wh.setPanel('board')"); await pg.wait_for_timeout(100)
        await g("__wh.G.hand=[__wh.knownProds()[0],__wh.knownProds()[0]]"); s0 = await g("__wh.G.stars")
        await pg.locator('#boardS .br[data-bh="1"]').click(); await pg.wait_for_timeout(120)
        c(await g(f"__wh.HS[1].cust===null&&__wh.G.stars>{s0}"), "tap an order with what they want in hand: served")
        await g("__wh.HS.forEach(h=>h.cd=999)"); await pg.wait_for_timeout(500)
        r1 = await g("[__wh.leaving().length,__wh.listShifting(),!!document.querySelector('#boardS .br.gone')]")
        await pg.wait_for_timeout(650)
        r2 = await g("[__wh.leaving().length,__wh.listShifting()]")
        c(r1 == [1, False, True] and r2 == [1, True], f"a served row slides out and its gap holds (taps land where they were aimed), then the list closes up, taking no taps while it moves {r1} {r2}")
        await pg.wait_for_timeout(400)  # the list has closed up
        # two served close together: the later one's row keeps its place till it has gone; nothing below jumps over it (B1)
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),H=w.HS;w.HS.forEach(h=>{h.cust=null;h.cd=999});
          [0,1,2].forEach(i=>{H[i].open=true;H[i].cust={order:[{p:kp[i],n:1,got:0},{p:kp[3],n:1,got:0}],t:1,t3:60,no:i+1}});
          G.hand=[kp[0],kp[1],kp[2],kp[3],kp[3],kp[3]];w.setPanel('board')})()"""); await pg.wait_for_timeout(150)
        order = "__wh.G&&[...document.querySelectorAll('#boardS .br')].map(r=>(r.classList.contains('gone')?'L':'')+r.dataset.no)"
        await pg.locator('#boardS .br[data-bh="0"]').click(); await pg.wait_for_timeout(60)
        # the served row's pictures glow in their color and sparkle, at full strength, inside the slide's own time (B7)
        r = await g("""(()=>{const r=document.querySelector('#boardS .br.gone.fx-ok'),sp=r?[...r.querySelectorAll('.bi>span')]:[];
          const an=r?r.getAnimations({subtree:true}):[],end=Math.max(0,...an.filter(a=>/^p(glow|pop|sprk)$/.test(a.animationName)).map(a=>{const t=a.effect.getComputedTiming();return (t.delay+t.activeDuration)/1000+(+r.style.getPropertyValue('--d').replace('s',''))}));
          return [sp.length,sp.every(s=>s.classList.contains('sh')&&!s.classList.contains('done')&&s.style.getPropertyValue('--gc')),sp.filter(s=>s.classList.contains('sp')).length,an.some(a=>a.animationName==='psprk'),end>0.3&&end<=0.56]})()""")
        c(r[0] == 2 and r[1] and r[2] == 2 and r[3] and r[4], f"a served order's pictures glow in their own color, pop and sparkle, at full strength, all within the 0.52 s slide {r}")
        await pg.wait_for_timeout(240)
        await pg.locator('#boardS .br[data-bh="1"]').click(); await pg.wait_for_timeout(60)
        seq = []
        for _ in range(11):
            seq.append(await g(order)); await pg.wait_for_timeout(150)
        ok = all([int(x.lstrip('L')) for x in o] == sorted(int(x.lstrip('L')) for x in o) for o in seq)
        c(ok and seq[0][:2] == ['L1', 'L2'] and any(o[:2] == ['L2', '3'] for o in seq) and seq[-1] == ['3'], f"two orders served close together leave in place, in the order they came; the next order never jumps above a row still leaving {seq}")
        await pg.wait_for_timeout(300)
        # the magnifier, with real touch
        cdp = await pg.context.new_cdp_session(pg)
        async def hold_drag(sel, dx, dy):
            await pg.locator(sel).first.scroll_into_view_if_needed()
            bx = await pg.locator(sel).first.bounding_box(); x, y = bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
            await pg.wait_for_timeout(550); o1 = await g("!document.querySelector('#mag').classList.contains('hidden')")
            for i in range(1, 11):
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + dx * i / 10, 'y': y + dy * i / 10}]}); await pg.wait_for_timeout(25)
            await pg.wait_for_timeout(200); o2 = await g("!document.querySelector('#mag').classList.contains('hidden')")
            txt = await g("document.querySelector('#mag').textContent")
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(150)
            return [o1, o2, await g("!document.querySelector('#mag').classList.contains('hidden')")], txt
        r, txt = await hold_drag('#boardS .br[data-bh="0"]', 0, -250)
        c(r == [True, True, False] and 'Order' in txt and 'Custom' not in txt and 'made from' not in txt, f"hold an order: it opens, stays while the finger slides up over the floor, closes on lifting {r}")
        r, _ = await hold_drag('#boardS .br[data-bh="0"]', 0, 120)
        c(r == [True, True, False], f"sliding down the list doesn't scroll it shut {r}")
        await pg.screenshot(path=f'{SHOTS}/screen_orders.png')
        # menu and help
        await g("__wh.endRush(false);__wh.closeOv()")
        await pg.click('#menuB'); txt = await g("document.querySelector('#ovc').textContent")
        c('Options' in txt and 'Big view' not in txt and 'Compact' not in txt and 'Normal' not in txt, "the menu: no Big view, no modes")
        await pg.click('#mH'); txt = await g("document.querySelector('#ovc').textContent")
        import re; bad = [w for w in ('hatch', 'Big view', 'till', 'pinch', 'zoom', 'Building', 'machine', 'flower', 'recycler') if re.search(r'\b' + w.lower() + r's?\b', txt.lower())]
        bad += [w for w in ('workbench', 'scrap bin', 'Mending', 'custom order', 'custom thing', 'dye', 'on sale', 'Payday', 'Workshop', '30 minutes', 'Arcade', 'Daily', 'Flashlight', 'hearts') if w.lower() in txt.lower()]
        c(not bad and all(w in txt for w in ('clearance rack', 'Power-up', 'beacon', 'shelf rack', 'Clunk', 'Clank', 'Discontinued')) and 'blank tiles' not in txt.lower(), f"how to play covers this game and nothing cut {bad}")
        await pg.click('#hX'); await pg.click('#menuB'); await pg.click('#mO')
        before = await g("__wh.iconURL(__wh.wholeId(5,3,0))")
        await pg.click('#mP'); await pg.wait_for_timeout(100)
        c(await g("localStorage.getItem('stockroom.pat')==='1'") and before != await g("__wh.iconURL(__wh.wholeId(5,3,0))"), "colour patterns: saved on this phone, every tile redrawn")
        await pg.click('#oX'); await pg.click('#mX')
        # a long magnifier follows the finger
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.hand=[];w.startRush(false);w.closeOv();G.phaseT=1e6;w.HS.forEach(h=>{h.cust=null;h.cd=1e9});for(let i=0;i<9;i++){G.items[i]=w.wholeId(i,3+i);G.cnt[i]=1}w.HS[0].open=true;w.HS[0].cust={order:Array.from({length:9},(_,i)=>({p:w.wholeId(i,3+i),n:1,got:0})),t:0,t3:600};w.setPanel('board')})()""")
        await pg.wait_for_timeout(200)
        bx = await pg.locator('#boardS .br[data-bh="0"]').first.bounding_box(); x, y = bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); await pg.wait_for_timeout(550)
        room = await g("(()=>{const m=document.querySelector('#mag');return m.scrollHeight-m.clientHeight})()")
        for ty in [y - 40, 100, 60]:
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': ty}]}); await pg.wait_for_timeout(40)
        top = await g("document.querySelector('#mag').scrollTop")
        for ty in [300, 600, 800]:
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': ty}]}); await pg.wait_for_timeout(40)
        bottom = await g("document.querySelector('#mag').scrollTop")
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(150)
        c(room > 20 and top == 0 and bottom >= room - 2, f"a long magnifier: the finger near the top shows the top, near the bottom the bottom {room, top, bottom}")
        await g("__wh.G.call=null;__wh.setPanel('board')")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close()
        # ---- the bar is for reading, the tool row for tapping: on a 360-px phone nothing in either is cut off, and charges that don't fit go behind ⋯
        b, pg, errs = await open_game(p, w=360, h=800)
        g = pg.evaluate
        CUT = "[...document.querySelectorAll('#bar .pill:not(.hidden),#tools>button:not(.hidden),#acts button')].filter(e=>e.offsetWidth&&(e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>innerWidth-4)).map(e=>e.id||e.textContent)"
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.cards.clunk=1;G.cards.clink=1;if(!G.bot)w.hireBot();w.hireClink();G.phase='stock';G.phaseT=83;G.stars=1234;G.timed={happy:40};G.freezeT=9;
          const kp=w.cat().map((_,i)=>i);for(let k=0;k<20;k++){G.items[k]=kp[k%kp.length];G.cnt[k]=2}})()"""); await pg.wait_for_timeout(300)
        r = await g("[[...document.querySelectorAll('#bar>*:not(.hidden):not(.sp):not(#xpb)')].map(e=>e.id),[...document.querySelectorAll('#acts>button:not(.hidden),#chg button')].map(e=>e.id),icText(document.querySelector('#chg'))]")
        c(r[0] == ['phase', 'stars', 'phoB', 'stoB', 'menuB'] and r[1] == ['bcnB', 'holdB', 'botB'] and '🍻' in r[2] and '🧊' in r[2], f"the bar: the phase, stars, 📷, 🛒 and ☰, one row; the tool row: ✦, ✕ and the robots, then the running timers {r}")
        c(await g(CUT) == [], f"the Shop with Clunk and Clink and two timers running: nothing cut off {await g(CUT)}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
