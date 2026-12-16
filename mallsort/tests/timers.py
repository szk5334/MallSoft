# Timers on/off (☰, per phone, the Shop only): no put-away or rush clock, no patience, no early bonus, Close up, the
# day off hiding what only works against a clock; the switch takes effect at once.
from lib import *

# a delivery straight through
UNLOAD = "(()=>{const w=__wh;w.closeOv();w.openOrder()})()"

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        # ---- one mode
        r = await g("['ZEN' in __wh, 'zenSave' in __wh, 'ZEN_CARDS' in __wh, 'RUNS' in __wh, 'startRun' in __wh]")
        c(r == [False, False, False, False, False], f"the Shop is the only mode {r}")
        await pg.click('#menuB'); await pg.wait_for_timeout(100); await pg.click('#mO'); await pg.wait_for_timeout(100)
        t = await pg.inner_text('#ovc')
        c('Timers: on' in t and 'Workshop' not in t, "☰ → Options shows Timers: on, and no Workshop switch")
        await pg.click('#oX'); await pg.wait_for_timeout(100)
        c(await g("!document.querySelector('#mG')") and 'Zen' not in await pg.inner_text('#ovc'), "☰ has no New game card, and no Zen")
        await g("__wh.closeOv()")
        # ---- the switch: per phone, at once
        await g("__wh.G.phase='stock';__wh.G.phaseT=60;__wh.setTimers(false)")
        await pg.click('#menuB'); await pg.wait_for_timeout(100); await pg.click('#mO'); await pg.wait_for_timeout(100); await pg.click('#mTm'); await pg.wait_for_timeout(100)
        r = await g("[localStorage.getItem('stockroom.notime'),__wh.NOTIME,__wh.timersOff(),document.querySelector('#mTm').textContent]")
        c(r == ['1', True, True, 'Timers: off'], f"Timers off: kept on this phone, at once {r}")
        await g("__wh.closeOv()")
        r = await g("(()=>{const w=__wh,G=w.G;const a=G.phaseT;w.tick(60);const b=G.phaseT;w.startRush(false);const c=G.phaseT;return [isFinite(a),isFinite(b),isFinite(c)]})()")
        c(r == [False, False, False], f"this put-away loses its clock at once, and the rush has none {r}")
        await g("(()=>{const w=__wh;w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv()})()")
        await g("__wh.G.stars=500;__wh.G.rounds=1")
        await g(UNLOAD); await g("__wh.save()"); await pg.wait_for_timeout(350) # the bar is drawn by the frame loop
        r = await g("[__wh.timersOff(),__wh.G.phase,__wh.G.phaseT,document.querySelector('#phase').textContent]")
        c(r[:2] == [True, 'stock'] and r[2] in (None, float('inf')) and r[3].endswith('Delivery'), f"the next delivery: no put-away clock {r}")
        await g("__wh.tick(600)")
        c(await g("__wh.G.phase") == 'stock', "ten seconds later: still putting away")
        r = await g("document.querySelector('#act').textContent")
        c(r == 'Open Shop', f"Open Shop shows no early bonus {r}")
        await g("(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];for(let k=10;k<14;k++){G.items[k]=p;G.cnt[k]=4}})()")
        await pg.click('#act'); await pg.wait_for_timeout(100); await g("__wh.TD.t=0;__wh.tidyEval(1);__wh.closeOv();__wh.HS.forEach(h=>h.cd=0)")  # the tidy floor's card would pause the clock
        r = await g("[__wh.G.phase,__wh.G.phaseT,__wh.RS.k.early||0,document.querySelector('#act').textContent,getComputedStyle(document.querySelector('#act')).display]")
        c(r[0] == 'rush' and r[1] in (None, float('inf')) and r[2] == 0, f"the rush has no clock and no early bonus {r[:3]}")
        c(r[3] == 'Close up' and r[4] != 'none', f"Close up is the main button in the rush {r[3:]}")
        await g("__wh.tick(60*120)")
        r = await g("[__wh.G.phase,__wh.HS.filter(h=>h.cust).map(h=>h.cust.t)]")
        c(r[0] == 'rush' and len(r[1]) > 0 and all(t == 0 for t in r[1]), f"two minutes in: customers wait, their patience doesn't run {r}")
        # a plain customer who has been waiting ten seconds: still quick
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];w.HS[0].open=true;w.HS[0].cust={order:[{p,n:2,got:0}],t:0,t3:5};w.tick(600);const c=w.HS[0].cust;G.hand=[p,p];
          const sp=w.RS.k.speed||0;w.serveAt(0);return [(w.RS.k.speed||0)-sp,w.RS.perfect>0,c.t]})()""")
        c(r == [3, True, 0], f"every service is quick: 3★ {r}")
        # (if that was the last customer the rush is over already: open again, to close it by hand)
        await g("(()=>{const w=__wh,G=w.G;if(G.phase!=='rush'){w.closeOv();w.startRush(false);w.closeOv()}w.RS.surprises=[];G.rounds=3})()")
        await pg.click('#act'); await pg.wait_for_timeout(150)
        r = await g("[__wh.G.phase,__wh.HS.some(h=>h.cust),!!document.querySelector('#ovc #nx')]")
        c(r == ['sum', False, True], f"Close up: the summary {r}")
        await g("__wh.closeOv();__wh.G.rounds=4"); await g(UNLOAD)
        r = await g("""(()=>{const w=__wh,G=w.G;w.startRush(false);w.closeOv();const s=w.RS.surprises.map(x=>x.t);w.HS.forEach(h=>{h.cust=null;h.cd=999});w.RS.asked=w.RS.want||0;w.RS.total=w.custN();w.tick(2);return [s,G.phase]})()""")
        c(len(r[0]) >= 1 and all(t == -1 for t in r[0]), f"surprises come by customers only, never by a clock {r[0]}")
        c(r[1] == 'sum', f"the rush ends when everyone's been served {r[1]}")
        await g("__wh.closeOv()")
        await g("(()=>{const w=__wh;w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv()})()")
        # ---- the day off hides what only works against a clock; the economy stays
        r = await g("(()=>{const w=__wh,G=w.G;G.phase='down';const pool=w.cardPool().map(x=>x.c.id);w.storeSlide(1);const t=!!document.querySelector('#sto [data-s=freeze]'),f=!!document.querySelector('#sto [data-s=flash]');w.storeSlide(0);return[['patient','shifts','freeze'].filter(id=>pool.includes(id)),pool.includes('tip'),t,f]})()")
        c(r == [[], True, False, True], f"level-ups and the store hide what only works against a clock: Patient customers, Longer shifts, Freeze {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=300;w.closeOv();const b0=w.boxCount();w.openOrder();return [300-G.stars,w.boxCount()>b0]})()""")
        c(r == [0, True], f"deliveries are free and still come {r}")
        # ---- a reload mid-rush comes back to the same untimed rush, paused
        await g("__wh.closeOv();__wh.startRush(false);__wh.closeOv();__wh.save()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(300)
        r = await g("[__wh.G.phase,__wh.G.phaseT,__wh.NOTIME,!!document.querySelector('#rbX')]")
        c(r[0] == 'rush' and r[1] in (None, float('inf')) and r[2] is True and r[3], f"a reload mid-rush: back in the same untimed rush, paused under its card; the switch kept {r}")
        await g("(()=>{const w=__wh;w.closeOv();w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv()})()")
        # ---- back on, at once: mid-rush the rush gets its clock and patience runs again from where it stood
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];w.closeOv();G.phase='stock';G.phaseT=Infinity;w.startRush(false);w.closeOv();w.RS.surprises=[];
          w.HS.forEach(h=>{h.cust=null;h.cd=999});w.HS[0].open=true;w.HS[0].cust={order:[{p,n:9,got:0}],t:0,t3:60};w.tick(5);return [G.phase,isFinite(G.phaseT),w.HS[0].cust.t]})()""")
        c(r == ['rush', False, 0], f"an untimed rush with a customer waiting {r}")
        await pg.click('#menuB'); await pg.wait_for_timeout(100); await pg.click('#mO'); await pg.wait_for_timeout(100); await pg.click('#mTm'); await pg.wait_for_timeout(100)
        r = await g("[localStorage.getItem('stockroom.notime'),__wh.timersOff(),__wh.G.phaseT===__wh.rushLen(),document.querySelector('#mTm').textContent]")
        c(r == ['0', False, True, 'Timers: on'], f"Timers on: at once, a full rush clock {r}")
        await g("__wh.closeOv()")
        r = await g("(()=>{const w=__wh,G=w.G,a=G.phaseT;w.tick(180);return [a-G.phaseT>2,w.HS[0].cust&&w.HS[0].cust.t>2]})()")
        c(r == [True, True], f"after ☰ closes the clock runs and the customer's patience with it {r}")
        # in a put-away: a full put-away clock for what's in the box; off again stops it
        r = await g("""(()=>{const w=__wh,G=w.G;w.HS.forEach(h=>h.cust=null);G.phase='stock';w.setTimers(true);G.phaseT=Infinity;w.setTimers(false);const a=G.phaseT,want=w.putLen(w.boxCount());
          w.setTimers(true);const b=G.phaseT;w.setTimers(false);return [a===want,isFinite(b),w.timersOff()]})()""")
        c(r == [True, False, False], f"a put-away: on gives 30 s + 2 s a thing in the box (up to 110), off stops it {r}")
        r = await g("(()=>{const w=__wh,G=w.G;w.setTimers(false);G.phase='down';const a=w.cardPool().some(x=>x.c.id==='patient');w.storeSlide(1);const b=!!document.querySelector('#sto [data-s=freeze]');w.storeSlide(0);return[a,b]})()")
        c(r == [True, True], f"with timers on, Patient customers is dealt again and Freeze is back in the store {r}")
        await g(UNLOAD)
        r = await g("[__wh.timersOff(),isFinite(__wh.G.phaseT)]")
        c(r == [False, True], f"the next delivery has its clock back {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
