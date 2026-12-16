# The cadence: the lunch peak, the early truck, discontinued lines.
from lib import *
STOCK = """(()=>{const w=__wh,G=w.G,kp=w.knownProds();let k=0;for(const p of kp.slice(0,8)){while(w.RACKM[k])k++;G.items[k]=p;G.cnt[k]=6;k++}})()"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 360, 740); c = Checks(); g = pg.evaluate
        await g(BLANK); await g(STOCK)
        # ---- no week: every Shop day plays the same, the put-away 30 s + 2 s a thing, no Big day's bus
        r = await g("""(()=>{const w=__wh,G=w.G,o=[];for(const i of [0,2,5,6]){G.rounds=i;o.push([w.custN()-Math.min(10,3+Math.floor(i*0.6))-w.openN()+2,w.putLen(20)])}G.rounds=5;G.phase='stock';G.phaseT=60;
          return[o,'dayType' in w,icStr(w.phaseText())]})()""")
        c(all(x == [0, 70] for x in r[0]) and not r[1] and 'Delivery 1:00' in r[2] and '🚚' not in r[2], f"no named days: every day's crowd and put-away follow the rush number only; the bar shows no day {r}")
        # ---- the lunch peak
        r = await g("""(()=>{const w=__wh,G=w.G;G.phase='rush';if(!w.RS)w.newRush();w.RS.len=100;return [95,75,50,20].map(t=>{G.phaseT=t;return +w.peakRate().toFixed(2)})})()""")
        c(r[0] < 0.7 and r[2] == 1.5 and r[3] < 1 and r[1] > r[0], f"the lunch peak: slow, busy in the middle, tailing off {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;let s=0;w.RS.len=100;for(let t=100;t>0;t-=0.5){G.phaseT=t;s+=w.peakRate()*0.5}return +(s/100).toFixed(2)})()""")
        c(0.95 <= r <= 1.2, f"about as many customers in all {r}")
        # ---- the early truck
        await g(BLANK); await g(STOCK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=4;G.earlyAt=-9;w.rollSupply();for(const p of w.knownProds())G.sup[p]=9;G.stars=500;G.sold=20;const R=Math.random;
          Math.random=()=>0.01;w.startRush(false);Math.random=R;const plan=!!w.early;G.phaseT=-1;const s0=G.stars,b0=w.boxCount();w.earlyStep();
          const got=w.boxCount()-b0,paid=s0-G.stars,e=G.early,at=G.earlyAt;w.endRush(false);w.closeOv();return[plan,got,paid,e===got,at]})()""")
        c(r[0] and r[1] > 0 and r[2] == 0 and r[3] and r[4] == 4, f"an early truck: about half a delivery mid-rush, free, into the box {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,n=()=>Object.values(G.ord).reduce((a,b)=>a+b,0);G.stars=9999;for(const p of w.knownProds())G.sup[p]=99;G.rounds=6;
          G.sold=30;G.early=12;w.autoOrder();const a=n();G.sold=30;w.autoOrder();return[a,n(),G.early]})()""")
        c(r[0] < r[1] and r[2] == 0, f"the next delivery brings that much less {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,R=Math.random,o=[];Math.random=()=>0.01;for(const [i,at] of [[6,-9],[5,4],[2,-9]]){G.rounds=i;G.earlyAt=at;w.RS.early=null;w.earlyPlan();o.push(!!w.early)}Math.random=R;return o})()""")
        c(r == [True, False, False], f"from rush 4, never two running {r}")
        # ---- discontinued lines
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.batch=6;G.gone=[];const kn=w.knownProds(),old=kn.slice(0,Math.ceil(kn.length/2));const p=w.discontinue();
          const least=old.reduce((a,q)=>w.weightOf(q)<w.weightOf(a)?q:a);return[p===least,w.isGone(p),G.gone.length,kn.length]})()""")
        c(r[0] and r[1] and r[2] == 1, f"the least popular of the older lines goes {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=G.gone[0];G.stars=9999;G.rounds=6;for(const q of w.knownProds())G.sup[q]=99;G.sold=200;w.autoOrder();const ord=G.ord[p]||0;
          let asked=0;for(let t=0;t<200;t++){const cu=w.newCust(w.HS[0]);if(cu)for(const o of cu.order)if(o.p===p)asked++}
          return[ord,asked,w.forecast()[p]||0]})()""")
        c(r == [0, 0, 0], f"gone: never sent, never asked for {r}")
        # last ones on the floor are asked for; a pile marked ✕ isn't, last ones or not, while its twin unmarked is; the clearance rack still sells
        r = await g("""(()=>{const w=__wh,G=w.G,p=G.gone[0],kn=w.knownProds().filter(x=>!w.isGone(x)),q=kn[0];G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);kn.slice(1,4).forEach((x,i)=>{G.items[i]=x;G.cnt[i]=4});
          G.items[8]=p;G.cnt[8]=4;G.items[12]=q;G.cnt[12]=4;G.hold[12]=1;const k=w.RACKK[0];G.items[k]=p;G.cnt[k]=3;
          const count=()=>{let a=0,b=0,r=0;for(let t=0;t<400;t++){const cu=w.newCust(w.HS[0]);if(cu)for(const o of cu.order){if(o.p===p){if(o.clr)r++;else a++}if(o.p===q&&!o.clr)b++}}return[a,b,r]};
          const one=count();G.items[k]=-1;G.cnt[k]=0;G.hold[8]=1;const two=count();G.hold[12]=0;const three=count();
          G.hold.fill(0);G.items[k]=-1;G.cnt[k]=0;return[one,two,three,w.forSale()[q]]})()""")
        c(r[0][0] > 0 and r[0][1] == 0 and r[0][2] > 0 and r[1][0] == 0 and r[2][1] > 0 and r[3] == 4,
          f"customers ask for last ones; never for what's in a ✕ pile (last ones or not; what's on the clearance rack is for sale); the rack still sells {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=6;G.phase='sum';G.lastRS=w.RS;w.afterSummary();const ph=G.phase;w.closeOv();return[ph,G.gone.length,'goneNew' in G]})()""")
        c(r == ['down', 2, False], f"the Shop drops one on a day off from the second; only its red ticket says so {r}")
        await g("__wh.G.phase='stock';__wh.G.phaseT=Infinity"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f'{SHOTS}/cadence-shop.png')
        # ---- the blind playtests: which rush of the day, the prep day named, a new purple ticket noticed
        r = await g("""(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;const out=[];
          const pips=()=>[...new DOMParser().parseFromString(w.rushPips(),'text/html').querySelectorAll('i')].map(i=>i.className||'-').join('');
          for(const [r,ph] of [[0,'stock'],[1,'rush'],[2,'stock'],[3,'sum']]){G.rounds=r;G.phase=ph;out.push(pips())}
          return out})()""")
        c(r == ['n--', 'dn-', 'ddn', 'ddd'], f"three pips under the phase say which rush of the day it is (this one yellow, those done filled; Closed shows the day's last done) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=9;w.seaTurn();G.rounds=12;w.seaTurn();G.rounds=15;w.seaTurn();G.rounds=17;G.phase='stock';G.phaseT=60;w.seaTurn();w.wake();return 0})()""")
        await pg.wait_for_timeout(250)
        r = await g("[document.querySelector('#sea').textContent,__wh.seaAt().prep]")
        c(r == ['Prep day', True], f"the season mark says Prep day on a prep day {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.batch=12;w.syncBord();G.items.fill(-1,0,w.FN);G.cnt.fill(0,0,w.FN);const kn=w.knownProds();
          for(let i=0;i<w.FN&&i<kn.length;i++){G.items[i]=kn[i];G.cnt[i]=2}const fl=w.FL.length;const p=w.discontinue();
          const before=w.FL.length;w.tick(1);const k=G.items.indexOf(p);
          return [p!=null,before===fl,w.FL.slice(fl).filter(f=>f.ticket).length,k>=0&&w.POP.has(k),w.GONE_NEW.length]})()""")
        c(r[0] and r[1] and r[2] == 1 and r[3] and r[4] == 0, f"a line just discontinued: once the floor is in sight its pile pops and a purple ticket rises from it, once {r}")
        # ---- the line cap: a live line for every 3 storage spots, never fewer than 20
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.gone=[];G.batch=40;w.syncBord();G.newLines=[];G.tblL.fill(-1);G.grape=null;G.rounds=4;
          const cap=w.lineCap(),kn=w.liveLines(),n0=kn.length,fresh=kn.slice(-3);G.newLines=fresh.slice();
          const out=w.capLines(),live=w.liveLines();let n=1;while(w.liveLines().length>cap&&n<40){G.newLines=[];w.capLines();n++}
          return[cap,w.FN,n0-cap,live.length,out.length,out.every(p=>w.isGone(p)),fresh.every(p=>live.includes(p)),w.GONE_NEW.length>=out.length,w.liveLines().length,n]})()""")
        c(r[0] == 20 and r[1] == 42 and r[2] > 10 and r[4] == 6 and r[3] == r[2] + 20 - 6 and r[5] and r[6] and r[7], f"past the cap (one bay: 20), old lines make way with purple tickets, one for each new line and 3 more a delivery; the new ones stay {r}")
        c(r[8] == 20 and r[9] == 1 + -(-(r[2] - 6) // 3), f"a shop far over the cap comes down 3 lines a delivery, to the cap {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.gone=[];G.batch=40;w.syncBord();G.newLines=[];const kn=w.liveLines(),wt=p=>w.weightOf(p);
          const least=kn.slice(0,Math.ceil(kn.length/2)).reduce((a,q)=>wt(q)<wt(a)?q:a);
          G.tblL=new Array(w.N).fill(-1);G.tblL[3]=least;G.grape={s:0,l:[kn[1]],w:[]};
          let out=[];for(let i=0;i<40;i++)out=out.concat(w.capLines());const keep=[least,kn[1]].every(p=>!w.isGone(p));
          G.gone=[];G.tblL.fill(-1);G.grape=null;G.newLines=[];const first=w.capLines()[0];
          G.gone=[];
          return[keep,out.length,first===least]})()""")
        c(r[0] and r[1] > 0 and r[2], f"a table's line and a Grapevine pick are kept; otherwise the least popular of the older half goes first {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,o=[];G.stars=9999;G.need=1e9;const R=Math.random;
          G.level=0;for(const [nb,rd,dn] of [[6,4,8],[6,6,8],[2,4,8]]){G.gone=[];G.xl=[];G.bord=[];G.batch=nb;w.syncBord();G.rounds=rd;G.dn=dn;G.box=[];G.hot=null;G.hotD=null;Math.random=()=>0.99;
            const fp=(w.picsWaiting().length>0);w.openOrder();Math.random=R;w.closeOv();o.push([fp,G.newLines.length,w.liveLines().length<=w.lineCap()])}
          G.level=99;G.gone=[];G.xl=[];G.bord=[];G.batch=6;w.syncBord();G.rounds=4;G.dn=8;G.box=[];Math.random=()=>0.99;const fp=(w.picsWaiting().length>0);w.openOrder();Math.random=R;w.closeOv();o.push([fp,G.newLines.length]);
          G.level=0;G.xl=[];G.bord=[];G.batch=4;w.syncBord();G.gone=[];return o})()""")
        c(r[0] == [False, 0, True] and r[1] == [False, 2, True] and r[2] == [False, 2, True] and r[3] == [True, 0], f"near the cap, new lines only with the first delivery after a day off (and the floor stays at the cap); below it, every other delivery as before; near it, a picture just unlocked waits for the day's draft; a draft brings 2 {r}")
        # ---- the truck's par: the margin only tops the box up to 20; past that, less than you sold
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=6;G.sold=60;G.early=0;const p=w.knownProds()[0],m=w.MARGIN0+w.MARGIN1*6/7,t=n=>{G.box=n?[[p,n]]:[];return w.truckSize()};
          const o=[t(0),t(10),t(20),t(50),t(400)];G.box=[];return[o,Math.round(60+m),w.BOX_PAR]})()""")
        c(r[2] == 20 and r[0] == [r[1], 70, 60, 30, 12], f"the truck: what you sold and its margin up to 20 in the box; past 20 that much less; never under 12 {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,n=()=>Object.values(G.ord).reduce((a,b)=>a+b,0);G.gone=[];G.rounds=9;G.box=[];for(const p of w.knownProds())G.sup[p]=99;
          G.sold=60;G.early=0;G.tbl.fill(-1);G.tblL.fill(-1);w.autoOrder();const a=n();
          const q=w.knownProds()[2];G.tbl=new Array(w.N).fill(-1);G.tbl[3]=w.TBL_FIT;G.tblL=new Array(w.N).fill(-1);G.tblL[3]=q;
          G.sold=60;w.autoOrder();const b=n(),st=w.seaStand();w.seaExtra([]);const c2=n();G.tbl.fill(-1);G.tblL.fill(-1);G.rounds=4;return[a,b,st[q],c2]})()""")
        c(r[2] == 3 and r[1] == r[0] - 3 and r[3] == r[0], f"a set table's standing order (3 crates, every table set) rides inside the truck: the same size in all {r}")
        # ---- the cap grows with the floor: 28 at two bays
        r = await g("""(()=>{const w=__wh,G=w.G;w.G.pxm=1;G.stars=99999;for(let i=0;i<7;i++)w.storeBuy('floor');return[w.W,w.lineCap()]})()""")
        c(r == [14, 28], f"two bays: the cap is 28 {r}")
        c(not errs, f"no page errors {errs[:3]}")
        await b.close(); c.done()
run(main)
