# A long Shop played from a fresh start by a scripted player, to see how the game holds up over hours.
# The player buys upgrades in a sensible order as stars allow (the Robots path's steps, stacks, floor columns), leaves the
# putting away to the robots, and serves every order from stock. Each order is scored, as it arrives, for how hard its
# things would be to find by eye: how many piles and bays hold them, whether they're only in the box or walled in, and
# how many lookalike piles (same color or same picture) are on the floor to sort through.
# Prints a line a rush and a summary by hour of play; saves screenshots near 1, 2 and 3 hours.
#   python3 tools/playtest.py URL RUSHES [OUTDIR]
import sys, os, asyncio, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, open_game
URL, RUSHES = sys.argv[1], int(sys.argv[2]); OUT = sys.argv[3] if len(sys.argv) > 3 else '/tmp/playtest'
os.makedirs(OUT, exist_ok=True)

INIT = r"""(()=>{const w=__wh,G=w.G;w.closeOv();window.__seen=new WeakSet();window.__ord=[];window.__ev={full:0};
 window.__buy=['robots','stacks','robots','floor','robots','stacks','floor','floor','floor','floor','floor','floor','robots','robots','robots',
  'floor','floor','floor','floor','floor','floor','floor','robots','stacks','robots','robots','robots','robots','stacks','arms','robots','robots','robots','arms','lights','stacks',
  ...Array(12).fill('robots')];
 return [w.W,G.rounds]})()"""
STEP = r"""(()=>{const w=__wh,G=w.G,dt=1/20;
 const bayOf=k=>Math.floor((k%w.W)/7);
 const look=(cu)=>{const lines=cu.order.map(o=>o.p),o2=[];for(const o of cu.order){const p=o.p,ks=[];for(let k=0;k<w.FN;k++)if(G.items[k]===p)ks.push(k);
   const rk=w.RACKK.filter(k=>G.items[k]===p).length,inBox=G.box.some(b=>b[0]===p&&b[1]>0),bays=new Set(ks.map(bayOf)).size,reach=ks.some(k=>w.reach(k));
   let alike=0;const c=w.colOf(p),pc=w.picOf(p);for(let k=0;k<w.FN;k++){const v=G.items[k];if(v>=0&&v!==p&&!w.isFix(v)&&(w.colOf(v)===c||w.picOf(v)===pc))alike++}
   o2.push({n:o.n,piles:ks.length,rack:rk,bays,boxOnly:!ks.length&&!rk&&inBox,walled:ks.length>0&&!reach,alike})}
   window.__ord.push({ct:G.ct,lines:o2})};
 const serve=()=>{for(let h=0;h<w.HS.length;h++){const cu=w.HS[h].cust;if(!cu||!cu.order)continue;if(!__seen.has(cu)){__seen.add(cu);look(cu)}G.hand=[];
   for(const o of cu.order){let need=o.n-o.got;while(need>0){let k=-1;for(let j=0;j<w.N;j++)if(G.items[j]===o.p&&G.cnt[j]>0){k=j;break}
     if(k>=0){G.cnt[k]--;if(G.cnt[k]<=0){G.items[k]=-1;G.cnt[k]=0;if(G.hold)G.hold[k]=0;if(G.yt)G.yt[k]=0;if(G.bcn)G.bcn[k]=0}G.hand.push(o.p);need--;continue}
     const bi=G.box.findIndex(b=>b[0]===o.p&&b[1]>0);if(bi>=0){G.box[bi][1]--;if(G.box[bi][1]<=0)G.box.splice(bi,1);G.hand.push(o.p);need--;continue}break}}
   if(G.hand.length)w.serveAt(h);G.hand=[]}w.floorDirty&&w.floorDirty()};
 const shop=()=>{let n=0;while(__buy.length&&n<6){const id=__buy[0];const e=w.STORE.find(x=>x.id===id);if(!e){__buy.shift();continue}if(id==='robots'&&w.rbNext()<0){if(w.rbLeft())break;__buy.shift();continue}
   const pr=w.stoPrice(id);if(!(pr>0)||G.stars<pr){break}if(w.storeBuy(id))n++;__buy.shift()}w.storeSlide&&w.storeSlide(0);w.closeOv()};
 const snap=()=>{const fl=new Set();let piles=0,sum=0,full=0;for(let k=0;k<w.FN;k++){const v=G.items[k];if(v>=0&&!w.isFix(v)){fl.add(v);piles++;sum+=G.cnt[k];if(G.cnt[k]>=w.capAt(k))full++}}
   const kn=w.knownProds();return{ct:G.ct,r:G.rounds,lvl:G.level,stars:G.stars,W:w.W,live:kn.filter(p=>!w.isGone(p)).length,gone:(G.gone||[]).length,flLines:fl.size,piles,full,spots:w.FN,
     mean:piles?+(sum/piles).toFixed(1):0,box:w.boxThings(),stock:w.totalStock(),walled:w.walledN(),sorted:w.TD.n,of:w.TD.of,rows:w.TD.rows.size,spot:!!w.TD.spot,stack:w.capAt(0),cust:0}};
 let guard=0,out=null,pre=null;
 while(guard++<200000){
   if(w.ovOpen()){w.closeOv();continue}
   if(G.phase==='sum'){w.afterSummary();continue}
   if(G.phase==='down'){shop();w.openOrder();continue}
   if(G.phase==='stock'){if(!pre){shop();pre=snap()}if(!isFinite(G.phaseT)||G.phaseT<=1.5){out=snap();w.startRush(false);break}w.tick(20,dt);continue}
   if(G.phase==='rush'){out=snap();break}
   w.tick(1,dt)}
 let cust=0;while(G.phase==='rush'&&guard++<400000){w.tick(10,dt);serve();if(w.ovOpen())w.closeOv()}
 out.cust=__ord.length;return{pre,open:out}})()"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 411, 829, url=URL); g = pg.evaluate
        print(await g(INIT), flush=True)
        shots = {1: False, 2: False, 3: False}; rows = []
        for i in range(RUSHES):
            r = await g(STEP); o = r['open']; rows.append(o)
            print(f"r{o['r']:3d} {o['ct']/3600:4.2f}h L{o['lvl']:3d} ★{o['stars']:5d} W{o['W']:2d} live {o['live']:3d} gone {o['gone']:3d} | floor lines {o['flLines']:3d} piles {o['piles']:3d}/{o['spots']} full {o['full']:3d} mean {o['mean']:4.1f}/{o['stack']} walled {o['walled']:2d} | box {r['pre']['box']:4d}->{o['box']:4d} stock {o['stock']:4d} | sorted {o['sorted']}/{o['of']} rows {o['rows']}", flush=True)
            hr = o['ct'] / 3600
            for h in (1, 2, 3):
                if not shots[h] and hr >= h:
                    shots[h] = True
                    # the put-away just ended and the rush is open: show the floor and the orders
                    await g("__wh.tick(600,1/20)"); await pg.screenshot(path=f'{OUT}/hour{h}.png')
        ords = await g("__ord")
        json.dump({'rows': rows, 'orders': ords}, open(f'{OUT}/playtest.json', 'w'))
        print('errors', errs[:3]); await b.close()
asyncio.run(main())
