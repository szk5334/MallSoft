# Unlocks in the Shop: the pictures are drawn as a 4 × 4 grid, 6 to a cell
# (GLC), and a shop starts with 16 (one from every cell) and gets 8 more every 4th level, at levels 3, 7, 11… (each
# with a power-up; two in each row and column), all 96 by level 39.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # ---- unlocks: tiers seeded per shop; 16 to start, one in every cell; 8 a tier, two in each row and column
        r = await g("""(()=>{const w=__wh,n=w.NPIC,T=[...w.PTIER.slice(0,n)],cells=t=>T.map((x,g)=>x===t?w.GLC[g]:-1).filter(c=>c>=0);
          const rc=cs=>[0,1,2,3].map(i=>[cs.filter(c=>(c>>2)===i).length,cs.filter(c=>(c&3)===i).length]);
          const size=[...Array(16).keys()].map(c=>w.GLC.filter(x=>x===c).length),tiers=[...Array(w.TIERS+1).keys()];
          return{n,size,tiers:w.TIERS,count:tiers.map(t=>cells(t).length),start:new Set(cells(0)).size,even:tiers.slice(1).every(t=>new Set(cells(t)).size===cells(t).length&&rc(cells(t)).every(([a,b])=>a<=2&&b<=2)),
            full:tiers.slice(1).filter(t=>cells(t).length===8).every(t=>rc(cells(t)).every(([a,b])=>a===2&&b===2)),all:T.every(x=>x>=0&&x<=w.TIERS)}})()""")
        c(r['n'] in (95, 96) and r['size'].count(6) >= 15 and r['tiers'] == 10, f"{r['n']} pictures on a 4 × 4 grid, 6 to a cell; 10 tiers after the first {r}")
        c(r['count'][0] == 16 and r['start'] == 16 and all(x == 8 for x in r['count'][1:10]) and r['count'][10] == r['n'] - 88 and r['even'] and r['full'] and r['all'],
          f"16 pictures to start, one in every cell; then 8 a tier, two in each row and column; all of them by level 39 {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.level=39;const a=[w.tierOpen(),[...Array(w.NPIC).keys()].every(w.picOpen)];G.level=38;const b=[...Array(w.NPIC).keys()].filter(g=>!w.picOpen(g)).length;G.level=0;
          const n=w.cat().length;return[a,b,n>=4*w.NPIC]})()""")
        c(r[0] == [10, True] and 7 <= r[1] <= 8 and r[2], f"level 39 opens every picture, level 38 all but the last tier; the catalogue has about 5 lines a picture {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.level=0;const a=[w.tierOpen(),w.knownProds().every(p=>w.picOpen(w.dec(p).g))];
          for(let i=0;i<20;i++){G.dn=2;w.revealBatch()}const b=w.knownProds().every(p=>w.PTIER[w.dec(p).g]===0);
          G.level=3;const fr=(w.picsWaiting().length>0),near=w.nearCap();G.dn=7;G.rounds=4;w.openOrder();w.closeOv();const wait=G.newLines.length===0;
          G.rounds=3;w.openOrder();w.closeOv();const nl=G.newLines.some(p=>w.PTIER[w.dec(p).g]===1);G.level=0;return[a,b,fr,G.newLines.length>0,nl,near,wait]})()""")
        c(r[0] == [0, True] and r[1], f"level 0: only the starting pictures come out, however many batches {r}")
        c(r[2] and r[3] and r[4] and r[5] and r[6], f"level 3, near the line cap: the day's first delivery drafts a line with one of the 8 new pictures (not one before it) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.need=30;G.xp=0;G.level=2;G.pending=0;G.phase='stock';G.phaseT=Infinity;w.closeOv();document.querySelector('#ov').classList.add('hidden');w.earn('sales',30);w.tick(2);
          const t=document.querySelector('#ovc').innerText,n=document.querySelectorAll('#ovc .newp img').length;while(w.ovOpen()){const l=document.querySelector('#luS');if(!l)break;l.click()}G.need=1e9;return[G.level,n,t.includes('New pictures')]})()""")
        c(r == [3, 8, True], f"level 3's power-up shows the 8 new pictures {r}")
        r = await g("[[1,2,3,4,5,6,7,8,9,10,11].map(l=>__wh.picsLv(l)),__wh.picsLv(39),__wh.picsLv(43)]")
        c(r == [[0, 0, 1, 0, 0, 0, 2, 0, 0, 0, 3], 10, 0], f"new pictures at levels 3, 7, 11… (power-up levels), the last tier at 39 {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
