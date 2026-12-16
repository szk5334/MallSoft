# A long scripted Shop: three bays, Clunk + Clink in every bay, a player who serves every order from stock (floor first,
# then the box) and leaves the putting away to the robots. Prints, per rush: live lines, lines on the floor, floor
# piles and their mean size, things in the box at delivery, stock.
#   python3 tools/longshop.py URL RUSHES   (as the tests: SR_ROOT, or a server on 8765)
import sys, os, asyncio, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, open_game, BLANK
URL, RUSHES = sys.argv[1], int(sys.argv[2])
SETUP = """(()=>{const w=__wh,G=w.G;w.closeOv();w.G.pxm=1;G.stars=999999;for(let i=0;i<14;i++)w.storeBuy('floor');
 G.cards.clunk=4;G.cards.clink=2;G.cards.stacks=3;w.hireBot();w.hireClink();for(const id of ['clunk2','clink2','clunk3','clink3']){G.cards[id]=G.cards[id.slice(0,5)];w.hireBayBot(id)}
 w.storeSlide&&w.storeSlide(0);w.closeOv();return [w.W,(G.xbots||[]).length,!!G.bot,!!G.bot3]})()"""
STEP = r"""((rushes)=>{const w=__wh;const G=w.G,dt=1/20;
 const serve=()=>{for(let h=0;h<w.HS.length;h++){const cu=w.HS[h].cust;if(!cu||!cu.order)continue;G.hand=[];
   for(const o of cu.order){let need=o.n-o.got;while(need>0){let k=-1;for(let j=0;j<w.N;j++)if(G.items[j]===o.p&&G.cnt[j]>0){k=j;break}
     if(k>=0){G.cnt[k]--;if(G.cnt[k]<=0){G.items[k]=-1;G.cnt[k]=0;if(G.hold)G.hold[k]=0;if(G.yt)G.yt[k]=0}G.hand.push(o.p);need--;continue}
     const bi=G.box.findIndex(b=>b[0]===o.p&&b[1]>0);if(bi>=0){G.box[bi][1]--;if(G.box[bi][1]<=0)G.box.splice(bi,1);G.hand.push(o.p);need--;continue}break}}
   if(G.hand.length)w.serveAt(h);G.hand=[]}w.floorDirty&&w.floorDirty()};
 const snap=()=>{const fl=new Set();let piles=0,sum=0;for(let k=0;k<w.FN;k++){const v=G.items[k];if(v>=0&&v<10000){fl.add(v);piles++;sum+=G.cnt[k]}}
   const kn=w.knownProds(),gone=(G.gone||[]).length;return{live:kn.filter(p=>!w.isGone(p)).length,gone,flLines:fl.size,piles,mean:piles?+(sum/piles).toFixed(1):0,box:w.boxThings(),stock:w.totalStock()}};
 let guard=0,out=null,del=null;const fl={};
 while(guard++<200000){
   if(w.ovOpen()){w.closeOv();continue}
   if(G.phase==='sum'){const R=w.RS||{};fl.want=R.want;fl.asked=R.asked;fl.served=R.served;fl.sold=G.sold;fl.truck=w.truckSize();fl.b0=w.boxThings();fl.s0=w.totalStock();w.afterSummary();if(G.phase==='stock'){fl.in=w.totalStock()-fl.s0}continue}
   if(G.phase==='down'||G.phase==='sum'){}
   if(G.phase==='down'){w.storeSlide&&w.storeSlide(0);w.closeOv();fl.sold=G.sold;fl.truck=w.truckSize();fl.b0=w.boxThings();fl.s0=w.totalStock();w.openOrder();fl.in=w.totalStock()-fl.s0;continue}
   if(G.phase==='stock'){if(!del)del=snap();if(!isFinite(G.phaseT)||G.phaseT<=1.5){out=snap();w.startRush(false);break}w.tick(20,dt);continue}
   if(G.phase==='rush'){out=snap();break}
   w.tick(1,dt)}
 while(G.phase==='rush'&&guard++<400000){w.tick(10,dt);serve();if(w.ovOpen())w.closeOv()}
 return{r:G.rounds,lvl:G.level,del,open:out,fl}})"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, url=URL); g = pg.evaluate
        print(await g(SETUP), flush=True)
        t0 = time.time()
        for i in range(RUSHES):
            r = await g(STEP + "(1)")
            d, o = r['del'], r['open']
            print(f"rush {r['r']:3d} L{r['lvl']:3d}  live {d['live']:3d} gone {d['gone']:3d} | delivery: box {d['box']:4d} | open: box {o['box']:4d} floorLines {o['flLines']:3d} piles {o['piles']:3d} mean {o['mean']:4.1f} stock {o['stock']:4d}  ({time.time()-t0:.0f}s) {r['fl']}", flush=True)
        print('errors', errs[:3])
        await b.close()
asyncio.run(main())
