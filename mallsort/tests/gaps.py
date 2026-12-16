# Rules that no other suite reaches: what the counter holds, running out (rack lines shrinking), handing in to the board
# at an empty counter, the trending color, and a fire sale's doubled delivery; every card's words, and the store
# refusing a one-time thing with nothing to do.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK); await g("__wh.G.batch=Math.max(__wh.G.batch,10)")  # enough plain lines for the checks below
        # what the counter holds: its customers' things
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.HS.forEach(h=>h.cust=null);w.HS[0].cust={order:[{p:kp[0],n:2,got:1},{p:kp[1],n:3,got:0}],t:0,t3:99};
          const pr=w.promised();w.HS[0].cust=null;return[pr[kp[0]],pr[kp[1]],pr[kp[2]]||0]})()""")
        c(r == [1, 3, 0], f"the counter holds what its customers still want {r}")
        # running out
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});
          for(let k=20;k<24;k++){G.items[k]=kp[5];G.cnt[k]=4}
          G.items[w.RACKK[0]]=kp[7];G.cnt[w.RACKK[0]]=2;w.HS[1].cust={order:[{p:kp[5],n:1,got:0},{p:kp[7],n:4,got:0,clr:true,val:4*w.clrPrice(kp[7])}],t:0,t3:99};
          w.shortCheck();const o=w.HS[1].cust.order[1];return{rack:[o.n,o.val===w.rackVal(kp[7],2)]}})()""")
        c(r['rack'] == [2, True], f"a rack line short of stock just shrinks {r['rack']}")
        # tapping an empty counter does nothing
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});
          G.hand=[kp[5]];const s=G.stars,ok=w.serveAt(0);return[ok,G.stars-s,G.hand.length]})()""")
        c(r == [False, 0, 1], f"tapping an empty counter takes nothing {r}")
        await b.close()
        b, pg, errs2 = await open_game(p); g = pg.evaluate; errs += errs2
        # a fire sale doubles the next delivery
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.box=[];w.takeCard('fire');const n0=G.box.reduce((a,b)=>a+b[1],0);
          w.landDelivery(Array(12).fill(w.knownProds()[0]));return[G.box.reduce((a,b)=>a+b[1],0)-n0,G.extra]})()""")
        c(r == [24, 0], f"a fire sale doubles the next delivery (12 → 24) {r}")
        await g(BLANK)
        # the trending color: anything in it pays ×1½
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],b=w.dec(p).b;G.hot=null;G.hotD={b,left:2};const hot=w.priceOf(p);G.hotD={b:(b+1)%11,left:2};const not=w.priceOf(p);
          G.hotD=null;return[hot,not]})()""")
        c(r == [3, 2], f"the trending color: 2★ things pay 3★ in it {r}")
        # every card says what it does at every level, without an error
        r = await g("""(()=>{const w=__wh,bad=[];for(const c of w.CARDS){for(let l=1;l<=Math.min(c.max||1,6);l++){let t;try{t=c.lv(l)}catch(e){t=null}if(typeof t!=='string'||!t.trim())bad.push(c.id+':'+l)}}return[w.CARDS.length,bad]})()""")
        c(r[1] == [], f"every card's words at every level ({r[0]} cards) {r[1]}")
        # the store: a one-time thing with nothing to do now can't be bought, and costs nothing
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];G.stars=500;
          const ok=w.storeBuy('clearout');return[ok,G.stars,w.nowWhy('clearout')]})()""")
        c(r == [False, 500, 'Floor empty'], f"the store: Clearout with nothing to sell can't be bought, and costs nothing {r}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
