# A sloppy start: a new shop opens on a floor already holding about 24 things of the first lines (a different number of
# each), in piles of 1–2 with a few fuller ones; about a third of the piles packed into a clump in a corner, its inner
# ones walled in; the rest scattered with gaps. The box starts empty. The first rush asks for what's on the floor.
from lib import *

LOOK = """(()=>{const w=__wh,G=w.G,kn=w.knownProds(),n={},piles=[];for(let k=0;k<w.N;k++)if(G.items[k]>=0){piles.push([k,G.cnt[k]]);n[G.items[k]]=(n[G.items[k]]||0)+G.cnt[k]}
  return {things:piles.reduce((a,p)=>a+p[1],0),piles:piles.length,storage:piles.every(p=>p[0]<w.FN),sizes:piles.every(p=>p[1]>=1&&p[1]<=4),big:piles.filter(p=>p[1]>=3).length,walled:piles.filter(p=>!w.reach(p[0])).length,floorPiles:piles.filter(p=>p[0]<w.FN).length,freshOut:0,inStore:piles.every(p=>p[0]<w.FN),
    lines:Object.keys(n).length,kn:kn.length,each:Math.min(...Object.values(n)),all:Object.keys(n).every(p=>kn.includes(+p)),fresh:0,
    lay:JSON.stringify(G.items.slice(0,w.FN)),box:G.box.reduce((a,b)=>a+(b[1]>0?b[1]:0),0),boxLines:G.box.filter(b=>b[1]>0&&kn.includes(b[0])).length,phaseT:G.phaseT}})()"""

async def main():
    async with async_playwright() as p:
        c = Checks()
        b, pg, errs = await open_game(p); g = pg.evaluate
        r = await g(LOOK)
        c(r['things'] == 24 and r['lines'] == r['kn'] == 4 and r['each'] >= 3 and r['all'], f"a new Shop: 24 things of its 4 first lines on the floor, at least 3 of each {r}")
        c(r['inStore'] and r['sizes'] and r['freshOut'] == 0, f"in piles of 1–4 on the storage floor {r}")
        c(r['box'] == 0, f"the box starts empty {r}")
        st = []
        for i in range(8):
            await g("__wh.newGame();__wh.closeOv()"); st.append(await g(LOOK))
        walled = [x['walled'] / max(1, x['floorPiles']) for x in st]
        c(all(x['things'] == 24 and x['freshOut'] == 0 for x in st) and all(0.15 <= f <= 0.5 for f in walled), f"over 8 new shops: about a third of the floor's piles walled in {[(x['walled'], x['floorPiles']) for x in st]}")
        c(sum(x['big'] for x in st) >= 4 , f"some fuller piles of 3–4 among them {[x['big'] for x in st]}")
        r = await g("""(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.need=1e9;w.startRush(false);const fl=new Set(G.items.filter(v=>v>=0));let ok=0,n=0;
          for(let i=0;i<60;i++){const c=w.newCust(0);if(!c)continue;n++;if(c.order.every(o=>o.w?[...fl].some(p=>w.fits(o,p)):fl.has(o.p)))ok++}return [ok,n]})()""")
        c(r[1] > 0 and r[0] == r[1], f"the first rush asks for what's on the floor {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
