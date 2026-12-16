# The power-up deck: what each card does in the shop.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # an empty floor ends a rush at once, so RESET leaves one cheese on the floor's last spot to keep it open
        RESET = "(()=>{const w=__wh,G=w.G;G.tidy.live=0;w.closeOv();G.need=1e9;G.xp=0;G.pending=0;G.cards={};G.timed={};G.freezeT=0;G.extra=0;w.HS.forEach(h=>{h.cust=null;h.cd=999});for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.box=[];G.hand=[];G.call=null;const f=w.wholeId(2,w.GLN.indexOf('cheese'),0);G.items[w.FN-1]=f;G.cnt[w.FN-1]=1;if(G.phase!=='rush')w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999})})()"
        await g(RESET)
        c(await g("__wh.CARDS.length") == 41, "41 cards")
        # ---- boosts
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0];G.shelf[20]=1;const a=w.capAt(20,p);w.takeCard('shelves');w.takeCard('shelves');const b=w.capAt(20,p);G.shelf[20]=0;return[a,b,!w.CARDS.some(c=>c.id==='cool')]})()""")
        c(r == [10, 14, True], f"Strong shelves: racks hold 14 at level 2; there is no Cool hands {r}")
        c(await g("!__wh.CARDS.some(c=>c.id==='eyes')&&!('eyesWant' in __wh)"), "there is no Sharp eyes")
        r = await g("""(()=>{const w=__wh,G=w.G;const a=w.rushLen();w.takeCard('shifts');w.takeCard('shifts');return [w.rushLen()-a,!w.CARDS.some(c=>c.id==='deal')]})()""")
        c(r == [24, True], f"Longer shifts: +12 s a level; no Haggling card {r}")
        # ---- score
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];w.takeCard('combo');const out=[];
          for(const slow of [0,0,1,0]){w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:slow?500:0,t3:60};G.hand=[p];w.serveAt(0);out.push(w.RS.combo)}return out})()""")
        c(r == [1, 2, 0, 1], f"Combo: perfect services in a row count up; a slow one breaks it {r}")
        # ---- tools
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.takeCard('sorter');G.box=[[kp[0],2],[kp[1],1],[kp[0],3]];w.sortDock();const a=G.box.filter(b=>b[1]>0).map(b=>b[1]);
          return[a,w.cardPool().some(x=>x.c.id==='sorter'),w.CARD.sorter.max,w.CARD.sorter.name]})()""")
        c(r == [[5, 1], False, 1, 'Box condenser'], f"Box condenser: matching piles in the box merge; one level, then it isn't dealt {r}")
        r = await g("(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.box=[[p,6],[p,7],[p,4]];w.sortDock();const a=G.box.map(b=>b[1]);G.box=[];return a})()")
        c(r == [10, 7, 0], f"piles in the box merge up to 10 each {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),f=w.wholeId(2,w.GLN.indexOf('cheese'),0);
          G.box=[[f,1],[kp[0],1],[kp[1],2],[kp[2],1]];w.sortDock();const before=G.box.map(b=>b[0]);G.hand=[];w.takeBox(1);w.sortDock();
          return [G.box.length,G.box[1][1],G.box.map(b=>b[0]).join()===before.join()]})()""")
        c(r == [4, 0, True], f"taking the last of a pile leaves a hole in its place; nothing else moves {r}")
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.takeCard('clunk');const a=[!!G.bot,w.botSq(0),w.botSq(w.W-1),'bot2' in G];
          G.phase='stock';G.phaseT=999;G.box=[[kp[0],3],[kp[1],3],[kp[2],3],[kp[3],3]];G.bot.on=true;for(let i=0;i<120;i++)w.tick(10);
          return a.concat([G.box.reduce((x,b)=>x+b[1],0)])})()""")
        c(r[:4] == [True, False, True, False] and r[4] < 12, f"Clunk alone on the top-right square unpacks the box; the top-left is floor (no Clank) {r}")
        # ---- charges
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[30]=p;G.cnt[30]=4;G.phaseT=99;w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:0,t3:600};w.chargeDo('freeze');w.tick(60*5);const a=w.HS[0].cust.t;w.tick(60*12);return[a,w.HS[0].cust.t>0,G.phase]})()""")
        c(r == [0, True, 'rush'], f"Freeze: patience stops for 15 s, then runs again {r}")
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[10]=p;G.cnt[10]=4;G.items[11]=p;G.cnt[11]=2;G.items[33]=p;G.cnt[33]=2;w.chargeDo('sweep');
          return[G.items[33],[10,11,9,12,3,4,17,18,16,2].reduce((a,k)=>a+(G.items[k]===p?G.cnt[k]:0),0)]})()""")
        c(r[0] == -1 and r[1] == 8, f"Sweep: the stray pile joins the rest of its kind {r}")
        # Sweep gathers the way the tidy score counts: piles touching corner to corner, or two part-full piles side by
        # side, are gathered too; with nothing to gather it refuses (the store keeps your stars)
        SW = """(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.box=[];G.hand=[];const a=w.knownProds()[0];SETUP;const ok=w.chargeDo('sweep');
          const ks=[];G.items.forEach((v,k)=>{if(v===a)ks.push([k,G.cnt[k]])});return[ok!==false,ks,w.tidyScan().sorted.has(a)]})()"""
        for setup, want, what in [("G.items[8]=a;G.cnt[8]=2;G.items[16]=a;G.cnt[16]=2", True, "two piles touching only at a corner become one"),
                                  ("G.items[8]=a;G.cnt[8]=2;G.items[9]=a;G.cnt[9]=1", True, "two part-full piles side by side merge"),
                                  ("G.items[8]=a;G.cnt[8]=4;G.items[9]=a;G.cnt[9]=1", False, "a thing already gathered: nothing to do, it refuses")]:
            r = await g(SW.replace('SETUP', setup))
            c((r[0] and len(r[1]) == 1 and r[2]) if want else (not r[0] and len(r[1]) == 2), f"Sweep: {what} {r}")
        r = await g("(()=>{const w=__wh,G=w.G;G.stars=999;const d=w.rackCount();w.storeBuy('rack');const a=[w.rackCount()-d,G.box.some(b=>b[0]===w.RACK_T),w.CARD.rack.kind];w.closeOv();return a})()")
        c(r == [1, True, 'tool'], f"Shelf rack: bought, it lands in the box as a tile {r}")
        await g("__wh.closeOv()"); await pg.mouse.click(5, 5)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.box=[];w.HS[0].open=true;w.HS[0].cust={order:[{p,n:3,got:1}],t:0,t3:600};w.chargeDo('rushdel');w.HS[0].cust=null;
          return G.box.filter(b=>b[0]===p).reduce((a,b)=>a+b[1],0)})()""")
        c(r == 2, f"Rush delivery: the 2 your waiting customer still wants arrive {r}")
        # ---- instants
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds().concat([1,2,3,4].map(i=>w.wholeId(i,i+1,0)));/* a catalogue can have fewer than four plain lines */[6,5,4,1].forEach((n,i)=>{G.items[i]=kp[i];G.cnt[i]=n});const s=G.stars;w.chargeDo('clearout');return[G.items.slice(0,4).join(),G.stars>s]})()""")
        c(r[0].split(',')[:3] == ['-1', '-1', '-1'] and r[1], f"Clearout: the three biggest lines sell at once {r}")
        # ---- timed
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.hotD=null;G.hot=null;const pay=()=>{w.HS[0].open=true;w.HS[0].cust={order:[{p,n:2,got:0}],t:999,t3:60};G.hand=[p,p];const s=G.stars;w.serveAt(0);return G.stars-s};
          const a=pay();w.chargeDo('happy');const b=pay();w.cardStep(61);const c=pay();return[a,b,c,G.timed.happy===0]})()""")
        c(r[1] - r[0] == 4 and r[2] == r[0] and r[3], f"Happy hour: the sale pays double, then it wears off {r}")
        # ---- deals
        await g(RESET)
        r = await g("""(()=>{const w=__wh,G=w.G;const s=G.stars;w.earn('sales',10);const a=G.stars-s;w.takeCard('overtime');const s2=G.stars;w.earn('sales',10);return[a,G.stars-s2]})()""")
        c(r == [10, 15], f"Overtime pay: +50% stars {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[5]=p;G.cnt[5]=7;const s=G.stars;w.takeCard('fire');return[G.cnt[5],G.stars>s,G.extra]})()""")
        c(r == [4, True, 2], f"Fire sale: piles over 4 sell their extra; the next delivery is doubled {r}")
        c(await g("__wh.CARDS.filter(c=>c.kind==='deal').every(c=>c.max===1)"), "each deal comes once a game")
        r = await g("__wh.CARDS.filter(c=>!__wh.cardFace(c.id).includes('<svg')).map(c=>c.id)")
        c(r == [], f"every card's face shows its icon {r}")
        c(await g("__wh.CARD.head.icon") == 'head', "the Head start's icon: the truck with a sprout")
        r = await g("[__wh.CARD.clunk.icon,__wh.CARD.clink.icon,__wh.CARD.lifts.icon]")
        c(r == ['clunk', 'clink', 'lift'], f"Clunk, Clink and Robot lifts each have their own icon {r}")
        c(not errs, f"no page errors {errs[:3]}")
        await b.close(); c.done()
asyncio.run(main())
