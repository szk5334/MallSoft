# The clearance rack: the floor's bottom row, 7 spots. In a
# rush what's on it sells by itself, about one thing every 10 s while the crowds are small and one every 5 s as they
# grow, by popularity, never what a customer at the counter is waiting for; customers also tack 2-4 of it on to their
# orders. Either way two thirds of the price (the fraction kept), odds and ends 1★. Never in put-away. No robot puts
# things there; tidiness counts it as a place of its own.
from lib import *

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); g = pg.evaluate
        await g(BLANK)
        r = await g("""(()=>{const w=__wh;return [w.H,w.RACKK,w.RACK_PAY,typeof w.isFresh,typeof w.CASEK]})()""")
        c(r[0] == 7 and r[1] == list(range(42, 49)) and abs(r[2] - 2 / 3) < 1e-9 and r[3] == r[4] == 'undefined', f"the rack: the bottom row of 7; two thirds; no fresh things, no cold case {r[:3]}")
        r = await g("""(()=>{const w=__wh,G=w.G,P=w.knownProds()[0];G.hotD=null;G.hot=null;G.cards.bargain=0;return [w.priceOf(P),w.rackVal(P,3),w.rackVal(P,1)]})()""")
        c(r == [2, 4, 1], f"a 2★ thing: 3 on the rack pay 4★, one 1★ {r}")
        # ---- the robots and tidiness
        r = await g("""(()=>{const w=__wh,G=w.G,P=w.knownProds();const k=w.RACKK[2];G.items[k]=P[0];G.cnt[k]=3;G.items[0]=P[0];G.cnt[0]=2;
          const st=w.stockCounts()[P[0]],sorted=w.tidyScan().sorted.has(P[0]);return [st,w.free(k),sorted]})()""")
        c(r == [5, False, True], f"what's on the rack is stock, no robot puts things there, and tidiness counts it as a place of its own {r}")
        # ---- the pace follows the crowd
        r = await g("(()=>{const w=__wh,G=w.G,r0=G.rounds;G.rounds=0;const a=w.rackEvery();G.rounds=13;const b=w.rackEvery();G.rounds=r0;return [a,b]})()")
        c(r == [10, 5], f"one thing every 10 s with the first small crowds, every 5 s deep in {r}")
        # ---- never in put-away
        await g("""(()=>{const w=__wh,G=w.G,P=w.knownProds();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}w.RACKK.forEach((k,i)=>{G.items[k]=P[i%3];G.cnt[k]=4});G.items[10]=P[3];G.cnt[10]=4;G.phase='stock';G.phaseT=Infinity})()""")
        await g("__wh.tick(1800)")
        c(await g("__wh.RACKK.reduce((a,k)=>a+__wh.G.cnt[k],0)") == 28, "nothing sells off it while putting away")
        # ---- a rush: it sells by itself, at two thirds, the stars counted
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=4;G.hotD=null;G.hot=null;G.rackFrac=0;G.cards.bargain=0;w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=1e9});G.phaseT=1e6;
          const s0=G.stars,sold0=G.sold||0,n0=w.RACKK.reduce((a,k)=>a+G.cnt[k],0),want=w.rackEvery();w.tick(60*60,1/60);
          const n1=w.RACKK.reduce((a,k)=>a+G.cnt[k],0);return {gone:n0-n1,want,stars:G.stars-s0,rack:w.RS.k.rack||0,sold:(G.sold||0)-sold0,frac:G.rackFrac}})()""")
        c(5 <= r['gone'] <= 10 and r['sold'] == 0, f"in a 60 s rush about one thing every {r['want']} s goes by itself; in the Shop not counted toward the next truck {r}")
        c(r['rack'] == r['stars'] and abs(r['stars'] + r['frac'] - 2 * r['gone'] * 2 / 3) < 0.01, f"each pays two thirds of its 2★, the fraction carried: {r['stars']}★ + {r['frac']:.2f} for {r['gone']}")
        # ---- never what a customer is waiting for
        r = await g("""(()=>{const w=__wh,G=w.G,P=w.knownProds()[0];for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.items[w.RACKK[0]]=P;G.cnt[w.RACKK[0]]=2;
          w.HS[0].open=true;w.HS[0].cust={order:[{p:P,n:2,got:0}],t:0,age:0,t3:1e6};w.tick(60*40,1/60);const n=G.cnt[w.RACKK[0]];w.HS[0].cust=null;return n})()""")
        c(r == 2, f"what a customer at the counter is waiting for stays on the rack {r}")
        # ---- tacked on to orders
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.items[0]=kp[0];G.cnt[0]=4;G.items[w.RACKK[0]]=kp[1];G.cnt[w.RACKK[0]]=4;
          let n=0,rk=0,bad=0;for(let i=0;i<300;i++){w.HS[1].cust=null;const x=w.newCust(1);if(!x||x.custom)continue;n++;for(const o of x.order)if(o.clr){rk++;if(o.n<2||o.n>4||o.val!==w.rackVal(o.p,o.n))bad++}}return {n,rk,bad}})()""")
        c(r['rk'] > 0 and r['bad'] == 0, f"customers tack 2–4 from the rack on to their orders, at its price {r}")
        await g("(()=>{const w=__wh;w.HS.forEach(h=>h.cust=null);w.endRush(true);w.closeOv()})()")
        sm = await g("__wh.G.lastRS&&__wh.G.lastRS.k.rack")
        c(sm and sm > 0, f"the rush summary has a Clearance rack row ({sm}★)")
        # ---- no rush lock
        r = await g("""(()=>{const w=__wh,G=w.G,P=w.knownProds(),R=w.RACKK,up=k=>k-w.W;
          G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];G.rounds=4;w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=1e9});G.phaseT=1e6;const o={};
          G.hand=[P[1]];w.floorTap(1,6);o.tap=G.items[R[1]]===P[1]&&!G.hand.length;
          G.hand=[P[1],P[1]];w.floorHold(1,6);o.hold=G.cnt[R[1]]===3&&!G.hand.length;
          G.items[up(R[2])]=P[2];G.cnt[up(R[2])]=2;o.shove=w.digShove(up(R[2]),[0,1])!==false&&G.items[R[2]]===P[2];
          G.items[up(R[1])]=P[1];G.cnt[up(R[1])]=1;o.merge=w.digShove(up(R[1]),[0,1])!==false&&G.cnt[R[1]]===4;
          G.hand=[];w.floorTap(2,6);o.take=G.cnt[R[2]]===1&&G.hand[0]===P[2];
          return o})()""")
        c(r == {'tap': True, 'hold': True, 'shove': True, 'merge': True, 'take': True}, f"in a Shop rush the rack takes things like any other time: a tap, a hold, a shove and a merge put things on it, and taking off works {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
