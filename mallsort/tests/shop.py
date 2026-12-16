# The shop: the supplier and the delivery note, customers (plain, clearance rack), serving and pay, the board (back
# orders, phone orders), running out, the day and days off, upgrades, saves, the play-time clock.
from lib import *
# stock on the floor and someone waiting at the last counter keep a rush open between checks (the page runs on)
KEEP = "{let k=0;for(const p of w.knownProds().slice(0,8)){while(w.RACKM[k])k++;G.items[k]=p;G.cnt[k]=4;k++}w.HS[4].cust={no:99,order:[{p:w.knownProds()[0],n:1,got:0}],t:0,t3:999}}"
STOCK = """(()=>{const w=__wh,G=w.G,kp=w.knownProds();let k=0;for(const p of kp.slice(0,8)){while(w.RACKM[k])k++;G.items[k]=p;G.cnt[k]=4;k++}})()"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK); await g(STOCK)
        # ---- the delivery: no note, no
        # bill; it lands straight in the box and the put-away clock starts
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=0;const b0=w.boxCount(),rm=Math.floor(w.freeSpots()*2/3);w.openOrder();const n=w.boxCount()-b0;
          return{phase:G.phase,ov:w.ovOpen(),stars:G.stars,n,room:rm*3,T:G.phaseT,want:Math.min(180,30+2*w.boxThings()),price:'price' in G,note:'note' in G}})()""")
        c(r['phase'] == 'stock' and not r['ov'] and r['stars'] == 0 and 0 < r['n'] and abs(r['T'] - r['want']) < 0.01 and not r['price'] and not r['note'],
          f"Next delivery: free (no stars needed), straight into the box with no card; the put-away clock starts {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.phaseT=50;const s0=G.stars;document.querySelector('#act').click();const b=G.stars-s0;return[G.phase,b,w.RS.k.early]})()""")
        c(r == ['rush', 3, 3], f"Open Shop early: 1★ for every 15 s left {r}")
        await g("__wh.endRush(false);__wh.closeOv()")
        await g(BLANK); await g(STOCK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=4;w.rollSupply();G.stars=0;w.autoOrder();const some=Object.keys(G.ord).length;
          for(let k=0;k<w.N;k++)if(!w.RACKM[k]&&G.items[k]<0){G.items[k]=w.knownProds()[0];G.cnt[k]=1}w.autoOrder();return[some>0,Object.keys(G.ord).length]})()""")
        c(r[0] and r[1] > 0, f"no stars: it comes all the same; a full floor: it still comes {r}")
        # the truck: what you sold since the last delivery and a margin
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,n=()=>Object.values(G.ord).reduce((a,b)=>a+b,0);G.rounds=0;G.stars=9999;for(const p of w.knownProds())G.sup[p]=99;
          G.sold=0;w.autoOrder();const a=n();G.sold=30;w.autoOrder();const b=[n(),G.sold];G.rounds=10;G.sold=30;const want=Math.ceil(w.truckSize()/3);w.autoOrder();const c=[n(),want];
          for(let k=0;k<21;k++)if(G.items[k]<0){G.items[k]=w.knownProds()[0];G.cnt[k]=1}G.sold=30;w.autoOrder();return[a,b,c,n()]})()""")
        c(r[0] == 4 and r[1] == [12, 0] and r[2][1] <= r[2][0] <= r[2][1] + 2 and r[2][1] > 12 and r[3] == r[2][0], f"Shop trucks: 12 things at least; what you sold + 6 (more as the days go on; 10 is an ordinary day), and no less on a fuller floor; the count starts over {r}")
        r = await g("(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.sold=0;w.HS[0].cust={order:[{p,n:2,got:0}],t:0,t3:60};G.hand=[p,p];w.serveAt(0);return G.sold})()")
        c(r == 2, f"what you hand to customers counts as sold {r}")
        # ---- floor pressure: when the floor runs out of space, things stay in the box; rack sales aren't replaced; the
        # put-away clock counts the whole box, up to 180 s
        r = await g("(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.sold=0;w.HS[0].open=true;w.HS[0].cust={order:[{p:kp[0],n:2,got:0},{p:kp[1],n:2,got:0,clr:true,val:w.rackVal(kp[1],2)}],t:0,t3:60};G.hand=[kp[0],kp[1],kp[0],kp[1]];w.serveAt(0);w.HS[0].cust=null;return G.sold})()")
        c(r == 2, f"a rack line handed over isn't counted toward the next truck, the rest is {r}")
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),n=()=>Object.values(G.ord).reduce((a,b)=>a+b,0);G.rounds=10;for(const p of w.knownProds())G.sup[p]=99;
          G.sold=30;const empty=w.truckSize();for(let k=0;k<w.N;k++)if(!w.RACKM[k]&&G.items[k]<0){G.items[k]=kp[k%kp.length];G.cnt[k]=4}const full=w.truckSize();
          G.box=[[kp[0],3],[kp[1],3],[w.RACK_T,1]];const left=w.boxThings();G.sold=30;const tb=w.truckSize();w.autoOrder();const ord=n()*3;w.placeOrder();
          return{empty,full,tb,left,ord,box:w.boxThings(),T:G.phaseT,want:Math.min(180,30+2*w.boxThings())+10*w.lvl('putaway')}})()""")
        c(r['empty'] == r['full'] and r['ord'] >= r['tb'] and r['tb'] == r['full'] - 2, f"a packed floor: the truck is just as big, all of it comes (6 in the box: its margin tops the box up to 20, 2 less) {r}")
        c(r['left'] == 6 and r['box'] == r['left'] + r['ord'] and abs(r['T'] - r['want']) < 0.01, f"what's left in the box stays; the put-away clock counts every thing in the box (not tiles) {r}")
        r = await g("(()=>{const w=__wh,G=w.G,c=G.cards.putaway;G.cards.putaway=0;const o=[w.putLen(20),w.putLen(40),w.putLen(75),w.putLen(200),w.PUT_CAP];G.cards.putaway=1;o.push(w.putLen(200));G.cards.putaway=c;return o})()")
        c(r == [70, 110, 180, 180, 180, 190], f"the put-away: 30 s + 2 s a thing, up to 180 s (was 110); Long put-away on top {r}")
        await g(BLANK); await g(STOCK)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.rounds=4;for(const p of kp)G.sup[p]=9;for(let k=0;k<w.N;k++)if(!w.RACKM[k]&&G.items[k]<0){G.items[k]=kp[k%kp.length];G.cnt[k]=4}
          w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=1e9});G.sold=20;w.RS.early={t:1e9,s:0};const b0=w.boxCount();w.earlyStep();const got=w.boxCount()-b0;w.endRush(false);w.closeOv();return got})()""")
        c(r > 0, f"the early truck comes onto a packed floor too, into the box {r}")
        # Clearout, Fire sale and Flash sale lower the stock as the rack's sales do
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),tot=()=>w.totalStock();for(let i=0;i<6;i++){G.items[i]=kp[i%4];G.cnt[i]=6}w.RACKK.slice(0,3).forEach((k,i)=>{G.items[k]=kp[i];G.cnt[k]=3});
          G.sold=0;const o=[];let t=tot();w.chargeDo('flash');o.push(t-tot());t=tot();w.fireSale();o.push(t-tot());t=tot();w.clearout();o.push(t-tot());return{gone:o,sold:G.sold}})()""")
        c(r['gone'][0] > 0 and r['gone'][1] > 0 and r['gone'][2] > 0 and r['sold'] == 0, f"Fire sale, Clearout and Flash sale sell, and the next truck doesn't replace it {r}")
        # ---- customers
        await g(BLANK); await g(STOCK)
        r = await g("""(()=>{const w=__wh,G=w.G;w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});let n=0,bad=0,rk=0;
          const p=w.knownProds()[0];G.items[w.RACKK[0]]=p;G.cnt[w.RACKK[0]]=4;
          for(let i=0;i<500;i++){w.HS.forEach(h=>h.cust=null);const x=w.newCust(1);if(!x)continue;n++;if(x.custom||x.need)bad++;const st=w.stockCounts(),fit=o=>Object.keys(st).filter(q=>w.fitsWild(o,+q)).reduce((a,q)=>a+st[q],0);for(const o of x.order){if(o.clr){rk++;if(o.n<2||o.n>4||o.val!==w.rackVal(o.p,o.n))bad++}else if(o.w?o.n>fit(o):o.n>(st[o.p]||0))bad++}}
          return{n,bad,rk}})()""")
        c(r['n'] > 400 and r['bad'] == 0, f"every customer wants plain lines (or a wild one), and only what you have (no custom orders) {r}")
        c(r['rk'] > 0, "customers pick things up from the clearance rack, 2–4 at a clearance price")
        # ---- serving and pay
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),h=w.HS[0];h.open=true;h.cust={order:[{p:kp[0],n:2,got:0},{p:kp[1],n:1,got:0},{p:kp[2],n:2,got:0,clr:true,val:w.rackVal(kp[2],2)}],t:0,t3:60};
          G.hand=[kp[1],kp[0]];w.serveAt(0);const a=[h.cust.order[0].got,h.cust.order[1].got,G.hand.length];G.hand=[kp[2],kp[0],kp[2]];const s0=G.stars;w.serveAt(0);
          return{a,gone:h.cust===null,paid:G.stars-s0,want:3+2*w.priceOf(kp[0])+w.priceOf(kp[1])+w.rackVal(kp[2],2)}})()""")
        c(r['a'] == [1, 1, 0], f"they take what they want in any order {r['a']}")
        c(r['gone'] and r['paid'] == r['want'], f"served: 3★ for speed + the sale, clearance lines at their clearance price only ({r['paid']}★ = {r['want']}★)")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),h=w.HS[1];h.open=true;h.cust={order:[{p:kp[3],n:1,got:0}],t:150,t3:60};G.hand=[kp[3]];const s0=G.stars;w.serveAt(1);return G.stars-s0-w.priceOf(kp[3])})()""")
        c(r == 1, f"slow service: fewer stars ({r}★)")
        # ---- the summary: a row for each kind of star, adding up to the total; nothing about asks or things you were out of
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.closeOv();G.phaseT=45;G.phase='stock';G.hand=[];
          w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});
          const h=w.HS[0];h.open=true;h.cust={order:[{p:kp[0],n:1,got:0},{p:kp[1],n:2,got:0,clr:true,val:2}],t:0,t3:60};G.hand=[kp[0],kp[1],kp[1]];w.serveAt(0);
          w.HS[1].open=true;w.HS[1].cust={order:[{p:kp[3],n:9,got:0}],t:0,t3:60};w.endRush(false);
          const rows=[...document.querySelectorAll('#ovc .srow b')].map(b=>+b.textContent.replace('−','-').replace(/[+★]/g,'')),tot=+document.querySelector('#ovc .bigstars').dataset.n;
          const txt=document.querySelector('#ovc').textContent;w.closeOv();return{rows,tot,sum:rows.reduce((a,b)=>a+b,0),rs:w.G.lastRS.stars,words:/on the board|back order|asks|out of|ask/i.test(txt)}})()""")
        c(r['sum'] == r['tot'] == r['rs'] and len(r['rows']) >= 3, f"the summary's rows add up to its total {r}")
        c(not r['words'], "the summary says nothing about things you were out of")
        await g(BLANK); await g(STOCK)
        # ---- customers ask only for what you have
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});let bad=0,n=0;const st=w.stockCounts();
          for(let i=0;i<300;i++){const c=w.newCust();if(!c)continue;n++;for(const o of c.order)if(o.w?!Object.keys(st).some(q=>st[q]>0&&w.fitsWild(o,+q)):!(st[o.p]>0))bad++}return[n>100,bad]})()""")
        c(r == [True, 0], f"customers ask only for lines you have {r}")
        # a delivery lands in a save of this version
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.rounds=3;w.landDelivery([kp[0],kp[0],kp[0]]);return G.v})()""")
        c(r == 57, f"save version 57 {r}")
        # ---- running out
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[1];w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});G.hand=[];G.box=[];
          for(let k=0;k<w.N;k++)if(G.items[k]===p){G.items[k]=-1;G.cnt[k]=0}G.items[20]=p;G.cnt[20]=1;
          const h=w.HS[0];h.open=true;h.cust={order:[{p,n:2,got:0},{p:kp[2],n:1,got:0}],t:0,t3:60};w.shortCheck();const a=h.cust.order.map(o=>o.n).join();
          const h1=w.HS[1];h1.open=true;h1.cust={order:[{p,n:2,got:0}],t:0,t3:60};G.items[20]=-1;G.cnt[20]=0;w.shortCheck();
          const h2=w.HS[2];h2.open=true;h2.cust={no:8,order:[{p,n:2,got:1}],t:0,t3:60};const s0=w.RS.served;w.shortCheck();return{a,gone1:h1.cust===null,paid:[h2.cust===null,w.RS.served-s0]}})()""")
        c(r['a'] == '1,1' and r['gone1'] and r['paid'] == [True, 1], f"run out of what a customer waits for: they let the short part go and stay for the rest; with nothing left they go, or pay for what they have {r}")
        # what a customer at the counter waits for is theirs: the selling charges leave it
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[1],q=kp[2];w.HS.forEach(h=>{h.cust=null;h.cd=999});G.hand=[];G.box=[];for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}
          const h=w.HS[0];h.open=true;h.cust={no:9,order:[{p,n:3,got:0}],t:0,t3:60};
          for(let k=0;k<3;k++){G.items[k]=p;G.cnt[k]=4}G.items[3]=q;G.cnt[3]=2;w.clearout();let left=0;for(let k=0;k<w.N;k++)if(G.items[k]===p)left+=G.cnt[k];
          for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.items[0]=p;G.cnt[0]=8;const us=G.cards.stacks;G.cards.stacks=2;h.cust.order=[{p,n:6,got:0}];w.fireSale();const fs=G.cnt[0];G.cards.stacks=us;
          h.cust=null;G.items[0]=-1;G.cnt[0]=0;KEEP;return{left,fs}})()""".replace('KEEP', KEEP))
        c(r['left'] == 3 and r['fs'] == 6, f"Clearout and Fire sale leave what a customer at the counter waits for {r}")
        # ---- the rush's end
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.closeOv();w.startRush(true);w.closeOv();w.setPanel('board');w.HS.forEach(h=>{h.cust=null;h.cd=999});
          const h=w.HS[0];h.open=true;h.cust={no:3,order:[{p:kp[0],n:2,got:0}],t:0,t3:60};w.setPanel('board');const rows=document.querySelectorAll('#boardS .br').length;
          w.endRush(false);const copies=document.querySelectorAll('#fx .fxrow').length;return{rows,copies,cust:w.HS.every(h=>!h.cust)}})()""")
        await pg.wait_for_timeout(500)
        r2 = await g("[!!document.querySelector('#fx .fxclosed'),document.querySelector('#fx .fxclosed')?.textContent]")
        await pg.wait_for_timeout(400)
        r3 = await g("__wh.CF.length")
        await g("__wh.closeOv()")
        c(r['rows'] >= 1 and r['copies'] >= r['rows'] and r['cust'] and r2 == [True, 'CLOSED'] and r3 > 30,
          f"the rush ends: the orders list's rows sweep out, a CLOSED sign stamps over it and confetti bursts; the counter is empty {r, r2, r3}")
        r = await g("""(()=>{const w=__wh,G=w.G,A=w.knownProds()[0];G.cards.clunk=1;w.hireBot();G.bot.carry=[A,A];const st=w.stockCounts(),carried=st[A];G.bot.carry=[];G.bot=null;G.cards.clunk=0;
          let on=0;for(let k=0;k<w.N;k++)if(G.items[k]===A)on+=G.cnt[k];return carried-on})()""")
        c(r == 2, f"what Clunk is carrying counts as stock {r}")
        # ---- no sale tickets: nothing goes on sale, and the supplier reorders every line
        await g(BLANK); await g(STOCK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=6;w.openOrder();return['sale' in G,w.ovOpen()]})()""")
        c(r == [False, False], f"no sale tickets, and no card for the delivery {r}")
        await g("__wh.closeOv()")
        # ---- the day: summary, day off every third rush; the day off opens the 🛒 store
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=2;G.pxm=1;w.startRush(true);w.endRush(false);const sum=document.querySelector('#ovc').textContent.includes('Closed');document.querySelector('#nx').click();
          const down=G.phase;return new Promise(res=>setTimeout(()=>{G.stars=200;const sto=w.stoTo===1;const bot=w.storeBuy('robots')&&!!G.bot;w.storeSlide(0);
            requestAnimationFrame(()=>requestAnimationFrame(()=>res({sum,down,sto,bot,ov:w.ovOpen(),act:document.querySelector('#act').textContent})))},300))})()""")
        c(r['sum'] and r['down'] == 'down' and r['sto'] and not r['ov'], f"after every third rush, a day off: the 🛒 store slides open {r}")
        c(r['bot'] and r['act'] == 'Next delivery', f"Clunk hired from the store (the Robots tile's first step) rolls in; then Next delivery {r}")
        await pg.wait_for_timeout(400)  # the store slides shut
        # ---- the upgrades: More orders to 5, Bargain hunters, Tip jar, Combo, Clunk to 6
        r = await g("""(()=>{const w=__wh,G=w.G,U=G.cards;G.need=1e9;G.pending=0;w.closeOv();U.orders=3;const counters=w.openN();
          const p=w.knownProds()[0];U.bargain=0;const half=w.clrPrice(p);U.bargain=3;const full=w.clrPrice(p);U.bargain=0;
          G.tidy.live=0;G.tidy.at=G.rounds;w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=999});U.tip=2;U.combo=1;const got=[];
          for(let i=0;i<3;i++){w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:0,t3:60};G.hand=[p];const s0=G.stars;w.serveAt(0);got.push(G.stars-s0)}
          const k=[w.RS.k.tip,w.RS.k.combo];U.tip=0;U.combo=0;
          G.items[20]=p;G.cnt[20]=3;U.clunk=5;if(!G.bot)w.hireBot();G.bot.on=true;w.tick(10);const night=w.B.mode!=='nap';const six=w.botLv().carry;U.clunk=4;w.tick(10);const nap=w.B.mode==='nap'&&G.phase==='rush';
          w.endRush(false);w.closeOv();U.orders=0;return{counters,half,full,got,k,night,six,nap}})()""")
        c(r['counters'] == 5, f"More orders goes up to 5 customers at the counter {r['counters']}")
        c(r['full'] > r['half'], f"Bargain hunters at 3: rack things pay full price {r['half'], r['full']}")
        c(r['got'][1] - r['got'][0] == 1 and r['got'][2] - r['got'][1] == 1 and r['k'][0] == 6 and r['k'][1] == 3, f"Tip jar (+2★ a perfect service) and Combo (+1★ more each in a row) in the Shop; the summary counts them {r['got'], r['k']}")
        c(r['night'] and r['six'] == 12 and r['nap'], f"Clunk 5 (the Robots path's night shift) works rushes too and carries 12; Clunk 4 naps in a rush {r}")
        # ---- the 🛒 store, any time, not only on a day off
        await g(BLANK); await g(STOCK)
        await g("(()=>{const G=__wh.G;G.rounds=3;G.cards.clunk=0;G.cards.combo=0;G.pxm=1;G.phase='stock';__wh.storeSlide(1)})()"); await pg.wait_for_timeout(300)
        r = await g("(()=>{const ids=[];for(const h of document.querySelectorAll('#sto .sth'))for(const b of h.nextElementSibling.querySelectorAll('[data-s]'))ids.push(b.dataset.s);return ids})()")
        c(r == ['lights', 'arms', 'stacks', 'robots', 'rack', 'floor', 'sweep', 'flash', 'freeze', 'rushdel', 'night', 'rehome', 'repack', 'reissue', 'clearout', 'happy'], f"the store: Upgrades (one Robots tile, shelf racks, Floor column), then the charges (the Night Crew, Rehome a color, Repack a bay and Reissue among them), Clearout and Happy hour {r}")
        r = await g("['arms','sweep','happy'].map(id=>__wh.stoPrice(id))")
        c(r == [15, 15, 30], f"at the start, the prices are the base prices {r}")
        # buying them
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=2000;const p=w.knownProds()[0];const before=w.capAt(30,p);
          w.storeBuy('stacks');w.takeCard('clink');const cap=w.capAt(30,p);G.box=[];for(const k of w.RACKK){G.items[k]=-1;G.cnt[k]=0}
          for(let k=0;k<w.FN;k++)if(G.items[k]===p&&!w.botSq(k)){G.items[k]=-1;G.cnt[k]=0}G.items[2]=p;G.cnt[2]=3;G.items[40]=p;G.cnt[40]=1;
          const why0=w.nowWhy('sweep'),ok1=w.storeBuy('sweep'),moved=G.items[40]===-1,ok2=w.storeBuy('sweep'),why2=w.nowWhy('sweep');
          const fl=[w.nowWhy('flash'),w.storeBuy('flash')],fr=[w.nowWhy('freeze'),w.storeBuy('freeze')];
          return {before,cap,up:[G.cards.stacks,G.cards.clink],clink:!!G.bot3,spent:2000-G.stars,sweep:[why0,ok1,moved,ok2,why2],fl,fr,box:G.box.length}})()""")
        c(r['cap'] == r['before'] + 1 and r['up'] == [1, 1] and r['clink'], f"Taller stacks bought, Clink hired, and at work {r}")
        c(r['sweep'] == ['', True, True, False, 'All gathered'] and r['box'] == 0 and r['spent'] == 20 + 15,
          f"a charge acts as it's bought (Sweep gathers the stray at once; no tile); with nothing to do it can't be bought, and costs nothing {r}")
        c(r['fl'] == ['Rack empty', False] and r['fr'] == ['In a rush', False], f"one that can't act now says why and can't be bought (Flash sale: the rack's empty; Freeze: in a rush) {r}")
        await g("__wh.storeSlide(0)"); await pg.wait_for_timeout(300)
        r = await g("document.querySelectorAll('#chg [data-ch]').length")
        c(r == 0, f"no charges in the tool row {r}")
        # Freeze waits for a rush, then stops patience
        r = await g("""(()=>{const w=__wh,G=w.G;const u=(w.chargeDo('freeze')!==false);const a=[G.freezeT,u];G.phase='stock';G.phaseT=99;w.tick(60);const b=[G.freezeT,u];
          w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});const p=w.knownProds()[0];w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:0,age:0,t3:60};w.tick(120);
          const t=w.HS[0].cust.t;G.hand=[p];const s=w.RS.k.sales||0;w.serveAt(0);return [a,b,Math.round(G.freezeT),t,(w.RS.k.sales||0)-s,w.priceOf(p)]})()""")
        c(r[0] == [15, True] and r[1] == [15, True], f"Freeze waits for a rush (its clock doesn't run while putting away) {r[:2]}")
        c(r[2] == 13 and r[3] == 0 and r[4] == r[5], f"in the rush: patience frozen {r[2:]}")
        # the deals come once a shop, as level-ups: Overtime pay, +50% stars and deliveries 25% bigger from then on; Fire sale, piles
        # over 4 sell and the next delivery doubled
        r = await g("""(()=>{const w=__wh,G=w.G;w.takeCard('overtime');const s=G.stars;w.earn('sales',10);const a=G.stars-s;
          w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv();G.phase='stock';const t1=w.truckSize();G.cards.overtime=0;const t0=w.truckSize();G.cards.overtime=1;return [a,Math.round(t1/t0*100)/100,w.cardPool().some(x=>x.c.id==='overtime')]})()""")
        c(r[0] == 15 and abs(r[1] - 1.25) < 0.05 and not r[2], f"Overtime pay: +50% stars, deliveries 25% bigger; dealt once a shop {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.cards.overtime=0;G.box=[];G.items[20]=p;G.cnt[20]=8;G.shelf[20]=1;const s=G.stars;w.takeCard('fire');const a=[G.cnt[20],G.stars-s>0];
          w.landDelivery(Array(10).fill(p),0);G.shelf[20]=0;return [a,__wh.boxCount()]})()""")
        c(r == [[4, True], 20], f"Fire sale: the pile over 4 sells its extra; the next delivery doubled {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}return (w.chargeDo('clearout')!==false)})()""")
        c(r is False, f"nothing to do: its button shakes and it's kept {r}")
        # the Box condenser in the Shop (one level)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.cards.sorter=1;G.box=[[p,1],[p,2],[w.knownProds()[1],1]];G.phase='stock';G.phaseT=99;w.tick(2);const a=G.box.filter(b=>b[1]>0).map(b=>b[1]);
          const n=w.CARD.sorter.name;G.cards.sorter=0;return [a,n]})()""")
        c(r == [[3, 1], 'Box condenser'], f"the Box condenser (the Box sorter renamed) merges matching piles in the box {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),[p,q,u,v]=kp;G.cards.sorter=1;G.box=[[p,1],[q,0],[u,2],[p,2],[v,0],[q,1]];w.toBox([v,v]);const a=G.box.map(b=>b[1]>0?b[0]:-1),n=w.boxThings();
          w.takeBox(1,true);G.hand=[];const hole=G.box.some(b=>b[1]<=0);G.box=G.box.filter(b=>b[1]>0).concat([[q,0]]);w.toBoxNow([w.RACK_T]);const bought=G.box.some(b=>b[1]<=0);
          G.cards.sorter=0;G.box=[[p,1],[q,0],[u,2]];w.toBox([v]);const none=G.box.some(b=>b[1]<=0);G.box=[];return[a.join()===[p,u,q,v].join(),a.includes(-1),n,hole,bought,none]})()""")
        c(r == [True, False, 8, True, False, True], f"with the Box condenser, things landing in the box merge, then the piles slide left in order and the holes are trimmed; taking a pile leaves a hole until the next landing (a delivery or a buy); without it the box keeps its holes {r}")
        # ---- the stars from Flash sale, Clearout, Fire sale and everyone served fly up to ★, which bounces
        async def flies(js):
            await pg.wait_for_timeout(1500)  # earlier flights land first
            await g("document.querySelectorAll('#fx .fxstar').forEach(e=>e.remove())")
            r = await g(js); await pg.wait_for_timeout(120)
            n = await g("document.querySelectorAll('#fx .fxstar').length")
            ys = await g("[...document.querySelectorAll('#fx .fxstar')].map(e=>parseFloat(e.style.top))")
            await pg.wait_for_timeout(1800)
            shown = await g("[document.querySelector('#stars').textContent.replace(/\\D/g,''),String(__wh.G.stars)]")
            return r, n, ys, shown
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=Infinity;G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];G.need=1e9;G.cards.overtime=0;w.setPanel('board')})()""")
        r, n, ys, shown = await flies("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items[44]=kp[0];G.cnt[44]=6;G.items[46]=kp[1];G.cnt[46]=3;const s0=G.stars;(w.chargeDo('flash')!==false);return[G.stars-s0,w.spotBox(44).top,document.querySelectorAll('#fx .fxrise').length]})()""")
        c(r[0] > 0 and n >= 2 and min(ys) > r[1] - 30 and shown[0] == shown[1] and r[2] == 2, f"Flash sale's stars fly up from the rack spots that sold, out of the sold things' rising pictures, and ★ counts up to them {r, n, ys, shown}")
        r, n, ys, shown = await flies("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.items[3]=kp[0];G.cnt[3]=4;G.items[10]=kp[0];G.cnt[10]=3;G.items[20]=kp[1];G.cnt[20]=2;const s0=G.stars;w.clearout();return[G.stars-s0,document.querySelectorAll('#fx .fxrise').length]})()""")
        c(r[0] > 0 and r[1] >= 2 and n >= 2 and shown[0] == shown[1], f"Clearout's stars fly up from the piles, each sold one's picture rising {r, n, shown}")
        r, n, ys, shown = await flies("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.items[3]=kp[0];G.cnt[3]=8;G.items[30]=kp[1];G.cnt[30]=7;const s0=G.stars;w.fireSale();G.extra=0;return[G.stars-s0,document.querySelectorAll('#fx .fxrise').length]})()""")
        c(r[0] > 0 and r[1] == 2 and n >= 2 and shown[0] == shown[1], f"Fire sale's stars fly up from the piles it sold from, a picture of what sold rising from each {r, n, shown}")
        r, n, ys, shown = await flies("""(()=>{const w=__wh,G=w.G;G.phase='rush';w.newRush();w.RS.served=3;const s0=G.stars;w.endRush(true);w.closeOv();const d=G.stars-s0;G.phase='stock';G.phaseT=Infinity;return[d]})()""")
        c(r[0] >= 2 and n >= 1 and shown[0] == shown[1], f"everyone served: its stars fly up to ★ {r, n, shown}")
        r = await g("""(()=>{const w=__wh;const a=w.shareOut(10,[[0,3],[0,1],[0,0]]).map(s=>s[1]);const b=w.shareOut(3,[[0,1],[0,1],[0,1],[0,1]]).map(s=>s[1]);return[a,b.reduce((x,y)=>x+y,0)]})()""")
        c(r == [[8, 2, 0], 3], f"the stars are shared out in whole stars by where they were earned {r}")
        # ---- saves
        r = await g("""(()=>{const w=__wh;w.save();const s=JSON.parse(localStorage.getItem('stockroom.v14'));return[s.v,Object.keys(localStorage).filter(k=>k.startsWith('stockroom.')&&!['stockroom.v14','stockroom.snd','stockroom.pat','stockroom.notime'].includes(k))]})()""")
        c(r == [57, []], f"one save, stockroom.v14 (v 57) {r}")
        await g("__wh.G.phase='sum';localStorage.setItem('stockroom.v14',JSON.stringify({...JSON.parse(localStorage.getItem('stockroom.v14')),v:12,rounds:5}))"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        c(await g("__wh.G.rounds===0&&__wh.G.v===57"), "a save from another version starts fresh")
        # ---- the play-time clock: this shop's own,
        # saved with it, first on the bar (thin bar too), stopped while a card is up, h:mm:ss from an hour
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=Infinity;G.ct=3*3600+25*60+7;const a=icText(document.querySelector('#phase'));w.tick(60);const t1=G.ct;
          document.querySelector('#menuB').click();w.tick(120);const t2=G.ct;w.closeOv();w.save();return[icStr(w.clockText()),t1,t2,JSON.parse(localStorage.getItem('stockroom.v14')).ct]})()""")
        c(r[0] == '⏱3:25:08' and abs(r[1] - 12308) < 0.01 and r[2] == r[1] and abs(r[3] - r[1]) < 0.01, f"the Shop's clock: how long you've played this shop, stopped while a card is up, saved {r}")
        r = await g("(()=>{const w=__wh;w.G.ct=125;return icStr(w.clockText())})()")
        c(r == '⏱2:05', f"under an hour it reads m:ss {r}")
        # the bar's clock beside 📷 and 🛒
        r = await g("""new Promise(res=>{const w=__wh,G=w.G;G.ct=125;w.save();setTimeout(()=>{const k=document.querySelector('#clk'),m=document.querySelector('#phoB'),p=document.querySelector('#phase'),W=document.querySelector('#clkW');
          const kr=k.getBoundingClientRect(),wr=W.getBoundingClientRect();res([icText(k),Math.round(m.getBoundingClientRect().left-kr.right),kr.top<wr.bottom,icText(p).includes('⏱')])},350)})""")
        c(r[0] == '⏱2:05' and 0 <= r[1] <= 8 and r[2] and not r[3], f"the clock sits at the bar's far right, just left of 📷 and 🛒; the phase pill doesn't carry it {r}")
        r = await g("""new Promise(res=>{const w=__wh,G=w.G;document.querySelector('#phase').textContent='x'.repeat(80);setTimeout(()=>{w.save();setTimeout(()=>{const k=document.querySelector('#clk').getBoundingClientRect(),W=document.querySelector('#clkW').getBoundingClientRect();res(k.top>=W.bottom-0.5)},50)},0)})""")
        c(r, f"with the bar too full, the clock wraps out of sight {r}")
        # ---- the customers ramp: counters at rush 4 and 16, hurried from 9 and 19
        r = await g("""(()=>{const w=__wh,G=w.G,r0=G.rounds,t0=G.cards.orders,p0=G.cards.patient;G.cards.orders=0;G.cards.patient=0;const o=[];
          for(const r of [1,3,8,15,19]){G.rounds=r;o.push([w.openN(),w.UV('patience')])}G.cards.orders=1;G.rounds=3;o.push([w.openN(),0]);G.rounds=r0;G.cards.orders=t0;G.cards.patient=p0;return o})()""")
        c(r == [[2, 1], [3, 1], [3, 0.85], [4, 0.85], [4, 0.75], [4, 0]], f"the customers ramp: a counter more from rush 4 and 16, hurried ×0.85 from 9 and ×0.75 from 19, on top of More orders {r}")
        # ---- Clank, the box robot: bought like Clunk and Clink; he sorts the box by color, then by thing
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();return[w.RB_STEPS.map((s,i)=>s[0]==='clank'?i+1:0).filter(Boolean),w.CARD.clank.max,w.CARD.clank.name,!w.dealt(w.CARD.clank),!!w.stoE('clank')]})()""")
        c(r == [[4, 7, 13, 19], 4, 'Clank', True, False], f"Clank comes on the Robots path (steps 4, 7, 13, 19), four levels, never dealt, no tile of his own {r}")
        setup = """(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=Infinity;G.cards.sorter=0;[G.bot,G.bot3,...(G.xbots||[])].forEach(b=>{if(b)b.on=false});G.batch=Math.max(G.batch,8);const kn=w.knownProds();
          const by=kn.map(p=>[w.dec(p).b,w.dec(p).g,p]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(x=>x[2]);
          const pick=[by[3],by[0],by[5],by[1],by[0],by[4],by[2],by[3],by[6],by[1]];G.box=pick.map(p=>[p,2]);G.box.splice(4,0,[by[2],0]);G.box.push([w.ULD_T,1]);G.box.splice(2,0,[w.RACK_T,1]);
          w.CK.bots.length=0;w.setPanel('tray');return by.slice(0,7)})()"""
        sortedq = "(()=>{const w=__wh,G=w.G,k=b=>w.isFix(b[0])?1e9:w.dec(b[0]).b*128+w.dec(b[0]).g;return G.box.every(b=>b[1]>0)&&G.box.every((b,i)=>!i||k(G.box[i-1])<=k(b))})()"
        await g("__wh.G.cards.clank=0"); by = await g(setup); await g("__wh.tick(600)")
        none = await g(sortedq)
        # Clank 1 sorts by color alone: the colors in order, the things within a color as they came
        await g("__wh.G.cards.clank=1"); await g(setup); await g("(()=>{const w=__wh;let n=0;while(n<3000&&w.clankWork()){w.tick(6);n+=6}})()")
        r = await g("(()=>{const w=__wh,G=w.G,cs=G.box.filter(b=>!w.isFix(b[0])).map(b=>w.dec(b[0]).b),ks=G.box.filter(b=>!w.isFix(b[0])).map(b=>w.dec(b[0]).b*128+w.dec(b[0]).g);return[cs.every((c,i)=>!i||cs[i-1]<=c),ks.every((k,i)=>!i||ks[i-1]<=k)]})()")
        c(r[0], f"Clank 1 sorts the box by color alone (things within a color left as they came) {r}")
        await g("__wh.G.cards.clank=2"); await g(setup); await g("getComputedStyle(document.querySelector('#tray')).display==='none'&&__wh.setPanel('tray')"); await pg.wait_for_timeout(100)
        box = await pg.locator('#tray').bounding_box()
        await pg.mouse.move(box['x'] + 40, box['y'] + 60); await pg.mouse.down()
        held = await g("(()=>{const w=__wh,G=w.G,b0=JSON.stringify(G.box);w.tick(300);return JSON.stringify(G.box)===b0})()")
        await pg.mouse.up(); await pg.wait_for_timeout(50)
        n1 = await g("(()=>{const w=__wh;let n=0;while(n<3000&&!"+sortedq+"){w.tick(6);n+=6}return n})()")
        await pg.wait_for_timeout(120)
        res = await g("(()=>{const w=__wh,G=w.G;w.ckDraw();const c=document.querySelector('#trayS canvas.ckv');let ink=0;if(c){const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<d.length;i+=4)ink+=d[i]>0}return [G.box.map(b=>w.isFix(b[0])?'tile':b[0]),ink]})()")
        order = [x for x in res[0] if x != 'tile']
        c(not none and held and n1 < 3000 and res[0][-2:] == ['tile', 'tile'] and order == sorted(order, key=lambda p: by.index(p)) and res[1] > 200,
          f"Clank sorts the box by color, then by thing, tiles last, holes closed; nothing moves while a finger is down; he's drawn in the tray, a robot like the others {held} {n1} {res}")
        # he roams the box swapping piles; what he holds stays in its slot (shown empty) till he swaps it on
        await g(setup)
        mid = await g("""(()=>{const w=__wh,G=w.G,n0=G.box.length,t0=w.boxCount();let n=0,b;while(n<600){w.tick(1);n++;b=w.CK.bots[0];if(b&&b.L>=0&&b.moving)break}
          if(!b||b.L<0)return null;const L=b.L,ref=G.box[L],x0=b.x,y0=b.y;let swaps=0,last=JSON.stringify(G.box.map(q=>q[0]));
          for(let i=0;i<400&&swaps<3;i++){w.tick(1);const s=JSON.stringify(G.box.map(q=>q[0]));if(s!==last){swaps++;last=s}}
          return {held:!!ref,count:w.boxCount()===t0,len:G.box.length===n0,moved:Math.hypot(b.x-x0,b.y-y0)>0.5||swaps>0,swaps,L}})()""")
        hole = await g("(()=>{const w=__wh,b=w.CK.bots[0];let n=0;while((!b||b.L<0)&&n<600){w.tick(1);n++}if(!b||b.L<0)return 'none';w.setPanel('tray');w.renderDock();const el=document.querySelector('#trayS').children[b.L];return el?el.className:'?'})()")
        c(mid and mid['held'] and mid['count'] and mid['len'] and mid['moved'] and mid['swaps'] >= 1 and (hole == 'none' or 'hole' in hole),
          f"he lifts a pile out of place and rolls it on, swapping it for the pile where it belongs; its slot shows empty, and the box's count never changes {mid} {hole}")
        speeds = []
        for lv in (1, 2, 3, 4):  # (set up and timed in one go, so the real clock can't sort any of it between)
            speeds.append(await g("([s,q,lv])=>{const w=__wh;w.G.cards.clank=lv;eval(s);let n=0;while(n<3000&&!eval(q)){w.tick(3);n+=3}return n}", [setup, sortedq, lv]))
        await g(setup)
        two = await g("(()=>{const w=__wh;w.tick(30);w.setPanel('tray');w.renderDock();return document.querySelectorAll('#trayS canvas.ckv').length})()")
        # Clank says '♪' as he finishes, '?' when a finger stops him mid-sort
        await g("__wh.G.cards.clank=1"); await g(setup); await pg.wait_for_timeout(50)
        n0 = await g("(()=>{const w=__wh;w.tick(60);return w.CK.sayN})()")
        await pg.mouse.move(box['x'] + 40, box['y'] + 60); await pg.mouse.down()
        q = await g("(()=>{const w=__wh;w.tick(6);return [w.CK.bots[0].say,w.CK.sayN]})()")
        await pg.mouse.up(); await pg.wait_for_timeout(50)
        fin = await g("(()=>{const w=__wh;let n=0;while(n<3000&&w.clankWork()){w.tick(3);n+=3}return [w.CK.bots[0].say,w.CK.sayN]})()")
        home = await g("(()=>{const w=__wh,G=w.G,b=w.CK.bots[0];let n=0;while(n<1200&&(b.moving||n<2)){w.tick(1);n++}const L=G.box.length;return [b.x,b.y,Math.floor(L/3),L%3,b.moving,w.clankDue()===Infinity]})()")
        c(home[0] == home[2] and home[1] == home[3] and not home[4] and home[5], f"done, he rolls to the far end of the box and sits in the first empty space past the last pile, never on a pile, and asks for no more wakes {home}")
        # the box scrolled to its far end: his lifts redraw the tray, which must not read as a swipe. In real time,
        # nobody touching: he sorts it all without once saying '?'
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=Infinity;G.cards.sorter=0;G.cards.clank=3;const kn=w.knownProds();
          G.box=[];for(let i=0;i<30;i++)G.box.push([kn[(i*7)%kn.length],1+(i%3)]);w.CK.bots.length=0;w.setPanel('tray');w.renderDock()})()""")
        await pg.wait_for_timeout(100)
        await g("(()=>{const s=document.querySelector('#trayS');s.scrollLeft=s.scrollWidth})()")
        await pg.wait_for_timeout(400)
        s0 = await g("__wh.CK.sayN")
        try:
            await pg.wait_for_function("!__wh.clankWork()", timeout=90000); done = True
        except Exception: done = False
        await pg.wait_for_timeout(300)
        far = await g("(()=>{const w=__wh,b=w.CK.bots[0];return [w.CK.sayN,b.say]})()")
        c(done and far[0] == s0 + 1 and far[1] == '♪', f"with the box scrolled to its far end he sorts it all in real time, never stopping to say '?' (his lifts redrawing the tray aren't a swipe) {done} {s0} {far}")
        c(q[0] == '?' and q[1] == n0 + 1 and fin[0] == '♪' and fin[1] == n0 + 2, f"Clank says '?' when a finger stops him mid-sort and '♪' as he finishes, by his head in the box {q} {fin}")
        await g("__wh.G.cards.clank=4")
        c(speeds[0] > speeds[1] > speeds[2] > speeds[3] and two == 2, f"each level sorts faster: twice as fast, faster again, then a second Clank rolling about the box too {speeds} {two}")
        await g("(()=>{const w=__wh,G=w.G;G.cards.clank=0;G.box=[]})()")
        # ---- demand follows stock: a rush's customers ask for about 20% of what's for sale
        dem = []
        for rounds, floorN, boxN in [[3, 20, 10], [20, 400, 250]]:
            dem.append(await g(f"""(()=>{{const w=__wh,G=w.G;w.closeOv();G.help=false;G.batch=20;G.need=1e9;const kn=w.knownProds();while(w.W<{7 if floorN < 100 else 21})w.growFloor();
              G.rounds={rounds};G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);G.box=[];let k=0,left={floorN};
              for(let i=0;left>0&&k<w.FN;i++,k++){{if(w.botSq(k))continue;const n=Math.min(4,left);G.items[k]=kn[i%kn.length];G.cnt[k]=n;left-=n}}
              for(let i=0;i<{boxN};i++)G.box.push([kn[(i*7)%kn.length],1]);
              const sale=w.saleCount(),base=w.custBase(),L=w.rushLen();G.phase='stock';G.phaseT=30;w.startRush(false);w.closeOv();const T=G.phaseT,om=w.RS.om;
              let guard=0;while(G.phase==='rush'&&guard++<20000){{w.HS.forEach(h=>{{if(h.cust){{h.cust=null;h.cd=1}}}});w.tick(30)}}
              w.closeOv();return {{sale,want:w.RS.want,pct:w.RS.asked/sale,cust:w.RS.total,base,om,grow:T/L}}}})()"""))
        a, z = dem; w_dem = await g('__wh.DEMAND')
        c(a['cust'] == a['base'] and a['om'] == 1 and a['grow'] == 1 and z['want'] == round(w_dem * z['sale']) and w_dem - 0.03 <= z['pct'] <= w_dem + 0.05 and 1 < z['om'] <= 1.5 and 1 < z['grow'] <= 1.6,
          f"customers ask for about 20% of what's for sale each rush: a small shop's rush is unchanged; a big one's orders grow (at most ×1.5) and the rush runs longer (at most ×1.6) {dem}")
        await g("(()=>{const w=__wh,G=w.G;G.box=[];G.phase='stock';G.phaseT=60})()")
        # ---- leaving the app mid-rush: the rush is saved with the shop and comes back at the same moment, paused (B3)
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.help=false;G.phase='stock';G.phaseT=60;w.startRush(false);w.closeOv();const kp=w.knownProds(),H=w.HS;
          H.forEach(h=>{h.cust=null;h.cd=999});H[0].open=H[1].open=true;
          H[0].cust={order:[{p:kp[0],n:2,got:1},{p:kp[1],n:1,got:0}],t:7.5,t3:40,no:3};H[1].cust={order:[{p:kp[2],n:1,got:0}],t:2,t3:30,no:4};H[1].cd=0;H[2].cd=4.25;
          w.RS.served=2;w.RS.total=4;w.RS.k.speed=5;w.RS.stars=9;G.phaseT=47.5;G.stars=123})()""")
        await pg.wait_for_timeout(100)
        before = await g("(()=>{const w=__wh,G=w.G;Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'));return {T:Math.round(G.phaseT*10),st:G.stars,hs:w.HS.map(h=>[h.open,h.cust&&h.cust.order.map(o=>o.p+':'+o.got+'/'+o.n).join(),h.cust&&Math.round(h.cust.t*10),h.cust&&h.cust.no]),rs:[w.RS.served,w.RS.total,w.RS.k.speed,w.RS.stars,w.RS.surprises.length],items:G.items.join(),len:Math.round(w.RS.len)}})()")
        # (above: the page hides, the app is left, and it saves, rush and all, in one write)
        saved = await g("(()=>{const o=JSON.parse(localStorage.getItem('stockroom.v14'));return [o.phase,!!o.rs,!!o.hs,o.stars]})()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(400)
        after = await g("(()=>{const w=__wh,G=w.G;return {T:Math.round(G.phaseT*10),st:G.stars,hs:w.HS.map(h=>[h.open,h.cust&&h.cust.order.map(o=>o.p+':'+o.got+'/'+o.n).join(),h.cust&&Math.round(h.cust.t*10),h.cust&&h.cust.no]),rs:[w.RS.served,w.RS.total,w.RS.k.speed,w.RS.stars,w.RS.surprises.length],items:G.items.join(),len:Math.round(w.RS.len)}})()")
        card = await g("[!!document.querySelector('#rbX'),icText(document.querySelector('#ovc')),__wh.panel,document.querySelectorAll('#boardS .br[data-bh]').length]")
        c(saved == ['rush', True, True, 123], f"leaving mid-rush saves the shop with its rush and counter, in one write {saved}")
        near = lambda a, b: abs(a['T'] - b['T']) <= 1 and all(abs((x[2] or 0) - (y[2] or 0)) <= 1 for x, y in zip(a['hs'], b['hs']))
        strip = lambda a: {**a, 'T': 0, 'hs': [[h[0], h[1], 0, h[3]] for h in a['hs']]}
        same = near(after, before) and strip(after) == strip(before)
        c(same, f"back in the app: the same rush at the same moment (to a tenth of a second) (clock, customers, their orders and patience, the rush's stars and count, the floor) {before} {after}")
        c(card[0] and 'Back to the rush' in card[1] and '2 customers waiting' in card[1] and card[2] == 'board', f"it opens paused under 'Back to the rush', on the orders list {card}")
        await pg.wait_for_timeout(600)
        t1 = await g("[Math.round(__wh.G.phaseT*10),Math.round(__wh.HS[0].cust.t*10)]")
        await pg.click('#rbX'); await pg.wait_for_timeout(700)
        t2 = await g("[Math.round(__wh.G.phaseT*10),Math.round(__wh.HS[0].cust.t*10),!document.querySelector('#ov').classList.contains('hidden')]")
        c(t1 == [after['T'], after['hs'][0][2]] and t2[0] < t1[0] and t2[1] > t1[1] and not t2[2], f"nothing ticks until 'Back to work'; then the clock and patience run on {t1} {t2}")
        # the soft hint: 8 s with nothing picked up or
        # handed over, the piles of the top order's next line not already all in hand pulse; off screen the scroll bar
        # points at the bay, or 📦 at the box; again every 8 s
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,o={};w.G.pxm=1;G.stars=99999;if(w.W<14)for(let i=0;i<7;i++)w.storeBuy('floor');w.closeOv();w.setViewF(0);
          G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];const kp=w.knownProds(),[p,q,r,s2]=kp,W=w.W;o.W=W;
          G.items[W+1]=p;G.cnt[W+1]=4;G.items[W+2]=q;G.cnt[W+2]=4;G.items[W+10]=r;G.cnt[W+10]=4;G.box=[[s2,3]];
          w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.HS[0].open=w.HS[1].open=w.HS[2].open=true;
          w.HS[0].cust={order:[{p,n:2,got:0},{p:q,n:1,got:0}],t:0,age:0,t3:60,no:1};w.HS[1].cust={order:[{p:r,n:1,got:0}],t:0,age:0,t3:60,no:2};w.hintPoke();
          w.tick(470);o.early=w.HINT;o.due=+w.hintDue().toFixed(2);w.tick(20);o.a=w.HINT&&[w.HINT.p===p,w.HINT.bay,w.HINT.box];
          G.hand=[p,p];w.tick(1);o.poke=[w.HINT,w.hintT<0.1];w.tick(489);o.b=w.HINT&&w.HINT.p===q;
          G.hand=[p,p,q];w.tick(490);o.c=w.HINT&&[w.HINT.p===r,w.HINT.bay];
          w.tick(470);o.gone=w.HINT;w.tick(20);o.again=!!w.HINT&&w.HINT.p===r;
          w.serveAt(0);o.served=[w.HINT,w.hintT<0.1];w.HS.forEach(h=>{h.cust=null;h.cd=1e9});
          w.HS[1].cust=null;w.HS[2].cust={order:[{p:s2,n:1,got:0}],t:0,age:0,t3:60,no:3};w.tick(490);o.d=w.HINT&&[w.HINT.p===s2,w.HINT.box,document.querySelector('#boxB').classList.contains('hint')];
          w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.tick(1);o.none=[w.HINT,w.hintDue()];w.endRush(false);w.closeOv();return o})()""")
        c(r['W'] >= 14 and r['early'] is None and abs(r['due'] - 0.17) < 0.05 and r['a'] == [True, -1, False],
          f"8 s into a rush with no progress, the first order's first line on screen pulses (not before) {r}")
        c(r['poke'] == [None, True] and r['b'] is True, f"picking up starts the count again; a line already all in hand is skipped {r}")
        c(r['c'] == [True, 1], f"the whole first order in hand: the next order's line, in another bay, points at Bay 2 {r}")
        c(r['gone'] is None and r['again'], f"it fades after its pulses and comes again 8 s later while still stuck {r}")
        c(r['served'] == [None, True], f"handing over starts the count again {r}")
        c(r['d'] == [True, True, True], f"a line only in the box: 📦 glows {r}")
        c(r['none'][0] is None and r['none'][1] == float('inf'), f"no orders waiting: no hint, nothing due {r}")
        # the soft hint with the box open: its piles of the line glow too, the floor's still pulse, and the box slides to the
        # first one out of sight; the slide isn't a swipe (Clank isn't stopped); a redraw keeps the glow; it ends with the hint
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,o={};w.closeOv();w.setViewF(0);G.items.fill(-1);G.cnt.fill(0);G.hand=[];const kp=w.knownProds(),p=kp[0],W=w.W;
          G.items[W+1]=p;G.cnt[W+1]=4;G.box=[];for(let i=0;i<45;i++)G.box.push([kp[1+i%3],2]);G.box.push([p,3]);G.box.push([kp[1],2]);G.box.push([p,1]);
          w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.HS[0].open=true;w.HS[0].cust={order:[{p,n:2,got:0}],t:0,age:0,t3:60,no:1};
          if(w.panel!=='tray')w.setPanel('tray');w.renderDock();const s=document.querySelector('#trayS');s.scrollLeft=0;o.sw=[s.scrollWidth,s.clientWidth];w.hintPoke();w.tick(490);
          const hb=()=>[...document.querySelectorAll('#trayS .tt.hint')].map(e=>+e.dataset.b);o.p=w.HINT&&w.HINT.p===p;o.floor=w.HINT&&w.HINT.bay;o.lit=hb();o.sliding=w.hintSliding();return o})()""")
        await pg.wait_for_timeout(900)
        r2 = await g("""(()=>{const w=__wh,s=document.querySelector('#trayS'),e=s.querySelector('.tt.hint'),l=s.scrollLeft;
          const seen=e&&e.offsetLeft>=l&&e.offsetLeft+e.offsetWidth<=l+s.clientWidth;w.renderDock();const kept=[...document.querySelectorAll('#trayS .tt.hint')].map(e=>+e.dataset.b);
          const hd=document.querySelector('#trayS .tt.hint').style.getPropertyValue('--hd');w.tick(160);w.renderDock();
          const after=document.querySelectorAll('#trayS .tt.hint').length;w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.endRush(false);w.closeOv();return{l,seen,kept,hd,after,hint:w.HINT}})()""")
        c(r['p'] and r['floor'] == -1 and r['lit'] == [45, 47] and r['sliding'] and r['sw'][0] > r['sw'][1],
          f"box open when the hint fires: its two piles of the line glow, the floor's pile pulses too {r}")
        c(r2['l'] > 0 and r2['seen'], f"the box slid to the first glowing pile, out of sight before {r2}")
        c(r2['kept'] == [45, 47] and r2['hd'].startswith('-') and r2['after'] == 0 and r2['hint'] is None,
          f"a redraw mid-hint keeps the glow where it was; it's gone with the hint {r2}")
        # the box's glow is two pulses over the hint's 2.4 s, like the floor's; with the
        # line on the floor and in a shut box, 📦 pulses too; with the box open, the tray glows and 📦 doesn't
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,o={};w.closeOv();w.setViewF(0);G.items.fill(-1);G.cnt.fill(0);G.hand=[];const kp=w.knownProds(),p=kp[0],W=w.W;
          G.items[W+1]=p;G.cnt[W+1]=4;G.box=[[kp[1],2],[p,2]];w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.HS[0].open=true;
          w.HS[0].cust={order:[{p,n:2,got:0}],t:0,age:0,t3:60,no:1};if(w.panel==='tray')w.setPanel('board');w.renderDock();w.hintPoke();w.tick(490);
          const b=document.querySelector('#boxB'),cs=getComputedStyle(b,'::after');o.shut=[w.HINT&&w.HINT.p===p,w.HINT&&w.HINT.bay,b.classList.contains('hint'),cs.animationDuration,cs.animationIterationCount,cs.position==='absolute'&&getComputedStyle(b).position];
          b.classList.remove('hint');w.setPanel('tray');w.renderDock();w.hintPoke();w.tick(490);const e=document.querySelector('#trayS .tt.hint'),ts=e&&getComputedStyle(e,'::after');
          o.open=[b.classList.contains('hint'),!!e,ts&&ts.animationDuration,ts&&ts.animationIterationCount,ts&&ts.animationName];
          w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.endRush(false);w.closeOv();return o})()""")
        c(r['shut'][:5] == [True, -1, True, '2.4s', '1'] and r['shut'][5] in ('relative', 'absolute', 'fixed', 'sticky'),
          f"the line on the floor and in the shut box: the floor pulses and 📦 pulses twice with it {r}")
        c(r['open'] == [False, True, '2.4s', '1', 'hint2'], f"the box open: its pile pulses twice like the floor's, 📦 doesn't {r}")
        # wild orders: about 1 in 5, only with 3+ lines of it for sale, a line among plain lines, mixed fills, 10★ for one
        # kind; the hint lights every pile that fits
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,W=w.W,o={};w.closeOv();w.setViewF(0);G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];
          const R1=id(0,4,0),R2=id(0,9,0),R3=id(0,11,0),B1=id(5,4,0),B2=id(5,9,0),kp=w.knownProds();
          const put=(k,p,n)=>{G.items[k]=p;G.cnt[k]=n};put(0,R1,4);put(1,R2,4);put(2,R3,4);put(W,B1,4);put(W+1,B2,4);kp.slice(0,4).forEach((p,i)=>put(3*W+i,p,4));
          const ks=w.wildKeys(w.forSale());o.keys=ks.map(k=>k.w+k.v).sort();o.few=ks.filter(k=>k.ps.length<3).length;const fs=w.forSale(),cb=w.colOf(B1);o.blue=[ks.some(k=>k.w==='c'&&k.v===cb),Object.keys(fs).filter(q=>fs[q]>0&&w.colOf(+q)===cb).length];o.red=w.colOf(R1);o.fish=w.picOf(R1);
          w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=1e9});
          let wild=0,n=0,bad=0,over=0;for(let i=0;i<400;i++){const c=w.newCust();if(!c)continue;n++;const wl=c.order.filter(x=>x.w);if(wl.length){wild++;const x=wl[0];
            if(c.order.some(y=>!y.w&&!y.clr&&w.fitsWild(x,y.p)&&!w.inSeason(y.p)))bad++;if(x.n>12||x.n<1||x.p!==-1||x.got!==0||x.gv.length)over++;}}
          o.share=+(wild/n).toFixed(3);o.bad=bad;o.over=over;
          // serving: a plain line first, then the wild one; mixed fills pay each line's price, no bonus
          const s0=G.stars;w.RS.k={};w.HS[0].open=true;w.HS[0].cust={order:[{p:R1,n:1,got:0},{w:'c',v:o.red,p:-1,n:2,got:0,gv:[]}],t:0,age:0,t3:600,no:1};
          G.hand=[R1,R1,R2,B1];o.serve=w.serveAt(0);o.left=G.hand.slice();o.k=Object.assign({},w.RS.k);o.gained=G.stars-s0;o.price=w.priceOf(R1)*2+w.priceOf(R2);
          // one kind fills it: 10★ more
          w.RS.k={};w.HS[0].cust={order:[{w:'p',v:o.fish,p:-1,n:2,got:0,gv:[]}],t:0,age:0,t3:600,no:2};G.hand=[B1,R1];w.serveAt(0);o.mix=Object.assign({},w.RS.k);
          w.RS.k={};w.HS[0].cust={order:[{w:'p',v:o.fish,p:-1,n:2,got:0,gv:[]}],t:0,age:0,t3:600,no:3};G.hand=[B1,B1];w.serveAt(0);o.one=Object.assign({},w.RS.k);
          // promised: a wild want goes against the line that fits with the most left; short stock shrinks it
          w.HS[0].cust={order:[{w:'c',v:o.red,p:-1,n:3,got:0,gv:[]}],t:0,age:0,t3:600,no:4};G.cnt[1]=6;const pr=w.promised();o.pr=[pr[R1]||0,pr[R2]||0,pr[R3]||0];
          for(let k=0;k<G.items.length;k++)if(G.items[k]>=0&&w.colOf(G.items[k])===o.red){G.items[k]=-1;G.cnt[k]=0}put(2,R3,2);w.shortCheck();o.short=w.HS[0].cust&&w.HS[0].cust.order[0].n;{const st=w.stockCounts();o.reds=Object.keys(st).filter(q=>w.colOf(+q)===o.red).reduce((a,q)=>a+st[q],0)}
          w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.endRush(false);w.closeOv();return o})()""")
        c(('c' + str(r['red'])) in r['keys'] and r['few'] == 0 and r['blue'][0] == (r['blue'][1] >= 3),
          f"only a color or picture with 3+ lines for sale can be asked for wild (red with 3 lines yes; blue as many as it has) {r['keys']} {r['blue']}")
        c(0.12 <= r['share'] <= 0.29 and r['bad'] == 0 and r['over'] == 0, f"about 1 in 5 orders has a wild line, never beside a plain line that fits it {r['share']} {r['bad']} {r['over']}")
        c(r['serve'] is True and r['left'] == [w for w in [] ] + r['left'] and len(r['left']) == 1 and r['k'].get('wild') is None and r['k'].get('sales') == r['price'],
          f"handing over: the plain line takes its red fish first, the wild red line any mix of reds; each pays its own price, no bonus {r['left']} {r['k']} {r['price']}")
        c(r['mix'].get('wild') is None and r['one'].get('wild') == 10, f"any fish: a red and a blue fish pay no bonus; two blue fish pay 10★ more {r['mix']} {r['one']}")
        c(r['pr'] == [0, 3, 0] and r['reds'] < 3 and r['short'] == r['reds'], f"a wild want is promised from the red line with the most left; with fewer reds left than it wants, it asks for what's left {r['pr']} {r['short']} {r['reds']}")
        # shown as a swatch or a picture; the hint lights every pile that fits
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,W=w.W,o={};w.closeOv();w.setViewF(0);G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];
          const R1=id(0,4,0),R2=id(0,9,0),R3=id(0,11,0),B1=id(5,4,0),put=(k,p,n)=>{G.items[k]=p;G.cnt[k]=n};put(0,R1,4);put(W+3,R2,4);put(2*W+5,R3,4);put(1,B1,4);G.box=[[R2,2],[B1,2]];
          w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.HS[0].open=true;const red=w.colOf(R1);
          w.HS[0].cust={order:[{p:B1,n:1,got:0},{w:'c',v:red,p:-1,n:2,got:0,gv:[]}],t:0,age:0,t3:600,no:1};if(w.panel==='tray')w.setPanel('board');w.renderDock();
          const im=[...document.querySelectorAll('#boardS .br[data-bh="0"] .bi > span')].filter(e=>e.querySelector('img')).map(e=>[e.className.trim(),e.querySelector('img').getAttribute('src')===w.wildURL({w:'c',v:red})]);o.row=im;
          G.hand=[B1];w.hintPoke();w.tick(490);o.h=w.HINT&&[w.HINT.w,w.HINT.v===red,w.HINT.p];o.where=w.hintWhere(w.HINT).ks.sort((a,b)=>a-b);o.exp=[0,W+3,2*W+5];
          o.box=document.querySelector('#boxB').classList.contains('hint');o.pic=w.wildURL({w:'p',v:4}).startsWith('data:image');
          w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.endRush(false);w.closeOv();return o})()""")
        c(r['row'] == [['', False], ['wild', True]], f"the wild line shows as a red swatch beside the plain line {r['row']}")
        c(r['h'] == ['c', True, -1] and r['where'] == r['exp'] and r['box'] and r['pic'], f"the plain line in hand: the hint lights every red pile, and 📦 for the reds in the shut box {r}")
        # "any color of a picture" on a blank tile: a colorless face, a gray dashed edge, the picture in light ink
        r = await g("""(async()=>{const w=__wh,u=w.wildURL({w:'p',v:4},144),im=new Image();im.src=u;await im.decode();const c=document.createElement('canvas');c.width=c.height=144;const x=c.getContext('2d');x.drawImage(im,0,0);
          const d=x.getImageData(0,0,144,144).data,px=(i,j)=>{const k=(j*144+i)*4;return[d[k],d[k+1],d[k+2]]},near=(a,b)=>a.every((v,i)=>Math.abs(v-b[i])<=24);
          let edge=0,face=0;for(let i=20;i<124;i++){if(near(px(i,16),[0x7f,0x84,0x9c]))edge++;if(near(px(i,16),[0x31,0x32,0x44]))face++}
          let ink=0;for(let j=40;j<104;j++)for(let i=40;i<104;i++)if(near(px(i,j),[0xcd,0xd6,0xf4]))ink++;
          return[edge,face,ink,u!==w.wildURL({w:'c',v:4}),w.wildURL({w:'p',v:4},144)===u]})()""")
        c(r[0] >= 30 and r[1] >= 15 and r[2] >= 300 and r[3] and r[4], f"any color of a picture: the picture on a blank tile with a gray dashed edge, the dashes broken by the face {r}")
        # Rehome a color: 40★, ×1.5 a buy within a day; buying arms it and a tapped pile spends the stars, the button again
        # lets it go free; it happens at once, piles gliding
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,W=w.W,o={};w.closeOv();w.setViewF(0);w.G.pxm=1;G.stars=1000;G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];G.bcn.fill(0);G.hold.fill(0);G.rehN=0;G.rehD=-1;
          const R1=id(0,4,0),R2=id(0,9,0),R3=id(0,11,0),B1=id(5,4,0),Y=id(2,2,0),put=(x,y,p,n)=>{const k=w.ix(x,y);G.items[k]=p;G.cnt[k]=n;return k};
          const k0=put(1,1,R1,4),kb=put(2,1,B1,3),kr2=put(5,0,R2,2),kr3=put(4,4,R3,4),kx=put(0,5,R2,1),ky=put(3,3,Y,2);G.bcn[kr2]=1;G.hold[kx]=1;
          const tot=()=>{const m={};for(let k=0;k<G.items.length;k++)if(G.items[k]>=0)m[G.items[k]]=(m[G.items[k]]||0)+G.cnt[k];return JSON.stringify(m)},t0=tot();
          o.tile=w.STORE.some(e=>e.id==='rehome'&&e.sec==='c');o.state=w.stoState(w.stoE('rehome'));o.price=w.stoPrice('rehome');
          w.storeSlide(1);o.buy=w.storeBuy('rehome');o.armed=[w.rehArm&&w.rehArm.price,G.stars,!document.querySelector('#rehB').classList.contains('hidden'),document.querySelector('#rehB').classList.contains('on')];
          document.querySelector('#rehB').click();o.cancel=[w.rehArm,G.stars,document.querySelector('#rehB').classList.contains('hidden')];
          w.storeBuy('rehome');w.floorTap(6,5);o.empty=[!!w.rehArm,G.stars];
          w.floorTap(1,1);o.after=[w.rehArm,G.stars,G.rehN,w.stoPrice('rehome')];
          const reds=[];for(let k=0;k<w.FN;k++)if(G.items[k]>=0&&w.colOf(G.items[k])===w.colOf(R1)&&!G.hold[k])reds.push(k);
          const all=new Set(reds),seen=new Set([k0]),q=[k0];while(q.length){const k=q.pop();for(const j of w.nbrs(k))if(all.has(j)&&!seen.has(j)){seen.add(j);q.push(j)}}o.block=seen.size===reds.length&&reds.length===3;o.k0=G.items[k0]===R1&&G.cnt[k0]===4;
          o.x=[G.items[kx],G.hold[kx]];o.bcn=(()=>{for(let k=0;k<w.FN;k++)if(G.bcn[k])return [G.items[k],G.cnt[k]];return null})();o.r2=R2;o.tot=tot()===t0;o.air=w.AIR.size>0;
          o.blue=(()=>{for(let k=0;k<w.FN;k++)if(G.items[k]===B1)return [k!==kb,G.cnt[k]];})();o.y=G.items[ky]===Y;
          G.rehD=G.rehD-1;o.newday=w.stoPrice('rehome');
          // every color one block: nothing to do, dimmed
          G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);G.bcn.fill(0);put(0,0,R1,2);put(1,0,R2,2);put(5,5,B1,2);o.none=[w.rehomeable(),w.nowWhy('rehome'),w.stoState(w.stoE('rehome'))];
          w.storeSlide(0);return o})()""")
        c(r['tile'] and r['state'] == 'ok' and r['price'] == 40, f"Rehome a color is a charge in the Shop's store, 40★ to start {r}")
        c(r['buy'] is True and r['armed'] == [40, 1000, True, True] and r['cancel'] == [None, 1000, True],
          f"buying arms it (its button pressed in, no stars spent yet); its button again lets it go, free {r}")
        c(r['empty'] == [True, 1000], f"armed, a tap on an empty spot does nothing and it stays armed {r}")
        c(r['after'] == [None, 960, 1, 60] and r['block'] and r['k0'] and r['tot'] and r['air'],
          f"a tap on a red pile: its loose red piles come together beside it in one block, gliding; 40★ spent; the next costs 60★ {r}")
        c(r['x'][1] == 1 and r['bcn'] == [r['r2'], 2] and r['blue'][0] and r['blue'][1] == 3 and r['y'],
          f"the ✕ red pile stays; the beacon moves with its pile; the blue pile in the way swaps out; others untouched {r}")
        c(r['newday'] == 40 and r['none'] == [False, 'All gathered', 'no'], f"a new day, 40★ again; every color already one block: dimmed, All gathered {r}")
        # Repack a bay (30★, ×1.5 a use that day; between rushes; buy it, then tap the bay; tidy pays as usual): one bay laid out the Night Crew's way from its own things, the rest of the floor and the box as
        # they were (what doesn't fit goes in the box)
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,o={};w.closeOv();w.G.pxm=1;G.stars=1000;if(w.W<14)for(let i=0;i<7;i++)w.storeBuy('floor');w.closeOv();w.setViewF(7);
          G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];G.bcn.fill(0);G.hold.fill(0);G.rpN=0;G.rpD=-1;const B=7,put=(x,y,p,n)=>{const k=w.ix(x,y);G.items[k]=p;G.cnt[k]=n};
          const ls=[id(0,4,0),id(5,9,0),id(2,11,0),id(3,2,0),id(7,6,0),id(1,4,0)];let i=0;for(let y=0;y<6;y++)for(let x=0;x<7;x++)if((x*3+y)%4===0){put(B+x,y,ls[i%6],1+(i%3));i++}
          put(1,1,ls[0],3);put(3,4,ls[1],2);G.box=[[ls[2],2]];
          const snap=()=>{const m={};for(let k=0;k<G.items.length;k++)if(G.items[k]>=0)m[G.items[k]]=(m[G.items[k]]||0)+G.cnt[k];for(const b of G.box)m[b[0]]=(m[b[0]]||0)+b[1];return JSON.stringify(Object.keys(m).sort().map(k=>[k,m[k]]))};
          const bay1=()=>JSON.stringify([...Array(6)].map((_,y)=>[...Array(7)].map((_,x)=>[G.items[w.ix(x,y)],G.cnt[w.ix(x,y)]])));const t0=snap(),b0=bay1();
          o.state=[w.stoState(w.stoE('repack')),w.stoPrice('repack')];w.storeSlide(1);o.buy=w.storeBuy('repack');o.armed=[w.rehArm&&w.rehArm.id,w.rehArm&&w.rehArm.price,G.stars,document.querySelector('#rehB [data-i]').dataset.i];
          w.floorTap(B+3,2);o.after=[w.rehArm,G.stars,G.rpN,w.stoPrice('repack'),w.ncQuiet()];o.same=[snap()===t0,bay1()===b0];
          o.aisle=[0,1,2,3,4,5].every(y=>G.items[w.ix(B+1,y)]===-1||y===5);const cols=[];for(let x=0;x<7;x++)for(let y=0;y<6;y++){const v=G.items[w.ix(B+x,y)];if(v>=0)cols.push(w.colOf(v))}o.cols=cols;
          o.box=G.box.map(b=>b[0]);w.startRush(false);w.closeOv();o.rush=[w.stoState(w.stoE('repack')),w.nowWhy('repack')];w.HS.forEach(h=>{h.cust=null;h.cd=1e9});w.endRush(false);w.closeOv();w.storeSlide(0);return o})()""")
        c(r['state'] == ['ok', 30] and r['buy'] is True and r['armed'] == ['repack', 30, 1000, 'repack'], f"Repack a bay: 30★, buying arms it (its own button) {r}")
        c(r['after'] == [None, 970, 1, 45, False] and r['same'] == [True, True], f"a tap in Bay 2 lays out Bay 2 alone: nothing lost, Bay 1 as it was; 30★ spent, the next 45★; tidy still pays {r}")
        c(r['aisle'] and r['cols'] == sorted(r['cols']), f"Bay 2 in the Night Crew's way: an aisle in its second column, colors in rainbow order left to right {r['cols']}")
        c(r['rush'] == ['no', 'Between rushes'], f"in a rush it's dimmed: Between rushes {r['rush']}")
        # ---- the Robots path, on a fresh shop: one tile, 23 steps, prices by place, gates skipped ahead, bay robots at their kind's level
        b2, pg2, errs2 = await open_game(p); g = pg2.evaluate; await g("__wh.closeOv()")
        #: one tile, 23 steps, prices by place, gates skipped ahead, bay robots at their kind's level
        r = await g("""(()=>{const w=__wh,G=w.G,C=G.cards,keep=JSON.stringify(C),W0=G.W;for(const id of w.RB_STEPS.map(s=>s[0]))C[id]=0;G.pxm=1;G.stars=1e6;
          const o={n:w.RB_STEPS.length,labels:w.RB_STEPS.map(s=>s[2]),pr:[],got:[]};
          for(let i=0;i<9;i++){o.pr.push(w.stoPrice('robots'));o.got.push(w.rbNext());w.storeBuy('robots')}
          o.next=w.rbNext();o.wait=w.rbWaiting();o.price=w.stoPrice('robots');
          return o})()""")
        c(r['n'] == 24 and r['labels'][0] == 'Hire Clunk' and r['labels'][1] == 'Hire Clink' and r['labels'][15:18] == ['Clink: rainbow', 'Robots: manage beacons', 'Clink: moves racks'] and r['labels'][21] == 'Clunk: night shift',
          f"the Robots path: 24 steps, Hire Clunk first; rainbow, the robots' beacons, then racks; the night shift late {r['n']}")
        c(r['pr'] == [40, 50, 60, 70, 85, 100, 120, 250, 295] and r['got'] == [0, 1, 2, 3, 4, 5, 6, 10, 11], f"each step 20% dearer than the last by its place, from 40★; Bay 2's three steps skipped while it isn't full {r['pr'], r['got']}")
        c(r['next'] == 12 and r['price'] == 355 and r['wait'] == ['Clink 2 (Bay 2 full)', 'Clunk 2 (Bay 2 full)', 'Robot lifts (Bay 2 full)'],
          f"the tile offers Clank: faster (step 13) at its own place's price; the card lists the steps waiting {r['next'], r['price'], r['wait']}")
        r = await g("""(()=>{const w=__wh,G=w.G,a=[];for(let i=0;i<4;i++){a.push(w.rbNext());w.storeBuy('robots')}const wt=w.rbWaiting();w.toBoxNow([w.RACK_T]);const b=w.rbNext();w.storeBuy('robots');
          for(let i=0;i<7;i++)w.growFloor();const c2=w.rbNext();const L=[];for(let i=0;i<3;i++){L.push(w.RB_STEPS[w.rbNext()][0]);w.storeBuy('robots')}
          const cl2=(G.xbots||[]).find(x=>x.id==='clink2');return{a,wt,b,c2,L,lv:cl2&&w.clinkLvOf(cl2)===w.clinkLvOf(G.bot3||{clink:true}),k:G.cards.clink}})()""")
        c(r['a'] == [12, 15, 16, 18] and 'Clink: moves racks (a shelf rack)' in r['wt'] and r['b'] == 17, f"no shelf rack: past Clink: moves racks to a second Clank; a rack bought, it comes back first {r}")
        c(r['c2'] == 7 and r['L'] == ['clink2', 'clunk2', 'lifts'] and r['lv'], f"Bay 2 full: Clink 2, Clunk 2 and Robot lifts come back first, Clink 2 at Clink's own level {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;let n=0;while(w.rbNext()>=0&&n<40){w.storeBuy('robots');n++}const pre=[w.rbLeft(),w.rbNext()];while(G.W<5*w.BAY)w.growFloor();while(w.rbNext()>=0&&n<60){w.storeBuy('robots');n++}
          w.storeSlide(1);return{pre,left:w.rbLeft(),st:w.stoState(w.stoE('robots')),face:document.querySelector('#sto [data-s="robots"]').textContent,lv:[G.cards.clunk,G.cards.clink,G.cards.clank,G.cards.lifts,G.cards.bcnbot],bots:(G.xbots||[]).length}})()""")
        c(r['pre'] == [True, -1] and not r['left'] and r['st'] == 'max' and r['face'] == 'All robots' and r['lv'] == [5, 5, 4, 1, 1] and r['bots'] == 8,
          f"with every step left waiting the tile waits; all 5 bays full, all 24 bought: All robots, no price; 5 Clunks and 5 Clinks {r}")
        await g("__wh.storeSlide(0)"); errs += errs2; await b2.close()
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
